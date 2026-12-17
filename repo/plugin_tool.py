#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
plugin_tool.py: упаковка и подпись плагинов для Новы. Секретов внутри нет, инструмент можно выкладывать публично.

  python plugin_tool.py keygen мойключ                          создать свой ключ подписи (файл мойключ.key, храни в тайне)
  python plugin_tool.py pack папка_плагина --key мойключ.key    собрать подписанный .novaplugin
  python plugin_tool.py pack папка_плагина                      собрать БЕЗ подписи (Нова покажет «без подписи»)
  python plugin_tool.py packall plugins --key мойключ.key       собрать все плагины из папки
  python plugin_tool.py info файл.novaplugin                    показать, что внутри и верна ли подпись

Плагин это папка с двумя файлами: manifest.json и plugin.py (подробности в PLUGINS.md).
Автор Новы подписывает официальные плагины своим основным ключом (license_private.key): тогда Нова показывает «Официальный».
Все остальные подписи Нова показывает как «Сторонний» и называет отпечаток ключа, чтобы автора можно было узнать.
"""
import argparse, ast, base64, hashlib, io, json, os, re, sys, zipfile
from pathlib import Path


_p = 2 ** 255 - 19
_q = 2 ** 252 + 27742317777372353535851937790883648493
_d = -121665 * pow(121666, _p - 2, _p) % _p
_sqrt_m1 = pow(2, (_p - 1) // 4, _p)


def _inv(x): return pow(x, _p - 2, _p)


def _add(P, Q):
    A, B = (P[1] - P[0]) * (Q[1] - Q[0]) % _p, (P[1] + P[0]) * (Q[1] + Q[0]) % _p
    C, D = 2 * P[3] * Q[3] * _d % _p, 2 * P[2] * Q[2] % _p
    E, F, G, H = B - A, D - C, D + C, B + A
    return (E * F % _p, G * H % _p, F * G % _p, E * H % _p)


def _mul(s, P):
    Q = (0, 1, 1, 0)
    while s > 0:
        if s & 1: Q = _add(Q, P)
        P = _add(P, P); s >>= 1
    return Q


def _eq(P, Q):
    return (P[0] * Q[2] - Q[0] * P[2]) % _p == 0 and (P[1] * Q[2] - Q[1] * P[2]) % _p == 0


def _recover_x(y, sign):
    if y >= _p: return None
    x2 = (y * y - 1) * _inv(_d * y * y + 1)
    if x2 == 0: return None if sign else 0
    x = pow(x2, (_p + 3) // 8, _p)
    if (x * x - x2) % _p != 0: x = x * _sqrt_m1 % _p
    if (x * x - x2) % _p != 0: return None
    if (x & 1) != sign: x = _p - x
    return x


_gy = 4 * _inv(5) % _p
_gx = _recover_x(_gy, 0)
_G = (_gx, _gy, 1, _gx * _gy % _p)


def _compress(P):
    zi = _inv(P[2]); x = P[0] * zi % _p; y = P[1] * zi % _p
    return int.to_bytes(y | ((x & 1) << 255), 32, "little")


def _decompress(s):
    if len(s) != 32: return None
    y = int.from_bytes(s, "little"); sign = y >> 255; y &= (1 << 255) - 1
    x = _recover_x(y, sign)
    return None if x is None else (x, y, 1, x * y % _p)


def _h(s): return int.from_bytes(hashlib.sha512(s).digest(), "little")


def _expand(secret):
    h = hashlib.sha512(secret).digest()
    a = int.from_bytes(h[:32], "little"); a &= (1 << 254) - 8; a |= (1 << 254)
    return a, h[32:]


def public_key(secret):
    a, _ = _expand(secret); return _compress(_mul(a, _G))


def sign(secret, msg):
    a, prefix = _expand(secret); A = _compress(_mul(a, _G))
    r = _h(prefix + msg) % _q; R = _compress(_mul(r, _G))
    s = (r + _h(R + A + msg) % _q * a) % _q
    return R + int.to_bytes(s, 32, "little")


def verify(public, msg, signature):
    if len(public) != 32 or len(signature) != 64: return False
    A = _decompress(public); R = _decompress(signature[:32])
    if A is None or R is None: return False
    s = int.from_bytes(signature[32:], "little")
    if s >= _q: return False
    h = _h(signature[:32] + public + msg) % _q
    return _eq(_mul(s, _G), _add(R, _mul(h, A)))



ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,40}$")
VER_RE = re.compile(r"^\d+(\.\d+){0,2}$")
MAX_SIZE = 2 * 1024 * 1024


def b64u(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode("ascii")


def b64u_dec(s): return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def digest(manifest_b, code_b):
    return hashlib.sha256(manifest_b + b"\0" + code_b).digest()


def fingerprint(pub_hex):
    h = hashlib.sha256(bytes.fromhex(pub_hex)).hexdigest()[:16]
    return "-".join(h[i:i + 4] for i in range(0, 16, 4))


def load_secret(path):
    try: s = bytes.fromhex(Path(path).read_text().strip())
    except Exception: sys.exit(f"Не получилось прочитать ключ из {path}")
    if len(s) != 32: sys.exit("Файл ключа должен содержать 64 hex-символа")
    return s


def check_manifest(folder):
    mp, cp = Path(folder) / "manifest.json", Path(folder) / "plugin.py"
    if not mp.exists() or not cp.exists(): sys.exit("В папке должны лежать manifest.json и plugin.py")
    manifest_b, code_b = mp.read_bytes(), cp.read_bytes()
    try: mf = json.loads(manifest_b.decode("utf-8"))
    except Exception as ex: sys.exit(f"manifest.json не читается: {ex}")
    for k in ("id", "name", "version", "author", "description"):
        if not isinstance(mf.get(k), str) or not mf[k].strip(): sys.exit(f"В manifest.json нет поля «{k}»")
    if not ID_RE.match(mf["id"]): sys.exit("id: только строчные латинские буквы, цифры, точка, дефис и подчёркивание (3–41 символ)")
    if not VER_RE.match(mf["version"]): sys.exit("version должна быть вида 1.0.0")
    if mf.get("requires", "") not in ("", "pro"): sys.exit("requires: пусто или «pro»")
    if len(mf["name"]) > 40 or len(mf["author"]) > 60 or len(mf["description"]) > 300: sys.exit("Слишком длинное название, автор или описание")
    try: tree = ast.parse(code_b.decode("utf-8"))
    except SyntaxError as ex: sys.exit(f"plugin.py с ошибкой: {ex}")
    if not any(isinstance(n, ast.FunctionDef) and n.name == "register" for n in tree.body): sys.exit("В plugin.py нужна функция register(api)")
    if len(manifest_b) + len(code_b) > MAX_SIZE: sys.exit("Плагин больше 2 МБ")
    return mf, manifest_b, code_b


def build(folder, key_file, out_dir):
    mf, manifest_b, code_b = check_manifest(folder)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json", manifest_b); z.writestr("plugin.py", code_b)
        readme = Path(folder) / "README.md"
        if readme.exists(): z.writestr("README.md", readme.read_bytes())
        fp = ""
        if key_file:
            secret = load_secret(key_file); pub = public_key(secret); fp = fingerprint(pub.hex())
            sig = {"alg": "ed25519", "pubkey": pub.hex(), "sig": b64u(sign(secret, digest(manifest_b, code_b)))}
            z.writestr("signature.json", json.dumps(sig))
    out = Path(out_dir) / f"{mf['id']}-{mf['version']}.novaplugin"
    out.write_bytes(buf.getvalue())
    print(f"Готово: {out}" + (f"  (подпись ключа {fp})" if key_file else "  (без подписи)"))


def cmd_keygen(a):
    p = Path(a.name if a.name.endswith(".key") else a.name + ".key")
    if p.exists(): sys.exit(f"{p} уже есть, я его не трогаю")
    secret = os.urandom(32); p.write_text(secret.hex() + "\n"); pub = public_key(secret).hex()
    print(f"Создан {p}. Это СЕКРЕТНЫЙ ключ: никому не показывай и не выкладывай.")
    print("Отпечаток (его видят пользователи Новы):", fingerprint(pub)); print("Публичный ключ:", pub)


def cmd_info(a):
    z = zipfile.ZipFile(a.file)
    manifest_b, code_b = z.read("manifest.json"), z.read("plugin.py"); mf = json.loads(manifest_b)
    print(json.dumps(mf, ensure_ascii=False, indent=2))
    if "signature.json" not in z.namelist(): print("\nПодпись: НЕТ (Нова покажет «без подписи»)"); return
    sig = json.loads(z.read("signature.json"))
    ok = verify(bytes.fromhex(sig["pubkey"]), digest(manifest_b, code_b), b64u_dec(sig["sig"]))
    print(f"\nПодпись: {'верна' if ok else 'НЕВЕРНА (файл изменён)'}; отпечаток ключа: {fingerprint(sig['pubkey'])}")


ap = argparse.ArgumentParser(description="Упаковка и подпись плагинов Новы")
sub = ap.add_subparsers(dest="cmd", required=True)
s = sub.add_parser("keygen"); s.add_argument("name"); s.set_defaults(f=cmd_keygen)
s = sub.add_parser("pack"); s.add_argument("folder"); s.add_argument("--key"); s.add_argument("--out", default="."); s.set_defaults(f=lambda a: build(a.folder, a.key, a.out))
s = sub.add_parser("packall"); s.add_argument("folder"); s.add_argument("--key"); s.add_argument("--out", default=".")
s.set_defaults(f=lambda a: [build(p.parent, a.key, a.out) for p in sorted(Path(a.folder).glob("*/manifest.json"))])
s = sub.add_parser("info"); s.add_argument("file"); s.set_defaults(f=cmd_info)
args = ap.parse_args(); args.f(args)
