from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class ScopeRequest:
    user_request: str
    user_profile: dict[str, Any] | None = None
    project_scope: dict[str, Any] | None = None


@dataclass(slots=True)
class ScopeResult:
    markdown_report: str
    handoff_yaml: str
    authorized: bool
    warnings: list[str] = field(default_factory=list)
