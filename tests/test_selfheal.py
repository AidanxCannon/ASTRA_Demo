"""Ensure the test environment self-heals before other tests run."""

import pytest

from core.selfheal import heal_environment, LOG_PATH

pytestmark = pytest.mark.run(order=0)


def test_heal_environment_runs():
    heal_environment()
    assert LOG_PATH.exists()
    assert "Environment healed" in LOG_PATH.read_text(encoding="utf-8")
