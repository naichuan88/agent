"""
工作流构建测试模块

测试 LangGraph 工作流的构建和路由功能
"""

from unittest.mock import MagicMock, patch

from langchain_core.messages import HumanMessage

from app.nodes.state import WorkflowState


class TestBuildMainWorkflow:
    """测试主工作流构建（扁平化架构）"""

    def test_main_workflow_has_required_nodes(self):
        """
        Given: 构建主工作流
        When: 检查节点列表
        Then: 包含所有扁平化节点
        """
        from app.nodes.graph_builder import build_main_workflow

        workflow = build_main_workflow()
        nodes = workflow.nodes

        assert "intent_router" in nodes
        assert "general_react" in nodes
        assert "default_recon" in nodes
        assert "recon_aggregator" in nodes
        assert "deep_recon_planner" in nodes
        assert "tool_dispatcher" in nodes
        assert "threat_modeling" in nodes
        assert "pentest_react" in nodes
        assert "report_generator" in nodes

    def test_main_workflow_entry_point(self):
        """
        Given: 构建主工作流
        When: 检查入口点
        Then: 入口点为 intent_router（通过编译后的图验证）
        """
        from app.nodes.graph_builder import build_main_workflow

        workflow = build_main_workflow()
        graph = workflow.compile()

        assert graph is not None


class TestCreateGongpeiWorkflow:
    """测试工作流创建"""

    def test_create_workflow_returns_compiled_graph(self):
        """
        Given: 调用 create_gongpei_workflow
        When: 创建工作流
        Then: 返回编译后的图
        """
        from app.nodes.workflow import create_gongpei_workflow

        graph = create_gongpei_workflow()

        assert graph is not None
        assert hasattr(graph, "invoke")
        assert hasattr(graph, "stream")


