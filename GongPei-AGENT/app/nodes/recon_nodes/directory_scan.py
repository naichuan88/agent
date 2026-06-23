"""
目录扫描节点模块

对目标资产进行敏感目录扫描，发现隐藏目录和文件
"""

from typing import Any, Optional

from app.nodes.models import DirectoryScanOutput, SelectedTool
from app.nodes.state import WorkflowState
from app.tools.dirsearch.wrapper import DirsearchWrapper


def _get_directory_scan_tool(selected_tools: Optional[list[SelectedTool]]) -> Optional[SelectedTool]:
    for tool in (selected_tools or []):
        if tool.get("task_type") == "directory_scan":
            return tool
    return None


def _build_error_output(error: str) -> DirectoryScanOutput:
    return {
        "success": False,
        "error": error,
        "results": [],
        "scan_time": 0.0,
        "total_found": 0,
    }


def _ensure_url_protocol(target_asset: str) -> str:
    """
    确保目标URL包含协议前缀

    如果缺少 http:// 或 https://，默认添加 https://

    参数:
        target_asset: 目标资产字符串

    返回:
        带协议前缀的URL
    """
    stripped = target_asset.strip()
    if stripped.startswith("http://") or stripped.startswith("https://"):
        return stripped
    return f"https://{stripped}"


def _normalize_parameters(parameters: dict[str, Any]) -> dict[str, Any]:
    """
    标准化参数命名，兼容CLI风格和驼峰命名

    LLM可能返回CLI风格参数（如 exclude_status_codes, follow_redirects），
    也可能返回驼峰命名（如 extensions, threads），统一映射为代码内部使用的键名。

    参数:
        parameters: LLM返回的原始参数字典

    返回:
        标准化后的参数字典
    """
    normalized: dict[str, Any] = {}

    key_mapping = {
        "-u": "url",
        "-t": "threads",
        "-w": "wordlist",
        "-R": "max_depth",
        "-e": "extensions",
        "-timeout": "timeout",
        "--timeout": "timeout",
        "--exclude-status-codes": "exclude_status_codes",
        "--follow-redirects": "follow_redirects",
        "--random-agent": "random_agent",
        "exclude_status_codes": "exclude_status_codes",
        "exclude-status-codes": "exclude_status_codes",
        "follow_redirects": "follow_redirects",
        "follow-redirects": "follow_redirects",
        "random_agent": "random_agent",
        "random-agent": "random_agent",
        "extensions": "extensions",
        "e": "extensions",
        "threads": "threads",
        "t": "threads",
        "wordlist": "wordlist",
        "w": "wordlist",
        "max_depth": "max_depth",
        "R": "max_depth",
        "timeout": "timeout",
        "url": "url",
    }

    for raw_key, value in parameters.items():
        mapped_key = key_mapping.get(raw_key, raw_key)
        if mapped_key in normalized:
            existing = normalized[mapped_key]
            if isinstance(existing, list) and not isinstance(value, list):
                continue
        normalized[mapped_key] = value

    if "extensions" in normalized:
        ext = normalized["extensions"]
        if isinstance(ext, str):
            normalized["extensions"] = [e.strip() for e in ext.split(",") if e.strip()]

    if "threads" in normalized:
        try:
            normalized["threads"] = int(normalized["threads"])
        except (ValueError, TypeError):
            del normalized["threads"]

    if "max_depth" in normalized:
        try:
            normalized["max_depth"] = int(normalized["max_depth"])
        except (ValueError, TypeError):
            del normalized["max_depth"]

    if "timeout" in normalized:
        try:
            normalized["timeout"] = int(normalized["timeout"])
        except (ValueError, TypeError):
            del normalized["timeout"]

    return normalized


def directory_scan_node(state: WorkflowState) -> dict:
    """
    目录扫描节点

    对目标资产进行敏感目录扫描，发现隐藏目录和文件

    参数:
        state: 当前工作流状态

    返回:
        更新后的工作流状态（仅包含修改的字段）
    """
    target_asset = state.get("target_asset")
    scan_result: Optional[DirectoryScanOutput] = None

    if not target_asset or not target_asset.strip():
        scan_result = _build_error_output("目标资产为空，无法执行目录扫描")
    else:
        try:
            wrapper = DirsearchWrapper()
        except Exception as e:
            scan_result = _build_error_output(f"工具初始化失败: {e}")

        if scan_result is None:
            tool_config = _get_directory_scan_tool(state.get("selected_tools"))
            raw_parameters = tool_config.get("parameters", {}) if tool_config else {}
            parameters = _normalize_parameters(raw_parameters)

            if "url" in parameters and parameters["url"]:
                target_url = _ensure_url_protocol(str(parameters["url"]))
            else:
                target_url = _ensure_url_protocol(target_asset)

            extensions = parameters.get("extensions")
            threads = parameters.get("threads")
            wordlist = parameters.get("wordlist")
            max_depth = parameters.get("max_depth")
            exclude_status_codes = parameters.get("exclude_status_codes")
            follow_redirects = parameters.get("follow_redirects", True)
            random_agent = parameters.get("random_agent", True)

            raw_scan_config = state.get("scan_config")
            scan_mode = raw_scan_config.get("scan_mode", "normal") if raw_scan_config else "normal"
            timeout = parameters.get("timeout") or (raw_scan_config.get("timeout") if raw_scan_config else None)

            scan_result = wrapper.scan(
                target_url=target_url,
                extensions=extensions,
                wordlist=wordlist,
                threads=threads,
                max_depth=max_depth,
                scan_mode=scan_mode,
                timeout=timeout,
                exclude_status_codes=exclude_status_codes,
                follow_redirects=follow_redirects,
                random_agent=random_agent,
            )

    return {
        "directory_scan_result": scan_result,
    }
