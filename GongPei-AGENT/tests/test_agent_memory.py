"""
Agent集成记忆系统测试
测试 SimpleAgent 与记忆系统的集成
"""

import os
import tempfile
from unittest.mock import MagicMock, patch


class TestAgentMemoryIntegration:
    """测试Agent与记忆系统集成"""

    def test_agent_initializes_memory_manager(self):
        """测试Agent初始化时创建MemoryManager"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            
            with patch.dict(os.environ, {
                'OPENAI_API_KEY': 'test-key',
                'OPENAI_API_BASE': 'https://api.openai.com/v1'
            }):
                from app.agent import SimpleAgent
                
                agent = SimpleAgent(memory_db_path=db_path)
                
                assert agent._memory_manager is not None
                
                agent.close()

    def test_agent_close_releases_memory_resources(self):
        """测试Agent关闭时释放记忆资源"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            
            with patch.dict(os.environ, {
                'OPENAI_API_KEY': 'test-key',
                'OPENAI_API_BASE': 'https://api.openai.com/v1'
            }):
                from app.agent import SimpleAgent
                
                agent = SimpleAgent(memory_db_path=db_path)
                agent.close()
                
                assert agent._memory_manager._episodic._conn is None


class TestAgentMemoryIntercept:
    """测试Agent自动记忆拦截"""

    def test_intercept_user_input_on_invoke(self):
        """测试invoke方法拦截用户输入"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            
            with patch.dict(os.environ, {
                'OPENAI_API_KEY': 'test-key',
                'OPENAI_API_BASE': 'https://api.openai.com/v1'
            }):
                from app.agent import SimpleAgent
                
                agent = SimpleAgent(memory_db_path=db_path)
                
                mock_invoke = MagicMock(return_value={"messages": []})
                agent.graph.invoke = mock_invoke
                
                agent.invoke("测试消息", "thread_001")
                
                assert agent._memory_manager._episodic.count() == 1
                
                agent.close()

    def test_intercept_user_input_on_stream(self):
        """测试streamInvoke方法拦截用户输入"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            
            with patch.dict(os.environ, {
                'OPENAI_API_KEY': 'test-key',
                'OPENAI_API_BASE': 'https://api.openai.com/v1'
            }):
                from app.agent import SimpleAgent
                
                agent = SimpleAgent(memory_db_path=db_path)
                
                mock_stream = MagicMock(return_value=iter([]))
                agent.graph.stream = mock_stream
                
                list(agent.streamInvoke("测试消息", "thread_001"))
                
                assert agent._memory_manager._episodic.count() == 1
                
                agent.close()
