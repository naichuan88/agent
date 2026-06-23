"""
深度侦察规划节点测试模块

测试 deep_recon_planner_node 和相关辅助函数的核心功能
"""

import json
from unittest.mock import MagicMock, patch

from app.nodes.state import WorkflowState


def _run_node(state):
    """消费生成器节点，返回最后一个 yield（即实际结果）"""
    from app.nodes.recon_planner import deep_recon_planner_node
    last = None
    for item in deep_recon_planner_node(state):
        last = item
    return last


class TestParseDeepScanResponse:
    """测试 _parse_deep_scan_response 解析函数"""

    def test_解析directory类型深度扫描(self):
        """
        Given: LLM返回 deep_scan_needed=true, deep_scan_type=directory
        When: 调用 _parse_deep_scan_response
        Then: deep_scan_type 被合并进 scan_params
        """
        from app.nodes.recon_planner import _parse_deep_scan_response

        content = json.dumps({
            "deep_scan_needed": True,
            "deep_scan_type": "directory",
            "scan_params": {"depth": 3, "mode": "aggressive", "target_paths": ["/admin"]},
        })
        result = _parse_deep_scan_response(content)

        assert result["deep_scan_needed"] is True
        assert result["scan_params"]["deep_scan_type"] == "directory"
        assert result["scan_params"]["target_paths"] == ["/admin"]

    def test_解析httpx类型深度扫描(self):
        """
        Given: LLM返回 deep_scan_needed=true, deep_scan_type=httpx
        When: 调用 _parse_deep_scan_response
        Then: deep_scan_type=httpx 被合并进 scan_params
        """
        from app.nodes.recon_planner import _parse_deep_scan_response

        content = json.dumps({
            "deep_scan_needed": True,
            "deep_scan_type": "httpx",
            "scan_params": {"targets": ["https://sub.example.com"]},
        })
        result = _parse_deep_scan_response(content)

        assert result["deep_scan_needed"] is True
        assert result["scan_params"]["deep_scan_type"] == "httpx"
        assert result["scan_params"]["targets"] == ["https://sub.example.com"]

    def test_无deep_scan_type时默认directory(self):
        """
        Given: LLM返回 deep_scan_needed=true 但未指定 deep_scan_type
        When: 调用 _parse_deep_scan_response
        Then: deep_scan_type 默认为 directory
        """
        from app.nodes.recon_planner import _parse_deep_scan_response

        content = json.dumps({
            "deep_scan_needed": True,
            "scan_params": {"depth": 2, "mode": "normal", "target_paths": ["/login"]},
        })
        result = _parse_deep_scan_response(content)

        assert result["deep_scan_needed"] is True
        assert result["scan_params"]["deep_scan_type"] == "directory"

    def test_无需深度扫描时返回False(self):
        """
        Given: LLM返回 deep_scan_needed=false
        When: 调用 _parse_deep_scan_response
        Then: 返回 deep_scan_needed=False
        """
        from app.nodes.recon_planner import _parse_deep_scan_response

        content = json.dumps({"deep_scan_needed": False})
        result = _parse_deep_scan_response(content)

        assert result["deep_scan_needed"] is False

    def test_无效JSON默认不扫描(self):
        """
        Given: LLM返回无效JSON
        When: 调用 _parse_deep_scan_response
        Then: 默认 deep_scan_needed=False
        """
        from app.nodes.recon_planner import _parse_deep_scan_response

        result = _parse_deep_scan_response("这不是JSON")
        assert result["deep_scan_needed"] is False

    def test_解析spiderfoot类型深度扫描(self):
        """
        Given: LLM返回 deep_scan_needed=true, deep_scan_type=spiderfoot
        When: 调用 _parse_deep_scan_response
        Then: deep_scan_type=spiderfoot 被合并进 scan_params
        """
        from app.nodes.recon_planner import _parse_deep_scan_response

        content = json.dumps({
            "deep_scan_needed": True,
            "deep_scan_type": "spiderfoot",
            "scan_params": {"target": "example.edu.cn"},
        })
        result = _parse_deep_scan_response(content)

        assert result["deep_scan_needed"] is True
        assert result["scan_params"]["deep_scan_type"] == "spiderfoot"
        assert result["scan_params"]["target"] == "example.edu.cn"


