"""
图构建器模块

负责构建 LangGraph 工作流图，添加节点和边
所有节点扁平注册在主图中，避免子图导致生成器节点流式输出中断
"""

from langgraph.graph import END, StateGraph

from app.nodes.general_react import general_react_node
from app.nodes.intent_router import intent_router_node, route_by_intent, unauthorized_intercept_node
from app.nodes.recon_nodes import (
    default_recon_node,
    recon_aggregator_node,
    tool_dispatcher_node,
)
from app.nodes.recon_planner import deep_recon_planner_node, route_deep_scan
from app.nodes.state import WorkflowState
from app.nodes.pentest_react import pentest_react_node
from app.nodes.report_generator import report_generator_node
from app.nodes.threat_modeling import threat_modeling_node


def _route_after_aggregation(state: WorkflowState) -> str:
    """
    聚合后路由：根据 deep_scan_results 判断是首次聚合还是二次聚合

    首次聚合时 deep_scan_results 为 None 或空 → 进入 deep_recon_planner
    二次聚合时 deep_scan_results 已被 tool_dispatcher 设置为非空 dict → 进入 threat_modeling
    """
    deep_results = state.get("deep_scan_results")
    if deep_results and isinstance(deep_results, dict) and len(deep_results) > 0:
        return "threat_modeling"
    return "deep_recon_planner"


def build_main_workflow() -> StateGraph:
    """
    构建主工作流（扁平化架构）

    所有节点直接注册在主图中，不使用子图嵌套。
    这确保生成器节点（threat_modeling、pentest_react、report_generator）
    的中间 yield 能被 stream_mode="updates" 正确传播到上层消费者。

    工作流：
    intent_router → general_react → END
                  → unauthorized_intercept → END
                  → default_recon → recon_aggregator → deep_recon_planner → tool_dispatcher → recon_aggregator
                                                                    → threat_modeling → pentest_react → report_generator → END

    返回:
        配置好的 StateGraph 实例
    """

    workflow = StateGraph(WorkflowState)

    workflow.add_node("intent_router", intent_router_node)
    workflow.add_node("general_react", general_react_node)
    workflow.add_node("unauthorized_intercept", unauthorized_intercept_node)
    workflow.add_node("default_recon", default_recon_node)
    workflow.add_node("recon_aggregator", recon_aggregator_node)
    workflow.add_node("deep_recon_planner", deep_recon_planner_node)
    workflow.add_node("tool_dispatcher", tool_dispatcher_node)
    workflow.add_node("threat_modeling", threat_modeling_node)
    workflow.add_node("pentest_react", pentest_react_node)
    workflow.add_node("report_generator", report_generator_node)

    workflow.set_entry_point("intent_router")

    workflow.add_conditional_edges(
        "intent_router",
        route_by_intent,
        {
            "default_recon": "default_recon",
            "general_react": "general_react",
            "unauthorized_intercept": "unauthorized_intercept",
        },
    )

    workflow.add_edge("default_recon", "recon_aggregator")

    workflow.add_conditional_edges(
        "recon_aggregator",
        _route_after_aggregation,
        {
            "deep_recon_planner": "deep_recon_planner",
            "threat_modeling": "threat_modeling",
        },
    )

    workflow.add_conditional_edges(
        "deep_recon_planner",
        route_deep_scan,
        {
            "tool_dispatcher": "tool_dispatcher",
            "threat_modeling": "threat_modeling",
        },
    )

    workflow.add_edge("tool_dispatcher", "recon_aggregator")
    workflow.add_edge("threat_modeling", "pentest_react")
    workflow.add_edge("pentest_react", "report_generator")
    workflow.add_edge("report_generator", END)
    workflow.add_edge("general_react", END)
    workflow.add_edge("unauthorized_intercept", END)

    return workflow
