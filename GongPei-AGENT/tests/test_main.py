"""
CLI交互入口测试模块
测试 main.py 中的命令行交互功能
"""

import os
from unittest.mock import MagicMock, patch

import pytest


class TestCLI启动和欢迎信息:
    """测试CLI启动和欢迎信息显示功能"""
    
    def test_显示欢迎信息(self, capsys: pytest.CaptureFixture) -> None:
        """测试CLI启动时显示欢迎信息"""
        from main import 显示欢迎信息
        
        显示欢迎信息()
        
        captured = capsys.readouterr()
        assert "v1.4.0" in captured.out
        assert "输入 'exit' 或 'quit' 退出" in captured.out
    
    def test_显示告别信息(self, capsys: pytest.CaptureFixture) -> None:
        """测试用户退出时显示告别信息"""
        from main import 显示告别信息
        
        显示告别信息()
        
        captured = capsys.readouterr()
        assert "感谢使用" in captured.out or "再见" in captured.out

    @patch("builtins.input", side_effect=["exit"])
    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key", "OPENAI_API_BASE": "https://api.openai.com/v1", "OPENAI_MODEL": "gpt-3.5-turbo", "AUTHORIZED_ASSETS": "test.edu.cn"})
    @patch("main.SimpleAgent")
    def test_启动时自动显示资产列表(
        self, mock_agent_class: MagicMock, mock_input: MagicMock, capsys: pytest.CaptureFixture
    ) -> None:
        """
        Given: 配置了授权资产
        When: 程序启动
        Then: 自动显示授权资产列表
        """
        mock_agent = MagicMock()
        mock_agent_class.return_value = mock_agent

        from main import main

        main()

        captured = capsys.readouterr()
        assert "test.edu.cn" in captured.out
        assert "已授权" in captured.out


class Test用户输入处理:
    """测试用户输入处理功能"""
    
    def test_检测退出命令_exit(self) -> None:
        """测试输入exit命令时返回True"""
        from main import 是否退出命令
        
        assert 是否退出命令("exit") is True
        assert 是否退出命令("EXIT") is True
        assert 是否退出命令("Exit") is True
    
    def test_检测退出命令_quit(self) -> None:
        """测试输入quit命令时返回True"""
        from main import 是否退出命令
        
        assert 是否退出命令("quit") is True
        assert 是否退出命令("QUIT") is True
        assert 是否退出命令("Quit") is True
    
    def test_检测非退出命令(self) -> None:
        """测试输入非退出命令时返回False"""
        from main import 是否退出命令
        
        assert 是否退出命令("hello") is False
        assert 是否退出命令("你好") is False
        assert 是否退出命令("help") is False


class Test对话功能:
    """测试对话功能"""
    
    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"})
    @patch("main.SimpleAgent")
    def test_用户输入hello后返回响应(
        self, mock_agent_class: MagicMock, capsys: pytest.CaptureFixture
    ) -> None:
        """测试用户输入hello后AGENT返回友好响应"""
        mock_agent = MagicMock()
        mock_agent.streamInvoke.return_value = [
            {"type": "message", "content": "你好！我是GongPei-AGENT，很高兴为您服务！"}
        ]
        mock_agent_class.return_value = mock_agent

        from main import 处理用户输入

        处理用户输入("hello", "test-thread", mock_agent)

        captured = capsys.readouterr()
        assert "你好" in captured.out
    
    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"})
    def test_处理异常情况(self, capsys: pytest.CaptureFixture) -> None:
        """测试处理异常情况时不崩溃"""
        from main import 处理用户输入
        
        mock_agent = MagicMock()
        mock_agent.streamInvoke.side_effect = Exception("测试异常")
        
        处理用户输入("hello", "test-thread", mock_agent)
        
        captured = capsys.readouterr()
        assert "错误" in captured.out or "异常" in captured.out


