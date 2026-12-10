# -*- coding: utf-8 -*-
"""
make_keystore.py: ОДИН РАЗ создаёт ключ подписи для Android-приложения (нужен для автообновления приложения).
Нужна библиотека:  pip install cryptography
Запуск:            python make_keystore.py
Потом добавь два секрета в GitHub: репозиторий, Settings, Secrets and variables, Actions, New repository secret
  KEYSTORE_B64       (строка, которую выведет скрипт)
  KEYSTORE_PASSWORD  (пароль, который выведет скрипт)
Файл nova.p12 сохрани в надёжном месте (не в репозитории!): без него новые версии приложения не встанут поверх старых.
"""
import base64, datetime, secrets, sys
from pathlib import Path
try:
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.primitives.serialization import pkcs12
    from cryptography.x509.oid import NameOID
except ImportError:
    sys.exit("Сначала выполни: pip install cryptography")

out = Path("nova.p12")
if out.exists(): sys.exit("nova.p12 уже есть. Удалять его нельзя, если приложение уже раздавалось: подпись должна оставаться прежней.")
key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Nova Remote"), x509.NameAttribute(NameOID.ORGANIZATION_NAME, "fundreamer365")])
now = datetime.datetime.now(datetime.timezone.utc)
cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key()).serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(days=1)).not_valid_after(now + datetime.timedelta(days=365 * 30)).sign(key, hashes.SHA256()))
password = secrets.token_urlsafe(18)
data = pkcs12.serialize_key_and_certificates(b"nova", key, cert, None, serialization.BestAvailableEncryption(password.encode()))
out.write_bytes(data)
print("Готово: создан nova.p12 (сохрани его в надёжном месте, в репозиторий НЕ добавляй).\n")
print("KEYSTORE_PASSWORD =", password)
print("\nKEYSTORE_B64 (одной строкой):\n" + base64.b64encode(data).decode("ascii"))
