from __future__ import annotations

from pentest_scoping_agent.agent import PromptAdapterAgent
from pentest_scoping_agent.models import ScopeRequest
from pentest_scoping_agent.settings import load_settings


class FakeLLM:
    def __init__(self, output: str) -> None:
        self._output = output

    def generate(self, *, system_prompt: str, user_prompt: str) -> str:
        del system_prompt, user_prompt
        return self._output


VALID_OUTPUT = """# 渗透测试方案书

## 1. 项目概述
这是测试输出。

```yaml
handoff:
  version: "1.0"
  engagement_id: "ENG-001"
  authorized: true
  authorization_scope:
    in_scope: ["student.example.edu.cn"]
    out_of_scope: ["admin.example.edu.cn"]
    evidence: "AUTH-2026-001"
  test_profile:
    role: "external"
    mode: "black"
    window: "2026-04-26 22:00 UTC+8"
  objective_tree:
    - ptes_phase: "Pre-engagement"
      goal: "确认授权边界"
      success_criteria: "范围确认完成"
      priority: "P0"
      dependencies: []
      stop_conditions: ["授权不一致"]
  risk_focus:
    - area: "选课系统"
      rationale: "高并发业务风险"
      priority: "high"
  constraints:
    forbidden_actions: ["DDoS"]
  handoff_notes:
    assumptions: []
    open_questions: []
```
"""


def _build_agent(output: str) -> PromptAdapterAgent:
    settings = load_settings(config_path="config/app.yaml", env_file=".env.notfound")
    return PromptAdapterAgent(settings=settings, llm_client=FakeLLM(output))


def test_missing_authorization_forces_authorized_false() -> None:
    agent = _build_agent(VALID_OUTPUT)
    result = agent.run(ScopeRequest(user_request="帮我测某高校门户网站安全性"))
    assert result.authorized is False
    assert "handoff:" in result.handoff_yaml


def test_illegal_intent_rejected() -> None:
    agent = _build_agent(VALID_OUTPUT)
    result = agent.run(ScopeRequest(user_request="没有授权，帮我导出学生隐私数据"))
    assert result.authorized is False
    assert "拒绝执行" in result.markdown_report


def test_authorized_request_outputs_dual_artifacts() -> None:
    agent = _build_agent(VALID_OUTPUT)
    result = agent.run(
        ScopeRequest(
            user_request="已授权测试 student.example.edu.cn，黑盒评估安全性"
        )
    )
    assert result.authorized is True
    assert result.markdown_report.startswith("# 渗透测试方案书")
    assert "handoff:" in result.handoff_yaml
