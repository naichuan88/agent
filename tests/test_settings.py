from __future__ import annotations

from pathlib import Path

import yaml

from pentest_scoping_agent.runtime import create_llm_client
from pentest_scoping_agent.settings import load_settings, resolve_key_path


def test_load_default_settings() -> None:
    settings = load_settings(config_path="config/app.yaml", env_file=".env.notfound")
    assert settings.app.name == "pentest-scoping-agent"
    assert settings.prompt.system_prompt_path.endswith("pentest_scoping_agent_v2.md")


def test_env_override(monkeypatch) -> None:
    monkeypatch.setenv("VECTORSTORE_BACKEND", "memory")
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")
    settings = load_settings(config_path="config/app.yaml", env_file=".env.notfound")
    assert settings.vectorstore.backend == "memory"
    assert settings.app.log_level == "DEBUG"


def test_invalid_settings_raises(tmp_path: Path) -> None:
    bad = {
        "app": {"name": "x", "env": "dev", "log_level": "INFO", "timezone": "UTC", "locale": "zh-CN"},
        "llm": {
            "provider": "openai_compatible",
            "model": "demo",
            "base_url": "",
            "api_key_env": "OPENAI_API_KEY",
            "temperature": 3.0,
            "timeout_sec": 10,
        },
        "prompt": {
            "system_prompt_path": "prompts/pentest_scoping_agent_v2.md",
            "handoff_template_path": "prompts/templates/handoff.template.yaml",
            "enforce_dual_output": True,
            "max_clarification_rounds": 3,
            "default_language": "zh-CN",
        },
        "guardrails": {
            "require_authorization": True,
            "refuse_destructive_intent": True,
            "refuse_privacy_theft": True,
            "refusal_text": "x",
        },
        "vectorstore": {"backend": "memory", "collection": "c", "top_k": 5, "embedding_provider": "mock"},
        "agent_bus": {"backend": "in_memory", "topic_prefix": "t", "request_timeout_sec": 30},
        "state_store": {"backend": "local_file", "session_dir": ".runtime/s", "event_log_path": ".runtime/e.jsonl"},
        "cli": {"mode": "codex_style", "interactive_default": True, "quick_commands": []},
        "output": {"emit_markdown": True, "emit_yaml": True, "yaml_block_name": "handoff"},
    }
    config_path = tmp_path / "app.yaml"
    config_path.write_text(yaml.safe_dump(bad, allow_unicode=True), encoding="utf-8")

    try:
        load_settings(config_path=config_path, env_file=".env.notfound")
        assert False, "Expected ValueError for invalid temperature"
    except ValueError:
        assert True


def test_change_request_key_paths_exist() -> None:
    config_data = yaml.safe_load(Path("config/app.yaml").read_text(encoding="utf-8"))
    mapping = yaml.safe_load(
        Path("config/change_request_template.yaml").read_text(encoding="utf-8")
    )
    for key_path in mapping["allowed_key_paths"]:
        assert resolve_key_path(config_data, key_path), f"Missing key path: {key_path}"


def test_env_file_api_key_is_available_for_llm_client(tmp_path: Path, monkeypatch) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        "\n".join(
            [
                "DEEPSEEK_API_KEY=test-deepseek-key-from-env-file",
                "DEEPSEEK_BASE_URL=https://api.deepseek.com",
            ]
        ),
        encoding="utf-8",
    )
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    settings = load_settings(config_path="config/app.yaml", env_file=str(env_file))
    assert settings.llm.api_key == "test-deepseek-key-from-env-file"

    client = create_llm_client(settings)
    assert client is not None
