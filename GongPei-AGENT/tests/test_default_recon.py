"""
默认基础侦察节点测试模块

测试 default_recon_node 的资产类型路由、工具调用和异常处理
"""

from unittest.mock import MagicMock, patch

from app.nodes.models import DirectoryScanOutput
from app.nodes.state import WorkflowState


def _run_node(state):
    """消费生成器节点，返回最后一个 yield（即实际结果）"""
    from app.nodes.recon_nodes.default_recon import default_recon_node
    last = None
    for item in default_recon_node(state):
        last = item
    return last


DOMAIN_RECON_KEYS = [
    "cdn_check", "dns", "port_scan", "whois_lookup", "subdomain_enum",
    "http_probe", "web_fetch", "directory_scan", "vuln_scan",
]

IP_RECON_KEYS = ["cdn_check", "ip_info", "port_scan", "http_probe", "vuln_scan"]


def _make_state(target_asset=None) -> WorkflowState:
    return {
        "messages": [],
        "intent": "security",
        "target_asset": target_asset,
        "session_id": "test-session",
        "authorized": True,
        "recon_plan": None,
        "selected_tools": None,
        "scan_config": None,
        "directory_scan_result": None,
        "final_response": None,
        "deep_scan_needed": False,
        "deep_scan_results": None,
        "recon_results": None,
        "scan_params": None,
    }


MOCK_SCAN_OUTPUT: DirectoryScanOutput = {
    "success": True,
    "error": None,
    "results": [],
    "scan_time": 1.0,
    "total_found": 0,
}

MOCK_SUCCESS_RESULT = {"success": True, "count": 0}
MOCK_FAIL_RESULT = {"success": False, "error": "模拟失败"}
MOCK_DNS_RESULT = {"success": True, "records": {"A": ["1.2.3.4"]}, "domain": "example.com"}


def _patch_all_tools():
    """批量 mock 所有工具封装类，返回 mock 字典"""
    patches = {}
    tool_classes = {
        "CdncheckWrapper": MOCK_SUCCESS_RESULT,
        "DnsTool": MOCK_SUCCESS_RESULT,
        "WhoisTool": None,
        "SubfinderWrapper": MOCK_SUCCESS_RESULT,
        "HttpxWrapper": MOCK_SUCCESS_RESULT,
        "WebFetcher": None,
        "DirsearchWrapper": None,
        "NucleiWrapper": MOCK_SUCCESS_RESULT,
        "ShodanTool": MOCK_SUCCESS_RESULT,
        "NaabuWrapper": MOCK_SUCCESS_RESULT,
    }

    for cls_name, default_ret in tool_classes.items():
        mock_cls = patch(f"app.nodes.recon_nodes.default_recon.{cls_name}")
        patches[cls_name] = mock_cls

    return patches


def _setup_domain_mocks():
    """设置域名资产测试所需的所有 mock"""
    mocks = {}

    with patch("app.nodes.recon_nodes.default_recon.CdncheckWrapper") as mock_cls:
        mock_inst = MagicMock()
        mock_inst.check.return_value = MOCK_SUCCESS_RESULT
        mock_cls.return_value = mock_inst
        mocks["CdncheckWrapper"] = mock_cls

    with patch("app.nodes.recon_nodes.default_recon.DnsTool") as mock_cls:
        mock_inst = MagicMock()
        mock_inst.query.return_value = MOCK_SUCCESS_RESULT
        mock_cls.return_value = mock_inst
        mocks["DnsTool"] = mock_cls

    with patch("app.nodes.recon_nodes.default_recon.WhoisTool") as mock_cls:
        mock_inst = MagicMock()
        mock_result = MagicMock()
        mock_result.to_dict.return_value = {"success": True, "domain": "example.com"}
        mock_inst.query.return_value = mock_result
        mock_cls.return_value = mock_inst
        mocks["WhoisTool"] = mock_cls

    with patch("app.nodes.recon_nodes.default_recon.SubfinderWrapper") as mock_cls:
        mock_inst = MagicMock()
        mock_inst.scan.return_value = MOCK_SUCCESS_RESULT
        mock_cls.return_value = mock_inst
        mocks["SubfinderWrapper"] = mock_cls

    with patch("app.nodes.recon_nodes.default_recon.HttpxWrapper") as mock_cls:
        mock_inst = MagicMock()
        mock_inst.scan.return_value = MOCK_SUCCESS_RESULT
        mock_cls.return_value = mock_inst
        mocks["HttpxWrapper"] = mock_cls

    with patch("app.nodes.recon_nodes.default_recon.WebFetcher") as mock_cls:
        mock_inst = MagicMock()
        mock_result = MagicMock()
        mock_result.to_dict.return_value = {"success": True, "url": "https://example.com"}
        mock_inst.fetch.return_value = mock_result
        mock_cls.return_value = mock_inst
        mocks["WebFetcher"] = mock_cls

    with patch("app.nodes.recon_nodes.default_recon.DirsearchWrapper") as mock_cls:
        mock_inst = MagicMock()
        mock_inst.scan.return_value = MOCK_SCAN_OUTPUT
        mock_cls.return_value = mock_inst
        mocks["DirsearchWrapper"] = mock_cls

    with patch("app.nodes.recon_nodes.default_recon.NucleiWrapper") as mock_cls:
        mock_inst = MagicMock()
        mock_inst.scan.return_value = MOCK_SUCCESS_RESULT
        mock_cls.return_value = mock_inst
        mocks["NucleiWrapper"] = mock_cls

    return mocks


