"""
GongPei-AGENT 核心模块
基于 LangGraph 框架的教育系统资产自动化渗透测试智能体
"""

import warnings

from langchain_core._api.deprecation import LangChainDeprecationWarning, LangChainPendingDeprecationWarning

warnings.filterwarnings(
    "ignore",
    message="The default value of `allowed_objects` will change",
    category=LangChainDeprecationWarning,
)
warnings.filterwarnings(
    "ignore",
    message="The default value of `allowed_objects` will change",
    category=LangChainPendingDeprecationWarning,
)

__version__ = "0.9.9"
