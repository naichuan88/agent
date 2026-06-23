"""
Python 工具封装模块的单元测试
测试 DnsTool、ShodanTool、SpiderFootWrapper 的各种场景
"""

import json
from unittest.mock import patch, MagicMock

from app.tools.dns_tool import DnsTool, query_dns
from app.tools.shodan_tool import ShodanTool, query_shodan
from app.tools.spiderfoot_wrapper import SpiderFootWrapper, query_spiderfoot


class TestDnsTool:
    """测试 DnsTool"""

    def test_query_success(self):
        """测试正常 DNS 查询"""
        # Given: 模拟 DNS 解析器返回多种记录
        mock_resolver = MagicMock()
        mock_a = MagicMock()
        mock_a.__iter__ = MagicMock(return_value=iter([MagicMock(__str__=lambda s: "1.2.3.4")]))
        mock_mx = MagicMock()
        mock_mx_exchange = MagicMock()
        mock_mx_exchange.__str__ = lambda s: "mail.example.edu.cn."
        mock_rdata_mx = MagicMock()
        mock_rdata_mx.exchange = mock_mx_exchange
        mock_mx.__iter__ = MagicMock(return_value=iter([mock_rdata_mx]))
        mock_ns = MagicMock()
        mock_ns.__iter__ = MagicMock(return_value=iter([MagicMock(__str__=lambda s: "ns1.example.edu.cn.")]))

        def mock_resolve(domain, rtype):
            if rtype == "A":
                return mock_a
            if rtype == "MX":
                return mock_mx
            if rtype == "NS":
                return mock_ns
            raise Exception("no answer")

        mock_resolver.resolve = mock_resolve

        # When: 执行查询
        with patch("app.tools.dns_tool.dns.resolver.Resolver", return_value=mock_resolver):
            tool = DnsTool()
            result = tool.query("example.edu.cn")

        # Then: 应返回成功结果，包含 A、MX、NS 记录
        assert result["success"] is True
        assert result["domain"] == "example.edu.cn"
        assert "A" in result["records"]
        assert "MX" in result["records"]
        assert "NS" in result["records"]
        assert result["records"]["A"] == ["1.2.3.4"]
        assert result["records"]["MX"] == ["mail.example.edu.cn"]
        assert result["records"]["NS"] == ["ns1.example.edu.cn"]

    def test_query_partial_no_answer(self):
        """测试部分记录无答案时不视为错误"""
        # Given: 模拟只有 A 记录，其他记录类型抛出 NoAnswer
        import dns.resolver

        mock_resolver = MagicMock()
        mock_a = MagicMock()
        mock_a.__iter__ = MagicMock(return_value=iter([MagicMock(__str__=lambda s: "1.2.3.4")]))

        def mock_resolve(domain, rtype):
            if rtype == "A":
                return mock_a
            raise dns.resolver.NoAnswer()

        mock_resolver.resolve = mock_resolve

        # When: 执行查询
        with patch("app.tools.dns_tool.dns.resolver.Resolver", return_value=mock_resolver):
            tool = DnsTool()
            result = tool.query("example.edu.cn")

        # Then: 应返回成功，只包含 A 记录
        assert result["success"] is True
        assert "A" in result["records"]
        assert "MX" not in result["records"]

    def test_query_all_fail(self):
        """测试所有记录查询均失败"""
        # Given: 模拟所有记录类型均抛出 NXDOMAIN
        import dns.resolver

        mock_resolver = MagicMock()
        mock_resolver.resolve = MagicMock(side_effect=dns.resolver.NXDOMAIN())

        # When: 执行查询
        with patch("app.tools.dns_tool.dns.resolver.Resolver", return_value=mock_resolver):
            tool = DnsTool()
            result = tool.query("nonexistent.example.edu.cn")

        # Then: 应返回失败
        assert result["success"] is False
        assert "DNS查询失败" in result["error"]
        assert result["domain"] == "nonexistent.example.edu.cn"

    def test_query_strips_protocol(self):
        """测试自动去除 URL 协议前缀"""
        # Given: 输入带 https:// 前缀的域名
        mock_resolver = MagicMock()
        mock_a = MagicMock()
        mock_a.__iter__ = MagicMock(return_value=iter([MagicMock(__str__=lambda s: "1.2.3.4")]))
        mock_resolver.resolve = MagicMock(return_value=mock_a)

        # When: 执行查询
        with patch("app.tools.dns_tool.dns.resolver.Resolver", return_value=mock_resolver):
            tool = DnsTool()
            result = tool.query("https://example.edu.cn")

        # Then: 域名应被正确提取
        assert result["domain"] == "example.edu.cn"

    def test_query_dns_convenience(self):
        """测试便捷函数 query_dns"""
        # Given: 模拟正常查询
        mock_resolver = MagicMock()
        mock_a = MagicMock()
        mock_a.__iter__ = MagicMock(return_value=iter([MagicMock(__str__=lambda s: "1.2.3.4")]))
        mock_resolver.resolve = MagicMock(return_value=mock_a)

        # When: 调用便捷函数
        with patch("app.tools.dns_tool.dns.resolver.Resolver", return_value=mock_resolver):
            result = query_dns("example.edu.cn")

        # Then: 应返回成功
        assert result["success"] is True


