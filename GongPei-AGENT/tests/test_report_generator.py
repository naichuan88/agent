"""
渗透测试报告生成节点测试模块

测试 report_generator_node 的核心功能（生成器模式）
"""

from unittest.mock import MagicMock, patch

from langchain_core.messages import AIMessage

from app.nodes.report_generator import (
    REPORT_SYSTEM_PROMPT_TEMPLATE,
    _get_output_format_requirement,
    _get_llm_output_format,
    get_format_choices,
    report_generator_node,
)


def _make_stream_chunks(text: str) -> list[MagicMock]:
    """构造 llm.stream() 返回的 chunk 列表"""
    chunks = []
    for char in text:
        chunk = MagicMock()
        chunk.content = char
        chunks.append(chunk)
    return chunks


def _base_state(**overrides) -> dict:
    """构造基础测试状态"""
    state = {
        "messages": [],
        "intent": "security",
        "target_asset": "example.edu.cn",
        "session_id": "test-session",
        "authorized": True,
        "recon_plan": None,
        "selected_tools": None,
        "scan_config": None,
        "directory_scan_result": None,
        "final_response": None,
        "deep_scan_needed": False,
        "deep_scan_results": None,
        "recon_results": {"subdomains": ["a.example.edu.cn"]},
        "scan_params": None,
        "tool_logs": None,
        "threat_analysis": "### 威胁识别\nSQL注入风险",
        "exploit_summary": "【渗透测试验证总结】发现SQL注入漏洞",
        "report_format": "md",
        "report_content": None,
        "report_path": None,
    }
    state.update(overrides)
    return state


_MOCK_SAVE_RETURN = ("/tmp/reports/pentest_report_example_edu_cn_20260519_120000.md", "")


def _run_node(state: dict) -> dict:
    """运行生成器节点并返回最后一个 yield 的结果"""
    return list(report_generator_node(state))[-1]


def _consume_node(state: dict) -> None:
    """消费生成器节点的所有 yield（用于验证副作用）"""
    list(report_generator_node(state))