class TestDeepReconPlannerNode:
    """测试深度规划节点"""

    def test_deep_scan_needed_with_directory_type(self):
        """
        Given: LLM基于初步侦察发现 /admin 路径，返回 deep_scan_needed=True, deep_scan_type=directory
        When: 调用深度规划节点
        Then: 返回 deep_scan_needed=True，scan_params 中包含 deep_scan_type=directory
        """
        from app.nodes.recon_planner import deep_recon_planner_node

        mock_llm_response = MagicMock()
        mock_llm_response.content = json.dumps({
            "deep_scan_needed": True,
            "deep_scan_type": "directory",
            "scan_params": {
                "depth": 3,
                "mode": "aggressive",
                "target_paths": ["/admin"],
            },
        })

        with patch("app.nodes.recon_planner.get_llm") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            mock_get_llm.return_value = mock_llm

            state: WorkflowState = {
                "messages": [],
                "intent": "security",
                "target_asset": "test.edu.cn",
                "session_id": "test-deep-001",
                "authorized": True,
                "recon_plan": None,
                "selected_tools": None,
                "scan_config": None,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": {
                    "directory_scan": {
                        "found_paths": ["/admin"],
                    },
                },
                "scan_params": None,
            }

            result = _run_node(state)

            assert result["deep_scan_needed"] is True
            assert result["scan_params"] is not None
            assert result["scan_params"]["deep_scan_type"] == "directory"
            assert result["scan_params"]["depth"] == 3
            assert result["scan_params"]["mode"] == "aggressive"
            assert "/admin" in result["scan_params"]["target_paths"]

    def test_deep_scan_needed_with_httpx_type(self):
        """
        Given: LLM基于初步侦察发现多个子域名，返回 deep_scan_needed=True, deep_scan_type=httpx
        When: 调用深度规划节点
        Then: 返回 deep_scan_needed=True，scan_params 中包含 deep_scan_type=httpx
        """
        from app.nodes.recon_planner import deep_recon_planner_node

        mock_llm_response = MagicMock()
        mock_llm_response.content = json.dumps({
            "deep_scan_needed": True,
            "deep_scan_type": "httpx",
            "scan_params": {
                "targets": ["https://mail.test.edu.cn", "https://oa.test.edu.cn"],
            },
        })

        with patch("app.nodes.recon_planner.get_llm") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            mock_get_llm.return_value = mock_llm

            state: WorkflowState = {
                "messages": [],
                "intent": "security",
                "target_asset": "test.edu.cn",
                "session_id": "test-deep-httpx-001",
                "authorized": True,
                "recon_plan": None,
                "selected_tools": None,
                "scan_config": None,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": {
                    "subdomain_enum": {
                        "success": True,
                        "domains": ["mail.test.edu.cn", "oa.test.edu.cn"],
                    },
                },
                "scan_params": None,
            }

            result = _run_node(state)

            assert result["deep_scan_needed"] is True
            assert result["scan_params"]["deep_scan_type"] == "httpx"
            assert len(result["scan_params"]["targets"]) == 2

    def test_deep_scan_needed_with_spiderfoot_type(self):
        """
        Given: LLM基于初步侦察发现目标全在CDN后，返回 deep_scan_needed=True, deep_scan_type=spiderfoot
        When: 调用深度规划节点
        Then: 返回 deep_scan_needed=True，scan_params 中包含 deep_scan_type=spiderfoot
        """
        from app.nodes.recon_planner import deep_recon_planner_node

        mock_llm_response = MagicMock()
        mock_llm_response.content = json.dumps({
            "deep_scan_needed": True,
            "deep_scan_type": "spiderfoot",
            "scan_params": {"target": "test.edu.cn"},
        })

        with patch("app.nodes.recon_planner.get_llm") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            mock_get_llm.return_value = mock_llm

            state: WorkflowState = {
                "messages": [],
                "intent": "security",
                "target_asset": "test.edu.cn",
                "session_id": "test-deep-sf-001",
                "authorized": True,
                "recon_plan": None,
                "selected_tools": None,
                "scan_config": None,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": {
                    "cdn_check": {"success": True, "is_cdn": True, "cdn_provider": "Cloudflare"},
                    "vuln_scan": {"success": True, "vulnerabilities": []},
                },
                "scan_params": None,
            }

            result = _run_node(state)

            assert result["deep_scan_needed"] is True
            assert result["scan_params"]["deep_scan_type"] == "spiderfoot"
            assert result["scan_params"]["target"] == "test.edu.cn"

    def test_deep_scan_not_needed(self):
        """
        Given: LLM返回 deep_scan_needed=False（初步侦察仅发现常规页面）
        When: 调用深度规划节点
        Then: 返回 deep_scan_needed=False，scan_params 为 None
        """
        from app.nodes.recon_planner import deep_recon_planner_node

        mock_llm_response = MagicMock()
        mock_llm_response.content = json.dumps({
            "deep_scan_needed": False,
        })

        with patch("app.nodes.recon_planner.get_llm") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            mock_get_llm.return_value = mock_llm

            state: WorkflowState = {
                "messages": [],
                "intent": "security",
                "target_asset": "test.edu.cn",
                "session_id": "test-deep-002",
                "authorized": True,
                "recon_plan": None,
                "selected_tools": None,
                "scan_config": None,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": {
                    "directory_scan": {
                        "found_paths": ["/index.html", "/robots.txt"],
                    },
                },
                "scan_params": None,
            }

            result = _run_node(state)

            assert result["deep_scan_needed"] is False
            assert result["scan_params"] is None

    def test_no_recon_results_defaults_to_not_needed(self):
        """
        Given: 没有初步侦察结果
        When: 调用深度规划节点
        Then: 返回 deep_scan_needed=False，scan_params 为 None
        """
        from app.nodes.recon_planner import deep_recon_planner_node

        state: WorkflowState = {
            "messages": [],
            "intent": "security",
            "target_asset": "example.com",
            "session_id": "test-deep-003",
            "authorized": True,
            "recon_plan": None,
            "selected_tools": None,
            "scan_config": None,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        result = _run_node(state)

        assert result["deep_scan_needed"] is False
        assert result["scan_params"] is None

    def test_no_target_asset_defaults_to_not_needed(self):
        """
        Given: 没有目标资产
        When: 调用深度规划节点
        Then: 返回 deep_scan_needed=False，scan_params 为 None
        """
        from app.nodes.recon_planner import deep_recon_planner_node

        state: WorkflowState = {
            "messages": [],
            "intent": "security",
            "target_asset": None,
            "session_id": "test-deep-004",
            "authorized": True,
            "recon_plan": None,
            "selected_tools": None,
            "scan_config": None,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": {
                "directory_scan": {
                    "found_paths": ["/test"],
                },
            },
            "scan_params": None,
        }

        result = _run_node(state)

        assert result["deep_scan_needed"] is False
        assert result["scan_params"] is None

    def test_llm_exception_defaults_to_not_needed(self):
        """
        Given: LLM调用抛出异常
        When: 调用深度规划节点
        Then: 默认 deep_scan_needed=False，不抛出异常
        """
        from app.nodes.recon_planner import deep_recon_planner_node

        with patch("app.nodes.recon_planner.get_llm") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.invoke.side_effect = Exception("LLM服务不可用")
            mock_get_llm.return_value = mock_llm

            state: WorkflowState = {
                "messages": [],
                "intent": "security",
                "target_asset": "example.com",
                "session_id": "test-deep-005",
                "authorized": True,
                "recon_plan": None,
                "selected_tools": None,
                "scan_config": None,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": {
                    "directory_scan": {
                        "found_paths": ["/test"],
                    },
                },
                "scan_params": None,
            }

            result = _run_node(state)

            assert result["deep_scan_needed"] is False
            assert result["scan_params"] is None


