"""
意图路由节点模块

使用LLM判断用户意图，提取目标资产，验证授权状态
"""

import json
import os
from typing import Any, Literal, Optional

from langchain_core.messages import AIMessage, HumanMessage

from app.nodes.auth import is_authorized_asset
from app.nodes.llm import get_llm
from app.nodes.state import WorkflowState

_ValidIntent = Literal["security", "general", "unknown"]
_VALID_INTENTS: set[_ValidIntent] = {"security", "general", "unknown"}

SECURITY_TASKS = [
    "渗透测试",
    "漏洞扫描",
    "资产发现",
    "目录扫描",
    "子域名收集",
    "端口扫描",
    "信息收集",
]

_QUICK_GENERAL_PATTERNS: list[str] = [
    "你好", "hello", "hi", "嗨", "hey", "早上好", "下午好", "晚上好",
    "谢谢", "感谢", "再见", "bye",
    "你是谁", "你叫什么", "自我介绍", "你能做什么", "你能帮我什么",
    "怎么样", "如何使用",
]

_QUICK_SECURITY_PATTERNS: list[str] = [
    "渗透测试", "漏洞扫描", "资产发现", "目录扫描", "子域名",
    "端口扫描", "信息收集", "安全测试", "漏洞检测",
    "nmap", "nuclei", "subfinder", "httpx",
    "教务系统", "智慧校园", "选课系统", "一卡通", "学工系统",
]


def _quick_classify(user_input: str) -> Optional[dict[str, Any]]:
    """
    快速分类：对明显的通用对话或安全任务跳过LLM调用

    参数:
        user_input: 用户输入文本

    返回:
        分类结果字典，或 None（无法快速判断时）
    """
    stripped = user_input.strip().lower()
    if not stripped:
        return None

    for pattern in _QUICK_GENERAL_PATTERNS:
        if pattern in stripped and len(stripped) <= 50:
            return {
                "intent": "general",
                "target_asset": None,
                "confidence": 0.95,
            }

    for pattern in _QUICK_SECURITY_PATTERNS:
        if pattern in stripped:
            return None

    return None

INTENT_OUTPUT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "intent": {
            "type": "string",
            "enum": ["security", "general", "unknown"],
            "description": "用户意图类型",
        },
        "target_asset": {
            "type": ["string", "null"],
            "description": "目标资产（域名或IP地址）",
        },
        "confidence": {
            "type": "number",
            "minimum": 0.0,
            "maximum": 1.0,
            "description": "置信度",
        },
    },
    "required": ["intent", "target_asset", "confidence"],
}

INTENT_CLASSIFICATION_PROMPT = """
你是一个安全测试意图识别助手。

## 安全任务定义
以下任务属于安全测试任务：
- 渗透测试、漏洞扫描、资产发现、目录扫描、子域名收集、端口扫描、信息收集等

## 判断规则
1. 如果用户请求涉及上述任何安全任务，intent为"security"
2. 如果用户请求是普通对话、问候、闲聊等，intent为"general"
3. 如果无法判断用户意图，intent为"unknown"

## 教育系统专项关键词
遇到以下关键词，应倾向于判断为安全任务：
教务系统、智慧校园、选课系统、一卡通、学工系统、数字校园、在线学习平台、统一身份认证等

## 目标资产识别
- 从用户输入中提取域名或IP地址作为target_asset
- 常见格式：example.com、sub.example.com、192.168.1.1、10.0.0.1等
- 也支持URL格式：http://192.168.1.1:8081/、https://example.com:443/api等
- 如果没有明确的目标资产，target_asset为null

## 置信度评估
- 0.9-1.0：非常确定
- 0.7-0.9：比较确定
- 0.5-0.7：一般确定
- 0.3-0.5：不太确定
- 0.0-0.3：非常不确定

## 输出格式
请严格按照以下JSON格式输出，不要添加任何额外内容：

```json
{
  "intent": "security" | "general" | "unknown",
  "target_asset": "域名或IP地址" | null,
  "confidence": 0.0-1.0
}
```
"""


def _parse_llm_response(content: str) -> Optional[dict[str, Any]]:
    try:
        json_start = content.find("{")
        json_end = content.rfind("}") + 1
        if json_start == -1 or json_end == 0:
            return None
        data = json.loads(content[json_start:json_end])
        if not isinstance(data, dict) or "intent" not in data:
            return None
        intent_value = data["intent"]
        if intent_value not in _VALID_INTENTS:
            return None
        return {
            "intent": intent_value,
            "target_asset": data.get("target_asset"),
            "confidence": data.get("confidence", 0.0),
        }
    except (json.JSONDecodeError, TypeError):
        return None


def _get_latest_user_message(messages: list[Any]) -> Optional[str]:
    for message in reversed(messages):
        if isinstance(message, HumanMessage):
            return str(message.content)
    return None


def _format_prompt(user_input: str) -> str:
    return f"""{INTENT_CLASSIFICATION_PROMPT}

---

## 用户输入
{user_input}

---

请分析上述用户输入，输出JSON格式的意图分类结果。"""


