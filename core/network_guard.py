"""Network access guard for sandboxed execution."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from urllib.parse import urlparse
from typing import Dict, Set


ALLOWED_DOMAINS = {"pypi.org", "github.com", "localhost", "127.0.0.1"}


@dataclass
class NetworkGuard:
    """Tracks network allow-list with temporary overrides."""

    permanent: Set[str] = field(default_factory=lambda: set(ALLOWED_DOMAINS))
    temporary: Dict[str, datetime] = field(default_factory=dict)

    def is_allowed(self, url: str) -> bool:
        host = self._extract_host(url)
        if not host:
            return False
        if host in self.permanent:
            return True
        expiry = self.temporary.get(host)
        if expiry and expiry > datetime.utcnow():
            return True
        if host in self.temporary:
            del self.temporary[host]
        return False

    def grant_temporary(self, host: str, minutes: int = 10) -> None:
        self.temporary[host] = datetime.utcnow() + timedelta(minutes=minutes)

    def revoke(self, host: str) -> None:
        self.temporary.pop(host, None)

    def _extract_host(self, url: str) -> str | None:
        parsed = urlparse(url)
        if parsed.hostname:
            return parsed.hostname.lower()
        return url.lower() if url else None


NETWORK_GUARD = NetworkGuard()


__all__ = ["NETWORK_GUARD", "NetworkGuard"]