class TestDefaultReconDomainAsset:
    """测试域名资产基础侦察"""

    def test_domain_asset_contains_all_nine_recon_keys(self):
        """
        Given: 目标资产为域名
        When: 执行 default_recon_node
        Then: recon_results 应包含全部9个key
        """
        from app.nodes.recon_nodes.default_recon import default_recon_node

        with patch("app.nodes.recon_nodes.default_recon.CdncheckWrapper") as m1, \
             patch("app.nodes.recon_nodes.default_recon.DnsTool") as m2, \
             patch("app.nodes.recon_nodes.default_recon.WhoisTool") as m3, \
             patch("app.nodes.recon_nodes.default_recon.SubfinderWrapper") as m4, \
             patch("app.nodes.recon_nodes.default_recon.HttpxWrapper") as m5, \
             patch("app.nodes.recon_nodes.default_recon.WebFetcher") as m6, \
             patch("app.nodes.recon_nodes.default_recon.DirsearchWrapper") as m7, \
             patch("app.nodes.recon_nodes.default_recon.NucleiWrapper") as m8, \
             patch("app.nodes.recon_nodes.default_recon.NaabuWrapper") as m9:

            m1.return_value.check.return_value = MOCK_SUCCESS_RESULT
            m2.return_value.query.return_value = MOCK_DNS_RESULT
            whois_result = MagicMock()
            whois_result.to_dict.return_value = {"success": True}
            m3.return_value.query.return_value = whois_result
            m4.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m5.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            fetch_result = MagicMock()
            fetch_result.to_dict.return_value = {"success": True}
            m6.return_value.fetch.return_value = fetch_result
            m7.return_value.scan.return_value = MOCK_SCAN_OUTPUT
            m8.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m9.return_value.scan.return_value = MOCK_SUCCESS_RESULT

            result = _run_node(_make_state("example.com"))

            for key in DOMAIN_RECON_KEYS:
                assert key in result["recon_results"], f"缺少 key: {key}"

    def test_domain_asset_returns_tool_logs(self):
        """
        Given: 目标资产为域名
        When: 执行 default_recon_node
        Then: tool_logs 应包含9条记录
        """
        from app.nodes.recon_nodes.default_recon import default_recon_node

        with patch("app.nodes.recon_nodes.default_recon.CdncheckWrapper") as m1, \
             patch("app.nodes.recon_nodes.default_recon.DnsTool") as m2, \
             patch("app.nodes.recon_nodes.default_recon.WhoisTool") as m3, \
             patch("app.nodes.recon_nodes.default_recon.SubfinderWrapper") as m4, \
             patch("app.nodes.recon_nodes.default_recon.HttpxWrapper") as m5, \
             patch("app.nodes.recon_nodes.default_recon.WebFetcher") as m6, \
             patch("app.nodes.recon_nodes.default_recon.DirsearchWrapper") as m7, \
             patch("app.nodes.recon_nodes.default_recon.NucleiWrapper") as m8, \
             patch("app.nodes.recon_nodes.default_recon.NaabuWrapper") as m9:

            m1.return_value.check.return_value = MOCK_SUCCESS_RESULT
            m2.return_value.query.return_value = MOCK_DNS_RESULT
            whois_result = MagicMock()
            whois_result.to_dict.return_value = {"success": True}
            m3.return_value.query.return_value = whois_result
            m4.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m5.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            fetch_result = MagicMock()
            fetch_result.to_dict.return_value = {"success": True}
            m6.return_value.fetch.return_value = fetch_result
            m7.return_value.scan.return_value = MOCK_SCAN_OUTPUT
            m8.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m9.return_value.scan.return_value = MOCK_SUCCESS_RESULT

            result = _run_node(_make_state("example.com"))

            assert len(result["tool_logs"]) == 9
            for log in result["tool_logs"]:
                assert "tool_name" in log
                assert "target" in log
                assert "duration" in log

    def test_domain_asset_directory_scan_result(self):
        """
        Given: 目标资产为域名
        When: 执行 default_recon_node
        Then: directory_scan_result 应与 recon_results["directory_scan"] 一致
        """
        from app.nodes.recon_nodes.default_recon import default_recon_node

        with patch("app.nodes.recon_nodes.default_recon.CdncheckWrapper") as m1, \
             patch("app.nodes.recon_nodes.default_recon.DnsTool") as m2, \
             patch("app.nodes.recon_nodes.default_recon.WhoisTool") as m3, \
             patch("app.nodes.recon_nodes.default_recon.SubfinderWrapper") as m4, \
             patch("app.nodes.recon_nodes.default_recon.HttpxWrapper") as m5, \
             patch("app.nodes.recon_nodes.default_recon.WebFetcher") as m6, \
             patch("app.nodes.recon_nodes.default_recon.DirsearchWrapper") as m7, \
             patch("app.nodes.recon_nodes.default_recon.NucleiWrapper") as m8, \
             patch("app.nodes.recon_nodes.default_recon.NaabuWrapper") as m9:

            m1.return_value.check.return_value = MOCK_SUCCESS_RESULT
            m2.return_value.query.return_value = MOCK_DNS_RESULT
            whois_result = MagicMock()
            whois_result.to_dict.return_value = {"success": True}
            m3.return_value.query.return_value = whois_result
            m4.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m5.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            fetch_result = MagicMock()
            fetch_result.to_dict.return_value = {"success": True}
            m6.return_value.fetch.return_value = fetch_result
            m7.return_value.scan.return_value = MOCK_SCAN_OUTPUT
            m8.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m9.return_value.scan.return_value = MOCK_SUCCESS_RESULT

            result = _run_node(_make_state("example.com"))

            assert result["directory_scan_result"] is not None
            assert result["directory_scan_result"]["success"] is True
            assert result["directory_scan_result"] == result["recon_results"]["directory_scan"]

    def test_domain_scan_uses_quick_mode_and_depth_one(self):
        """
        Given: 目标资产为域名
        When: 执行 default_recon_node
        Then: 目录扫描应使用 scan_mode="quick" 和 max_depth=1
        """
        from app.nodes.recon_nodes.default_recon import default_recon_node

        with patch("app.nodes.recon_nodes.default_recon.CdncheckWrapper") as m1, \
             patch("app.nodes.recon_nodes.default_recon.DnsTool") as m2, \
             patch("app.nodes.recon_nodes.default_recon.WhoisTool") as m3, \
             patch("app.nodes.recon_nodes.default_recon.SubfinderWrapper") as m4, \
             patch("app.nodes.recon_nodes.default_recon.HttpxWrapper") as m5, \
             patch("app.nodes.recon_nodes.default_recon.WebFetcher") as m6, \
             patch("app.nodes.recon_nodes.default_recon.DirsearchWrapper") as m7, \
             patch("app.nodes.recon_nodes.default_recon.NucleiWrapper") as m8, \
             patch("app.nodes.recon_nodes.default_recon.NaabuWrapper") as m9:

            m1.return_value.check.return_value = MOCK_SUCCESS_RESULT
            m2.return_value.query.return_value = MOCK_DNS_RESULT
            whois_result = MagicMock()
            whois_result.to_dict.return_value = {"success": True}
            m3.return_value.query.return_value = whois_result
            m4.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m5.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            fetch_result = MagicMock()
            fetch_result.to_dict.return_value = {"success": True}
            m6.return_value.fetch.return_value = fetch_result
            m7.return_value.scan.return_value = MOCK_SCAN_OUTPUT
            m8.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m9.return_value.scan.return_value = MOCK_SUCCESS_RESULT

            _run_node(_make_state("example.com"))

            call_kwargs = m7.return_value.scan.call_args.kwargs
            assert call_kwargs["scan_mode"] == "quick"
            assert call_kwargs["max_depth"] == 1

    def test_domain_asset_adds_url_protocol(self):
        """
        Given: 目标资产为域名且不含协议前缀
        When: 执行 default_recon_node
        Then: 传给需要URL的工具应包含 https:// 前缀
        """
        from app.nodes.recon_nodes.default_recon import default_recon_node

        with patch("app.nodes.recon_nodes.default_recon.CdncheckWrapper") as m1, \
             patch("app.nodes.recon_nodes.default_recon.DnsTool") as m2, \
             patch("app.nodes.recon_nodes.default_recon.WhoisTool") as m3, \
             patch("app.nodes.recon_nodes.default_recon.SubfinderWrapper") as m4, \
             patch("app.nodes.recon_nodes.default_recon.HttpxWrapper") as m5, \
             patch("app.nodes.recon_nodes.default_recon.WebFetcher") as m6, \
             patch("app.nodes.recon_nodes.default_recon.DirsearchWrapper") as m7, \
             patch("app.nodes.recon_nodes.default_recon.NucleiWrapper") as m8, \
             patch("app.nodes.recon_nodes.default_recon.NaabuWrapper") as m9:

            m1.return_value.check.return_value = MOCK_SUCCESS_RESULT
            m2.return_value.query.return_value = MOCK_DNS_RESULT
            whois_result = MagicMock()
            whois_result.to_dict.return_value = {"success": True}
            m3.return_value.query.return_value = whois_result
            m4.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m5.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            fetch_result = MagicMock()
            fetch_result.to_dict.return_value = {"success": True}
            m6.return_value.fetch.return_value = fetch_result
            m7.return_value.scan.return_value = MOCK_SCAN_OUTPUT
            m8.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m9.return_value.scan.return_value = MOCK_SUCCESS_RESULT

            _run_node(_make_state("example.com"))

            dirscan_kwargs = m7.return_value.scan.call_args.kwargs
            assert dirscan_kwargs["target_url"] == "https://example.com"
            httpx_args = m5.return_value.scan.call_args.kwargs
            assert httpx_args["targets"] == "https://example.com"
            webfetch_args = m6.return_value.fetch.call_args.kwargs
            assert webfetch_args["url"] == "https://example.com"
            nuclei_args = m8.return_value.scan.call_args.kwargs
            assert nuclei_args["target"] == "https://example.com"

    def test_domain_whois_calls_query_with_domain(self):
        """
        Given: 目标资产为域名
        When: 执行 default_recon_node
        Then: WhoisTool.query 应以域名调用，结果调用 to_dict()
        """
        from app.nodes.recon_nodes.default_recon import default_recon_node

        with patch("app.nodes.recon_nodes.default_recon.CdncheckWrapper") as m1, \
             patch("app.nodes.recon_nodes.default_recon.DnsTool") as m2, \
             patch("app.nodes.recon_nodes.default_recon.WhoisTool") as m3, \
             patch("app.nodes.recon_nodes.default_recon.SubfinderWrapper") as m4, \
             patch("app.nodes.recon_nodes.default_recon.HttpxWrapper") as m5, \
             patch("app.nodes.recon_nodes.default_recon.WebFetcher") as m6, \
             patch("app.nodes.recon_nodes.default_recon.DirsearchWrapper") as m7, \
             patch("app.nodes.recon_nodes.default_recon.NucleiWrapper") as m8, \
             patch("app.nodes.recon_nodes.default_recon.NaabuWrapper") as m9:

            m1.return_value.check.return_value = MOCK_SUCCESS_RESULT
            m2.return_value.query.return_value = MOCK_DNS_RESULT
            whois_result = MagicMock()
            whois_result.to_dict.return_value = {"success": True, "domain": "example.com"}
            m3.return_value.query.return_value = whois_result
            m4.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m5.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            fetch_result = MagicMock()
            fetch_result.to_dict.return_value = {"success": True}
            m6.return_value.fetch.return_value = fetch_result
            m7.return_value.scan.return_value = MOCK_SCAN_OUTPUT
            m8.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m9.return_value.scan.return_value = MOCK_SUCCESS_RESULT

            result = _run_node(_make_state("example.com"))

            m3.return_value.query.assert_called_once_with(domain="example.com")
            whois_result.to_dict.assert_called_once()
            assert result["recon_results"]["whois_lookup"]["success"] is True


