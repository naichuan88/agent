from __future__ import annotations

from typer.testing import CliRunner

from pentest_scoping_agent.cli import app, _safe_text_for_encoding


runner = CliRunner()


def test_run_command_works_with_mock_llm() -> None:
    result = runner.invoke(
        app,
        [
            "run",
            "--request",
            "已授权测试 student.example.edu.cn，黑盒评估安全性",
            "--config",
            "config/app.yaml",
            "--emit-yaml",
        ],
    )
    assert result.exit_code == 0
    assert "渗透测试方案书" in result.stdout
    assert "handoff:" in result.stdout


def test_chat_help_and_exit() -> None:
    result = runner.invoke(
        app,
        ["chat", "--config", "config/app.yaml"],
        input="/help\n/exit\n",
    )
    assert result.exit_code == 0
    assert "Commands:" in result.stdout


def test_default_invocation_starts_chat() -> None:
    result = runner.invoke(
        app,
        ["--config", "config/app.yaml"],
        input="/exit\n",
    )
    assert result.exit_code == 0
    assert "VOSS Chat" in result.stdout


def test_safe_text_for_encoding_handles_non_breaking_hyphen_on_gbk() -> None:
    raw = "non‑breaking\u2011hyphen"
    safe = _safe_text_for_encoding(raw, "gbk")
    safe.encode("gbk")
