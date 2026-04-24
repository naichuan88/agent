from __future__ import annotations

from pentest_scoping_agent import launcher


def test_launcher_forwards_to_voss_default(monkeypatch) -> None:
    captured: dict[str, list[str] | None] = {"args": None}

    def fake_voss_main(args):
        captured["args"] = args
        return 0

    monkeypatch.setattr(launcher, "voss_main", fake_voss_main)
    exit_code = launcher.main(["voss"])
    assert exit_code == 0
    assert captured["args"] == []


def test_launcher_forwards_args(monkeypatch) -> None:
    captured: dict[str, list[str] | None] = {"args": None}

    def fake_voss_main(args):
        captured["args"] = args
        return 0

    monkeypatch.setattr(launcher, "voss_main", fake_voss_main)
    exit_code = launcher.main(["voss", "run", "--request", "x"])
    assert exit_code == 0
    assert captured["args"] == ["run", "--request", "x"]


def test_launcher_rejects_non_voss_target(capsys) -> None:
    exit_code = launcher.main(["other"])
    captured = capsys.readouterr()
    assert exit_code == 2
    assert "Only 'voss' is supported" in captured.out