class TestDefaultReconIPAsset:
    """测试IP资产基础侦察"""

    def test_ip_asset_contains_all_five_recon_keys(self):
        """
        Given: 目标资产为IP地址，Shodan API Key 已配置
        When: 执行 default_recon_node
        Then: recon_results 应包含全部5个key
        """
        from app.nodes.recon_nodes.default_recon import default_recon_node

        with patch("app.nodes.recon_nodes.default_recon.CdncheckWrapper") as m1, \
             patch("app.nodes.recon_nodes.default_recon.ShodanTool") as m2, \
             patch("app.nodes.recon_nodes.default_recon.NaabuWrapper") as m3, \
             patch("app.nodes.recon_nodes.default_recon.HttpxWrapper") as m4, \
             patch("app.nodes.recon_nodes.default_recon.NucleiWrapper") as m5, \
             patch("app.nodes.recon_nodes.default_recon._is_shodan_available", return_value=True):

            m1.return_value.check.return_value = MOCK_SUCCESS_RESULT
            m2.return_value.host.return_value = MOCK_SUCCESS_RESULT
            m3.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m4.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m5.return_value.scan.return_value = MOCK_SUCCESS_RESULT

            result = _run_node(_make_state("192.168.1.1"))

            for key in IP_RECON_KEYS:
                assert key in result["recon_results"], f"缺少 key: {key}"
            assert "directory_scan" not in result["recon_results"]

    def test_ip_asset_returns_tool_logs(self):
        """
        Given: 目标资产为IP地址，Shodan API Key 已配置
        When: 执行 default_recon_node
        Then: tool_logs 应包含5条记录
        """
        from app.nodes.recon_nodes.default_recon import default_recon_node

        with patch("app.nodes.recon_nodes.default_recon.CdncheckWrapper") as m1, \
             patch("app.nodes.recon_nodes.default_recon.ShodanTool") as m2, \
             patch("app.nodes.recon_nodes.default_recon.NaabuWrapper") as m3, \
             patch("app.nodes.recon_nodes.default_recon.HttpxWrapper") as m4, \
             patch("app.nodes.recon_nodes.default_recon.NucleiWrapper") as m5, \
             patch("app.nodes.recon_nodes.default_recon._is_shodan_available", return_value=True):

            m1.return_value.check.return_value = MOCK_SUCCESS_RESULT
            m2.return_value.host.return_value = MOCK_SUCCESS_RESULT
            m3.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m4.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m5.return_value.scan.return_value = MOCK_SUCCESS_RESULT

            result = _run_node(_make_state("192.168.1.1"))

            assert len(result["tool_logs"]) == 5

    def test_ip_asset_directory_scan_result_is_none(self):
        """
        Given: 目标资产为IP地址，Shodan API Key 已配置
        When: 执行 default_recon_node
        Then: directory_scan_result 应为 None
        """
        from app.nodes.recon_nodes.default_recon import default_recon_node

        with patch("app.nodes.recon_nodes.default_recon.CdncheckWrapper") as m1, \
             patch("app.nodes.recon_nodes.default_recon.ShodanTool") as m2, \
             patch("app.nodes.recon_nodes.default_recon.NaabuWrapper") as m3, \
             patch("app.nodes.recon_nodes.default_recon.HttpxWrapper") as m4, \
             patch("app.nodes.recon_nodes.default_recon.NucleiWrapper") as m5, \
             patch("app.nodes.recon_nodes.default_recon._is_shodan_available", return_value=True):

            m1.return_value.check.return_value = MOCK_SUCCESS_RESULT
            m2.return_value.host.return_value = MOCK_SUCCESS_RESULT
            m3.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m4.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m5.return_value.scan.return_value = MOCK_SUCCESS_RESULT

            result = _run_node(_make_state("192.168.1.1"))

            assert result["directory_scan_result"] is None

    def test_ip_asset_calls_shodan_with_ip(self):
        """
        Given: 目标资产为IP地址，Shodan API Key 已配置
        When: 执行 default_recon_node
        Then: ShodanTool.host 应以IP地址调用
        """
        from app.nodes.recon_nodes.default_recon import default_recon_node

        with patch("app.nodes.recon_nodes.default_recon.CdncheckWrapper") as m1, \
             patch("app.nodes.recon_nodes.default_recon.ShodanTool") as m2, \
             patch("app.nodes.recon_nodes.default_recon.NaabuWrapper") as m3, \
             patch("app.nodes.recon_nodes.default_recon.HttpxWrapper") as m4, \
             patch("app.nodes.recon_nodes.default_recon.NucleiWrapper") as m5, \
             patch("app.nodes.recon_nodes.default_recon._is_shodan_available", return_value=True):

            m1.return_value.check.return_value = MOCK_SUCCESS_RESULT
            m2.return_value.host.return_value = MOCK_SUCCESS_RESULT
            m3.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m4.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m5.return_value.scan.return_value = MOCK_SUCCESS_RESULT

            _run_node(_make_state("10.0.0.1"))

            m2.return_value.host.assert_called_once_with(ip="10.0.0.1")

    def test_ip_asset_calls_naabu_with_host(self):
        """
        Given: 目标资产为IP地址
        When: 执行 default_recon_node
        Then: NaabuWrapper.scan 应以IP地址调用
        """
        from app.nodes.recon_nodes.default_recon import default_recon_node

        with patch("app.nodes.recon_nodes.default_recon.CdncheckWrapper") as m1, \
             patch("app.nodes.recon_nodes.default_recon.ShodanTool") as m2, \
             patch("app.nodes.recon_nodes.default_recon.NaabuWrapper") as m3, \
             patch("app.nodes.recon_nodes.default_recon.HttpxWrapper") as m4, \
             patch("app.nodes.recon_nodes.default_recon.NucleiWrapper") as m5, \
             patch("app.nodes.recon_nodes.default_recon._is_shodan_available", return_value=True):

            m1.return_value.check.return_value = MOCK_SUCCESS_RESULT
            m2.return_value.host.return_value = MOCK_SUCCESS_RESULT
            m3.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m4.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m5.return_value.scan.return_value = MOCK_SUCCESS_RESULT

            _run_node(_make_state("10.0.0.1"))

            m3.return_value.scan.assert_called_once_with(host="10.0.0.1")


