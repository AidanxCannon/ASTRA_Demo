from core.tools.python_runner import PythonRunnerTool


def test_python_runner_executes_inline_code(tmp_path):
    tool = PythonRunnerTool(venv_path=tmp_path / "fake_venv")
    result = tool.run({"action": "run", "code": "print('runner')"})
    assert result.ok
    assert "runner" in result.data["stdout"]
