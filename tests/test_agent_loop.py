from core.agent.autonomy import AutonomousLoop
from core.agent.types import Evidence, VerificationResult


class DummyExecutor:
    def __init__(self):
        from core.tools import ToolRegistry

        self.registry = ToolRegistry()

    def execute(self, task, step, log_callback=None):
        return Evidence(step_id=step.id, ok=True, data={"stdout": "ok"}, logs=["ran"], artifacts=[])


class DummyVerifier:
    def verify(self, step, evidence):
        return VerificationResult(step_id=step.id, passed=True)


def test_autonomous_loop_persists_plan(tmp_path):
    loop = AutonomousLoop(root_dir=tmp_path / "autonomy")
    loop.executor = DummyExecutor()
    loop.verifier = DummyVerifier()
    plan = loop.run("Document the system", metadata={"workspace": str(tmp_path)})
    assert plan.steps
    assert (tmp_path / "autonomy" / plan.task.id / "plan.json").exists()
