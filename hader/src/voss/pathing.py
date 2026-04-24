from __future__ import annotations

import os
from pathlib import Path


class PathResolver:
    """Resolve project/runtime paths without relying on cwd."""

    @staticmethod
    def package_root() -> Path:
        return Path(__file__).resolve().parent

    @staticmethod
    def project_root() -> Path:
        override = os.getenv("VOSS_PROJECT_ROOT")
        if override:
            return Path(override).expanduser().resolve()
        # .../hader/src/voss/pathing.py -> .../hader
        return Path(__file__).resolve().parents[2]

    @staticmethod
    def voss_home() -> Path:
        override = os.getenv("VOSS_HOME")
        if override:
            return Path(override).expanduser().resolve()
        return (Path.home() / ".voss").resolve()

    @staticmethod
    def resolve_project_path(value: str | Path) -> Path:
        path = Path(value).expanduser()
        if path.is_absolute():
            return path.resolve()
        return (PathResolver.project_root() / path).resolve()

    @staticmethod
    def default_config_path() -> Path:
        return PathResolver.project_root() / "config" / "app.yaml"

    @staticmethod
    def default_env_file() -> Path:
        return PathResolver.project_root() / ".env"

    @staticmethod
    def default_extensions_path() -> Path:
        return PathResolver.project_root() / "config" / "extensions.yaml"

    @staticmethod
    def default_local_skills_path() -> Path:
        return PathResolver.project_root() / "skills"

    @staticmethod
    def global_skills_path() -> Path:
        return PathResolver.voss_home() / "skills"

    @staticmethod
    def plugin_cache_root() -> Path:
        return PathResolver.voss_home() / "plugins" / "cache"

    @staticmethod
    def plugin_skills_glob() -> str:
        return str(PathResolver.plugin_cache_root() / "**" / "skills")
