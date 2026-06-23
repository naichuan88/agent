"""
情景记忆数据模型
提供记忆的存储、检索和管理功能
"""

import json
import re
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Generator, Optional


class EpisodicMemory:
    """
    情景记忆类
    
    管理情景记忆的存储、检索和生命周期
    """

    def __init__(self, db_path: str = "data/memory.db") -> None:
        """
        初始化情景记忆
        
        参数:
            db_path: 数据库文件路径
        """
        self._db_path = db_path
        self._conn: Optional[sqlite3.Connection] = None
        self._ensure_db_dir()
        self._connect()
        self._create_tables()

    def _ensure_db_dir(self) -> None:
        """确保数据库目录存在"""
        db_dir = Path(self._db_path).parent
        if db_dir and not db_dir.exists():
            db_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _tokenizeCjk(text: str) -> str:
        """对CJK字符之间插入空格，使FTS5能正确分词索引"""
        result: list[str] = []
        for ch in text:
            cp = ord(ch)
            if (0x4E00 <= cp <= 0x9FFF or 0x3400 <= cp <= 0x4DBF or
                    0x20000 <= cp <= 0x2A6DF or 0xF900 <= cp <= 0xFAFF):
                result.append(f" {ch} ")
            else:
                result.append(ch)
        return "".join(result)

    def _connect(self) -> None:
        """连接到数据库"""
        self._conn = sqlite3.connect(self._db_path, check_same_thread=False)
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.row_factory = sqlite3.Row

    def _create_tables(self) -> None:
        """创建数据库表"""
        self._conn.executescript("""
            CREATE TABLE IF NOT EXISTS episodic_memories (
                id TEXT PRIMARY KEY,
                timestamp TEXT NOT NULL,
                session_id TEXT NOT NULL,
                content TEXT NOT NULL,
                raw_content TEXT,
                importance INTEGER NOT NULL DEFAULT 5,
                type TEXT NOT NULL DEFAULT 'observation',
                entities TEXT NOT NULL DEFAULT '[]',
                status TEXT NOT NULL DEFAULT 'valid',
                expires_at TEXT
            );
            
            CREATE TABLE IF NOT EXISTS memory_metadata (
                id TEXT PRIMARY KEY,
                memory_id TEXT NOT NULL,
                key TEXT NOT NULL,
                value TEXT NOT NULL,
                FOREIGN KEY (memory_id) REFERENCES episodic_memories(id) ON DELETE CASCADE
            );
            
            CREATE INDEX IF NOT EXISTS idx_episodic_session ON episodic_memories(session_id);
            CREATE INDEX IF NOT EXISTS idx_episodic_timestamp ON episodic_memories(timestamp);
            CREATE INDEX IF NOT EXISTS idx_episodic_importance ON episodic_memories(importance);
            CREATE INDEX IF NOT EXISTS idx_episodic_status ON episodic_memories(status);
            CREATE INDEX IF NOT EXISTS idx_episodic_expires ON episodic_memories(expires_at);
            CREATE INDEX IF NOT EXISTS idx_metadata_memory ON memory_metadata(memory_id);
        """)
        self._conn.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS memory_fts USING fts5(memory_id, content, raw_content, entities)
        """)
        self._backfill_fts_index()
        self._conn.commit()

    def _backfill_fts_index(self) -> None:
        """为未索引的旧记忆回填FTS5索引"""
        cursor = self._conn.execute("""
            SELECT e.id, e.content, e.raw_content, e.entities
            FROM episodic_memories e
            LEFT JOIN memory_fts f ON e.id = f.memory_id
            WHERE f.memory_id IS NULL
        """)
        unindexed = cursor.fetchall()
        if not unindexed:
            return
        for row in unindexed:
            self._conn.execute("""
                INSERT INTO memory_fts (memory_id, content, raw_content, entities)
                VALUES (?, ?, ?, ?)
            """, (
                row["id"],
                self._tokenizeCjk(row["content"]),
                self._tokenizeCjk(row["raw_content"] or ""),
                self._tokenizeCjk(row["entities"])
            ))
        self._conn.commit()

    @contextmanager
    def transaction(self) -> Generator[None, None, None]:
        """
        事务上下文管理器
        
        使用示例:
            with memory.transaction():
                memory.save(...)
        """
        self._conn.execute("BEGIN")
        try:
            yield
            self._conn.commit()
        except Exception:
            self._conn.rollback()
            raise

    def save(
        self,
        content: str,
        session_id: str,
        memory_type: str = "observation",
        importance: int = 5,
        entities: Optional[list[str]] = None,
        raw_content: Optional[str] = None,
        status: str = "valid",
        expires_at: Optional[str] = None
    ) -> str:
        """
        保存记忆
        
        参数:
            content: 记忆核心摘要
            session_id: 所属会话ID
            memory_type: 记忆类型
            importance: 重要性评分（1-10）
            entities: 关联实体列表
            raw_content: 原始内容
            status: 记忆状态
            expires_at: 过期时间（ISO 8601格式）
        
        返回:
            记忆ID
        """
        memory_id = str(uuid.uuid4())
        timestamp = datetime.now().isoformat()
        entities_json = json.dumps(entities or [], ensure_ascii=False)
        
        self._conn.execute("""
            INSERT INTO episodic_memories 
            (id, timestamp, session_id, content, raw_content, importance, type, entities, status, expires_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (memory_id, timestamp, session_id, content, raw_content, importance, memory_type, entities_json, status, expires_at))
        self._conn.execute("""
            INSERT INTO memory_fts (memory_id, content, raw_content, entities)
            VALUES (?, ?, ?, ?)
        """, (memory_id, self._tokenizeCjk(content), self._tokenizeCjk(raw_content or ""), self._tokenizeCjk(entities_json)))
        self._conn.commit()
        
        return memory_id

    def search(
        self,
        query: Optional[str] = None,
        session_id: Optional[str] = None,
        memory_type: Optional[str] = None,
        limit: int = 10
    ) -> list[dict[str, Any]]:
        """
        搜索记忆
        
        参数:
            query: 搜索关键词（模糊匹配content）
            session_id: 会话ID过滤
            memory_type: 记忆类型过滤
            limit: 返回数量限制
        
        返回:
            记忆列表
        """
        sql = "SELECT * FROM episodic_memories WHERE 1=1"
        params: list[Any] = []
        
        if query:
            sql += " AND content LIKE ?"
            params.append(f"%{query}%")
        
        if session_id:
            sql += " AND session_id = ?"
            params.append(session_id)
        
        if memory_type:
            sql += " AND type = ?"
            params.append(memory_type)
        
        sql += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)
        
        cursor = self._conn.execute(sql, params)
        return [self._row_to_dict(row) for row in cursor.fetchall()]

    def search_by_fulltext(self, query: str, top_k: int = 20) -> list[dict[str, Any]]:
        """基于FTS5全文搜索记忆（OR匹配，任一关键词命中即返回）"""
        tokenized = self._tokenizeCjk(query)
        sanitized = re.sub(r'[^\w\s\u4e00-\u9fff\u3400-\u4dbf]', ' ', tokenized)
        terms = sanitized.split()
        if not terms:
            return []
        fts_query = " OR ".join(terms)
        cursor = self._conn.execute("""
            SELECT e.*, fts.rank as fts_rank
            FROM episodic_memories e
            JOIN memory_fts fts ON e.id = fts.memory_id
            WHERE memory_fts MATCH ?
            ORDER BY fts.rank
            LIMIT ?
        """, (fts_query, top_k))
        results = []
        for row in cursor.fetchall():
            memory_dict = self._row_to_dict(row)
            memory_dict["fts_rank"] = row["fts_rank"]
            results.append(memory_dict)
        return results

    def search_by_phrases(self, query: str, top_k: int = 20) -> list[dict[str, Any]]:
        """
        基于CJK短语的记忆搜索（SQL LIKE匹配连续中文字符）
        
        比FTS5单字OR匹配更精准，能找到包含"我叫""知道"等连续短语的记忆
        每条结果附带phrase_match_count字段，表示匹配了多少个短语
        
        参数:
            query: 搜索查询文本
            top_k: 返回数量
        
        返回:
            匹配记忆列表（按匹配短语数降序）
        """
        phrases = self._extract_cjk_phrases(query)
        if not phrases:
            return []
        
        conditions = []
        params: list[Any] = []
        for phrase in phrases:
            conditions.append("content LIKE ?")
            params.append(f"%{phrase}%")
        
        where_clause = " OR ".join(conditions)
        params.append(top_k * 5)
        
        cursor = self._conn.execute(f"""
            SELECT * FROM episodic_memories
            WHERE {where_clause}
            ORDER BY timestamp DESC
            LIMIT ?
        """, params)
        
        results = []
        for row in cursor.fetchall():
            memory_dict = self._row_to_dict(row)
            content = memory_dict.get("content", "")
            match_count = sum(1 for p in phrases if p in content)
            memory_dict["phrase_match_count"] = match_count
            results.append(memory_dict)
        
        results.sort(key=lambda x: x.get("phrase_match_count", 0), reverse=True)
        return results[:top_k]

    @staticmethod
    def _extract_cjk_phrases(query: str, min_len: int = 2) -> list[str]:
        """提取查询中的连续CJK短语（2字符及以上）"""
        phrases = set()
        for match in re.finditer(r'[\u4e00-\u9fff\u3400-\u4dbf]{2,}', query):
            text = match.group()
            for i in range(len(text) - 1):
                phrases.add(text[i:i + 2])
        return list(phrases)

    def search_by_importance(
        self,
        min_score: int = 1,
        max_score: int = 10,
        limit: int = 100
    ) -> list[dict[str, Any]]:
        """
        按重要性过滤
        
        参数:
            min_score: 最小重要性分数
            max_score: 最大重要性分数
            limit: 返回数量限制
        
        返回:
            记忆列表
        """
        cursor = self._conn.execute("""
            SELECT * FROM episodic_memories
            WHERE importance >= ? AND importance <= ?
            ORDER BY importance DESC, timestamp DESC
            LIMIT ?
        """, (min_score, max_score, limit))
        
        return [self._row_to_dict(row) for row in cursor.fetchall()]

    def search_by_status(self, status: str, limit: int = 100) -> list[dict[str, Any]]:
        """
        按状态过滤
        
        参数:
            status: 记忆状态
            limit: 返回数量限制
        
        返回:
            记忆列表
        """
        cursor = self._conn.execute("""
            SELECT * FROM episodic_memories
            WHERE status = ?
            ORDER BY timestamp DESC
            LIMIT ?
        """, (status, limit))
        
        return [self._row_to_dict(row) for row in cursor.fetchall()]

    def get_expired_memories(self, limit: int = 1000) -> list[dict[str, Any]]:
        """
        获取过期记忆
        
        参数:
            limit: 返回数量限制
        
        返回:
            过期记忆列表
        """
        now = datetime.now().isoformat()
        cursor = self._conn.execute("""
            SELECT * FROM episodic_memories
            WHERE expires_at IS NOT NULL AND expires_at < ?
            ORDER BY expires_at ASC
            LIMIT ?
        """, (now, limit))
        
        return [self._row_to_dict(row) for row in cursor.fetchall()]

    def delete_memory(self, memory_id: str) -> None:
        """
        删除记忆（事务内删除主记录、FTS索引、元数据）
        
        参数:
            memory_id: 记忆ID
        """
        with self.transaction():
            self._conn.execute("DELETE FROM memory_metadata WHERE memory_id = ?", (memory_id,))
            self._conn.execute("DELETE FROM memory_fts WHERE memory_id = ?", (memory_id,))
            self._conn.execute("DELETE FROM episodic_memories WHERE id = ?", (memory_id,))

    def update_memory(
        self,
        memory_id: str,
        content: Optional[str] = None,
        importance: Optional[int] = None,
        status: Optional[str] = None,
        entities: Optional[list[str]] = None,
        expires_at: Optional[str] = None
    ) -> None:
        """
        更新记忆
        
        参数:
            memory_id: 记忆ID
            content: 新内容
            importance: 新重要性分数
            status: 新状态
            entities: 新实体列表
            expires_at: 新过期时间
        """
        updates: list[str] = []
        params: list[Any] = []
        
        if content is not None:
            updates.append("content = ?")
            params.append(content)
        
        if importance is not None:
            updates.append("importance = ?")
            params.append(importance)
        
        if status is not None:
            updates.append("status = ?")
            params.append(status)
        
        if entities is not None:
            updates.append("entities = ?")
            params.append(json.dumps(entities, ensure_ascii=False))
        
        if expires_at is not None:
            updates.append("expires_at = ?")
            params.append(expires_at)
        
        if not updates:
            return
        
        params.append(memory_id)
        sql = f"UPDATE episodic_memories SET {', '.join(updates)} WHERE id = ?"
        self._conn.execute(sql, params)
        
        need_fts_update = content is not None or entities is not None
        if need_fts_update:
            row = self._conn.execute(
                "SELECT content, raw_content, entities FROM episodic_memories WHERE id = ?",
                (memory_id,)
            ).fetchone()
            if row:
                self._conn.execute(
                    "DELETE FROM memory_fts WHERE memory_id = ?", (memory_id,)
                )
                self._conn.execute(
                    "INSERT INTO memory_fts (memory_id, content, raw_content, entities) VALUES (?, ?, ?, ?)",
                    (memory_id, self._tokenizeCjk(row["content"]), self._tokenizeCjk(row["raw_content"] or ""), self._tokenizeCjk(row["entities"]))
                )
        
        self._conn.commit()

    def add_metadata(self, memory_id: str, key: str, value: str) -> None:
        """
        添加元数据
        
        参数:
            memory_id: 记忆ID
            key: 元数据键
            value: 元数据值
        """
        metadata_id = str(uuid.uuid4())
        self._conn.execute("""
            INSERT INTO memory_metadata (id, memory_id, key, value)
            VALUES (?, ?, ?, ?)
        """, (metadata_id, memory_id, key, value))
        self._conn.commit()

    def get_metadata(self, memory_id: str) -> dict[str, str]:
        """
        获取记忆的所有元数据
        
        参数:
            memory_id: 记忆ID
        
        返回:
            元数据字典
        """
        cursor = self._conn.execute("""
            SELECT key, value FROM memory_metadata WHERE memory_id = ?
        """, (memory_id,))
        
        return {row["key"]: row["value"] for row in cursor.fetchall()}

    def get_audit_history(self, memory_id: str) -> list[dict[str, str]]:
        """
        获取审计历史
        
        参数:
            memory_id: 记忆ID
        
        返回:
            审计记录列表
        """
        cursor = self._conn.execute("""
            SELECT key, value FROM memory_metadata 
            WHERE memory_id = ? AND key LIKE 'updated%'
            ORDER BY id
        """, (memory_id,))
        
        return [{"key": row["key"], "value": row["value"]} for row in cursor.fetchall()]

    def count(self) -> int:
        """获取记忆总数"""
        cursor = self._conn.execute("SELECT COUNT(*) FROM episodic_memories")
        return cursor.fetchone()[0]

    def _row_to_dict(self, row: sqlite3.Row) -> dict[str, Any]:
        """将数据库行转换为字典"""
        result = dict(row)
        if "entities" in result and isinstance(result["entities"], str):
            result["entities"] = json.loads(result["entities"])
        return result

    def close(self) -> None:
        """关闭数据库连接"""
        if self._conn:
            self._conn.close()
            self._conn = None

    def __del__(self) -> None:
        """析构函数"""
        self.close()
