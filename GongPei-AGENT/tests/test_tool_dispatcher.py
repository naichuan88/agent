"""
深度扫描工具调度节点测试模块

测试 tool_dispatcher_node 的核心功能：
- deep_scan_type 为 httpx 时调用 HttpxWrapper
- deep_scan_type 为 httpx_deep 时调用 HttpxWrapper
- deep_scan_type 为 directory 或未指定时调用 DirsearchWrapper（向后兼容）
- 空 scan_params 时返回空结果
- 工具执行异常时存入错误信息
- mode 参数映射
"""

from unittest.mock import MagicMock, patch

from langchain_core.messages import SystemMessage

from app.nodes.recon_nodes.tool_dispatcher import _mapScanMode, tool_dispatcher_node
from app.nodes.state import WorkflowState


def _run_node(state):
    """消费生成器节点，返回最后一个 yield（即实际结果）"""
    last = None
    for item in tool_dispatcher_node(state):
        last = item
    return last


def _buildState(**overrides) -> WorkflowState:
    """构建测试用 WorkflowState"""
    base: WorkflowState = {
        "messages": [],
        "intent": "security",
        "target_asset": "example.edu.cn",
        "session_id": "test-session-001",
        "authorized": True,
        "recon_plan": None,
        "selected_tools": None,
        "scan_config": None,
        "directory_scan_result": None,
        "final_response": None,
        "deep_scan_needed": True,
        "deep_scan_results": None,
        "recon_results": None,
        "scan_params": None,
        "tool_logs": None,
    }
    base.update(overrides)
    return base


class TestMapScanMode:
    """测试扫描模式映射"""

    def test_aggressive映射为deep(self):
        """
        Given: mode 为 aggressive
        When: 调用 _mapScanMode
        Then: 返回 deep
        """
        assert _mapScanMode("aggressive") == "deep"

    def test_normal保持不变(self):
        """
        Given: mode 为 normal
        When: 调用 _mapScanMode
        Then: 返回 normal
        """
        assert _mapScanMode("normal") == "normal"

    def test_quick保持不变(self):
        """
        Given: mode 为 quick
        When: 调用 _mapScanMode
        Then: 返回 quick
        """
        assert _mapScanMode("quick") == "quick"