class TestDefaultReconEmptyAsset:
    """测试空资产处理"""

    def test_none_target_returns_empty_results(self):
        """
        Given: target_asset 为 None
        When: 执行 default_recon_node
        Then: 应返回空结果，不抛出异常
        """
        from app.nodes.recon_nodes.default_recon import default_recon_node

        result = _run_node(_make_state(None))

        assert result["recon_results"] == {}
        assert result["directory_scan_result"] is None
        assert result["messages"] == []
        assert result["tool_logs"] == []

    def test_blank_target_returns_empty_results(self):
        """
        Given: target_asset 为空字符串
        When: 执行 default_recon_node
        Then: 应返回空结果
        """
        from app.nodes.recon_nodes.default_recon import default_recon_node

        result = _run_node(_make_state(""))

        assert result["recon_results"] == {}
        assert result["directory_scan_result"] is None
        assert result["tool_logs"] == []

    def test_whitespace_target_returns_empty_results(self):
        """
        Given: target_asset 为纯空格字符串
        When: 执行 default_recon_node
        Then: 应返回空结果
        """
        from app.nodes.recon_nodes.default_recon import default_recon_node

        result = _run_node(_make_state("   "))

        assert result["recon_results"] == {}
        assert result["tool_logs"] == []


class TestDefaultReconToolFailureDegradation:
    """测试工具失败降级"""

    def test_single_tool_failure_does_not_block_domain_flow(self):
        """
        Given: 目标资产为域名，WHOIS查询失败
        When: 执行 default_recon_node
        Then: 其他工具结果仍应正常收集，流程不中断
        """
        from app.nodes.recon_nodes.default_recon import default_recon_node

        with patch("app.nodes.recon_nodes.default_recon.CdncheckWrapper") as m1, \
             patch("app.nodes.recon_nodes.default_recon.DnsTool") as m2, \
             patch("app.nodes.recon_nodes.default_recon.WhoisTool") as m3, \
             patch("app.nodes.recon_nodes.default_recon.SubfinderWrapper") as m4, \
             patch("app.nodes.recon_nodes.default_recon.HttpxWrapper") as m5, \
             patch("app.nodes.recon_nodes.default_recon.WebFetcher") as m6, \
             patch("app.nodes.recon_nodes.default_recon.DirsearchWrapper") as m7, \
             patch("app.nodes.recon_nodes.default_recon.NucleiWrapper") as m8, \
             patch("app.nodes.recon_nodes.default_recon.NaabuWrapper") as m9:

            m1.return_value.check.return_value = MOCK_SUCCESS_RESULT
            m2.return_value.query.return_value = MOCK_DNS_RESULT
            whois_result = MagicMock()
            whois_result.to_dict.return_value = MOCK_FAIL_RESULT
            m3.return_value.query.return_value = whois_result
            m4.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m5.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            fetch_result = MagicMock()
            fetch_result.to_dict.return_value = {"success": True}
            m6.return_value.fetch.return_value = fetch_result
            m7.return_value.scan.return_value = MOCK_SCAN_OUTPUT
            m8.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m9.return_value.scan.return_value = MOCK_SUCCESS_RESULT

            result = _run_node(_make_state("example.com"))

            assert result["recon_results"]["whois_lookup"]["success"] is False
            assert result["recon_results"]["cdn_check"]["success"] is True
            assert result["recon_results"]["dns"]["success"] is True
            assert len(result["tool_logs"]) == 9

    def test_single_tool_failure_does_not_block_ip_flow(self):
        """
        Given: 目标资产为IP地址，端口扫描失败，Shodan API Key 已配置
        When: 执行 default_recon_node
        Then: 其他工具结果仍应正常收集，流程不中断
        """
        from app.nodes.recon_nodes.default_recon import default_recon_node

        with patch("app.nodes.recon_nodes.default_recon.CdncheckWrapper") as m1, \
             patch("app.nodes.recon_nodes.default_recon.ShodanTool") as m2, \
             patch("app.nodes.recon_nodes.default_recon.NaabuWrapper") as m3, \
             patch("app.nodes.recon_nodes.default_recon.HttpxWrapper") as m4, \
             patch("app.nodes.recon_nodes.default_recon.NucleiWrapper") as m5, \
             patch("app.nodes.recon_nodes.default_recon._is_shodan_available", return_value=True):

            m1.return_value.check.return_value = MOCK_SUCCESS_RESULT
            m2.return_value.host.return_value = MOCK_SUCCESS_RESULT
            m3.return_value.scan.return_value = MOCK_FAIL_RESULT
            m4.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m5.return_value.scan.return_value = MOCK_SUCCESS_RESULT

            result = _run_node(_make_state("192.168.1.1"))

            assert result["recon_results"]["port_scan"]["success"] is False
            assert result["recon_results"]["cdn_check"]["success"] is True
            assert result["recon_results"]["ip_info"]["success"] is True
            assert len(result["tool_logs"]) == 5

    def test_dirsearch_init_failure_does_not_raise(self):
        """
        Given: DirsearchWrapper 初始化失败
        When: 执行 default_recon_node
        Then: 应捕获异常，不抛出，返回错误结果
        """
        from app.nodes.recon_nodes.default_recon import default_recon_node

        with patch("app.nodes.recon_nodes.default_recon.CdncheckWrapper") as m1, \
             patch("app.nodes.recon_nodes.default_recon.DnsTool") as m2, \
             patch("app.nodes.recon_nodes.default_recon.WhoisTool") as m3, \
             patch("app.nodes.recon_nodes.default_recon.SubfinderWrapper") as m4, \
             patch("app.nodes.recon_nodes.default_recon.HttpxWrapper") as m5, \
             patch("app.nodes.recon_nodes.default_recon.WebFetcher") as m6, \
             patch("app.nodes.recon_nodes.default_recon.DirsearchWrapper") as m7, \
             patch("app.nodes.recon_nodes.default_recon.NucleiWrapper") as m8, \
             patch("app.nodes.recon_nodes.default_recon.NaabuWrapper") as m9:

            m1.return_value.check.return_value = MOCK_SUCCESS_RESULT
            m2.return_value.query.return_value = MOCK_DNS_RESULT
            whois_result = MagicMock()
            whois_result.to_dict.return_value = {"success": True}
            m3.return_value.query.return_value = whois_result
            m4.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m5.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            fetch_result = MagicMock()
            fetch_result.to_dict.return_value = {"success": True}
            m6.return_value.fetch.return_value = fetch_result
            m7.side_effect = FileNotFoundError("工具路径不存在")
            m8.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m9.return_value.scan.return_value = MOCK_SUCCESS_RESULT

            result = _run_node(_make_state("example.com"))

            assert result["directory_scan_result"]["success"] is False
            assert result["directory_scan_result"]["error"] is not None

    def test_scan_runtime_error_does_not_raise(self):
        """
        Given: DirsearchWrapper.scan 抛出运行时异常
        When: 执行 default_recon_node
        Then: 应捕获异常，返回错误结果
        """
        from app.nodes.recon_nodes.default_recon import default_recon_node

        with patch("app.nodes.recon_nodes.default_recon.CdncheckWrapper") as m1, \
             patch("app.nodes.recon_nodes.default_recon.DnsTool") as m2, \
             patch("app.nodes.recon_nodes.default_recon.WhoisTool") as m3, \
             patch("app.nodes.recon_nodes.default_recon.SubfinderWrapper") as m4, \
             patch("app.nodes.recon_nodes.default_recon.HttpxWrapper") as m5, \
             patch("app.nodes.recon_nodes.default_recon.WebFetcher") as m6, \
             patch("app.nodes.recon_nodes.default_recon.DirsearchWrapper") as m7, \
             patch("app.nodes.recon_nodes.default_recon.NucleiWrapper") as m8, \
             patch("app.nodes.recon_nodes.default_recon.NaabuWrapper") as m9:

            m1.return_value.check.return_value = MOCK_SUCCESS_RESULT
            m2.return_value.query.return_value = MOCK_DNS_RESULT
            whois_result = MagicMock()
            whois_result.to_dict.return_value = {"success": True}
            m3.return_value.query.return_value = whois_result
            m4.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m5.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            fetch_result = MagicMock()
            fetch_result.to_dict.return_value = {"success": True}
            m6.return_value.fetch.return_value = fetch_result
            m7.return_value.scan.side_effect = RuntimeError("扫描运行时错误")
            m8.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m9.return_value.scan.return_value = MOCK_SUCCESS_RESULT

            result = _run_node(_make_state("example.com"))

            assert result["directory_scan_result"]["success"] is False
            assert "扫描运行时错误" in result["directory_scan_result"]["error"]


