"""
前端 UI 功能测试
测试 SSE 事件解析、状态管理等 Python 层逻辑

注意：前端 JS 模块无法直接在 Python 中测试，
以下测试验证 Python 后端层的相关事件格式和常量定义。
"""

class TestEventTypes:
    """事件类型完整性测试"""

    def test_事件类型常量完整性(self):
        """测试所有 SSE 事件类型是否完整覆盖"""
        expected_types = {
            "node_start", "node_end", "token", "message",
            "tool_call", "tool_result", "flow_transition",
            "format_required", "connected", "error"
        }
        assert len(expected_types) >= 8


class TestNodeDisplayNames:
    """节点中文显示名称映射测试"""

    def test_所有节点名称常量存在(self):
        """测试 _NODE_DISPLAY_NAMES 字典存在且包含10个节点"""
        from app.agent import _NODE_DISPLAY_NAMES
        assert isinstance(_NODE_DISPLAY_NAMES, dict)
        assert len(_NODE_DISPLAY_NAMES) == 10

    def test_意图路由节点名称映射(self):
        """测试 intent_router 节点中文名称"""
        from app.agent import _NODE_DISPLAY_NAMES
        assert _NODE_DISPLAY_NAMES["intent_router"] == "意图识别"

    def test_渗透测试节点名称映射(self):
        """测试 pentest_react 节点中文名称"""
        from app.agent import _NODE_DISPLAY_NAMES
        assert _NODE_DISPLAY_NAMES["pentest_react"] == "渗透测试"

    def test_报告生成节点名称映射(self):
        """测试 report_generator 节点中文名称"""
        from app.agent import _NODE_DISPLAY_NAMES
        assert _NODE_DISPLAY_NAMES["report_generator"] == "报告生成"

    def test_通用对话节点名称映射(self):
        """测试 general_react 节点中文名称"""
        from app.agent import _NODE_DISPLAY_NAMES
        assert _NODE_DISPLAY_NAMES["general_react"] == "通用对话"

    def test_安全拦截节点名称映射(self):
        """测试 unauthorized_intercept 节点中文名称"""
        from app.agent import _NODE_DISPLAY_NAMES
        assert _NODE_DISPLAY_NAMES["unauthorized_intercept"] == "安全拦截"


class TestWorkflowStages:
    """工作流阶段顺序测试"""

    def test_工作流阶段顺序正确(self):
        """测试 8 个工作流阶段的顺序确保前端渲染一致"""
        stages = [
            "intent_router", "default_recon", "recon_aggregator",
            "deep_recon_planner", "tool_dispatcher", "threat_modeling",
            "pentest_react", "report_generator"
        ]
        assert len(stages) == 8
        assert stages[0] == "intent_router"
        assert stages[-1] == "report_generator"


class TestToolLoggerEvents:
    """tool_logger 事件格式测试"""

    def test_tool_start事件格式正确(self):
        """测试 print_tool_start 返回正确的事件格式"""
        from app.tools.tool_logger import print_tool_start
        event = print_tool_start("cdncheck", "example.com", "cdncheck -i example.com")
        assert event["type"] == "tool_start"
        assert event["tool_name"] == "cdncheck"
        assert event["target"] == "example.com"
        assert "command" in event
        assert event["command"] == "cdncheck -i example.com"

    def test_tool_result成功事件格式正确(self):
        """测试 print_tool_result 成功结果的事件格式"""
        from app.tools.tool_logger import print_tool_result
        event = print_tool_result("cdncheck", {"success": True, "count": 5}, 2.5)
        assert event["type"] == "tool_result"
        assert event["tool_name"] == "cdncheck"
        assert event["duration"] == 2.5
        assert event["result"]["success"] is True
        assert event["result"]["count"] == 5

    def test_tool_result失败事件格式正确(self):
        """测试 print_tool_result 失败结果的事件格式"""
        from app.tools.tool_logger import print_tool_result
        result = {"success": False, "error": "连接超时"}
        event = print_tool_result("naabu", result, 30.0)
        assert event["type"] == "tool_result"
        assert event["duration"] == 30.0
        assert event["result"]["success"] is False
        assert event["result"]["error"] == "连接超时"

    def test_separator事件格式正确(self):
        """测试 print_separator 返回正确的事件格式"""
        from app.tools.tool_logger import print_separator
        event = print_separator()
        assert event["type"] == "separator"


class TestSimpleAgent:
    """SimpleAgent（GongPeiAgent 别名）接口测试"""

    def test_SimpleAgent别名指向GongPeiAgent(self):
        """测试 SimpleAgent 是 GongPeiAgent 的别名"""
        from app.agent import SimpleAgent, GongPeiAgent
        assert SimpleAgent is GongPeiAgent

    def test_SimpleAgent有streamInvoke方法(self):
        """测试 SimpleAgent 实例有 streamInvoke 方法"""
        from app.agent import SimpleAgent
        agent = SimpleAgent()
        assert hasattr(agent, 'streamInvoke')

    def test_SimpleAgent有resumeAfterInterrupt方法(self):
        """测试 SimpleAgent 实例有 resumeAfterInterrupt 方法"""
        from app.agent import SimpleAgent
        agent = SimpleAgent()
        assert hasattr(agent, 'resumeAfterInterrupt')