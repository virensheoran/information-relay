from __future__ import annotations

import hmac

from itsdangerous import URLSafeTimedSerializer

SALT = "information-auth"


def check_password(given: str, expected: str) -> bool:
    return hmac.compare_digest(given.encode("utf-8"), expected.encode("utf-8"))


def _serializer(secret: str) -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(secret, salt=SALT)


def make_token(secret: str) -> str:
    return _serializer(secret).dumps("ok")


def verify_token(token: str, secret: str, max_age: int = 2592000) -> bool:
    try:
        _serializer(secret).loads(token, max_age=max_age)
    except Exception:
        return False
    return True
