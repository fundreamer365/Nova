# -*- coding: utf-8 -*-
"""
license_tool.py: ТОЛЬКО ДЛЯ АВТОРА. Хранится у тебя на компьютере, в репозиторий не кладётся.
Делает ключи Pro для подписчиков. Ключ подписан твоим секретным ключом, Нова проверяет подпись публичным.

  python license_tool.py init                 один раз: создаёт license_private.key (секретный ключ) и показывает публичный
  python license_tool.py setpub nova.py       один раз: вписывает публичный ключ в nova.py (потом выпусти новую версию Новы)
  python license_tool.py make --name "Декабрь" --until 2027-01-05      выпустить ключ (одинаковый для всех на месяц)
  python license_tool.py make --name "Иван" --days 40                  или личный ключ на 40 дней
  python license_tool.py verify КЛЮЧ          проверить ключ

license_private.key НИКОМУ не показывай и не выкладывай на GitHub. Потеряешь: придётся выпускать новую версию Новы с новым публичным ключом.
"""
import argparse, base64, datetime, json, os, re, sys
from pathlib import Path

import hashlib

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


KEY_FILE = Path("license_private.key")


def b64u(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode("ascii")


def b64u_dec(s): return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def load_secret():
    if not KEY_FILE.exists(): sys.exit("Нет license_private.key. Сначала выполни: python license_tool.py init")
    return bytes.fromhex(KEY_FILE.read_text().strip())


def cmd_init(a):
    if KEY_FILE.exists(): sys.exit("license_private.key уже есть, я его не трогаю. Публичный ключ: " + public_key(load_secret()).hex())
    secret = os.urandom(32); KEY_FILE.write_text(secret.hex() + "\n")
    print("Создан license_private.key (секретный ключ, храни только у себя).")
    print("Публичный ключ:", public_key(secret).hex())
    print("Дальше: python license_tool.py setpub nova.py")


def cmd_setpub(a):
    pub = public_key(load_secret()).hex(); p = Path(a.file)
    text = p.read_text(encoding="utf-8")
    new, n = re.subn(r'^LICENSE_PUBKEY = "[0-9a-f]*"', f'LICENSE_PUBKEY = "{pub}"', text, count=1, flags=re.M)
    if n != 1: sys.exit("В файле не найдена строка LICENSE_PUBKEY = \"...\". Сначала примени patch_750.py.")
    p.write_text(new, encoding="utf-8"); print("Готово: публичный ключ вписан в", p)


def cmd_make(a):
    secret = load_secret(); today = datetime.date.today()
    until = datetime.date.fromisoformat(a.until) if a.until else today + datetime.timedelta(days=a.days)
    payload = json.dumps({"v": 1, "tier": "pro", "name": a.name, "iat": today.isoformat(), "exp": until.isoformat()},
                         ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    print("NOVA1." + b64u(payload) + "." + b64u(sign(secret, payload)))
    print(f"\n(действует до {until.isoformat()}, имя в ключе: {a.name})", file=sys.stderr)


def cmd_verify(a):
    try:
        _, p, s = a.key.strip().split("."); payload = b64u_dec(p)
        ok = verify(public_key(load_secret()), payload, b64u_dec(s))
        print("Подпись верна." if ok else "ПОДПИСЬ НЕВЕРНА.", payload.decode("utf-8"))
    except Exception as ex: sys.exit(f"Ключ не читается: {ex}")


ap = argparse.ArgumentParser(description="Ключи Pro для Новы (только для автора)")
sub = ap.add_subparsers(dest="cmd", required=True)
sub.add_parser("init").set_defaults(f=cmd_init)
s = sub.add_parser("setpub"); s.add_argument("file"); s.set_defaults(f=cmd_setpub)
s = sub.add_parser("make"); s.add_argument("--name", required=True); g = s.add_mutually_exclusive_group(required=True)
g.add_argument("--until"); g.add_argument("--days", type=int); s.set_defaults(f=cmd_make)
s = sub.add_parser("verify"); s.add_argument("key"); s.set_defaults(f=cmd_verify)
args = ap.parse_args(); args.f(args)