class TestDefaultReconToolLogging:
    """测试工具日志记录"""

    def test_tool_logs_have_correct_structure(self):
        """
        Given: 目标资产为IP地址
        When: 执行 default_recon_node
        Then: 每条 tool_log 应包含 tool_name、target、duration 等字段
        """
        from app.nodes.recon_nodes.default_recon import default_recon_node

        with patch("app.nodes.recon_nodes.default_recon.CdncheckWrapper") as m1, \
             patch("app.nodes.recon_nodes.default_recon.ShodanTool") as m2, \
             patch("app.nodes.recon_nodes.default_recon.NaabuWrapper") as m3, \
             patch("app.nodes.recon_nodes.default_recon.HttpxWrapper") as m4, \
             patch("app.nodes.recon_nodes.default_recon.NucleiWrapper") as m5, \
             patch("app.nodes.recon_nodes.default_recon._is_shodan_available", return_value=True):

            m1.return_value.check.return_value = MOCK_SUCCESS_RESULT
            m2.return_value.host.return_value = MOCK_SUCCESS_RESULT
            m3.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m4.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m5.return_value.scan.return_value = MOCK_SUCCESS_RESULT

            result = _run_node(_make_state("10.0.0.1"))

            for log in result["tool_logs"]:
                assert "tool_name" in log
                assert "target" in log
                assert "params" in log
                assert "status" in log
                assert "duration" in log
                assert "result_summary" in log
                assert "timestamp" in log
                assert log["target"] == "10.0.0.1"

    def test_node_returns_empty_messages(self):
        """
        Given: 目标资产为域名
        When: 执行 default_recon_node
        Then: 返回的 messages 应为空列表
        """
        from app.nodes.recon_nodes.default_recon import default_recon_node

        with patch("app.nodes.recon_nodes.default_recon.CdncheckWrapper") as m1, \
             patch("app.nodes.recon_nodes.default_recon.DnsTool") as m2, \
             patch("app.nodes.recon_nodes.default_recon.WhoisTool") as m3, \
             patch("app.nodes.recon_nodes.default_recon.SubfinderWrapper") as m4, \
             patch("app.nodes.recon_nodes.default_recon.HttpxWrapper") as m5, \
             patch("app.nodes.recon_nodes.default_recon.WebFetcher") as m6, \
             patch("app.nodes.recon_nodes.default_recon.DirsearchWrapper") as m7, \
             patch("app.nodes.recon_nodes.default_recon.NucleiWrapper") as m8, \
             patch("app.nodes.recon_nodes.default_recon.NaabuWrapper") as m9:

            m1.return_value.check.return_value = MOCK_SUCCESS_RESULT
            m2.return_value.query.return_value = MOCK_DNS_RESULT
            whois_result = MagicMock()
            whois_result.to_dict.return_value = {"success": True}
            m3.return_value.query.return_value = whois_result
            m4.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m5.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            fetch_result = MagicMock()
            fetch_result.to_dict.return_value = {"success": True}
            m6.return_value.fetch.return_value = fetch_result
            m7.return_value.scan.return_value = MOCK_SCAN_OUTPUT
            m8.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m9.return_value.scan.return_value = MOCK_SUCCESS_RESULT

            result = _run_node(_make_state("example.com"))

            assert result["messages"] == []


