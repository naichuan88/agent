"""诊断FTS5搜索详细结果"""
from app.memory.episodic import EpisodicMemory

epi = EpisodicMemory(db_path="memory.db")

# 测试FTS5搜索
query = "你好，你知道我叫什么吗？"
results = epi.search_by_fulltext(query, top_k=20)
print(f"FTS5搜索 '{query}' 结果数: {len(results)}")
for i, r in enumerate(results):
    c = r.get("content", "")[:50].replace("\n", " ")
    rank = r.get("fts_rank", "N/A")
    imp = r.get("importance", "?")
    print(f"  {i+1}. rank={rank:.6f}, imp={imp}, content={c}")

# 直接搜索包含"我叫"的记忆
print()
results2 = epi.search_by_fulltext("我叫", top_k=10)
print(f"FTS5搜索 '我叫' 结果数: {len(results2)}")
for i, r in enumerate(results2):
    c = r.get("content", "")[:50].replace("\n", " ")
    rank = r.get("fts_rank", "N/A")
    print(f"  {i+1}. rank={rank:.6f}, content={c}")

epi.close()
