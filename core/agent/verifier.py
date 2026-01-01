"""Simple verifier that can run follow-up checks or heuristics."""

from __future__ import annotations

from typing import List, Optional

from core.tools import ToolRegistry

from .types import Evidence, Step, VerificationResult


class Verifier:
    def __init__(self, registry: ToolRegistry) -> None:
        self.registry = registry

    def verify(self, step: Step, evidence: Evidence) -> VerificationResult:
        issues: List[str] = []
        passed = evidence.ok

        if not evidence.ok:
            issues.append("Primary tool execution failed.")

        verifications = step.inputs.get("verification")
        if verifications:
            for check in verifications:
                tool_name = check.get("tool", "shell")
                inputs = check.get("inputs", {})
                tool = self.registry.get(tool_name)
                result = tool.run(inputs)
                if not result.ok:
                    passed = False
                    issues.append(f"Verification '{tool_name}' failed: {result.error.message if result.error else 'non-zero exit'}")

        if not issues and not passed:
            issues.append("Unknown failure.")

        return VerificationResult(step_id=step.id, passed=passed, issues=issues)


__all__ = ["Verifier"]
