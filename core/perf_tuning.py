"""Performance tuning helpers for LLM calls and memory."""

MAX_CHAT_HISTORY = 8


def llm_call_params(task: str = "general") -> dict:
    if task == "code":
        return {"temperature": 0.2, "max_tokens": 800}
    if task in {"plan", "planning"}:
        return {"temperature": 0.3, "max_tokens": 600}
    return {"temperature": 0.5, "max_tokens": 500}