class TestToolDispatcherHttpx:
    """测试 deep_scan_type 为 httpx 时的深度HTTP探测"""

    @patch("app.nodes.recon_nodes.tool_dispatcher.HttpxWrapper")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_result")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_start")
    def test_httpx类型调用HttpxWrapper(self, mockStart, mockResult, mockWrapperClass):
        """
        Given: deep_scan_type 为 httpx
        When: 调用 tool_dispatcher_node
        Then: 调用 HttpxWrapper.scan 并将结果存入 httpx_deep
        """
        mockWrapper = MagicMock()
        mockScanResult = {
            "success": True,
            "results": [{"url": "https://example.edu.cn", "status_code": 200}],
            "count": 1,
            "scan_time": 3.0,
        }
        mockWrapper.scan.return_value = mockScanResult
        mockWrapperClass.return_value = mockWrapper

        state = _buildState(
            scan_params={"deep_scan_type": "httpx", "targets": ["https://example.edu.cn"]}
        )

        result = _run_node(state)

        mockWrapper.scan.assert_called_once_with(targets=["https://example.edu.cn"])
        assert result["deep_scan_results"]["httpx_deep"] == mockScanResult

    @patch("app.nodes.recon_nodes.tool_dispatcher.HttpxWrapper")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_result")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_start")
    def test_httpx_deep类型调用HttpxWrapper(self, mockStart, mockResult, mockWrapperClass):
        """
        Given: deep_scan_type 为 httpx_deep
        When: 调用 tool_dispatcher_node
        Then: 调用 HttpxWrapper.scan 并将结果存入 httpx_deep
        """
        mockWrapper = MagicMock()
        mockScanResult = {
            "success": True,
            "results": [{"url": "https://example.edu.cn", "status_code": 200}],
            "count": 1,
            "scan_time": 2.5,
        }
        mockWrapper.scan.return_value = mockScanResult
        mockWrapperClass.return_value = mockWrapper

        state = _buildState(
            scan_params={"deep_scan_type": "httpx_deep"}
        )

        result = _run_node(state)

        mockWrapper.scan.assert_called_once_with(targets=["https://example.edu.cn"])
        assert result["deep_scan_results"]["httpx_deep"] == mockScanResult

    @patch("app.nodes.recon_nodes.tool_dispatcher.HttpxWrapper")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_result")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_start")
    def test_httpx无targets时使用targetUrl(self, mockStart, mockResult, mockWrapperClass):
        """
        Given: deep_scan_type 为 httpx 且未指定 targets
        When: 调用 tool_dispatcher_node
        Then: 使用 targetUrl 作为默认 targets
        """
        mockWrapper = MagicMock()
        mockScanResult = {"success": True, "results": [], "count": 0, "scan_time": 1.0}
        mockWrapper.scan.return_value = mockScanResult
        mockWrapperClass.return_value = mockWrapper

        state = _buildState(
            scan_params={"deep_scan_type": "httpx"}
        )

        _run_node(state)

        mockWrapper.scan.assert_called_once_with(targets=["https://example.edu.cn"])

    @patch("app.nodes.recon_nodes.tool_dispatcher.HttpxWrapper")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_result")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_start")
    def test_httpx异常存入错误信息(self, mockStart, mockResult, mockWrapperClass):
        """
        Given: HttpxWrapper.scan 抛出异常
        When: 调用 tool_dispatcher_node
        Then: deep_scan_results.httpx_deep 中存入错误信息
        """
        mockWrapper = MagicMock()
        mockWrapper.scan.side_effect = RuntimeError("探测进程崩溃")
        mockWrapperClass.return_value = mockWrapper

        state = _buildState(
            scan_params={"deep_scan_type": "httpx"}
        )

        result = _run_node(state)

        assert "error" in result["deep_scan_results"]["httpx_deep"]
        assert "HTTP探测执行异常" in result["deep_scan_results"]["httpx_deep"]["error"]

    @patch("app.nodes.recon_nodes.tool_dispatcher.HttpxWrapper")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_result")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_start")
    def test_httpx记录日志(self, mockStart, mockResult, mockWrapperClass):
        """
        Given: deep_scan_type 为 httpx
        When: 调用 tool_dispatcher_node
        Then: tool_logs 中记录深度HTTP探测日志
        """
        mockWrapper = MagicMock()
        mockScanResult = {"success": True, "results": [], "count": 0, "scan_time": 1.0}
        mockWrapper.scan.return_value = mockScanResult
        mockWrapperClass.return_value = mockWrapper

        state = _buildState(
            scan_params={"deep_scan_type": "httpx"},
            tool_logs=None,
        )

        result = _run_node(state)

        assert len(result["tool_logs"]) == 1
        assert result["tool_logs"][0]["tool_name"] == "深度HTTP探测"


