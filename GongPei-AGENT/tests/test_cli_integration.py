"""
CLI集成测试模块
测试CLI消息处理流程中的流式输出和工具调用可视化功能
"""

import os
from unittest.mock import MagicMock, patch

import pytest


class Test工具调用解析:
    """测试工具调用信息解析功能"""

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"})
    def test_解析单个工具调用(self, capsys: pytest.CaptureFixture) -> None:
        """测试解析单个工具调用信息"""
        from main import 处理用户输入

        mock_agent = MagicMock()
        mock_agent.streamInvoke.return_value = [
            {"type": "message", "content": "让我列出文件"},
            {"type": "tool_call", "name": "bash", "args": {"command": "ls -la"}, "id": "call_123"},
            {"type": "tool_result", "content": "执行成功", "tool_call_id": "call_123"},
            {"type": "message", "content": "命令执行完成"}
        ]

        处理用户输入("列出当前目录", "test-thread", mock_agent)

        captured = capsys.readouterr()
        assert "  [调用工具]: bash" in captured.out
        assert "参数" in captured.out
        assert "ls -la" in captured.out
        assert "状态: 执行成功" in captured.out
        assert "命令执行完成" in captured.out

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"})
    def test_解析多个工具调用(self, capsys: pytest.CaptureFixture) -> None:
        """测试解析多个工具调用信息"""
        from main import 处理用户输入

        mock_agent = MagicMock()
        mock_agent.streamInvoke.return_value = [
            {"type": "tool_call", "name": "read_file", "args": {"file_path": "/etc/passwd"}, "id": "call_1"},
            {"type": "tool_call", "name": "bash", "args": {"command": "whoami"}, "id": "call_2"},
            {"type": "message", "content": "分析完成"}
        ]

        处理用户输入("分析系统信息", "test-thread", mock_agent)

        captured = capsys.readouterr()
        assert "  [调用工具]: read_file" in captured.out
        assert "  [调用工具]: bash" in captured.out
        assert captured.out.count("=== 工具调用开始 ===") == 2
        assert captured.out.count("=== 工具调用结束 ===") == 2

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"})
    def test_无工具调用时正常显示响应(self, capsys: pytest.CaptureFixture) -> None:
        """测试无工具调用时正常显示AGENT响应"""
        from main import 处理用户输入

        mock_agent = MagicMock()
        mock_agent.streamInvoke.return_value = [
            {"type": "message", "content": "你好！有什么可以帮助您的吗？"}
        ]

        处理用户输入("你好", "test-thread", mock_agent)

        captured = capsys.readouterr()
        assert "你好！有什么可以帮助您的吗？" in captured.out
        assert "[调用工具]" not in captured.out


class Test工具调用可视化显示:
    """测试工具调用可视化显示功能"""

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"})
    def test_工具调用使用绿色高亮(self, capsys: pytest.CaptureFixture) -> None:
        """测试工具调用信息使用绿色高亮显示"""
        from main import 处理用户输入
        from colorama import Fore, Style

        mock_agent = MagicMock()
        mock_agent.streamInvoke.return_value = [
            {"type": "tool_call", "name": "bash", "args": {"command": "ls"}, "id": "call_123"},
            {"type": "message", "content": "完成"}
        ]

        处理用户输入("列出文件", "test-thread", mock_agent)

        captured = capsys.readouterr()
        assert Fore.GREEN in captured.out
        assert Style.BRIGHT in captured.out

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"})
    def test_工具调用显示分隔符(self, capsys: pytest.CaptureFixture) -> None:
        """测试工具调用显示分隔符"""
        from main import 处理用户输入

        mock_agent = MagicMock()
        mock_agent.streamInvoke.return_value = [
            {"type": "tool_call", "name": "bash", "args": {"command": "pwd"}, "id": "call_123"},
            {"type": "message", "content": "完成"}
        ]

        处理用户输入("显示当前目录", "test-thread", mock_agent)

        captured = capsys.readouterr()
        assert "=== 工具调用开始 ===" in captured.out
        assert "=== 工具调用结束 ===" in captured.out

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"})
    def test_工具参数正确显示(self, capsys: pytest.CaptureFixture) -> None:
        """测试工具参数正确显示"""
        from main import 处理用户输入

        mock_agent = MagicMock()
        mock_agent.streamInvoke.return_value = [
            {"type": "tool_call", "name": "write_file", "args": {"file_path": "/tmp/test.txt", "content": "hello world"}, "id": "call_123"},
            {"type": "message", "content": "文件已写入"}
        ]

        处理用户输入("写入文件", "test-thread", mock_agent)

        captured = capsys.readouterr()
        assert "file_path" in captured.out
        assert "/tmp/test.txt" in captured.out
        assert "content" in captured.out


