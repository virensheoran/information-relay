from config import load_settings

ENV = {
    "BOT_USERNAME": "@example_bot",
    "SITE_PASSWORD": "pw",
    "TG_SESSION": "session-string",
    "TG_API_ID": "12345",
    "TG_API_HASH": "hash",
    "SECRET_KEY": "secret",
}


def test_loads_required_values_and_defaults():
    s = load_settings(ENV)
    assert s.bot_username == "@example_bot"
    assert s.tg_api_id == 12345
    assert s.host == "127.0.0.1"
    assert s.port == 8000


def test_missing_required_value_raises():
    env = dict(ENV)
    del env["SITE_PASSWORD"]
    try:
        load_settings(env)
    except ValueError as exc:
        assert "SITE_PASSWORD" in str(exc)
    else:
        raise AssertionError("expected ValueError")
