"""Secrets manager that prevents sensitive values from appearing in logs."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, Iterable


class SecretsManager:
    def __init__(self) -> None:
        self._secrets: Dict[str, str] = {}

    def register(self, name: str, value: str) -> None:
        if not value:
            return
        self._secrets[name] = value

    def register_from_env(self, keys: Iterable[str]) -> None:
        for key in keys:
            value = os.environ.get(key)
            if value:
                self.register(key, value)

    def redact(self, text: str | None) -> str:
        if not text:
            return ""
        result = text
        for secret in self._secrets.values():
            if secret:
                result = result.replace(secret, "***")
        return result


SECRETS = SecretsManager()


__all__ = ["SECRETS", "SecretsManager"]
