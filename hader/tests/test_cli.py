from __future__ import annotations

import os
from pathlib import Path

from typer.testing import CliRunner

from voss.cli import app


runner = CliRunner()


def test_hader_run_works_with_mock_llm() -> None:
    result = runner.invoke(
        app,
        [
            "hader",
            "run",
            "--request",
            "已授权测试 student.example.edu.cn，黑盒评估",
            "--config",
            "config/app.yaml",
            "--emit-yaml",
        ],
    )
    assert result.exit_code == 0
    assert "渗透测试方案书" in result.stdout
    assert "handoff:" in result.stdout


def test_default_invocation_starts_chat() -> None:
    result = runner.invoke(
        app,
        ["--config", "config/app.yaml"],
        input="/exit\n",
    )
    assert result.exit_code == 0
    assert "VOSS / hader" in result.stdout


def test_ext_paths_use_voss_home() -> None:
    result = runner.invoke(app, ["ext", "paths"])
    assert result.exit_code == 0
    assert ".voss" in result.stdout
    assert ".codex" not in result.stdout


def test_ext_init_creates_voss_home(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("VOSS_HOME", str(tmp_path / ".voss"))
    result = runner.invoke(app, ["ext", "init"])
    assert result.exit_code == 0
    assert (tmp_path / ".voss" / "skills").exists()
    assert (tmp_path / ".voss" / "plugins" / "cache").exists()


def test_agent2_and_agent3_status() -> None:
    result2 = runner.invoke(app, ["agent2", "status"])
    result3 = runner.invoke(app, ["agent3", "status"])
    assert result2.exit_code == 0
    assert result3.exit_code == 0
