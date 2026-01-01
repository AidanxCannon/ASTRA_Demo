"""Wrapper for running Python scripts through the security gate."""

from __future__ import annotations

from core.security_gate import SECURITY_GATE


def run_script(script_path: str) -> dict:
    command = f"python {script_path}"
    return SECURITY_GATE.execute_with_gate(command)


__all__ = ["run_script"]
