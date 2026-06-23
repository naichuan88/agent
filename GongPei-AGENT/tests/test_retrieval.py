"""
多路召回模块测试
测试 MemoryRetriever 类的各种场景
"""

import os
import tempfile
from datetime import datetime, timedelta


from app.memory.episodic import EpisodicMemory
from app.memory.retrieval import MemoryRetriever


class TestMemoryRetrieverFulltextRecall:
    """测试全文召回"""

    def test_fulltext_recall_returns_top_k(self):
        """测试全文召回返回Top K结果"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            episodic = EpisodicMemory(db_path=db_path)
            retriever = MemoryRetriever(episodic)
            
            for i in range(10):
                episodic.save(
                    content=f"test.com测试记忆{i}",
                    session_id="session_001",
                    memory_type="observation",
                    importance=5
                )
            
            results = retriever.fulltext_recall("test.com", top_k=5)
            
            assert len(results) <= 5
            episodic.close()

    def test_fulltext_recall_empty_store(self):
        """测试空存储全文召回"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            episodic = EpisodicMemory(db_path=db_path)
            retriever = MemoryRetriever(episodic)
            
            results = retriever.fulltext_recall("test.com", top_k=5)
            
            assert results == []
            episodic.close()


class TestMemoryRetrieverEntityRecall:
    """测试实体召回"""

    def test_entity_recall_matches_entities(self):
        """测试实体召回匹配实体"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            episodic = EpisodicMemory(db_path=db_path)
            retriever = MemoryRetriever(episodic)
            
            episodic.save(
                content="test.com存在漏洞",
                session_id="session_001",
                memory_type="observation",
                importance=8,
                entities=["test.com", "漏洞"]
            )
            episodic.save(
                content="demo.com扫描完成",
                session_id="session_001",
                memory_type="observation",
                importance=5,
                entities=["demo.com"]
            )
            
            results = retriever.entity_recall(["test.com"])
            
            assert len(results) == 1
            assert "test.com" in results[0]["entities"]
            episodic.close()

    def test_entity_recall_multiple_entities(self):
        """测试多实体召回"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            episodic = EpisodicMemory(db_path=db_path)
            retriever = MemoryRetriever(episodic)
            
            episodic.save(
                content="test.com存在SQL注入",
                session_id="session_001",
                memory_type="observation",
                importance=8,
                entities=["test.com", "SQL注入"]
            )
            episodic.save(
                content="demo.com存在XSS漏洞",
                session_id="session_001",
                memory_type="observation",
                importance=7,
                entities=["demo.com", "XSS"]
            )
            
            results = retriever.entity_recall(["test.com", "SQL注入"])
            
            assert len(results) >= 1
            episodic.close()


