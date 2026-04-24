from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from voss.models import ScopeRequest
from voss.settings import PromptConfig


class PromptCompiler:
    def __init__(self, config: PromptConfig) -> None:
        self._config = config

    def load_system_prompt(self) -> str:
        path = Path(self._config.system_prompt_path)
        if not path.exists():
            raise FileNotFoundError(f"System prompt file not found: {path}")
        return path.read_text(encoding="utf-8")

    def build_user_prompt(self, request: ScopeRequest) -> str:
        payload: dict[str, Any] = {
            "user_request": request.user_request,
            "user_profile": request.user_profile or {},
            "project_scope": request.project_scope or {},
            "output_requirements": {
                "language": self._config.default_language,
                "dual_output": self._config.enforce_dual_output,
                "max_clarification_rounds": self._config.max_clarification_rounds,
                "order": ["markdown_report", "handoff_yaml"],
            },
        }
        return (
            "请根据系统提示词执行需求分析并输出双产物。输入上下文如下（JSON）：\n"
            + json.dumps(payload, ensure_ascii=False, indent=2)
        )