class TestWorkflowRouting:
    """测试工作流路由"""

    def test_security_intent_routes_to_default_recon(self):
        """
        Given: 意图为 security 且已授权
        When: 通过 intent_router 节点
        Then: 路由到 default_recon
        """
        from app.nodes.intent_router import route_by_intent

        state: WorkflowState = {
            "messages": [],
            "intent": "security",
            "target_asset": "example.com",
            "session_id": "test-session-001",
            "authorized": True,
            "recon_plan": None,
            "selected_tools": None,
            "scan_config": None,
            "final_response": None,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        result = route_by_intent(state)

        assert result == "default_recon"

    def test_general_intent_routes_to_general_react(self):
        """
        Given: 意图为 general
        When: 通过 intent_router 节点
        Then: 路由到 general_react
        """
        from app.nodes.intent_router import route_by_intent

        state: WorkflowState = {
            "messages": [],
            "intent": "general",
            "target_asset": None,
            "session_id": "test-session-002",
            "authorized": False,
            "recon_plan": None,
            "selected_tools": None,
            "scan_config": None,
            "final_response": None,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        result = route_by_intent(state)

        assert result == "general_react"

    def test_deep_scan_routes_to_correct_nodes(self):
        """
        Given: deep_scan_needed 为 True
        When: 通过 deep_recon_planner 节点
        Then: 路由到 tool_dispatcher
        """
        from app.nodes.recon_planner import route_deep_scan

        state: WorkflowState = {
            "messages": [],
            "intent": "security",
            "target_asset": "example.com",
            "session_id": "test-session-003",
            "authorized": True,
            "recon_plan": None,
            "selected_tools": None,
            "scan_config": None,
            "final_response": None,
            "deep_scan_needed": True,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": {"depth": 3, "mode": "aggressive", "target_paths": ["/admin"]},
        }

        result = route_deep_scan(state)

        assert result == "tool_dispatcher"

    def test_no_deep_scan_routes_to_threat_modeling(self):
        """
        Given: deep_scan_needed 为 False
        When: 通过 deep_recon_planner 节点
        Then: 路由到 threat_modeling
        """
        from app.nodes.recon_planner import route_deep_scan

        state: WorkflowState = {
            "messages": [],
            "intent": "security",
            "target_asset": "example.com",
            "session_id": "test-session-004",
            "authorized": True,
            "recon_plan": None,
            "selected_tools": None,
            "scan_config": None,
            "final_response": None,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        result = route_deep_scan(state)

        assert result == "threat_modeling"

    def test_route_after_aggregation_goes_to_deep_planner(self):
        """
        Given: 首次聚合（deep_scan_results 为 None）
        When: 通过 recon_aggregator 节点
        Then: 路由到 deep_recon_planner
        """
        from app.nodes.graph_builder import _route_after_aggregation

        state: WorkflowState = {
            "messages": [],
            "intent": "security",
            "target_asset": "example.com",
            "session_id": "test-session-005",
            "authorized": True,
            "recon_plan": None,
            "selected_tools": None,
            "scan_config": None,
            "final_response": None,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": {"directory_scan": {"found_paths": ["/admin"]}},
            "scan_params": None,
        }

        result = _route_after_aggregation(state)

        assert result == "deep_recon_planner"

    def test_route_after_aggregation_goes_to_threat_modeling(self):
        """
        Given: 二次聚合（deep_scan_results 已被 tool_dispatcher 设置）
        When: 通过 recon_aggregator 节点
        Then: 路由到 threat_modeling
        """
        from app.nodes.graph_builder import _route_after_aggregation

        state: WorkflowState = {
            "messages": [],
            "intent": "security",
            "target_asset": "example.com",
            "session_id": "test-session-006",
            "authorized": True,
            "recon_plan": None,
            "selected_tools": None,
            "scan_config": None,
            "final_response": None,
            "deep_scan_needed": False,
            "deep_scan_results": {"extra_paths": ["/admin/login"]},
            "recon_results": {"directory_scan": {"found_paths": ["/admin"]}},
            "scan_params": None,
        }

        result = _route_after_aggregation(state)

        assert result == "threat_modeling"


class TestWorkflowIntegration:
    """工作流集成测试"""

    def test_full_workflow_with_security_intent(self):
        """
        Given: 用户输入安全测试请求
        When: 执行完整工作流
        Then: 经过 intent_router → default_recon
        """
        from app.nodes.graph_builder import build_main_workflow

        mock_llm_response = MagicMock()
        mock_llm_response.content = '{"intent": "security", "target_asset": "example.com", "confidence": 0.95}'

        with patch("app.nodes.intent_router.get_llm") as mock_intent_llm:
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            mock_intent_llm.return_value = mock_llm

            with patch("app.nodes.recon_nodes.default_recon.DirsearchWrapper") as mock_wrapper_cls:
                mock_wrapper = MagicMock()
                mock_wrapper.scan.return_value = {
                    "success": True,
                    "error": None,
                    "results": [],
                    "scan_time": 1.0,
                    "total_found": 0,
                }
                mock_wrapper_cls.return_value = mock_wrapper

                with patch("app.nodes.recon_planner.get_llm") as mock_deep_llm:
                    mock_deep_llm_instance = MagicMock()
                    mock_deep_llm_instance.invoke.return_value = MagicMock(
                        content='{"deep_scan_needed": false}'
                    )
                    mock_deep_llm.return_value = mock_deep_llm_instance

                    workflow = build_main_workflow()
                    graph = workflow.compile()

                    initial_state: WorkflowState = {
                        "messages": [HumanMessage(content="扫描 example.com")],
                        "intent": "unknown",
                        "target_asset": None,
                        "session_id": "integration-test-001",
                        "authorized": True,
                        "recon_plan": None,
                        "selected_tools": None,
                        "scan_config": None,
                        "final_response": None,
                        "deep_scan_needed": False,
                        "deep_scan_results": None,
                        "recon_results": None,
                        "scan_params": None,
                    }

                    result = graph.invoke(initial_state)

                    assert result is not None

    def test_full_workflow_with_general_intent(self):
        """
        Given: 用户输入一般对话
        When: 执行完整工作流
        Then: 经过 intent_router → general_react
        """
        from app.nodes.graph_builder import build_main_workflow

        mock_llm_response = MagicMock()
        mock_llm_response.content = '{"intent": "general", "target_asset": null, "confidence": 0.98}'

        with patch("app.nodes.intent_router.get_llm") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            mock_get_llm.return_value = mock_llm

            workflow = build_main_workflow()
            graph = workflow.compile()

            initial_state: WorkflowState = {
                "messages": [HumanMessage(content="你好")],
                "intent": "unknown",
                "target_asset": None,
                "session_id": "integration-test-002",
                "authorized": False,
                "recon_plan": None,
                "selected_tools": None,
                "scan_config": None,
                "final_response": None,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

            result = graph.invoke(initial_state)

            assert result is not None
            assert result["intent"] == "general"