class TestMemoryRetrieverTimeRecall:
    """测试时间召回"""

    def test_time_recall_recent_memories(self):
        """测试时间召回返回最近记忆"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            episodic = EpisodicMemory(db_path=db_path)
            retriever = MemoryRetriever(episodic)
            
            for i in range(5):
                episodic.save(
                    content=f"测试记忆{i}",
                    session_id="session_001",
                    memory_type="observation",
                    importance=5
                )
            
            results = retriever.time_recall(days=7)
            
            assert len(results) == 5
            episodic.close()

    def test_time_recall_no_recent_memories(self):
        """测试时间召回无最近记忆"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            episodic = EpisodicMemory(db_path=db_path)
            retriever = MemoryRetriever(episodic)
            
            old_time = (datetime.now() - timedelta(days=30)).isoformat()
            episodic._conn.execute("""
                INSERT INTO episodic_memories 
                (id, timestamp, session_id, content, importance, type, entities, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, ("old_id", old_time, "session_001", "旧记忆", 5, "observation", "[]", "valid"))
            episodic._conn.commit()
            
            results = retriever.time_recall(days=7)
            
            assert len(results) == 0
            episodic.close()


class TestMemoryRetrieverDeduplicate:
    """测试去重"""

    def test_deduplicate_removes_duplicates(self):
        """测试去重移除重复记忆"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            episodic = EpisodicMemory(db_path=db_path)
            retriever = MemoryRetriever(episodic)
            
            memory1 = {
                "id": "mem_001",
                "content": "测试记忆",
                "fts_rank": -0.5,
                "importance": 5
            }
            memory2 = {
                "id": "mem_001",
                "content": "测试记忆",
                "fts_rank": -0.8,
                "importance": 5
            }
            memory3 = {
                "id": "mem_002",
                "content": "另一个记忆",
                "fts_rank": -1.0,
                "importance": 5
            }
            
            results = retriever.deduplicate([memory1, memory2, memory3])
            
            assert len(results) == 2
            episodic.close()

    def test_deduplicate_keeps_highest_score(self):
        """测试去重保留最高分"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            episodic = EpisodicMemory(db_path=db_path)
            retriever = MemoryRetriever(episodic)
            
            memory1 = {
                "id": "mem_001",
                "content": "测试记忆",
                "fts_rank": -0.5,
                "importance": 5
            }
            memory2 = {
                "id": "mem_001",
                "content": "测试记忆",
                "fts_rank": -0.3,
                "importance": 5
            }
            
            results = retriever.deduplicate([memory1, memory2])
            
            assert len(results) == 1
            assert results[0]["fts_rank"] == -0.3
            episodic.close()


class TestMemoryRetrieverWeightedFusion:
    """测试加权融合排序"""

    def test_weighted_fusion_sorts_correctly(self):
        """测试加权融合排序正确"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            episodic = EpisodicMemory(db_path=db_path)
            retriever = MemoryRetriever(episodic)
            
            memories = [
                {
                    "id": "mem_001",
                    "content": "记忆1",
                    "fts_rank": -0.5,
                    "importance": 5,
                    "timestamp": datetime.now().isoformat()
                },
                {
                    "id": "mem_002",
                    "content": "记忆2",
                    "fts_rank": -1.0,
                    "importance": 10,
                    "timestamp": datetime.now().isoformat()
                }
            ]
            
            results = retriever.weighted_fusion(memories)
            
            assert len(results) == 2
            assert results[0]["final_score"] >= results[1]["final_score"]
            episodic.close()

    def test_weighted_fusion_formula(self):
        """测试加权融合公式"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            episodic = EpisodicMemory(db_path=db_path)
            retriever = MemoryRetriever(episodic)
            
            memory = {
                "id": "mem_001",
                "content": "测试",
                "fts_rank": -0.5,
                "importance": 10,
                "timestamp": datetime.now().isoformat()
            }
            
            results = retriever.weighted_fusion([memory])
            
            assert "final_score" in results[0]
            episodic.close()


class TestMemoryRetrieverTruncateToLimit:
    """测试上下文长度限制"""

    def test_truncate_to_limit_basic(self):
        """测试基本截断"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            episodic = EpisodicMemory(db_path=db_path)
            retriever = MemoryRetriever(episodic)
            
            memories = [
                {"id": f"mem_{i}", "content": "测试内容" * 100, "final_score": 10 - i}
                for i in range(5)
            ]
            
            results = retriever.truncate_to_limit(memories, max_tokens=100)
            
            total_length = sum(len(m["content"]) for m in results)
            assert total_length <= 100 * 4
            episodic.close()

    def test_truncate_single_long_memory(self):
        """测试单条超长记忆截断"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            episodic = EpisodicMemory(db_path=db_path)
            retriever = MemoryRetriever(episodic)
            
            long_content = "测试内容" * 1000
            memories = [
                {"id": "mem_001", "content": long_content, "final_score": 1.0}
            ]
            
            results = retriever.truncate_to_limit(memories, max_tokens=100)
            
            if results:
                assert len(results[0]["content"]) <= 500 * 4 + 10
            episodic.close()


class TestMemoryRetrieverMultiRecall:
    """测试多路召回集成"""

    def test_multi_recall_combines_results(self):
        """测试多路召回合并结果"""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            episodic = EpisodicMemory(db_path=db_path)
            retriever = MemoryRetriever(episodic)
            
            for i in range(5):
                episodic.save(
                    content=f"test.com测试记忆{i}",
                    session_id="session_001",
                    memory_type="observation",
                    importance=5 + i,
                    entities=["test.com"]
                )
            
            results = retriever.multi_recall(
                query_text="test.com",
                entities=["test.com"],
                top_k=10
            )
            
            assert len(results) <= 10
            memory_ids = [r["id"] for r in results]
            assert len(memory_ids) == len(set(memory_ids))
            episodic.close()
