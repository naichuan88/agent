"""
IP信息查询节点模块

查询目标IP的归属和地理位置信息
"""

from app.nodes.state import WorkflowState


def ip_info_node(state: WorkflowState) -> dict:
    """
    IP信息查询节点

    查询目标IP的归属和地理位置信息

    参数:
        state: 当前工作流状态

    返回:
        更新后的工作流状态（仅包含修改的字段）
    """
    return {}
