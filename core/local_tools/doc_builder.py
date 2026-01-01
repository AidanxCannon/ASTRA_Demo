"""Convert Markdown documents to HTML via the sandbox."""

from __future__ import annotations

from core.security_gate import SECURITY_GATE


def convert_markdown(source: str, destination: str) -> dict:
    """Use python -m markdown CLI to render HTML inside the sandbox."""
    command = f"python -m markdown -o {destination} {source}"
    return SECURITY_GATE.execute_with_gate(command)


__all__ = ["convert_markdown"]