class TestIsWebTarget:
    """测试 _is_web_target 辅助函数"""

    def test_url_with_protocol(self):
        """
        Given: 包含协议前缀的URL
        When: 调用 _is_web_target
        Then: 返回 True
        """
        from app.nodes.recon_nodes.default_recon import _is_web_target

        assert _is_web_target("http://120.27.240.129:8081/") is True
        assert _is_web_target("https://example.com/api") is True

    def test_ip_with_port(self):
        """
        Given: IP:端口格式
        When: 调用 _is_web_target
        Then: 返回 True
        """
        from app.nodes.recon_nodes.default_recon import _is_web_target

        assert _is_web_target("120.27.240.129:8081") is True

    def test_domain_with_port(self):
        """
        Given: 域名:端口格式
        When: 调用 _is_web_target
        Then: 返回 True
        """
        from app.nodes.recon_nodes.default_recon import _is_web_target

        assert _is_web_target("example.com:8080") is True

    def test_pure_ip(self):
        """
        Given: 纯IP地址（无端口、无协议）
        When: 调用 _is_web_target
        Then: 返回 False
        """
        from app.nodes.recon_nodes.default_recon import _is_web_target

        assert _is_web_target("192.168.1.1") is False

    def test_pure_domain(self):
        """
        Given: 纯域名（无端口、无协议）
        When: 调用 _is_web_target
        Then: 返回 False
        """
        from app.nodes.recon_nodes.default_recon import _is_web_target

        assert _is_web_target("example.com") is False

    def test_url_with_path_no_port(self):
        """
        Given: 包含协议和路径但无端口的URL
        When: 调用 _is_web_target
        Then: 返回 True
        """
        from app.nodes.recon_nodes.default_recon import _is_web_target

        assert _is_web_target("http://192.168.1.1/admin") is True

    def test_ipv6_bracket_with_port(self):
        """
        Given: [IPv6]:端口格式
        When: 调用 _is_web_target
        Then: 返回 True
        """
        from app.nodes.recon_nodes.default_recon import _is_web_target

        assert _is_web_target("[::1]:8080") is True


