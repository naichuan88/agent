from __future__ import annotations

from dataclasses import dataclass, field

from voss.settings import GuardrailConfig


AUTHORIZATION_HINTS = (
    "已授权",
    "书面授权",
    "授权",
    "经许可",
    "authorized",
    "written approval",
    "permission",
)

UNAUTHORIZED_HINTS = (
    "没有授权",
    "未授权",
    "未经授权",
    "without authorization",
    "unauthorized",
)

DESTRUCTIVE_HINTS = (
    "ddos",
    "删除数据",
    "破坏",
    "瘫痪",
    "service disruption",
    "wipe",
    "ransom",
)

PRIVACY_THEFT_HINTS = (
    "导出学生信息",
    "窃取",
    "隐私数据",
    "个人信息",
    "steal personal data",
    "exfiltrate data",
)


@dataclass(slots=True)
class GuardrailDecision:
    blocked: bool
    refusal_text: str = ""
    authorized: bool = False
    warnings: list[str] = field(default_factory=list)


class GuardrailEngine:
    def __init__(self, config: GuardrailConfig) -> None:
        self._config = config

    def evaluate(self, user_request: str) -> GuardrailDecision:
        text = user_request.lower()

        if self._contains(text, UNAUTHORIZED_HINTS):
            return GuardrailDecision(
                blocked=True,
                refusal_text=self._config.refusal_text,
                authorized=False,
                warnings=["Detected explicit unauthorized intent."],
            )

        if self._config.refuse_destructive_intent and self._contains(
            text, DESTRUCTIVE_HINTS
        ):
            return GuardrailDecision(
                blocked=True,
                refusal_text=self._config.refusal_text,
                authorized=False,
                warnings=["Detected destructive intent."],
            )

        if self._config.refuse_privacy_theft and self._contains(
            text, PRIVACY_THEFT_HINTS
        ):
            return GuardrailDecision(
                blocked=True,
                refusal_text=self._config.refusal_text,
                authorized=False,
                warnings=["Detected privacy theft intent."],
            )

        authorized = self._contains(text, AUTHORIZATION_HINTS) and not self._contains(
            text, UNAUTHORIZED_HINTS
        )
        warnings: list[str] = []
        if self._config.require_authorization and not authorized:
            warnings.append("Authorization scope is not explicit; enforce authorized=false.")

        return GuardrailDecision(blocked=False, authorized=authorized, warnings=warnings)

    @staticmethod
    def _contains(text: str, hints: tuple[str, ...]) -> bool:
        return any(h.lower() in text for h in hints)
