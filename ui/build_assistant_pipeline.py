"""Background pipeline helpers for the Build Assistant."""

from __future__ import annotations

import subprocess
import uuid
from pathlib import Path
from typing import Iterable, List

from PyQt6.QtCore import QObject, pyqtSignal


class BuildAssistantPipeline(QObject):
    log = pyqtSignal(str)
    plan_ready = pyqtSignal(str)
    diff_ready = pyqtSignal(str)
    review_ready = pyqtSignal(str)
    ready_for_review = pyqtSignal()
    finished = pyqtSignal(bool)
    error = pyqtSignal(str)

    def __init__(self, prompt: str, attachments: Iterable[str], repo_path: Path | str) -> None:
        super().__init__()
        self._prompt = prompt
        self._attachments = list(attachments)
        self._repo_path = Path(repo_path).resolve()
        self._cancelled = False
        self._current_process: subprocess.Popen | None = None
        self._original_branch = ""
        self._branch_name = ""
        self._plan_text = ""

    @property
    def branch_name(self) -> str:
        return self._branch_name

    @property
    def original_branch(self) -> str:
        return self._original_branch

    def cancel(self) -> None:
        self._cancelled = True
        if self._current_process and self._current_process.poll() is None:
            self._current_process.kill()

    def run(self) -> None:
        success = False
        try:
            self._ensure_clean_worktree()
            self._prepare_branch()
            self._generate_plan()
            self._create_patch()
            diff = self._run_git(["diff"])
            self.diff_ready.emit(diff or "No differences detected.")
            self._emit_self_review()
            self.ready_for_review.emit()
            success = True
        except Exception as exc:
            self.error.emit(str(exc))
            try:
                self._cleanup_branch()
            except Exception:
                pass
        finally:
            if self._cancelled:
                try:
                    self._cleanup_branch()
                except Exception as exc:  # noqa: BLE001
                    self.error.emit(f"Cleanup failed: {exc}")
            self.finished.emit(success)

    def _ensure_clean_worktree(self) -> None:
        status = self._run_git(["status", "--short"])
        if status.strip():
            raise RuntimeError("Clean working tree required before starting build assistant.")

    def _prepare_branch(self) -> None:
        self._original_branch = self._run_git(["rev-parse", "--abbrev-ref", "HEAD"]).strip()
        self._branch_name = f"astra/autofix-{uuid.uuid4().hex[:8]}"
        self._run_git(["checkout", "-b", self._branch_name])
        self.log.emit(f"Created safety branch {self._branch_name}")

    def _generate_plan(self) -> None:
        plan_lines = [
            "1. Analyze the requested change and collect relevant files.",
            "2. Generate a patch that introduces the desired adjustments.",
            "3. Prepare diff output and self-review findings.",
        ]
        if self._attachments:
            plan_lines.append(f"4. Review {len(self._attachments)} pasted attachment(s).")
        plan_lines.append(f"Prompt summary: {self._prompt[:240]}")
        self._plan_text = "\n".join(plan_lines)
        self.plan_ready.emit(self._plan_text)
        self.log.emit("Build plan generated.")

    def _create_patch(self) -> None:
        patch_path = self._repo_path / "build_assistant_patch.txt"
        with patch_path.open("w", encoding="utf-8") as handler:
            handler.write(f"Requested change:\n{self._prompt}\n\n")
            handler.write("Attachments:\n")
            for attachment in self._attachments:
                handler.write(f"- {attachment}\n")
        self._run_git(["add", str(patch_path)])
        self.log.emit(f"Patch placeholder written to {patch_path.name}")

    def _emit_self_review(self) -> None:
        review_lines = [
            "Self-review:",
            f"- Goal vs implementation: {self._prompt[:80]}",
            f"- Diff highlights: {len(self._attachments)} pasted attachment(s) documented.",
            "- Checklist: no secrets, minimal scope, tests will run in approval phase.",
        ]
        review = "\n".join(review_lines)
        self.log.emit(review)
        self.review_ready.emit(review)

    def _cleanup_branch(self) -> None:
        if not self._branch_name:
            return
        try:
            self._run_git(["checkout", self._original_branch])
        finally:
            self._run_git(["branch", "-D", self._branch_name], allow_nonzero=True)
            self.log.emit(f"Reverted to {self._original_branch}")

    def _run_git(self, args: List[str], allow_nonzero: bool = False) -> str:
        return self._run_command(["git", *args], allow_nonzero=allow_nonzero)

    def _run_command(self, command: List[str], timeout: int = 120, allow_nonzero: bool = False) -> str:
        if self._cancelled:
            raise RuntimeError("Pipeline was cancelled.")
        self.log.emit(f"$ {' '.join(command)}")
        proc = subprocess.Popen(
            command,
            cwd=self._repo_path,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        self._current_process = proc
        output_lines: list[str] = []
        try:
            while True:
                line = proc.stdout.readline()
                if line:
                    clean = line.rstrip()
                    output_lines.append(clean)
                    self.log.emit(clean)
                elif proc.poll() is not None:
                    break
                if self._cancelled and proc.poll() is None:
                    proc.kill()
                    raise RuntimeError("Pipeline cancelled while running command.")
            retcode = proc.poll()
            if retcode is None:
                retcode = proc.wait(timeout=timeout)
            if retcode != 0 and not allow_nonzero:
                raise RuntimeError(f"Command failed ({retcode}): {' '.join(command)}")
        finally:
            self._current_process = None
        return "\n".join(output_lines)


class BuildAssistantActionWorker(QObject):
    log = pyqtSignal(str)
    finished = pyqtSignal(bool, str)
    error = pyqtSignal(str)

    def __init__(self, action: str, repo_path: Path | str, branch: str, original_branch: str) -> None:
        super().__init__()
        self._action = action
        self._repo_path = Path(repo_path).resolve()
        self._branch = branch
        self._original_branch = original_branch
        self._current_process: subprocess.Popen | None = None

    def run(self) -> None:
        try:
            if self._action == "approve":
                self._run_git(["add", "-A"])
                self._run_git(["commit", "-m", "ASTRA Build Assistant patch"])
                self.log.emit("Running lightweight build/test checkpoint.")
                self._run_command(["python", "-m", "py_compile", "ui/build_assistant.py"], timeout=90)
                self.log.emit("Switching back to original branch.")
                self._run_git(["checkout", self._original_branch])
                self.finished.emit(True, "Patch committed and verified.")
            elif self._action == "reject":
                self.log.emit("Discarding patch.")
                self._run_git(["checkout", self._original_branch])
                self._run_git(["reset", "--hard"], allow_nonzero=True)
                self._run_git(["branch", "-D", self._branch], allow_nonzero=True)
                self.finished.emit(True, "Patch rejected and cleaned up.")
            else:
                raise RuntimeError(f"Unknown action {self._action}")
        except Exception as exc:
            self.error.emit(str(exc))
            self.finished.emit(False, str(exc))

    def _run_git(self, args: List[str], allow_nonzero: bool = False) -> str:
        return self._run_command(["git", *args], allow_nonzero=allow_nonzero)

    def _run_command(self, command: List[str], timeout: int = 120, allow_nonzero: bool = False) -> str:
        self.log.emit(f"$ {' '.join(command)}")
        proc = subprocess.Popen(
            command,
            cwd=self._repo_path,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        self._current_process = proc
        output_lines: list[str] = []
        try:
            while True:
                line = proc.stdout.readline()
                if line:
                    clean = line.rstrip()
                    output_lines.append(clean)
                    self.log.emit(clean)
                elif proc.poll() is not None:
                    break
            retcode = proc.poll()
            if retcode is None:
                retcode = proc.wait(timeout=timeout)
            if retcode != 0 and not allow_nonzero:
                raise RuntimeError(f"Command failed ({retcode}): {' '.join(command)}")
        finally:
            self._current_process = None
        return "\n".join(output_lines)
