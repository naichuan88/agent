"""
自动记忆管理器测试
测试 AutoMemoryManager 类的各种场景
"""

import os
import tempfile
from datetime import datetime, timedelta


from app.memory.auto_manager import AutoMemoryManager
from app.memory.episodic import EpisodicMemory
from app.memory.scoring import ImportanceScorer, RetentionPolicy


class TestAutoMemoryManagerIntercept:
    """测试自动拦截"""

    def test_intercept_user_input(self):
        """测试拦截用户输入"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            episodic = EpisodicMemory(db_path=db_path)
            scorer = ImportanceScorer()
            policy = RetentionPolicy()
            
            manager = AutoMemoryManager(
                episodic=episodic,
                scorer=scorer,
                policy=policy
            )
            
            memory_id = manager.intercept_user_input(
                content="帮我扫描test.com",
                session_id="session_001"
            )
            
            assert memory_id is not None
            assert episodic.count() == 1
            
            memories = episodic.search(limit=1)
            assert memories[0]["type"] == "user_input"
            
            episodic.close()

    def test_intercept_agent_thought(self):
        """测试拦截Agent思考"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            episodic = EpisodicMemory(db_path=db_path)
            scorer = ImportanceScorer()
            policy = RetentionPolicy()
            
            manager = AutoMemoryManager(
                episodic=episodic,
                scorer=scorer,
                policy=policy
            )
            
            memory_id = manager.intercept_agent_thought(
                content="需要先进行端口扫描",
                session_id="session_001"
            )
            
            assert memory_id is not None
            memories = episodic.search(limit=1)
            assert memories[0]["type"] == "agent_thought"
            
            episodic.close()

    def test_intercept_tool_call(self):
        """测试拦截工具调用"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            episodic = EpisodicMemory(db_path=db_path)
            scorer = ImportanceScorer()
            policy = RetentionPolicy()
            
            manager = AutoMemoryManager(
                episodic=episodic,
                scorer=scorer,
                policy=policy
            )
            
            memory_id = manager.intercept_tool_call(
                tool_name="nmap",
                params={"target": "test.com"},
                result="开放端口: 80, 443",
                session_id="session_001"
            )
            
            assert memory_id is not None
            memories = episodic.search(limit=1)
            assert memories[0]["type"] == "tool_call"
            
            episodic.close()

    def test_intercept_system_output(self):
        """测试拦截系统输出"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            episodic = EpisodicMemory(db_path=db_path)
            scorer = ImportanceScorer()
            policy = RetentionPolicy()
            
            manager = AutoMemoryManager(
                episodic=episodic,
                scorer=scorer,
                policy=policy
            )
            
            memory_id = manager.intercept_system_output(
                content="扫描完成，发现2个开放端口",
                session_id="session_001"
            )
            
            assert memory_id is not None
            memories = episodic.search(limit=1)
            assert memories[0]["type"] == "system_output"
            
            episodic.close()

    def test_intercept_error(self):
        """测试拦截错误"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            episodic = EpisodicMemory(db_path=db_path)
            scorer = ImportanceScorer()
            policy = RetentionPolicy()
            
            manager = AutoMemoryManager(
                episodic=episodic,
                scorer=scorer,
                policy=policy
            )
            
            memory_id = manager.intercept_error(
                error_msg="连接超时",
                session_id="session_001"
            )
            
            assert memory_id is not None
            memories = episodic.search(limit=1)
            assert memories[0]["type"] == "error"
            
            episodic.close()


class TestAutoMemoryManagerEncode:
    """测试自动编码"""

    def test_encode_content_returns_summary(self):
        """测试编码返回摘要"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            episodic = EpisodicMemory(db_path=db_path)
            scorer = ImportanceScorer()
            policy = RetentionPolicy()
            
            manager = AutoMemoryManager(
                episodic=episodic,
                scorer=scorer,
                policy=policy
            )
            
            raw_content = "用户要求扫描test.com，Agent调用nmap工具进行端口扫描，发现开放端口80、443、22"
            summary, entities = manager.encode_content(raw_content)
            
            assert len(summary) <= 200
            assert isinstance(entities, list)
            
            episodic.close()

    def test_encode_content_extracts_entities(self):
        """测试编码提取实体"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            episodic = EpisodicMemory(db_path=db_path)
            scorer = ImportanceScorer()
            policy = RetentionPolicy()
            
            manager = AutoMemoryManager(
                episodic=episodic,
                scorer=scorer,
                policy=policy
            )
            
            raw_content = "test.com存在SQL注入漏洞，IP地址192.168.1.1"
            summary, entities = manager.encode_content(raw_content)
            
            assert "test.com" in entities or "SQL注入" in entities or "192.168.1.1" in entities
            
            episodic.close()


class TestAutoMemoryManagerSimilarity:
    """测试相似度检测"""

    def test_check_similarity_finds_similar(self):
        """测试检测相似记忆（基于bigram Jaccard相似度）"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            episodic = EpisodicMemory(db_path=db_path)
            scorer = ImportanceScorer()
            policy = RetentionPolicy()
            
            manager = AutoMemoryManager(
                episodic=episodic,
                scorer=scorer,
                policy=policy
            )
            
            episodic.save(
                content="test.com存在SQL注入漏洞",
                session_id="session_001",
                memory_type="observation",
                importance=10
            )
            
            # 完全相同内容应被检测为相似
            similar_id = manager.check_similarity(
                content="test.com存在SQL注入漏洞",
                threshold=0.8
            )
            
            assert similar_id is not None
            
            episodic.close()

    def test_check_similarity_no_similar(self):
        """测试无相似记忆"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            episodic = EpisodicMemory(db_path=db_path)
            scorer = ImportanceScorer()
            policy = RetentionPolicy()
            
            manager = AutoMemoryManager(
                episodic=episodic,
                scorer=scorer,
                policy=policy
            )
            
            episodic.save(
                content="今天天气不错",
                session_id="session_001",
                memory_type="chat",
                importance=2
            )
            
            similar_id = manager.check_similarity(
                content="test.com存在漏洞",
                threshold=0.99
            )
            
            assert similar_id is None
            
            episodic.close()

    def test_check_similarity_no_merge_different_content(self):
        """测试不同内容不会被误合并（核心场景：用户输入vs系统输出）"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            episodic = EpisodicMemory(db_path=db_path)
            scorer = ImportanceScorer()
            policy = RetentionPolicy()
            
            manager = AutoMemoryManager(
                episodic=episodic,
                scorer=scorer,
                policy=policy
            )
            
            episodic.save(
                content="我叫Bhr4m4",
                session_id="session_001",
                memory_type="user_input",
                importance=5
            )
            
            # 系统输出包含相同关键词但内容不同，不应被合并
            similar_id = manager.check_similarity(
                content="你好 Bhr4m4！很高兴认识你！有什么我可以帮助你的吗？",
                threshold=0.8
            )
            
            assert similar_id is None
            
            episodic.close()


