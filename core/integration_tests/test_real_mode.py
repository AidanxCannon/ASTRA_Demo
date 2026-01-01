"""Integration test for real-mode scaffolding."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import asyncio
import pytest

from core import controller
from core.file_guard import safe_write
from core.sandbox import SANDBOX, SANDBOX_BASE
from core.security_gate import SECURITY_GATE


@pytest.mark.timeout(10)
def test_real_mode_basics(monkeypatch):
    controller.SIMULATION_MODE = False
    SECURITY_GATE.set_auto_mode(True)

    result = SANDBOX.run("echo ASTRA test")
    assert result["returncode"] == 0

    real_cmd = "dir"
    gate_result = SECURITY_GATE.execute_with_gate(real_cmd)
    assert gate_result["returncode"] == 0

    target = safe_write("demo.txt", "hi")
    assert str(target).startswith(str(SANDBOX_BASE.resolve()))
    assert target.exists()

    SECURITY_GATE.set_auto_mode(False)


@pytest.mark.timeout(5)
def test_asyncio_cleanup():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    async def short_task():
        await asyncio.sleep(0.1)
        return 42

    result = loop.run_until_complete(short_task())
    assert result == 42
    loop.close()
