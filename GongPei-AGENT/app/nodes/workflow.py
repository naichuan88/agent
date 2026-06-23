"""
工作流创建入口模块

提供工珮工作流的创建入口，支持 interrupt_before 机制
在报告生成节点前暂停，等待用户选择报告格式
"""

from langgraph.checkpoint.memory import MemorySaver

from app.nodes.graph_builder import build_main_workflow


def create_gongpei_workflow():
    """
    创建工珮工作流

    使用 MemorySaver 作为检查点存储，支持 interrupt_before 机制。
    在 report_generator 节点前暂停，允许 CLI 层获取用户格式选择后再恢复执行。

    返回:
        编译后的工作流图（含检查点）
    """
    workflow = build_main_workflow()
    checkpointer = MemorySaver()
    return workflow.compile(
        checkpointer=checkpointer,
        interrupt_before=["report_generator"],
    )