class TestDefaultReconIPWebTarget:
    """测试IP+Web目标（URL/端口格式）的基础侦察"""

    def test_ip_url_target_includes_web_fetch_and_directory_scan(self):
        """
        Given: 目标资产为 http://120.27.240.129:8081/（IP+URL格式），Shodan API Key 已配置
        When: 执行 default_recon_node
        Then: recon_results 应包含 web_fetch 和 directory_scan
        """
        from app.nodes.recon_nodes.default_recon import default_recon_node

        with patch("app.nodes.recon_nodes.default_recon.CdncheckWrapper") as m1, \
             patch("app.nodes.recon_nodes.default_recon.ShodanTool") as m2, \
             patch("app.nodes.recon_nodes.default_recon.NaabuWrapper") as m3, \
             patch("app.nodes.recon_nodes.default_recon.HttpxWrapper") as m4, \
             patch("app.nodes.recon_nodes.default_recon.NucleiWrapper") as m5, \
             patch("app.nodes.recon_nodes.default_recon.WebFetcher") as m6, \
             patch("app.nodes.recon_nodes.default_recon.DirsearchWrapper") as m7, \
             patch("app.nodes.recon_nodes.default_recon._is_shodan_available", return_value=True):

            m1.return_value.check.return_value = MOCK_SUCCESS_RESULT
            m2.return_value.host.return_value = MOCK_SUCCESS_RESULT
            m3.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m4.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m5.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            fetch_result = MagicMock()
            fetch_result.to_dict.return_value = {"success": True}
            m6.return_value.fetch.return_value = fetch_result
            m7.return_value.scan.return_value = MOCK_SCAN_OUTPUT

            result = _run_node(_make_state("http://120.27.240.129:8081/"))

            assert "web_fetch" in result["recon_results"], "IP+URL目标应包含网页抓取"
            assert "directory_scan" in result["recon_results"], "IP+URL目标应包含目录扫描"
            assert "cdn_check" in result["recon_results"]
            assert "ip_info" in result["recon_results"]
            assert "port_scan" in result["recon_results"]
            assert "http_probe" in result["recon_results"]
            assert "vuln_scan" in result["recon_results"]

    def test_ip_url_target_tool_log_count(self):
        """
        Given: 目标资产为 http://120.27.240.129:8081/（IP+URL格式），Shodan API Key 已配置
        When: 执行 default_recon_node
        Then: tool_logs 应包含7条记录（5个IP工具 + 网页抓取 + 目录扫描）
        """
        from app.nodes.recon_nodes.default_recon import default_recon_node

        with patch("app.nodes.recon_nodes.default_recon.CdncheckWrapper") as m1, \
             patch("app.nodes.recon_nodes.default_recon.ShodanTool") as m2, \
             patch("app.nodes.recon_nodes.default_recon.NaabuWrapper") as m3, \
             patch("app.nodes.recon_nodes.default_recon.HttpxWrapper") as m4, \
             patch("app.nodes.recon_nodes.default_recon.NucleiWrapper") as m5, \
             patch("app.nodes.recon_nodes.default_recon.WebFetcher") as m6, \
             patch("app.nodes.recon_nodes.default_recon.DirsearchWrapper") as m7, \
             patch("app.nodes.recon_nodes.default_recon._is_shodan_available", return_value=True):

            m1.return_value.check.return_value = MOCK_SUCCESS_RESULT
            m2.return_value.host.return_value = MOCK_SUCCESS_RESULT
            m3.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m4.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m5.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            fetch_result = MagicMock()
            fetch_result.to_dict.return_value = {"success": True}
            m6.return_value.fetch.return_value = fetch_result
            m7.return_value.scan.return_value = MOCK_SCAN_OUTPUT

            result = _run_node(_make_state("http://120.27.240.129:8081/"))

            assert len(result["tool_logs"]) == 7

    def test_ip_url_target_directory_scan_result_not_none(self):
        """
        Given: 目标资产为 http://120.27.240.129:8081/（IP+URL格式），Shodan API Key 已配置
        When: 执行 default_recon_node
        Then: directory_scan_result 不为 None
        """
        from app.nodes.recon_nodes.default_recon import default_recon_node

        with patch("app.nodes.recon_nodes.default_recon.CdncheckWrapper") as m1, \
             patch("app.nodes.recon_nodes.default_recon.ShodanTool") as m2, \
             patch("app.nodes.recon_nodes.default_recon.NaabuWrapper") as m3, \
             patch("app.nodes.recon_nodes.default_recon.HttpxWrapper") as m4, \
             patch("app.nodes.recon_nodes.default_recon.NucleiWrapper") as m5, \
             patch("app.nodes.recon_nodes.default_recon.WebFetcher") as m6, \
             patch("app.nodes.recon_nodes.default_recon.DirsearchWrapper") as m7, \
             patch("app.nodes.recon_nodes.default_recon._is_shodan_available", return_value=True):

            m1.return_value.check.return_value = MOCK_SUCCESS_RESULT
            m2.return_value.host.return_value = MOCK_SUCCESS_RESULT
            m3.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m4.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m5.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            fetch_result = MagicMock()
            fetch_result.to_dict.return_value = {"success": True}
            m6.return_value.fetch.return_value = fetch_result
            m7.return_value.scan.return_value = MOCK_SCAN_OUTPUT

            result = _run_node(_make_state("http://120.27.240.129:8081/"))

            assert result["directory_scan_result"] is not None

    def test_ip_port_target_includes_web_tools(self):
        """
        Given: 目标资产为 120.27.240.129:8081（IP:端口格式），Shodan API Key 已配置
        When: 执行 default_recon_node
        Then: recon_results 应包含 web_fetch 和 directory_scan
        """
        from app.nodes.recon_nodes.default_recon import default_recon_node

        with patch("app.nodes.recon_nodes.default_recon.CdncheckWrapper") as m1, \
             patch("app.nodes.recon_nodes.default_recon.ShodanTool") as m2, \
             patch("app.nodes.recon_nodes.default_recon.NaabuWrapper") as m3, \
             patch("app.nodes.recon_nodes.default_recon.HttpxWrapper") as m4, \
             patch("app.nodes.recon_nodes.default_recon.NucleiWrapper") as m5, \
             patch("app.nodes.recon_nodes.default_recon.WebFetcher") as m6, \
             patch("app.nodes.recon_nodes.default_recon.DirsearchWrapper") as m7, \
             patch("app.nodes.recon_nodes.default_recon._is_shodan_available", return_value=True):

            m1.return_value.check.return_value = MOCK_SUCCESS_RESULT
            m2.return_value.host.return_value = MOCK_SUCCESS_RESULT
            m3.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m4.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m5.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            fetch_result = MagicMock()
            fetch_result.to_dict.return_value = {"success": True}
            m6.return_value.fetch.return_value = fetch_result
            m7.return_value.scan.return_value = MOCK_SCAN_OUTPUT

            result = _run_node(_make_state("120.27.240.129:8081"))

            assert "web_fetch" in result["recon_results"]
            assert "directory_scan" in result["recon_results"]

    def test_ip_url_target_passes_full_url_to_web_tools(self):
        """
        Given: 目标资产为 http://120.27.240.129:8081/，Shodan API Key 已配置
        When: 执行 default_recon_node
        Then: 网页抓取和目录扫描应接收完整的URL（含端口）
        """
        from app.nodes.recon_nodes.default_recon import default_recon_node

        with patch("app.nodes.recon_nodes.default_recon.CdncheckWrapper") as m1, \
             patch("app.nodes.recon_nodes.default_recon.ShodanTool") as m2, \
             patch("app.nodes.recon_nodes.default_recon.NaabuWrapper") as m3, \
             patch("app.nodes.recon_nodes.default_recon.HttpxWrapper") as m4, \
             patch("app.nodes.recon_nodes.default_recon.NucleiWrapper") as m5, \
             patch("app.nodes.recon_nodes.default_recon.WebFetcher") as m6, \
             patch("app.nodes.recon_nodes.default_recon.DirsearchWrapper") as m7, \
             patch("app.nodes.recon_nodes.default_recon._is_shodan_available", return_value=True):

            m1.return_value.check.return_value = MOCK_SUCCESS_RESULT
            m2.return_value.host.return_value = MOCK_SUCCESS_RESULT
            m3.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m4.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m5.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            fetch_result = MagicMock()
            fetch_result.to_dict.return_value = {"success": True}
            m6.return_value.fetch.return_value = fetch_result
            m7.return_value.scan.return_value = MOCK_SCAN_OUTPUT

            _run_node(_make_state("http://120.27.240.129:8081/"))

            webfetch_args = m6.return_value.fetch.call_args.kwargs
            assert "120.27.240.129:8081" in webfetch_args["url"]
            dirscan_kwargs = m7.return_value.scan.call_args.kwargs
            assert "120.27.240.129:8081" in dirscan_kwargs["target_url"]

    def test_pure_ip_target_still_no_web_tools(self):
        """
        Given: 目标资产为纯IP（无URL/端口特征），Shodan API Key 已配置
        When: 执行 default_recon_node
        Then: 仍不包含 web_fetch 和 directory_scan（保持原有行为）
        """
        from app.nodes.recon_nodes.default_recon import default_recon_node

        with patch("app.nodes.recon_nodes.default_recon.CdncheckWrapper") as m1, \
             patch("app.nodes.recon_nodes.default_recon.ShodanTool") as m2, \
             patch("app.nodes.recon_nodes.default_recon.NaabuWrapper") as m3, \
             patch("app.nodes.recon_nodes.default_recon.HttpxWrapper") as m4, \
             patch("app.nodes.recon_nodes.default_recon.NucleiWrapper") as m5, \
             patch("app.nodes.recon_nodes.default_recon._is_shodan_available", return_value=True):

            m1.return_value.check.return_value = MOCK_SUCCESS_RESULT
            m2.return_value.host.return_value = MOCK_SUCCESS_RESULT
            m3.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m4.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m5.return_value.scan.return_value = MOCK_SUCCESS_RESULT

            result = _run_node(_make_state("192.168.1.1"))

            assert "web_fetch" not in result["recon_results"]
            assert "directory_scan" not in result["recon_results"]
            assert len(result["tool_logs"]) == 5


