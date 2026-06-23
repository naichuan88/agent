from unittest.mock import MagicMock, patch

from langchain_core.messages import AIMessage

from app.nodes.threat_modeling import FALLBACK_TEXT, threat_modeling_node


def _make_stream_chunks(text: str) -> list[MagicMock]:
    """构造 llm.stream() 返回的 chunk 列表，每个 chunk.content 为一个字符"""
    chunks = []
    for char in text:
        chunk = MagicMock()
        chunk.content = char
        chunks.append(chunk)
    return chunks


def _run_node(state: dict) -> dict:
    """运行生成器节点并返回最后一个 yield 的结果"""
    return list(threat_modeling_node(state))[-1]


class TestThreatModelingNode:
    """威胁建模节点测试"""

    @patch("app.nodes.threat_modeling.get_llm")
    def test_正常威胁建模分析(self, mock_get_llm):
        """
        Given: state 有 target_asset 和 final_response
        When: 调用 threat_modeling_node
        Then: 返回 threat_analysis 为 LLM 返回的 Markdown，messages 包含 AIMessage
        """
        expected = "### 目标概况\n测试目标\n### 威胁识别\nSQL注入"
        mock_get_llm.return_value.stream.return_value = iter(_make_stream_chunks(expected))

        state = {"target_asset": "example.edu.cn", "final_response": "## 敏感目录\n/admin", "recon_results": None}
        result = _run_node(state)

        assert result["threat_analysis"] == expected
        assert isinstance(result["messages"][0], AIMessage)
        assert result["messages"][0].content == expected

    @patch("app.nodes.threat_modeling.get_llm")
    def test_LLM调用失败返回占位文本(self, mock_get_llm):
        """
        Given: get_llm().stream 抛出异常
        When: 调用 threat_modeling_node
        Then: threat_analysis 为 FALLBACK_TEXT，不抛异常
        """
        mock_get_llm.return_value.stream.side_effect = RuntimeError("LLM服务不可用")

        state = {"target_asset": "example.edu.cn", "final_response": "侦察结果", "recon_results": None}
        result = _run_node(state)

        assert result["threat_analysis"].startswith(FALLBACK_TEXT)
        assert "LLM服务不可用" in result["threat_analysis"]

    @patch("app.nodes.threat_modeling.get_llm")
    def test_LLM返回空内容返回占位文本(self, mock_get_llm):
        """
        Given: LLM 返回空字符串
        When: 调用 threat_modeling_node
        Then: threat_analysis 为 FALLBACK_TEXT
        """
        mock_get_llm.return_value.stream.return_value = iter([])

        state = {"target_asset": "example.edu.cn", "final_response": "侦察结果", "recon_results": None}
        result = _run_node(state)

        assert result["threat_analysis"] == FALLBACK_TEXT

    @patch("app.nodes.threat_modeling.get_llm")
    def test_recon_results为空返回占位文本(self, mock_get_llm):
        """
        Given: final_response 为 None，recon_results 也为 None
        When: 调用 threat_modeling_node
        Then: threat_analysis 为 FALLBACK_TEXT，不调用 LLM
        """
        state = {"target_asset": "example.edu.cn", "final_response": None, "recon_results": None}
        result = _run_node(state)

        assert result["threat_analysis"] == FALLBACK_TEXT
        mock_get_llm.assert_not_called()

    @patch("app.nodes.threat_modeling.get_llm")
    def test_target_asset为空返回占位文本(self, mock_get_llm):
        """
        Given: target_asset 为 None
        When: 调用 threat_modeling_node
        Then: threat_analysis 为 FALLBACK_TEXT，不调用 LLM
        """
        state = {"target_asset": None, "final_response": "some text", "recon_results": None}
        result = _run_node(state)

        assert result["threat_analysis"] == FALLBACK_TEXT
        mock_get_llm.assert_not_called()

    @patch("app.nodes.threat_modeling.get_llm")
    def test_target_asset为空字符串返回占位文本(self, mock_get_llm):
        """
        Given: target_asset 为空字符串
        When: 调用 threat_modeling_node
        Then: threat_analysis 为 FALLBACK_TEXT
        """
        state = {"target_asset": "", "final_response": "侦察结果", "recon_results": None}
        result = _run_node(state)

        assert result["threat_analysis"] == FALLBACK_TEXT
        mock_get_llm.assert_not_called()

    @patch("app.nodes.threat_modeling.get_llm")
    def test_优先使用final_response作为侦察文本(self, mock_get_llm):
        """
        Given: final_response 有值，recon_results 也有值
        When: 调用 threat_modeling_node
        Then: 使用 final_response 的内容作为侦察汇总文本
        """
        mock_get_llm.return_value.stream.return_value = iter(_make_stream_chunks("威胁分析结果"))

        final_resp = "## 敏感目录\n/admin"
        recon = {"subdomains": ["a.example.edu.cn"], "ports": [80, 443]}
        state = {"target_asset": "example.edu.cn", "final_response": final_resp, "recon_results": recon}
        _run_node(state)

        stream_args = mock_get_llm.return_value.stream.call_args[0][0]
        prompt_text = stream_args[0].content
        assert final_resp in prompt_text

    @patch("app.nodes.threat_modeling.get_llm")
    def test_final_response为空时使用recon_results(self, mock_get_llm):
        """
        Given: final_response 为 None，recon_results 为 dict
        When: 调用 threat_modeling_node
        Then: 使用 str(recon_results) 作为侦察汇总文本
        """
        mock_get_llm.return_value.stream.return_value = iter(_make_stream_chunks("威胁分析结果"))

        recon = {"subdomains": ["a.example.edu.cn"], "ports": [80, 443]}
        state = {"target_asset": "example.edu.cn", "final_response": None, "recon_results": recon}
        _run_node(state)

        stream_args = mock_get_llm.return_value.stream.call_args[0][0]
        prompt_text = stream_args[0].content
        assert str(recon) in prompt_text

    @patch("app.nodes.threat_modeling.get_llm")
    def test_结果写入threat_analysis和messages(self, mock_get_llm):
        """
        Given: 正常 LLM 调用
        When: 调用 threat_modeling_node
        Then: threat_analysis 和 messages[0].content 都包含分析结果
        """
        expected = "### 威胁识别\nXSS、SQL注入"
        mock_get_llm.return_value.stream.return_value = iter(_make_stream_chunks(expected))

        state = {"target_asset": "example.edu.cn", "final_response": "侦察数据", "recon_results": None}
        result = _run_node(state)

        assert result["threat_analysis"] == expected
        assert isinstance(result["messages"][0], AIMessage)
        assert result["messages"][0].content == expected

    @patch("app.nodes.threat_modeling.get_llm")
    def test_生成器节点多次yield部分结果(self, mock_get_llm):
        """
        Given: LLM 流式输出较长文本
        When: 调用 threat_modeling_node
        Then: 生成器 yield 多次部分结果，最后一次为完整内容
        """
        long_text = "A" * 500
        mock_get_llm.return_value.stream.return_value = iter(_make_stream_chunks(long_text))

        state = {"target_asset": "example.edu.cn", "final_response": "侦察数据", "recon_results": None, "session_id": "test"}
        results = list(threat_modeling_node(state))

        assert len(results) >= 2
        assert results[-1]["threat_analysis"] == long_text
        for r in results:
            assert "threat_analysis" in r
            assert "messages" in r
