"""诊断脚本：检查实际memory.db数据库状态"""
import sqlite3

conn = sqlite3.connect("memory.db")
conn.row_factory = sqlite3.Row

cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [row[0] for row in cursor.fetchall()]
print(f"数据库表: {tables}")

cursor = conn.execute("SELECT COUNT(*) FROM episodic_memories")
count = cursor.fetchone()[0]
print(f"记忆总数: {count}")

cursor = conn.execute("SELECT id, type, content, timestamp FROM episodic_memories ORDER BY timestamp DESC LIMIT 10")
for row in cursor.fetchall():
    t = row["type"]
    c = row["content"][:80]
    ts = row["timestamp"]
    print(f"  type={t}, content={c}, ts={ts}")

try:
    cursor = conn.execute("SELECT COUNT(*) FROM memory_fts")
    fts_count = cursor.fetchone()[0]
    print(f"FTS5索引数: {fts_count}")
except Exception as e:
    print(f"FTS5表不存在或异常: {type(e).__name__}: {e}")

try:
    cursor = conn.execute("SELECT * FROM memory_fts WHERE memory_fts MATCH 'Bhr4m4' LIMIT 5")
    fts_results = cursor.fetchall()
    print(f"FTS5搜索Bhr4m4结果数: {len(fts_results)}")
except Exception as e:
    print(f"FTS5搜索异常: {type(e).__name__}: {e}")

conn.close()
