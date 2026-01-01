"""Managed sandbox runner with artifact + rollback support."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Union


ROOT = Path(__file__).resolve().parents[2]
WORKSPACE_ROOT = ROOT / "workspace"
ARTIFACT_ROOT = ROOT / "artifacts"


@dataclass
class SandboxRunConfig:
    task_id: str
    command: Union[str, Sequence[str]]
    timeout: int = 120
    env: Dict[str, str] = field(default_factory=dict)
    artifact_paths: List[str] = field(default_factory=list)
    cwd: Optional[Path] = None
    rollback: bool = True


@dataclass
class SandboxRollback:
    stash_ref: Optional[str] = None
    repo_root: Path | None = None

    def apply(self) -> bool:
        if not self.stash_ref or not self.repo_root:
            return False
        result = subprocess.run(
            ["git", "stash", "pop", self.stash_ref],
            capture_output=True,
            text=True,
            cwd=self.repo_root,
        )
        return result.returncode == 0


@dataclass
class SandboxResult:
    ok: bool
    returncode: int
    stdout: str
    stderr: str
    artifacts: List[str]
    logs: List[str]
    metadata_path: Path
    rollback: Optional[SandboxRollback] = None


class SandboxRunner:
    def __init__(self, workspace: Path | None = None, artifact_root: Path | None = None, repo_root: Path | None = None) -> None:
        self.workspace = Path(workspace or WORKSPACE_ROOT).resolve()
        self.workspace.mkdir(parents=True, exist_ok=True)
        self.artifact_root = Path(artifact_root or ARTIFACT_ROOT).resolve()
        self.artifact_root.mkdir(parents=True, exist_ok=True)
        self.repo_root = Path(repo_root or ROOT).resolve()

    def run(self, config: SandboxRunConfig) -> SandboxResult:
        timeout = max(60, min(config.timeout, 300))
        task_dir = self.artifact_root / config.task_id
        task_dir.mkdir(parents=True, exist_ok=True)
        logs: List[str] = []
        rollback = SandboxRollback(stash_ref=None, repo_root=self.repo_root)

        if config.rollback:
            rollback.stash_ref = self._snapshot_state(config.task_id, logs)

        start_time = time.time()
        env = os.environ.copy()
        env.update(config.env)
        cwd = (config.cwd or self.workspace).resolve()
        cwd.mkdir(parents=True, exist_ok=True)
        shell = isinstance(config.command, str)
        command = config.command

        try:
            completed = subprocess.run(
                command,
                cwd=cwd,
                env=env,
                timeout=timeout,
                capture_output=True,
                text=True,
                shell=shell,
            )
            stdout = completed.stdout
            stderr = completed.stderr
            returncode = completed.returncode
        except subprocess.TimeoutExpired as exc:
            stdout = exc.stdout or ""
            stderr = exc.stderr or "Command timed out."
            returncode = 124
            logs.append("Command timed out.")
            completed = None
        duration = time.time() - start_time
        logs.append(f"Command finished in {duration:.2f}s with code {returncode}")
        artifacts = self._collect_artifacts(config.artifact_paths, cwd, task_dir, logs)
        metadata = {
            "task_id": config.task_id,
            "command": command,
            "stdout_len": len(stdout),
            "stderr_len": len(stderr),
            "returncode": returncode,
            "duration_sec": duration,
            "artifacts": artifacts,
            "rollback_ref": rollback.stash_ref,
        }
        metadata_path = task_dir / "metadata.json"
        metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

        ok = returncode == 0
        return SandboxResult(
            ok=ok,
            returncode=returncode,
            stdout=stdout,
            stderr=stderr,
            artifacts=artifacts,
            logs=logs,
            metadata_path=metadata_path,
            rollback=rollback if rollback.stash_ref else None,
        )

    def _snapshot_state(self, task_id: str, logs: List[str]) -> Optional[str]:
        label = f"sandbox/{task_id}"
        proc = subprocess.run(
            ["git", "stash", "push", "-u", "-k", "-m", label],
            capture_output=True,
            text=True,
            cwd=self.repo_root,
        )
        logs.append(proc.stdout.strip())
        logs.append(proc.stderr.strip())
        if "No local changes" in (proc.stdout + proc.stderr):
            return None
        if proc.returncode != 0:
            return None
        list_proc = subprocess.run(
            ["git", "stash", "list"],
            capture_output=True,
            text=True,
            cwd=self.repo_root,
        )
        for line in list_proc.stdout.splitlines():
            if label in line:
                return line.split(":")[0]
        return None

    def _collect_artifacts(self, patterns: List[str], cwd: Path, target_dir: Path, logs: List[str]) -> List[str]:
        collected: List[str] = []
        for pattern in patterns:
            matches = list(cwd.glob(pattern))
            for match in matches:
                rel = match.relative_to(cwd)
                dest = target_dir / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                if match.is_dir():
                    if dest.exists():
                        shutil.rmtree(dest)
                    shutil.copytree(match, dest)
                else:
                    shutil.copy2(match, dest)
                collected.append(str(rel))
                logs.append(f"Archived artifact {rel}")
        return collected


__all__ = ["SandboxRunner", "SandboxRunConfig", "SandboxResult", "SandboxRollback"]
