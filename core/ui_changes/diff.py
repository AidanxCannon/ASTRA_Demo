"""Generate diffs for UI restyle plans and safely apply them."""

from __future__ import annotations

import difflib
import subprocess
from dataclasses import asdict
from pathlib import Path
from typing import Dict, Optional

from ui.astra_app_style import register_external_theme


class DiffEngine:
    def __init__(self, themes_dir: Path | str = "data/themes") -> None:
        self.themes_dir = Path(themes_dir)
        self.themes_dir.mkdir(parents=True, exist_ok=True)

    def render_qss(self, plan: Dict[str, str]) -> str:
        palette = plan["palette"]
        spacing = plan["spacing"]
        typography = plan["typography"]
        return f"""
/* Generated theme: {plan['theme_name']} */
QMainWindow {{
    background-color: {palette['background']};
    color: {palette['secondary']};
    font-family: "{typography['font_family']}", "Segoe UI", sans-serif;
    font-weight: {typography['weight']};
}}

QFrame#SidebarCard {{
    background-color: rgba(255, 255, 255, 0.03);
    border-radius: {spacing['radius']}px;
    border: 1px solid rgba(255, 255, 255, 0.05);
    padding: {spacing['padding']}px;
}}

QPushButton {{
    background-color: {palette['accent']};
    color: #FFFFFF;
    border-radius: {int(spacing['radius'] * 0.85)}px;
    padding: {spacing['gap']}px {spacing['padding']}px;
    border: none;
}}

QPushButton:hover {{
    background-color: {palette['primary']};
}}

QFrame[role="user"] {{
    background-color: {palette['accent']};
    color: #0F0F10;
}}

QFrame[role="astra"] {{
    background-color: {palette['secondary']};
    color: #FFFFFF;
}}

QScrollBar::handle:vertical {{
    background: {palette['accent']};
    border-radius: 4px;
}}
""".strip() + "\n"

    def diff(self, plan: Dict[str, str]) -> str:
        path = self.themes_dir / f"{plan['theme_name']}.qss"
        new_qss = self.render_qss(plan)
        old_text = path.read_text(encoding="utf-8") if path.exists() else ""
        diff = difflib.unified_diff(
            old_text.splitlines(),
            new_qss.splitlines(),
            fromfile=f"{plan['theme_name']}.old",
            tofile=f"{plan['theme_name']}.new",
            lineterm="",
        )
        return "\n".join(diff)

    def write_theme(self, plan: Dict[str, str]) -> Path:
        qss = self.render_qss(plan)
        return register_external_theme(plan["theme_name"], qss)


class UIChangeApplier:
    def __init__(self, diff_engine: DiffEngine | None = None, smoke_command: Optional[str] = "python -m py_compile ui/astra_app.py") -> None:
        self.diff_engine = diff_engine or DiffEngine()
        self.smoke_command = smoke_command

    def apply(self, plan: Dict[str, str], *, branch: str | None = None) -> Dict[str, str]:
        current_branch = self._current_branch()
        branch_name = branch or f"ui-restyle-{plan['theme_name']}"
        result = {"branch": branch_name, "status": "pending", "message": ""}
        try:
            self._run(["git", "checkout", "-b", branch_name])
        except subprocess.CalledProcessError as exc:
            result["status"] = "error"
            result["message"] = exc.stderr
            return result
        theme_path = self.diff_engine.write_theme(plan)
        self._run(["git", "add", str(theme_path)])
        commit = self._run(["git", "commit", "-m", f"feat(ui): restyle {plan['theme_name']}"])
        if commit.returncode != 0:
            result["status"] = "error"
            result["message"] = commit.stderr
            self._rollback_branch(current_branch, branch_name)
            return result
        smoke = self._run(self.smoke_command, shell=True)
        if smoke.returncode != 0:
            result["status"] = "rollback"
            result["message"] = smoke.stderr
            self._rollback_branch(current_branch, branch_name)
            return result
        merge = self._run(["git", "checkout", current_branch])
        if merge.returncode == 0:
            merge = self._run(["git", "merge", branch_name])
        if merge.returncode != 0:
            result["status"] = "error"
            result["message"] = merge.stderr
            return result
        self._run(["git", "branch", "-D", branch_name])
        result["status"] = "merged"
        return result

    def _rollback_branch(self, original_branch: str, branch_name: str) -> None:
        self._run(["git", "checkout", original_branch])
        self._run(["git", "branch", "-D", branch_name])

    def _current_branch(self) -> str:
        proc = self._run(["git", "rev-parse", "--abbrev-ref", "HEAD"])
        return proc.stdout.strip() if proc.returncode == 0 else "main"

    def _run(self, command, *, shell: bool = False):
        if isinstance(command, str) or shell:
            return subprocess.run(command, shell=True, capture_output=True, text=True)
        return subprocess.run(command, capture_output=True, text=True)


def apply_plan_worker(task_id: str, prompt: str, *, plan: Dict[str, str], task_type: str = "ui_apply"):  # noqa: ARG001
    engine = DiffEngine()
    diff = engine.diff(plan)
    applier = UIChangeApplier(engine)
    result = applier.apply(plan)
    return {"task_id": task_id, "diff": diff, "apply": result, "plan": plan}


__all__ = ["DiffEngine", "UIChangeApplier", "apply_plan_worker"]