class TestRouteDeepScan:
    """测试深度扫描条件路由"""

    def test_route_to_tool_dispatcher_when_needed(self):
        """
        Given: deep_scan_needed=True
        When: 调用深度扫描路由
        Then: 返回 "tool_dispatcher"
        """
        from app.nodes.recon_planner import route_deep_scan

        state: WorkflowState = {
            "messages": [],
            "intent": "security",
            "target_asset": "test.edu.cn",
            "session_id": "test-route-deep-001",
            "authorized": True,
            "recon_plan": None,
            "selected_tools": None,
            "scan_config": None,
            "deep_scan_needed": True,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": {"depth": 3, "mode": "aggressive", "target_paths": ["/admin"]},
        }

        result = route_deep_scan(state)

        assert result == "tool_dispatcher"

    def test_route_to_end_when_not_needed(self):
        """
        Given: deep_scan_needed=False
        When: 调用深度扫描路由
        Then: 返回 "__end__"
        """
        from app.nodes.recon_planner import route_deep_scan

        state: WorkflowState = {
            "messages": [],
            "intent": "security",
            "target_asset": "test.edu.cn",
            "session_id": "test-route-deep-002",
            "authorized": True,
            "recon_plan": None,
            "selected_tools": None,
            "scan_config": None,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        result = route_deep_scan(state)

        assert result == "threat_modeling"


class TestAssetTypeDetection:
    """测试资产类型检测函数"""

    def test_is_domain_asset_with_valid_domain(self):
        """
        Given: 有效的域名
        When: 调用 is_domain_asset
        Then: 返回 True
        """
        from app.nodes.recon_planner import is_domain_asset

        assert is_domain_asset("example.com") is True
        assert is_domain_asset("sub.example.com") is True
        assert is_domain_asset("test.edu.cn") is True

    def test_is_domain_asset_with_ip(self):
        """
        Given: IP地址
        When: 调用 is_domain_asset
        Then: 返回 False
        """
        from app.nodes.recon_planner import is_domain_asset

        assert is_domain_asset("192.168.1.1") is False
        assert is_domain_asset("10.0.0.1") is False

    def test_is_domain_asset_with_invalid_string(self):
        """
        Given: 无效字符串
        When: 调用 is_domain_asset
        Then: 返回 False
        """
        from app.nodes.recon_planner import is_domain_asset

        assert is_domain_asset("invalid") is False
        assert is_domain_asset("") is False

    def test_is_ip_asset_with_valid_ip(self):
        """
        Given: 有效的IP地址
        When: 调用 is_ip_asset
        Then: 返回 True
        """
        from app.nodes.recon_planner import is_ip_asset

        assert is_ip_asset("192.168.1.1") is True
        assert is_ip_asset("10.0.0.1") is True
        assert is_ip_asset("127.0.0.1") is True

    def test_is_ip_asset_with_domain(self):
        """
        Given: 域名
        When: 调用 is_ip_asset
        Then: 返回 False
        """
        from app.nodes.recon_planner import is_ip_asset

        assert is_ip_asset("example.com") is False
        assert is_ip_asset("test.edu.cn") is False

    def test_is_ip_asset_with_invalid_string(self):
        """
        Given: 无效字符串
        When: 调用 is_ip_asset
        Then: 返回 False
        """
        from app.nodes.recon_planner import is_ip_asset

        assert is_ip_asset("invalid") is False
        assert is_ip_asset("") is False
