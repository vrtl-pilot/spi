"""Configuration loading for the AI coding agent POC."""

from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

try:  # pragma: no cover - optional dependency
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover

    def load_dotenv(*_args, **_kwargs):  # type: ignore[no-redef]
        return False


@dataclass(frozen=True)
class GitConfig:
    repository_url: str
    branch: str
    target_folder: str
    work_dir: Path
    auth_method: str = "ssh"
    username: str | None = None
    password: str | None = None
    ssh_key_path: str | None = None


@dataclass(frozen=True)
class LLMConfig:
    base_url: str
    api_key: str | None
    model: str
    temperature: float
    max_context_length: int


@dataclass(frozen=True)
class AgentConfig:
    git: GitConfig
    llm: LLMConfig
    feature_branch: str = "feature/ai-agent-update"


def load_env(path: str | Path | None = None) -> None:
    """Load environment variables from a .env file if present."""
    load_dotenv(dotenv_path=path)


def _getenv(key: str, default: str | None = None) -> str | None:
    return os.getenv(key, default)


def _default_work_dir() -> Path:
    """Return a temporary working directory for isolated repo operations."""
    return Path(tempfile.mkdtemp(prefix="ai_agent_work_"))


def load_config(workspace_root: str | Path) -> AgentConfig:
    """Build an AgentConfig from environment variables.

    The agent operates in an isolated temporary working folder (``work_dir``)
    instead of inside the source repository root, simulating a real scenario
    where the repo is cloned elsewhere, modified, and pushed back.
    """
    git_config = GitConfig(
        repository_url=_getenv("GIT_REPOSITORY_URL", "") or "",
        branch=_getenv("GIT_BRANCH", "main") or "main",
        target_folder=_getenv("GIT_TARGET_FOLDER", "spi_poc2") or "spi_poc2",
        work_dir=_default_work_dir(),
        auth_method=_getenv("GIT_AUTH_METHOD", "ssh") or "ssh",
        username=_getenv("GIT_USERNAME"),
        password=_getenv("GIT_PASSWORD"),
        ssh_key_path=_getenv("GIT_SSH_KEY_PATH"),
    )

    llm_config = LLMConfig(
        base_url=_getenv("LLM_BASE_URL", "http://localhost:11434/v1") or "http://localhost:11434/v1",
        api_key=_getenv("LLM_API_KEY"),
        model=_getenv("LLM_MODEL", "gpt-3.5-turbo") or "gpt-3.5-turbo",
        temperature=float(_getenv("LLM_TEMPERATURE", "0.1") or 0.1),
        max_context_length=int(_getenv("LLM_MAX_CONTEXT_LENGTH", "4096") or 4096),
    )

    if not git_config.repository_url:
        raise ValueError(
            "GIT_REPOSITORY_URL is not set. Copy .env.example to .env and fill in "
            "GIT_REPOSITORY_URL."
        )

    return AgentConfig(
        git=git_config,
        llm=llm_config,
    )