class Test工具执行状态显示:
    """测试工具执行状态的流式显示"""

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"})
    def test_工具执行成功状态(self, capsys: pytest.CaptureFixture) -> None:
        """测试工具执行成功时显示成功状态"""
        from main import 处理用户输入

        mock_agent = MagicMock()
        mock_agent.streamInvoke.return_value = [
            {"type": "message", "content": "列出文件"},
            {"type": "tool_call", "name": "bash", "args": {"command": "ls"}, "id": "call_123"},
            {"type": "tool_result", "content": "file1.txt\nfile2.txt", "tool_call_id": "call_123"},
            {"type": "message", "content": "命令执行成功"}
        ]

        处理用户输入("列出文件", "test-thread", mock_agent)

        captured = capsys.readouterr()
        assert "状态: 执行成功" in captured.out

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"})
    def test_工具执行失败状态(self, capsys: pytest.CaptureFixture) -> None:
        """测试工具执行失败时显示失败状态"""
        from main import 处理用户输入

        mock_agent = MagicMock()
        mock_agent.streamInvoke.return_value = [
            {"type": "tool_call", "name": "bash", "args": {"command": "invalid_command"}, "id": "call_456"},
            {"type": "tool_result", "content": "错误：命令执行失败", "tool_call_id": "call_456"},
            {"type": "message", "content": "命令执行失败"}
        ]

        处理用户输入("执行无效命令", "test-thread", mock_agent)

        captured = capsys.readouterr()
        assert "状态: 执行失败" in captured.out

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"})
    def test_工具执行被拒绝状态(self, capsys: pytest.CaptureFixture) -> None:
        """测试工具执行被用户拒绝时显示被拒绝状态"""
        from main import 处理用户输入

        mock_agent = MagicMock()
        mock_agent.streamInvoke.return_value = [
            {"type": "tool_call", "name": "bash", "args": {"command": "rm test.txt"}, "id": "call_789"},
            {"type": "tool_result", "content": "用户明确拒绝执行此危险操作", "tool_call_id": "call_789"},
            {"type": "message", "content": "操作已取消"}
        ]

        处理用户输入("删除文件", "test-thread", mock_agent)

        captured = capsys.readouterr()
        assert "状态: 被拒绝" in captured.out


class Test完整消息处理流程:
    """测试完整的消息处理流程"""

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"})
    def test_工具调用后显示最终响应(self, capsys: pytest.CaptureFixture) -> None:
        """测试工具调用后正确显示最终响应"""
        from main import 处理用户输入

        mock_agent = MagicMock()
        mock_agent.streamInvoke.return_value = [
            {"type": "tool_call", "name": "bash", "args": {"command": "whoami"}, "id": "call_123"},
            {"type": "tool_result", "content": "执行成功", "tool_call_id": "call_123"},
            {"type": "message", "content": "当前用户是 root"}
        ]

        处理用户输入("查看当前用户", "test-thread", mock_agent)

        captured = capsys.readouterr()
        assert "  [调用工具]: bash" in captured.out
        assert "当前用户是 root" in captured.out

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"})
    def test_处理异常情况(self, capsys: pytest.CaptureFixture) -> None:
        """测试处理异常情况时不崩溃"""
        from main import 处理用户输入

        mock_agent = MagicMock()
        mock_agent.streamInvoke.side_effect = Exception("网络连接失败")

        处理用户输入("测试", "test-thread", mock_agent)

        captured = capsys.readouterr()
        assert "错误" in captured.out or "异常" in captured.out

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"})
    def test_空消息列表处理(self, capsys: pytest.CaptureFixture) -> None:
        """测试流式输出无事件时的处理"""
        from main import 处理用户输入

        mock_agent = MagicMock()
        mock_agent.streamInvoke.return_value = []

        处理用户输入("测试", "test-thread", mock_agent)

        captured = capsys.readouterr()
        assert "抱歉" in captured.out or "无法理解" in captured.out

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"})
    def test_空内容事件处理(self, capsys: pytest.CaptureFixture) -> None:
        """测试空content事件不输出内容也不崩溃"""
        from main import 处理用户输入

        mock_agent = MagicMock()
        mock_agent.streamInvoke.return_value = [
            {"type": "message", "content": ""}
        ]

        处理用户输入("测试", "test-thread", mock_agent)

        captured = capsys.readouterr()
        assert "抱歉" in captured.out or "无法理解" in captured.out


