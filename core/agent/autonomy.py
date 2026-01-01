"""Autonomous loop orchestration that wires planner, executor, verifier, and reflector."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Optional

from core import state_bus

from .executor import ExecutionManager
from .planner import plan_task
from .reflector import Reflector
from .types import Evidence, Patch, Plan, Step, Task, VerificationResult
from .verifier import Verifier


class AutonomousLoop:
    def __init__(self, root_dir: str | Path = "data/autonomy", *, max_budget: float = 100.0, max_steps: int = 10) -> None:
        self.root_dir = Path(root_dir)
        self.root_dir.mkdir(parents=True, exist_ok=True)
        self.executor = ExecutionManager(artifact_root=self.root_dir)
        self.verifier = Verifier(self.executor.registry)
        self.reflector = Reflector()
        self.max_budget = max_budget
        self.max_steps = max_steps

    def run(self, task_spec: str, *, task_id: Optional[str] = None, max_cycles: int = 3, metadata: Optional[dict] = None) -> Plan:
        combined_meta = metadata or {}
        combined_meta.setdefault("budget", self.max_budget)
        combined_meta.setdefault("step_limit", self.max_steps)
        task = Task.create(task_spec, task_id=task_id, max_cycles=max_cycles, metadata=combined_meta)
        plan = plan_task(task)
        self._persist_plan(plan)
        state_bus.publish("status", {"kind": "autonomy_plan", "task_id": task.id, "plan": plan.to_dict()})

        step_counter = 0
        total_cost = 0.0
        for cycle in range(task.max_cycles):
            plan.cycle = cycle
            for step in plan.steps:
                if step.status == "done":
                    continue
                if step_counter >= task.step_limit or total_cost >= task.budget:
                    state_bus.publish(
                        "status",
                        {
                            "kind": "autonomy_budget_exhausted",
                            "task_id": task.id,
                            "steps": step_counter,
                            "cost": total_cost,
                        },
                    )
                    break
                evidence = self._execute_step(plan, step)
                verification = self._verify(plan.task.id, step, evidence)
                total_cost += 1.0
                step_counter += 1
                if verification.passed:
                    plan.mark_step(step.id, "done")
                else:
                    plan.mark_step(step.id, "failed")
                    reflection = self.reflector.produce(plan, step, verification)
                    self._record_reflection(task, step, reflection.patches, verification)
                    for patch in reflection.patches:
                        plan.add_patch(step.id, patch)
                        self._publish_patch(task, step, patch)
                    if reflection.next_steps:
                        plan.steps.extend(reflection.next_steps)
                        state_bus.publish(
                            "status", {"kind": "autonomy_plan", "task_id": task.id, "plan": plan.to_dict()}
                        )
                self._persist_plan(plan)
                if plan.is_complete:
                    break
            if plan.is_complete:
                break

        state_bus.publish(
            "status",
            {
                "kind": "autonomy_plan_complete",
                "task_id": task.id,
                "plan": plan.to_dict(),
            },
        )
        return plan

    def retry_step(self, task_id: str, step_id: str) -> Optional[Plan]:
        plan = self._load_plan(task_id)
        if not plan:
            return None
        target = next((step for step in plan.steps if step.id == step_id), None)
        if not target:
            return plan
        target.mark("pending")
        plan.updated_at = target.updated_at
        self._persist_plan(plan)
        evidence = self._execute_step(plan, target)
        verification = self._verify(plan.task.id, target, evidence)
        if verification.passed:
            plan.mark_step(target.id, "done")
        else:
            reflection = self.reflector.produce(plan, target, verification)
            for patch in reflection.patches:
                plan.add_patch(target.id, patch)
                self._publish_patch(plan.task, target, patch)
        self._persist_plan(plan)
        state_bus.publish("status", {"kind": "autonomy_plan", "task_id": task_id, "plan": plan.to_dict()})
        return plan

    def apply_patch(self, task_id: str, patch_id: str) -> bool:
        plan = self._load_plan(task_id)
        if not plan:
            return False
        patch = self._locate_patch(plan, patch_id)
        if not patch:
            return False
        return self._apply_patch_to_repo(patch)

    # ------------------------------------------------------------------
    def _execute_step(self, plan: Plan, step: Step) -> Evidence:
        log_path = self.root_dir / plan.task.id / "logs"
        log_path.mkdir(parents=True, exist_ok=True)
        step_log = (log_path / f"{step.id}.log").open("a", encoding="utf-8")

        def _log(message: str) -> None:
            step_log.write(message + "\n")
            state_bus.publish(
                "status",
                {
                    "kind": "autonomy_log",
                    "task_id": plan.task.id,
                    "step_id": step.id,
                    "message": message,
                },
            )

        try:
            evidence = self.executor.execute(plan.task, step, log_callback=_log)
            self._persist_evidence(plan.task.id, evidence)
            return evidence
        finally:
            step_log.close()

    def _verify(self, task_id: str, step: Step, evidence: Evidence) -> VerificationResult:
        verification = self.verifier.verify(step, evidence)
        state_bus.publish(
            "status",
            {
                "kind": "autonomy_verification",
                "task_id": task_id,
                "step_id": evidence.step_id,
                "passed": verification.passed,
                "issues": verification.issues,
            },
        )
        return verification

    def _record_reflection(self, task: Task, step: Step, patches: list[Patch], verification: VerificationResult) -> None:
        reflection_dir = self.root_dir / task.id / "reflections"
        reflection_dir.mkdir(parents=True, exist_ok=True)
        payload = {
            "step_id": step.id,
            "issues": verification.issues,
            "patches": [patch.to_dict() for patch in patches],
        }
        reflection_file = reflection_dir / f"{step.id}.json"
        reflection_file.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    def _publish_patch(self, task: Task, step: Step, patch: Patch) -> None:
        state_bus.publish(
            "status",
            {
                "kind": "autonomy_patch",
                "task_id": task.id,
                "step_id": step.id,
                "patch": patch.to_dict(),
            },
        )

    def _persist_plan(self, plan: Plan) -> None:
        plan_path = self.root_dir / plan.task.id / "plan.json"
        plan.save(plan_path)

    def _persist_evidence(self, task_id: str, evidence: Evidence) -> None:
        evidence_dir = self.root_dir / task_id / "evidence"
        evidence_dir.mkdir(parents=True, exist_ok=True)
        evidence_path = evidence_dir / f"{evidence.step_id}.json"
        evidence_path.write_text(json.dumps(evidence.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")

    def _load_plan(self, task_id: str) -> Optional[Plan]:
        plan_path = self.root_dir / task_id / "plan.json"
        if not plan_path.exists():
            return None
        return Plan.load(plan_path)

    def _locate_patch(self, plan: Plan, patch_id: str) -> Optional[Patch]:
        for patches in plan.patches.values():
            for patch in patches:
                if patch.id == patch_id:
                    return patch
        return None

    def _apply_patch_to_repo(self, patch: Patch) -> bool:
        patch_file = self.root_dir / f"{patch.id}.patch"
        patch_file.write_text(patch.diff, encoding="utf-8")
        import subprocess

        result = subprocess.run(["git", "apply", str(patch_file)], capture_output=True, text=True)
        if result.returncode != 0:
            logging.warning("Patch apply failed: %s", result.stderr)
            return False
        return True


AUTONOMY = AutonomousLoop()


def run_task(task_spec: str, *, task_id: Optional[str] = None, max_cycles: int = 3, metadata: Optional[dict] = None) -> Plan:
    return AUTONOMY.run(task_spec, task_id=task_id, max_cycles=max_cycles, metadata=metadata)


def run_task_worker(task_id: str, prompt: str, *, max_cycles: int = 3, metadata: Optional[dict] = None, task_type: str = "autonomy") -> Plan:  # noqa: ARG001
    return AUTONOMY.run(prompt, task_id=task_id, max_cycles=max_cycles, metadata=metadata)


def retry_step_worker(task_id: str, prompt: str, *, step_id: str, task_type: str = "autonomy_retry"):  # noqa: ARG001
    return AUTONOMY.retry_step(task_id, step_id)


def apply_patch_worker(task_id: str, prompt: str, *, patch_id: str, task_type: str = "autonomy_apply"):  # noqa: ARG001
    return AUTONOMY.apply_patch(task_id, patch_id)


__all__ = [
    "AUTONOMY",
    "AutonomousLoop",
    "run_task",
    "run_task_worker",
    "retry_step_worker",
    "apply_patch_worker",
]
