"""High-level controller orchestrating ASTRA's Plan→Act→Observe→Reflect loop."""

from __future__ import annotations

import asyncio
import contextlib
import inspect
import logging
import multiprocessing
import os
import time
from typing import Any, Dict, List, Callable, Optional
import uuid
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, TimeoutError

multiprocessing.set_start_method("spawn", force=True)

from core import (
    actions,
    adaptive_memory,
    approval_hooks,  # noqa: F401 - side-effect subscription
    audit_logger,
    clarifier,
    conflict_resolver,
    memory,
    observer,
    planner,
    policy,
    task_queue,
    rollback_manager,
    runtime_control,
    state_bus,
    vision,
)
from core import skill_trainer
from core.skill_executor import run_skill
from core import skill_recommender
from core import progress_tracker, progress_monitor
from core import brain, selfheal
from core.creativity_controller import brainstorm, evaluate_concepts, select_best_concept, log_session
from core.innovation_engine import InnovationEngine
from core.innovation_supervisor import InnovationSupervisor
from core.emotion_simulation import update_mood
from core.reflector import evaluate_result, generate_new_strategy, record_reflection
from core.security_gate import SECURITY_GATE
from core.team_coordinator import assign_roles, distribute_tasks, integrate_results
from core.agent_manager import AGENT_MANAGER
from core.network_bus import get_channel_history
from core.deployment_engine import DEPLOYMENT_ENGINE
from core.deployment_supervisor import DEPLOYMENT_SUPERVISOR
from core.notifications import enqueue_toast
from core.reflection_engine import ReflectionEngine
from core.self_improvement_loop import SelfImprovementLoop
from core import selfheal
from core.trace import TRACER
from core.vision_pipeline import analyze_ui_and_console, capture_screen
from core.chat_manager import ChatManager
from core.memory_engine import MEMORY_ENGINE
from core.persistent_memory import MEMORY as PERSISTENT_MEMORY


SIMULATION_MODE = False
_EXECUTOR = ThreadPoolExecutor(max_workers=2)
SIMULATION_MODE = os.environ.get("SIMULATION_MODE", "").lower() in {"1", "true", "yes"}
_WORKER_POLL_INTERVAL = 0.2
_WORKER_TIMEOUT_SEC = 120.0
CHAT_MANAGER = ChatManager()


def _prepare_prompt(prompt: str, task_type: str) -> tuple[str, List[str]]:
    if task_type != "chat":
        return prompt, []
    payload = PERSISTENT_MEMORY.recall(prompt, k=3)
    snippets: List[str] = []
    blocks: List[str] = []
    facts = payload.get("facts", [])
    if facts:
        fact_lines = []
        for fact in facts:
            fact_lines.append(
                f"- {fact.get('key', '?')}: {fact.get('value', '')} "
                f"(source: {fact.get('source', 'n/a')}, conf={fact.get('confidence', 0.0):.2f})"
            )
        blocks.append("Known facts:\n" + "\n".join(fact_lines))
        snippets.extend(f"{fact.get('key', '?')}: {fact.get('value', '')}" for fact in facts)
    sessions = payload.get("sessions", [])
    if sessions:
        session_lines = [f"- [{row.get('chat_id', 'chat')}] {row.get('summary', '')}" for row in sessions]
        blocks.append("Related sessions:\n" + "\n".join(session_lines))
        snippets.extend(row.get("summary", "") for row in sessions)
    if not blocks:
        return prompt, []
    enriched = f"{prompt.strip()}\n\nContext memory:\n" + "\n\n".join(blocks)
    return enriched, snippets


def _record_chat_memory(chat_id: str) -> None:
    if not chat_id:
        return
    try:
        chat = CHAT_MANAGER.load_chat(chat_id)
    except FileNotFoundError:
        return
    MEMORY_ENGINE.summarize_chat(chat)
    PERSISTENT_MEMORY.store_session_summary(chat_id, chat.get("messages", []))