class TestToolDispatcherDirectory:
    """测试 deep_scan_type 为 directory 或未指定时的目录扫描"""

    @patch("app.nodes.recon_nodes.tool_dispatcher.DirsearchWrapper")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_result")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_start")
    def test正常执行目录扫描(self, mockStart, mockResult, mockWrapperClass):
        """
        Given: scan_params 包含 depth、mode、target_paths，未指定 deep_scan_type
        When: 调用 tool_dispatcher_node
        Then: 调用 DirsearchWrapper.scan 并将结果存入 deep_scan_results
        """
        mockWrapper = MagicMock()
        mockScanResult = {
            "success": True,
            "error": None,
            "results": [],
            "scan_time": 5.0,
            "total_found": 0,
        }
        mockWrapper.scan.return_value = mockScanResult
        mockWrapperClass.return_value = mockWrapper

        state = _buildState(
            scan_params={
                "depth": 3,
                "mode": "aggressive",
                "target_paths": ["/jwglxt", "/admin"],
            }
        )

        result = _run_node(state)

        mockWrapper.scan.assert_called_once_with(
            target_url="https://example.edu.cn",
            extensions=["php", "html", "js", "bak"],
            scan_mode="deep",
            max_depth=3,
            threads=20,
            timeout=900,
        )
        assert result["deep_scan_results"]["directory_scan"] == mockScanResult
        assert result["deep_scan_results"]["target_paths"] == ["/jwglxt", "/admin"]

    @patch("app.nodes.recon_nodes.tool_dispatcher.DirsearchWrapper")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_result")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_start")
    def test_directory类型显式指定(self, mockStart, mockResult, mockWrapperClass):
        """
        Given: deep_scan_type 显式为 directory
        When: 调用 tool_dispatcher_node
        Then: 调用 DirsearchWrapper.scan
        """
        mockWrapper = MagicMock()
        mockScanResult = {"success": True, "error": None, "results": [], "scan_time": 1.0, "total_found": 0}
        mockWrapper.scan.return_value = mockScanResult
        mockWrapperClass.return_value = mockWrapper

        state = _buildState(
            scan_params={"deep_scan_type": "directory", "depth": 2, "mode": "normal"}
        )

        result = _run_node(state)

        mockWrapper.scan.assert_called_once()
        assert result["deep_scan_results"]["directory_scan"] == mockScanResult

    @patch("app.nodes.recon_nodes.tool_dispatcher.DirsearchWrapper")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_result")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_start")
    def test追加SystemMessage(self, mockStart, mockResult, mockWrapperClass):
        """
        Given: scan_params 不为空
        When: 调用 tool_dispatcher_node
        Then: messages 中追加 [深度扫描] 正在执行深度扫描... 的 SystemMessage
        """
        mockWrapper = MagicMock()
        mockWrapper.scan.return_value = {"success": True, "error": None, "results": [], "scan_time": 1.0, "total_found": 0}
        mockWrapperClass.return_value = mockWrapper

        state = _buildState(scan_params={"depth": 2, "mode": "normal"})

        result = _run_node(state)

        assert len(result["messages"]) == 1
        assert isinstance(result["messages"][0], SystemMessage)
        assert result["messages"][0].content == "[深度扫描] 正在执行深度扫描..."

    @patch("app.nodes.recon_nodes.tool_dispatcher.DirsearchWrapper")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_result")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_start")
    def test目标URL自动补充协议(self, mockStart, mockResult, mockWrapperClass):
        """
        Given: target_asset 不含协议前缀
        When: 调用 tool_dispatcher_node
        Then: 自动补充 https:// 前缀
        """
        mockWrapper = MagicMock()
        mockWrapper.scan.return_value = {"success": True, "error": None, "results": [], "scan_time": 1.0, "total_found": 0}
        mockWrapperClass.return_value = mockWrapper

        state = _buildState(
            target_asset="example.edu.cn",
            scan_params={"depth": 2, "mode": "normal"},
        )

        _run_node(state)

        callArgs = mockWrapper.scan.call_args
        assert callArgs.kwargs["target_url"] == "https://example.edu.cn"

    @patch("app.nodes.recon_nodes.tool_dispatcher.DirsearchWrapper")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_result")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_start")
    def test目标URL已有协议不重复添加(self, mockStart, mockResult, mockWrapperClass):
        """
        Given: target_asset 已包含 https://
        When: 调用 tool_dispatcher_node
        Then: 不重复添加协议前缀
        """
        mockWrapper = MagicMock()
        mockWrapper.scan.return_value = {"success": True, "error": None, "results": [], "scan_time": 1.0, "total_found": 0}
        mockWrapperClass.return_value = mockWrapper

        state = _buildState(
            target_asset="https://example.edu.cn",
            scan_params={"depth": 2, "mode": "normal"},
        )

        _run_node(state)

        callArgs = mockWrapper.scan.call_args
        assert callArgs.kwargs["target_url"] == "https://example.edu.cn"

    @patch("app.nodes.recon_nodes.tool_dispatcher.DirsearchWrapper")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_result")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_start")
    def test目录扫描记录日志(self, mockStart, mockResult, mockWrapperClass):
        """
        Given: deep_scan_type 为 directory 或未指定
        When: 调用 tool_dispatcher_node
        Then: tool_logs 中记录目录扫描日志
        """
        mockWrapper = MagicMock()
        mockScanResult = {"success": True, "error": None, "results": [], "scan_time": 1.0, "total_found": 0}
        mockWrapper.scan.return_value = mockScanResult
        mockWrapperClass.return_value = mockWrapper

        state = _buildState(
            scan_params={"depth": 2, "mode": "normal"},
            tool_logs=None,
        )

        result = _run_node(state)

        assert len(result["tool_logs"]) == 1
        assert result["tool_logs"][0]["tool_name"] == "目录扫描"


