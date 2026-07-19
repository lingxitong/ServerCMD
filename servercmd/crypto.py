"""凭据加密：Fernet 密钥存于系统 keyring，密文落盘。"""

from __future__ import annotations

from cryptography.fernet import Fernet, InvalidToken
import keyring

from servercmd import __app_name__

_SERVICE = __app_name__
_KEY_NAME = "fernet_master_key"


def _get_or_create_key() -> bytes:
    existing = keyring.get_password(_SERVICE, _KEY_NAME)
    if existing:
        return existing.encode("utf-8")
    key = Fernet.generate_key()
    keyring.set_password(_SERVICE, _KEY_NAME, key.decode("utf-8"))
    return key


def _fernet() -> Fernet:
    return Fernet(_get_or_create_key())


def encrypt_text(plain: str) -> str:
    if not plain:
        return ""
    return _fernet().encrypt(plain.encode("utf-8")).decode("utf-8")


def decrypt_text(token: str) -> str:
    if not token:
        return ""
    try:
        return _fernet().decrypt(token.encode("utf-8")).decode("utf-8")
    except InvalidToken:
        return ""