def handle_goal(goal: str, task_id: str | None = None, *, budget: float | None = None, step_limit: int | None = None) -> List[Dict]:
    """Run ASTRA's autonomous cycle for a given goal with live oversight controls."""
    if not goal:
        return []
    if SIMULATION_MODE:
        logging.info("Skipping model calls; running in simulation dry-run.")
    if not SIMULATION_MODE:
        if _needs_multi_agent(goal):
            _run_multi_agent(goal)
            return []
        if _needs_innovation(goal):
            _run_innovation_pipeline(goal)
            return []
        if _maybe_run_existing_skill(goal):
            return []

    task_id = task_id or f"task-{uuid.uuid4().hex[:8]}"
    plan = _build_simulated_plan(goal) if SIMULATION_MODE else planner.create_plan(goal, metadata={"budget": budget, "step_limit": step_limit})
    planner.save_plan(plan, name=f"{task_id}.json")
    runtime_control.replace_goal(task_id, goal)
    runtime_control.update_progress(
        task_id, None, {"completed": 0, "total": len(plan), "percent": 0.0, "task_id": task_id}
    )
    state_bus.publish("status", {"task_id": task_id, "state": "running", "goal": goal, "total_steps": len(plan)})
    enqueue_toast(f"Plan created for {task_id} with {len(plan)} steps.")
    audit_logger.log_plan_created({"task_id": task_id, "goal": goal, "steps": len(plan)})
    TRACER.start_session(task_id)
    rollback_snapshot = None
    if not SIMULATION_MODE:
        rollback_snapshot = rollback_manager.snapshot_before(task_id)
        state_bus.publish(
            "status",
            {"task_id": task_id, "event": "snapshot_created", "path": str(rollback_snapshot)},
        )

    session_log = [{"role": "user", "message": goal}]
    completed = True
    step_index = 0
    try:
        while step_index < len(plan):
            step = plan[step_index]
            description = step.get("description", "").strip()
            task_queue.add_pending(description)
            if not SIMULATION_MODE and vision.advise_if_off_course(description):
                print(f"⚠️ Action '{description}' seems off-vision. Consider revising goal.")
            runtime_control.update_progress(
                task_id,
                step.get("id"),
                {
                    "completed": step_index,
                    "total": len(plan),
                    "percent": (step_index / max(1, len(plan))) * 100,
                    "task_id": task_id,
                },
            )
            _wait_if_paused(task_id)
            plan = _apply_injected_instructions(task_id, plan, step_index, step)
            TRACER.add_thought(step["id"], f"Preparing to execute: {description}")
            print(f"Acting on {step['id']}: {description}")

            try:
                TRACER.add_action(step["id"], description)
                if SIMULATION_MODE:
                    action_outcome = _simulate_action(description, step_index)
                else:
                    action_outcome = _run_real_action(description)
            except Exception as exc:  # pragma: no cover - runtime safeguard
                action_outcome = {"result": str(exc), "summary": str(exc), "success": False}
            result = action_outcome["result"]
            if not SIMULATION_MODE and isinstance(result, dict):
                _trace_real_outputs(step["id"], result)

            if SIMULATION_MODE:
                observation = {
                    "summary": action_outcome["summary"],
                    "explanation": f"Simulated observation for {description}",
                    "verdict": "success",
                }
            else:
                observation = observer.observe(result)
            verdict = observation["verdict"]
            symbol = {"success": "[OK]", "retry": "[RETRY]", "fail": "[FAIL]"}.get(verdict, "[INFO]")
            print(f"{symbol} {step['id']} -> {observation['explanation']}")
            TRACER.add_observation(step["id"], observation["explanation"])
            TRACER.add_decision(step["id"], verdict)
            audit_logger.log_action_executed(
                {"task_id": task_id, "step_id": step["id"], "description": description, "verdict": verdict}
            )

            if not SIMULATION_MODE:
                memory.remember(
                    observation["summary"],
                    {"goal": goal, "step_id": step["id"], "verdict": verdict},
                )
                try:
                    adaptive_memory.store_interaction(description, action_outcome["summary"], [goal])
                except Exception:
                    pass
                eval_feedback = evaluate_result(result)
            else:
                eval_feedback = "Simulated result"
            record_reflection(goal, eval_feedback)
            update_mood(verdict)
            session_log.append(
                {
                    "role": "assistant",
                    "message": f"{step['id']}: {description}\nOutcome: {action_outcome['summary']}",
                }
            )
            audit_logger.log_result_observed(
                {
                    "task_id": task_id,
                    "step_id": step["id"],
                    "observation": observation["summary"],
                    "verdict": verdict,
                }
            )

            if verdict == "retry":
                strategy = generate_new_strategy(goal, description)
                plan = conflict_resolver.commit_resolution(
                    task_id,
                    plan,
                    conflict_resolver.propose_resolution(step, strategy),
                    insert_after=step_index,
                )
            elif verdict == "fail":
                completed = False
                plan = conflict_resolver.commit_resolution(
                    task_id,
                    plan,
                    conflict_resolver.propose_resolution(step, observation["explanation"]),
                    insert_after=step_index,
                )
            try:
                _persist_active_plan(task_id, plan)
                if not SIMULATION_MODE:
                    _maybe_request_clarification(task_id, step, description)
            finally:
                task_queue.complete(description)
            step_index += 1
    finally:
        TRACER.end_session()

    runtime_control.update_progress(
        task_id,
        None,
        {"completed": len(plan), "total": len(plan), "percent": 100.0, "task_id": task_id},
    )
    state_bus.publish("status", {"task_id": task_id, "state": "completed", "goal": goal, "total_steps": len(plan)})
    audit_logger.append("task_completed", {"task_id": task_id, "completed": completed})

    if completed:
        try:
            skill_trainer.record_new_skill(session_log)
        except Exception:
            pass

    reflection_engine = ReflectionEngine()
    reflection = reflection_engine.generate_reflection(task_id, goal)
    reflection_engine.store_reflection(task_id, reflection)
    state_bus.publish("reflection", {"task_id": task_id, "reflection": reflection})

    loop = SelfImprovementLoop()
    if loop.should_run():
        loop.run()

    return plan


