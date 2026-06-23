"""
默认基础侦察节点模块

根据资产类型自动选择工具执行基础侦察
"""

import os
import time
from typing import Any, Generator

from urllib.parse import urlparse

from langchain_core.messages import AIMessage

from app.nodes.models import DirectoryScanOutput
from app.nodes.recon_planner import is_domain_asset, is_ip_asset, is_local_asset
from app.nodes.state import WorkflowState
from app.tools.cdncheck_wrapper import CdncheckWrapper
from app.tools.dns_tool import DnsTool
from app.tools.dirsearch.wrapper import DirsearchWrapper
from app.tools.httpx_wrapper import HttpxWrapper
from app.tools.naabu_wrapper import NaabuWrapper
from app.tools.nuclei_wrapper import NucleiWrapper
from app.tools.shodan_tool import ShodanTool
from app.tools.subfinder_wrapper import SubfinderWrapper
from app.tools.tool_logger import ToolLogger, print_tool_start, print_tool_result, print_separator
from app.tools.tool_paths import (
    get_cdncheck_path, get_subfinder_path, get_httpx_tool_path,
    get_naabu_path, get_nuclei_path, get_dirsearch_path,
)
from app.tools.web_fetcher import WebFetcher
from app.tools.whois_tool import WhoisTool


def _ensure_url_protocol(target_asset: str) -> str:
    """统一处理 URL 字符串，确保目标地址以合法的 HTTP/HTTPS 协议开头"""
    stripped = target_asset.strip()
    if stripped.startswith("http://") or stripped.startswith("https://"):
        return stripped
    return f"https://{stripped}"


def _parse_raw_target(raw_input: str) -> str:
    """从用户原始输入中提取可用于资产类型检测的裸主机名

    处理以下格式：
        http://120.27.240.129:8081/index.action → 120.27.240.129
        https://example.com/path → example.com
        example.com:8080 → example.com
        example.com → example.com（原样返回）
    """
    stripped = raw_input.strip()
    if "://" in stripped:
        parsed = urlparse(stripped)
        if parsed.hostname:
            return parsed.hostname
    if ":" in stripped and not stripped.startswith("["):
        parts = stripped.split(":")
        candidate = parts[0]
        if is_ip_asset(candidate) or is_domain_asset(candidate):
            return candidate
    return stripped


def _is_web_target(raw_input: str) -> bool:
    """判断原始输入是否为 Web 目标（包含协议前缀、端口号或路径）

    用于在 IP 分支中决定是否额外启用网页抓取和目录扫描。
    纯 IP 地址（如 192.168.1.1）不是 Web 目标，
    但 http://192.168.1.1:8081/ 或 192.168.1.1:8081 是 Web 目标。

    参数:
        raw_input: 用户原始输入的目标资产字符串

    返回:
        True 如果是 Web 目标，否则 False
    """
    stripped = raw_input.strip()
    if "://" in stripped:
        return True
    if stripped.startswith("[") and "]:" in stripped:
        return True
    if ":" in stripped and "/" not in stripped:
        host_part = stripped.split(":", 1)[0]
        if is_ip_asset(host_part) or is_domain_asset(host_part):
            return True
    return False


def _is_shodan_available() -> bool:
    """检查 Shodan API Key 是否已配置，未配置时跳过查询避免无意义失败"""
    return bool(os.environ.get("SHODAN_API_KEY", "").strip())


def _yield_tool_progress(tool_label: str, status: str, detail: str = "") -> dict[str, Any]:
    """yield 工具进度事件，让前端实时看到工具执行状态"""
    content = f"[tool_progress] {tool_label}: {status}"
    if detail:
        content += f" ({detail})"
    return {"messages": [AIMessage(content=content)]}


def _run_cdn_check(target_asset: str) -> dict:
    try:
        return CdncheckWrapper().check(target=target_asset)
    except Exception as e:
        return {"success": False, "error": f"CDN检测执行失败: {e}"}


def _run_dns_query(target_asset: str) -> dict:
    try:
        return DnsTool().query(domain=target_asset)
    except Exception as e:
        return {"success": False, "error": f"DNS查询执行失败: {e}"}


def _run_whois_lookup(target_asset: str) -> dict:
    try:
        result = WhoisTool().query(domain=target_asset)
        return result.to_dict()
    except Exception as e:
        return {"success": False, "error": f"WHOIS查询执行失败: {e}"}


def _run_subdomain_enum(target_asset: str) -> dict:
    try:
        return SubfinderWrapper().scan(domain=target_asset)
    except Exception as e:
        return {"success": False, "error": f"子域名枚举执行失败: {e}"}


def _run_ip_info(target_asset: str) -> dict:
    try:
        return ShodanTool().host(ip=target_asset)
    except Exception as e:
        return {"success": False, "error": f"IP信息查询执行失败: {e}"}


def _run_port_scan(target_asset: str) -> dict:
    try:
        return NaabuWrapper().scan(host=target_asset)
    except Exception as e:
        return {"success": False, "error": f"端口扫描执行失败: {e}"}


