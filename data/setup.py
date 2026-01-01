"""Utility module that prepares ASTRA's data directories on import."""

from pathlib import Path

try:  # pragma: no cover - optional dependency
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    load_dotenv = None


ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data"
WORKSPACE_DIR = ROOT_DIR / "workspace"
LAB_DIR = ROOT_DIR / "astra_lab"
AGENTS_DIR = ROOT_DIR / "agents"

REQUIRED_DIRECTORIES = [
    DATA_DIR / "logs",
    DATA_DIR / "logs" / "trace",
    DATA_DIR / "logs" / "audit",
    DATA_DIR / "memory",
    DATA_DIR / "screenshots",
    DATA_DIR / "plans",
    DATA_DIR / "skills",
    DATA_DIR / "knowledge_base",
    DATA_DIR / "config",
    DATA_DIR / "projects",
    DATA_DIR / "reflections",
    DATA_DIR / "reports",
    WORKSPACE_DIR,
    LAB_DIR / "projects",
    LAB_DIR / "skills_proposed",
    LAB_DIR / "reports",
    AGENTS_DIR,
    ROOT_DIR / "core" / "agent_roles",
    ROOT_DIR / "agents",
]


def ensure_directories() -> None:
    """Create all directories required by ASTRA."""
    for directory in REQUIRED_DIRECTORIES:
        directory.mkdir(parents=True, exist_ok=True)


def _load_env() -> None:
    if load_dotenv is None:
        return
    env_path = ROOT_DIR / ".env"
    if env_path.exists():
        load_dotenv(env_path, override=False)


# Execute on import so every module can rely on directories and env vars.
_load_env()
ensure_directories()
