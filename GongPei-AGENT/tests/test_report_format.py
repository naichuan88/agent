"""
报告格式转换工具测试模块

测试 markdown_to_html / markdown_to_pdf / markdown_to_docx / save_report / _parse_md_blocks
"""

import os
import tempfile
from unittest.mock import MagicMock, patch

import pytest

from app.tools.report_format import (
    _is_complete_html,
    _parse_md_blocks,
    markdown_to_docx,
    markdown_to_html,
    markdown_to_pdf,
    save_report,
)


class TestMarkdownToHtml:

    def test_转换结果包含HTML结构(self):
        result = markdown_to_html("# 测试")
        assert "<!DOCTYPE html>" in result
        assert "<html" in result
        assert "<body>" in result

    def test_转换结果包含CSS样式(self):
        result = markdown_to_html("# 测试")
        assert "<style>" in result

    def test_转换结果包含Markdown内容(self):
        result = markdown_to_html("# 标题一\n## 标题二\n段落内容")
        assert "<h1" in result
        assert "<h2" in result
        assert "<p>" in result

    def test_表格转换(self):
        md = "| 名称 | 值 |\n| --- | --- |\n| a | 1 |"
        result = markdown_to_html(md)
        assert "<table>" in result


class TestMarkdownToPdf:

    def test_pdf转换成功(self):
        mock_html_instance = MagicMock()
        mock_html_instance.write_pdf.return_value = b"%PDF-1.4 fake"
        mock_html_cls = MagicMock(return_value=mock_html_instance)
        mock_weasyprint = MagicMock()
        mock_weasyprint.HTML = mock_html_cls

        with patch.dict("sys.modules", {"weasyprint": mock_weasyprint}):
            result = markdown_to_pdf("# 测试")
            assert isinstance(result, bytes)
            mock_html_cls.assert_called_once()

    def test_weasyprint不可用时抛出RuntimeError(self):
        with patch.dict("sys.modules", {"weasyprint": None}):
            with pytest.raises(RuntimeError, match="weasyprint"):
                markdown_to_pdf("# 测试")


class TestMarkdownToDocx:

    def test_docx生成成功(self):
        doc = markdown_to_docx("# 测试标题\n段落内容")
        assert type(doc).__name__ == "Document"

    def test_标题解析(self):
        doc = markdown_to_docx("# 一级标题\n## 二级标题")
        headings = [p for p in doc.paragraphs if p.style.name.startswith("Heading")]
        assert len(headings) >= 2

    def test_代码块解析(self):
        md = "```python\nprint('hello')\n```"
        doc = markdown_to_docx(md)
        all_text = "\n".join(p.text for p in doc.paragraphs)
        assert "print('hello')" in all_text


class TestIsCompleteHtml:

    def test_doctype开头识别为完整HTML(self):
        assert _is_complete_html("<!DOCTYPE html><html><body></body></html>") is True

    def test_html标签开头识别为完整HTML(self):
        assert _is_complete_html("<html lang='zh'><body></body></html>") is True

    def test_大小写不敏感(self):
        assert _is_complete_html("<!doctype html>") is True
        assert _is_complete_html("<HTML>") is True

    def test_前导空白不影响判断(self):
        assert _is_complete_html("  \n<!DOCTYPE html>") is True

    def test_Markdown内容不是完整HTML(self):
        assert _is_complete_html("# 标题\n段落内容") is False

    def test_HTML片段不是完整HTML(self):
        assert _is_complete_html("<div>内容</div>") is False

    def test_空字符串不是完整HTML(self):
        assert _is_complete_html("") is False


