"""诊断脚本：搜索Bhr4m4相关记忆"""
import sqlite3

conn = sqlite3.connect("memory.db")
conn.row_factory = sqlite3.Row

# 直接在主表搜索
cursor = conn.execute("SELECT id, type, content, timestamp FROM episodic_memories WHERE content LIKE '%Bhr4m4%'")
results = cursor.fetchall()
print(f"主表搜索Bhr4m4结果数: {len(results)}")
for r in results:
    print(f"  id={r['id']}, type={r['type']}, content={r['content'][:80]}")

# 检查未索引的记忆
cursor = conn.execute("""
    SELECT e.id, e.content 
    FROM episodic_memories e 
    LEFT JOIN memory_fts f ON e.id = f.memory_id 
    WHERE f.memory_id IS NULL
""")
unindexed = cursor.fetchall()
print(f"\n未索引的记忆数: {len(unindexed)}")
if unindexed:
    for r in unindexed[:5]:
        print(f"  id={r['id']}, content={r['content'][:60]}")

conn.close()
