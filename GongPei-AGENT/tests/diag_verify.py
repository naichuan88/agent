"""验证FTS5回填和检索"""
from app.memory.episodic import EpisodicMemory
from app.memory.manager import MemoryManager

epi = EpisodicMemory(db_path="memory.db")
conn = epi._conn
fts_count = conn.execute("SELECT COUNT(*) FROM memory_fts").fetchone()[0]
main_count = conn.execute("SELECT COUNT(*) FROM episodic_memories").fetchone()[0]
print(f"主表记忆数: {main_count}, FTS5索引数: {fts_count}")

results = epi.search_by_fulltext("Bhr4m4", top_k=5)
print(f"FTS5搜索Bhr4m4结果数: {len(results)}")
for r in results:
    c = r.get("content", "")[:60]
    print(f"  content={c}")

epi.close()

mm = MemoryManager(db_path="memory.db")
results = mm.auto_retrieve(query="你好，你知道我叫什么吗？", top_k=5)
print(f"多路召回结果数: {len(results)}")
for r in results:
    c = r.get("content", "")[:60]
    s = r.get("final_score", "N/A")
    print(f"  content={c}, score={s}")
mm.close()
