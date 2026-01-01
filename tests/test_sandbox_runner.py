import subprocess

from core.agent.sandbox import SandboxRunConfig, SandboxRunner


def test_sandbox_runner_executes_and_collects(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "tester@example.com"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "Tester"], cwd=repo, check=True)
    (repo / "workspace").mkdir()
    runner = SandboxRunner(workspace=repo / "workspace", artifact_root=repo / "artifacts", repo_root=repo)
    script = "import pathlib; pathlib.Path('workspace/output.txt').write_text('done')"
    config = SandboxRunConfig(task_id="task1", command=["python", "-c", script], artifact_paths=["output.txt"])
    result = runner.run(config)
    assert result.metadata_path.exists()
    assert "output.txt" in result.artifacts
    if result.rollback:
        assert result.rollback.apply() in {True, False}
