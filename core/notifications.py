"""Local notification helpers for ASTRA."""

from __future__ import annotations

from collections import deque
from datetime import datetime
from typing import Any, Callable, Deque, Dict, Optional

from core import state_bus

try:  # pragma: no cover - optional dependency
    from plyer import notification as plyer_notification
except ImportError:  # pragma: no cover
    plyer_notification = None

try:  # pragma: no cover - optional dependency
    from win10toast import ToastNotifier
except ImportError:  # pragma: no cover
    ToastNotifier = None
    print("[Notice] Toast notifications disabled: win10toast not available.")

_TOASTER = ToastNotifier() if "ToastNotifier" in globals() and ToastNotifier else None
_TOASTS: Deque[Dict[str, Any]] = deque(maxlen=200)


def send_desktop_notification(title: str, body: str) -> None:
    """Send an OS-level notification if supported on this device."""
    if plyer_notification:
        plyer_notification.notify(title=title, message=body, timeout=6)
        return
    if _TOASTER:
        _TOASTER.show_toast(title, body, duration=6, threaded=True)
        return
    # Fallback: publish toasts into the status bus
    enqueue_toast(f"{title}: {body}")


def enqueue_toast(message: str) -> Dict[str, Any]:
    """Queue a toast message for GUI surfaces."""
    entry = {"timestamp": datetime.utcnow().isoformat(), "message": message}
    _TOASTS.append(entry)
    state_bus.publish("status", {"event": "toast", "toast": entry})
    return entry


def get_toasts(tail: int = 50) -> list[Dict[str, Any]]:
    return list(_TOASTS)[-tail:]


def notify_on(
    event_type: str,
    predicate: Optional[Callable[[Dict[str, Any]], bool]] = None,
    topic: str = "audit",
) -> Callable[[Dict[str, Any]], None]:
    """Subscribe to state bus events and trigger a desktop notification."""

    def _listener(entry: Dict[str, Any]) -> None:
        payload = entry.get("data", {})
        if not isinstance(payload, dict):
            return
        matches = (
            payload.get("event_type") == event_type
            or payload.get("type") == event_type
            or payload.get("event") == event_type
        )
        if not matches:
            return
        if predicate and not predicate(payload):
            return
        title = f"ASTRA {event_type.title()}"
        body = payload.get("payload") or payload.get("details") or str(payload)
        send_desktop_notification(title, body)

    state_bus.subscribe(topic, _listener)
    return _listener


__all__ = ["send_desktop_notification", "enqueue_toast", "get_toasts", "notify_on"]