class Test授权确认流程:
    """测试授权确认流程的集成"""

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"})
    def test_危险命令工具调用显示(self, capsys: pytest.CaptureFixture) -> None:
        """测试危险命令的工具调用显示"""
        from main import 处理用户输入

        mock_agent = MagicMock()
        mock_agent.streamInvoke.return_value = [
            {"type": "tool_call", "name": "bash", "args": {"command": "rm -rf /tmp/test"}, "id": "call_123"},
            {"type": "tool_result", "content": "用户明确拒绝执行此危险操作", "tool_call_id": "call_123"},
            {"type": "message", "content": "命令已被拒绝执行"}
        ]

        处理用户输入("删除测试文件", "test-thread", mock_agent)

        captured = capsys.readouterr()
        assert "  [调用工具]: bash" in captured.out
        assert "rm -rf" in captured.out
        assert "状态: 被拒绝" in captured.out



class Test流式思考过程显示:
    """测试流式输出中的思考过程显示"""

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"})
    def test_思考文本以Gongpei前缀显示(self, capsys: pytest.CaptureFixture) -> None:
        """测试思考文本以 Gongpei: 前缀显示，无特殊颜色"""
        from main import 处理用户输入

        mock_agent = MagicMock()
        mock_agent.streamInvoke.return_value = [
            {"type": "message", "content": "用户需要我帮忙写一个贪吃蛇游戏，我需要使用HTML、CSS和js代码来完成"}
        ]

        处理用户输入("写贪吃蛇", "test-thread", mock_agent)

        captured = capsys.readouterr()
        assert "Gongpei:" in captured.out
        assert "贪吃蛇游戏" in captured.out
        assert "HTML" in captured.out

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"})
    def test_思考和工具调用交错显示(self, capsys: pytest.CaptureFixture) -> None:
        """测试思考文本和工具调用交错显示的完整流程"""
        from main import 处理用户输入

        mock_agent = MagicMock()
        mock_agent.streamInvoke.return_value = [
            {"type": "message", "content": "需要创建HTML文件"},
            {"type": "tool_call", "name": "write_file_tool", "args": {"file_path": "snake.html"}, "id": "call_1"},
            {"type": "tool_result", "content": "文件写入成功", "tool_call_id": "call_1"},
            {"type": "message", "content": "HTML文件已创建，现在需要测试"},
            {"type": "tool_call", "name": "bash_tool", "args": {"command": "ls snake.html"}, "id": "call_2"},
            {"type": "tool_result", "content": "snake.html", "tool_call_id": "call_2"},
            {"type": "message", "content": "贪吃蛇游戏已完成，请在浏览器中打开snake.html"}
        ]

        处理用户输入("写贪吃蛇", "test-thread", mock_agent)

        captured = capsys.readouterr()
        assert "需要创建HTML文件" in captured.out
        assert "[调用工具]" in captured.out
        assert "状态: 执行成功" in captured.out
        assert "贪吃蛇游戏已完成" in captured.out
        # 思考文本不要有绿色高亮
        thinking_line = [ln for ln in captured.out.split('\n') if '需要创建HTML文件' in ln][0]
        from colorama import Fore
        assert Fore.GREEN not in thinking_line
