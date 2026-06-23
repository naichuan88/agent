"""
工具路径解析模块
统一管理所有外部工具的路径，支持项目内打包和系统全局两种模式

优先级：项目内 bin/ 目录 > 系统 PATH
"""

import os
import shutil
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
_TOOLS_DIR = Path(__file__).resolve().parent
_BIN_DIR = _TOOLS_DIR / "bin"


def get_tool_path(tool_name: str) -> str:
    """
    获取外部工具的可执行文件路径

    参数:
        tool_name: 工具名称（不含扩展名），如 "subfinder"、"httpx-tool"、"nuclei"

    返回:
        工具的完整路径字符串

    异常:
        FileNotFoundError: 工具在项目内和系统中均未找到
    """
    exe_name = f"{tool_name}.exe" if os.name == "nt" else tool_name

    local_path = _BIN_DIR / exe_name
    if local_path.exists():
        return str(local_path)

    system_path = shutil.which(exe_name)
    if system_path:
        return system_path

    raise FileNotFoundError(
        f"工具 '{tool_name}' 未找到。"
        f"已检查: 项目内({_BIN_DIR}) 和 系统 PATH。"
    )


def get_dirsearch_path() -> str:
    """获取 dirsearch 脚本路径"""
    script_path = _TOOLS_DIR / "dirsearch" / "dirsearch.py"
    if script_path.exists():
        return str(script_path)
    raise FileNotFoundError(f"dirsearch 未找到: {script_path}")


def get_spiderfoot_path() -> str:
    """获取 SpiderFoot 入口脚本路径"""
    script_path = _TOOLS_DIR / "spiderfoot-src" / "sf.py"
    if script_path.exists():
        return str(script_path)
    raise FileNotFoundError(f"SpiderFoot 未找到: {script_path}")


def get_subfinder_path() -> str:
    """获取 subfinder 可执行文件路径"""
    return get_tool_path("subfinder")


def get_httpx_tool_path() -> str:
    """获取 Go 版 httpx 探测工具路径（非 Python httpx 库）"""
    return get_tool_path("httpx-tool")


def get_nuclei_path() -> str:
    """获取 nuclei 可执行文件路径"""
    return get_tool_path("nuclei")


def get_cdncheck_path() -> str:
    """获取 cdncheck 可执行文件路径（CDN/云/WAF 检测）"""
    return get_tool_path("cdncheck")


def get_naabu_path() -> str:
    """获取 naabu 可执行文件路径（高速端口扫描）"""
    return get_tool_path("naabu")


def get_hydra_path() -> str:
    """获取 hydra 可执行文件路径（弱口令爆破）"""
    exe_name = "hydra.exe" if os.name == "nt" else "hydra"
    
    local_path = _BIN_DIR / exe_name
    if local_path.exists():
        return str(local_path)
    
    hydra_dir_path = _TOOLS_DIR / "thc-hydra" / exe_name
    if hydra_dir_path.exists():
        return str(hydra_dir_path)
    
    system_path = shutil.which(exe_name)
    if system_path:
        return system_path
    
    raise FileNotFoundError(
        f"工具 'hydra' 未找到。"
        f"已检查: 项目内({_BIN_DIR})、thc-hydra目录和系统 PATH。"
        f"请安装 hydra 工具。"
    )


def get_sqlmap_path() -> str:
    """获取 sqlmap 脚本路径（SQL注入检测）"""
    script_path = _TOOLS_DIR / "sqlmap" / "sqlmap.py"
    if script_path.exists():
        return str(script_path)
    raise FileNotFoundError(f"sqlmap 未找到: {script_path}")


def list_available_tools() -> dict:
    """
    列出所有工具的可用状态

    返回:
        字典，key 为工具名，value 为 {"path": 路径, "source": "local"|"system"|"未安装"}
    """
    tools = {
        "subfinder": get_subfinder_path,
        "httpx-tool": get_httpx_tool_path,
        "nuclei": get_nuclei_path,
        "cdncheck": get_cdncheck_path,
        "naabu": get_naabu_path,
        "hydra": get_hydra_path,
        "sqlmap": get_sqlmap_path,
        "dirsearch": get_dirsearch_path,
        "spiderfoot": get_spiderfoot_path,
    }

    result = {}
    for name, getter in tools.items():
        try:
            path = getter()
            source = "local" if str(_BIN_DIR) in path else "system"
            result[name] = {"path": path, "source": source}
        except FileNotFoundError:
            result[name] = {"path": "", "source": "未安装"}

    return result