class TestToolDispatcherNodeEmptyParams:
    """测试空 scan_params 时的行为"""

    def test_scan_params为None返回空结果(self):
        """
        Given: scan_params 为 None
        When: 调用 tool_dispatcher_node
        Then: 返回空 deep_scan_results 和空 messages
        """
        state = _buildState(scan_params=None)

        result = _run_node(state)

        assert result["deep_scan_results"] == {}
        assert result["messages"] == []
        assert result["tool_logs"] == []

    def test_scan_params为空字典返回空结果(self):
        """
        Given: scan_params 为空字典
        When: 调用 tool_dispatcher_node
        Then: 返回空 deep_scan_results 和空 messages
        """
        state = _buildState(scan_params={})

        result = _run_node(state)

        assert result["deep_scan_results"] == {}
        assert result["messages"] == []
        assert result["tool_logs"] == []

    def test目标资产为空时存入错误信息(self):
        """
        Given: scan_params 不为空但 target_asset 为空
        When: 调用 tool_dispatcher_node
        Then: deep_scan_results 中存入错误信息
        """
        state = _buildState(target_asset="", scan_params={"depth": 3, "mode": "aggressive"})

        result = _run_node(state)

        assert "error" in result["deep_scan_results"]["directory_scan"]
        assert "目标资产为空" in result["deep_scan_results"]["directory_scan"]["error"]


class TestToolDispatcherNodeException:
    """测试工具执行异常时的行为"""

    @patch("app.nodes.recon_nodes.tool_dispatcher.DirsearchWrapper")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_result")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_start")
    def test工具初始化异常存入错误信息(self, mockStart, mockResult, mockWrapperClass):
        """
        Given: DirsearchWrapper 初始化抛出异常
        When: 调用 tool_dispatcher_node
        Then: deep_scan_results 中存入错误信息，不抛出异常
        """
        mockWrapperClass.side_effect = FileNotFoundError("工具不存在")

        state = _buildState(scan_params={"depth": 3, "mode": "aggressive"})

        result = _run_node(state)

        assert "error" in result["deep_scan_results"]["directory_scan"]
        assert "目录扫描执行异常" in result["deep_scan_results"]["directory_scan"]["error"]

    @patch("app.nodes.recon_nodes.tool_dispatcher.DirsearchWrapper")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_result")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_start")
    def test工具scan方法异常存入错误信息(self, mockStart, mockResult, mockWrapperClass):
        """
        Given: DirsearchWrapper.scan 抛出异常
        When: 调用 tool_dispatcher_node
        Then: deep_scan_results 中存入错误信息，不抛出异常
        """
        mockWrapper = MagicMock()
        mockWrapper.scan.side_effect = RuntimeError("扫描进程崩溃")
        mockWrapperClass.return_value = mockWrapper

        state = _buildState(scan_params={"depth": 3, "mode": "aggressive"})

        result = _run_node(state)

        assert "error" in result["deep_scan_results"]["directory_scan"]
        assert "目录扫描执行异常" in result["deep_scan_results"]["directory_scan"]["error"]
        assert "扫描进程崩溃" in result["deep_scan_results"]["directory_scan"]["error"]

    @patch("app.nodes.recon_nodes.tool_dispatcher.DirsearchWrapper")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_result")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_start")
    def test异常时仍记录target_paths(self, mockStart, mockResult, mockWrapperClass):
        """
        Given: 工具执行异常且 scan_params 包含 target_paths
        When: 调用 tool_dispatcher_node
        Then: deep_scan_results 中仍记录 target_paths
        """
        mockWrapper = MagicMock()
        mockWrapper.scan.side_effect = RuntimeError("扫描失败")
        mockWrapperClass.return_value = mockWrapper

        state = _buildState(
            scan_params={"depth": 3, "mode": "aggressive", "target_paths": ["/admin"]},
        )

        result = _run_node(state)

        assert result["deep_scan_results"]["target_paths"] == ["/admin"]


