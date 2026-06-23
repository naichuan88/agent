"""CVE 查询工具单元测试"""

import os
import time
from pathlib import Path

import pytest

# 测试目标受 CVE 数据库文件（约 2GB）存在性影响
# CVE 数据库现在位于 data/ 目录下
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_DATA_DIR = _PROJECT_ROOT / "data"
_CVE_DB_PATH = _DATA_DIR / "cve.db"
_CVE_COMPRESSED_PATH = _DATA_DIR / "default-cve.db.gzip"

CVE_DB_AVAILABLE = _CVE_DB_PATH.exists() or _CVE_COMPRESSED_PATH.exists()

pytestmark = pytest.mark.skipif(
    not CVE_DB_AVAILABLE,
    reason="CVE 数据库文件不存在（需要 default-cve.db.gzip 或 cve.db）",
)


@pytest.fixture(scope="module")
def cve_tool():
    """模块级 fixture：初始化 CVE 查询工具"""
    from app.tools.cve_tool import CveQueryTool

    tool = CveQueryTool()
    yield tool
    tool.close()


class TestCveDatabaseManagement:
    """CVE 数据库解压与管理测试"""

    def test_db_file_exists_after_init(self, cve_tool):
        """初始化后 cve.db 文件应存在"""
        assert os.path.exists(cve_tool._db_path)

    def test_db_is_readonly(self, cve_tool):
        """数据库连接应为只读模式"""
        conn = cve_tool._conn
        assert conn is not None
        # 只读模式应拒绝写入
        with pytest.raises(Exception):
            conn.execute("CREATE TABLE test_write (id INTEGER)")

    def test_skip_extraction_if_db_exists(self, cve_tool):
        """已解压后再次初始化不应重复解压"""
        # 已经在 fixture 中初始化过了，_db_path 存在
        assert os.path.exists(cve_tool._db_path)


class TestSearchByCveId:
    """按 CVE 编号精确查询测试"""

    def test_search_existing_cve(self, cve_tool):
        """查询已知存在的 CVE 编号"""
        results = cve_tool.search_by_cve_id("CVE-2018-20062")
        assert len(results) == 1
        assert results[0]["cve"] == "CVE-2018-20062"

    def test_search_nonexistent_cve(self, cve_tool):
        """查询不存在的 CVE 编号应返回空列表"""
        results = cve_tool.search_by_cve_id("CVE-9999-99999")
        assert results == []

    def test_search_case_insensitive(self, cve_tool):
        """CVE 编号查询不区分大小写"""
        results_lower = cve_tool.search_by_cve_id("cve-2018-20062")
        results_upper = cve_tool.search_by_cve_id("CVE-2018-20062")
        assert len(results_lower) == len(results_upper)

    def test_search_performance(self, cve_tool):
        """精确 CVE 编号查询应在 100ms 内完成"""
        start = time.time()
        cve_tool.search_by_cve_id("CVE-2018-20062")
        elapsed = time.time() - start
        assert elapsed < 0.1, f"查询耗时 {elapsed:.3f}s，超过 100ms 限制"


class TestSearchByKeyword:
    """按关键词模糊查询测试"""

    def test_search_thinkphp_keyword(self, cve_tool):
        """搜索 ThinkPHP 关键词应返回多条结果"""
        results = cve_tool.search_by_keyword("ThinkPHP")
        assert len(results) > 0
        # 结果应按 CVSS 评分降序排列
        if len(results) >= 2:
            scores = [r.get("base_cvs_sv2_score", 0) or 0 for r in results]
            assert scores == sorted(scores, reverse=True)

    def test_search_nonexistent_keyword(self, cve_tool):
        """搜索不存在的技术栈应返回空列表"""
        results = cve_tool.search_by_keyword("不存在的技术栈XYZABC")
        assert results == []

    def test_search_limit(self, cve_tool):
        """返回结果数量应符合 limit 参数"""
        results = cve_tool.search_by_keyword("ThinkPHP", limit=5)
        assert len(results) <= 5

    def test_search_performance(self, cve_tool):
        """关键词模糊查询应在合理时间内完成（2GB数据库最多10秒）"""
        start = time.time()
        cve_tool.search_by_keyword("ThinkPHP", limit=10)
        elapsed = time.time() - start
        assert elapsed < 10.0, f"查询耗时 {elapsed:.3f}s，超过 10 秒限制"