class TestShodanTool:
    """测试 ShodanTool"""

    def test_host_success(self):
        """测试正常 Shodan 查询"""
        # Given: 模拟 Shodan API 返回完整信息
        mock_api_instance = MagicMock()
        mock_api_instance.host.return_value = {
            "ports": [80, 443],
            "os": "Linux",
            "org": "Example University",
            "vulns": ["CVE-2021-44228"],
            "hostnames": ["web.example.edu.cn"],
        }

        # When: 执行查询
        with patch("app.tools.shodan_tool.shodan.Shodan", return_value=mock_api_instance):
            with patch.dict("os.environ", {"SHODAN_API_KEY": "test-key"}):
                tool = ShodanTool()
                result = tool.host("1.2.3.4")

        # Then: 应返回完整信息
        assert result["success"] is True
        assert result["ip"] == "1.2.3.4"
        assert result["ports"] == [80, 443]
        assert result["os"] == "Linux"
        assert result["org"] == "Example University"
        assert result["vulns"] == ["CVE-2021-44228"]
        assert result["hostnames"] == ["web.example.edu.cn"]

    def test_host_no_api_key(self):
        """测试 API Key 未配置"""
        # Given: 环境变量中无 SHODAN_API_KEY
        # When: 创建工具并查询
        with patch.dict("os.environ", {}, clear=True):
            tool = ShodanTool()
            result = tool.host("1.2.3.4")

        # Then: 应返回 API Key 未配置错误
        assert result["success"] is False
        assert "SHODAN_API_KEY" in result["error"]

    def test_host_query_fail(self):
        """测试 Shodan 查询失败"""
        # Given: 模拟 Shodan API 抛出异常
        import shodan

        mock_api_instance = MagicMock()
        mock_api_instance.host.side_effect = shodan.APIError("Invalid API key")

        # When: 执行查询
        with patch("app.tools.shodan_tool.shodan.Shodan", return_value=mock_api_instance):
            with patch.dict("os.environ", {"SHODAN_API_KEY": "bad-key"}):
                tool = ShodanTool()
                result = tool.host("1.2.3.4")

        # Then: 应返回查询失败
        assert result["success"] is False
        assert "Shodan查询失败" in result["error"]

    def test_host_missing_fields(self):
        """测试 Shodan 返回数据缺少可选字段"""
        # Given: 模拟 Shodan API 返回最少字段
        mock_api_instance = MagicMock()
        mock_api_instance.host.return_value = {
            "ports": [22],
        }

        # When: 执行查询
        with patch("app.tools.shodan_tool.shodan.Shodan", return_value=mock_api_instance):
            with patch.dict("os.environ", {"SHODAN_API_KEY": "test-key"}):
                tool = ShodanTool()
                result = tool.host("10.0.0.1")

        # Then: 缺失字段应使用默认值
        assert result["success"] is True
        assert result["os"] == ""
        assert result["org"] == ""
        assert result["vulns"] == []
        assert result["hostnames"] == []

    def test_query_shodan_convenience(self):
        """测试便捷函数 query_shodan"""
        # Given: 模拟正常查询
        mock_api_instance = MagicMock()
        mock_api_instance.host.return_value = {"ports": [80]}

        # When: 调用便捷函数
        with patch("app.tools.shodan_tool.shodan.Shodan", return_value=mock_api_instance):
            with patch.dict("os.environ", {"SHODAN_API_KEY": "test-key"}):
                result = query_shodan("1.2.3.4")

        # Then: 应返回成功
        assert result["success"] is True