class TestToolDispatcherSpiderfoot:
    """测试 deep_scan_type 为 spiderfoot 时的被动OSINT收集"""

    @patch("app.nodes.recon_nodes.tool_dispatcher.SpiderFootWrapper")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_result")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_start")
    def test_spiderfoot类型调用SpiderFootWrapper(self, mockStart, mockResult, mockWrapperClass):
        """
        Given: deep_scan_type 为 spiderfoot
        When: 调用 tool_dispatcher_node
        Then: 调用 SpiderFootWrapper.scan 并将结果存入 spiderfoot
        """
        mockWrapper = MagicMock()
        mockScanResult = {
            "success": True,
            "results": [{"type": "EMAIL", "data": "admin@example.edu.cn"}],
            "count": 1,
            "scan_time": 30.0,
        }
        mockWrapper.scan.return_value = mockScanResult
        mockWrapperClass.return_value = mockWrapper

        state = _buildState(
            scan_params={"deep_scan_type": "spiderfoot", "target": "example.edu.cn"}
        )

        result = _run_node(state)

        mockWrapper.scan.assert_called_once_with(target="example.edu.cn")
        assert result["deep_scan_results"]["spiderfoot"] == mockScanResult

    @patch("app.nodes.recon_nodes.tool_dispatcher.SpiderFootWrapper")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_result")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_start")
    def test_spiderfoot无target时使用targetAsset(self, mockStart, mockResult, mockWrapperClass):
        """
        Given: deep_scan_type 为 spiderfoot 且未指定 target
        When: 调用 tool_dispatcher_node
        Then: 使用 target_asset 作为默认 target
        """
        mockWrapper = MagicMock()
        mockScanResult = {"success": True, "results": [], "count": 0, "scan_time": 10.0}
        mockWrapper.scan.return_value = mockScanResult
        mockWrapperClass.return_value = mockWrapper

        state = _buildState(
            scan_params={"deep_scan_type": "spiderfoot"}
        )

        _run_node(state)

        mockWrapper.scan.assert_called_once_with(target="example.edu.cn")

    @patch("app.nodes.recon_nodes.tool_dispatcher.SpiderFootWrapper")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_result")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_start")
    def test_spiderfoot异常存入错误信息(self, mockStart, mockResult, mockWrapperClass):
        """
        Given: SpiderFootWrapper.scan 抛出异常
        When: 调用 tool_dispatcher_node
        Then: deep_scan_results.spiderfoot 中存入错误信息
        """
        mockWrapper = MagicMock()
        mockWrapper.scan.side_effect = RuntimeError("SpiderFoot进程崩溃")
        mockWrapperClass.return_value = mockWrapper

        state = _buildState(
            scan_params={"deep_scan_type": "spiderfoot"}
        )

        result = _run_node(state)

        assert "error" in result["deep_scan_results"]["spiderfoot"]
        assert "OSINT收集执行异常" in result["deep_scan_results"]["spiderfoot"]["error"]

    @patch("app.nodes.recon_nodes.tool_dispatcher.SpiderFootWrapper")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_result")
    @patch("app.nodes.recon_nodes.tool_dispatcher.print_tool_start")
    def test_spiderfoot记录日志(self, mockStart, mockResult, mockWrapperClass):
        """
        Given: deep_scan_type 为 spiderfoot
        When: 调用 tool_dispatcher_node
        Then: tool_logs 中记录被动OSINT收集日志
        """
        mockWrapper = MagicMock()
        mockScanResult = {"success": True, "results": [], "count": 0, "scan_time": 10.0}
        mockWrapper.scan.return_value = mockScanResult
        mockWrapperClass.return_value = mockWrapper

        state = _buildState(
            scan_params={"deep_scan_type": "spiderfoot"},
            tool_logs=None,
        )

        result = _run_node(state)

        assert len(result["tool_logs"]) == 1
        assert result["tool_logs"][0]["tool_name"] == "被动OSINT收集"
