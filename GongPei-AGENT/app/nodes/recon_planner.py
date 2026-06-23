"""
深度侦察规划节点模块

负责深度侦察的决策和规划，根据初步侦察结果决定是否进行深度扫描
"""

import ipaddress
import json
import re
from typing import Any, Generator

from langchain_core.messages import HumanMessage, SystemMessage

from app.nodes.llm import get_llm
from app.nodes.state import WorkflowState


DEEP_RECON_PLANNING_PROMPT = """
你是一个专业的渗透测试深度规划助手。

## 任务目标
根据初步侦察结果中的**具体发现**，判断是否需要进行深度扫描，以及扫描的类型和参数。

## 决策规则（必须严格遵守）
1. **必须基于初步侦察中的具体发现做判断**，不能凭空猜测或假设存在敏感路径
2. 只有当初步侦察**确实发现了**值得深入的目标时，才将 deep_scan_needed 设为 true，例如：
   - 目录扫描发现了管理后台路径（如 /admin 返回200）
   - 子域名枚举发现了多个子域名需要进一步探测
   - HTTP探测发现了多个存活URL需要深入分析
3. 如果初步侦察结果中没有值得深入的具体发现，则 deep_scan_needed 为 false
4. 不要假设目标可能存在某些路径，只看实际发现了什么

## 扫描类型说明
根据发现的内容选择合适的扫描类型：
- directory: 当目录扫描发现了值得递归深入的路径时使用
- httpx: 当子域名枚举发现了多个子域名需要进一步HTTP探测时使用
- spiderfoot: 当需要被动OSINT信息收集扩大攻击面时使用

## spiderfoot 触发条件（仅在以下情况选择 spiderfoot）
- 无法找到真实源站IP：所有IP都是CDN节点，需要更多线索绕过CDN
- 没有发现明显漏洞：Nuclei扫描没有找到任何中高危漏洞，需要扩大攻击面
- 目标使用了云服务：检测到目标使用了AWS/Azure/阿里云等，需要枚举云存储桶和云资源
- 用户明确要求：用户输入"使用spiderfoot"、"进行更深度的扫描"、"收集更多的信息"等指令

## 各类型的参数说明
directory 类型参数：
- depth: 递归扫描深度，1-5之间，默认3
- mode: 扫描模式，可选 "normal" 或 "aggressive"，默认 "normal"
- target_paths: 初步侦察中实际发现的、值得深入扫描的路径列表

httpx 类型参数：
- targets: 需要深度HTTP探测的目标URL列表

spiderfoot 类型参数：
- target: 需要被动OSINT收集的目标（域名或IP）

## 输出格式
**你只能输出一个JSON对象，禁止输出任何其他内容（包括分析、解释、建议、Markdown等）。**

需要目录深度扫描时：
{"deep_scan_needed": true, "deep_scan_type": "directory", "scan_params": {"depth": 3, "mode": "aggressive", "target_paths": ["/admin"]}}

需要HTTP深度探测时：
{"deep_scan_needed": true, "deep_scan_type": "httpx", "scan_params": {"targets": ["https://sub.example.com"]}}

需要被动OSINT收集时：
{"deep_scan_needed": true, "deep_scan_type": "spiderfoot", "scan_params": {"target": "example.edu.cn"}}

无需深度扫描时：
{"deep_scan_needed": false}

**再次强调：只输出上面四种JSON之一，不要输出任何其他文字。**"""


def is_domain_asset(asset: str) -> bool:
    """判断资产是否为域名类型"""
    if is_ip_asset(asset):
        return False
    domain_pattern = r"^(?=.{1,253}$)(?!-)[A-Za-z0-9-]{1,63}(?<!-)(\.[A-Za-z0-9-]{1,63}(?<!-))+$"
    return bool(re.match(domain_pattern, asset.strip().lower()))


def is_ip_asset(asset: str) -> bool:
    """判断资产是否为IP地址类型"""
    try:
        ipaddress.ip_address(asset.strip())
        return True
    except ValueError:
        return False


def is_local_asset(asset: str) -> bool:
    """判断资产是否为本地地址（localhost、127.x.x.x、内网IP）"""
    stripped = asset.strip().lower()
    if stripped in ("localhost", "127.0.0.1"):
        return True
    try:
        ip = ipaddress.ip_address(stripped)
        return ip.is_loopback or ip.is_private
    except ValueError:
        pass
    return False


def _parse_deep_scan_response(content: str) -> dict[str, Any]:
    """解析深度规划LLM返回的JSON，失败默认 deep_scan_needed=False

    将顶层的 deep_scan_type 合并进 scan_params，与 tool_dispatcher 读取方式兼容
    """
    try:
        json_start = content.find("{")
        json_end = content.rfind("}") + 1
        if json_start == -1 or json_end == 0:
            return {"deep_scan_needed": False}
        data = json.loads(content[json_start:json_end])
        if not isinstance(data, dict):
            return {"deep_scan_needed": False}
        if data.get("deep_scan_needed") is not True:
            return {"deep_scan_needed": False}
        scan_params = data.get("scan_params", {})
        if not isinstance(scan_params, dict):
            scan_params = {}
        deep_scan_type = data.get("deep_scan_type", "directory")
        if deep_scan_type not in ("directory", "httpx", "spiderfoot"):
            deep_scan_type = "directory"
        scan_params["deep_scan_type"] = deep_scan_type
        return {"deep_scan_needed": True, "scan_params": scan_params}
    except (json.JSONDecodeError, TypeError):
        return {"deep_scan_needed": False}


def _format_deep_recon_prompt(target_asset: str, recon_results: dict) -> str:
    """格式化深度规划Prompt"""
    return f"""{DEEP_RECON_PLANNING_PROMPT}

---

## 目标资产
{target_asset}

## 初步侦察结果
{json.dumps(recon_results, ensure_ascii=False, indent=2)}

---

请分析上述初步侦察结果，判断是否需要深度扫描，输出JSON格式的结果。"""


def deep_recon_planner_node(state: WorkflowState) -> Generator[dict[str, Any], None, None]:
    """
    深度规划节点（生成器模式）

    首次 yield 空消息触发 node_start 事件，使 CLI 在 LLM 分析前
    就能显示"▶ [深度规划] 开始执行..."。
    """
    yield {"messages": []}

    target_asset = state.get("target_asset")
    recon_results = state.get("recon_results")

    default_result = {
        "messages": [SystemMessage(content="[深度规划] 分析初步侦察结果，暂无需深度扫描")],
        "deep_scan_needed": False,
        "scan_params": None,
    }

    if not target_asset or not recon_results:
        yield default_result
        return

    try:
        llm = get_llm()
        prompt = _format_deep_recon_prompt(target_asset, recon_results)
        response = llm.invoke([HumanMessage(content=prompt)])
        llm_response_content = str(response.content)
        parsed = _parse_deep_scan_response(llm_response_content)

        if parsed["deep_scan_needed"]:
            yield {
                "messages": [SystemMessage(content="[深度规划] 分析初步侦察结果，建议进行深度扫描")],
                "deep_scan_needed": True,
                "scan_params": parsed.get("scan_params"),
            }
            return

        yield {
            "messages": [SystemMessage(content="[深度规划] 分析初步侦察结果，无需深度扫描")],
            "deep_scan_needed": False,
            "scan_params": None,
        }

    except Exception:
        yield default_result


def route_deep_scan(state: WorkflowState) -> str:
    """根据深度扫描决策路由到下游节点"""
    if state.get("deep_scan_needed") is True:
        return "tool_dispatcher"
    return "threat_modeling"