"""
工具调用日志记录模块测试
"""

from app.tools.tool_logger import (
    ToolLogger,
    clear_event_callback,
    print_separator,
    print_tool_result,
    print_tool_start,
    set_event_callback,
)


class TestToolLogger:
    """ToolLogger 类测试"""

    def test_log_tool_call_成功结果(self) -> None:
        """成功结果应生成 status 为 success 的 ToolLog"""
        logger = ToolLogger()
        result = {"success": True, "data": "测试数据"}

        log = logger.log_tool_call(
            tool_name="port_scan",
            target="192.168.1.1",
            params={"port_range": "1-1000"},
            result=result,
            duration=3.5,
        )

        assert isinstance(log, dict)
        assert log["tool_name"] == "port_scan"
        assert log["target"] == "192.168.1.1"
        assert log["params"] == {"port_range": "1-1000"}
        assert log["status"] == "success"
        assert log["duration"] == 3.5
        assert log["timestamp"] != ""

    def test_log_tool_call_失败结果(self) -> None:
        """失败结果应生成 status 为 error 的 ToolLog"""
        logger = ToolLogger()
        result = {"success": False, "error": "连接超时"}

        log = logger.log_tool_call(
            tool_name="whois_lookup",
            target="example.com",
            params={},
            result=result,
            duration=10.0,
        )

        assert log["status"] == "error"

    def test_result_summary_有error键(self) -> None:
        """结果含 error 键时，摘要取 error 值"""
        logger = ToolLogger()
        result = {"success": False, "error": "DNS解析失败"}

        log = logger.log_tool_call(
            tool_name="subdomain_enum",
            target="test.com",
            params={},
            result=result,
            duration=5.0,
        )

        assert log["result_summary"] == "DNS解析失败"

    def test_result_summary_有count键(self) -> None:
        """结果含 count 键时，摘要为'发现N个结果'"""
        logger = ToolLogger()
        result = {"success": True, "count": 42, "data": []}

        log = logger.log_tool_call(
            tool_name="directory_scan",
            target="http://test.com",
            params={},
            result=result,
            duration=8.0,
        )

        assert log["result_summary"] == "发现42个结果"

    def test_result_summary_其他情况(self) -> None:
        """结果无 error 和 count 键时，摘要取 str(result) 前200字"""
        logger = ToolLogger()
        result = {"success": True, "data": "一些数据"}

        log = logger.log_tool_call(
            tool_name="ip_info",
            target="1.1.1.1",
            params={},
            result=result,
            duration=1.0,
        )

        assert log["result_summary"] == str(result)[:200]

    def test_result_summary_超长截断(self) -> None:
        """摘要超过200字时应截断"""
        logger = ToolLogger()
        result = {"success": True, "data": "x" * 500}

        log = logger.log_tool_call(
            tool_name="test_tool",
            target="target",
            params={},
            result=result,
            duration=1.0,
        )

        assert len(log["result_summary"]) <= 200


class TestPrintToolStart:
    """print_tool_start 函数测试"""

    def test_返回事件字典(self) -> None:
        """应返回 tool_start 类型的事件字典"""
        event = print_tool_start("port_scan", "192.168.1.1")

        assert event["type"] == "tool_start"
        assert event["tool_name"] == "port_scan"
        assert event["target"] == "192.168.1.1"
        assert event["command"] == ""

    def test_带command参数(self) -> None:
        """应包含 command 字段"""
        event = print_tool_start("CDN检测", "example.com", command="cdncheck.exe -i example.com")

        assert event["type"] == "tool_start"
        assert event["tool_name"] == "CDN检测"
        assert event["target"] == "example.com"
        assert event["command"] == "cdncheck.exe -i example.com"

    def test_触发回调(self) -> None:
        """应触发已注册的事件回调"""
        received_events = []
        set_event_callback(lambda e: received_events.append(e))

        try:
            print_tool_start("whois", "example.com", command="whois example.com")

            assert len(received_events) == 1
            assert received_events[0]["type"] == "tool_start"
            assert received_events[0]["tool_name"] == "whois"
        finally:
            clear_event_callback()

    def test_无回调时不报错(self) -> None:
        """未注册回调时不应报错"""
        clear_event_callback()
        event = print_tool_start("test", "target")
        assert event["type"] == "tool_start"


class TestPrintToolResult:
    """print_tool_result 函数测试"""

    def test_成功结果事件(self) -> None:
        """成功结果应返回包含结果的 tool_result 事件"""
        result = {"success": True, "count": 10}
        event = print_tool_result("port_scan", result, 3.5)

        assert event["type"] == "tool_result"
        assert event["tool_name"] == "port_scan"
        assert event["result"] == result
        assert event["duration"] == 3.5

    def test_失败结果事件(self) -> None:
        """失败结果应返回包含错误的 tool_result 事件"""
        result = {"success": False, "error": "连接超时"}
        event = print_tool_result("whois", result, 10.0)

        assert event["type"] == "tool_result"
        assert event["tool_name"] == "whois"
        assert event["result"]["error"] == "连接超时"

    def test_触发回调(self) -> None:
        """应触发已注册的事件回调"""
        received_events = []
        set_event_callback(lambda e: received_events.append(e))

        try:
            result = {"success": True, "data": "ok"}
            print_tool_result("ip_info", result, 1.2)

            assert len(received_events) == 1
            assert received_events[0]["type"] == "tool_result"
        finally:
            clear_event_callback()


class TestPrintSeparator:
    """print_separator 函数测试"""

    def test_返回分隔线事件(self) -> None:
        """应返回 separator 类型的事件字典"""
        event = print_separator()

        assert event["type"] == "separator"

    def test_触发回调(self) -> None:
        """应触发已注册的事件回调"""
        received_events = []
        set_event_callback(lambda e: received_events.append(e))

        try:
            print_separator()

            assert len(received_events) == 1
            assert received_events[0]["type"] == "separator"
        finally:
            clear_event_callback()


class TestEventCallback:
    """事件回调机制测试"""

    def test_设置和清除回调(self) -> None:
        """应能正确设置和清除回调"""
        events = []
        set_event_callback(lambda e: events.append(e))
        print_tool_start("test", "target")
        assert len(events) == 1

        clear_event_callback()
        print_tool_start("test2", "target2")
        assert len(events) == 1

    def test_完整工具执行事件序列(self) -> None:
        """模拟完整工具执行应产生 separator → tool_start → tool_result 事件序列"""
        events = []
        set_event_callback(lambda e: events.append(e))

        try:
            print_separator()
            print_tool_start("CDN检测", "example.com", command="cdncheck.exe -i example.com")
            print_tool_result("CDN检测", {"success": True, "count": 1}, 2.5)

            assert len(events) == 3
            assert events[0]["type"] == "separator"
            assert events[1]["type"] == "tool_start"
            assert events[1]["command"] == "cdncheck.exe -i example.com"
            assert events[2]["type"] == "tool_result"
            assert events[2]["duration"] == 2.5
        finally:
            clear_event_callback()
