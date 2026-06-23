"""
CVE 查询工具 - 基于本地 CVE 数据库的高效漏洞检索

用于威胁建模阶段，根据侦察识别的技术栈关键词自动查询 CVE 数据库，
为 LLM 威胁分析提供权威漏洞参考数据。

使用方法:
    from app.tools.cve_tool import CveQueryTool, query_cve

    # 方式1: 使用类（可复用实例）
    tool = CveQueryTool()
    results = tool.search_by_keyword("ThinkPHP")
    print(tool.format_cve_results(results))

    # 方式2: 便捷函数
    result_text = query_cve("ThinkPHP")

    # 按 CVE 编号精确查询
    record = tool.search_by_cve_id("CVE-2018-20062")

    # 查看数据库信息
    info = tool.get_db_info()

数据库文件:
    压缩包: data/default-cve.db.gzip（约 2GB）
    解压后: data/cve.db（约 2GB，含 35 万条 CVE 记录）
    表结构: cves（CVE 记录）、products_tables（产品映射）、cwes（弱点分类）

注意事项:
    - 首次使用会自动解压约 2GB 的数据库文件
    - 数据库以只读模式打开，不会修改原始数据
    - 查询独立于记忆模块的 memory.db，互不影响
    - 仅用于授权范围内的威胁建模分析

命令行测试:
    python app/tools/cve_tool.py ThinkPHP
    python app/tools/cve_tool.py CVE-2018-20062
"""

import gzip
import logging
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import sqlite3

logger = logging.getLogger(__name__)

# 严重度中英文映射，确保输出始终是中文
SEVERITY_ZH_MAP = {
    "critical": "严重",
    "high": "高危",
    "medium": "中危",
    "low": "低危",
    "none": "无",
}

# CVE 数据库文件名
CVE_COMPRESSED_FILENAME = "default-cve.db.gzip"
CVE_DB_FILENAME = "cve.db"


def _resolve_project_root() -> Path:
    """解析项目根目录（app/tools/ 的上两级）"""
    return Path(__file__).resolve().parent.parent.parent


def _get_data_dir() -> Path:
    """获取 data 目录路径，不存在则创建"""
    data_dir = _resolve_project_root() / "data"
    data_dir.mkdir(exist_ok=True)
    return data_dir


def _get_cve_db_path() -> Path:
    """获取 CVE 数据库文件路径（data/ 目录下）"""
    return _get_data_dir() / CVE_DB_FILENAME


def _get_compressed_path() -> Path:
    """获取 CVE 数据库压缩包路径（data/ 目录下）"""
    return _get_data_dir() / CVE_COMPRESSED_FILENAME


