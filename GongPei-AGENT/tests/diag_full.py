"""诊断完整多路召回结果"""
from app.memory.manager import MemoryManager

mm = MemoryManager(db_path="memory.db")
results = mm.auto_retrieve(query="你好，你知道我叫什么吗？", top_k=20)
print(f"多路召回结果数: {len(results)}")
for i, r in enumerate(results):
    c = r.get("content", "")[:50].replace("\n", " ")
    s = r.get("final_score", "N/A")
    t = r.get("type", "?")
    imp = r.get("importance", "?")
    print(f"  {i+1}. score={s:.4f}, type={t}, imp={imp}, content={c}")

# 搜索包含Bhr4m4的结果
print("\n=== 包含Bhr4m4的记忆 ===")
for i, r in enumerate(results):
    if "Bhr4m4" in r.get("content", "") or "bhr4m4" in r.get("content", "").lower():
        c = r.get("content", "")[:60].replace("\n", " ")
        s = r.get("final_score", "N/A")
        print(f"  位置{i+1}. score={s:.4f}, content={c}")

mm.close()