def _maybe_run_existing_skill(goal: str) -> bool:
    try:
        recommendations = skill_recommender.recommend_skills(goal)
    except Exception:
        return False
    if not recommendations:
        return False
    best = recommendations[0]
    if best["score"] < 0.85:
        return False
    reply = input(
        f"I already know how to do this via skill '{best['name']}'. Run existing skill? (y/N): "
    ).strip().lower()
    if reply != "y":
        return False
    result = run_skill(best["name"])
    print(result["summary"])
    return result.get("success", False)


def _needs_multi_agent(goal: str) -> bool:
    keywords = ("research", "build", "test", "document")
    lowered = goal.lower()
    return sum(1 for keyword in keywords if keyword in lowered) >= 2


def _run_multi_agent(goal: str) -> None:
    roles = assign_roles(goal)
    tasks = distribute_tasks(goal)
    agent_ids = []
    for role in roles:
        agent_goal = tasks.get(role, goal)
        agent_id = AGENT_MANAGER.spawn_agent(role, agent_goal)
        if agent_id:
            agent_ids.append(agent_id)
    time.sleep(5)
    results = get_channel_history("results", limit=20)
    integrated = integrate_results(results)
    for agent_id in agent_ids:
        AGENT_MANAGER.terminate_agent(agent_id)
    project_dir = Path("astra_lab/projects") / f"team_{uuid.uuid4().hex[:6]}"
    project_dir.mkdir(parents=True, exist_ok=True)
    (project_dir / "summary.txt").write_text(integrated, encoding="utf-8")
    DEPLOYMENT_ENGINE.prepare_environment(project_dir)
    DEPLOYMENT_ENGINE.build_artifacts("zip")
    DEPLOYMENT_SUPERVISOR.process_plan("local")


def _needs_innovation(goal: str) -> bool:
    lowered = goal.lower()
    return "create new system" in lowered or "improve astra" in lowered


def _run_innovation_pipeline(goal: str) -> None:
    concepts = brainstorm(goal)
    scored = evaluate_concepts(concepts)
    best = select_best_concept(scored)
    log_session(goal, concepts, scored, best)
    engine = InnovationEngine()
    project_info = engine.run(best or goal)
    supervisor = InnovationSupervisor()
    supervisor.process_proposal(Path(project_info["project_path"]))