class TestReportGeneratorNode:
    """渗透测试报告生成节点测试"""

    @patch("app.nodes.report_generator.save_report")
    @patch("app.nodes.report_generator.get_llm")
    def test_正常生成报告(self, mock_get_llm, mock_save_report):
        """
        Given: state 有 exploit_summary、target_asset、report_format="md"
        When: 调用 report_generator_node
        Then: 返回 report_content 为 LLM 生成的 Markdown，report_path 为文件路径
        """
        expected_report = "# 渗透测试报告\n## 执行摘要\n发现SQL注入漏洞"
        mock_get_llm.return_value.stream.return_value = iter(_make_stream_chunks(expected_report))
        mock_save_report.return_value = _MOCK_SAVE_RETURN

        state = _base_state()
        result = _run_node(state)

        assert result["report_content"] == expected_report
        assert result["report_path"] == _MOCK_SAVE_RETURN[0]
        assert "报告已生成" in result["final_response"]
        assert isinstance(result["messages"][0], AIMessage)

    @patch("app.nodes.report_generator.get_llm")
    def test_exploit_summary为空返回错误(self, mock_get_llm):
        """
        Given: exploit_summary 为 None
        When: 调用 report_generator_node
        Then: 返回错误提示，report_content 和 report_path 为 None，不调用 LLM
        """
        state = _base_state(exploit_summary=None, final_response=None)
        result = _run_node(state)

        assert result["report_content"] is None
        assert result["report_path"] is None
        assert "渗透测试验证结果为空" in result["final_response"]
        mock_get_llm.assert_not_called()

    @patch("app.nodes.report_generator.get_llm")
    def test_exploit_summary为空白字符返回错误(self, mock_get_llm):
        """
        Given: exploit_summary 为纯空白字符串
        When: 调用 report_generator_node
        Then: 返回错误提示，不调用 LLM
        """
        state = _base_state(exploit_summary="   \n\t  ", final_response=None)
        result = _run_node(state)

        assert result["report_content"] is None
        assert result["report_path"] is None
        assert "渗透测试验证结果为空" in result["final_response"]
        mock_get_llm.assert_not_called()

    @patch("app.nodes.report_generator.get_llm")
    def test_exploit_summary为空且final_response包含异常信息(self, mock_get_llm):
        """
        Given: exploit_summary 为 None，final_response 包含异常信息
        When: 调用 report_generator_node
        Then: 返回错误提示"无法生成报告：渗透测试验证结果为空"
        Note: 超时场景现在会保留 exploit_summary，不会触发此分支
        """
        state = _base_state(
            exploit_summary=None,
            final_response="渗透测试执行异常: INVALID_CHAT_HISTORY",
        )
        result = _run_node(state)

        assert result["report_content"] is None
        assert result["report_path"] is None
        assert "无法生成报告：渗透测试验证结果为空" in result["final_response"]
        mock_get_llm.assert_not_called()

    @patch("app.nodes.report_generator.get_llm")
    def test_target_asset为空返回错误(self, mock_get_llm):
        """
        Given: target_asset 为 None
        When: 调用 report_generator_node
        Then: 返回错误提示，report_content 和 report_path 为 None，不调用 LLM
        """
        state = _base_state(target_asset=None)
        result = _run_node(state)

        assert result["report_content"] is None
        assert result["report_path"] is None
        assert "目标资产为空" in result["final_response"]
        mock_get_llm.assert_not_called()

    @patch("app.nodes.report_generator.get_llm")
    def test_target_asset为空白字符返回错误(self, mock_get_llm):
        """
        Given: target_asset 为纯空白字符串
        When: 调用 report_generator_node
        Then: 返回错误提示，不调用 LLM
        """
        state = _base_state(target_asset="   ")
        result = _run_node(state)

        assert result["report_content"] is None
        assert result["report_path"] is None
        assert "目标资产为空" in result["final_response"]
        mock_get_llm.assert_not_called()

    @patch("app.nodes.report_generator.get_llm")
    def test_LLM调用异常返回错误(self, mock_get_llm):
        """
        Given: get_llm().stream 抛出异常
        When: 调用 report_generator_node
        Then: 返回错误提示，report_content 和 report_path 为 None
        """
        mock_get_llm.return_value.stream.side_effect = RuntimeError("LLM服务不可用")

        state = _base_state()
        result = _run_node(state)

        assert result["report_content"] is None
        assert result["report_path"] is None
        assert "报告生成异常" in result["final_response"]

    @patch("app.nodes.report_generator.get_llm")
    def test_LLM返回空内容返回错误(self, mock_get_llm):
        """
        Given: LLM 返回空字符串
        When: 调用 report_generator_node
        Then: 返回错误提示，report_content 和 report_path 为 None
        """
        mock_get_llm.return_value.stream.return_value = iter([])

        state = _base_state()
        result = _run_node(state)

        assert result["report_content"] is None
        assert result["report_path"] is None
        assert "LLM 返回内容为空" in result["final_response"]

    @patch("app.nodes.report_generator.save_report")
    @patch("app.nodes.report_generator.get_llm")
    def test_recon_results为空时使用默认文本(self, mock_get_llm, mock_save_report):
        """
        Given: recon_results 为 None
        When: 调用 report_generator_node
        Then: 提示词中包含"无侦察结果数据"
        """
        mock_get_llm.return_value.stream.return_value = iter(_make_stream_chunks("报告内容"))
        mock_save_report.return_value = _MOCK_SAVE_RETURN

        state = _base_state(recon_results=None)
        _consume_node(state)

        stream_args = mock_get_llm.return_value.stream.call_args[0][0]
        user_msg = stream_args[1].content
        assert "无侦察结果数据" in user_msg

    @patch("app.nodes.report_generator.save_report")
    @patch("app.nodes.report_generator.get_llm")
    def test_threat_analysis为空时使用默认文本(self, mock_get_llm, mock_save_report):
        """
        Given: threat_analysis 为 None
        When: 调用 report_generator_node
        Then: 提示词中包含"无威胁建模分析数据"
        """
        mock_get_llm.return_value.stream.return_value = iter(_make_stream_chunks("报告内容"))
        mock_save_report.return_value = _MOCK_SAVE_RETURN

        state = _base_state(threat_analysis=None)
        _consume_node(state)

        stream_args = mock_get_llm.return_value.stream.call_args[0][0]
        user_msg = stream_args[1].content
        assert "无威胁建模分析数据" in user_msg

    @patch("app.nodes.report_generator.save_report")
    @patch("app.nodes.report_generator.get_llm")
    def test_提示词包含系统提示和用户消息(self, mock_get_llm, mock_save_report):
        """
        Given: 正常状态
        When: 调用 report_generator_node
        Then: LLM 接收两条 HumanMessage（系统提示 + 用户消息），系统提示包含格式要求
        """
        mock_get_llm.return_value.stream.return_value = iter(_make_stream_chunks("报告"))
        mock_save_report.return_value = _MOCK_SAVE_RETURN

        state = _base_state()
        _consume_node(state)

        stream_args = mock_get_llm.return_value.stream.call_args[0][0]
        assert len(stream_args) == 2
        assert "专业渗透测试报告撰写专家" in stream_args[0].content
        assert "Markdown" in stream_args[0].content  # 格式要求已嵌入
        assert "example.edu.cn" in stream_args[1].content

    @patch("app.nodes.report_generator.save_report")
    @patch("app.nodes.report_generator.get_llm")
    def test_生成html报告时LLM收到html格式要求(self, mock_get_llm, mock_save_report):
        """
        Given: report_format 为 html
        When: 调用 report_generator_node
        Then: LLM 系统提示中包含 HTML 格式要求
        """
        mock_get_llm.return_value.stream.return_value = iter(_make_stream_chunks("<html></html>"))
        mock_save_report.return_value = _MOCK_SAVE_RETURN

        state = _base_state(report_format="html")
        _consume_node(state)

        stream_args = mock_get_llm.return_value.stream.call_args[0][0]
        assert "<h1>" in stream_args[0].content  # HTML 格式要求
        assert "<table>" in stream_args[0].content

    @patch("app.nodes.report_generator.save_report")
    @patch("app.nodes.report_generator.get_llm")
    def test_生成pdf报告时LLM收到html格式要求(self, mock_get_llm, mock_save_report):
        """
        Given: report_format 为 pdf
        When: 调用 report_generator_node
        Then: LLM 系统提示中包含 HTML 格式要求（PDF需要先转HTML）
        """
        mock_get_llm.return_value.stream.return_value = iter(_make_stream_chunks("<html></html>"))
        mock_save_report.return_value = _MOCK_SAVE_RETURN

        state = _base_state(report_format="pdf")
        _consume_node(state)

        stream_args = mock_get_llm.return_value.stream.call_args[0][0]
        assert "HTML" in stream_args[0].content  # PDF 基于 HTML 生成

    @patch("app.nodes.report_generator.save_report")
    @patch("app.nodes.report_generator.get_llm")
    def test_save_report传入正确参数(self, mock_get_llm, mock_save_report):
        """
        Given: 正常状态，report_format 为 html
        When: 调用 report_generator_node
        Then: save_report 被调用时 fmt 参数为 html
        """
        mock_get_llm.return_value.stream.return_value = iter(_make_stream_chunks("报告内容"))
        mock_save_report.return_value = _MOCK_SAVE_RETURN

        state = _base_state(report_format="html")
        _consume_node(state)

        mock_save_report.assert_called_once_with(
            content="报告内容",
            target_asset="example.edu.cn",
            fmt="html",
        )

    @patch("app.nodes.report_generator.save_report")
    @patch("app.nodes.report_generator.get_llm")
    def test_report_format为空时默认md格式(self, mock_get_llm, mock_save_report):
        """
        Given: report_format 为 None
        When: 调用 report_generator_node
        Then: 默认使用 md 格式生成报告
        """
        mock_get_llm.return_value.stream.return_value = iter(_make_stream_chunks("报告内容"))
        mock_save_report.return_value = _MOCK_SAVE_RETURN

        state = _base_state(report_format=None)
        _consume_node(state)

        mock_save_report.assert_called_once_with(
            content="报告内容",
            target_asset="example.edu.cn",
            fmt="md",
        )

    @patch("app.nodes.report_generator.save_report")
    @patch("app.nodes.report_generator.get_llm")
    def test_report_format为pdf时正确传递(self, mock_get_llm, mock_save_report):
        """
        Given: report_format 为 pdf
        When: 调用 report_generator_node
        Then: save_report 被调用时 fmt 参数为 pdf
        """
        mock_get_llm.return_value.stream.return_value = iter(_make_stream_chunks("报告内容"))
        mock_save_report.return_value = _MOCK_SAVE_RETURN

        state = _base_state(report_format="pdf")
        _consume_node(state)

        mock_save_report.assert_called_once_with(
            content="报告内容",
            target_asset="example.edu.cn",
            fmt="pdf",
        )

    @patch("app.nodes.report_generator.save_report")
    @patch("app.nodes.report_generator.get_llm")
    def test_messages包含AIMessage(self, mock_get_llm, mock_save_report):
        """
        Given: 正常状态
        When: 调用 report_generator_node
        Then: messages 列表中新增一条 AIMessage
        """
        mock_get_llm.return_value.stream.return_value = iter(_make_stream_chunks("报告内容"))
        mock_save_report.return_value = _MOCK_SAVE_RETURN

        state = _base_state()
        result = _run_node(state)

        assert len(result["messages"]) == 1
        assert isinstance(result["messages"][0], AIMessage)
        assert "报告已生成" in result["messages"][0].content

    @patch("app.nodes.report_generator.get_llm")
    def test_错误时messages包含错误提示(self, mock_get_llm):
        """
        Given: exploit_summary 为空
        When: 调用 report_generator_node
        Then: messages 中包含错误提示的 AIMessage
        """
        state = _base_state(exploit_summary=None)
        result = _run_node(state)

        assert len(result["messages"]) == 1
        assert isinstance(result["messages"][0], AIMessage)
        assert "渗透测试验证结果为空" in result["messages"][0].content

    @patch("app.nodes.report_generator.save_report")
    @patch("app.nodes.report_generator.get_llm")
    def test_生成器节点多次yield部分结果(self, mock_get_llm, mock_save_report):
        """
        Given: LLM 流式输出较长文本
        When: 调用 report_generator_node
        Then: 生成器 yield 多次部分结果，最后一次为完整内容
        """
        long_text = "# 报告\n" + "A" * 500
        mock_get_llm.return_value.stream.return_value = iter(_make_stream_chunks(long_text))
        mock_save_report.return_value = _MOCK_SAVE_RETURN

        state = _base_state()
        results = list(report_generator_node(state))

        assert len(results) >= 2
        assert results[-1]["report_content"] == long_text
        assert results[-1]["report_path"] is not None


