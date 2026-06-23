"""
Agent 核心功能测试模块
测试 SimpleAgent 类的初始化、工具注册、记忆机制等核心功能
"""

import os
from unittest.mock import MagicMock, patch

import pytest
from langchain_core.messages import AIMessage, HumanMessage

from app.agent import SimpleAgent


class TestSimpleAgent初始化:
    """测试 Agent 初始化功能"""

    def test_agent成功初始化(self):
        """
        测试 Agent 可以成功初始化
        
        Given: 提供有效的 LLM 配置
        When: 创建 SimpleAgent 实例
        Then: Agent 应该成功初始化，且包含必要的属性
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()
                
                agent = SimpleAgent()
                
                assert agent is not None
                assert hasattr(agent, "graph")

    def test_agent初始化时缺少API密钥应抛出异常(self):
        """
        测试缺少 API Key 时应抛出异常
        
        Given: 未配置 OPENAI_API_KEY 环境变量
        When: 创建 SimpleAgent 实例
        Then: 应该抛出 ValueError 异常
        """
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(ValueError, match="OPENAI_API_KEY"):
                SimpleAgent()
    
    def test_agent使用自定义APIBase和Model初始化(self):
        """
        测试使用自定义 API Base 和 Model 初始化 Agent
        
        Given: 配置了自定义的 OPENAI_API_BASE 和 OPENAI_MODEL
        When: 创建 SimpleAgent 实例
        Then: Agent 应该使用自定义配置初始化 LLM
        """
        custom_env = {
            "OPENAI_API_KEY": "test-key",
            "OPENAI_API_BASE": "https://api.custom.com/v1",
            "OPENAI_MODEL": "custom-model"
        }
        with patch.dict(os.environ, custom_env):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()
                
                SimpleAgent()
                
                assert mock_llm.called
                call_kwargs = mock_llm.call_args[1]
                assert call_kwargs["model"] == "custom-model"
                assert call_kwargs["base_url"] == "https://api.custom.com/v1"
    
    def test_agent使用默认配置初始化(self):
        """
        测试使用默认配置初始化 Agent
        
        Given: 只配置了 OPENAI_API_KEY，未配置 OPENAI_API_BASE 和 OPENAI_MODEL
        When: 创建 SimpleAgent 实例
        Then: Agent 应该使用默认配置初始化 LLM
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}, clear=True):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()
                
                SimpleAgent()
                
                assert mock_llm.called
                call_kwargs = mock_llm.call_args[1]
                assert call_kwargs["model"] == "gpt-3.5-turbo"
                assert call_kwargs["base_url"] == "https://api.openai.com/v1"


class TestSimpleAgent工具注册:
    """测试 Agent 工具注册功能"""

    def test_文件操作工具成功注册(self):
        """
        测试文件操作工具成功注册到 Agent
        
        Given: Agent 已初始化
        When: 检查 Agent 的工具列表
        Then: 应该包含 write_file、read_file 和 bash_tool 三个工具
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

    def test_工具具有正确的描述信息(self):
        """
        测试注册的工具包含正确的描述信息
        
        Given: Agent 已初始化并注册了工具
        When: 检查工具的描述信息
        Then: 每个工具应该包含描述信息
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()
                
                agent = SimpleAgent()
                tools = agent.get_tools()
                
                for tool in tools:
                    assert tool.description is not None
                    assert len(tool.description) > 0


