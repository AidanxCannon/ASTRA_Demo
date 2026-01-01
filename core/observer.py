"""Observer module that evaluates executor results."""

from __future__ import annotations

from typing import Dict

from core import brain


def observe(result: Dict[str, str]) -> Dict[str, str]:
    """Summarize executor output and request a verdict from the brain."""
    summary = _summarize_result(result)
    prompt = (
        "You are ASTRA's observer. Given the following summary of stdout/stderr, "
        "determine whether the task succeeded, should be retried, or failed. "
        "Respond on a single line using the format 'verdict: <success|retry|fail>; "
        "reason: <short explanation>'.\n"
        f"Summary:\n{summary}"
    )
    response = brain.think(prompt, task_type="evaluation", model="phi3:3.8b")
    verdict, explanation = _parse_verdict(response)
    return {"verdict": verdict, "explanation": explanation, "summary": summary}


def _summarize_result(result: Dict[str, str]) -> str:
    stdout = (result.get("stdout") or "").strip()
    stderr = (result.get("stderr") or "").strip()
    stdout_summary = stdout[:400] + ("..." if len(stdout) > 400 else "")
    stderr_summary = stderr[:400] + ("..." if len(stderr) > 400 else "")
    return f"STDOUT: {stdout_summary or '∅'}\nSTDERR: {stderr_summary or '∅'}"


def _parse_verdict(response: str) -> tuple[str, str]:
    lowered = response.lower()
    if "fail" in lowered:
        verdict = "fail"
    elif "retry" in lowered:
        verdict = "retry"
    else:
        verdict = "success"

    if "reason:" in lowered:
        explanation = response.split("reason:", 1)[1].strip()
    elif ":" in response:
        explanation = response.split(":", 1)[1].strip()
    else:
        explanation = response.strip()
    return verdict, explanation


__all__ = ["observe"]