class TestFormatChoices:
    """测试格式选项映射"""

    def test_格式选项映射完整(self):
        """
        Given: get_format_choices 返回值
        When: 检查映射内容
        Then: 包含 1-4 四个选项，分别对应 md/html/pdf/docx
        """
        choices = get_format_choices()
        assert choices == {"1": "md", "2": "html", "3": "pdf", "4": "docx"}

    @patch("app.nodes.report_generator.save_report")
    @patch("app.nodes.report_generator.get_llm")
    def test_state中格式为html时正确传递(self, mock_get_llm, mock_save_report):
        """
        Given: report_format 为 html
        When: 调用 report_generator_node
        Then: save_report 被调用时 fmt 参数为 html
        """
        mock_get_llm.return_value.stream.return_value = iter(_make_stream_chunks("报告内容"))
        mock_save_report.return_value = _MOCK_SAVE_RETURN

        state = _base_state(report_format="html")
        _consume_node(state)

        mock_save_report.assert_called_once_with(
            content="报告内容",
            target_asset="example.edu.cn",
            fmt="html",
        )

    @patch("app.nodes.report_generator.save_report")
    @patch("app.nodes.report_generator.get_llm")
    def test_state中格式为docx时正确传递(self, mock_get_llm, mock_save_report):
        """
        Given: report_format 为 docx
        When: 调用 report_generator_node
        Then: save_report 被调用时 fmt 参数为 docx
        """
        mock_get_llm.return_value.stream.return_value = iter(_make_stream_chunks("报告内容"))
        mock_save_report.return_value = _MOCK_SAVE_RETURN

        state = _base_state(report_format="docx")
        _consume_node(state)

        mock_save_report.assert_called_once_with(
            content="报告内容",
            target_asset="example.edu.cn",
            fmt="docx",
        )