def _run_http_probe(target_asset: str) -> dict:
    try:
        return HttpxWrapper().scan(targets=_ensure_url_protocol(target_asset))
    except Exception as e:
        return {"success": False, "error": f"HTTP探测执行失败: {e}"}


def _run_web_fetch(target_asset: str) -> dict:
    try:
        result = WebFetcher().fetch(url=_ensure_url_protocol(target_asset))
        return result.to_dict()
    except Exception as e:
        return {"success": False, "error": f"网页抓取执行失败: {e}"}


def _run_directory_scan(target_asset: str) -> DirectoryScanOutput:
    try:
        return DirsearchWrapper().scan(
            target_url=_ensure_url_protocol(target_asset),
            scan_mode="quick",
            max_depth=1,
        )
    except Exception as e:
        return {
            "success": False,
            "error": f"目录扫描执行失败: {e}",
            "results": [],
            "scan_time": 0.0,
            "total_found": 0,
        }


def _run_vuln_scan(target_asset: str) -> dict:
    try:
        return NucleiWrapper().scan(target=_ensure_url_protocol(target_asset))
    except Exception as e:
        return {"success": False, "error": f"漏洞扫描执行失败: {e}"}


def _build_tool_command(tool_name: str, target: str) -> str:
    """根据工具名和目标构建命令字符串，用于在工具执行前展示给用户"""
    try:
        if tool_name == "CDN检测":
            return f"{get_cdncheck_path()} -i {target} -o - -silent"
        elif tool_name == "DNS查询":
            return f"dnspython.query(domain={target})"
        elif tool_name == "WHOIS查询":
            return f"whois.query(domain={target})"
        elif tool_name == "子域名枚举":
            return f"{get_subfinder_path()} -d {target} -o - -silent"
        elif tool_name == "IP信息查询":
            return f"shodan.host(ip={target})"
        elif tool_name == "端口扫描":
            return f"{get_naabu_path()} -host {target} -o - -silent"
        elif tool_name == "HTTP探测":
            return f"{get_httpx_tool_path()} -u {target} -o - -silent"
        elif tool_name == "网页抓取":
            return f"curl {target}"
        elif tool_name == "目录扫描":
            return f"{get_dirsearch_path()} -u {target}"
        elif tool_name == "漏洞扫描":
            return f"{get_nuclei_path()} -u {target} -o - -silent"
    except FileNotFoundError:
        pass
    return f"{tool_name} {target}"


def _execute_tool(
    tool_name: str,
    target_asset: str,
    run_fn,
    tool_logs: list,
    logger: ToolLogger,
) -> dict:
    """执行单个工具调用，记录日志并返回结果"""
    command = _build_tool_command(tool_name, target_asset)
    print_tool_start(tool_name, target_asset, command)
    start = time.time()
    result = run_fn(target_asset)
    duration = time.time() - start
    print_tool_result(tool_name, result, duration)
    tool_logs.append(logger.log_tool_call(tool_name, target_asset, {}, result, duration))
    return result


def _extract_ip_from_dns(dns_result: dict) -> str:
    """从DNS查询结果中提取第一个A记录IP"""
    records = dns_result.get("records", {})
    if isinstance(records, dict):
        a_records = records.get("A", [])
        if a_records and isinstance(a_records, list):
            return str(a_records[0])
    return ""


