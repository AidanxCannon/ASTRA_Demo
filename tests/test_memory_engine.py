import json

from core.memory_engine import MemoryEngine


def test_add_and_recall(tmp_path):
    mem = MemoryEngine(path=tmp_path / "memory.json")
    mem.add_memory("User is studying quantum computing.", source_chat_id="chat1")
    mem.add_memory("Prefers concise summaries about gardening.", source_chat_id="chat2")

    recalled = mem.recall("quantum", max_results=1)
    assert len(recalled) == 1
    assert "quantum" in recalled[0].lower()


def test_summarize_chat(tmp_path):
    mem = MemoryEngine(path=tmp_path / "memory.json")
    chat = {
        "id": "chat42",
        "messages": [
            {"role": "user", "content": "Hi ASTRA, remember I love C++."},
            {"role": "astra", "content": "Noted, you love C++."},
            {"role": "user", "content": "Please help with templates."},
            {"role": "astra", "content": "Templates are powerful for generics."},
        ],
    }

    summary = mem.summarize_chat(chat)
    assert summary
    assert mem.recall("templates")


def test_loads_legacy_entries(tmp_path):
    legacy_payload = [
        {
            "chat_id": "legacy_chat",
            "summary": "User: Hello Astra: Hi there!",
            "created_at": "2025-11-08T06:25:28.933766+00:00",
            "tags": "greeting",
            "embedding": None,
        }
    ]
    path = tmp_path / "legacy_memory.json"
    path.write_text(json.dumps(legacy_payload), encoding="utf-8")

    mem = MemoryEngine(path=path)
    assert len(mem.memory) == 1
    entry = mem.memory[0]
    assert entry.source == "legacy_chat"
    assert "hello" in entry.text.lower()
    assert entry.tags == ["greeting"]

    rewritten = json.loads(path.read_text(encoding="utf-8"))
    assert list(rewritten[0].keys()) == ["text", "source", "timestamp", "tags"]
    assert rewritten[0]["text"] == entry.text
