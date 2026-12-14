from app.history import ChatHistory


def test_add_and_recent_preserve_order():
    h = ChatHistory(limit=5)
    h.add("user", "hi", ts=1.0)
    h.add("bot", "hello", ts=2.0)
    assert [m.text for m in h.recent()] == ["hi", "hello"]
    assert h.recent()[0].to_dict() == {"sender": "user", "text": "hi", "ts": 1.0}


def test_limit_drops_oldest():
    h = ChatHistory(limit=2)
    for i in range(4):
        h.add("user", str(i), ts=float(i))
    assert [m.text for m in h.recent()] == ["2", "3"]
