"""
深度扫描工具调度节点模块

根据 scan_params.deep_scan_type 分发到不同工具：
- httpx / httpx_deep → HttpxWrapper 深度HTTP探测
- spiderfoot → SpiderFootWrapper 被动OSINT收集
- directory / 未指定 → DirsearchWrapper 目录扫描（向后兼容）
"""

import time
from typing import Any, Generator

from langchain_core.messages import SystemMessage

from app.nodes.state import WorkflowState
from app.tools.dirsearch.wrapper import DirsearchWrapper
from app.tools.httpx_wrapper import HttpxWrapper
from app.tools.spiderfoot_wrapper import SpiderFootWrapper
from app.tools.tool_logger import ToolLogger, print_tool_start, print_tool_result
from app.tools.tool_paths import get_httpx_tool_path, get_dirsearch_path, get_spiderfoot_path


def _mapScanMode(mode: str) -> str:
    """
    将 scan_params 中的 mode 映射为 DirsearchWrapper 的 scan_mode

    参数:
        mode: 扫描模式字符串

    返回:
        映射后的 scan_mode
    """
    modeMapping = {"aggressive": "deep"}
    return modeMapping.get(mode, mode)


def tool_dispatcher_node(state: WorkflowState) -> Generator[dict[str, Any], None, None]:
    """
    深度扫描工具调度节点（生成器模式）

    首次 yield 空消息触发 node_start 事件，使 CLI 在工具执行前
    就能显示"▶ [深度扫描] 开始执行..."。
    """
    yield {"messages": []}

    scanParams = state.get("scan_params")

    if not scanParams:
        yield {
            "deep_scan_results": {},
            "messages": [],
            "tool_logs": [],
        }
        return

    targetAsset = state.get("target_asset", "")
    if not targetAsset or not targetAsset.strip():
        yield {
            "deep_scan_results": {"directory_scan": {"error": "目标资产为空，无法执行深度扫描"}},
            "messages": [],
            "tool_logs": [],
        }
        return

    targetUrl = targetAsset.strip()
    if not targetUrl.startswith("http://") and not targetUrl.startswith("https://"):
        targetUrl = f"https://{targetUrl}"

    deepScanType = scanParams.get("deep_scan_type", "directory")
    logger = ToolLogger()
    toolLogs = list(state.get("tool_logs") or [])

    if deepScanType in ("httpx", "httpx_deep"):
        targets = scanParams.get("targets", [targetUrl])
        try:
            wrapper = HttpxWrapper()
            try:
                command = f"{get_httpx_tool_path()} -u {targetUrl} -o - -silent"
            except FileNotFoundError:
                command = ""
            print_tool_start("深度HTTP探测", targetUrl, command)
            start = time.time()
            scanResult = wrapper.scan(targets=targets)
            duration = time.time() - start
            print_tool_result("深度HTTP探测", scanResult, duration)
            toolLogs.append(logger.log_tool_call("深度HTTP探测", targetUrl, {}, scanResult, duration))
            deepScanResults = {"httpx_deep": scanResult}
        except Exception as e:
            deepScanResults = {"httpx_deep": {"error": f"HTTP探测执行异常: {e}"}}
    elif deepScanType == "spiderfoot":
        sfTarget = scanParams.get("target", targetAsset.strip())
        try:
            wrapper = SpiderFootWrapper()
            try:
                command = f"{get_spiderfoot_path()} -s {sfTarget}"
            except FileNotFoundError:
                command = ""
            print_tool_start("被动OSINT收集", sfTarget, command)
            start = time.time()
            scanResult = wrapper.scan(target=sfTarget)
            duration = time.time() - start
            print_tool_result("被动OSINT收集", scanResult, duration)
            toolLogs.append(logger.log_tool_call("被动OSINT收集", sfTarget, {}, scanResult, duration))
            deepScanResults = {"spiderfoot": scanResult}
        except Exception as e:
            deepScanResults = {"spiderfoot": {"error": f"OSINT收集执行异常: {e}"}}
    else:
        depth = scanParams.get("depth", 3)
        mode = scanParams.get("mode", "normal")
        targetPaths = scanParams.get("target_paths", [])
        scanMode = _mapScanMode(mode)
        try:
            wrapper = DirsearchWrapper()
            try:
                command = f"{get_dirsearch_path()} -u {targetUrl} -e php,html,js,bak"
            except FileNotFoundError:
                command = ""
            print_tool_start("目录扫描", targetUrl, command)
            start = time.time()
            scanResult = wrapper.scan(
                target_url=targetUrl,
                extensions=["php", "html", "js", "bak"],
                scan_mode=scanMode,
                max_depth=depth,
                threads=20,
                timeout=900,
            )
            duration = time.time() - start
            print_tool_result("目录扫描", scanResult, duration)
            toolLogs.append(logger.log_tool_call("目录扫描", targetUrl, {}, scanResult, duration))
            deepScanResults = {
                "directory_scan": scanResult,
                "target_paths": targetPaths,
            }
        except Exception as e:
            deepScanResults = {
                "directory_scan": {"error": f"目录扫描执行异常: {e}"},
                "target_paths": scanParams.get("target_paths", []),
            }

    yield {
        "deep_scan_results": deepScanResults,
        "messages": [SystemMessage(content="[深度扫描] 正在执行深度扫描...")],
        "tool_logs": toolLogs,
    }
