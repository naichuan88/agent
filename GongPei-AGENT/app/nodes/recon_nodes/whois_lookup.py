"""
WHOIS查询节点模块

查询目标域名的WHOIS信息，获取域名注册信息
"""

from app.nodes.state import WorkflowState


def whois_lookup_node(state: WorkflowState) -> dict:
    """
    WHOIS查询节点

    查询目标域名的WHOIS信息，获取域名注册信息

    参数:
        state: 当前工作流状态

    返回:
        更新后的工作流状态（仅包含修改的字段）
    """
    return {}
