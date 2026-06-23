"""
报告格式转换工具模块

将 Markdown 报告内容转换为 HTML、PDF、Word 等格式并保存为文件
"""

import os
import re
from datetime import datetime

import markdown
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


def _set_run_east_asian_font(style_or_run, font_name: str = "Microsoft YaHei") -> None:
    """安全设置段落样式的东亚字体（处理 rPr/rFonts 可能为 None 的情况）"""
    rPr = style_or_run.element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    if rFonts is not None:
        rFonts.set(qn("w:eastAsia"), font_name)


_REPORT_CSS = """
<style>
body {
    font-family: "Microsoft YaHei", "PingFang SC", "Helvetica Neue", Arial, sans-serif;
    line-height: 1.8;
    max-width: 900px;
    margin: 0 auto;
    padding: 40px 60px;
    color: #333;
    font-size: 14px;
}
h1 {
    color: #c0392b;
    border-bottom: 3px solid #c0392b;
    padding-bottom: 10px;
    font-size: 24px;
}
h2 {
    color: #2c3e50;
    border-bottom: 2px solid #3498db;
    padding-bottom: 8px;
    margin-top: 30px;
    font-size: 20px;
}
h3 {
    color: #34495e;
    margin-top: 24px;
    font-size: 17px;
}
h4, h5, h6 {
    color: #555;
    font-size: 15px;
}
table {
    border-collapse: collapse;
    width: 100%;
    margin: 16px 0;
}
th {
    background-color: #2c3e50;
    color: white;
    padding: 10px 14px;
    text-align: left;
    font-weight: 600;
}
td {
    border: 1px solid #ddd;
    padding: 8px 14px;
}
tr:nth-child(even) {
    background-color: #f9f9f9;
}
tr:hover {
    background-color: #f0f0f0;
}
code {
    background-color: #f4f4f4;
    padding: 2px 6px;
    border-radius: 3px;
    font-family: Consolas, "Courier New", monospace;
    font-size: 13px;
    color: #c0392b;
}
pre {
    background-color: #f8f9fa;
    color: #2c3e50;
    padding: 16px 20px;
    border: 1px solid #e1e4e8;
    border-radius: 6px;
    overflow-x: auto;
    line-height: 1.6;
    font-size: 13px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.06);
}
pre code {
    background-color: transparent;
    color: inherit;
    padding: 0;
    font-size: inherit;
}
blockquote {
    border-left: 4px solid #e74c3c;
    margin: 16px 0;
    padding: 10px 20px;
    background-color: #fdf2f2;
    color: #555;
}
ul, ol {
    padding-left: 24px;
}
li {
    margin-bottom: 4px;
}
hr {
    border: none;
    border-top: 2px solid #eee;
    margin: 30px 0;
}
</style>
"""


def markdown_to_html(md_text: str) -> str:
    """
    将 Markdown 转换为带专业 CSS 样式的完整 HTML 文档

    参数:
        md_text: Markdown 文本

    返回:
        完整的 HTML 文档字符串
    """
    extensions = ["tables", "fenced_code", "codehilite", "toc"]
    extension_configs = {
        "codehilite": {"css_class": "highlight", "guess_lang": False},
    }
    html_body = markdown.markdown(
        md_text,
        extensions=extensions,
        extension_configs=extension_configs,
    )

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>渗透测试报告</title>
    {_REPORT_CSS}
