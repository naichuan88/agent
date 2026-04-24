from __future__ import annotations

import os

from voss.llm.base import LLMClient


class OpenAICompatibleLLMClient(LLMClient):
    def __init__(
        self,
        *,
        model: str,
        base_url: str,
        api_key_env: str,
        api_key: str | None,
        temperature: float,
        timeout_sec: int,
    ) -> None:
        self._model = model
        self._base_url = base_url
        # 密钥优先级：显式配置 > 环境变量。
        self._api_key = api_key or os.getenv(api_key_env, "")
        self._temperature = temperature
        self._timeout_sec = timeout_sec

        if not self._api_key:
            raise ValueError(f"Missing API key in environment variable: {api_key_env}")

        try:
            from langchain_openai import ChatOpenAI  # type: ignore
        except ImportError as exc:
            raise RuntimeError(
                "langchain-openai is required for OpenAI compatible LLM client"
            ) from exc

        self._client = ChatOpenAI(
            model=self._model,
            base_url=self._base_url or None,
            api_key=self._api_key,
            temperature=self._temperature,
            timeout=self._timeout_sec,
        )

    def generate(self, *, system_prompt: str, user_prompt: str) -> str:
        from langchain_core.messages import HumanMessage, SystemMessage  # type: ignore

        response = self._client.invoke(
            [
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_prompt),
            ]
        )
        content = response.content
        if isinstance(content, list):
            return "\n".join(str(item) for item in content)
        return str(content)
