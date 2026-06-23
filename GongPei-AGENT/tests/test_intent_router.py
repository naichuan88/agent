"""
意图路由节点测试模块

测试 intent_router_node 的核心功能：
- LLM意图分类
- 资产提取
- 异常处理
"""

import json
from unittest.mock import MagicMock, patch

from langchain_core.messages import HumanMessage

from app.nodes.state import WorkflowState


class TestIntentRouterNodeBasic:
    """测试意图路由节点基本功能"""

    def test_security_intent_with_asset(self):
        """
        Given: 用户输入包含明确的安全测试请求和目标资产
        When: 调用意图路由节点
        Then: 返回 security 意图和正确的目标资产
        """
        from app.nodes.intent_router import intent_router_node

        mock_llm_response = MagicMock()
        mock_llm_response.content = json.dumps({
            "intent": "security",
            "target_asset": "example.com",
            "confidence": 0.95
        })

        with patch("app.nodes.intent_router.get_llm") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            mock_get_llm.return_value = mock_llm

            state: WorkflowState = {
                "messages": [HumanMessage(content="帮我扫描 example.com 的漏洞")],
                "intent": "unknown",
                "target_asset": None,
                "session_id": "test-session-001",
                "authorized": False,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

            result = intent_router_node(state)

            assert result["intent"] == "security"
            assert result["target_asset"] == "example.com"

    def test_general_intent(self):
        """
        Given: 用户输入是一般对话
        When: 调用意图路由节点
        Then: 返回 general 意图，目标资产为 None
        """
        from app.nodes.intent_router import intent_router_node

        mock_llm_response = MagicMock()
        mock_llm_response.content = json.dumps({
            "intent": "general",
            "target_asset": None,
            "confidence": 0.98
        })

        with patch("app.nodes.intent_router.get_llm") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            mock_get_llm.return_value = mock_llm

            state: WorkflowState = {
                "messages": [HumanMessage(content="你好，今天天气怎么样？")],
                "intent": "unknown",
                "target_asset": None,
                "session_id": "test-session-002",
                "authorized": False,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

            result = intent_router_node(state)

            assert result["intent"] == "general"
            assert result["target_asset"] is None

    def test_unknown_intent(self):
        """
        Given: 用户输入模糊不清
        When: 调用意图路由节点
        Then: 返回 unknown 意图
        """
        from app.nodes.intent_router import intent_router_node

        mock_llm_response = MagicMock()
        mock_llm_response.content = json.dumps({
            "intent": "unknown",
            "target_asset": None,
            "confidence": 0.3
        })

        with patch("app.nodes.intent_router.get_llm") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            mock_get_llm.return_value = mock_llm

            state: WorkflowState = {
                "messages": [HumanMessage(content="...")],
                "intent": "unknown",
                "target_asset": None,
                "session_id": "test-session-003",
                "authorized": False,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

            result = intent_router_node(state)

            assert result["intent"] == "unknown"


class TestRouteByIntent:
    """测试路由分发函数"""

    def test_security_authorized_routes_to_default_recon(self):
        """
        Given: 意图为 security 且已授权
        When: 调用路由分发函数
        Then: 返回 "default_recon"
        """
        from app.nodes.intent_router import route_by_intent

        state: WorkflowState = {
            "messages": [],
            "intent": "security",
            "target_asset": "example.com",
            "session_id": "test-session-route-001",
            "authorized": True,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        result = route_by_intent(state)

        assert result == "default_recon"

    def test_security_unauthorized_routes_to_unauthorized_intercept(self):
        """
        Given: 意图为 security 但未授权
        When: 调用路由分发函数
        Then: 返回 "unauthorized_intercept"（安全拦截）
        """
        from app.nodes.intent_router import route_by_intent

        state: WorkflowState = {
            "messages": [],
            "intent": "security",
            "target_asset": "example.com",
            "session_id": "test-session-route-002",
            "authorized": False,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        result = route_by_intent(state)

        assert result == "unauthorized_intercept"

    def test_general_intent_routes_to_general_react(self):
        """
        Given: 意图为 general
        When: 调用路由分发函数
        Then: 返回 "general_react"
        """
        from app.nodes.intent_router import route_by_intent

        state: WorkflowState = {
            "messages": [],
            "intent": "general",
            "target_asset": None,
            "session_id": "test-session-route-003",
            "authorized": False,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        result = route_by_intent(state)

        assert result == "general_react"

    def test_unknown_intent_routes_to_general_react(self):
        """
        Given: 意图为 unknown
        When: 调用路由分发函数
        Then: 返回 "general_react"
        """
        from app.nodes.intent_router import route_by_intent

        state: WorkflowState = {
            "messages": [],
            "intent": "unknown",
            "target_asset": None,
            "session_id": "test-session-route-004",
            "authorized": False,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        result = route_by_intent(state)

        assert result == "general_react"

    def test_general_with_authorized_still_routes_to_general_react(self):
        """
        Given: 意图为 general 且已授权
        When: 调用路由分发函数
        Then: 返回 "general_react"（授权状态不影响一般对话路由）
        """
        from app.nodes.intent_router import route_by_intent

        state: WorkflowState = {
            "messages": [],
            "intent": "general",
            "target_asset": None,
            "session_id": "test-session-route-005",
            "authorized": True,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        result = route_by_intent(state)

        assert result == "general_react"

    def test_unknown_with_authorized_still_routes_to_general_react(self):
        """
        Given: 意图为 unknown 且已授权
        When: 调用路由分发函数
        Then: 返回 "general_react"（授权状态不影响未知意图路由）
        """
        from app.nodes.intent_router import route_by_intent

        state: WorkflowState = {
            "messages": [],
            "intent": "unknown",
            "target_asset": None,
            "session_id": "test-session-route-006",
            "authorized": True,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        result = route_by_intent(state)

        assert result == "general_react"


class TestIntentRouterNodeExceptionHandling:
    """测试意图路由节点异常处理"""

    def test_llm_call_failure_returns_unknown(self):
        """
        Given: LLM调用失败
        When: 调用意图路由节点
        Then: 返回 unknown 意图，不抛出异常
        """
        from app.nodes.intent_router import intent_router_node

        with patch("app.nodes.intent_router.get_llm") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.invoke.side_effect = Exception("LLM服务不可用")
            mock_get_llm.return_value = mock_llm

            state: WorkflowState = {
                "messages": [HumanMessage(content="帮我扫描漏洞")],
                "intent": "unknown",
                "target_asset": None,
                "session_id": "test-session-004",
                "authorized": False,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

            result = intent_router_node(state)

            assert result["intent"] == "unknown"
            assert result["target_asset"] is None

    def test_invalid_json_response_returns_unknown(self):
        """
        Given: LLM返回无效的JSON格式
        When: 调用意图路由节点
        Then: 返回 unknown 意图
        """
        from app.nodes.intent_router import intent_router_node

        mock_llm_response = MagicMock()
        mock_llm_response.content = "这不是有效的JSON"

        with patch("app.nodes.intent_router.get_llm") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            mock_get_llm.return_value = mock_llm

            state: WorkflowState = {
                "messages": [HumanMessage(content="帮我扫描漏洞")],
                "intent": "unknown",
                "target_asset": None,
                "session_id": "test-session-005",
                "authorized": False,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

            result = intent_router_node(state)

            assert result["intent"] == "unknown"

    def test_missing_required_field_returns_unknown(self):
        """
        Given: LLM返回的JSON缺少必需字段
        When: 调用意图路由节点
        Then: 返回 unknown 意图
        """
        from app.nodes.intent_router import intent_router_node

        mock_llm_response = MagicMock()
        mock_llm_response.content = json.dumps({
            "confidence": 0.5
        })

        with patch("app.nodes.intent_router.get_llm") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            mock_get_llm.return_value = mock_llm

            state: WorkflowState = {
                "messages": [HumanMessage(content="帮我扫描漏洞")],
                "intent": "unknown",
                "target_asset": None,
                "session_id": "test-session-006",
                "authorized": False,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

            result = intent_router_node(state)

            assert result["intent"] == "unknown"


class TestIntentRouterNodeAssetExtraction:
    """测试资产提取逻辑"""

    def test_domain_extraction(self):
        """
        Given: 用户输入包含域名
        When: 调用意图路由节点
        Then: 正确提取域名作为目标资产
        """
        from app.nodes.intent_router import intent_router_node

        mock_llm_response = MagicMock()
        mock_llm_response.content = json.dumps({
            "intent": "security",
            "target_asset": "test.edu.cn",
            "confidence": 0.92
        })

        with patch("app.nodes.intent_router.get_llm") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            mock_get_llm.return_value = mock_llm

            state: WorkflowState = {
                "messages": [HumanMessage(content="请对 test.edu.cn 进行渗透测试")],
                "intent": "unknown",
                "target_asset": None,
                "session_id": "test-session-007",
                "authorized": False,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

            result = intent_router_node(state)

            assert result["target_asset"] == "test.edu.cn"

    def test_ip_address_extraction(self):
        """
        Given: 用户输入包含IP地址
        When: 调用意图路由节点
        Then: 正确提取IP地址作为目标资产
        """
        from app.nodes.intent_router import intent_router_node

        mock_llm_response = MagicMock()
        mock_llm_response.content = json.dumps({
            "intent": "security",
            "target_asset": "192.168.1.1",
            "confidence": 0.88
        })

        with patch("app.nodes.intent_router.get_llm") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            mock_get_llm.return_value = mock_llm

            state: WorkflowState = {
                "messages": [HumanMessage(content="扫描 192.168.1.1 的开放端口")],
                "intent": "unknown",
                "target_asset": None,
                "session_id": "test-session-008",
                "authorized": False,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

            result = intent_router_node(state)

            assert result["target_asset"] == "192.168.1.1"

    def test_no_asset_in_general_intent(self):
        """
        Given: 一般对话意图
        When: 调用意图路由节点
        Then: 目标资产为 None
        """
        from app.nodes.intent_router import intent_router_node

        mock_llm_response = MagicMock()
        mock_llm_response.content = json.dumps({
            "intent": "general",
            "target_asset": None,
            "confidence": 0.95
        })

        with patch("app.nodes.intent_router.get_llm") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            mock_get_llm.return_value = mock_llm

            state: WorkflowState = {
                "messages": [HumanMessage(content="帮我写一段Python代码")],
                "intent": "unknown",
                "target_asset": None,
                "session_id": "test-session-009",
                "authorized": False,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

            result = intent_router_node(state)

            assert result["target_asset"] is None


class TestIntentRouterNodeStatePreservation:
    """测试状态保持和更新"""

    def test_preserves_session_id(self):
        """
        Given: 输入状态包含 session_id
        When: 调用意图路由节点
        Then: 节点不修改 session_id（LangGraph 节点只返回需更新的字段）
        """
        from app.nodes.intent_router import intent_router_node

        mock_llm_response = MagicMock()
        mock_llm_response.content = json.dumps({
            "intent": "security",
            "target_asset": "example.com",
            "confidence": 0.9
        })

        with patch("app.nodes.intent_router.get_llm") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            mock_get_llm.return_value = mock_llm

            state: WorkflowState = {
                "messages": [HumanMessage(content="扫描 example.com")],
                "intent": "unknown",
                "target_asset": None,
                "session_id": "preserve-test-id",
                "authorized": False,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

            result = intent_router_node(state)

            assert "session_id" not in result
            assert state["session_id"] == "preserve-test-id"

    def test_preserves_messages(self):
        """
        Given: 输入状态包含消息列表
        When: 调用意图路由节点
        Then: 节点不修改 messages（LangGraph 节点只返回需更新的字段）
        """
        from app.nodes.intent_router import intent_router_node

        mock_llm_response = MagicMock()
        mock_llm_response.content = json.dumps({
            "intent": "general",
            "target_asset": None,
            "confidence": 0.9
        })

        with patch("app.nodes.intent_router.get_llm") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            mock_get_llm.return_value = mock_llm

            original_messages = [HumanMessage(content="你好")]
            state: WorkflowState = {
                "messages": original_messages,
                "intent": "unknown",
                "target_asset": None,
                "session_id": "test-session-010",
                "authorized": False,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

            result = intent_router_node(state)

            assert "messages" not in result
            assert state["messages"] == original_messages

    def test_security_intent_sets_authorized_for_authorized_asset(self):
        """
        Given: 安全意图请求且目标资产在授权列表中
        When: 调用意图路由节点
        Then: authorized 字段为 True
        """
        from app.nodes.intent_router import intent_router_node

        mock_llm_response = MagicMock()
        mock_llm_response.content = json.dumps({
            "intent": "security",
            "target_asset": "authorized.edu.cn",
            "confidence": 0.9
        })

        with (
            patch("app.nodes.intent_router.get_llm") as mock_get_llm,
            patch("app.nodes.intent_router._get_authorized_assets",
                  return_value=["authorized.edu.cn"]),
        ):
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            mock_get_llm.return_value = mock_llm

            state: WorkflowState = {
                "messages": [HumanMessage(content="扫描 authorized.edu.cn")],
                "intent": "unknown",
                "target_asset": None,
                "session_id": "test-session-011",
                "authorized": False,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

            result = intent_router_node(state)

            assert result["authorized"] is True

    def test_security_intent_denies_unauthorized_asset(self):
        """
        Given: 安全意图请求但目标资产不在授权列表中
        When: 调用意图路由节点
        Then: authorized 字段为 False
        """
        from app.nodes.intent_router import intent_router_node

        mock_llm_response = MagicMock()
        mock_llm_response.content = json.dumps({
            "intent": "security",
            "target_asset": "evil.com",
            "confidence": 0.9
        })

        with (
            patch("app.nodes.intent_router.get_llm") as mock_get_llm,
            patch("app.nodes.intent_router._get_authorized_assets",
                  return_value=["authorized.edu.cn"]),
        ):
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            mock_get_llm.return_value = mock_llm

            state: WorkflowState = {
                "messages": [HumanMessage(content="扫描 evil.com")],
                "intent": "unknown",
                "target_asset": None,
                "session_id": "test-session-unauth",
                "authorized": False,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

            result = intent_router_node(state)

            assert result["authorized"] is False

    def test_security_intent_no_asset_denies(self):
        """
        Given: 安全意图请求但无目标资产
        When: 调用意图路由节点
        Then: authorized 字段为 False
        """
        from app.nodes.intent_router import intent_router_node

        mock_llm_response = MagicMock()
        mock_llm_response.content = json.dumps({
            "intent": "security",
            "target_asset": None,
            "confidence": 0.6
        })

        with patch("app.nodes.intent_router.get_llm") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            mock_get_llm.return_value = mock_llm

            state: WorkflowState = {
                "messages": [HumanMessage(content="帮我测试系统")],
                "intent": "unknown",
                "target_asset": None,
                "session_id": "test-session-noasset",
                "authorized": False,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

            result = intent_router_node(state)

            assert result["authorized"] is False


class TestIntentRouterNodeEdgeCases:
    """测试边界情况"""

    def test_empty_messages_list(self):
        """
        Given: 消息列表为空
        When: 调用意图路由节点
        Then: 返回 unknown 意图
        """
        from app.nodes.intent_router import intent_router_node

        state: WorkflowState = {
            "messages": [],
            "intent": "unknown",
            "target_asset": None,
            "session_id": "test-session-012",
            "authorized": False,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        result = intent_router_node(state)

        assert result["intent"] == "unknown"

    def test_multiple_messages_uses_last(self):
        """
        Given: 消息列表包含多条消息
        When: 调用意图路由节点
        Then: 使用最后一条用户消息进行意图分类
        """
        from app.nodes.intent_router import intent_router_node

        mock_llm_response = MagicMock()
        mock_llm_response.content = json.dumps({
            "intent": "security",
            "target_asset": "last-example.com",
            "confidence": 0.9
        })

        with patch("app.nodes.intent_router.get_llm") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            mock_get_llm.return_value = mock_llm

            state: WorkflowState = {
                "messages": [
                    HumanMessage(content="你好"),
                    HumanMessage(content="扫描 last-example.com"),
                ],
                "intent": "unknown",
                "target_asset": None,
                "session_id": "test-session-013",
                "authorized": False,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

            intent_router_node(state)

            mock_llm.invoke.assert_called_once()
            call_args = mock_llm.invoke.call_args
            prompt_content = str(call_args)
            assert "last-example.com" in prompt_content

    def test_invalid_intent_value_returns_unknown(self):
        """
        Given: LLM返回无效的intent值
        When: 调用意图路由节点
        Then: 返回 unknown 意图
        """
        from app.nodes.intent_router import intent_router_node

        mock_llm_response = MagicMock()
        mock_llm_response.content = json.dumps({
            "intent": "invalid_intent",
            "target_asset": "example.com",
            "confidence": 0.5
        })

        with patch("app.nodes.intent_router.get_llm") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            mock_get_llm.return_value = mock_llm

            state: WorkflowState = {
                "messages": [HumanMessage(content="测试")],
                "intent": "unknown",
                "target_asset": None,
                "session_id": "test-session-014",
                "authorized": False,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

            result = intent_router_node(state)

            assert result["intent"] == "unknown"


class TestIntentRouterIntegration:
    """
    意图路由集成测试

    测试完整的意图路由流程：
    用户输入 → LLM分类 → 资产提取 → 授权验证 → 路由分发
    """

    def test_security_intent_authorized_asset_full_flow(self):
        """
        Given: 用户请求对已授权资产进行安全测试
        When: 执行完整流程（意图分类 → 资产提取 → 授权验证 → 路由分发）
        Then: 路由到 default_recon
        """
        from app.nodes.auth import is_authorized_asset
        from app.nodes.intent_router import intent_router_node, route_by_intent

        mock_llm_response = MagicMock()
        mock_llm_response.content = json.dumps({
            "intent": "security",
            "target_asset": "authorized.edu.cn",
            "confidence": 0.95
        })

        authorized_assets = ["authorized.edu.cn", "*.test.edu.cn"]

        with patch("app.nodes.intent_router.get_llm") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            mock_get_llm.return_value = mock_llm

            state: WorkflowState = {
                "messages": [HumanMessage(content="帮我扫描 authorized.edu.cn 的漏洞")],
                "intent": "unknown",
                "target_asset": None,
                "session_id": "integration-test-001",
                "authorized": False,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

            classified_state = intent_router_node(state)

            assert classified_state["intent"] == "security"
            assert classified_state["target_asset"] == "authorized.edu.cn"

            is_authorized = is_authorized_asset(
                classified_state["target_asset"],
                authorized_assets
            )

            final_state: WorkflowState = {
                "messages": state["messages"],
                "intent": classified_state["intent"],
                "target_asset": classified_state["target_asset"],
                "session_id": state["session_id"],
                "authorized": is_authorized,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

            route_target = route_by_intent(final_state)

            assert route_target == "default_recon"
            assert is_authorized is True

    def test_security_intent_unauthorized_asset_full_flow(self):
        """
        Given: 用户请求对未授权资产进行安全测试
        When: 执行完整流程（意图分类 → 资产提取 → 授权验证 → 路由分发）
        Then: 路由到 general_react（安全红线：禁止未授权测试）
        """
        from app.nodes.auth import is_authorized_asset
        from app.nodes.intent_router import intent_router_node, route_by_intent

        mock_llm_response = MagicMock()
        mock_llm_response.content = json.dumps({
            "intent": "security",
            "target_asset": "unauthorized.com",
            "confidence": 0.92
        })

        authorized_assets = ["authorized.edu.cn", "*.test.edu.cn"]

        with patch("app.nodes.intent_router.get_llm") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            mock_get_llm.return_value = mock_llm

            state: WorkflowState = {
                "messages": [HumanMessage(content="帮我扫描 unauthorized.com")],
                "intent": "unknown",
                "target_asset": None,
                "session_id": "integration-test-002",
                "authorized": False,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

            classified_state = intent_router_node(state)

            assert classified_state["intent"] == "security"
            assert classified_state["target_asset"] == "unauthorized.com"

            is_authorized = is_authorized_asset(
                classified_state["target_asset"],
                authorized_assets
            )

            final_state: WorkflowState = {
                "messages": state["messages"],
                "intent": classified_state["intent"],
                "target_asset": classified_state["target_asset"],
                "session_id": state["session_id"],
                "authorized": is_authorized,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

            route_target = route_by_intent(final_state)

            assert route_target == "unauthorized_intercept"
            assert is_authorized is False

    def test_general_intent_full_flow(self):
        """
        Given: 用户发起一般对话请求
        When: 执行完整流程（意图分类 → 资产提取 → 路由分发）
        Then: 路由到 general_react
        """
        from app.nodes.intent_router import intent_router_node, route_by_intent

        mock_llm_response = MagicMock()
        mock_llm_response.content = json.dumps({
            "intent": "general",
            "target_asset": None,
            "confidence": 0.98
        })

        with patch("app.nodes.intent_router.get_llm") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            mock_get_llm.return_value = mock_llm

            state: WorkflowState = {
                "messages": [HumanMessage(content="你好，请介绍一下渗透测试的基本流程")],
                "intent": "unknown",
                "target_asset": None,
                "session_id": "integration-test-003",
                "authorized": False,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

            classified_state = intent_router_node(state)

            assert classified_state["intent"] == "general"
            assert classified_state["target_asset"] is None

            route_target = route_by_intent(classified_state)

            assert route_target == "general_react"

    def test_unknown_intent_full_flow(self):
        """
        Given: 用户输入模糊不清
        When: 执行完整流程（意图分类 → 路由分发）
        Then: 路由到 general_react
        """
        from app.nodes.intent_router import intent_router_node, route_by_intent

        mock_llm_response = MagicMock()
        mock_llm_response.content = json.dumps({
            "intent": "unknown",
            "target_asset": None,
            "confidence": 0.3
        })

        with patch("app.nodes.intent_router.get_llm") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            mock_get_llm.return_value = mock_llm

            state: WorkflowState = {
                "messages": [HumanMessage(content="...")],
                "intent": "unknown",
                "target_asset": None,
                "session_id": "integration-test-004",
                "authorized": False,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

            classified_state = intent_router_node(state)

            assert classified_state["intent"] == "unknown"

            route_target = route_by_intent(classified_state)

            assert route_target == "general_react"

    def test_wildcard_domain_authorization_full_flow(self):
        """
        Given: 用户请求测试的资产匹配通配符授权
        When: 执行完整流程（意图分类 → 资产提取 → 授权验证 → 路由分发）
        Then: 资产被识别为已授权，路由到 default_recon
        """
        from app.nodes.auth import is_authorized_asset
        from app.nodes.intent_router import intent_router_node, route_by_intent

        mock_llm_response = MagicMock()
        mock_llm_response.content = json.dumps({
            "intent": "security",
            "target_asset": "sub.test.edu.cn",
            "confidence": 0.93
        })

        authorized_assets = ["*.test.edu.cn"]

        with patch("app.nodes.intent_router.get_llm") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            mock_get_llm.return_value = mock_llm

            state: WorkflowState = {
                "messages": [HumanMessage(content="对 sub.test.edu.cn 进行端口扫描")],
                "intent": "unknown",
                "target_asset": None,
                "session_id": "integration-test-005",
                "authorized": False,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

            classified_state = intent_router_node(state)

            assert classified_state["intent"] == "security"
            assert classified_state["target_asset"] == "sub.test.edu.cn"

            is_authorized = is_authorized_asset(
                classified_state["target_asset"],
                authorized_assets
            )

            final_state: WorkflowState = {
                "messages": state["messages"],
                "intent": classified_state["intent"],
                "target_asset": classified_state["target_asset"],
                "session_id": state["session_id"],
                "authorized": is_authorized,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

            route_target = route_by_intent(final_state)

            assert is_authorized is True
            assert route_target == "default_recon"

    def test_cidr_authorization_full_flow(self):
        """
        Given: 用户请求测试的IP在授权CIDR范围内
        When: 执行完整流程（意图分类 → 资产提取 → 授权验证 → 路由分发）
        Then: IP被识别为已授权，路由到 default_recon
        """
        from app.nodes.auth import is_authorized_asset
        from app.nodes.intent_router import intent_router_node, route_by_intent

        mock_llm_response = MagicMock()
        mock_llm_response.content = json.dumps({
            "intent": "security",
            "target_asset": "192.168.1.100",
            "confidence": 0.91
        })

        authorized_assets = ["192.168.1.0/24"]

        with patch("app.nodes.intent_router.get_llm") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            mock_get_llm.return_value = mock_llm

            state: WorkflowState = {
                "messages": [HumanMessage(content="扫描 192.168.1.100 的开放端口")],
                "intent": "unknown",
                "target_asset": None,
                "session_id": "integration-test-006",
                "authorized": False,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

            classified_state = intent_router_node(state)

            assert classified_state["intent"] == "security"
            assert classified_state["target_asset"] == "192.168.1.100"

            is_authorized = is_authorized_asset(
                classified_state["target_asset"],
                authorized_assets
            )

            final_state: WorkflowState = {
                "messages": state["messages"],
                "intent": classified_state["intent"],
                "target_asset": classified_state["target_asset"],
                "session_id": state["session_id"],
                "authorized": is_authorized,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

            route_target = route_by_intent(final_state)

            assert is_authorized is True
            assert route_target == "default_recon"

    def test_llm_failure_full_flow(self):
        """
        Given: LLM调用失败
        When: 执行完整流程
        Then: 意图为 unknown，路由到 general_react
        """
        from app.nodes.intent_router import intent_router_node, route_by_intent

        with patch("app.nodes.intent_router.get_llm") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.invoke.side_effect = Exception("LLM服务不可用")
            mock_get_llm.return_value = mock_llm

            state: WorkflowState = {
                "messages": [HumanMessage(content="扫描 example.com")],
                "intent": "unknown",
                "target_asset": None,
                "session_id": "integration-test-007",
                "authorized": False,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

            classified_state = intent_router_node(state)

            assert classified_state["intent"] == "unknown"
            assert classified_state["target_asset"] is None

            route_target = route_by_intent(classified_state)

            assert route_target == "general_react"

    def test_security_intent_no_asset_full_flow(self):
        """
        Given: 用户请求安全测试但未指定目标资产
        When: 执行完整流程
        Then: 意图为 security，但无目标资产，路由到 general_react
        """
        from app.nodes.auth import is_authorized_asset
        from app.nodes.intent_router import intent_router_node, route_by_intent

        mock_llm_response = MagicMock()
        mock_llm_response.content = json.dumps({
            "intent": "security",
            "target_asset": None,
            "confidence": 0.6
        })

        authorized_assets = ["authorized.edu.cn"]

        with patch("app.nodes.intent_router.get_llm") as mock_get_llm:
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            mock_get_llm.return_value = mock_llm

            state: WorkflowState = {
                "messages": [HumanMessage(content="帮我测试一下系统")],
                "intent": "unknown",
                "target_asset": None,
                "session_id": "integration-test-008",
                "authorized": False,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

            classified_state = intent_router_node(state)

            assert classified_state["intent"] == "security"
            assert classified_state["target_asset"] is None

            is_authorized = is_authorized_asset(
                classified_state["target_asset"] or "",
                authorized_assets
            )

            final_state: WorkflowState = {
                "messages": state["messages"],
                "intent": classified_state["intent"],
                "target_asset": classified_state["target_asset"],
                "session_id": state["session_id"],
                "authorized": is_authorized,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

            route_target = route_by_intent(final_state)

            assert is_authorized is False
            assert route_target == "unauthorized_intercept"


class TestNormalizeUrlWithPort:
    """测试 _normalize_url 函数对端口和URL格式的处理"""

    def test_url_with_port(self):
        """
        Given: 包含协议和端口的完整URL
        When: 调用 _normalize_url
        Then: 返回去除协议、端口、路径后的纯主机名
        """
        from app.nodes.intent_router import _normalize_url

        assert _normalize_url("http://120.27.240.129:8081/") == "120.27.240.129"

    def test_url_with_port_and_path(self):
        """
        Given: 包含协议、端口和路径的URL
        When: 调用 _normalize_url
        Then: 返回去除协议、端口、路径后的纯主机名
        """
        from app.nodes.intent_router import _normalize_url

        assert _normalize_url("http://120.27.240.129:8081/index.html") == "120.27.240.129"

    def test_domain_with_port(self):
        """
        Given: 域名:端口格式
        When: 调用 _normalize_url
        Then: 返回去除端口后的纯域名
        """
        from app.nodes.intent_router import _normalize_url

        assert _normalize_url("example.com:8080") == "example.com"

    def test_ip_with_port_no_protocol(self):
        """
        Given: IP:端口格式（无协议前缀）
        When: 调用 _normalize_url
        Then: 返回去除端口后的纯IP
        """
        from app.nodes.intent_router import _normalize_url

        assert _normalize_url("120.27.240.129:8081") == "120.27.240.129"

    def test_url_without_port(self):
        """
        Given: 包含协议但无端口的URL
        When: 调用 _normalize_url
        Then: 返回去除协议和路径后的纯主机名
        """
        from app.nodes.intent_router import _normalize_url

        assert _normalize_url("http://example.com/path") == "example.com"

    def test_cidr_preserved(self):
        """
        Given: CIDR格式
        When: 调用 _normalize_url
        Then: CIDR格式保持不变
        """
        from app.nodes.intent_router import _normalize_url

        assert _normalize_url("192.168.1.0/24") == "192.168.1.0/24"

    def test_https_url_with_port(self):
        """
        Given: HTTPS协议带端口的URL
        When: 调用 _normalize_url
        Then: 返回去除协议和端口后的纯主机名
        """
        from app.nodes.intent_router import _normalize_url

        assert _normalize_url("https://example.com:443/api") == "example.com"


class TestAuthorizationWithUrlTarget:
    """测试URL格式目标的授权验证完整流程"""

    def test_url_target_authorized(self):
        """
        Given: 用户输入URL格式目标，且IP在授权列表中
        When: 执行意图路由和授权验证
        Then: 目标被识别为已授权
        """
        from app.nodes.intent_router import intent_router_node

        mock_llm_response = MagicMock()
        mock_llm_response.content = json.dumps({
            "intent": "security",
            "target_asset": "http://120.27.240.129:8081/",
            "confidence": 0.95
        })

        with (
            patch("app.nodes.intent_router.get_llm") as mock_get_llm,
            patch("app.nodes.intent_router._get_authorized_assets",
                  return_value=["120.27.240.129"]),
        ):
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            mock_get_llm.return_value = mock_llm

            state: WorkflowState = {
                "messages": [HumanMessage(content="帮我对 http://120.27.240.129:8081/ 进行渗透测试")],
                "intent": "unknown",
                "target_asset": None,
                "session_id": "test-url-auth-001",
                "authorized": False,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

            result = intent_router_node(state)

            assert result["intent"] == "security"
            assert result["authorized"] is True

    def test_ip_port_target_authorized(self):
        """
        Given: LLM提取的target_asset为IP:端口格式，且IP在授权列表中
        When: 执行意图路由和授权验证
        Then: 目标被识别为已授权
        """
        from app.nodes.intent_router import intent_router_node

        mock_llm_response = MagicMock()
        mock_llm_response.content = json.dumps({
            "intent": "security",
            "target_asset": "120.27.240.129:8081",
            "confidence": 0.92
        })

        with (
            patch("app.nodes.intent_router.get_llm") as mock_get_llm,
            patch("app.nodes.intent_router._get_authorized_assets",
                  return_value=["120.27.240.129"]),
        ):
            mock_llm = MagicMock()
            mock_llm.invoke.return_value = mock_llm_response
            mock_get_llm.return_value = mock_llm

            state: WorkflowState = {
                "messages": [HumanMessage(content="对 120.27.240.129:8081 进行渗透测试")],
                "intent": "unknown",
                "target_asset": None,
                "session_id": "test-ip-port-auth-001",
                "authorized": False,
                "deep_scan_needed": False,
                "deep_scan_results": None,
                "recon_results": None,
                "scan_params": None,
            }

            result = intent_router_node(state)

            assert result["intent"] == "security"
            assert result["authorized"] is True


class TestIsUnauthorizedPentest:
    """测试未授权渗透测试意图检测函数"""

    def test_安全意图未授权返回True(self):
        """
        Given: 意图为 security 且未授权
        When: 调用 is_unauthorized_pentest
        Then: 返回 True
        """
        from app.nodes.intent_router import is_unauthorized_pentest

        state: WorkflowState = {
            "messages": [],
            "intent": "security",
            "target_asset": "evil.com",
            "session_id": "test-unauth-001",
            "authorized": False,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        assert is_unauthorized_pentest(state) is True

    def test_安全意图已授权返回False(self):
        """
        Given: 意图为 security 且已授权
        When: 调用 is_unauthorized_pentest
        Then: 返回 False
        """
        from app.nodes.intent_router import is_unauthorized_pentest

        state: WorkflowState = {
            "messages": [],
            "intent": "security",
            "target_asset": "example.edu.cn",
            "session_id": "test-unauth-002",
            "authorized": True,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        assert is_unauthorized_pentest(state) is False

    def test_通用意图返回False(self):
        """
        Given: 意图为 general
        When: 调用 is_unauthorized_pentest
        Then: 返回 False（非安全意图不构成未授权渗透测试）
        """
        from app.nodes.intent_router import is_unauthorized_pentest

        state: WorkflowState = {
            "messages": [],
            "intent": "general",
            "target_asset": None,
            "session_id": "test-unauth-003",
            "authorized": False,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        assert is_unauthorized_pentest(state) is False

    def test_未知意图返回False(self):
        """
        Given: 意图为 unknown
        When: 调用 is_unauthorized_pentest
        Then: 返回 False
        """
        from app.nodes.intent_router import is_unauthorized_pentest

        state: WorkflowState = {
            "messages": [],
            "intent": "unknown",
            "target_asset": None,
            "session_id": "test-unauth-004",
            "authorized": False,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        assert is_unauthorized_pentest(state) is False


class TestUnauthorizedInterceptNode:
    """测试未授权渗透测试拦截节点"""

    def test_拦截未授权资产请求(self):
        """
        Given: 目标资产未授权
        When: 调用拦截节点
        Then: 返回包含安全警告的消息，提及目标资产
        """
        from app.nodes.intent_router import unauthorized_intercept_node

        state: WorkflowState = {
            "messages": [],
            "intent": "security",
            "target_asset": "evil.com",
            "session_id": "test-intercept-001",
            "authorized": False,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        result = unauthorized_intercept_node(state)

        assert "final_response" in result
        assert "evil.com" in result["final_response"]
        assert "安全拦截" in result["final_response"] or "拦截" in result["final_response"]

    def test_拦截无目标资产请求(self):
        """
        Given: 安全意图但无目标资产
        When: 调用拦截节点
        Then: 返回提示指定目标资产的警告
        """
        from app.nodes.intent_router import unauthorized_intercept_node

        state: WorkflowState = {
            "messages": [],
            "intent": "security",
            "target_asset": None,
            "session_id": "test-intercept-002",
            "authorized": False,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        result = unauthorized_intercept_node(state)

        assert "final_response" in result
        assert "目标资产" in result["final_response"] or "指定" in result["final_response"]

    def test_拦截节点返回messages字段(self):
        """
        Given: 未授权渗透测试意图
        When: 调用拦截节点
        Then: 返回结果包含 messages 字段，其中有 AIMessage
        """
        from app.nodes.intent_router import unauthorized_intercept_node

        state: WorkflowState = {
            "messages": [],
            "intent": "security",
            "target_asset": "evil.com",
            "session_id": "test-intercept-003",
            "authorized": False,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        result = unauthorized_intercept_node(state)

        assert "messages" in result
        assert len(result["messages"]) > 0
        from langchain_core.messages import AIMessage
        assert isinstance(result["messages"][0], AIMessage)

    def test_拦截消息包含授权配置提示(self):
        """
        Given: 未授权渗透测试意图
        When: 调用拦截节点
        Then: 警告消息包含 AUTHORIZED_ASSETS 配置提示
        """
        from app.nodes.intent_router import unauthorized_intercept_node

        state: WorkflowState = {
            "messages": [],
            "intent": "security",
            "target_asset": "evil.com",
            "session_id": "test-intercept-004",
            "authorized": False,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        result = unauthorized_intercept_node(state)

        assert "AUTHORIZED_ASSETS" in result["final_response"]
