"""
状态定义扩展测试模块

测试 ReconTask、ScanConfig、SelectedTool 和 WorkflowState 扩展字段
"""

from langchain_core.messages import HumanMessage

from app.nodes.models import ReconTask, ScanConfig, SelectedTool
from app.nodes.state import WorkflowState


class TestReconTaskType:
    """测试 ReconTask 类型定义"""

    def test_recon_task_creation(self):
        """
        Given: 创建一个信息收集任务
        When: 定义任务各字段
        Then: 任务包含所有必需字段
        """
        task: ReconTask = {
            "task_type": "directory_scan",
            "enabled": True,
            "priority": 1,
            "description": "敏感目录扫描",
        }

        assert task["task_type"] == "directory_scan"
        assert task["enabled"] is True
        assert task["priority"] == 1
        assert task["description"] == "敏感目录扫描"

    def test_recon_task_all_types(self):
        """
        Given: 测试所有任务类型
        When: 创建不同类型的任务
        Then: 所有类型都能正确创建
        """
        valid_types = [
            "directory_scan",
            "subdomain_enum",
            "whois_lookup",
            "ip_info",
            "port_scan",
        ]

        for task_type in valid_types:
            task: ReconTask = {
                "task_type": task_type,
                "enabled": True,
                "priority": 3,
                "description": f"测试任务: {task_type}",
            }
            assert task["task_type"] == task_type

    def test_recon_task_disabled(self):
        """
        Given: 创建一个禁用的任务
        When: enabled 设为 False
        Then: 任务状态为禁用
        """
        task: ReconTask = {
            "task_type": "port_scan",
            "enabled": False,
            "priority": 5,
            "description": "端口扫描（已禁用）",
        }

        assert task["enabled"] is False


class TestScanConfigType:
    """测试 ScanConfig 类型定义"""

    def test_scan_config_creation(self):
        """
        Given: 创建扫描配置
        When: 定义配置各字段
        Then: 配置包含所有必需字段
        """
        config: ScanConfig = {
            "timeout": 300,
            "max_depth": 3,
            "scan_mode": "normal",
            "rate_limit": 100,
        }

        assert config["timeout"] == 300
        assert config["max_depth"] == 3
        assert config["scan_mode"] == "normal"
        assert config["rate_limit"] == 100

    def test_scan_mode_quick(self):
        """
        Given: 创建快速扫描配置
        When: scan_mode 设为 quick
        Then: 配置正确保存
        """
        config: ScanConfig = {
            "timeout": 60,
            "max_depth": 1,
            "scan_mode": "quick",
            "rate_limit": 200,
        }

        assert config["scan_mode"] == "quick"

    def test_scan_mode_deep(self):
        """
        Given: 创建深度扫描配置
        When: scan_mode 设为 deep
        Then: 配置正确保存
        """
        config: ScanConfig = {
            "timeout": 600,
            "max_depth": 5,
            "scan_mode": "deep",
            "rate_limit": 50,
        }

        assert config["scan_mode"] == "deep"


class TestSelectedToolType:
    """测试 SelectedTool 类型定义"""

    def test_selected_tool_creation(self):
        """
        Given: 创建选定的工具
        When: 定义工具名称、任务类型和参数
        Then: 工具包含所有必需字段
        """
        tool: SelectedTool = {
            "name": "dirsearch",
            "task_type": "directory_scan",
            "parameters": {
                "wordlist": "common.txt",
                "threads": 10,
                "extensions": [".php", ".html"],
            },
        }

        assert tool["name"] == "dirsearch"
        assert tool["task_type"] == "directory_scan"
        assert tool["parameters"]["wordlist"] == "common.txt"
        assert tool["parameters"]["threads"] == 10

    def test_selected_tool_empty_parameters(self):
        """
        Given: 创建无参数的工具
        When: parameters 为空字典
        Then: 工具正确创建
        """
        tool: SelectedTool = {
            "name": "whois",
            "task_type": "whois_lookup",
            "parameters": {},
        }

        assert tool["name"] == "whois"
        assert tool["parameters"] == {}


