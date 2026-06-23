"""
情景记忆数据模型测试
测试 EpisodicMemory 类的各种场景
"""

import os
import tempfile
from datetime import datetime, timedelta


from app.memory.episodic import EpisodicMemory


class TestEpisodicMemoryInit:
    """测试 EpisodicMemory 初始化"""

    def test_init_creates_tables(self):
        """测试初始化创建所有表"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            memory = EpisodicMemory(db_path=db_path)
            
            import sqlite3
            conn = sqlite3.connect(db_path)
            cursor = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
            tables = [row[0] for row in cursor.fetchall()]
            conn.close()
            
            assert "episodic_memories" in tables
            assert "memory_fts" in tables
            assert "memory_metadata" in tables
            memory.close()

    def test_init_with_wal_mode(self):
        """测试启用WAL模式"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            memory = EpisodicMemory(db_path=db_path)
            
            import sqlite3
            conn = sqlite3.connect(db_path)
            cursor = conn.execute("PRAGMA journal_mode")
            mode = cursor.fetchone()[0]
            conn.close()
            
            assert mode.lower() == "wal"
            memory.close()


class TestEpisodicMemorySave:
    """测试记忆保存"""

    def test_save_basic_memory(self):
        """测试保存基本记忆"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            memory = EpisodicMemory(db_path=db_path)
            
            memory_id = memory.save(
                content="测试记忆内容",
                session_id="session_001",
                memory_type="user_input",
                importance=5
            )
            
            assert memory_id is not None
            assert memory.count() == 1
            memory.close()

    def test_save_with_entities(self):
        """测试保存带实体的记忆"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            memory = EpisodicMemory(db_path=db_path)
            
            entities = ["test.com", "192.168.1.1", "SQL注入"]
            _memory_id = memory.save(
                content="test.com存在SQL注入漏洞",
                session_id="session_001",
                memory_type="observation",
                importance=10,
                entities=entities
            )
            
            memories = memory.search(limit=1)
            assert memories[0]["entities"] == entities
            memory.close()

    def test_save_with_raw_content(self):
        """测试保存带原始内容的记忆"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            memory = EpisodicMemory(db_path=db_path)
            
            raw_content = "这是一段很长的原始内容..." * 10
            _memory_id = memory.save(
                content="简短摘要",
                session_id="session_001",
                memory_type="tool_call",
                importance=7,
                raw_content=raw_content
            )
            
            memories = memory.search(limit=1)
            assert memories[0]["raw_content"] == raw_content
            memory.close()


class TestEpisodicMemorySearch:
    """测试记忆检索"""

    def test_search_by_fulltext(self):
        """测试FTS5全文搜索"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            memory = EpisodicMemory(db_path=db_path)
            
            memory.save(
                content="发现SQL注入漏洞",
                session_id="session_001",
                memory_type="observation",
                importance=8,
                entities=["sql", "注入"]
            )
            memory.save(
                content="端口扫描完成",
                session_id="session_001",
                memory_type="observation",
                importance=5
            )
            memory.save(
                content="XSS跨站脚本攻击",
                session_id="session_001",
                memory_type="observation",
                importance=7,
                entities=["xss"]
            )
            
            results = memory.search_by_fulltext("SQL", top_k=10)
            assert len(results) >= 1
            assert any("SQL" in r["content"] for r in results)
            assert all("fts_rank" in r for r in results)
            memory.close()

    def test_search_by_fulltext_with_entities(self):
        """测试FTS5全文搜索包含实体匹配"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            memory = EpisodicMemory(db_path=db_path)
            
            memory.save(
                content="目标站点安全检测",
                session_id="session_001",
                memory_type="observation",
                importance=5,
                entities=["example.com", "192.168.1.1"]
            )
            
            results = memory.search_by_fulltext("example.com", top_k=10)
            assert len(results) >= 1
            memory.close()

    def test_search_by_importance(self):
        """测试按重要性过滤"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            memory = EpisodicMemory(db_path=db_path)
            
            for i in range(10):
                memory.save(
                    content=f"测试记忆{i}",
                    session_id="session_001",
                    memory_type="observation",
                    importance=i + 1
                )
            
            results = memory.search_by_importance(min_score=8, max_score=10)
            assert len(results) == 3
            for result in results:
                assert 8 <= result["importance"] <= 10
            memory.close()

    def test_search_by_status(self):
        """测试按状态过滤"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            memory = EpisodicMemory(db_path=db_path)
            
            memory.save(
                content="有效记忆",
                session_id="session_001",
                memory_type="observation",
                importance=5,
                status="valid"
            )
            memory.save(
                content="已更新记忆",
                session_id="session_001",
                memory_type="observation",
                importance=5,
                status="updated"
            )
            
            valid_results = memory.search_by_status("valid")
            assert len(valid_results) == 1
            
            updated_results = memory.search_by_status("updated")
            assert len(updated_results) == 1
            memory.close()

    def test_get_expired_memories(self):
        """测试获取过期记忆"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            memory = EpisodicMemory(db_path=db_path)
            
            expired_time = (datetime.now() - timedelta(days=1)).isoformat()
            memory.save(
                content="过期记忆",
                session_id="session_001",
                memory_type="observation",
                importance=3,
                expires_at=expired_time
            )
            
            future_time = (datetime.now() + timedelta(days=30)).isoformat()
            memory.save(
                content="有效记忆",
                session_id="session_001",
                memory_type="observation",
                importance=5,
                expires_at=future_time
            )
            
            expired = memory.get_expired_memories()
            assert len(expired) == 1
            assert expired[0]["content"] == "过期记忆"
            memory.close()


