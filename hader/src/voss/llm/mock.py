from __future__ import annotations

from pathlib import Path

from voss.llm.base import LLMClient


class MockLLMClient(LLMClient):
    def __init__(self, *, handoff_template_path: str) -> None:
        self._handoff_template_path = Path(handoff_template_path)

    def generate(self, *, system_prompt: str, user_prompt: str) -> str:
        del system_prompt, user_prompt
        template = "handoff:\n  version: '1.0'\n  authorized: false\n  objective_tree: []\n"
        if self._handoff_template_path.exists():
            template = self._handoff_template_path.read_text(encoding="utf-8")
        return "\n".join(
            [
                "# 渗透测试方案书",
                "",
                "## 1. 项目概述",
                "使用 Mock LLM 生成草案结果（未连接真实模型）。",
                "",
                "## 2. 测试目标",
                "- 输出结构化方案与交接数据。",
                "",
                "```yaml",
                template.strip(),
                "```",
            ]
        )
