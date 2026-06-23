"""
通用对话节点测试模块

测试 general_react_node 的核心功能
"""

from unittest.mock import MagicMock, patch

from langchain_core.messages import AIMessage, HumanMessage

from app.nodes.state import WorkflowState


def _make_stream_chunks(messages_list: list) -> list[dict]:
    """构造 graph.stream() 返回的 chunk 列表"""
    return [{"agent": {"messages": messages_list}}]


class TestGeneralReactNode:
    """测试通用对话节点"""

    def test_general_react_node_with_message(self):
        """
        Given: 工作流状态包含用户消息
        When: 调用 general_react_node（生成器模式）
        Then: 流式产出中间状态，最终产出包含响应的完整状态
        """
        from app.nodes.general_react import general_react_node

        ai_msg = AIMessage(content="你好！有什么可以帮助你的？")
        mock_chunks = _make_stream_chunks([ai_msg])

        with patch("app.nodes.general_react._get_general_react_graph") as mock_get_graph:
            mock_graph = MagicMock()
            mock_graph.stream.return_value = iter(mock_chunks)
            mock_get_graph.return_value = mock_graph

            state: WorkflowState = {
                "messages": [HumanMessage(content="你好")],
                "intent": "general",
                "target_asset": None,
                "session_id": "test-session-001",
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

            results = list(general_react_node(state))
            final_result = results[-1]

            assert final_result is not None
            assert "messages" in final_result
            assert "final_response" in final_result

    def test_general_react_node_empty_messages(self):
        """
        Given: 工作流状态消息列表为空
        When: 调用 general_react_node（生成器模式）
        Then: 产出包含空消息和 None final_response 的状态
        """
        from app.nodes.general_react import general_react_node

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

        results = list(general_react_node(state))
        result = results[-1]

        assert result["messages"] == []
        assert result["final_response"] is None

    def test_general_react_node_exception_handling(self):
        """
        Given: LLM调用抛出异常
        When: 调用 general_react_node（生成器模式）
        Then: 产出包含异常信息的错误状态
        """
        from app.nodes.general_react import general_react_node

        with patch("app.nodes.general_react._get_general_react_graph") as mock_get_graph:
            mock_graph = MagicMock()
            mock_graph.stream.side_effect = Exception("LLM服务不可用")
            mock_get_graph.return_value = mock_graph

            state: WorkflowState = {
                "messages": [HumanMessage(content="测试")],
                "intent": "general",
                "target_asset": None,
                "session_id": "test-session-003",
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

            results = list(general_react_node(state))
            result = results[-1]

            assert results is not None
            assert len(results) > 0
            assert result["final_response"] is not None
            assert "通用对话处理异常" in result["final_response"]


class TestGeneralReactGraph:
    """测试 GeneralReactGraph 类"""

    def test_general_react_graph_creation(self):
        """
        Given: 创建 GeneralReactGraph 实例
        When: 检查属性
        Then: 包含 llm、tools、graph 属性
        """
        from app.nodes.general_react import GeneralReactGraph

        with patch("app.nodes.general_react.get_llm") as mock_get_llm:
            mock_llm = MagicMock()
            mock_get_llm.return_value = mock_llm

            graph = GeneralReactGraph()

            assert graph.llm is not None
            assert graph.tools is not None
            assert graph.graph is not None

    def test_general_react_graph_tools(self):
        """
        Given: 创建 GeneralReactGraph 实例
        When: 检查工具列表
        Then: 包含 write_file_tool、read_file_tool、bash_tool
        """
        from app.nodes.general_react import GeneralReactGraph

        with patch("app.nodes.general_react.get_llm") as mock_get_llm:
            mock_llm = MagicMock()
            mock_get_llm.return_value = mock_llm

            graph = GeneralReactGraph()
            tool_names = [t.name for t in graph.tools]

            assert "write_file_tool" in tool_names
            assert "read_file_tool" in tool_names
            assert "bash_tool" in tool_names


class TestGongPeiAgent:
    """测试 GongPeiAgent 类"""

    def test_gongpei_agent_creation(self):
        """
        Given: 创建 GongPeiAgent 实例
        When: 检查属性
        Then: 包含 graph 和 _react_graph 属性
        """
        from app.agent import GongPeiAgent

        with patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"}):
            agent = GongPeiAgent()

            assert agent.graph is not None
            assert agent._react_graph is not None

    def test_gongpei_agent_simple_agent_alias(self):
        """
        Given: 导入 SimpleAgent
        When: 检查类型
        Then: SimpleAgent 是 GongPeiAgent 的别名
        """
        from app.agent import GongPeiAgent, SimpleAgent

        assert SimpleAgent is GongPeiAgent

    def test_gongpei_agent_build_initial_state(self):
        """
        Given: GongPeiAgent 实例
        When: 调用 _build_initial_state
        Then: 返回正确的 WorkflowState
        """
        from app.agent import GongPeiAgent

        with patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"}):
            agent = GongPeiAgent()

            state = agent._build_initial_state(
                message="测试消息",
                thread_id="test-thread-001",
                enhanced_message="增强后的测试消息"
            )

            assert state["intent"] == "unknown"
            assert state["target_asset"] is None
            assert state["session_id"] == "test-thread-001"
            assert state["authorized"] is False
            assert state["final_response"] is None


class TestWorkflowStateWithFinalResponse:
    """测试扩展后的 WorkflowState"""

    def test_workflow_state_with_final_response(self):
        """
        Given: 创建包含 final_response 的状态
        When: 检查字段
        Then: final_response 字段存在
        """
        state: WorkflowState = {
            "messages": [HumanMessage(content="测试")],
            "intent": "general",
            "target_asset": None,
            "session_id": "test-session-004",
            "authorized": False,
            "recon_plan": None,
            "selected_tools": None,
            "scan_config": None,
            "final_response": "这是最终响应",
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        assert state["final_response"] == "这是最终响应"

    def test_workflow_state_null_final_response(self):
        """
        Given: 创建 final_response 为 None 的状态
        When: 检查字段
        Then: final_response 为 None
        """
        state: WorkflowState = {
            "messages": [],
            "intent": "unknown",
            "target_asset": None,
            "session_id": "test-session-005",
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

        assert state["final_response"] is None
