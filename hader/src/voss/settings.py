from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field, ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from voss.pathing import PathResolver


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return data or {}


class AppConfig(BaseModel):
    name: str = "voss"
    env: str = "dev"
    log_level: str = "INFO"
    timezone: str = "Asia/Shanghai"
    locale: str = "zh-CN"


class LLMConfig(BaseModel):
    provider: str = "openai_compatible"
    model: str = "deepseek-v4-pro"
    base_url: str = "https://api.deepseek.com"
    api_key_env: str = "DEEPSEEK_API_KEY"
    # 运行时显式配置密钥优先，环境变量兜底。
    api_key: str | None = None
    temperature: float = 0.2
    timeout_sec: int = 60

    @field_validator("temperature")
    @classmethod
    def validate_temperature(cls, value: float) -> float:
        if value < 0 or value > 2:
            raise ValueError("temperature must be in [0, 2]")
        return value


class PromptConfig(BaseModel):
    system_prompt_path: str
    handoff_template_path: str
    enforce_dual_output: bool = True
    max_clarification_rounds: int = 3
    default_language: str = "zh-CN"


class GuardrailConfig(BaseModel):
    require_authorization: bool = True
    refuse_destructive_intent: bool = True
    refuse_privacy_theft: bool = True
    refusal_text: str


class VectorStoreConfig(BaseModel):
    backend: str = "memory"
    collection: str = "edu_pentest_knowledge"
    top_k: int = 5
    embedding_provider: str = "mock"


class AgentBusConfig(BaseModel):
    backend: str = "in_memory"
    topic_prefix: str = "pentest.scope"
    request_timeout_sec: int = 30


class StateStoreConfig(BaseModel):
    backend: str = "local_file"
    session_dir: str = ".runtime/sessions"
    event_log_path: str = ".runtime/events.jsonl"


class CLIConfig(BaseModel):
    mode: str = "codex_style"
    interactive_default: bool = True
    quick_commands: list[str] = Field(default_factory=list)


class OutputConfig(BaseModel):
    emit_markdown: bool = True
    emit_yaml: bool = True
    yaml_block_name: str = "handoff"


class AppSettings(BaseModel):
    app: AppConfig
    llm: LLMConfig
    prompt: PromptConfig
    guardrails: GuardrailConfig
    vectorstore: VectorStoreConfig
    agent_bus: AgentBusConfig
    state_store: StateStoreConfig
    cli: CLIConfig
    output: OutputConfig


class EnvOverrides(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    APP_ENV: str | None = None
    LOG_LEVEL: str | None = None
    DEEPSEEK_BASE_URL: str | None = None
    DEEPSEEK_API_KEY: str | None = None
    OPENAI_BASE_URL: str | None = None
    OPENAI_API_KEY: str | None = None
    VECTORSTORE_BACKEND: str | None = None
    AGENT_BUS_BACKEND: str | None = None
    STATE_STORE_BACKEND: str | None = None


def _apply_env_overrides(config: dict[str, Any], env: EnvOverrides) -> dict[str, Any]:
    updated = dict(config)
    # 配置优先级：base/app.<env>.yaml < .env < process env
    if env.APP_ENV:
        updated.setdefault("app", {})["env"] = env.APP_ENV
    if env.LOG_LEVEL:
        updated.setdefault("app", {})["log_level"] = env.LOG_LEVEL
    if env.DEEPSEEK_BASE_URL:
        updated.setdefault("llm", {})["base_url"] = env.DEEPSEEK_BASE_URL
    if env.OPENAI_BASE_URL:
        updated.setdefault("llm", {})["base_url"] = env.OPENAI_BASE_URL
    if env.DEEPSEEK_API_KEY:
        updated.setdefault("llm", {})["api_key_env"] = "DEEPSEEK_API_KEY"
        updated.setdefault("llm", {})["api_key"] = env.DEEPSEEK_API_KEY
    elif env.OPENAI_API_KEY:
        updated.setdefault("llm", {})["api_key_env"] = "OPENAI_API_KEY"
        updated.setdefault("llm", {})["api_key"] = env.OPENAI_API_KEY
    if env.VECTORSTORE_BACKEND:
        updated.setdefault("vectorstore", {})["backend"] = env.VECTORSTORE_BACKEND
    if env.AGENT_BUS_BACKEND:
        updated.setdefault("agent_bus", {})["backend"] = env.AGENT_BUS_BACKEND
    if env.STATE_STORE_BACKEND:
        updated.setdefault("state_store", {})["backend"] = env.STATE_STORE_BACKEND
    return updated


def _expand_placeholders(config: dict[str, Any]) -> dict[str, Any]:
    expanded: dict[str, Any] = {}
    for key, value in config.items():
        if isinstance(value, dict):
            expanded[key] = _expand_placeholders(value)
        elif isinstance(value, str):
            expanded[key] = os.path.expandvars(value)
        else:
            expanded[key] = value
    return expanded


def _normalize_paths(config: dict[str, Any]) -> dict[str, Any]:
    updated = dict(config)
    prompt = dict(updated.get("prompt", {}))
    state_store = dict(updated.get("state_store", {}))

    if "system_prompt_path" in prompt:
        prompt["system_prompt_path"] = str(
            PathResolver.resolve_project_path(prompt["system_prompt_path"])
        )
    if "handoff_template_path" in prompt:
        prompt["handoff_template_path"] = str(
            PathResolver.resolve_project_path(prompt["handoff_template_path"])
        )
    if prompt:
        updated["prompt"] = prompt

    if "session_dir" in state_store:
        state_store["session_dir"] = str(
            PathResolver.resolve_project_path(state_store["session_dir"])
        )
    if "event_log_path" in state_store:
        state_store["event_log_path"] = str(
            PathResolver.resolve_project_path(state_store["event_log_path"])
        )
    if state_store:
        updated["state_store"] = state_store
    return updated


def resolve_key_path(data: dict[str, Any], key_path: str) -> bool:
    current: Any = data
    for part in key_path.split("."):
        if not isinstance(current, dict) or part not in current:
            return False
        current = current[part]
    return True


def load_settings(
    *,
    config_path: str | Path | None = None,
    env: str | None = None,
    env_file: str | Path | None = None,
) -> AppSettings:
    resolved_config = (
        PathResolver.default_config_path()
        if config_path is None
        else PathResolver.resolve_project_path(config_path)
    )
    base = _read_yaml(resolved_config)

    active_env = env or os.getenv("APP_ENV") or base.get("app", {}).get("env", "dev")
    env_path = resolved_config.with_name(f"app.{active_env}.yaml")
    env_data = _read_yaml(env_path)
    merged = _deep_merge(base, env_data)

    resolved_env_file = (
        PathResolver.default_env_file()
        if env_file is None
        else PathResolver.resolve_project_path(env_file)
    )
    env_overrides = EnvOverrides(_env_file=str(resolved_env_file))
    merged = _apply_env_overrides(merged, env_overrides)
    merged = _expand_placeholders(merged)
    merged = _normalize_paths(merged)

    try:
        return AppSettings.model_validate(merged)
    except ValidationError as exc:
        raise ValueError(f"Invalid settings: {exc}") from exc
