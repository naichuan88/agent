"""
多路召回模块
提供向量召回、实体召回、时间召回和加权融合功能
"""

import math
from datetime import datetime, timedelta
from typing import Any, Optional


class MemoryRetriever:
    """
    记忆检索器
    
    实现多路召回策略：向量召回、实体召回、时间召回
    """

    def __init__(
        self,
        episodic_memory: Any,
        weights: Optional[dict[str, float]] = None
    ) -> None:
        """
        初始化检索器
        
        参数:
            episodic_memory: 情景记忆实例
            weights: 加权权重配置
        """
        self._episodic = episodic_memory
        self._weights = weights or {
            "fulltext": 0.3,
            "time_decay": 0.2,
            "importance": 0.5
        }
        self._time_decay_half_life = 30

    def fulltext_recall(self, query: str, top_k: int = 20) -> list[dict[str, Any]]:
        """
        全文召回（基于FTS5）
        
        对FTS5 BM25 rank做相对归一化：最相关=1.0，最不相关=0.5
        
        参数:
            query: 搜索查询文本
            top_k: 返回数量
        
        返回:
            匹配记忆列表
        """
        results = self._episodic.search_by_fulltext(query, top_k=top_k)
        if not results:
            return results
        
        ranks = [r["fts_rank"] for r in results if "fts_rank" in r]
        if not ranks:
            return results
        
        min_rank = min(ranks)
        max_rank = max(ranks)
        
        for r in results:
            raw = r.get("fts_rank")
            if raw is None:
                r["fts_rank"] = 0.0
            elif min_rank == max_rank:
                r["fts_rank"] = 1.0
            else:
                r["fts_rank"] = 0.5 + 0.5 * (max_rank - raw) / (max_rank - min_rank)
        
        return results

    def phrase_recall(self, query: str, top_k: int = 20) -> list[dict[str, Any]]:
        """
        短语召回（基于CJK连续字符SQL LIKE匹配）
        
        比FTS5单字OR匹配更精准，能找到包含"我叫""知道"等连续短语的记忆
        根据匹配短语数量分级打分：3+短语→1.0, 2短语→0.9, 1短语→0.75
        
        参数:
            query: 搜索查询文本
            top_k: 返回数量
        
        返回:
            匹配记忆列表
        """
        results = self._episodic.search_by_phrases(query, top_k=top_k)
        for r in results:
            match_count = r.get("phrase_match_count", 1)
            if match_count >= 3:
                r["fts_rank"] = 1.0
            elif match_count == 2:
                r["fts_rank"] = 0.9
            else:
                r["fts_rank"] = 0.75
        return results

    def entity_recall(self, entities: list[str], limit: int = 100) -> list[dict[str, Any]]:
        """
        实体召回
        
        参数:
            entities: 实体列表
            limit: 返回数量限制
        
        返回:
            包含指定实体的记忆列表
        """
        import json
        
        all_memories = self._episodic.search(limit=limit * 10)
        results = []
        
        for memory in all_memories:
            memory_entities = memory.get("entities", [])
            if isinstance(memory_entities, str):
                memory_entities = json.loads(memory_entities)
            
            for entity in entities:
                if entity in memory_entities:
                    results.append(memory)
                    break
        
        return results[:limit]

    def time_recall(self, days: int = 7, limit: int = 100) -> list[dict[str, Any]]:
        """
        时间召回
        
        参数:
            days: 最近N天
            limit: 返回数量限制
        
        返回:
            最近N天的记忆列表
        """
        cutoff_time = (datetime.now() - timedelta(days=days)).isoformat()
        
        cursor = self._episodic._conn.execute("""
            SELECT * FROM episodic_memories
            WHERE timestamp >= ?
            ORDER BY timestamp DESC
            LIMIT ?
        """, (cutoff_time, limit))
        
        return [self._episodic._row_to_dict(row) for row in cursor.fetchall()]

    def deduplicate(self, memories: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """
        去重
        
        参数:
            memories: 记忆列表
        
        返回:
            去重后的记忆列表，保留最高得分
        """
        seen: dict[str, dict[str, Any]] = {}
        
        for memory in memories:
            memory_id = memory.get("id")
            if memory_id is None:
                continue
            
            score = memory.get("fts_rank", 0) or memory.get("final_score", 0)
            
            if memory_id not in seen:
                seen[memory_id] = memory
            else:
                existing_score = seen[memory_id].get("fts_rank", 0) or seen[memory_id].get("final_score", 0)
                if score > existing_score:
                    seen[memory_id] = memory
        
        return list(seen.values())

    def weighted_fusion(self, memories: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """
        加权融合排序
        
        公式: 综合得分 = 全文匹配度 × 0.3 + 时间衰减 × 0.2 + 重要性归一化 × 0.5
        
        参数:
            memories: 记忆列表
        
        返回:
            排序后的记忆列表
        """
        now = datetime.now()
        
        for memory in memories:
            fts_score = memory.get("fts_rank", 0.0)
            if fts_score is None:
                fts_score = 0.0
            
            timestamp_str = memory.get("timestamp", now.isoformat())
            try:
                timestamp = datetime.fromisoformat(timestamp_str)
                days_ago = (now - timestamp).days
            except (ValueError, TypeError):
                days_ago = 0
            
            time_decay = math.exp(-days_ago / self._time_decay_half_life)
            
            importance = memory.get("importance", 5)
            importance_normalized = importance / 10.0
            
            final_score = (
                fts_score * self._weights["fulltext"] +
                time_decay * self._weights["time_decay"] +
                importance_normalized * self._weights["importance"]
            )
            
            memory["final_score"] = final_score
            memory["time_decay"] = time_decay
        
        memories.sort(key=lambda x: x.get("final_score", 0), reverse=True)
        
        return memories

    def truncate_to_limit(
        self,
        memories: list[dict[str, Any]],
        max_tokens: int = 1000,
        max_single_memory_tokens: int = 500
    ) -> list[dict[str, Any]]:
        """
        按token限制截断
        
        参数:
            memories: 记忆列表
            max_tokens: 最大token数
            max_single_memory_tokens: 单条记忆最大token数
        
        返回:
            截断后的记忆列表
        """
        def estimate_tokens(text: str) -> int:
            return len(text) // 4
        
        result = []
        total_tokens = 0
        
        for memory in memories:
            content = memory.get("content", "")
            
            tokens = estimate_tokens(content)
            
            if tokens > max_single_memory_tokens:
                truncated_length = max_single_memory_tokens * 4
                content = content[:truncated_length] + "..."
                tokens = estimate_tokens(content)
                memory = dict(memory)
                memory["content"] = content
            
            if total_tokens + tokens > max_tokens:
                break
            
            result.append(memory)
            total_tokens += tokens
        
        return result

    def multi_recall(
        self,
        query_text: Optional[str] = None,
        entities: Optional[list[str]] = None,
        days: Optional[int] = None,
        top_k: int = 20,
        max_tokens: int = 1000
    ) -> list[dict[str, Any]]:
        """
        多路召回集成
        
        参数:
            query_text: 搜索查询文本（用于全文召回）
            entities: 实体列表（用于实体召回）
            days: 最近N天（用于时间召回）
            top_k: 每路召回数量
            max_tokens: 最大token数
        
        返回:
            融合后的记忆列表
        """
        all_memories: list[dict[str, Any]] = []
        recall_limit = max(top_k * 4, 20)
        
        if query_text:
            fulltext_results = self.fulltext_recall(query_text, top_k=recall_limit)
            all_memories.extend(fulltext_results)
            phrase_results = self.phrase_recall(query_text, top_k=recall_limit)
            all_memories.extend(phrase_results)
        
        if entities:
            entity_results = self.entity_recall(entities, limit=recall_limit)
            all_memories.extend(entity_results)
        
        if days:
            time_results = self.time_recall(days=days, limit=recall_limit)
            all_memories.extend(time_results)
        
        if not all_memories:
            return []
        
        deduplicated = self.deduplicate(all_memories)
        
        sorted_memories = self.weighted_fusion(deduplicated)
        
        truncated = self.truncate_to_limit(sorted_memories, max_tokens=max_tokens)
        
        return truncated[:top_k]
