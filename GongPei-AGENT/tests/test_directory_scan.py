"""
目录扫描节点测试模块

测试 Directory Scan Node 的扫描执行、参数配置和异常处理
"""

from unittest.mock import MagicMock, patch

from app.nodes.models import DirectoryScanOutput
from app.nodes.state import WorkflowState


class TestDirectoryScanNodeNormalExecution:
    """测试正常扫描执行"""

    def test_normal_scan_returns_scan_result(self):
        """
        Given: 有效的目标资产和扫描配置
        When: 执行 directory_scan_node
        Then: 应调用 DirsearchWrapper.scan 并返回包含 directory_scan_result 的状态
        """
        from app.nodes.recon_nodes.directory_scan import directory_scan_node

        mock_scan_output: DirectoryScanOutput = {
            "success": True,
            "error": None,
            "results": [
                {
                    "target_url": "http://example.com/admin",
                    "status": 200,
                    "content_length": 1234,
                    "content_type": "text/html",
                    "redirect": None,
                }
            ],
            "scan_time": 5.0,
            "total_found": 1,
        }

        state: WorkflowState = {
            "messages": [],
            "intent": "security",
            "target_asset": "example.com",
            "session_id": "test-001",
            "authorized": True,
            "recon_plan": [{"task_type": "directory_scan", "enabled": True, "priority": 1, "description": "目录扫描"}],
            "selected_tools": [{"name": "dirsearch", "task_type": "directory_scan", "parameters": {"extensions": ["php", "html"]}}],
            "scan_config": {"timeout": 300, "max_depth": 3, "scan_mode": "normal", "rate_limit": 100},
            "directory_scan_result": None,
            "final_response": None,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        with patch("app.nodes.recon_nodes.directory_scan.DirsearchWrapper") as mock_wrapper_cls:
            mock_wrapper = MagicMock()
            mock_wrapper.scan.return_value = mock_scan_output
            mock_wrapper_cls.return_value = mock_wrapper

            result = directory_scan_node(state)

            assert result["directory_scan_result"] is not None
            assert result["directory_scan_result"]["success"] is True
            assert result["directory_scan_result"]["total_found"] == 1
            mock_wrapper.scan.assert_called_once()

    def test_scan_uses_selected_tools_parameters(self):
        """
        Given: selected_tools 包含 dirsearch 工具配置
        When: 执行 directory_scan_node
        Then: 应将工具参数传递给 DirsearchWrapper.scan
        """
        from app.nodes.recon_nodes.directory_scan import directory_scan_node

        mock_scan_output: DirectoryScanOutput = {
            "success": True, "error": None, "results": [], "scan_time": 1.0, "total_found": 0,
        }

        state: WorkflowState = {
            "messages": [],
            "intent": "security",
            "target_asset": "example.com",
            "session_id": "test-002",
            "authorized": True,
            "recon_plan": [],
            "selected_tools": [{"name": "dirsearch", "task_type": "directory_scan", "parameters": {"extensions": ["php", "html"], "threads": 5}}],
            "scan_config": {"timeout": 60, "max_depth": 1, "scan_mode": "quick", "rate_limit": 200},
            "directory_scan_result": None,
            "final_response": None,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        with patch("app.nodes.recon_nodes.directory_scan.DirsearchWrapper") as mock_wrapper_cls:
            mock_wrapper = MagicMock()
            mock_wrapper.scan.return_value = mock_scan_output
            mock_wrapper_cls.return_value = mock_wrapper

            directory_scan_node(state)

            call_kwargs = mock_wrapper.scan.call_args
            assert call_kwargs is not None


class TestDirectoryScanNodeEmptyTarget:
    """测试目标资产为空"""

    def test_empty_target_returns_error_result(self):
        """
        Given: target_asset 为 None
        When: 执行 directory_scan_node
        Then: 应返回错误结果，directory_scan_result.success=False
        """
        from app.nodes.recon_nodes.directory_scan import directory_scan_node

        state: WorkflowState = {
            "messages": [],
            "intent": "security",
            "target_asset": None,
            "session_id": "test-003",
            "authorized": True,
            "recon_plan": [],
            "selected_tools": None,
            "scan_config": None,
            "directory_scan_result": None,
            "final_response": None,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        result = directory_scan_node(state)

        assert result["directory_scan_result"] is not None
        assert result["directory_scan_result"]["success"] is False

    def test_blank_target_returns_error_result(self):
        """
        Given: target_asset 为空字符串
        When: 执行 directory_scan_node
        Then: 应返回错误结果
        """
        from app.nodes.recon_nodes.directory_scan import directory_scan_node

        state: WorkflowState = {
            "messages": [],
            "intent": "security",
            "target_asset": "",
            "session_id": "test-004",
            "authorized": True,
            "recon_plan": [],
            "selected_tools": None,
            "scan_config": None,
            "directory_scan_result": None,
            "final_response": None,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        result = directory_scan_node(state)

        assert result["directory_scan_result"]["success"] is False


class TestDirectoryScanNodeToolFailure:
    """测试工具初始化失败"""

    def test_wrapper_init_failure_returns_error(self):
        """
        Given: DirsearchWrapper 初始化失败（如路径错误）
        When: 执行 directory_scan_node
        Then: 应捕获异常，返回错误结果
        """
        from app.nodes.recon_nodes.directory_scan import directory_scan_node

        state: WorkflowState = {
            "messages": [],
            "intent": "security",
            "target_asset": "example.com",
            "session_id": "test-005",
            "authorized": True,
            "recon_plan": [],
            "selected_tools": None,
            "scan_config": {"timeout": 300, "max_depth": 3, "scan_mode": "normal", "rate_limit": 100},
            "directory_scan_result": None,
            "final_response": None,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        with patch("app.nodes.recon_nodes.directory_scan.DirsearchWrapper") as mock_wrapper_cls:
            mock_wrapper_cls.side_effect = FileNotFoundError("工具路径不存在")

            result = directory_scan_node(state)

            assert result["directory_scan_result"]["success"] is False


class TestDirectoryScanNodeScanTimeout:
    """测试扫描超时"""

    def test_scan_timeout_returns_error_result(self):
        """
        Given: DirsearchWrapper.scan 返回超时错误
        When: 执行 directory_scan_node
        Then: 应返回超时错误结果
        """
        from app.nodes.recon_nodes.directory_scan import directory_scan_node

        mock_scan_output: DirectoryScanOutput = {
            "success": False,
            "error": "扫描超时（超过 300 秒）",
            "results": [],
            "scan_time": 300.0,
            "total_found": 0,
        }

        state: WorkflowState = {
            "messages": [],
            "intent": "security",
            "target_asset": "example.com",
            "session_id": "test-006",
            "authorized": True,
            "recon_plan": [],
            "selected_tools": None,
            "scan_config": {"timeout": 300, "max_depth": 3, "scan_mode": "normal", "rate_limit": 100},
            "directory_scan_result": None,
            "final_response": None,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        with patch("app.nodes.recon_nodes.directory_scan.DirsearchWrapper") as mock_wrapper_cls:
            mock_wrapper = MagicMock()
            mock_wrapper.scan.return_value = mock_scan_output
            mock_wrapper_cls.return_value = mock_wrapper

            result = directory_scan_node(state)

            assert result["directory_scan_result"]["success"] is False
            assert "超时" in result["directory_scan_result"]["error"]


class TestDirectoryScanNodeNoFinalResponse:
    """测试 Directory Scan Node 不生成 final_response"""

    def test_node_does_not_write_final_response(self):
        """
        Given: 正常扫描执行
        When: directory_scan_node 返回状态
        Then: final_response 应为 None（由 Aggregator 统一生成）
        """
        from app.nodes.recon_nodes.directory_scan import directory_scan_node

        mock_scan_output: DirectoryScanOutput = {
            "success": True, "error": None, "results": [], "scan_time": 1.0, "total_found": 0,
        }

        state: WorkflowState = {
            "messages": [],
            "intent": "security",
            "target_asset": "example.com",
            "session_id": "test-007",
            "authorized": True,
            "recon_plan": [],
            "selected_tools": None,
            "scan_config": {"timeout": 300, "max_depth": 3, "scan_mode": "normal", "rate_limit": 100},
            "directory_scan_result": None,
            "final_response": None,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        with patch("app.nodes.recon_nodes.directory_scan.DirsearchWrapper") as mock_wrapper_cls:
            mock_wrapper = MagicMock()
            mock_wrapper.scan.return_value = mock_scan_output
            mock_wrapper_cls.return_value = mock_wrapper

            result = directory_scan_node(state)

            assert "final_response" not in result


class TestEnsureUrlProtocol:
    """测试URL协议补全"""

    def test_url_without_protocol_adds_https(self):
        """
        Given: 目标资产不含协议前缀
        When: 调用 _ensure_url_protocol
        Then: 应自动添加 https:// 前缀
        """
        from app.nodes.recon_nodes.directory_scan import _ensure_url_protocol

        assert _ensure_url_protocol("example.com") == "https://example.com"
        assert _ensure_url_protocol("sub.example.edu.cn") == "https://sub.example.edu.cn"

    def test_url_with_http_preserved(self):
        """
        Given: 目标资产已含 http:// 前缀
        When: 调用 _ensure_url_protocol
        Then: 应保持原样
        """
        from app.nodes.recon_nodes.directory_scan import _ensure_url_protocol

        assert _ensure_url_protocol("http://example.com") == "http://example.com"

    def test_url_with_https_preserved(self):
        """
        Given: 目标资产已含 https:// 前缀
        When: 调用 _ensure_url_protocol
        Then: 应保持原样
        """
        from app.nodes.recon_nodes.directory_scan import _ensure_url_protocol

        assert _ensure_url_protocol("https://example.com") == "https://example.com"


class TestNormalizeParameters:
    """测试参数标准化"""

    def test_camel_case_parameters_pass_through(self):
        """
        Given: 驼峰命名的参数
        When: 调用 _normalize_parameters
        Then: 应原样传递
        """
        from app.nodes.recon_nodes.directory_scan import _normalize_parameters

        params = {"extensions": ["php", "html"], "threads": 10, "follow_redirects": True}
        result = _normalize_parameters(params)

        assert result["extensions"] == ["php", "html"]
        assert result["threads"] == 10
        assert result["follow_redirects"] is True

    def test_cli_style_parameters_mapped(self):
        """
        Given: CLI风格的参数（如 exclude_status_codes, follow-redirects）
        When: 调用 _normalize_parameters
        Then: 应映射为驼峰命名
        """
        from app.nodes.recon_nodes.directory_scan import _normalize_parameters

        params = {
            "exclude_status_codes": [404, 403],
            "follow-redirects": True,
            "random-agent": True,
        }
        result = _normalize_parameters(params)

        assert result["exclude_status_codes"] == [404, 403]
        assert result["follow_redirects"] is True
        assert result["random_agent"] is True

    def test_dash_prefixed_cli_parameters_mapped(self):
        """
        Given: LLM返回带前导横线的CLI风格参数（如 -u, -t, -w, -R, -timeout）
        When: 调用 _normalize_parameters
        Then: 应正确映射为内部键名
        """
        from app.nodes.recon_nodes.directory_scan import _normalize_parameters

        params = {
            "-u": "http://example.com",
            "-t": 10,
            "-w": "common.txt",
            "-R": 3,
            "-timeout": 90,
            "-e": "php,html",
        }
        result = _normalize_parameters(params)

        assert result["url"] == "http://example.com"
        assert result["threads"] == 10
        assert result["wordlist"] == "common.txt"
        assert result["max_depth"] == 3
        assert result["timeout"] == 90
        assert result["extensions"] == ["php", "html"]

    def test_double_dash_prefixed_parameters_mapped(self):
        """
        Given: LLM返回双横线前缀的CLI参数（如 --timeout, --follow-redirects）
        When: 调用 _normalize_parameters
        Then: 应正确映射
        """
        from app.nodes.recon_nodes.directory_scan import _normalize_parameters

        params = {
            "--timeout": 30,
            "--follow-redirects": True,
            "--random-agent": True,
            "--exclude-status-codes": [404, 403],
        }
        result = _normalize_parameters(params)

        assert result["timeout"] == 30
        assert result["follow_redirects"] is True
        assert result["random_agent"] is True
        assert result["exclude_status_codes"] == [404, 403]

    def test_string_extensions_converted_to_list(self):
        """
        Given: extensions 为逗号分隔字符串
        When: 调用 _normalize_parameters
        Then: 应转换为列表
        """
        from app.nodes.recon_nodes.directory_scan import _normalize_parameters

        params = {"extensions": "php,html,js"}
        result = _normalize_parameters(params)

        assert result["extensions"] == ["php", "html", "js"]

    def test_invalid_threads_removed(self):
        """
        Given: threads 为非数字字符串
        When: 调用 _normalize_parameters
        Then: 应移除该参数
        """
        from app.nodes.recon_nodes.directory_scan import _normalize_parameters

        params = {"threads": "abc"}
        result = _normalize_parameters(params)

        assert "threads" not in result

    def test_url_protocol_added_in_scan(self):
        """
        Given: target_asset 不含协议前缀
        When: 执行 directory_scan_node
        Then: 传给 wrapper.scan 的 target_url 应包含 https://
        """
        from app.nodes.recon_nodes.directory_scan import directory_scan_node

        mock_scan_output: DirectoryScanOutput = {
            "success": True, "error": None, "results": [], "scan_time": 1.0, "total_found": 0,
        }

        state: WorkflowState = {
            "messages": [],
            "intent": "security",
            "target_asset": "challenge.ctf.show",
            "session_id": "test-url-proto",
            "authorized": True,
            "recon_plan": [],
            "selected_tools": None,
            "scan_config": {"timeout": 60, "max_depth": 1, "scan_mode": "quick", "rate_limit": 100},
            "directory_scan_result": None,
            "final_response": None,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        with patch("app.nodes.recon_nodes.directory_scan.DirsearchWrapper") as mock_wrapper_cls:
            mock_wrapper = MagicMock()
            mock_wrapper.scan.return_value = mock_scan_output
            mock_wrapper_cls.return_value = mock_wrapper

            directory_scan_node(state)

            call_kwargs = mock_wrapper.scan.call_args
            assert call_kwargs.kwargs["target_url"] == "https://challenge.ctf.show"

    def test_llm_url_parameter_overrides_target_asset(self):
        """
        Given: LLM参数中包含 -u/url 指定了完整URL
        When: 执行 directory_scan_node
        Then: 应优先使用LLM参数中的URL，而非target_asset
        """
        from app.nodes.recon_nodes.directory_scan import directory_scan_node

        mock_scan_output: DirectoryScanOutput = {
            "success": True, "error": None, "results": [], "scan_time": 1.0, "total_found": 0,
        }

        state: WorkflowState = {
            "messages": [],
            "intent": "security",
            "target_asset": "challenge.ctf.show",
            "session_id": "test-llm-url",
            "authorized": True,
            "recon_plan": [],
            "selected_tools": [{"name": "dirsearch", "task_type": "directory_scan", "parameters": {"-u": "http://challenge.ctf.show", "-t": 10, "-R": 3, "-timeout": 90}}],
            "scan_config": {"timeout": 60, "max_depth": 1, "scan_mode": "quick", "rate_limit": 100},
            "directory_scan_result": None,
            "final_response": None,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        with patch("app.nodes.recon_nodes.directory_scan.DirsearchWrapper") as mock_wrapper_cls:
            mock_wrapper = MagicMock()
            mock_wrapper.scan.return_value = mock_scan_output
            mock_wrapper_cls.return_value = mock_wrapper

            directory_scan_node(state)

            call_kwargs = mock_wrapper.scan.call_args
            assert call_kwargs.kwargs["target_url"] == "http://challenge.ctf.show"
            assert call_kwargs.kwargs["threads"] == 10
            assert call_kwargs.kwargs["max_depth"] == 3
            assert call_kwargs.kwargs["timeout"] == 90

    def test_exclude_status_codes_passed_to_wrapper(self):
        """
        Given: selected_tools 包含 exclude_status_codes 参数
        When: 执行 directory_scan_node
        Then: 应将排除状态码传递给 DirsearchWrapper.scan
        """
        from app.nodes.recon_nodes.directory_scan import directory_scan_node

        mock_scan_output: DirectoryScanOutput = {
            "success": True, "error": None, "results": [], "scan_time": 1.0, "total_found": 0,
        }

        state: WorkflowState = {
            "messages": [],
            "intent": "security",
            "target_asset": "example.com",
            "session_id": "test-exclude",
            "authorized": True,
            "recon_plan": [],
            "selected_tools": [{"name": "dirsearch", "task_type": "directory_scan", "parameters": {"exclude_status_codes": [404, 403, 500], "follow_redirects": True, "random_agent": True}}],
            "scan_config": {"timeout": 60, "max_depth": 1, "scan_mode": "quick", "rate_limit": 100},
            "directory_scan_result": None,
            "final_response": None,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        with patch("app.nodes.recon_nodes.directory_scan.DirsearchWrapper") as mock_wrapper_cls:
            mock_wrapper = MagicMock()
            mock_wrapper.scan.return_value = mock_scan_output
            mock_wrapper_cls.return_value = mock_wrapper

            directory_scan_node(state)

            call_kwargs = mock_wrapper.scan.call_args
            assert call_kwargs.kwargs["exclude_status_codes"] == [404, 403, 500]
            assert call_kwargs.kwargs["follow_redirects"] is True
            assert call_kwargs.kwargs["random_agent"] is True
