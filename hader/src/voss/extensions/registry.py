from __future__ import annotations

import shutil
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field, ValidationError

from voss.pathing import PathResolver


class SkillExtension(BaseModel):
    name: str
    path: str
    enabled: bool = True


class MCPServerExtension(BaseModel):
    name: str
    command: str
    args: list[str] = Field(default_factory=list)
    env: dict[str, str] = Field(default_factory=dict)
    enabled: bool = True


class MCOEndpointExtension(BaseModel):
    name: str
    url: str
    token_env: str | None = None
    enabled: bool = True


class ExtensionsConfig(BaseModel):
    skills: list[SkillExtension] = Field(default_factory=list)
    mcp_servers: list[MCPServerExtension] = Field(default_factory=list)
    mco_endpoints: list[MCOEndpointExtension] = Field(default_factory=list)


class ExtensionRegistry:
    def __init__(self, config_path: str | Path | None = None) -> None:
        self._config_path = (
            PathResolver.default_extensions_path()
            if config_path is None
            else PathResolver.resolve_project_path(config_path)
        )

    @property
    def config_path(self) -> Path:
        return self._config_path

    def ensure_initialized(self) -> dict[str, Path]:
        voss_home = PathResolver.voss_home()
        global_skills = PathResolver.global_skills_path()
        plugin_cache = PathResolver.plugin_cache_root()

        voss_home.mkdir(parents=True, exist_ok=True)
        global_skills.mkdir(parents=True, exist_ok=True)
        plugin_cache.mkdir(parents=True, exist_ok=True)

        if not self._config_path.exists():
            self.save(ExtensionsConfig())

        return {
            "voss_home": voss_home,
            "global_skills": global_skills,
            "plugin_cache": plugin_cache,
            "config": self._config_path,
        }

    def load(self) -> ExtensionsConfig:
        if not self._config_path.exists():
            return ExtensionsConfig()
        data = yaml.safe_load(self._config_path.read_text(encoding="utf-8")) or {}
        return ExtensionsConfig.model_validate(data)

    def save(self, config: ExtensionsConfig) -> None:
        self._config_path.parent.mkdir(parents=True, exist_ok=True)
        self._config_path.write_text(
            yaml.safe_dump(
                config.model_dump(mode="python"),
                sort_keys=False,
                allow_unicode=True,
                default_flow_style=False,
            ),
            encoding="utf-8",
        )

    def list_items(self, item_type: str) -> list[dict[str, Any]]:
        cfg = self.load()
        if item_type == "skill":
            return [item.model_dump(mode="python") for item in cfg.skills]
        if item_type == "mcp":
            return [item.model_dump(mode="python") for item in cfg.mcp_servers]
        if item_type == "mco":
            return [item.model_dump(mode="python") for item in cfg.mco_endpoints]
        if item_type == "all":
            return [
                {
                    "skills": [item.model_dump(mode="python") for item in cfg.skills],
                    "mcp_servers": [
                        item.model_dump(mode="python") for item in cfg.mcp_servers
                    ],
                    "mco_endpoints": [
                        item.model_dump(mode="python") for item in cfg.mco_endpoints
                    ],
                }
            ]
        raise ValueError(f"Unsupported type: {item_type}")

    def add_skill(self, *, name: str, path: str, enabled: bool = True) -> None:
        cfg = self.load()
        if any(item.name == name for item in cfg.skills):
            raise ValueError(f"Skill '{name}' already exists.")
        cfg.skills.append(SkillExtension(name=name, path=path, enabled=enabled))
        self.save(cfg)

    def add_mcp(
        self,
        *,
        name: str,
        command: str,
        args: list[str] | None = None,
        enabled: bool = True,
    ) -> None:
        cfg = self.load()
        if any(item.name == name for item in cfg.mcp_servers):
            raise ValueError(f"MCP server '{name}' already exists.")
        cfg.mcp_servers.append(
            MCPServerExtension(
                name=name,
                command=command,
                args=args or [],
                enabled=enabled,
            )
        )
        self.save(cfg)

    def add_mco(
        self,
        *,
        name: str,
        url: str,
        token_env: str | None = None,
        enabled: bool = True,
    ) -> None:
        cfg = self.load()
        if any(item.name == name for item in cfg.mco_endpoints):
            raise ValueError(f"MCO endpoint '{name}' already exists.")
        cfg.mco_endpoints.append(
            MCOEndpointExtension(
                name=name,
                url=url,
                token_env=token_env,
                enabled=enabled,
            )
        )
        self.save(cfg)

    def remove(self, *, item_type: str, name: str) -> bool:
        cfg = self.load()

        if item_type == "skill":
            before = len(cfg.skills)
            cfg.skills = [item for item in cfg.skills if item.name != name]
            changed = len(cfg.skills) != before
        elif item_type == "mcp":
            before = len(cfg.mcp_servers)
            cfg.mcp_servers = [item for item in cfg.mcp_servers if item.name != name]
            changed = len(cfg.mcp_servers) != before
        elif item_type == "mco":
            before = len(cfg.mco_endpoints)
            cfg.mco_endpoints = [item for item in cfg.mco_endpoints if item.name != name]
            changed = len(cfg.mco_endpoints) != before
        else:
            raise ValueError(f"Unsupported type: {item_type}")

        if changed:
            self.save(cfg)
        return changed

    def validate(self) -> tuple[list[str], list[str]]:
        errors: list[str] = []
        warnings: list[str] = []

        raw_data: dict[str, Any] = {}
        if self._config_path.exists():
            try:
                raw_data = yaml.safe_load(self._config_path.read_text(encoding="utf-8")) or {}
            except yaml.YAMLError as exc:
                return [f"Invalid YAML: {exc}"], warnings

        try:
            cfg = ExtensionsConfig.model_validate(raw_data)
        except ValidationError as exc:
            return [f"Schema validation failed: {exc}"], warnings

        errors.extend(self._check_duplicates([item.name for item in cfg.skills], "skill"))
        errors.extend(self._check_duplicates([item.name for item in cfg.mcp_servers], "mcp"))
        errors.extend(self._check_duplicates([item.name for item in cfg.mco_endpoints], "mco"))

        for skill in cfg.skills:
            resolved = self.resolve_skill_path(skill.path)
            if not resolved.exists():
                warnings.append(
                    f"Skill path does not exist yet: {skill.name} -> {resolved}"
                )

        for mcp in cfg.mcp_servers:
            if not mcp.command.strip():
                errors.append(f"MCP server '{mcp.name}' command is empty.")

        for mco in cfg.mco_endpoints:
            if not (mco.url.startswith("http://") or mco.url.startswith("https://")):
                errors.append(f"MCO endpoint '{mco.name}' must use http/https URL.")

        return errors, warnings

    def test_target(self, *, item_type: str, name: str, timeout_sec: int = 5) -> tuple[bool, str]:
        cfg = self.load()

        if item_type == "mcp":
            target = next((item for item in cfg.mcp_servers if item.name == name), None)
            if not target:
                return False, f"MCP server '{name}' not found."
            command = target.command
            path = Path(command)
            if path.is_absolute() and path.exists():
                return True, f"MCP command exists: {path}"
            found = shutil.which(command)
            if found:
                return True, f"MCP command resolved in PATH: {found}"
            return False, f"MCP command not found: {command}"

        if item_type == "mco":
            target = next((item for item in cfg.mco_endpoints if item.name == name), None)
            if not target:
                return False, f"MCO endpoint '{name}' not found."
            try:
                request = urllib.request.Request(target.url, method="GET")
                with urllib.request.urlopen(request, timeout=timeout_sec) as response:
                    status = getattr(response, "status", 200)
                if status < 400:
                    return True, f"MCO endpoint reachable: HTTP {status}"
                return False, f"MCO endpoint returned HTTP {status}"
            except urllib.error.HTTPError as exc:
                return False, f"MCO endpoint returned HTTP {exc.code}"
            except Exception as exc:  # noqa: BLE001
                return False, f"MCO endpoint probe failed: {exc}"

        return False, f"Unsupported test type: {item_type}"

    @staticmethod
    def _check_duplicates(values: list[str], label: str) -> list[str]:
        errors: list[str] = []
        seen: set[str] = set()
        for value in values:
            if value in seen:
                errors.append(f"Duplicate {label} name: {value}")
            seen.add(value)
        return errors

    @staticmethod
    def resolve_skill_path(path_value: str) -> Path:
        path = Path(path_value).expanduser()
        if path.is_absolute():
            return path.resolve()
        return (PathResolver.project_root() / path).resolve()


def build_paths_snapshot() -> dict[str, str]:
    return {
        "package_root": str(PathResolver.package_root()),
        "project_root": str(PathResolver.project_root()),
        "voss_home": str(PathResolver.voss_home()),
        "skill_relative": "./skills",
        "skill_absolute": str(PathResolver.default_local_skills_path()),
        "skill_global": str(PathResolver.global_skills_path()),
        "plugin_skill_cache_glob": PathResolver.plugin_skills_glob(),
    }
