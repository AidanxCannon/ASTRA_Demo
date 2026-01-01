import json
from pathlib import Path

from core.chat_manager import ChatManager


def test_new_chat_creates_file(tmp_path):
    root = tmp_path / "chats"
    metadata = tmp_path / "metadata.json"
    manager = ChatManager(root_dir=root, metadata_path=metadata)
    chat = manager.new_chat()

    assert (root / f"{chat['id']}.json").exists()
    loaded = manager.load_chat(chat["id"])
    assert loaded["messages"] == []
    assert manager.get_last_opened() == chat["id"]


def test_append_and_save(tmp_path):
    manager = ChatManager(root_dir=tmp_path / "chats", metadata_path=tmp_path / "metadata.json")
    chat = manager.new_chat()
    manager.append_message(chat["id"], "user", "hello")
    manager.append_message(chat["id"], "astra", "hi there")

    stored = manager.load_chat(chat["id"])
    assert len(stored["messages"]) == 2
    assert stored["messages"][0]["content"] == "hello"


def test_rename_and_delete(tmp_path):
    manager = ChatManager(root_dir=tmp_path / "chats", metadata_path=tmp_path / "metadata.json")
    chat = manager.new_chat()
    manager.rename_chat(chat["id"], "My Chat")
    updated = manager.load_chat(chat["id"])
    assert updated["title"] == "My Chat"

    manager.delete_chat(chat["id"])
    assert not (tmp_path / "chats" / f"{chat['id']}.json").exists()
    assert manager.list_chats() == []
