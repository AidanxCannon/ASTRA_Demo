"""Reflect on failures and propose follow-up actions."""

from __future__ import annotations

from typing import List

from .types import Patch, Plan, Step, VerificationResult, _gen_id


class Reflection:
    def __init__(self, root_cause: str, patches: List[Patch], next_steps: List[Step]) -> None:
        self.root_cause = root_cause
        self.patches = patches
        self.next_steps = next_steps


class Reflector:
    def produce(self, plan: Plan, step: Step, verification: VerificationResult) -> Reflection:
        root_cause = verification.issues[0] if verification.issues else "Unknown failure."
        patches: List[Patch] = []
        next_steps: List[Step] = []

        if verification.issues:
            patches.append(
                Patch(
                    step_id=step.id,
                    file_path="TODO.md",
                    description=f"Address issue: {root_cause}",
                    diff=self._placeholder_diff(root_cause),
                )
            )

            next_steps.append(
                Step(
                    id=_gen_id("step"),
                    goal=f"Resolve: {root_cause}",
                    tool=step.tool,
                    inputs=step.inputs,
                    success_criteria=step.success_criteria,
                    order=len(plan.steps) + len(next_steps),
                )
            )

        return Reflection(root_cause=root_cause, patches=patches, next_steps=next_steps)

    def _placeholder_diff(self, issue: str) -> str:
        return (
            "diff --git a/TODO.md b/TODO.md\n"
            "--- a/TODO.md\n"
            "+++ b/TODO.md\n"
            "@@\n"
            f"+- [ ] {issue}\n"
        )


__all__ = ["Reflector", "Reflection"]
