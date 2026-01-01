from core.tools.fs import FileSystemTool


def test_fs_tool_read_write(tmp_path):
    tool = FileSystemTool(root=tmp_path, allow_writes=True)
    write_result = tool.run({"action": "write", "path": "note.txt", "content": "hello"})
    assert write_result.ok
    read_result = tool.run({"action": "read", "path": "note.txt"})
    assert read_result.ok
    assert read_result.data["content"] == "hello"


def test_fs_tool_guard(tmp_path):
    tool = FileSystemTool(root=tmp_path, allow_writes=False)
    result = tool.run({"action": "write", "path": "blocked.txt", "content": "x"})
    assert not result.ok
    assert result.error.code == "FS_READ_ONLY"
