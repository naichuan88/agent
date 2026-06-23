"""
工作流状态定义模块

定义 LangGraph 工作流中各节点共享的状态结构
"""

from typing import Annotated, Literal, Optional

from langchain_core.messages import BaseMessage
from langgraph.graph import add_messages
from typing_extensions import TypedDict

from app.nodes.models import DirectoryScanOutput, ReconTask, ScanConfig, SelectedTool, ToolLog


class WorkflowState(TypedDict):
    """
    工作流状态

    在 LangGraph 工作流的各节点之间传递的共享状态对象

    Attributes:
        messages: 对话消息列表，包含用户和AI的交互历史
        intent: 意图类型，可选值为 'security'(安全测试)、'general'(一般对话)、'unknown'(未知)
        target_asset: 目标资产地址，可以是域名或IP地址，非安全意图时为None
        session_id: 会话唯一标识符，用于追踪和关联会话
        authorized: 资产授权状态，True表示已获得授权可进行测试
        recon_plan: 信息收集计划，包含多个信息收集任务
        selected_tools: 选定的工具列表及其参数配置
        scan_config: 扫描配置参数
        directory_scan_result: 目录扫描结果，包含扫描输出数据
        final_response: 最终响应文本，用于存储节点的输出结果
        deep_scan_needed: 深度扫描决策结果，由 deep_recon_planner 设置
        deep_scan_results: 深度扫描额外结果，由 tool_dispatcher 设置
        recon_results: 侦察结果汇总字典，由 recon_aggregator 幂等合并
        scan_params: 深度扫描参数，由 deep_recon_planner 设置
        tool_logs: 工具执行日志列表，记录每个工具的执行信息
        threat_analysis: 威胁建模分析结果
        exploit_summary: 渗透测试验证汇总，由 pentest_react 节点设置
        verification_results: 漏洞验证结果列表，由 pentest_react 节点设置
        report_format: 报告输出格式（md/html/pdf/docx）
        report_content: 生成的报告 Markdown 内容
        report_path: 生成的报告文件路径
    """

    messages: Annotated[list[BaseMessage], add_messages]
    intent: Literal["security", "general", "unknown"]
    target_asset: Optional[str]
    session_id: str
    authorized: bool
    recon_plan: Optional[list[ReconTask]]
    selected_tools: Optional[list[SelectedTool]]
    scan_config: Optional[ScanConfig]
    directory_scan_result: Optional[DirectoryScanOutput]
    final_response: Optional[str]
    deep_scan_needed: bool
    deep_scan_results: Optional[dict]
    recon_results: Optional[dict]
    scan_params: Optional[dict]
    tool_logs: Optional[list[ToolLog]]
    threat_analysis: Optional[str]
    exploit_summary: Optional[str]
    verification_results: Optional[list[dict]]
    report_format: Optional[str]
    report_content: Optional[str]
    report_path: Optional[str]