def _wait_if_paused(task_id: str) -> None:
    while True:
        status = runtime_control.get_status(task_id)
        if status.get("state") == "paused" or status.get("pause_requested"):
            time.sleep(0.5)
            continue
        break


def _apply_injected_instructions(
    task_id: str,
    plan: List[Dict[str, Any]],
    step_index: int,
    current_step: Dict[str, Any],
) -> List[Dict[str, Any]]:
    while True:
        instruction = runtime_control.pop_instruction(task_id)
        if not instruction:
            break
        text = instruction.get("text", "")
        if not text:
            continue
        resolution = conflict_resolver.propose_resolution(current_step, text)
        plan = conflict_resolver.commit_resolution(task_id, plan, resolution, insert_after=step_index)
        TRACER.add_decision(current_step["id"], f"Injected override: {text}")
    return plan


def _build_simulated_plan(goal: str) -> List[Dict[str, Any]]:
    return [
        {"id": f"sim-{index}", "description": description}
        for index, description in enumerate(
            [
                f"Understand goal: {goal}",
                "Outline the key steps",
                "Produce final simulated result",
            ],
            start=1,
        )
    ]


def _simulate_action(description: str, index: int) -> Dict[str, Any]:
    sim_result = {
        "success": True,
        "stdout": f"Simulated output {index}",
        "description": description,
    }
    return {
        "result": sim_result,
        "summary": f"Simulated completion of '{description}'",
        "success": True,
    }


def _run_real_action(description: str) -> Dict[str, Any]:
    if SIMULATION_MODE:
        return _simulate_action(description, 0)
    gate_result = SECURITY_GATE.execute_with_gate(description)
    summary = actions.summarize_action(gate_result)
    return {
        "tool": "sandbox",
        "result": gate_result,
        "summary": summary,
    }


def _trace_real_outputs(step_id: str, result: Dict[str, Any]) -> None:
    approval_id = result.get("approval_id", "n/a")
    stdout = (result.get("stdout") or "").strip()
    stderr = (result.get("stderr") or "").strip()
    TRACER.add_thought(
        step_id,
        f"[approval {approval_id}] STDOUT: {(stdout[:200] + '...') if len(stdout) > 200 else stdout or '∅'}",
    )
    if stderr:
        TRACER.add_thought(
            step_id,
            f"[approval {approval_id}] STDERR: {(stderr[:200] + '...') if len(stderr) > 200 else stderr}",
        )


def inspect_current_ui() -> dict:
    path = capture_screen("ui")
    return analyze_ui_and_console(path)


def stream_chat_response(task_id: str, prompt: str, task_type: str = "general") -> str:
    return asyncio.run(_stream_chat_response_async(task_id, prompt, task_type))


