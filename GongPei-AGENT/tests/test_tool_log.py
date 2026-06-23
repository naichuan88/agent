"""
工具执行日志测试模块

测试 ToolLog 类型定义及 WorkflowState 中 tool_logs 字段
"""

from langchain_core.messages import HumanMessage

from app.nodes.models import ToolLog
from app.nodes.state import WorkflowState


class TestToolLog:
    """测试 ToolLog 类型定义"""

    def test_tool_log_creation(self):
        """
        Given: 创建一条工具执行日志
        When: 填写所有字段
        Then: 日志包含所有必需字段且值正确
        """
        log: ToolLog = {
            "tool_name": "dirsearch",
            "target": "https://example.com",
            "params": {"threads": 10, "extensions": [".php"]},
            "status": "success",
            "duration": 12.5,
            "result_summary": "发现3个敏感目录",
            "timestamp": "2026-05-17T10:30:00+08:00",
        }

        assert log["tool_name"] == "dirsearch"
        assert log["target"] == "https://example.com"
        assert log["params"]["threads"] == 10
        assert log["status"] == "success"
        assert log["duration"] == 12.5
        assert log["result_summary"] == "发现3个敏感目录"
        assert log["timestamp"] == "2026-05-17T10:30:00+08:00"

    def test_tool_log_status_success(self):
        """
        Given: 工具执行成功
        When: status 设为 success
        Then: 日志正确记录成功状态
        """
        log: ToolLog = {
            "tool_name": "whois",
            "target": "example.com",
            "params": {},
            "status": "success",
            "duration": 3.2,
            "result_summary": "查询到注册信息",
            "timestamp": "2026-05-17T10:31:00+08:00",
        }

        assert log["status"] == "success"

    def test_tool_log_status_error(self):
        """
        Given: 工具执行失败
        When: status 设为 error
        Then: 日志正确记录错误状态
        """
        log: ToolLog = {
            "tool_name": "nmap",
            "target": "192.168.1.1",
            "params": {"ports": "1-1000"},
            "status": "error",
            "duration": 0.5,
            "result_summary": "连接超时，无法访问目标",
            "timestamp": "2026-05-17T10:32:00+08:00",
        }

        assert log["status"] == "error"


class TestWorkflowStateToolLogs:
    """测试 WorkflowState 中 tool_logs 字段"""

    def test_workflow_state_with_tool_logs(self):
        """
        Given: 创建包含工具日志的工作流状态
        When: 设置 tool_logs 字段
        Then: 状态正确保存工具日志
        """
        logs: list[ToolLog] = [
            {
                "tool_name": "dirsearch",
                "target": "https://example.com",
                "params": {},
                "status": "success",
                "duration": 10.0,
                "result_summary": "发现2个目录",
                "timestamp": "2026-05-17T10:30:00+08:00",
            }
        ]

        state: WorkflowState = {
            "messages": [HumanMessage(content="扫描 example.com")],
            "intent": "security",
            "target_asset": "example.com",
            "session_id": "test-session-001",
            "authorized": True,
            "recon_plan": None,
            "selected_tools": None,
            "scan_config": None,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
            "tool_logs": logs,
        }

        assert state["tool_logs"] is not None
        assert len(state["tool_logs"]) == 1
        assert state["tool_logs"][0]["tool_name"] == "dirsearch"

    def test_workflow_state_tool_logs_none(self):
        """
        Given: 创建不含工具日志的工作流状态
        When: tool_logs 为 None
        Then: 状态正确创建
        """
        state: WorkflowState = {
            "messages": [HumanMessage(content="你好")],
            "intent": "general",
            "target_asset": None,
            "session_id": "test-session-002",
            "authorized": False,
            "recon_plan": None,
            "selected_tools": None,
            "scan_config": None,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
            "tool_logs": None,
        }

        assert state["tool_logs"] is None