class TestSpiderFootWrapper:
    """测试 SpiderFootWrapper"""

    def test_scan_success(self):
        """测试正常执行 SpiderFoot 扫描"""
        # Given: 模拟 SpiderFoot 路径可用，子进程返回 JSON
        mock_result = [
            {"type": "DOMAIN", "data": "example.edu.cn"},
            {"type": "IP_ADDRESS", "data": "1.2.3.4"},
        ]

        with patch(
            "app.tools.spiderfoot_wrapper.get_spiderfoot_path",
            return_value="/path/to/sf.py",
        ):
            wrapper = SpiderFootWrapper()

        mock_proc = MagicMock()
        mock_proc.returncode = 0
        mock_proc.stdout = json.dumps(mock_result)
        mock_proc.stderr = ""

        with patch("app.tools.spiderfoot_wrapper.subprocess.run", return_value=mock_proc):
            result = wrapper.scan("example.edu.cn")

        # Then: 应返回成功结果
        assert result["success"] is True
        assert result["count"] == 2
        assert result["results"] == mock_result
        assert result["scan_time"] >= 0

    def test_scan_spiderfoot_not_installed(self):
        """测试 SpiderFoot 不可用"""
        # Given: SpiderFoot 路径不存在
        with patch(
            "app.tools.spiderfoot_wrapper.get_spiderfoot_path",
            side_effect=FileNotFoundError("SpiderFoot 未找到"),
        ):
            wrapper = SpiderFootWrapper()

        # When: 执行扫描
        result = wrapper.scan("example.edu.cn")

        # Then: 应返回未安装错误
        assert result["success"] is False
        assert "SpiderFoot未安装" in result["error"]

    def test_scan_timeout(self):
        """测试扫描超时"""
        # Given: 模拟子进程超时
        import subprocess

        with patch(
            "app.tools.spiderfoot_wrapper.get_spiderfoot_path",
            return_value="/path/to/sf.py",
        ):
            wrapper = SpiderFootWrapper()

        with patch(
            "app.tools.spiderfoot_wrapper.subprocess.run",
            side_effect=subprocess.TimeoutExpired(cmd="python", timeout=10),
        ):
            result = wrapper.scan("example.edu.cn", timeout=10)

        # Then: 应返回超时错误
        assert result["success"] is False
        assert "超时" in result["error"]

    def test_scan_execution_failure(self):
        """测试 SpiderFoot 执行失败（非零返回码且无标准输出）"""
        # Given: 模拟子进程返回非零退出码
        with patch(
            "app.tools.spiderfoot_wrapper.get_spiderfoot_path",
            return_value="/path/to/sf.py",
        ):
            wrapper = SpiderFootWrapper()

        mock_proc = MagicMock()
        mock_proc.returncode = 1
        mock_proc.stdout = ""
        mock_proc.stderr = "Error: module not found"

        with patch("app.tools.spiderfoot_wrapper.subprocess.run", return_value=mock_proc):
            result = wrapper.scan("example.edu.cn")

        # Then: 应返回执行失败
        assert result["success"] is False
        assert "SpiderFoot执行失败" in result["error"]

    def test_scan_invalid_json(self):
        """测试 SpiderFoot 输出非 JSON 格式"""
        # Given: 模拟子进程返回非 JSON 内容
        with patch(
            "app.tools.spiderfoot_wrapper.get_spiderfoot_path",
            return_value="/path/to/sf.py",
        ):
            wrapper = SpiderFootWrapper()

        mock_proc = MagicMock()
        mock_proc.returncode = 0
        mock_proc.stdout = "This is not JSON"
        mock_proc.stderr = ""

        with patch("app.tools.spiderfoot_wrapper.subprocess.run", return_value=mock_proc):
            result = wrapper.scan("example.edu.cn")

        # Then: 应返回解析失败
        assert result["success"] is False
        assert "解析失败" in result["error"]

    def test_query_spiderfoot_convenience(self):
        """测试便捷函数 query_spiderfoot"""
        # Given: 模拟正常执行
        with patch(
            "app.tools.spiderfoot_wrapper.get_spiderfoot_path",
            return_value="/path/to/sf.py",
        ):
            mock_proc = MagicMock()
            mock_proc.returncode = 0
            mock_proc.stdout = json.dumps([{"type": "IP", "data": "1.2.3.4"}])
            mock_proc.stderr = ""

            with patch("app.tools.spiderfoot_wrapper.subprocess.run", return_value=mock_proc):
                result = query_spiderfoot("example.edu.cn")

        # Then: 应返回成功
        assert result["success"] is True
        assert result["count"] == 1