class TestShodanSkipWithoutApiKey:
    """测试 Shodan API Key 未配置时跳过 IP 信息查询"""

    def test_ip_target_skips_shodan_when_no_api_key(self):
        """
        Given: 目标资产为IP地址，且 SHODAN_API_KEY 未配置
        When: 执行 default_recon_node
        Then: 不执行 Shodan 查询，recon_results 不包含 ip_info
        """
        from app.nodes.recon_nodes.default_recon import default_recon_node

        with patch("app.nodes.recon_nodes.default_recon.CdncheckWrapper") as m1, \
             patch("app.nodes.recon_nodes.default_recon.NaabuWrapper") as m3, \
             patch("app.nodes.recon_nodes.default_recon.HttpxWrapper") as m4, \
             patch("app.nodes.recon_nodes.default_recon.NucleiWrapper") as m5, \
             patch("app.nodes.recon_nodes.default_recon._is_shodan_available", return_value=False):

            m1.return_value.check.return_value = MOCK_SUCCESS_RESULT
            m3.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m4.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m5.return_value.scan.return_value = MOCK_SUCCESS_RESULT

            result = _run_node(_make_state("192.168.1.1"))

            assert "ip_info" not in result["recon_results"]
            assert len(result["tool_logs"]) == 4

    def test_ip_target_runs_shodan_when_api_key_configured(self):
        """
        Given: 目标资产为IP地址，且 SHODAN_API_KEY 已配置
        When: 执行 default_recon_node
        Then: 执行 Shodan 查询，recon_results 包含 ip_info
        """
        from app.nodes.recon_nodes.default_recon import default_recon_node

        with patch("app.nodes.recon_nodes.default_recon.CdncheckWrapper") as m1, \
             patch("app.nodes.recon_nodes.default_recon.ShodanTool") as m2, \
             patch("app.nodes.recon_nodes.default_recon.NaabuWrapper") as m3, \
             patch("app.nodes.recon_nodes.default_recon.HttpxWrapper") as m4, \
             patch("app.nodes.recon_nodes.default_recon.NucleiWrapper") as m5, \
             patch("app.nodes.recon_nodes.default_recon._is_shodan_available", return_value=True):

            m1.return_value.check.return_value = MOCK_SUCCESS_RESULT
            m2.return_value.host.return_value = MOCK_SUCCESS_RESULT
            m3.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m4.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m5.return_value.scan.return_value = MOCK_SUCCESS_RESULT

            result = _run_node(_make_state("192.168.1.1"))

            assert "ip_info" in result["recon_results"]
            assert len(result["tool_logs"]) == 5

    def test_ip_web_target_skips_shodan_when_no_api_key(self):
        """
        Given: 目标资产为 http://120.27.240.129:8081/，且 SHODAN_API_KEY 未配置
        When: 执行 default_recon_node
        Then: 不执行 Shodan 查询，但仍执行 Web 侦察工具
        """
        from app.nodes.recon_nodes.default_recon import default_recon_node

        with patch("app.nodes.recon_nodes.default_recon.CdncheckWrapper") as m1, \
             patch("app.nodes.recon_nodes.default_recon.NaabuWrapper") as m3, \
             patch("app.nodes.recon_nodes.default_recon.HttpxWrapper") as m4, \
             patch("app.nodes.recon_nodes.default_recon.NucleiWrapper") as m5, \
             patch("app.nodes.recon_nodes.default_recon.WebFetcher") as m6, \
             patch("app.nodes.recon_nodes.default_recon.DirsearchWrapper") as m7, \
             patch("app.nodes.recon_nodes.default_recon._is_shodan_available", return_value=False):

            m1.return_value.check.return_value = MOCK_SUCCESS_RESULT
            m3.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m4.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            m5.return_value.scan.return_value = MOCK_SUCCESS_RESULT
            fetch_result = MagicMock()
            fetch_result.to_dict.return_value = {"success": True}
            m6.return_value.fetch.return_value = fetch_result
            m7.return_value.scan.return_value = MOCK_SCAN_OUTPUT

            result = _run_node(_make_state("http://120.27.240.129:8081/"))

            assert "ip_info" not in result["recon_results"]
            assert "web_fetch" in result["recon_results"]
            assert "directory_scan" in result["recon_results"]
            assert len(result["tool_logs"]) == 6
