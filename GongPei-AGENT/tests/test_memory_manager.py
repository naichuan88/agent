"""
记忆管理器测试
测试 MemoryManager 类的各种场景
"""

import os
import tempfile


class TestMemoryManagerInit:
    """测试 MemoryManager 初始化"""

    def test_init_creates_components(self):
        """测试初始化创建所有组件"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            
            from app.memory.manager import MemoryManager
            manager = MemoryManager(db_path=db_path)
            
            assert manager._episodic is not None
            assert manager._scorer is not None
            assert manager._policy is not None
            assert manager._retriever is not None
            assert manager._auto_manager is not None
            
            manager.close()

    def test_init_with_custom_db_path(self):
        """测试使用自定义数据库路径初始化"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "custom.db")
            
            from app.memory.manager import MemoryManager
            manager = MemoryManager(db_path=db_path)
            
            assert manager._episodic._db_path == db_path
            
            manager.close()


class TestMemoryManagerAutoRetrieve:
    """测试自动检索"""

    def test_auto_retrieve_returns_memories(self):
        """测试自动检索返回记忆"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            
            from app.memory.manager import MemoryManager
            manager = MemoryManager(db_path=db_path)
            
            manager._episodic.save(
                content="test.com存在SQL注入漏洞",
                session_id="session_001",
                memory_type="observation",
                importance=10,
                entities=["test.com", "SQL注入"]
            )
            
            results = manager.auto_retrieve(
                query="test.com有什么漏洞",
                entities=["test.com"]
            )
            
            assert isinstance(results, list)
            
            manager.close()

    def test_auto_retrieve_empty_db(self):
        """测试空数据库自动检索"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            
            from app.memory.manager import MemoryManager
            manager = MemoryManager(db_path=db_path)
            
            results = manager.auto_retrieve(
                query="test.com有什么漏洞",
                entities=["test.com"]
            )
            
            assert results == []
            
            manager.close()


class TestMemoryManagerAutoStore:
    """测试自动存储"""

    def test_auto_store_user_input(self):
        """测试自动存储用户输入"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            
            from app.memory.manager import MemoryManager
            manager = MemoryManager(db_path=db_path)
            
            memory_id = manager.auto_store(
                memory_type="user_input",
                content="帮我扫描test.com",
                session_id="session_001"
            )
            
            assert memory_id is not None
            assert manager._episodic.count() == 1
            
            manager.close()

    def test_auto_store_tool_call(self):
        """测试自动存储工具调用"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            
            from app.memory.manager import MemoryManager
            manager = MemoryManager(db_path=db_path)
            
            memory_id = manager.auto_store(
                memory_type="tool_call",
                content="调用nmap工具扫描test.com",
                session_id="session_001",
                tool_name="nmap",
                tool_params={"target": "test.com"},
                tool_result="开放端口: 80, 443"
            )
            
            assert memory_id is not None
            
            manager.close()


class TestMemoryManagerCleanup:
    """测试自动清理"""

    def test_cleanup_expired(self):
        """测试清理过期记忆"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            
            from app.memory.manager import MemoryManager
            manager = MemoryManager(db_path=db_path)
            
            from datetime import datetime, timedelta
            
            expired_time = (datetime.now() - timedelta(days=1)).isoformat()
            manager._episodic.save(
                content="过期记忆",
                session_id="session_001",
                memory_type="observation",
                importance=3,
                expires_at=expired_time
            )
            
            deleted_count = manager.cleanup_expired()
            
            assert deleted_count == 1
            
            manager.close()


class TestMemoryManagerClose:
    """测试关闭连接"""

    def test_close_releases_resources(self):
        """测试关闭释放资源"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            
            from app.memory.manager import MemoryManager
            manager = MemoryManager(db_path=db_path)
            
            manager.close()
            
            assert manager._episodic._conn is None
