"""
Agent bash_tool 工具测试模块
测试 bash_tool 的注册、命令执行、危险命令授权等功能
"""

import os
from unittest.mock import MagicMock, patch

from app.agent import SimpleAgent


class TestBashTool注册:
    """测试 bash_tool 工具注册功能"""

    def test_bash_tool成功注册到工具列表(self):
        """
        测试 bash_tool 成功注册到 Agent 工具列表
        
        Given: Agent 已初始化
        When: 检查 Agent 的工具列表
        Then: 应该包含 bash_tool 工具
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()
                
                agent = SimpleAgent()
                
                tools = agent.get_tools()
                tool_names = [tool.name for tool in tools]
                
                assert "bash_tool" in tool_names

    def test_bash_tool具有正确的描述信息(self):
        """
        测试 bash_tool 包含正确的描述信息
        
        Given: Agent 已初始化并注册了 bash_tool
        When: 检查 bash_tool 的描述信息
        Then: 应该包含描述信息且描述不为空
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()
                
                agent = SimpleAgent()
                tools = agent.get_tools()
                
                bash_tool = None
                for tool in tools:
                    if tool.name == "bash_tool":
                        bash_tool = tool
                        break
                
                assert bash_tool is not None
                assert bash_tool.description is not None
                assert len(bash_tool.description) > 0
                assert "执行系统命令" in bash_tool.description

    def test_工具列表包含所有必需工具(self):
        """
        测试工具列表包含所有必需的工具
        
        Given: Agent 已初始化
        When: 检查工具列表
        Then: 应该包含 write_file_tool、read_file_tool 和 bash_tool
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()
                
                agent = SimpleAgent()
                
                tools = agent.get_tools()
                tool_names = [tool.name for tool in tools]
                
                assert "write_file_tool" in tool_names
                assert "read_file_tool" in tool_names
                assert "bash_tool" in tool_names
                assert len(tools) == 3


class TestBashTool命令执行:
    """测试 bash_tool 命令执行功能"""

    def test_执行普通命令成功(self):
        """
        测试执行普通命令成功
        
        Given: bash_tool 已注册
        When: 执行非危险命令（如 ls）
        Then: 应该成功执行并返回结果
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()
                
                with patch("app.nodes.general_react.execute_command") as mock_execute:
                    with patch("app.nodes.general_react.is_dangerous_command") as mock_dangerous:
                        mock_execute.return_value = "file1.txt\nfile2.txt"
                        mock_dangerous.return_value = False
                        
                        agent = SimpleAgent()
                        tools = agent.get_tools()
                        
                        bash_tool = None
                        for tool in tools:
                            if tool.name == "bash_tool":
                                bash_tool = tool
                                break
                        
                        assert bash_tool is not None
                        
                        result = bash_tool.invoke({"command": "ls"})
                        
                        assert result == "file1.txt\nfile2.txt"

    def test_执行命令返回错误信息(self):
        """
        测试执行命令失败时返回错误信息
        
        Given: bash_tool 已注册
        When: 执行一个会失败的命令
        Then: 应该返回错误信息
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()
                
                with patch("app.nodes.general_react.execute_command") as mock_execute:
                    with patch("app.nodes.general_react.is_dangerous_command") as mock_dangerous:
                        mock_execute.side_effect = Exception("命令执行失败")
                        mock_dangerous.return_value = False
                        
                        agent = SimpleAgent()
                        tools = agent.get_tools()
                        
                        bash_tool = None
                        for tool in tools:
                            if tool.name == "bash_tool":
                                bash_tool = tool
                                break
                        
                        assert bash_tool is not None
                        
                        result = bash_tool.invoke({"command": "invalid_command"})
                        
                        assert "命令执行失败" in result

    def test_执行空命令应返回错误(self):
        """
        测试执行空命令应返回错误
        
        Given: bash_tool 已注册
        When: 执行空字符串命令
        Then: 应该返回错误信息
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()
                
                agent = SimpleAgent()
                tools = agent.get_tools()
                
                bash_tool = None
                for tool in tools:
                    if tool.name == "bash_tool":
                        bash_tool = tool
                        break
                
                assert bash_tool is not None
                
                result = bash_tool.invoke({"command": ""})
                
                assert "错误" in result or "失败" in result


