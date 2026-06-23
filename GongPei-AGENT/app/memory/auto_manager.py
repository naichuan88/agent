"""
自动记忆管理器
提供自动拦截、编码、更新、清理功能
"""

import re
from datetime import datetime
from typing import Any, Optional, Tuple


class AutoMemoryManager:
    """
    自动记忆管理器
    
    自动拦截Agent执行过程中的内容，进行编码、去重、存储
    """

    def __init__(
        self,
        episodic: Any,
        scorer: Any,
        policy: Any
    ) -> None:
        """
        初始化自动记忆管理器
        
        参数:
            episodic: 情景记忆实例
            scorer: 重要性评分器
            policy: 保留策略
        """
        self._episodic = episodic
        self._scorer = scorer
        self._policy = policy

    def intercept_user_input(self, content: str, session_id: str) -> str:
        """
        拦截用户输入
        
        参数:
            content: 用户输入内容
            session_id: 会话ID
        
        返回:
            记忆ID
        """
        return self._store_memory(
            content=content,
            session_id=session_id,
            memory_type="user_input"
        )

    def intercept_agent_thought(self, content: str, session_id: str) -> str:
        """
        拦截Agent思考
        
        参数:
            content: 思考内容
            session_id: 会话ID
        
        返回:
            记忆ID
        """
        return self._store_memory(
            content=content,
            session_id=session_id,
            memory_type="agent_thought"
        )

    def intercept_tool_call(
        self,
        tool_name: str,
        params: dict[str, Any],
        result: str,
        session_id: str
    ) -> str:
        """
        拦截工具调用
        
        参数:
            tool_name: 工具名称
            params: 工具参数
            result: 执行结果
            session_id: 会话ID
        
        返回:
            记忆ID
        """
        content = f"调用{tool_name}工具: {result}"
        entities = [tool_name]
        
        if "target" in params:
            entities.append(params["target"])
        if "url" in params:
            entities.append(params["url"])
        
        return self._store_memory(
            content=content,
            session_id=session_id,
            memory_type="tool_call",
            entities=entities
        )

    def intercept_system_output(self, content: str, session_id: str) -> str:
        """
        拦截系统输出
        
        参数:
            content: 输出内容
            session_id: 会话ID
        
        返回:
            记忆ID
        """
        return self._store_memory(
            content=content,
            session_id=session_id,
            memory_type="system_output"
        )

    def intercept_error(self, error_msg: str, session_id: str) -> str:
        """
        拦截错误
        
        参数:
            error_msg: 错误信息
            session_id: 会话ID
        
        返回:
            记忆ID
        """
        return self._store_memory(
            content=error_msg,
            session_id=session_id,
            memory_type="error"
        )

    def _store_memory(
        self,
        content: str,
        session_id: str,
        memory_type: str,
        entities: Optional[list[str]] = None
    ) -> str:
        """
        存储记忆（内部方法）
        
        参数:
            content: 记忆内容
            session_id: 会话ID
            memory_type: 记忆类型
            entities: 实体列表
        
        返回:
            记忆ID
        """
        summary, extracted_entities = self.encode_content(content)
        all_entities = list(set((entities or []) + extracted_entities))
        
        importance = self._scorer.score(content, memory_type)
        expires_at = self._policy.calculate_expiry(importance)
        
        similar_id = self.check_similarity(content)
        if similar_id:
            self.merge_memory(similar_id, content)
            return similar_id
        
        return self._episodic.save(
            content=summary,
            session_id=session_id,
            memory_type=memory_type,
            importance=importance,
            entities=all_entities,
            raw_content=content if len(content) > len(summary) else None,
            expires_at=expires_at
        )

    def encode_content(self, raw_content: str) -> Tuple[str, list[str]]:
        """
        编码内容：压缩摘要 + 提取实体
        
        参数:
            raw_content: 原始内容
        
        返回:
            (摘要, 实体列表)
        """
        entities = self._extract_entities(raw_content)
        
        summary = raw_content[:200] if len(raw_content) > 200 else raw_content
        
        return summary, entities

    def _extract_entities(self, content: str) -> list[str]:
        """
        提取实体
        
        参数:
            content: 内容文本
        
        返回:
            实体列表
        """
        entities = []
        
        domain_pattern = r'\b(?:[a-zA-Z0-9](?:[a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}\b'
        domains = re.findall(domain_pattern, content)
        entities.extend(domains)
        
        ip_pattern = r'\b(?:\d{1,3}\.){3}\d{1,3}\b'
        ips = re.findall(ip_pattern, content)
        entities.extend(ips)
        
        port_pattern = r'\b(?:端口|port)[：:\s]*(\d{1,5})\b'
        ports = re.findall(port_pattern, content, re.IGNORECASE)
        entities.extend([f"端口{p}" for p in ports])
        
        vuln_keywords = [
            "SQL注入", "XSS", "CSRF", "RCE", "SSRF", "XXE",
            "漏洞", "注入", "跨站", "执行", "文件包含"
        ]
        for keyword in vuln_keywords:
            if keyword in content:
                entities.append(keyword)
        
        return list(set(entities))

    def check_similarity(self, content: str, threshold: float = 0.8) -> Optional[str]:
        """
        检查相似记忆（基于文本内容相似度）
        
        使用FTS5召回候选，再用bigram Jaccard验证真实相似度，
        避免仅因关键词重叠就误合并不同记忆
        
        参数:
            content: 内容文本
            threshold: 相似度阈值（bigram Jaccard）
        
        返回:
            相似记忆ID，无则返回None
        """
        candidates = self._episodic.search_by_fulltext(content, top_k=5)
        
        for candidate in candidates:
            stored_content = candidate.get("content", "")
            similarity = self._text_similarity(content, stored_content)
            if similarity >= threshold:
                return candidate["id"]
        
        return None

    @staticmethod
    def _text_similarity(text1: str, text2: str) -> float:
        """基于bigram Jaccard的文本相似度"""
        if not text1 or not text2:
            return 0.0
        if text1 == text2:
            return 1.0

        def get_bigrams(text: str) -> set[str]:
            return {text[i:i + 2] for i in range(len(text) - 1)}

        bigrams1 = get_bigrams(text1)
        bigrams2 = get_bigrams(text2)
        intersection = bigrams1 & bigrams2
        union = bigrams1 | bigrams2
        if not union:
            return 0.0
        return len(intersection) / len(union)

    def merge_memory(
        self,
        old_id: str,
        new_content: str
    ) -> None:
        """
        合并更新记忆
        
        参数:
            old_id: 原记忆ID
            new_content: 新内容
        """
        self._episodic.update_memory(
            memory_id=old_id,
            content=new_content[:200],
            status="updated"
        )
        
        self.add_audit_log(
            memory_id=old_id,
            key="updated_at",
            value=datetime.now().isoformat()
        )
        self.add_audit_log(
            memory_id=old_id,
            key="updated_reason",
            value="相似度超过阈值，自动合并更新"
        )

    def add_audit_log(self, memory_id: str, key: str, value: str) -> None:
        """
        添加审计日志
        
        参数:
            memory_id: 记忆ID
            key: 日志键
            value: 日志值
        """
        self._episodic.add_metadata(memory_id, key, value)

    def get_audit_history(self, memory_id: str) -> list[dict[str, str]]:
        """
        获取审计历史
        
        参数:
            memory_id: 记忆ID
        
        返回:
            审计记录列表
        """
        return self._episodic.get_audit_history(memory_id)

    def cleanup_expired(self) -> int:
        """
        清理过期记忆
        
        返回:
            删除的记忆数量
        """
        expired_memories = self._episodic.get_expired_memories()
        
        deleted_count = 0
        for memory in expired_memories:
            self._episodic.delete_memory(memory["id"])
            deleted_count += 1
        
        return deleted_count