def default_recon_node(state: WorkflowState) -> Generator[dict[str, Any], None, None]:
    """
    默认基础侦察节点（生成器模式）

    首次 yield 空消息触发 node_start 事件，使 CLI 在工具执行前
    就能显示"▶ [基础侦察] 开始执行..."，而不是等全部工具执行完才显示。
    """
    target_asset = state.get("target_asset")

    if not target_asset or not target_asset.strip():
        yield {
            "messages": [],
            "directory_scan_result": None,
            "recon_results": {},
            "tool_logs": [],
        }
        return

    yield {"messages": []}

    recon_results: dict[str, Any] = {}
    tool_logs: list = []
    logger = ToolLogger()
    directory_scan_result = None

    detected_target = _parse_raw_target(target_asset)

    if is_domain_asset(detected_target):
        yield _yield_tool_progress("CDN检测", "running")
        recon_results["cdn_check"] = _execute_tool(
            "CDN检测", detected_target, _run_cdn_check, tool_logs, logger,
        )
        yield _yield_tool_progress("CDN检测", "done")
        yield _yield_tool_progress("DNS查询", "running")
        recon_results["dns"] = _execute_tool(
            "DNS查询", detected_target, _run_dns_query, tool_logs, logger,
        )
        yield _yield_tool_progress("DNS查询", "done")
        resolved_ip = _extract_ip_from_dns(recon_results["dns"])
        if resolved_ip:
            yield _yield_tool_progress("端口扫描", "running", f"目标: {resolved_ip}")
            recon_results["port_scan"] = _execute_tool(
                "端口扫描", resolved_ip, _run_port_scan, tool_logs, logger,
            )
            yield _yield_tool_progress("端口扫描", "done")
        yield _yield_tool_progress("WHOIS查询", "running")
        recon_results["whois_lookup"] = _execute_tool(
            "WHOIS查询", detected_target, _run_whois_lookup, tool_logs, logger,
        )
        yield _yield_tool_progress("WHOIS查询", "done")
        yield _yield_tool_progress("子域名枚举", "running")
        recon_results["subdomain_enum"] = _execute_tool(
            "子域名枚举", detected_target, _run_subdomain_enum, tool_logs, logger,
        )
        yield _yield_tool_progress("子域名枚举", "done")
        yield _yield_tool_progress("HTTP探测", "running")
        recon_results["http_probe"] = _execute_tool(
            "HTTP探测", target_asset, _run_http_probe, tool_logs, logger,
        )
        yield _yield_tool_progress("HTTP探测", "done")
        yield _yield_tool_progress("网页抓取", "running")
        recon_results["web_fetch"] = _execute_tool(
            "网页抓取", target_asset, _run_web_fetch, tool_logs, logger,
        )
        yield _yield_tool_progress("网页抓取", "done")
        yield _yield_tool_progress("目录扫描", "running")
        directory_scan_result = _execute_tool(
            "目录扫描", target_asset, _run_directory_scan, tool_logs, logger,
        )
        yield _yield_tool_progress("目录扫描", "done")
        recon_results["directory_scan"] = directory_scan_result
        yield _yield_tool_progress("漏洞扫描", "running")
        recon_results["vuln_scan"] = _execute_tool(
            "漏洞扫描", target_asset, _run_vuln_scan, tool_logs, logger,
        )
        yield _yield_tool_progress("漏洞扫描", "done")

    elif is_ip_asset(detected_target):
        yield _yield_tool_progress("CDN检测", "running")
        recon_results["cdn_check"] = _execute_tool(
            "CDN检测", detected_target, _run_cdn_check, tool_logs, logger,
        )
        yield _yield_tool_progress("CDN检测", "done")
        if _is_shodan_available():
            yield _yield_tool_progress("IP信息查询", "running")
            recon_results["ip_info"] = _execute_tool(
                "IP信息查询", detected_target, _run_ip_info, tool_logs, logger,
            )
            yield _yield_tool_progress("IP信息查询", "done")
        yield _yield_tool_progress("端口扫描", "running")
        recon_results["port_scan"] = _execute_tool(
            "端口扫描", detected_target, _run_port_scan, tool_logs, logger,
        )
        yield _yield_tool_progress("端口扫描", "done")
        yield _yield_tool_progress("HTTP探测", "running")
        recon_results["http_probe"] = _execute_tool(
            "HTTP探测", target_asset, _run_http_probe, tool_logs, logger,
        )
        yield _yield_tool_progress("HTTP探测", "done")
        if _is_web_target(target_asset):
            yield _yield_tool_progress("网页抓取", "running")
            recon_results["web_fetch"] = _execute_tool(
                "网页抓取", target_asset, _run_web_fetch, tool_logs, logger,
            )
            yield _yield_tool_progress("网页抓取", "done")
            yield _yield_tool_progress("目录扫描", "running")
            directory_scan_result = _execute_tool(
                "目录扫描", target_asset, _run_directory_scan, tool_logs, logger,
            )
            yield _yield_tool_progress("目录扫描", "done")
            recon_results["directory_scan"] = directory_scan_result
        yield _yield_tool_progress("漏洞扫描", "running")
        recon_results["vuln_scan"] = _execute_tool(
            "漏洞扫描", target_asset, _run_vuln_scan, tool_logs, logger,
        )
        yield _yield_tool_progress("漏洞扫描", "done")

    elif is_local_asset(detected_target):
        yield _yield_tool_progress("端口扫描", "running", "目标: 127.0.0.1")
        recon_results["port_scan"] = _execute_tool(
            "端口扫描", "127.0.0.1", _run_port_scan, tool_logs, logger,
        )
        yield _yield_tool_progress("端口扫描", "done")
        yield _yield_tool_progress("HTTP探测", "running")
        recon_results["http_probe"] = _execute_tool(
            "HTTP探测", target_asset, _run_http_probe, tool_logs, logger,
        )
        yield _yield_tool_progress("HTTP探测", "done")
        yield _yield_tool_progress("网页抓取", "running")
        recon_results["web_fetch"] = _execute_tool(
            "网页抓取", target_asset, _run_web_fetch, tool_logs, logger,
        )
        yield _yield_tool_progress("网页抓取", "done")
        yield _yield_tool_progress("目录扫描", "running")
        directory_scan_result = _execute_tool(
            "目录扫描", target_asset, _run_directory_scan, tool_logs, logger,
        )
        yield _yield_tool_progress("目录扫描", "done")
        recon_results["directory_scan"] = directory_scan_result
        yield _yield_tool_progress("漏洞扫描", "running")
        recon_results["vuln_scan"] = _execute_tool(
            "漏洞扫描", target_asset, _run_vuln_scan, tool_logs, logger,
        )
        yield _yield_tool_progress("漏洞扫描", "done")

    print_separator()

    yield {
        "messages": [],
        "directory_scan_result": directory_scan_result,
        "recon_results": recon_results,
        "tool_logs": tool_logs,
    }