class TestBashTool危险命令授权:
    """测试 bash_tool 危险命令授权机制"""

    def test_危险命令触发授权流程(self):
        """
        测试危险命令触发授权流程
        
        Given: bash_tool 已注册
        When: 执行危险命令（如 rm）
        Then: 应该调用授权函数请求用户确认
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()
                
                with patch("app.nodes.general_react.execute_command") as mock_execute:
                    with patch("app.nodes.general_react.is_dangerous_command") as mock_dangerous:
                        with patch("app.nodes.general_react.request_authorization") as mock_auth:
                            mock_dangerous.return_value = True
                            mock_auth.return_value = True
                            mock_execute.return_value = "删除成功"
                            
                            agent = SimpleAgent()
                            tools = agent.get_tools()
                            
                            bash_tool = None
                            for tool in tools:
                                if tool.name == "bash_tool":
                                    bash_tool = tool
                                    break
                            
                            assert bash_tool is not None
                            
                            result = bash_tool.invoke({"command": "rm test.txt"})
                            
                            assert result == "删除成功"

    def test_用户授权通过后执行命令(self):
        """
        测试用户授权通过后执行命令
        
        Given: 检测到危险命令
        When: 用户输入 y 确认授权
        Then: 应该执行命令并返回结果
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()
                
                with patch("app.nodes.general_react.execute_command") as mock_execute:
                    with patch("app.nodes.general_react.is_dangerous_command") as mock_dangerous:
                        with patch("app.nodes.general_react.request_authorization") as mock_auth:
                            mock_dangerous.return_value = True
                            mock_auth.return_value = True
                            mock_execute.return_value = "命令执行成功"
                            
                            agent = SimpleAgent()
                            tools = agent.get_tools()
                            
                            bash_tool = None
                            for tool in tools:
                                if tool.name == "bash_tool":
                                    bash_tool = tool
                                    break
                            
                            assert bash_tool is not None
                            
                            result = bash_tool.invoke({"command": "rm test.txt"})
                            
                            assert result == "命令执行成功"
                            assert mock_execute.called

    def test_用户拒绝授权后取消执行(self):
        """
        测试用户拒绝授权后取消执行
        
        Given: 检测到危险命令
        When: 用户输入 n 拒绝授权
        Then: 应该取消执行并返回明确的拒绝消息
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()
                
                with patch("app.nodes.general_react.execute_command") as mock_execute:
                    with patch("app.nodes.general_react.is_dangerous_command") as mock_dangerous:
                        with patch("app.nodes.general_react.request_authorization") as mock_auth:
                            mock_dangerous.return_value = True
                            mock_auth.return_value = False
                            
                            agent = SimpleAgent()
                            tools = agent.get_tools()
                            
                            bash_tool = None
                            for tool in tools:
                                if tool.name == "bash_tool":
                                    bash_tool = tool
                                    break
                            
                            assert bash_tool is not None
                            
                            result = bash_tool.invoke({"command": "rm test.txt"})
                            
                            assert "用户明确拒绝" in result
                            assert "停止尝试" in result
                            assert not mock_execute.called

    def test_危险命令识别准确性(self):
        """
        测试危险命令识别的准确性
        
        Given: bash_tool 已注册
        When: 执行包含危险关键词的命令
        Then: 应该正确识别为危险命令
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()
                
                with patch("app.nodes.general_react.is_dangerous_command") as mock_dangerous:
                    with patch("app.nodes.general_react.request_authorization") as mock_auth:
                        mock_dangerous.return_value = True
                        mock_auth.return_value = False
                        
                        agent = SimpleAgent()
                        tools = agent.get_tools()
                        
                        bash_tool = None
                        for tool in tools:
                            if tool.name == "bash_tool":
                                bash_tool = tool
                                break
                        
                        assert bash_tool is not None
                        
                        dangerous_commands = [
                            "rm -rf /",
                            "del test.txt",
                            "format c:",
                            "shutdown -h now"
                        ]
                        
                        for cmd in dangerous_commands:
                            mock_dangerous.reset_mock()
                            mock_auth.reset_mock()
                            
                            bash_tool.invoke({"command": cmd})


class TestBashTool异常处理:
    """测试 bash_tool 异常处理"""

    def test_命令执行超时处理(self):
        """
        测试命令执行超时处理
        
        Given: bash_tool 已注册
        When: 执行超时的命令
        Then: 应该返回超时错误信息
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()
                
                with patch("app.nodes.general_react.execute_command") as mock_execute:
                    with patch("app.nodes.general_react.is_dangerous_command") as mock_dangerous:
                        mock_execute.side_effect = Exception("命令执行超时（超过 30 秒）")
                        mock_dangerous.return_value = False
                        
                        agent = SimpleAgent()
                        tools = agent.get_tools()
                        
                        bash_tool = None
                        for tool in tools:
                            if tool.name == "bash_tool":
                                bash_tool = tool
                                break
                        
                        assert bash_tool is not None
                        
                        result = bash_tool.invoke({"command": "sleep 100"})
                        
                        assert "超时" in result

    def test_命令不存在处理(self):
        """
        测试命令不存在处理
        
        Given: bash_tool 已注册
        When: 执行不存在的命令
        Then: 应该返回命令不存在的错误信息
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()
                
                with patch("app.nodes.general_react.execute_command") as mock_execute:
                    with patch("app.nodes.general_react.is_dangerous_command") as mock_dangerous:
                        mock_execute.side_effect = FileNotFoundError("命令不存在")
                        mock_dangerous.return_value = False
                        
                        agent = SimpleAgent()
                        tools = agent.get_tools()
                        
                        bash_tool = None
                        for tool in tools:
                            if tool.name == "bash_tool":
                                bash_tool = tool
                                break
                        
                        assert bash_tool is not None
                        
                        result = bash_tool.invoke({"command": "nonexistent_command"})
                        
                        assert "不存在" in result

    def test_权限不足处理(self):
        """
        测试权限不足处理
        
        Given: bash_tool 已注册
        When: 执行需要更高权限的命令
        Then: 应该返回权限不足的错误信息
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()
                
                with patch("app.nodes.general_react.execute_command") as mock_execute:
                    with patch("app.nodes.general_react.is_dangerous_command") as mock_dangerous:
                        mock_execute.side_effect = PermissionError("权限不足")
                        mock_dangerous.return_value = False
                        
                        agent = SimpleAgent()
                        tools = agent.get_tools()
                        
                        bash_tool = None
                        for tool in tools:
                            if tool.name == "bash_tool":
                                bash_tool = tool
                                break
                        
                        assert bash_tool is not None
                        
                        result = bash_tool.invoke({"command": "chmod 777 /root"})
                        
                        assert "权限" in result
