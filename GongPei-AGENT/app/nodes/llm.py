"""
LLM公共模块

提供统一的LLM实例获取逻辑
"""

import os
from typing import Optional

from langchain_openai import ChatOpenAI
from pydantic import SecretStr

_llm_cache: Optional[ChatOpenAI] = None


def get_llm() -> ChatOpenAI:
    """
    获取 LLM 实例（带模块级缓存，避免重复创建 ChatOpenAI 对象）

    返回:
        ChatOpenAI 实例

    异常:
        ValueError: 当缺少必要的环境变量时抛出
    """
    global _llm_cache
    if _llm_cache is not None:
        return _llm_cache

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("缺少必要的环境变量: OPENAI_API_KEY")

    api_base = os.getenv("OPENAI_API_BASE", "https://api.openai.com/v1")
    model_name = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")

    _llm_cache = ChatOpenAI(
        model=model_name,
        temperature=0,
        streaming=True,
        api_key=SecretStr(api_key),
        base_url=api_base,
    )
    return _llm_cache
