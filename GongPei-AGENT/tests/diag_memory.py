"""诊断脚本：测试记忆存储和检索完整流程"""
import os
import sys
import tempfile

os.environ["MEMORY_ENABLED"] = "true"

from app.memory.manager import MemoryManager

with tempfile.TemporaryDirectory() as tmpdir:
    db_path = os.path.join(tmpdir, "test.db")
    mm = MemoryManager(db_path=db_path)

    # 模拟第一轮对话
    mm.auto_store(memory_type="user_input", content="你好，我叫Bhr4m4", session_id="session_001")
    mm.auto_store(memory_type="system_output", content="你好Bhr4m4！很高兴认识你！有什么我可以帮助你的吗？", session_id="session_001")

    count = mm.get_memory_count()
    print(f"存储的记忆总数: {count}")

    all_memories = mm.search_memories(limit=10)
    for i, m in enumerate(all_memories):
        t = m.get("type", "?")
        c = m.get("content", "")[:60]
        print(f"  记忆{i+1}: type={t}, content={c}")

    print()
    print("=== 检索测试 ===")

    # 测试1: FTS5全文搜索
    epi = mm._episodic
    try:
        fts_results = epi.search_by_fulltext("你好，你知道我叫什么吗？", top_k=5)
        print(f"FTS5搜索结果数: {len(fts_results)}")
        for r in fts_results:
            c = r.get("content", "")[:60]
            rank = r.get("fts_rank", "N/A")
            print(f"  FTS: content={c}, fts_rank={rank}")
    except Exception as e:
        print(f"FTS5搜索异常: {type(e).__name__}: {e}")

    # 测试2: 时间召回
    retriever = mm._retriever
    try:
        time_results = retriever.time_recall(days=7, limit=5)
        print(f"时间召回结果数: {len(time_results)}")
        for r in time_results:
            c = r.get("content", "")[:60]
            print(f"  TIME: content={c}")
    except Exception as e:
        print(f"时间召回异常: {type(e).__name__}: {e}")

    # 测试3: 完整多路召回
    try:
        results = mm.auto_retrieve(query="你好，你知道我叫什么吗？", top_k=5)
        print(f"多路召回结果数: {len(results)}")
        for r in results:
            c = r.get("content", "")[:60]
            score = r.get("final_score", "N/A")
            print(f"  RECALL: content={c}, final_score={score}")
    except Exception as e:
        print(f"多路召回异常: {type(e).__name__}: {e}")

    mm.close()
