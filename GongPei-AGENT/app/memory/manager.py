"""
记忆管理器
提供统一的记忆管理接口，集成所有记忆模块
"""

from typing import Any, Optional

from app.memory.auto_manager import AutoMemoryManager
from app.memory.episodic import EpisodicMemory
from app.memory.retrieval import MemoryRetriever
from app.memory.scoring import ImportanceScorer, RetentionPolicy


class MemoryManager:
    """
    记忆管理器
    
    统一管理情景记忆的存储、检索和生命周期
    """

    def __init__(self, db_path: str = "data/memory.db") -> None:
        """
        初始化记忆管理器
        
        参数:
            db_path: 数据库文件路径
        """
        self._db_path = db_path
        
        self._episodic = EpisodicMemory(db_path=db_path)
        self._scorer = ImportanceScorer()
        self._policy = RetentionPolicy()
        
        self._retriever = MemoryRetriever(self._episodic)
        self._auto_manager = AutoMemoryManager(
            episodic=self._episodic,
            scorer=self._scorer,
            policy=self._policy
        )

    def auto_retrieve(
        self,
        query: str,
        entities: Optional[list[str]] = None,
        days: Optional[int] = None,
        top_k: int = 20,
        max_tokens: int = 1000
    ) -> list[dict[str, Any]]:
        """
        自动多路召回
        
        参数:
            query: 查询文本
            entities: 实体列表
            days: 最近N天
            top_k: 返回数量
            max_tokens: 最大token数
        
        返回:
            相关记忆列表
        """
        return self._retriever.multi_recall(
            query_text=query,
            entities=entities,
            days=days,
            top_k=top_k,
            max_tokens=max_tokens
        )

    def auto_store(
        self,
        memory_type: str,
        content: str,
        session_id: str,
        **kwargs: Any
    ) -> str:
        """
        自动存储记忆（含评分、编码、去重、审计）
        
        参数:
            memory_type: 记忆类型（user_input/agent_thought/tool_call/system_output/error）
            content: 记忆内容
            session_id: 会话ID
            **kwargs: 额外参数
                - tool_name: 工具名称（tool_call类型）
                - tool_params: 工具参数（tool_call类型）
                - tool_result: 工具结果（tool_call类型）
                - error_msg: 错误信息（error类型）
        
        返回:
            记忆ID
        """
        if memory_type == "user_input":
            return self._auto_manager.intercept_user_input(
                content=content,
                session_id=session_id
            )
        elif memory_type == "agent_thought":
            return self._auto_manager.intercept_agent_thought(
                content=content,
                session_id=session_id
            )
        elif memory_type == "tool_call":
            return self._auto_manager.intercept_tool_call(
                tool_name=kwargs.get("tool_name", "unknown"),
                params=kwargs.get("tool_params", {}),
                result=kwargs.get("tool_result", ""),
                session_id=session_id
            )
        elif memory_type == "system_output":
            return self._auto_manager.intercept_system_output(
                content=content,
                session_id=session_id
            )
        elif memory_type == "error":
            return self._auto_manager.intercept_error(
                error_msg=kwargs.get("error_msg", content),
                session_id=session_id
            )
        else:
            return self._auto_manager.intercept_user_input(
                content=content,
                session_id=session_id
            )

    def rescore_all_memories(self) -> int:
        """
        对所有已有记忆重新评分（修复旧数据的重要性分数）
        
        返回:
            重评分的记忆数量
        """
        all_memories = self._episodic.search(limit=10000)
        count = 0
        for memory in all_memories:
            old_importance = memory.get("importance", 5)
            content = memory.get("content", "")
            memory_type = memory.get("type", "observation")
            new_importance = self._scorer.score(content, memory_type)
            if new_importance != old_importance:
                self._episodic.update_memory(
                    memory_id=memory["id"],
                    importance=new_importance
                )
                count += 1
        return count

    def cleanup_expired(self) -> int:
        """
        清理过期记忆
        
        返回:
            删除的记忆数量
        """
        return self._auto_manager.cleanup_expired()

    def get_memory_count(self) -> int:
        """
        获取记忆总数
        
        返回:
            记忆数量
        """
        return self._episodic.count()

    def search_memories(
        self,
        query: Optional[str] = None,
        session_id: Optional[str] = None,
        memory_type: Optional[str] = None,
        limit: int = 10
    ) -> list[dict[str, Any]]:
        """
        搜索记忆
        
        参数:
            query: 搜索关键词
            session_id: 会话ID过滤
            memory_type: 记忆类型过滤
            limit: 返回数量限制
        
        返回:
            记忆列表
        """
        return self._episodic.search(
            query=query,
            session_id=session_id,
            memory_type=memory_type,
            limit=limit
        )

    def close(self) -> None:
        """关闭所有连接"""
        self._episodic.close()

    def __enter__(self) -> "MemoryManager":
        """上下文管理器入口"""
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """上下文管理器出口"""
        self.close()