class Test主程序流程:
    """测试主程序流程"""
    
    @patch("builtins.input", side_effect=["exit"])
    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key", "OPENAI_API_BASE": "https://api.openai.com/v1", "OPENAI_MODEL": "gpt-3.5-turbo"})
    @patch("main.SimpleAgent")
    def test_用户输入exit退出程序(
        self, mock_agent_class: MagicMock, mock_input: MagicMock, capsys: pytest.CaptureFixture
    ) -> None:
        """测试用户输入exit时程序正常退出"""
        mock_agent = MagicMock()
        mock_agent_class.return_value = mock_agent
        
        from main import main
        
        main()
        
        captured = capsys.readouterr()
        assert "GongPei" in captured.out or "GONGPEI" in captured.out
        assert "感谢使用" in captured.out or "再见" in captured.out
    
    @patch("builtins.input", side_effect=["quit"])
    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key", "OPENAI_API_BASE": "https://api.openai.com/v1", "OPENAI_MODEL": "gpt-3.5-turbo"})
    @patch("main.SimpleAgent")
    def test_用户输入quit退出程序(
        self, mock_agent_class: MagicMock, mock_input: MagicMock, capsys: pytest.CaptureFixture
    ) -> None:
        """测试用户输入quit时程序正常退出"""
        mock_agent = MagicMock()
        mock_agent_class.return_value = mock_agent
        
        from main import main
        
        main()
        
        captured = capsys.readouterr()
        assert "GongPei" in captured.out or "GONGPEI" in captured.out
        assert "感谢使用" in captured.out or "再见" in captured.out
    
    @patch("builtins.input", side_effect=["hello", "exit"])
    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key", "OPENAI_API_BASE": "https://api.openai.com/v1", "OPENAI_MODEL": "gpt-3.5-turbo"})
    @patch("main.SimpleAgent")
    def test_多轮对话流程(
        self, mock_agent_class: MagicMock, mock_input: MagicMock, capsys: pytest.CaptureFixture
    ) -> None:
        """测试多轮对话流程"""
        mock_agent = MagicMock()
        mock_agent.streamInvoke.return_value = [
            {"type": "message", "content": "你好！有什么可以帮助您的吗？"}
        ]
        mock_agent_class.return_value = mock_agent
        
        from main import main
        
        main()
        
        captured = capsys.readouterr()
        assert "GongPei" in captured.out or "GONGPEI" in captured.out
        assert "你好！有什么可以帮助您的吗？" in captured.out
        assert "感谢使用" in captured.out or "再见" in captured.out


class Test资产列表命令识别:
    """测试资产列表命令识别功能"""

    def test_识别assets命令(self) -> None:
        """
        Given: 用户输入 assets
        When: 检测是否为资产列表命令
        Then: 返回 True
        """
        from main import 是否资产列表命令

        assert 是否资产列表命令("assets") is True

    def test_识别资产列表中文命令(self) -> None:
        """
        Given: 用户输入 资产列表
        When: 检测是否为资产列表命令
        Then: 返回 True
        """
        from main import 是否资产列表命令

        assert 是否资产列表命令("资产列表") is True

    def test_大小写不敏感(self) -> None:
        """
        Given: 用户输入 ASSETS 或 Assets
        When: 检测是否为资产列表命令
        Then: 返回 True
        """
        from main import 是否资产列表命令

        assert 是否资产列表命令("ASSETS") is True
        assert 是否资产列表命令("Assets") is True

    def test_前后空格容错(self) -> None:
        """
        Given: 用户输入带空格的 assets
        When: 检测是否为资产列表命令
        Then: 返回 True
        """
        from main import 是否资产列表命令

        assert 是否资产列表命令("  assets  ") is True

    def test_非资产列表命令返回False(self) -> None:
        """
        Given: 用户输入非资产列表命令
        When: 检测是否为资产列表命令
        Then: 返回 False
        """
        from main import 是否资产列表命令

        assert 是否资产列表命令("hello") is False
        assert 是否资产列表命令("扫描漏洞") is False
        assert 是否资产列表命令("asset") is False


