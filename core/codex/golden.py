"""Golden test generator for deterministic module hashes."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Iterable


class GoldenTestGenerator:
    def __init__(self, tests_root: Path | str = "tests/golden") -> None:
        self.tests_root = Path(tests_root)

    def ensure(self, module_paths: Iterable[str]) -> list[Path]:
        created: list[Path] = []
        for module in module_paths:
            path = Path(module)
            if not path.exists():
                continue
            content = path.read_text(encoding="utf-8")
            digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
            target = self.tests_root / f"test_{path.stem}_golden.py"
            target.parent.mkdir(parents=True, exist_ok=True)
            test_code = self._template(path, digest)
            target.write_text(test_code, encoding="utf-8")
            created.append(target)
        return created

    def _template(self, module_path: Path, digest: str) -> str:
        relative = module_path.as_posix()
        return f"""from pathlib import Path
import hashlib

def test_{module_path.stem}_golden():
    content = Path(r\"{relative}\").read_text(encoding="utf-8")
    assert hashlib.sha256(content.encode("utf-8")).hexdigest() == "{digest}"
"""


GOLDEN_GENERATOR = GoldenTestGenerator()


__all__ = ["GoldenTestGenerator", "GOLDEN_GENERATOR"]
