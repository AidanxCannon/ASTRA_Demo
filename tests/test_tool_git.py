import subprocess

from core.tools.git import GitTool


def test_git_tool_basic_flow(tmp_path):
    subprocess.run(["git", "init"], cwd=tmp_path, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "tester@example.com"], cwd=tmp_path, check=True)
    subprocess.run(["git", "config", "user.name", "Tester"], cwd=tmp_path, check=True)
    (tmp_path / "README.md").write_text("hello", encoding="utf-8")
    tool = GitTool(repo_path=tmp_path)
    commit = tool.run({"action": "commit", "message": "init"})
    # First commit may fail because there is nothing staged yet; stage and retry.
    if not commit.ok:
        subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
        commit = tool.run({"action": "commit", "message": "init"})
    assert commit.ok
    status = tool.run({"action": "status"})
    assert status.ok
    diff = tool.run({"action": "diff"})
    assert diff.ok