class TestSaveReport:

    def test_md格式保存(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath, hint = save_report(
                "# 报告", "target", fmt="md", output_dir=tmpdir
            )
            assert os.path.exists(filepath)
            assert filepath.endswith(".md")
            with open(filepath, encoding="utf-8") as f:
                assert f.read() == "# 报告"

    @patch("app.tools.report_format.markdown_to_html", return_value="<html></html>")
    def test_html格式保存(self, _mock):
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath, hint = save_report(
                "# 报告", "target", fmt="html", output_dir=tmpdir
            )
            assert os.path.exists(filepath)
            assert filepath.endswith(".html")

    def test_html格式_完整HTML直接保存不经过转换(self):
        complete_html = "<!DOCTYPE html><html><head><title>测试</title></head><body><h1>报告</h1></body></html>"
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath, hint = save_report(
                complete_html, "target", fmt="html", output_dir=tmpdir
            )
            with open(filepath, encoding="utf-8") as f:
                saved = f.read()
            assert saved == complete_html
            assert "&lt;" not in saved

    def test_html格式_Markdown内容仍走转换(self):
        md_content = "# 标题\n段落内容"
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath, hint = save_report(
                md_content, "target", fmt="html", output_dir=tmpdir
            )
            with open(filepath, encoding="utf-8") as f:
                saved = f.read()
            assert "<!DOCTYPE html>" in saved
            assert "<h1" in saved

    @patch("app.tools.report_format.markdown_to_pdf", return_value=b"%PDF-1.4")
    def test_pdf格式保存(self, _mock):
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath, hint = save_report(
                "# 报告", "target", fmt="pdf", output_dir=tmpdir
            )
            assert os.path.exists(filepath)
            assert filepath.endswith(".pdf")

    @patch("app.tools.report_format.markdown_to_docx")
    def test_docx格式保存(self, mock_to_docx):
        mock_doc = MagicMock()
        mock_to_docx.return_value = mock_doc
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath, hint = save_report(
                "# 报告", "target", fmt="docx", output_dir=tmpdir
            )
            assert os.path.exists(filepath) or mock_doc.save.called
            assert filepath.endswith(".docx")

    def test_默认格式为md(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath, hint = save_report(
                "# 报告", "target", fmt=None, output_dir=tmpdir
            )
            assert filepath.endswith(".md")

    def test_不支持的格式回退为md(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath, hint = save_report(
                "# 报告", "target", fmt="txt", output_dir=tmpdir
            )
            assert filepath.endswith(".md")
            assert hint != ""

    def test_空内容抛出ValueError(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            with pytest.raises(ValueError):
                save_report("", "target", fmt="md", output_dir=tmpdir)

    def test_文件名包含安全化的目标资产(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath, _ = save_report(
                "# 报告", "http://example.com", fmt="md", output_dir=tmpdir
            )
            basename = os.path.basename(filepath)
            assert "http___example_com" in basename

    def test_目录不存在时自动创建(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            sub_dir = os.path.join(tmpdir, "nested", "dir")
            filepath, _ = save_report(
                "# 报告", "target", fmt="md", output_dir=sub_dir
            )
            assert os.path.isdir(sub_dir)
            assert os.path.exists(filepath)


class TestParseMdBlocks:

    def test_解析标题(self):
        md = "# 一级\n## 二级\n### 三级\n#### 四级\n##### 五级\n###### 六级"
        blocks = _parse_md_blocks(md)
        heading_blocks = [b for b in blocks if b["type"] == "heading"]
        assert len(heading_blocks) == 6
        for i, b in enumerate(heading_blocks):
            assert b["level"] == i + 1

    def test_解析代码块(self):
        md = "```python\nprint('hi')\nprint('bye')\n```"
        blocks = _parse_md_blocks(md)
        code_blocks = [b for b in blocks if b["type"] == "code"]
        assert len(code_blocks) == 1
        assert "print('hi')" in code_blocks[0]["content"]
        assert "print('bye')" in code_blocks[0]["content"]

    def test_解析表格(self):
        md = "| 名称 | 值 |\n| --- | --- |\n| a | 1 |\n| b | 2 |"
        blocks = _parse_md_blocks(md)
        table_blocks = [b for b in blocks if b["type"] == "table"]
        assert len(table_blocks) == 1
        assert len(table_blocks[0]["rows"]) == 3

    def test_解析列表(self):
        md = "- 项目A\n- 项目B\n\n1. 步骤一\n2. 步骤二"
        blocks = _parse_md_blocks(md)
        ul = [b for b in blocks if b["type"] == "unordered_list"]
        ol = [b for b in blocks if b["type"] == "ordered_list"]
        assert len(ul) == 1
        assert ul[0]["items"] == ["项目A", "项目B"]
        assert len(ol) == 1
        assert ol[0]["items"] == ["步骤一", "步骤二"]
