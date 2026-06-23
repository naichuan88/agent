"""
工作流状态定义模块测试

测试 WorkflowState 类型定义的正确性
"""

from typing import get_type_hints
from langchain_core.messages import HumanMessage, AIMessage


class TestWorkflowStateDefinition:
    """测试 WorkflowState 类型定义"""

    def test_state_has_required_fields(self):
        """验证状态包含所有必需字段"""
        from app.nodes.state import WorkflowState

        hints = get_type_hints(WorkflowState)

        # 验证必需字段存在
        assert "messages" in hints, "状态必须包含 messages 字段"
        assert "intent" in hints, "状态必须包含 intent 字段"
        assert "target_asset" in hints, "状态必须包含 target_asset 字段"
        assert "session_id" in hints, "状态必须包含 session_id 字段"
        assert "authorized" in hints, "状态必须包含 authorized 字段"

    def test_state_can_create_with_valid_data(self):
        """验证可以使用有效数据创建状态实例"""
        from app.nodes.state import WorkflowState

        # 创建有效的状态数据
        state: WorkflowState = {
            "messages": [HumanMessage(content="测试消息")],
            "intent": "security",
            "target_asset": "example.com",
            "session_id": "test-session-001",
            "authorized": True,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        # 验证字段值
        assert len(state["messages"]) == 1
        assert state["intent"] == "security"
        assert state["target_asset"] == "example.com"
        assert state["session_id"] == "test-session-001"
        assert state["authorized"] is True

    def test_intent_literal_values(self):
        """验证 intent 字段只能是预定义的三个值"""
        from app.nodes.state import WorkflowState
        import typing

        hints = get_type_hints(WorkflowState)
        intent_type = hints["intent"]

        # 获取 Literal 类型的可选值
        if hasattr(typing, "get_args"):
            literal_args = typing.get_args(intent_type)
            assert "security" in literal_args, "intent 必须支持 'security' 值"
            assert "general" in literal_args, "intent 必须支持 'general' 值"
            assert "unknown" in literal_args, "intent 必须支持 'unknown' 值"

    def test_target_asset_can_be_none(self):
        """验证 target_asset 字段可以为 None"""
        from app.nodes.state import WorkflowState

        # target_asset 为 None 的状态
        state: WorkflowState = {
            "messages": [],
            "intent": "unknown",
            "target_asset": None,
            "session_id": "test-session-002",
            "authorized": False,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        assert state["target_asset"] is None

    def test_messages_field_accepts_message_list(self):
        """验证 messages 字段可以接受消息列表"""
        from app.nodes.state import WorkflowState

        # 创建包含多种消息类型的状态
        state: WorkflowState = {
            "messages": [
                HumanMessage(content="用户提问"),
                AIMessage(content="AI回答"),
            ],
            "intent": "general",
            "target_asset": None,
            "session_id": "test-session-003",
            "authorized": False,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        assert len(state["messages"]) == 2
        assert isinstance(state["messages"][0], HumanMessage)
        assert isinstance(state["messages"][1], AIMessage)

    def test_state_is_typed_dict(self):
        """验证 WorkflowState 是 TypedDict 类型"""
        from app.nodes.state import WorkflowState

        # 验证 WorkflowState 是 TypedDict 的子类
        assert issubclass(WorkflowState, dict) or hasattr(
            WorkflowState, "__annotations__"
        ), "WorkflowState 必须是 TypedDict 类型"

    def test_state_docstring_exists(self):
        """验证状态类型有文档字符串说明"""
        from app.nodes.state import WorkflowState

        # 验证存在文档字符串
        assert WorkflowState.__doc__ is not None, "WorkflowState 必须有文档字符串"
        assert "工作流" in WorkflowState.__doc__ or "状态" in WorkflowState.__doc__, (
            "文档字符串应描述工作流状态"
        )


class TestWorkflowStateUsage:
    """测试 WorkflowState 的实际使用场景"""

    def test_security_intent_state(self):
        """测试安全意图状态创建"""
        from app.nodes.state import WorkflowState

        state: WorkflowState = {
            "messages": [HumanMessage(content="请对 test.edu.cn 进行渗透测试")],
            "intent": "security",
            "target_asset": "test.edu.cn",
            "session_id": "security-session-001",
            "authorized": True,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        assert state["intent"] == "security"
        assert state["authorized"] is True
        assert state["target_asset"] == "test.edu.cn"

    def test_general_intent_state(self):
        """测试一般意图状态创建"""
        from app.nodes.state import WorkflowState

        state: WorkflowState = {
            "messages": [HumanMessage(content="今天天气怎么样？")],
            "intent": "general",
            "target_asset": None,
            "session_id": "general-session-001",
            "authorized": False,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        assert state["intent"] == "general"
        assert state["target_asset"] is None

    def test_unknown_intent_state(self):
        """测试未知意图状态创建"""
        from app.nodes.state import WorkflowState

        state: WorkflowState = {
            "messages": [HumanMessage(content="...")],
            "intent": "unknown",
            "target_asset": None,
            "session_id": "unknown-session-001",
            "authorized": False,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        assert state["intent"] == "unknown"
