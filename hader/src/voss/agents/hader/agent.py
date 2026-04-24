from __future__ import annotations

from voss.artifacts import ArtifactParser
from voss.guardrails import GuardrailEngine
from voss.llm import LLMClient
from voss.models import ScopeRequest, ScopeResult
from voss.prompting import PromptCompiler
from voss.settings import AppSettings


class PromptAdapterAgent:
    def __init__(self, *, settings: AppSettings, llm_client: LLMClient) -> None:
        self._settings = settings
        self._llm_client = llm_client
        self._compiler = PromptCompiler(settings.prompt)
        self._guardrails = GuardrailEngine(settings.guardrails)
        self._artifacts = ArtifactParser(settings.prompt.handoff_template_path)

    def run(self, request: ScopeRequest) -> ScopeResult:
        decision = self._guardrails.evaluate(request.user_request)
        warnings = list(decision.warnings)

        if decision.blocked:
            handoff_yaml = self._artifacts.normalize_authorized(
                self._artifacts.load_template_yaml(),
                False,
            )
            markdown = "\n".join(
                [
                    "# 渗透测试方案书",
                    "",
                    "## 1. 项目概述",
                    decision.refusal_text,
                ]
            )
            return ScopeResult(
                markdown_report=markdown,
                handoff_yaml=handoff_yaml,
                authorized=False,
                warnings=warnings,
            )

        try:
            system_prompt = self._compiler.load_system_prompt()
            user_prompt = self._compiler.build_user_prompt(request)
            raw_output = self._llm_client.generate(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
            )
        except Exception as exc:  # noqa: BLE001
            # 模型调用失败时兜底，保证 CLI 不中断。
            warnings.append(f"LLM invocation failed, fallback used: {exc}")
            raw_output = self._fallback_output(request)

        markdown_report, handoff_yaml, parse_warnings = self._artifacts.parse(raw_output)
        warnings.extend(parse_warnings)
        warnings.extend(self._artifacts.enforce_contract(handoff_yaml))

        authorized = self._artifacts.extract_authorized(handoff_yaml)
        if self._settings.guardrails.require_authorization and not decision.authorized:
            # 输入未明确授权时，强制输出 authorized=false。
            authorized = False
            handoff_yaml = self._artifacts.normalize_authorized(handoff_yaml, False)

        return ScopeResult(
            markdown_report=markdown_report,
            handoff_yaml=handoff_yaml,
            authorized=authorized,
            warnings=warnings,
        )

    def _fallback_output(self, request: ScopeRequest) -> str:
        return "\n".join(
            [
                "# 渗透测试方案书",
                "",
                "## 1. 项目概述",
                f"需求已接收：{request.user_request}",
                "当前为回退模式，生成授权待补全草案。",
                "",
                "```yaml",
                self._artifacts.normalize_authorized(
                    self._artifacts.load_template_yaml(),
                    False,
                ).strip(),
                "```",
            ]
        )
