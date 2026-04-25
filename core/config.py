"""Shared runtime configuration."""

from __future__ import annotations

import os
from pathlib import Path


def _load_dotenv() -> dict[str, str]:
    """Load simple KEY=VALUE pairs from a project-root .env file."""
    env_file = Path(__file__).resolve().parents[1] / ".env"
    if not env_file.exists():
        return {}

    values: dict[str, str] = {}
    for raw_line in env_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


_DOTENV = _load_dotenv()


def _get_setting(name: str, default: str | None = None) -> str | None:
    return os.getenv(name) or _DOTENV.get(name) or default


def get_database_config() -> dict[str, str | int]:
    """Read PostgreSQL connection settings from environment variables."""
    return {
        "database": _get_setting("DB_NAME", "nl2sql_finance"),
        "user": _get_setting("DB_USER", "postgres"),
        "password": _get_setting("DB_PASSWORD", "postgres"),
        "host": _get_setting("DB_HOST", "192.168.44.44"),
        "port": int(_get_setting("DB_PORT", "5432")),
    }


def get_llm_config() -> dict[str, str | None]:
    """Read OpenAI-compatible model settings from environment variables."""
    return {
        "api_key": _get_setting("OPENAI_API_KEY")
        or _get_setting("SILICONFLOW_API_KEY"),
        "base_url": _get_setting("OPENAI_BASE_URL")
        or _get_setting("SILICONFLOW_BASE_URL"),
        "model": _get_setting("OPENAI_MODEL")
        or _get_setting("SILICONFLOW_MODEL", "deepseek-ai/DeepSeek-V3"),
    }
