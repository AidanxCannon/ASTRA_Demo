from core.persistent_memory import Memory


def test_add_fact_and_recall(tmp_path):
    mem = Memory(tmp_path)
    mem.add_fact("favorite_language", "User enjoys Python and Go.", "profile", confidence=0.9, ttl_days=10)
    payload = mem.recall("python", k=3)
    assert payload["facts"]
    assert payload["facts"][0]["key"] == "favorite_language"


def test_fact_ttl_expiration(tmp_path):
    mem = Memory(tmp_path)
    mem.add_fact("temp", "short lived fact", "test", ttl_days=0)
    payload = mem.recall("short", k=3)
    assert payload["facts"] == []


def test_store_session_summary_and_recall(tmp_path):
    mem = Memory(tmp_path)
    messages = [
        {"role": "user", "content": "Remember I prefer concise output."},
        {"role": "astra", "content": "Got it, concise responses noted."},
    ]
    summary = mem.store_session_summary("chat123", messages)
    assert summary
    payload = mem.recall("concise", k=2)
    assert payload["sessions"]
    assert payload["sessions"][0]["chat_id"] == "chat123"


def test_preferences_roundtrip(tmp_path):
    mem = Memory(tmp_path)
    mem.set_pref("theme", "light")
    assert mem.get_pref("theme") == "light"
    assert mem.get_pref("missing", default="dark") == "dark"