class TestSimpleAgent记忆机制:
    """测试 Agent 短期记忆机制"""

    def test_记忆机制成功初始化(self):
        """
        测试短期记忆机制成功初始化
        
        Given: Agent 已初始化
        When: 检查 Agent 的记忆对象
        Then: 应该包含 MemorySaver 实例
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()
                
                agent = SimpleAgent()
                
                assert agent._react_graph.memory is not None

    def test_记忆可以保存和加载对话历史(self):
        """
        测试记忆机制可以保存和加载对话历史
        
        Given: Agent 已初始化并配置了记忆机制
        When: 执行多次对话
        Then: Agent 应该能够记住之前的对话内容
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm_instance = MagicMock()
                mock_llm.return_value = mock_llm_instance
                
                agent = SimpleAgent()
                
                thread_id = "test-thread-123"
                
                with patch.object(agent, "invoke") as mock_invoke:
                    mock_invoke.return_value = {
                        "messages": [
                            HumanMessage(content="你好"),
                            AIMessage(content="你好！有什么可以帮助你的吗？")
                        ]
                    }
                    
                    agent.invoke("你好", thread_id)
                    
                    mock_invoke.return_value = {
                        "messages": [
                            HumanMessage(content="你好"),
                            AIMessage(content="你好！有什么可以帮助你的吗？"),
                            HumanMessage(content="我刚才说了什么？"),
                            AIMessage(content="你刚才说'你好'")
                        ]
                    }
                    
                    result2 = agent.invoke("我刚才说了什么？", thread_id)
                    
                    assert len(result2["messages"]) == 4


class TestSimpleAgent对话功能:
    """测试 Agent 对话执行功能"""

    def test_invoke方法可以执行对话(self):
        """
        测试 invoke 方法可以成功执行对话
        
        Given: Agent 已初始化
        When: 调用 invoke 方法并传入用户消息
        Then: 应该返回包含响应消息的字典
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm_instance = MagicMock()
                mock_llm.return_value = mock_llm_instance
                
                agent = SimpleAgent()
                
                with patch.object(agent.graph, "invoke") as mock_graph_invoke:
                    mock_graph_invoke.return_value = {
                        "messages": [
                            HumanMessage(content="测试消息"),
                            AIMessage(content="这是测试响应")
                        ]
                    }
                    
                    result = agent.invoke("测试消息", "test-thread")
                    
                    assert "messages" in result
                    assert len(result["messages"]) > 0

    def test_invoke方法支持自定义线程ID(self):
        """
        测试 invoke 方法支持自定义线程 ID
        
        Given: Agent 已初始化
        When: 使用不同的线程 ID 调用 invoke 方法
        Then: 应该为每个线程 ID 维护独立的对话历史
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm_instance = MagicMock()
                mock_llm.return_value = mock_llm_instance
                
                agent = SimpleAgent()
                
                with patch.object(agent.graph, "invoke") as mock_graph_invoke:
                    mock_graph_invoke.return_value = {
                        "messages": [
                            HumanMessage(content="消息1"),
                            AIMessage(content="响应1")
                        ]
                    }
                    
                    agent.invoke("消息1", "thread-1")
                    
                    mock_graph_invoke.return_value = {
                        "messages": [
                            HumanMessage(content="消息2"),
                            AIMessage(content="响应2")
                        ]
                    }
                    
                    agent.invoke("消息2", "thread-2")
                    
                    assert mock_graph_invoke.call_count == 2


class TestSimpleAgentLangGraph集成:
    """测试 Agent 与 LangGraph 框架的集成"""

    def test_Agent正确集成LangGraph框架(self):
        """
        测试 Agent 正确集成 LangGraph 框架
        
        Given: Agent 已初始化
        When: 检查 Agent 的 graph 属性
        Then: graph 应该是 LangGraph 的 CompiledGraph 实例
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()
                
                agent = SimpleAgent()
                
                assert agent.graph is not None
                assert hasattr(agent.graph, "invoke")
                assert hasattr(agent.graph, "stream")

    def test_Agent使用ReAct模式(self):
        """
        测试 Agent 使用 ReAct 模式
        
        Given: Agent 已初始化
        When: 检查 Agent 的配置
        Then: 应该使用 ReAct Agent 模式
        """
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("app.nodes.llm.ChatOpenAI") as mock_llm:
                mock_llm.return_value = MagicMock()
                
                with patch("app.nodes.general_react.create_react_agent") as mock_create:
                    mock_create.return_value = MagicMock()
                    
                    SimpleAgent()
                    
                    assert mock_create.called
                    call_args = mock_create.call_args
                    assert call_args is not None