class CveQueryTool:
    """
    CVE 查询工具

    封装 CVE 数据库的加载、查询和结果格式化功能。
    数据库以只读模式打开，与记忆模块的 memory.db 完全隔离。
    """

    def __init__(self, db_path: Optional[str] = None) -> None:
        """
        初始化 CVE 查询工具

        参数:
            db_path: CVE 数据库文件路径，默认使用项目根目录的 cve.db
        """
        if db_path:
            self._db_path = db_path
        else:
            self._db_path = str(_get_cve_db_path())

        self._conn: Optional[sqlite3.Connection] = None
        self._ensure_db_extracted()
        self._connect()

    @property
    def _db(self) -> sqlite3.Connection:
        """获取数据库连接（确保已初始化）"""
        assert self._conn is not None, "数据库连接未初始化"
        return self._conn

    def _ensure_db_extracted(self) -> None:
        """确保 CVE 数据库文件已解压"""
        cve_db = Path(self._db_path)

        if cve_db.exists():
            return

        compressed_path = _get_compressed_path()
        if not compressed_path.exists():
            raise FileNotFoundError(
                f"CVE 数据库文件未找到。已检查以下路径：\n"
                f"  压缩包: {compressed_path}\n"
                f"  数据库: {cve_db}\n"
                f"请确保 {CVE_COMPRESSED_FILENAME} 文件位于 data/ 目录下。"
            )

        logger.info("正在解压 CVE 数据库（约 2GB），请耐心等待...")
        start = time.time()
        with gzip.open(compressed_path, "rb") as f_in:
            with open(cve_db, "wb") as f_out:
                f_out.write(f_in.read())
        elapsed = time.time() - start
        logger.info("CVE 数据库解压完成，耗时 %.1f 秒", elapsed)

    def _connect(self) -> None:
        """建立只读 SQLite 连接"""
        import sqlite3

        # URI 模式 + 只读，避免意外修改 CVE 库
        uri = f"file:{self._db_path}?mode=ro"
        self._conn = sqlite3.connect(uri, uri=True)
        self._conn.row_factory = sqlite3.Row
        # 限制缓存大小，避免 CVE 库占用过多内存
        self._conn.execute("PRAGMA cache_size = -64000")
        self._conn.execute("PRAGMA temp_store = MEMORY")

    def search_by_cve_id(self, cve_id: str) -> list[dict]:
        """
        按 CVE 编号精确查询

        参数:
            cve_id: CVE 编号，如 "CVE-2018-20062"

        返回:
            CVE 记录列表（通常 0 或 1 条）
        """
        cursor = self._db.execute(
            "SELECT * FROM cves WHERE cve = ? AND deleted_at IS NULL",
            (cve_id.upper(),),
        )
        return [dict(row) for row in cursor.fetchall()]

    def search_by_keyword(self, keyword: str, limit: int = 20) -> list[dict]:
        """
        按关键词模糊查询

        在中文标题（title_zh）和中文描述（description_main_zh）中搜索关键词。
        结果按 CVSS 评分降序排列。

        参数:
            keyword: 搜索关键词，如 "ThinkPHP"、"远程命令执行"
            limit: 最大返回条数，默认 20

        返回:
            CVE 记录列表
        """
        like_pattern = f"%{keyword}%"
        cursor = self._db.execute(
            """
            SELECT * FROM cves
            WHERE deleted_at IS NULL
              AND (title_zh LIKE ? OR description_main_zh LIKE ?
                   OR cve LIKE ? OR vendor LIKE ? OR product LIKE ?)
            ORDER BY base_cvs_sv2_score DESC
            LIMIT ?
            """,
            (like_pattern, like_pattern, like_pattern, like_pattern, like_pattern, limit),
        )
        return [dict(row) for row in cursor.fetchall()]

    def search_by_vendor_product(
        self, vendor: str, product: str, limit: int = 20
    ) -> list[dict]:
        """
        按厂商和产品组合查询

        参数:
            vendor: 厂商名称，如 "thinkphp"
            product: 产品名称，如 "thinkphp"
            limit: 最大返回条数，默认 20

        返回:
            CVE 记录列表
        """
        cursor = self._db.execute(
            """
            SELECT * FROM cves
            WHERE deleted_at IS NULL
              AND vendor LIKE ? AND product LIKE ?
            ORDER BY base_cvs_sv2_score DESC
            LIMIT ?
            """,
            (f"%{vendor}%", f"%{product}%", limit),
        )
        return [dict(row) for row in cursor.fetchall()]

    def query_multiple(self, keywords: list[str], per_keyword_limit: int = 10) -> str:
        """
        批量查询多个技术栈关键词，汇总格式化为中文 Markdown

        参数:
            keywords: 技术栈关键词列表，如 ["ThinkPHP", "Apache", "MySQL"]
            per_keyword_limit: 每个关键词的最大返回条数，默认 10

        返回:
            汇总的中文 Markdown 格式文本，无匹配时返回 None
        """
        all_sections: list[str] = []
        seen_cves: set[str] = set()

        for keyword in keywords:
            results = self.search_by_keyword(keyword, limit=per_keyword_limit)
            if not results:
                continue

            # 去重：同一个 CVE 可能在多个关键词的查询中出现
            unique_results = []
            for r in results:
                cve_id = r.get("cve", "")
                if cve_id not in seen_cves:
                    seen_cves.add(cve_id)
                    unique_results.append(r)

            if not unique_results:
                continue

            section = f"### 技术栈: {keyword}（匹配 {len(unique_results)} 条 CVE）\n\n"
            section += self._format_rows(unique_results)
            all_sections.append(section)

        if not all_sections:
            return ""

        return "\n".join(all_sections)

    def format_cve_results(self, results: list[dict]) -> str:
        """
        将 CVE 查询结果格式化为中文 Markdown

        参数:
            results: CVE 记录列表

        返回:
            中文 Markdown 格式文本
        """
        if not results:
            return "未在 CVE 库中匹配到相关漏洞记录"

        return self._format_rows(results)

    def _format_rows(self, results: list[dict]) -> str:
        """内部格式化方法：将多条 CVE 记录转为中文 Markdown"""
        lines: list[str] = []

        for i, record in enumerate(results):
            if i > 0:
                lines.append("\n---\n")

            cve_id = record.get("cve", "未知")
            title = record.get("title_zh") or record.get("description_main_zh") or "暂无中文描述"
            severity_en = (record.get("severity") or "").lower()
            severity_zh = SEVERITY_ZH_MAP.get(severity_en, severity_en or "未知")
            score = record.get("base_cvs_sv2_score")
            score_str = f"{score:.1f}" if score is not None else "暂无评分"
            description = record.get("description_main_zh") or record.get("description_main") or "暂无描述"
            vendor = record.get("vendor", "未知")
            product = record.get("product", "未知")
            solution = record.get("solution") or "暂无修复建议"
            cwe = record.get("cwe") or "未分类"

            lines.append(f"#### {cve_id}")
            lines.append("")
            lines.append(f"- **CVE 编号**：{cve_id}")
            lines.append(f"- **中文标题**：{title}")
            lines.append(f"- **严重度**：{severity_zh}")
            lines.append(f"- **CVSS 评分**：{score_str}")
            lines.append(f"- **漏洞类型**：{cwe}")
            lines.append(f"- **影响厂商**：{vendor}")
            lines.append(f"- **影响产品**：{product}")
            lines.append(f"- **漏洞描述**：{description[:500]}")
            lines.append(f"- **修复建议**：{solution}")

        return "\n".join(lines)

    def get_db_info(self) -> dict:
        """
        获取 CVE 数据库的基本信息

        返回:
            字典，包含记录总数、最新更新时间等
        """
        count_row = self._db.execute(
            "SELECT COUNT(*) as cnt FROM cves WHERE deleted_at IS NULL"
        ).fetchone()
        total_cves = count_row["cnt"] if count_row else 0

        update_row = self._db.execute(
            "SELECT MAX(updated_at) as latest FROM cves WHERE deleted_at IS NULL"
        ).fetchone()
        latest_update = update_row["latest"] if update_row else None

        # 检查数据是否过期（超过 6 个月）
        is_expired = False
        if latest_update:
            try:
                latest_dt = datetime.fromisoformat(latest_update)
                now = datetime.now(timezone.utc) if latest_dt.tzinfo else datetime.now()
                if latest_dt.tzinfo:
                    now = datetime.now(timezone.utc)
                delta_days = (now - latest_dt).days
                is_expired = delta_days > 180
            except (ValueError, TypeError):
                pass

        if is_expired:
            print("建议更新 CVE 数据库，当前数据可能已过时")

        return {
            "total_cves": total_cves,
            "latest_update": latest_update,
            "is_expired": is_expired,
        }

    def close(self) -> None:
        """关闭数据库连接"""
        if self._conn:
            self._conn.close()
            self._conn = None

    def __enter__(self) -> "CveQueryTool":
        """上下文管理器入口"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """上下文管理器出口"""
        self.close()

    def __del__(self) -> None:
        """析构函数"""
        self.close()


def query_cve(keyword: str, limit: int = 20) -> str:
    """
    便捷函数：按关键词查询 CVE 并返回中文格式化结果

    参数:
        keyword: 搜索关键词
        limit: 最大返回条数

    返回:
        中文 Markdown 格式的查询结果
    """
    with CveQueryTool() as tool:
        results = tool.search_by_keyword(keyword, limit=limit)
        return tool.format_cve_results(results)


if __name__ == "__main__":
    import sys

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    if len(sys.argv) < 2:
        print("用法: python app/tools/cve_tool.py <关键词或CVE编号> [返回条数]")
        print("示例: python app/tools/cve_tool.py ThinkPHP")
        print("示例: python app/tools/cve_tool.py CVE-2018-20062")
        print("示例: python app/tools/cve_tool.py ThinkPHP 5")
        sys.exit(1)

    query = sys.argv[1]
    result_limit = int(sys.argv[2]) if len(sys.argv) > 2 else 20

    with CveQueryTool() as tool:
        # 检查是否为 CVE 编号格式
        if query.upper().startswith("CVE-"):
            results = tool.search_by_cve_id(query)
        else:
            results = tool.search_by_keyword(query, limit=result_limit)

        output = tool.format_cve_results(results)
        print(output)

        print()
        info = tool.get_db_info()
        print("--- 数据库信息 ---")
        print(f"记录总数: {info['total_cves']}")
        print(f"最新更新: {info['latest_update'] or '未知'}")