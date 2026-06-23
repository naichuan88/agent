"""
工具调用可视化功能测试模块
测试 main.py 中的工具调用可视化显示功能
"""

import pytest
from colorama import Fore, Style


class Test工具调用分隔符:
    """测试工具调用分隔符显示功能"""
    
    def test_显示开始分隔符(self, capsys: pytest.CaptureFixture) -> None:
        """测试显示工具调用开始分隔符"""
        from main import print_separator_start
        
        print_separator_start()
        
        captured = capsys.readouterr()
        assert "=== 工具调用开始 ===" in captured.out
    
    def test_显示结束分隔符(self, capsys: pytest.CaptureFixture) -> None:
        """测试显示工具调用结束分隔符"""
        from main import print_separator_end
        
        print_separator_end()
        
        captured = capsys.readouterr()
        assert "=== 工具调用结束 ===" in captured.out
    
    def test_分隔符使用绿色高亮(self, capsys: pytest.CaptureFixture) -> None:
        """测试分隔符使用绿色高亮显示"""
        from main import print_separator_start, print_separator_end
        
        print_separator_start()
        captured_start = capsys.readouterr()
        assert Fore.GREEN in captured_start.out
        assert Style.BRIGHT in captured_start.out
        
        print_separator_end()
        captured_end = capsys.readouterr()
        assert Fore.GREEN in captured_end.out
        assert Style.BRIGHT in captured_end.out


class Test工具调用显示:
    """测试工具调用信息显示功能"""
    
    def test_显示工具名称(self, capsys: pytest.CaptureFixture) -> None:
        """测试显示工具名称"""
        from main import display_tool_call
        
        display_tool_call("bash")
        
        captured = capsys.readouterr()
        assert "  [调用工具]: bash" in captured.out
        assert "=== 工具调用开始 ===" in captured.out
        assert "=== 工具调用结束 ===" in captured.out
    
    def test_工具名称使用绿色高亮(self, capsys: pytest.CaptureFixture) -> None:
        """测试工具名称使用绿色高亮显示"""
        from main import display_tool_call
        
        display_tool_call("bash")
        
        captured = capsys.readouterr()
        assert Fore.GREEN in captured.out
        assert Style.BRIGHT in captured.out
    
    def test_显示工具参数(self, capsys: pytest.CaptureFixture) -> None:
        """测试显示工具参数"""
        from main import display_tool_call
        
        tool_args = {"command": "ls -la", "timeout": 30}
        display_tool_call("bash", tool_args=tool_args)
        
        captured = capsys.readouterr()
        assert "参数" in captured.out
        assert "ls -la" in captured.out
        assert "timeout" in captured.out
    
    def test_无参数时不显示参数行(self, capsys: pytest.CaptureFixture) -> None:
        """测试无参数时不显示参数行"""
        from main import display_tool_call
        
        display_tool_call("bash")
        
        captured = capsys.readouterr()
        assert "参数" not in captured.out
    
    def test_显示默认执行状态(self, capsys: pytest.CaptureFixture) -> None:
        """测试显示默认执行状态为'执行中'"""
        from main import display_tool_call
        
        display_tool_call("bash")
        
        captured = capsys.readouterr()
        assert "状态: 执行中" in captured.out
    
    def test_显示成功状态(self, capsys: pytest.CaptureFixture) -> None:
        """测试显示成功状态"""
        from main import display_tool_call
        
        display_tool_call("bash", status="成功")
        
        captured = capsys.readouterr()
        assert "状态: 成功" in captured.out
    
    def test_显示失败状态(self, capsys: pytest.CaptureFixture) -> None:
        """测试显示失败状态"""
        from main import display_tool_call
        
        display_tool_call("bash", status="失败")
        
        captured = capsys.readouterr()
        assert "状态: 失败" in captured.out
    
    def test_参数和状态使用绿色高亮(self, capsys: pytest.CaptureFixture) -> None:
        """测试参数和状态均使用绿色高亮显示"""
        from main import display_tool_call
        
        tool_args = {"command": "curl jxga.com"}
        display_tool_call("bash", tool_args=tool_args, status="成功")
        
        captured = capsys.readouterr()
        assert captured.out.count(Fore.GREEN) >= 3
        assert captured.out.count(Style.BRIGHT) >= 3


class Test工具调用完整流程:
    """测试工具调用完整显示流程"""
    
    def test_完整工具调用显示(self, capsys: pytest.CaptureFixture) -> None:
        """测试完整的工具调用显示流程"""
        from main import display_tool_call
        
        tool_args = {"command": "whoami"}
        display_tool_call("bash", tool_args=tool_args, status="成功")
        
        captured = capsys.readouterr()
        output = captured.out
        
        assert "=== 工具调用开始 ===" in output
        assert "  [调用工具]: bash" in output
        assert "参数" in output
        assert "whoami" in output
        assert "状态: 成功" in output
        assert "=== 工具调用结束 ===" in output
    
    def test_工具调用与普通文本的视觉区分(self, capsys: pytest.CaptureFixture) -> None:
        """测试工具调用与普通文本有明显视觉区分"""
        from main import display_tool_call
        
        print("这是普通文本输出")
        display_tool_call("bash", status="执行中")
        print("这是另一段普通文本")
        
        captured = capsys.readouterr()
        output = captured.out
        
        assert "这是普通文本输出" in output
        assert "=== 工具调用开始 ===" in output
        assert "  [调用工具]: bash" in output
        assert "=== 工具调用结束 ===" in output
        assert "这是另一段普通文本" in output
    
    def test_多次工具调用显示(self, capsys: pytest.CaptureFixture) -> None:
        """测试多次工具调用的显示"""
        from main import display_tool_call
        
        display_tool_call("bash", tool_args={"command": "ls"}, status="成功")
        display_tool_call("read_file", tool_args={"path": "/etc/passwd"}, status="执行中")
        display_tool_call("write_file", tool_args={"path": "/tmp/test.txt"}, status="失败")
        
        captured = capsys.readouterr()
        output = captured.out
        
        assert output.count("=== 工具调用开始 ===") == 3
        assert output.count("=== 工具调用结束 ===") == 3
        assert "  [调用工具]: bash" in output
        assert "  [调用工具]: read_file" in output
        assert "  [调用工具]: write_file" in output
        assert output.count("状态: 成功") == 1
        assert output.count("状态: 执行中") == 1
        assert output.count("状态: 失败") == 1
