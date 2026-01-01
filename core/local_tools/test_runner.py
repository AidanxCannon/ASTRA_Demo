"""Wrapper for running tests via the security gate."""

from __future__ import annotations

from core.security_gate import SECURITY_GATE


def run_pytest(target: str = "") -> dict:
    command = "pytest"
    if target:
        command += f" {target}"
    return SECURITY_GATE.execute_with_gate(command)


def run_unittest(module: str) -> dict:
    command = f"python -m unittest {module}"
    return SECURITY_GATE.execute_with_gate(command)


__all__ = ["run_pytest", "run_unittest"]