class Test资产列表显示:
    """测试资产列表显示功能"""

    @patch.dict(os.environ, {"AUTHORIZED_ASSETS": "example.edu.cn,*.test.edu.cn,192.168.1.0/24"})
    def test_彩色模式显示授权资产(self, capsys: pytest.CaptureFixture) -> None:
        """
        Given: 配置了授权资产列表
        When: 以彩色模式调用显示资产列表
        Then: 已授权资产以黄色高亮显示，包含资产名和类型
        """
        from main import 显示资产列表

        显示资产列表(use_color=True)

        captured = capsys.readouterr()
        assert "example.edu.cn" in captured.out
        assert "*.test.edu.cn" in captured.out
        assert "192.168.1.0/24" in captured.out
        assert "域名" in captured.out
        assert "通配符域名" in captured.out
        assert "CIDR" in captured.out

    @patch.dict(os.environ, {"AUTHORIZED_ASSETS": "example.edu.cn,*.test.edu.cn,192.168.1.0/24"})
    def test_纯文本模式显示授权资产(self, capsys: pytest.CaptureFixture) -> None:
        """
        Given: 配置了授权资产列表
        When: 以纯文本模式调用显示资产列表
        Then: 已授权资产以★标记显示，不含ANSI颜色代码
        """
        from main import 显示资产列表

        显示资产列表(use_color=False)

        captured = capsys.readouterr()
        assert "example.edu.cn" in captured.out
        assert "★ 已授权" in captured.out
        assert "\033[" not in captured.out

    @patch.dict(os.environ, {"AUTHORIZED_ASSETS": ""}, clear=False)
    def test_无授权资产时显示提示(self, capsys: pytest.CaptureFixture) -> None:
        """
        Given: 未配置授权资产
        When: 调用显示资产列表
        Then: 显示未配置提示信息
        """
        from main import 显示资产列表

        显示资产列表()

        captured = capsys.readouterr()
        assert "未配置" in captured.out or "AUTHORIZED_ASSETS" in captured.out

    @patch.dict(os.environ, {"AUTHORIZED_ASSETS": "10.0.0.1"})
    def test_单IP资产显示(self, capsys: pytest.CaptureFixture) -> None:
        """
        Given: 配置了单个IP授权资产
        When: 调用显示资产列表
        Then: 正确显示IP地址和类型
        """
        from main import 显示资产列表

        显示资产列表(use_color=False)

        captured = capsys.readouterr()
        assert "10.0.0.1" in captured.out
        assert "IP" in captured.out

    @patch.dict(os.environ, {"AUTHORIZED_ASSETS": "example.edu.cn"})
    def test_彩色模式包含黄色高亮代码(self, capsys: pytest.CaptureFixture) -> None:
        """
        Given: 配置了授权资产
        When: 以彩色模式调用显示资产列表
        Then: 输出包含ANSI黄色颜色代码
        """
        from main import 显示资产列表

        显示资产列表(use_color=True)

        captured = capsys.readouterr()
        assert "\033[" in captured.out
        assert "example.edu.cn" in captured.out


class Test环境变量检查:
    """测试环境变量检查功能"""
    
    def test_缺少API密钥时抛出异常(self) -> None:
        """测试缺少OPENAI_API_KEY环境变量时抛出异常"""
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(ValueError, match="OPENAI_API_KEY"):
                from main import 检查环境变量
                
                检查环境变量()
    
    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key", "OPENAI_API_BASE": "https://api.openai.com/v1", "OPENAI_MODEL": "gpt-3.5-turbo"})
    def test_有API密钥时不抛出异常(self) -> None:
        """测试有OPENAI_API_KEY环境变量时不抛出异常"""
        from main import 检查环境变量
        
        检查环境变量()