class TestReportSystemPrompt:
    """测试报告生成提示词内容"""

    def test_提示词包含报告结构要求(self):
        """
        Given: REPORT_SYSTEM_PROMPT_TEMPLATE 常量
        When: 检查内容
        Then: 包含 OWASP/PTES/NIST 标准引用和完整章节结构
        """
        assert "OWASP" in REPORT_SYSTEM_PROMPT_TEMPLATE
        assert "PTES" in REPORT_SYSTEM_PROMPT_TEMPLATE
        assert "NIST" in REPORT_SYSTEM_PROMPT_TEMPLATE
        assert "封面信息" in REPORT_SYSTEM_PROMPT_TEMPLATE
        assert "执行摘要" in REPORT_SYSTEM_PROMPT_TEMPLATE
        assert "测试范围" in REPORT_SYSTEM_PROMPT_TEMPLATE
        assert "测试方法" in REPORT_SYSTEM_PROMPT_TEMPLATE
        assert "漏洞详情" in REPORT_SYSTEM_PROMPT_TEMPLATE
        assert "风险评估" in REPORT_SYSTEM_PROMPT_TEMPLATE
        assert "修复建议" in REPORT_SYSTEM_PROMPT_TEMPLATE
        assert "附录" in REPORT_SYSTEM_PROMPT_TEMPLATE

    def test_提示词包含修复建议约束(self):
        """
        Given: REPORT_SYSTEM_PROMPT_TEMPLATE 常量
        When: 检查内容
        Then: 包含修复建议约束（定位漏洞位置、伪代码标注、验证方法）
        """
        assert "精确定位漏洞位置" in REPORT_SYSTEM_PROMPT_TEMPLATE
        assert "【伪代码示例】" in REPORT_SYSTEM_PROMPT_TEMPLATE
        assert "验证修复的方法" in REPORT_SYSTEM_PROMPT_TEMPLATE

    def test_提示词包含数据引用约束(self):
        """
        Given: REPORT_SYSTEM_PROMPT_TEMPLATE 常量
        When: 检查内容
        Then: 包含数据引用约束（禁止编造漏洞）
        """
        assert "禁止编造" in REPORT_SYSTEM_PROMPT_TEMPLATE
        assert "禁止推测未验证" in REPORT_SYSTEM_PROMPT_TEMPLATE

    def test_提示词包含格式要求占位符(self):
        """
        Given: REPORT_SYSTEM_PROMPT_TEMPLATE 常量
        When: 检查内容
        Then: 包含 {output_format_requirement} 占位符
        """
        assert "{output_format_requirement}" in REPORT_SYSTEM_PROMPT_TEMPLATE