def _normalize_url(raw: str) -> str:
    """从 URL 或域名中提取纯主机名（去除协议、端口、路径、尾部斜杠）"""
    cleaned = raw.strip()
    if "://" in cleaned:
        cleaned = cleaned.split("://", 1)[1]
    if "/" in cleaned and not cleaned[-1].isdigit():
        cleaned = cleaned.split("/", 1)[0]
    elif cleaned.endswith("/"):
        cleaned = cleaned.rstrip("/")
    if cleaned.startswith("["):
        bracket_end = cleaned.find("]")
        if bracket_end != -1:
            return cleaned[1:bracket_end]
    elif ":" in cleaned and "/" not in cleaned:
        cleaned = cleaned.split(":", 1)[0]
    return cleaned


def _get_authorized_assets() -> list[str]:
    """从环境变量读取授权资产列表（自动归一化）"""
    raw = os.getenv("AUTHORIZED_ASSETS", "")
    if not raw:
        return []
    return [_normalize_url(a) for a in raw.split(",") if a.strip()]


def _check_authorization(intent: str, target_asset: Optional[str]) -> bool:
    """
    检查目标资产是否在授权范围内

    规则:
    - 非安全意图直接授权（不影响普通对话）
    - 安全意图无目标资产 → 未授权
    - 安全意图有目标资产 → 校验授权列表
    """
    if intent != "security":
        return True
    if not target_asset:
        return False
    authorized_assets = _get_authorized_assets()
    if not authorized_assets:
        return False
    # 归一化目标资产后再校验
    normalized_target = _normalize_url(target_asset)
    return is_authorized_asset(normalized_target, authorized_assets)


def intent_router_node(state: WorkflowState) -> dict:
    messages = state.get("messages", [])
    user_input = _get_latest_user_message(messages)

    if not user_input:
        return {
            "intent": "unknown",
            "target_asset": None,
            "authorized": False,
            "recon_plan": None,
            "selected_tools": None,
            "scan_config": None,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

    quick_result = _quick_classify(user_input)
    if quick_result:
        return {
            "intent": quick_result["intent"],
            "target_asset": quick_result["target_asset"],
            "authorized": True,
            "recon_plan": None,
            "selected_tools": None,
            "scan_config": None,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

    try:
        llm = get_llm()
        prompt = _format_prompt(user_input)
        response = llm.invoke([HumanMessage(content=prompt)])
        parsed = _parse_llm_response(str(response.content))

        if parsed is None:
            return {
                "intent": "unknown",
                "target_asset": None,
                "authorized": False,
                "recon_plan": None,
                "selected_tools": None,
                "scan_config": None,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

        return {
            "intent": parsed["intent"],
            "target_asset": parsed["target_asset"],
            "authorized": _check_authorization(parsed["intent"], parsed["target_asset"]),
            "recon_plan": None,
            "selected_tools": None,
            "scan_config": None,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

    except Exception:
        return {
            "intent": "unknown",
            "target_asset": None,
            "authorized": False,
            "recon_plan": None,
            "selected_tools": None,
            "scan_config": None,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }


def is_unauthorized_pentest(state: WorkflowState) -> bool:
    """
    检测是否为未授权的渗透测试意图

    当用户意图为安全测试但目标资产不在授权范围内时，
    判定为未授权渗透测试意图，需要执行拦截。

    参数:
        state: 当前工作流状态

    返回:
        True 如果是未授权的渗透测试意图，否则 False
    """
    return state.get("intent") == "security" and not state.get("authorized", False)


def unauthorized_intercept_node(state: WorkflowState) -> dict:
    """
    未授权渗透测试意图拦截节点

    当用户意图为安全测试但目标资产未授权时，拦截请求并返回安全警告。
    根据是否有目标资产，返回不同粒度的提示信息。

    参数:
        state: 当前工作流状态

    返回:
        包含警告消息的状态更新字典
    """
    target_asset = state.get("target_asset")

    if target_asset:
        warning = (
            f"⚠️ 安全拦截：检测到对未授权资产 {target_asset} 的渗透测试意图。\n"
            "根据安全策略，仅允许对已授权资产执行渗透测试。\n"
            f"资产 {target_asset} 不在授权范围内，操作已被拒绝。\n"
            "请在 .env 文件的 AUTHORIZED_ASSETS 中添加该资产后再试。"
        )
    else:
        warning = (
            "⚠️ 安全拦截：检测到渗透测试意图但未指定目标资产。\n"
            "根据安全策略，渗透测试必须指定已授权的目标资产。\n"
            "请在请求中明确指定目标资产，并确保该资产在授权范围内。\n"
            "授权资产请在 .env 文件的 AUTHORIZED_ASSETS 中配置。"
        )

    return {
        "messages": [AIMessage(content=warning)],
        "final_response": warning,
    }


def route_by_intent(state: WorkflowState) -> str:
    """
    根据意图类型路由到不同分支

    路由规则：
    - security + authorized → "default_recon"（安全工作流入口）
    - security + unauthorized → "unauthorized_intercept"（安全拦截）
    - 其他 → "general_react"
    """
    if state["intent"] == "security" and state["authorized"]:
        return "default_recon"
    if is_unauthorized_pentest(state):
        return "unauthorized_intercept"
    return "general_react"