async def _stream_chat_response_async(task_id: str, prompt: str, task_type: str) -> str:
    """Async streaming wrapper with heartbeat + watchdog."""
    progress_tracker.start(task_id, prompt)
    prompt_for_model, _ = _prepare_prompt(prompt, task_type)
    state_bus.publish("stream_update", {"task_id": task_id, "text": "", "status": "start"})
    state_bus.publish("heartbeat", {"task_id": task_id, "percent": 0, "status": "start"})

    response_parts: List[str] = []
    completed_tokens = 0
    last_update = time.time()
    stall_flag = False
    failure_status: str | None = None

    async def watchdog() -> None:
        nonlocal stall_flag
        while True:
            await asyncio.sleep(1)
            if time.time() - last_update > 5:
                stall_flag = True
                state_bus.publish("heartbeat", {"task_id": task_id, "percent": -1, "status": "stalled"})

    watchdog_task = asyncio.create_task(watchdog())
    try:
        async for event in brain.stream_chat_response(prompt_for_model, task=task_type, task_id=task_id):
            status = event.get("status", "streaming")
            token = event.get("partial", "")
            last_update = time.time()
            if stall_flag and status == "streaming":
                stall_flag = False

            if status == "streaming" and token:
                response_parts.append(token)
                completed_tokens += 1
                progress_tracker.bump(task_id, len(token))
                state_bus.publish(
                    "stream_update",
                    {"task_id": task_id, "text": token, "status": "streaming"},
                )
                state_bus.stream_chunk(task_id, token)
                print("DEBUG CONTROLLER STREAMING:", token)
                state_bus.publish(
                    "heartbeat",
                    {
                        "task_id": task_id,
                        "percent": min(95, completed_tokens % 100),
                        "status": "working",
                    },
                )
                continue

            if status in {"timeout", "error", "connection_error"}:
                failure_status = status
                state_bus.publish(
                    "stream_update",
                    {"task_id": task_id, "text": f"\n[⚠️ {status}] ", "status": status},
                )
                state_bus.stream_chunk(task_id, f"\n[⚠️ {status}] ")
                state_bus.publish(
                    "heartbeat",
                    {"task_id": task_id, "percent": -1, "status": status},
                )
                break

            if status == "stalled":
                state_bus.publish(
                    "heartbeat",
                    {"task_id": task_id, "percent": -1, "status": "stalled"},
                )
                state_bus.stream_chunk(task_id, "\n[⚠️ Stream stalled]\n")
            if status == "complete":
                state_bus.publish(
                    "heartbeat",
                    {"task_id": task_id, "percent": 98, "status": "complete"},
                )
            if status == "flushed" and not token:
                state_bus.publish(
                    "stream_update",
                    {"task_id": task_id, "text": "\n[✅ Output finalized.]\n", "status": "flushed"},
                )
    finally:
        watchdog_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await watchdog_task

    progress_tracker.finish(task_id)
    if not response_parts:
        warning_text = "\n[⚠️ No content received from model.]\n"
        state_bus.publish(
            "stream_update",
            {"task_id": task_id, "text": warning_text, "status": failure_status or "error"},
        )
        state_bus.stream_chunk(task_id, warning_text)
    state_bus.publish("stream_update", {"task_id": task_id, "text": "", "status": "done"})
    state_bus.stream_complete(task_id)
    state_bus.publish("stream_complete", {"task_id": task_id})
    final_text = "".join(response_parts)
    if task_type == "chat" and task_id and final_text.strip():
        CHAT_MANAGER.append_message(task_id, "astra", final_text)
        _record_chat_memory(task_id)
    state_bus.publish(
        "task_complete",
        {"task_id": task_id, "final": final_text, "status": "complete" if final_text else "partial"},
    )
    state_bus.publish("heartbeat", {"task_id": task_id, "percent": 100, "status": "idle"})
    return final_text or ""


def run_task_async(
    prompt: str,
    callback: Optional[Callable[[Any], None]] = None,
    *,
    task_type: str = "general",
    model: str | None = None,
    worker: Optional[Callable[..., Any]] = None,
    worker_kwargs: Optional[Dict[str, Any]] = None,
) -> None:
    future = _EXECUTOR.submit(
        _run_task_worker,
        prompt,
        task_type,
        model,
        worker,
        worker_kwargs or {},
    )

    def _done(_):
        try:
            result = future.result(timeout=5)
        except TimeoutError as exc:
            logging.error("Task async timeout: %s", exc)
            selfheal.log_issue(exc, context={"stage": "_done", "type": "timeout"})
            suggestion = selfheal.generate_fix_suggestion(exc)
            selfheal.offer_fix(suggestion)
            result = f"[SelfHeal Triggered: {suggestion['description']}]"
        except Exception as exc:
            logging.exception("Task async failure")
            selfheal.log_issue(exc, context={"stage": "_done"})
            suggestion = selfheal.generate_fix_suggestion(exc)
            selfheal.offer_fix(suggestion)
            result = f"[SelfHeal Triggered: {suggestion['description']}]"
        if callback:
            callback(result)

    future.add_done_callback(_done)


def safe_call(func: Callable[..., Any], *args, **kwargs) -> Any:
    import logging

    try:
        sig = inspect.signature(func)
        positional_names = list(sig.parameters.keys())[: len(args)]
        cleaned = {k: v for k, v in kwargs.items() if k not in positional_names}
        valid = {k: v for k, v in cleaned.items() if k in sig.parameters}
        return func(*args, **valid)
    except Exception as exc:
        logging.error("[SafeCall] Function call failed for %s: %s", func.__name__, exc)
        selfheal.log_issue(exc, context={"func": func.__name__, "args": args, "kwargs": kwargs})
        suggestion = selfheal.generate_fix_suggestion(exc)
        selfheal.offer_fix(suggestion)
        raise


