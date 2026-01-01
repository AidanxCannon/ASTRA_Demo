"""Unified tool layer providing a consistent interface and registry."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class ToolError(Exception):
    """Structured error returned by tools."""

    code: str
    message: str
    detail: Optional[Dict[str, Any]] = None

    def __str__(self) -> str:  # pragma: no cover - convenience for logging
        return f"{self.code}: {self.message}"

    def to_dict(self) -> Dict[str, Any]:
        payload = {"code": self.code, "message": self.message}
        if self.detail:
            payload["detail"] = self.detail
        return payload


@dataclass
class ToolResult:
    """Normalized payload returned from tool invocations."""

    ok: bool
    data: Any = None
    logs: List[str] = field(default_factory=list)
    artifacts: List[str] = field(default_factory=list)
    error: Optional[ToolError] = None

    def to_dict(self) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "ok": self.ok,
            "data": self.data,
            "logs": list(self.logs),
            "artifacts": list(self.artifacts),
        }
        if self.error:
            payload["error"] = self.error.to_dict()
        return payload


class BaseTool(ABC):
    """Base class for all tools."""

    name: str = "tool"

    @abstractmethod
    def run(self, payload: Dict[str, Any]) -> ToolResult:
        """Execute the tool with the provided payload."""

    def _success(self, data: Any = None, logs: Optional[List[str]] = None, artifacts: Optional[List[str]] = None) -> ToolResult:
        return ToolResult(ok=True, data=data, logs=logs or [], artifacts=artifacts or [])

    def _failure(self, code: str, message: str, detail: Optional[Dict[str, Any]] = None, logs: Optional[List[str]] = None) -> ToolResult:
        return ToolResult(ok=False, data=None, logs=logs or [], artifacts=[], error=ToolError(code=code, message=message, detail=detail))


class ToolRegistry:
    """Simple registry to look up tool instances by name."""

    def __init__(self) -> None:
        self._registry: Dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        self._registry[tool.name] = tool

    def get(self, name: str) -> BaseTool:
        if name not in self._registry:
            raise KeyError(f"No tool registered as {name}")
        return self._registry[name]

    def available(self) -> List[str]:
        return sorted(self._registry.keys())


__all__ = ["ToolError", "ToolResult", "BaseTool", "ToolRegistry"]