class TestAutoMemoryManagerMerge:
    """测试记忆合并"""

    def test_merge_memory_updates_content(self):
        """测试合并更新内容"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            episodic = EpisodicMemory(db_path=db_path)
            scorer = ImportanceScorer()
            policy = RetentionPolicy()
            
            manager = AutoMemoryManager(
                episodic=episodic,
                scorer=scorer,
                policy=policy
            )
            
            memory_id = episodic.save(
                content="test.com存在SQL注入漏洞",
                session_id="session_001",
                memory_type="observation",
                importance=10
            )
            
            manager.merge_memory(
                old_id=memory_id,
                new_content="test.com确认存在SQL注入漏洞，位于登录页面"
            )
            
            memories = episodic.search(limit=1)
            assert "登录页面" in memories[0]["content"]
            assert memories[0]["status"] == "updated"
            
            episodic.close()


class TestAutoMemoryManagerAudit:
    """测试审计日志"""

    def test_add_audit_log(self):
        """测试添加审计日志"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            episodic = EpisodicMemory(db_path=db_path)
            scorer = ImportanceScorer()
            policy = RetentionPolicy()
            
            manager = AutoMemoryManager(
                episodic=episodic,
                scorer=scorer,
                policy=policy
            )
            
            memory_id = episodic.save(
                content="测试记忆",
                session_id="session_001",
                memory_type="observation",
                importance=5
            )
            
            manager.add_audit_log(
                memory_id=memory_id,
                key="updated_at",
                value=datetime.now().isoformat()
            )
            manager.add_audit_log(
                memory_id=memory_id,
                key="updated_reason",
                value="与记忆xxx相似度0.95，自动合并"
            )
            
            history = manager.get_audit_history(memory_id)
            assert len(history) == 2
            
            episodic.close()


class TestAutoMemoryManagerCleanup:
    """测试自动清理"""

    def test_cleanup_expired_memories(self):
        """测试清理过期记忆"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            episodic = EpisodicMemory(db_path=db_path)
            scorer = ImportanceScorer()
            policy = RetentionPolicy()
            
            manager = AutoMemoryManager(
                episodic=episodic,
                scorer=scorer,
                policy=policy
            )
            
            expired_time = (datetime.now() - timedelta(days=1)).isoformat()
            episodic.save(
                content="过期记忆",
                session_id="session_001",
                memory_type="observation",
                importance=3,
                expires_at=expired_time
            )
            
            future_time = (datetime.now() + timedelta(days=30)).isoformat()
            episodic.save(
                content="有效记忆",
                session_id="session_001",
                memory_type="observation",
                importance=5,
                expires_at=future_time
            )
            
            deleted_count = manager.cleanup_expired()
            
            assert deleted_count == 1
            assert episodic.count() == 1
            
            episodic.close()