def _run_task_worker(
    prompt: str,
    task_type: str,
    model: str | None,
    worker: Optional[Callable[..., Any]],
    worker_kwargs: Dict[str, Any],
) -> Any:
    from core import brain

    task_id = worker_kwargs.get("task_id")
    is_stream_worker = worker is stream_chat_response
    should_capture_user = (
        task_type == "chat" and is_stream_worker and task_id and isinstance(prompt, str) and prompt.strip()
    )

    if should_capture_user:
        CHAT_MANAGER.append_message(task_id, "user", prompt)

    def _invoke() -> Any:
        if worker:
            call_kwargs = dict(worker_kwargs)
            positional: List[Any] = []
            if "task_id" in call_kwargs:
                positional.append(call_kwargs.pop("task_id"))
            positional.append(prompt)
            return safe_call(worker, *positional, task_type=task_type, **call_kwargs)
        return brain.think(prompt, task_type=task_type, model=model)

    if task_id and not is_stream_worker:
        progress_monitor.start(task_id)

    started = time.time()
    status = "complete"
    try:
        with ThreadPoolExecutor(max_workers=1) as watcher:
            future = watcher.submit(_invoke)
            while True:
                try:
                    return future.result(timeout=_WORKER_POLL_INTERVAL)
                except TimeoutError:
                    if task_id and not is_stream_worker:
                        progress_monitor.tick(task_id)
                    if time.time() - started >= _WORKER_TIMEOUT_SEC:
                        future.cancel()
                        raise
    except TimeoutError as exc:
        status = "timeout"
        logging.warning("[Controller] Worker timeout (task=%s)", task_type)
        selfheal.log_issue(exc, context={"stage": "worker_timeout", "task_type": task_type, "task_id": task_id})
        suggestion = selfheal.generate_fix_suggestion(exc)
        selfheal.offer_fix(suggestion)
        return {"error": "Worker timeout, partial output may be available."}
    except Exception as exc:
        status = "error"
        selfheal.log_issue(exc, context={"stage": "worker_run", "task_type": task_type, "task_id": task_id})
        raise
    finally:
        if task_id and not is_stream_worker:
            progress_monitor.finish(task_id, status=status)


def _maybe_request_clarification(task_id: str, step: Dict[str, Any], context_text: str) -> None:
    if SIMULATION_MODE:
        return
    if not clarifier.needs_clarification(context_text):
        return
    questions = clarifier.build_clarifying_questions(context_text)
    summary = f"Clarification needed for {step.get('id', 'step')}."
    runtime_control.pause(task_id)
    enqueue_toast(summary)
    state_bus.publish(
        "status",
        {"task_id": task_id, "event": "clarification_needed", "questions": questions, "summary": summary},
    )
    answers, already_recorded = _await_clarification_answers(task_id, questions)
    if answers and not already_recorded:
        clarifier.integrate_answers(task_id, answers)
    runtime_control.resume(task_id)


def _await_clarification_answers(
    task_id: str, questions: List[str], timeout: int = 180
) -> tuple[List[Dict[str, str]], bool]:
    baseline = len(runtime_control.get_status(task_id).get("clarifications", []))
    deadline = time.time() + timeout
    while time.time() < deadline:
        updated = runtime_control.get_status(task_id).get("clarifications", [])
        if len(updated) > baseline:
            return updated[baseline:], True
        time.sleep(1)
    answers: List[Dict[str, str]] = []
    for question in questions:
        reply = input(f"{question}\n> ").strip()
        if reply:
            answers.append({question: reply})
    return answers, False


def _persist_active_plan(task_id: str, plan: List[Dict[str, Any]]) -> None:
    planner.save_plan(plan, name=f"{task_id}.json")


__all__ = ["handle_goal", "inspect_current_ui", "run_task_async"]
