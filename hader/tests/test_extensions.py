from __future__ import annotations

from pathlib import Path

from voss.extensions.registry import ExtensionRegistry


def test_registry_add_list_remove(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("VOSS_PROJECT_ROOT", str(tmp_path / "project"))
    (tmp_path / "project" / "config").mkdir(parents=True)

    cfg = tmp_path / "project" / "config" / "extensions.yaml"
    registry = ExtensionRegistry(config_path=cfg)
    registry.save(registry.load())

    registry.add_skill(name="local-skill", path="skills")
    registry.add_mcp(name="local-mcp", command="python")
    registry.add_mco(name="demo-mco", url="https://example.com")

    all_items = registry.list_items("all")
    assert len(all_items) == 1
    payload = all_items[0]
    assert len(payload["skills"]) == 1
    assert len(payload["mcp_servers"]) == 1
    assert len(payload["mco_endpoints"]) == 1

    assert registry.remove(item_type="skill", name="local-skill") is True
    assert registry.remove(item_type="mcp", name="local-mcp") is True
    assert registry.remove(item_type="mco", name="demo-mco") is True


def test_registry_validate_duplicate(tmp_path: Path) -> None:
    cfg = tmp_path / "extensions.yaml"
    cfg.write_text(
        """
skills:
  - name: dup
    path: skills
  - name: dup
    path: skills2
mcp_servers: []
mco_endpoints: []
""".strip(),
        encoding="utf-8",
    )
    registry = ExtensionRegistry(config_path=cfg)
    errors, _ = registry.validate()
    assert any("Duplicate skill name" in err for err in errors)


def test_registry_test_mcp_not_found(tmp_path: Path) -> None:
    cfg = tmp_path / "extensions.yaml"
    cfg.write_text(
        """
skills: []
mcp_servers:
  - name: bad
    command: command-not-exists
    args: []
    env: {}
    enabled: true
mco_endpoints: []
""".strip(),
        encoding="utf-8",
    )
    registry = ExtensionRegistry(config_path=cfg)
    ok, message = registry.test_target(item_type="mcp", name="bad")
    assert ok is False
    assert "not found" in message.lower()