class TestWorkflowStateExtension:
    """测试 WorkflowState 扩展字段"""

    def test_workflow_state_with_recon_fields(self):
        """
        Given: 创建包含信息收集字段的工作流状态
        When: 定义所有字段
        Then: 状态包含扩展字段
        """
        state: WorkflowState = {
            "messages": [HumanMessage(content="扫描 example.com")],
            "intent": "security",
            "target_asset": "example.com",
            "session_id": "test-session-001",
            "authorized": True,
            "recon_plan": [
                {
                    "task_type": "directory_scan",
                    "enabled": True,
                    "priority": 1,
                    "description": "敏感目录扫描",
                }
            ],
            "selected_tools": [
                {
                    "name": "dirsearch",
                    "task_type": "directory_scan",
                    "parameters": {},
                }
            ],
            "scan_config": {
                "timeout": 300,
                "max_depth": 3,
                "scan_mode": "normal",
                "rate_limit": 100,
            },
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        assert state["intent"] == "security"
        assert state["target_asset"] == "example.com"
        assert state["authorized"] is True
        assert state["recon_plan"] is not None
        assert len(state["recon_plan"]) == 1
        assert state["selected_tools"] is not None
        assert state["scan_config"] is not None
        assert state["deep_scan_needed"] is False
        assert state["deep_scan_results"] is None
        assert state["recon_results"] is None
        assert state["scan_params"] is None

    def test_workflow_state_with_null_recon_fields(self):
        """
        Given: 创建不包含信息收集数据的工作流状态
        When: recon_plan、selected_tools、scan_config 为 None
        Then: 状态正确创建
        """
        state: WorkflowState = {
            "messages": [HumanMessage(content="你好")],
            "intent": "general",
            "target_asset": None,
            "session_id": "test-session-002",
            "authorized": False,
            "recon_plan": None,
            "selected_tools": None,
            "scan_config": None,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        assert state["intent"] == "general"
        assert state["recon_plan"] is None
        assert state["selected_tools"] is None
        assert state["scan_config"] is None

    def test_workflow_state_multiple_recon_tasks(self):
        """
        Given: 创建包含多个信息收集任务的工作流状态
        When: recon_plan 包含多个任务
        Then: 所有任务正确保存
        """
        state: WorkflowState = {
            "messages": [HumanMessage(content="扫描 test.edu.cn")],
            "intent": "security",
            "target_asset": "test.edu.cn",
            "session_id": "test-session-003",
            "authorized": True,
            "recon_plan": [
                {
                    "task_type": "directory_scan",
                    "enabled": True,
                    "priority": 1,
                    "description": "敏感目录扫描",
                },
                {
                    "task_type": "subdomain_enum",
                    "enabled": True,
                    "priority": 2,
                    "description": "子域名收集",
                },
                {
                    "task_type": "whois_lookup",
                    "enabled": True,
                    "priority": 3,
                    "description": "WHOIS信息查询",
                },
            ],
            "selected_tools": [
                {
                    "name": "dirsearch",
                    "task_type": "directory_scan",
                    "parameters": {},
                },
                {
                    "name": "subfinder",
                    "task_type": "subdomain_enum",
                    "parameters": {},
                },
            ],
            "scan_config": {
                "timeout": 300,
                "max_depth": 3,
                "scan_mode": "normal",
                "rate_limit": 100,
            },
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        assert len(state["recon_plan"]) == 3
        assert len(state["selected_tools"]) == 2

    def test_workflow_state_backward_compatibility(self):
        """
        Given: 使用原有字段创建状态
        When: 不提供扩展字段
        Then: 状态类型仍然兼容（TypedDict 不强制字段）
        """
        state: WorkflowState = {
            "messages": [HumanMessage(content="测试")],
            "intent": "unknown",
            "target_asset": None,
            "session_id": "test-session-004",
            "authorized": False,
            "recon_plan": None,
            "selected_tools": None,
            "scan_config": None,
            "deep_scan_needed": False,
            "deep_scan_results": None,
            "recon_results": None,
            "scan_params": None,
        }

        assert state["intent"] == "unknown"
        assert state["authorized"] is False

    def test_workflow_state_deep_scan_fields(self):
        """
        Given: 创建包含深度扫描字段的工作流状态
        When: 设置 deep_scan_needed、deep_scan_results、recon_results、scan_params
        Then: 所有新字段正确保存和访问
        """
        state: WorkflowState = {
            "messages": [],
            "intent": "security",
            "target_asset": "test.edu.cn",
            "session_id": "test-deep-scan-001",
            "authorized": True,
            "recon_plan": None,
            "selected_tools": None,
            "scan_config": None,
            "deep_scan_needed": True,
            "deep_scan_results": {"directory_scan": {"total_found": 5}},
            "recon_results": {"whois": {"registrar": "测试"}, "directory_scan": {"total_found": 3}},
            "scan_params": {"depth": 3, "mode": "aggressive", "target_paths": ["/admin"]},
        }

        assert state["deep_scan_needed"] is True
        assert state["deep_scan_results"] is not None
        assert state["deep_scan_results"]["directory_scan"]["total_found"] == 5
        assert state["recon_results"] is not None
        assert "whois" in state["recon_results"]
        assert state["scan_params"]["depth"] == 3
        assert state["scan_params"]["mode"] == "aggressive"
        assert "/admin" in state["scan_params"]["target_paths"]