</head>
<body>
{html_body}
</body>
</html>"""


def markdown_to_pdf(md_text: str) -> bytes:
    """
    将 Markdown 转换为 PDF 二进制内容

    参数:
        md_text: Markdown 文本

    返回:
        PDF 文件的二进制内容

    异常:
        RuntimeError: 当 weasyprint 转换失败时抛出
    """
    try:
        from weasyprint import HTML

        html_content = markdown_to_html(md_text)
        pdf_bytes = HTML(string=html_content).write_pdf()
        return pdf_bytes
    except ImportError as e:
        raise RuntimeError(
            "weasyprint 未安装或缺少系统依赖（需要 Cairo/Pango/GLib 等库）。"
            "Windows 请安装 GTK3: https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer"
            f"\n  详情: {e}"
        ) from e
    except Exception as e:
        raise RuntimeError(f"PDF 生成失败: {e}") from e


def _parse_md_blocks(md_text: str) -> list[dict]:
    """
    解析 Markdown 文本为结构化块列表

    识别标题、代码块、表格、列表和普通段落

    参数:
        md_text: Markdown 文本

    返回:
        结构化块列表，每块包含 type 和 content 字段
    """
    blocks: list[dict] = []
    lines = md_text.split("\n")
    i = 0

    while i < len(lines):
        line = lines[i]

        if line.startswith("```"):
            code_lines: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                code_lines.append(lines[i])
                i += 1
            blocks.append({"type": "code", "content": "\n".join(code_lines)})
            i += 1
            continue

        heading_match = re.match(r"^(#{1,6})\s+(.+)$", line)
        if heading_match:
            level = len(heading_match.group(1))
            text = heading_match.group(2).strip()
            blocks.append({"type": "heading", "level": level, "content": text})
            i += 1
            continue

        if line.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s\-:|]+\|$", lines[i + 1]):
            table_lines: list[str] = []
            while i < len(lines) and lines[i].startswith("|"):
                table_lines.append(lines[i])
                i += 1
            rows = []
            for tl in table_lines:
                cells = [c.strip() for c in tl.strip("|").split("|")]
                if not re.match(r"^[\s\-:]+$", cells[0]):
                    rows.append(cells)
            if rows:
                blocks.append({"type": "table", "rows": rows})
            continue

        if re.match(r"^[-*+]\s+", line):
            items: list[str] = []
            while i < len(lines) and re.match(r"^[-*+]\s+", lines[i]):
                items.append(re.sub(r"^[-*+]\s+", "", lines[i]))
                i += 1
            blocks.append({"type": "unordered_list", "items": items})
            continue

        if re.match(r"^\d+\.\s+", line):
            ol_items: list[str] = []
            while i < len(lines) and re.match(r"^\d+\.\s+", lines[i]):
                ol_items.append(re.sub(r"^\d+\.\s+", "", lines[i]))
                i += 1
            blocks.append({"type": "ordered_list", "items": ol_items})
            continue

        if line.strip():
            blocks.append({"type": "paragraph", "content": line.strip()})
        i += 1

    return blocks


def markdown_to_docx(md_text: str) -> Document:
    """
    将 Markdown 转换为 Word 文档

    解析 Markdown 的标题、段落、代码块、表格、列表，
    生成格式化的 python-docx Document 对象。

    参数:
        md_text: Markdown 文本

    返回:
        python-docx Document 对象
    """
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Microsoft YaHei"
    _set_run_east_asian_font(style, "Microsoft YaHei")

    blocks = _parse_md_blocks(md_text)

    for block in blocks:
        btype = block["type"]

        if btype == "heading":
            level = block["level"]
            heading = doc.add_heading(level=min(level, 6))
            heading.text = block["content"]
            for run in heading.runs:
                _set_run_east_asian_font(run)

        elif btype == "code":
            for code_line in block["content"].split("\n"):
                p = doc.add_paragraph()
                run = p.add_run(code_line)
                run.font.name = "Consolas"
                shd = OxmlElement("w:shd")
                shd.set(qn("w:fill"), "F4F4F4")
                shd.set(qn("w:val"), "clear")
                p.paragraph_format.element.get_or_add_pPr().append(shd)

        elif btype == "table":
            rows = block["rows"]
            if not rows:
                continue
            ncols = max(len(r) for r in rows)
            table = doc.add_table(rows=len(rows), cols=ncols, style="Table Grid")
            for ri, row in enumerate(rows):
                for ci, cell_text in enumerate(row):
                    if ci < ncols:
                        cell = table.cell(ri, ci)
                        cell.text = cell_text
                        for p in cell.paragraphs:
                            for run in p.runs:
                                _set_run_east_asian_font(run)
                        if ri == 0:
                            for p in cell.paragraphs:
                                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                                for run in p.runs:
                                    run.bold = True

        elif btype == "unordered_list":
            for item in block["items"]:
                p = doc.add_paragraph(style="List Bullet")
                p.text = item

        elif btype == "ordered_list":
            for item in block["items"]:
                p = doc.add_paragraph(style="List Number")
                p.text = item

        elif btype == "paragraph":
            p = doc.add_paragraph(block["content"])
            for run in p.runs:
                _set_run_east_asian_font(run)

    return doc


def _sanitize_filename(name: str) -> str:
    """将目标资产名称安全化为文件名组成部分"""
    return re.sub(r"[^a-zA-Z0-9_\-]", "_", name)


def _is_complete_html(text: str) -> bool:
    """判断文本是否为完整的 HTML 文档（包含 <!DOCTYPE 或 <html 标签）"""
    stripped = text.strip().lower()
    return stripped.startswith("<!doctype") or stripped.startswith("<html")


def save_report(
    content: str,
    target_asset: str,
    fmt: str = "md",
    output_dir: str = "reports",
) -> tuple[str, str]:
    """
    保存报告到指定格式的文件

    参数:
        content: 报告内容（Markdown 或 HTML）
        target_asset: 目标资产名称，用于生成文件名
        fmt: 报告格式（md/html/pdf/docx）
        output_dir: 输出目录

    返回:
        (文件绝对路径, 格式提示信息) 元组
        格式提示信息在回退时说明原因，正常时为空字符串
    """
    if not content or not content.strip():
        raise ValueError("报告内容为空，无法保存")

    fmt_hint = ""
    valid_formats = {"md", "html", "pdf", "docx"}

    if not fmt or not fmt.strip():
        fmt = "md"
    elif fmt not in valid_formats:
        fmt_hint = f"不支持的格式 '{fmt}'，已回退为 Markdown 格式"
        fmt = "md"

    os.makedirs(output_dir, exist_ok=True)

    safe_name = _sanitize_filename(target_asset)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    ext_map = {"md": "md", "html": "html", "pdf": "pdf", "docx": "docx"}
    ext = ext_map[fmt]
    filename = f"pentest_report_{safe_name}_{timestamp}.{ext}"
    filepath = os.path.join(output_dir, filename)

    if fmt == "md":
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
    elif fmt == "html":
        if _is_complete_html(content):
            html_content = content
        else:
            html_content = markdown_to_html(content)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(html_content)
    elif fmt == "pdf":
        pdf_bytes = markdown_to_pdf(content)
        with open(filepath, "wb") as f:
            f.write(pdf_bytes)
    elif fmt == "docx":
        doc = markdown_to_docx(content)
        doc.save(filepath)

    return (os.path.abspath(filepath), fmt_hint)
