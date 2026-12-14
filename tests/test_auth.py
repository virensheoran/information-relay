from app.auth import check_password, make_token, verify_token


def test_check_password():
    assert check_password("pw", "pw") is True
    assert check_password("nope", "pw") is False


def test_token_roundtrip():
    token = make_token("secret")
    assert verify_token(token, "secret") is True
    assert verify_token(token, "other-secret") is False
    assert verify_token("garbage", "secret") is False


def test_non_ascii_password():
    assert check_password("café", "café") is True
    assert check_password("café", "cafe") is False


def test_expired_token_rejected():
    token = make_token("secret")
    assert verify_token(token, "secret", max_age=-1) is False