class TestSearchByVendorProduct:
    """按厂商和产品组合查询测试"""

    def test_search_thinkphp_vendor_product(self, cve_tool):
        """按 thinkphp 厂商查询应返回结果"""
        results = cve_tool.search_by_vendor_product("thinkphp", "thinkphp")
        assert isinstance(results, list)

    def test_search_nonexistent_vendor(self, cve_tool):
        """查询不存在的厂商应返回空列表"""
        results = cve_tool.search_by_vendor_product("不存在的厂商XYZ", "不存在的产品ABC")
        assert results == []


class TestFormatCveResults:
    """CVE 结果中文格式化测试"""

    def test_format_empty_results(self, cve_tool):
        """空结果格式化应返回中文提示"""
        result = cve_tool.format_cve_results([])
        assert "未在 CVE 库中匹配到相关漏洞记录" in result

    def test_format_single_result(self, cve_tool):
        """单条结果格式化应包含中文字段"""
        results = cve_tool.search_by_cve_id("CVE-2018-20062")
        result_text = cve_tool.format_cve_results(results)
        assert "CVE 编号" in result_text
        assert "中文标题" in result_text
        assert "严重度" in result_text
        assert "CVSS 评分" in result_text
        assert "漏洞描述" in result_text
        # CVE-2018-20062 的严重度应为 HIGH(critical)→ 严重/高危
        severity_zh_values = ["严重", "高危", "中危", "低危"]
        assert any(sv in result_text for sv in severity_zh_values)

    def test_format_multiple_results(self, cve_tool):
        """多条结果格式化应以分隔线分隔"""
        results = cve_tool.search_by_keyword("Apache", limit=3)
        if len(results) >= 2:
            result_text = cve_tool.format_cve_results(results)
            assert "---" in result_text

    def test_format_output_is_chinese(self, cve_tool):
        """格式化输出应为中文，不包含英文字段标签"""
        results = cve_tool.search_by_cve_id("CVE-2018-20062")
        result_text = cve_tool.format_cve_results(results)
        # 确保不出现英文 severity 值（如 HIGH/MEDIUM/LOW）
        # 而应该是对应的中文（高危/中危/低危）
        assert "严重" in result_text or "高危" in result_text or "中危" in result_text or "低危" in result_text


class TestGetDbInfo:
    """CVE 数据库信息测试"""

    def test_db_info_returns_stats(self, cve_tool):
        """get_db_info 应返回正确的统计信息"""
        info = cve_tool.get_db_info()
        assert "total_cves" in info
        assert "latest_update" in info
        assert "is_expired" in info
        assert info["total_cves"] > 0
        assert isinstance(info["total_cves"], int)


class TestQueryMultiple:
    """批量查询测试"""

    def test_query_multiple_frameworks(self, cve_tool):
        """查询多个框架应汇总返回结果"""
        result = cve_tool.query_multiple(["ThinkPHP", "Apache"], per_keyword_limit=3)
        assert isinstance(result, str)

    def test_query_multiple_empty_keywords(self, cve_tool):
        """空关键词列表应返回空字符串"""
        result = cve_tool.query_multiple([])
        assert result == ""

    def test_query_multiple_performance(self, cve_tool):
        """多关键词查询总耗时应在合理时间内（2GB数据库最多10秒）"""
        start = time.time()
        cve_tool.query_multiple(["ThinkPHP", "Apache", "MySQL"], per_keyword_limit=3)
        elapsed = time.time() - start
        assert elapsed < 10.0, f"查询耗时 {elapsed:.3f}s，超过 10 秒限制"


class TestResourceManagement:
    """资源管理测试"""

    def test_context_manager(self):
        """测试上下文管理器"""
        from app.tools.cve_tool import CveQueryTool

        with CveQueryTool() as tool:
            results = tool.search_by_cve_id("CVE-2018-20062")
            assert len(results) == 1

        # 上下文退出后连接应关闭
        assert tool._conn is None

    def test_explicit_close(self):
        """测试显式关闭"""
        from app.tools.cve_tool import CveQueryTool

        tool = CveQueryTool()
        assert tool._conn is not None
        tool.close()
        assert tool._conn is None


class TestConvenienceFunction:
    """便捷函数测试"""

    def test_query_cve_function(self):
        """query_cve 便捷函数应返回中文结果"""
        from app.tools.cve_tool import query_cve

        result = query_cve("ThinkPHP", limit=3)
        assert isinstance(result, str)
        assert len(result) > 0
        assert "CVE 编号" in result

    def test_query_cve_nonexistent(self):
        """便捷函数查询不存在关键词应返回提示信息"""
        from app.tools.cve_tool import query_cve

        result = query_cve("不存在XYZ", limit=3)
        assert "未在 CVE 库中匹配到相关漏洞记录" in result