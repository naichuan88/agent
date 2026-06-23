"""
子域名收集节点模块

对目标域名进行子域名收集，发现更多资产入口
"""

from app.nodes.state import WorkflowState


def subdomain_enum_node(state: WorkflowState) -> dict:
    """
    子域名收集节点

    对目标域名进行子域名收集，发现更多资产入口

    参数:
        state: 当前工作流状态

    返回:
        更新后的工作流状态（仅包含修改的字段）
    """
    return {}