class TestFormatRequirementFunctions:
    """测试格式要求相关辅助函数"""

    def test_get_output_format_requirement_md(self):
        """
        Given: 目标格式为 md
        When: 调用 _get_output_format_requirement
        Then: 返回 Markdown 格式要求
        """
        result = _get_output_format_requirement("md")
        assert "Markdown" in result
        assert "#、##、###" in result

    def test_get_output_format_requirement_html(self):
        """
        Given: 目标格式为 html
        When: 调用 _get_output_format_requirement
        Then: 返回 HTML 格式要求
        """
        result = _get_output_format_requirement("html")
        assert "HTML" in result
        assert "<h1>" in result
        assert "<table>" in result

    def test_get_output_format_requirement_pdf(self):
        """
        Given: 目标格式为 pdf
        When: 调用 _get_output_format_requirement
        Then: 返回 PDF 格式要求（基于 HTML）
        """
        result = _get_output_format_requirement("pdf")
        assert "HTML" in result
        assert "<h1>" in result

    def test_get_output_format_requirement_docx(self):
        """
        Given: 目标格式为 docx
        When: 调用 _get_output_format_requirement
        Then: 返回 Markdown 格式要求
        """
        result = _get_output_format_requirement("docx")
        assert "Markdown" in result

    def test_get_output_format_requirement_default(self):
        """
        Given: 目标格式为未知格式
        When: 调用 _get_output_format_requirement
        Then: 返回默认 Markdown 格式要求
        """
        result = _get_output_format_requirement("unknown")
        assert "Markdown" in result

    def test_get_llm_output_format_md(self):
        """
        Given: 目标格式为 md
        When: 调用 _get_llm_output_format
        Then: 返回 md
        """
        assert _get_llm_output_format("md") == "md"

    def test_get_llm_output_format_html(self):
        """
        Given: 目标格式为 html
        When: 调用 _get_llm_output_format
        Then: 返回 html
        """
        assert _get_llm_output_format("html") == "html"

    def test_get_llm_output_format_pdf(self):
        """
        Given: 目标格式为 pdf
        When: 调用 _get_llm_output_format
        Then: 返回 html（PDF 需要先生成 HTML）
        """
        assert _get_llm_output_format("pdf") == "html"

    def test_get_llm_output_format_docx(self):
        """
        Given: 目标格式为 docx
        When: 调用 _get_llm_output_format
        Then: 返回 md（DOCX 需要先生成 Markdown）
        """
        assert _get_llm_output_format("docx") == "md"
