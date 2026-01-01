import sys

from core.tools.shell import ShellTool


def test_shell_tool_executes_python(tmp_path):
    tool = ShellTool(default_cwd=str(tmp_path))
    result = tool.run({"command": [sys.executable, "-c", "print('ok')"], "capture": True})
    assert result.ok
    assert "ok" in result.data["stdout"]