class TestEpisodicMemoryTransaction:
    """测试数据库事务"""

    def test_transaction_rollback_on_error(self):
        """测试事务回滚"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            memory = EpisodicMemory(db_path=db_path)
            
            try:
                with memory.transaction():
                    memory._conn.execute("""
                        INSERT INTO episodic_memories 
                        (id, timestamp, session_id, content, importance, type)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, ("test_id", "2024-01-01T00:00:00", "session_001", "测试记忆", 5, "observation"))
                    raise Exception("模拟错误")
            except Exception:
                pass
            
            assert memory.count() == 0
            memory.close()

    def test_transaction_commit_on_success(self):
        """测试事务提交"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            memory = EpisodicMemory(db_path=db_path)
            
            with memory.transaction():
                memory.save(
                    content="测试记忆",
                    session_id="session_001",
                    memory_type="observation",
                    importance=5
                )
            
            assert memory.count() == 1
            memory.close()


class TestEpisodicMemoryDelete:
    """测试记忆删除"""

    def test_delete_memory(self):
        """测试删除记忆"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            memory = EpisodicMemory(db_path=db_path)
            
            memory_id = memory.save(
                content="测试记忆",
                session_id="session_001",
                memory_type="observation",
                importance=5
            )
            
            memory.delete_memory(memory_id)
            assert memory.count() == 0
            memory.close()

    def test_delete_memory_cleans_fts(self):
        """测试删除记忆时同步清理FTS索引"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            memory = EpisodicMemory(db_path=db_path)
            
            memory_id = memory.save(
                content="待删除的SQL注入记录",
                session_id="session_001",
                memory_type="observation",
                importance=5
            )
            
            memory.delete_memory(memory_id)
            assert memory.count() == 0
            
            results = memory.search_by_fulltext("SQL", top_k=10)
            assert len(results) == 0
            memory.close()


class TestEpisodicMemoryUpdate:
    """测试记忆更新"""

    def test_update_memory(self):
        """测试更新记忆"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            memory = EpisodicMemory(db_path=db_path)
            
            memory_id = memory.save(
                content="原始内容",
                session_id="session_001",
                memory_type="observation",
                importance=5
            )
            
            memory.update_memory(
                memory_id=memory_id,
                content="更新后的内容",
                importance=8
            )
            
            memories = memory.search(limit=1)
            assert memories[0]["content"] == "更新后的内容"
            assert memories[0]["importance"] == 8
            memory.close()

    def test_update_memory_status(self):
        """测试更新记忆状态"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            memory = EpisodicMemory(db_path=db_path)
            
            memory_id = memory.save(
                content="测试记忆",
                session_id="session_001",
                memory_type="observation",
                importance=5,
                status="valid"
            )
            
            memory.update_memory(memory_id=memory_id, status="updated")
            
            memories = memory.search(limit=1)
            assert memories[0]["status"] == "updated"
            memory.close()

    def test_update_memory_syncs_fts(self):
        """测试更新记忆时同步更新FTS索引"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            memory = EpisodicMemory(db_path=db_path)
            
            memory_id = memory.save(
                content="原始内容",
                session_id="session_001",
                memory_type="observation",
                importance=5
            )
            
            results = memory.search_by_fulltext("原始", top_k=10)
            assert len(results) == 1
            
            memory.update_memory(memory_id=memory_id, content="更新后的SQL注入内容")
            
            results = memory.search_by_fulltext("SQL", top_k=10)
            assert len(results) == 1
            assert results[0]["content"] == "更新后的SQL注入内容"
            
            results = memory.search_by_fulltext("原始", top_k=10)
            assert len(results) == 0
            memory.close()


class TestEpisodicMemoryMetadata:
    """测试元数据操作"""

    def test_add_metadata(self):
        """测试添加元数据"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            memory = EpisodicMemory(db_path=db_path)
            
            memory_id = memory.save(
                content="测试记忆",
                session_id="session_001",
                memory_type="observation",
                importance=5
            )
            
            memory.add_metadata(memory_id, "updated_at", "2024-01-01T00:00:00")
            memory.add_metadata(memory_id, "updated_reason", "自动合并更新")
            
            metadata = memory.get_metadata(memory_id)
            assert len(metadata) == 2
            assert metadata["updated_at"] == "2024-01-01T00:00:00"
            assert metadata["updated_reason"] == "自动合并更新"
            memory.close()

    def test_get_audit_history(self):
        """测试获取审计历史"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            memory = EpisodicMemory(db_path=db_path)
            
            memory_id = memory.save(
                content="测试记忆",
                session_id="session_001",
                memory_type="observation",
                importance=5
            )
            
            memory.add_metadata(memory_id, "updated_at", "2024-01-01T00:00:00")
            memory.add_metadata(memory_id, "updated_reason", "相似度0.95合并")
            
            history = memory.get_audit_history(memory_id)
            assert len(history) == 2
            memory.close()


class TestEpisodicMemoryPersistence:
    """测试数据持久化"""

    def test_data_persists_after_close(self):
        """测试数据在关闭后持久化"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            
            memory1 = EpisodicMemory(db_path=db_path)
            memory1.save(
                content="持久化测试",
                session_id="session_001",
                memory_type="observation",
                importance=5
            )
            memory1.close()
            
            memory2 = EpisodicMemory(db_path=db_path)
            assert memory2.count() == 1
            memory2.close()
