"""
领域模型定义模块

定义信息收集阶段的业务模型
"""

from typing import Any, Literal, Optional

from typing_extensions import TypedDict


class ReconTask(TypedDict):
    """
    信息收集任务

    定义单个信息收集任务的结构

    Attributes:
        task_type: 任务类型
        enabled: 是否启用该任务
        priority: 任务优先级，1-5，1为最高优先级
        description: 任务描述
    """

    task_type: Literal[
        "directory_scan", "subdomain_enum", "whois_lookup", "ip_info", "port_scan"
    ]
    enabled: bool
    priority: int
    description: str


class ScanConfig(TypedDict):
    """
    扫描配置

    定义扫描任务的配置参数

    Attributes:
        timeout: 超时时间（秒）
        max_depth: 最大扫描深度
        scan_mode: 扫描模式，quick(快速)、normal(标准)、deep(深度)
        rate_limit: 请求速率限制（每秒请求数）
    """

    timeout: int
    max_depth: int
    scan_mode: Literal["quick", "normal", "deep"]
    rate_limit: int


class SelectedTool(TypedDict):
    """
    选定的工具

    定义选定的扫描工具及其参数配置

    Attributes:
        name: 工具名称
        task_type: 对应的任务类型
        parameters: 工具参数配置
    """

    name: str
    task_type: str
    parameters: dict[str, Any]


RiskLevel = Literal["low", "medium", "high", "critical"]


class DirectoryScanResult(TypedDict):
    """
    目录扫描结果

    定义单个目录扫描结果的结构

    Attributes:
        target_url: 目标URL
        status: HTTP状态码
        content_length: 响应内容长度
        content_type: 响应内容类型
        redirect: 重定向地址
    """

    target_url: str
    status: int
    content_length: int
    content_type: str
    redirect: Optional[str]


class DirectoryScanOutput(TypedDict):
    """
    目录扫描输出

    定义目录扫描任务的输出结构

    Attributes:
        success: 扫描是否成功
        error: 错误信息
        results: 扫描结果列表
        scan_time: 扫描耗时（秒）
        total_found: 发现的总数
    """

    success: bool
    error: Optional[str]
    results: list[DirectoryScanResult]
    scan_time: float
    total_found: int


class ToolLog(TypedDict):
    """
    工具执行日志

    记录单个工具的执行信息

    Attributes:
        tool_name: 工具名称
        target: 执行目标
        params: 工具参数
        status: 执行状态，success 或 error
        duration: 执行耗时（秒）
        result_summary: 结果摘要，不超过200字
        timestamp: ISO格式时间戳
    """

    tool_name: str
    target: str
    params: dict
    status: Literal["success", "error"]
    duration: float
    result_summary: str
    timestamp: str
