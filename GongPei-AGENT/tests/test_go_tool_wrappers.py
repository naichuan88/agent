"""
Go CLI 工具封装类统一测试

测试 SubfinderWrapper、HttpxWrapper、NaabuWrapper、CdncheckWrapper、NucleiWrapper
"""

import json
import subprocess
from unittest.mock import MagicMock, mock_open, patch

from app.tools.cdncheck_wrapper import CdncheckWrapper
from app.tools.httpx_wrapper import HttpxWrapper
from app.tools.naabu_wrapper import NaabuWrapper
from app.tools.nuclei_wrapper import NucleiWrapper
from app.tools.subfinder_wrapper import SubfinderWrapper


def _make_mock_process(stdout: str, stderr: str = "", returncode: int = 0):
    """构造模拟的 subprocess.Popen 返回对象"""
    mock_proc = MagicMock()
    mock_proc.communicate.return_value = (stdout, stderr)
    mock_proc.returncode = returncode
    mock_proc.kill = MagicMock()
    mock_proc.wait = MagicMock()
    return mock_proc


# ========== SubfinderWrapper 测试 ==========

class TestSubfinderWrapper:

    def test_工具不可用时返回错误(self):
        with patch("app.tools.subfinder_wrapper.tool_paths") as mock_tp:
            mock_tp.get_subfinder_path.side_effect = FileNotFoundError("未找到")
            wrapper = SubfinderWrapper()
            result = wrapper.scan("example.com")
            assert result["success"] is False
            assert "工具未安装" in result["error"]

    def test_正常扫描返回子域名(self):
        with patch("app.tools.subfinder_wrapper.tool_paths") as mock_tp:
            mock_tp.get_subfinder_path.return_value = "/usr/bin/subfinder"
            wrapper = SubfinderWrapper()

        output = '{"host":"sub1.example.com"}\n{"host":"sub2.example.com"}\n'
        with patch("subprocess.Popen", return_value=_make_mock_process(output)):
            result = wrapper.scan("example.com")

        assert result["success"] is True
        assert result["subdomains"] == ["sub1.example.com", "sub2.example.com"]
        assert result["count"] == 2
        assert "scan_time" in result

    def test_扫描超时(self):
        with patch("app.tools.subfinder_wrapper.tool_paths") as mock_tp:
            mock_tp.get_subfinder_path.return_value = "/usr/bin/subfinder"
            wrapper = SubfinderWrapper()

        mock_proc = MagicMock()
        mock_proc.communicate.side_effect = subprocess.TimeoutExpired(cmd="subfinder", timeout=120)
        mock_proc.kill = MagicMock()
        mock_proc.wait = MagicMock()

        with patch("subprocess.Popen", return_value=mock_proc):
            result = wrapper.scan("example.com", timeout=120)

        assert result["success"] is False
        assert "超时" in result["error"]

    def test_输出包含无效JSON行时跳过(self):
        with patch("app.tools.subfinder_wrapper.tool_paths") as mock_tp:
            mock_tp.get_subfinder_path.return_value = "/usr/bin/subfinder"
            wrapper = SubfinderWrapper()

        output = '{"host":"sub1.example.com"}\nnot-json\n{"host":"sub2.example.com"}\n'
        with patch("subprocess.Popen", return_value=_make_mock_process(output)):
            result = wrapper.scan("example.com")

        assert result["success"] is True
        assert result["count"] == 2

    def test_扫描返回非零退出码(self):
        with patch("app.tools.subfinder_wrapper.tool_paths") as mock_tp:
            mock_tp.get_subfinder_path.return_value = "/usr/bin/subfinder"
            wrapper = SubfinderWrapper()

        with patch("subprocess.Popen", return_value=_make_mock_process("", "error occurred", 1)):
            result = wrapper.scan("example.com")

        assert result["success"] is False
        assert "error occurred" in result["error"]


# ========== HttpxWrapper 测试 ==========

class TestHttpxWrapper:

    def test_工具不可用时返回错误(self):
        with patch("app.tools.httpx_wrapper.tool_paths") as mock_tp:
            mock_tp.get_httpx_tool_path.side_effect = FileNotFoundError("未找到")
            wrapper = HttpxWrapper()
            result = wrapper.scan("https://example.com")
            assert result["success"] is False
            assert "工具未安装" in result["error"]

    def test_单目标扫描(self):
        with patch("app.tools.httpx_wrapper.tool_paths") as mock_tp:
            mock_tp.get_httpx_tool_path.return_value = "/usr/bin/httpx-tool"
            wrapper = HttpxWrapper()

        output = json.dumps({
            "url": "https://example.com",
            "status_code": 200,
            "title": "Example",
            "tech": ["nginx"],
            "content_length": 1234,
        }) + "\n"

        with patch("subprocess.Popen", return_value=_make_mock_process(output)):
            result = wrapper.scan("https://example.com")

        assert result["success"] is True
        assert result["count"] == 1
        assert result["results"][0]["url"] == "https://example.com"
        assert result["results"][0]["status_code"] == 200

    def test_多目标扫描通过stdin传入(self):
        with patch("app.tools.httpx_wrapper.tool_paths") as mock_tp:
            mock_tp.get_httpx_tool_path.return_value = "/usr/bin/httpx-tool"
            wrapper = HttpxWrapper()

        output = json.dumps({"url": "https://a.com", "status_code": 200, "title": "", "tech": [], "content_length": 0}) + "\n"
        output += json.dumps({"url": "https://b.com", "status_code": 301, "title": "", "tech": [], "content_length": 0}) + "\n"

        mock_proc = _make_mock_process(output)
        with patch("subprocess.Popen", return_value=mock_proc) as mock_popen:
            result = wrapper.scan(["https://a.com", "https://b.com"])
            popen_call = mock_popen.call_args
            assert popen_call[0][0] == ["/usr/bin/httpx-tool", "-json"]

        assert result["success"] is True
        assert result["count"] == 2

    def test_扫描超时(self):
        with patch("app.tools.httpx_wrapper.tool_paths") as mock_tp:
            mock_tp.get_httpx_tool_path.return_value = "/usr/bin/httpx-tool"
            wrapper = HttpxWrapper()

        mock_proc = MagicMock()
        mock_proc.communicate.side_effect = subprocess.TimeoutExpired(cmd="httpx-tool", timeout=120)
        mock_proc.kill = MagicMock()
        mock_proc.wait = MagicMock()

        with patch("subprocess.Popen", return_value=mock_proc):
            result = wrapper.scan("https://example.com", timeout=120)

        assert result["success"] is False
        assert "超时" in result["error"]


# ========== NaabuWrapper 测试 ==========

class TestNaabuWrapper:

    def test_工具不可用时返回错误(self):
        with patch("app.tools.naabu_wrapper.tool_paths") as mock_tp:
            mock_tp.get_naabu_path.side_effect = FileNotFoundError("未找到")
            wrapper = NaabuWrapper()
            result = wrapper.scan("192.168.1.1")
            assert result["success"] is False
            assert "工具未安装" in result["error"]

    def test_正常端口扫描(self):
        with patch("app.tools.naabu_wrapper.tool_paths") as mock_tp:
            mock_tp.get_naabu_path.return_value = "/usr/bin/naabu"
            wrapper = NaabuWrapper()

        output = '{"host":"192.168.1.1","port":80,"protocol":"tcp"}\n{"host":"192.168.1.1","port":443,"protocol":"tcp"}\n'
        with patch("subprocess.Popen", return_value=_make_mock_process(output)):
            result = wrapper.scan("192.168.1.1")

        assert result["success"] is True
        assert result["count"] == 2
        assert result["open_ports"][0]["port"] == 80
        assert result["open_ports"][1]["port"] == 443

    def test_指定端口扫描(self):
        with patch("app.tools.naabu_wrapper.tool_paths") as mock_tp:
            mock_tp.get_naabu_path.return_value = "/usr/bin/naabu"
            wrapper = NaabuWrapper()

        output = '{"host":"192.168.1.1","port":80,"protocol":"tcp"}\n'
        with patch("subprocess.Popen", return_value=_make_mock_process(output)) as mock_popen:
            result = wrapper.scan("192.168.1.1", ports="80,443")
            popen_call = mock_popen.call_args
            assert "-p" in popen_call[0][0]
            assert "80,443" in popen_call[0][0]

        assert result["success"] is True

    def test_扫描超时(self):
        with patch("app.tools.naabu_wrapper.tool_paths") as mock_tp:
            mock_tp.get_naabu_path.return_value = "/usr/bin/naabu"
            wrapper = NaabuWrapper()

        mock_proc = MagicMock()
        mock_proc.communicate.side_effect = subprocess.TimeoutExpired(cmd="naabu", timeout=300)
        mock_proc.kill = MagicMock()
        mock_proc.wait = MagicMock()

        with patch("subprocess.Popen", return_value=mock_proc):
            result = wrapper.scan("192.168.1.1", timeout=300)

        assert result["success"] is False
        assert "超时" in result["error"]


# ========== CdncheckWrapper 测试 ==========

class TestCdncheckWrapper:

    def test_工具不可用时返回错误(self):
        with patch("app.tools.cdncheck_wrapper.tool_paths") as mock_tp:
            mock_tp.get_cdncheck_path.side_effect = FileNotFoundError("未找到")
            wrapper = CdncheckWrapper()
            result = wrapper.check("1.2.3.4")
            assert result["success"] is False
            assert "工具未安装" in result["error"]

    def test_检测到CDN(self):
        with patch("app.tools.cdncheck_wrapper.tool_paths") as mock_tp:
            mock_tp.get_cdncheck_path.return_value = "/usr/bin/cdncheck"
            wrapper = CdncheckWrapper()

        output = json.dumps({"cdn": "cloudflare", "ip": "1.2.3.4"}) + "\n"
        with patch("subprocess.Popen", return_value=_make_mock_process(output)):
            result = wrapper.check("1.2.3.4")

        assert result["success"] is True
        assert result["is_cdn"] is True
        assert result["cdn_provider"] == "cloudflare"
        assert result["ip"] == "1.2.3.4"

    def test_未检测到CDN(self):
        with patch("app.tools.cdncheck_wrapper.tool_paths") as mock_tp:
            mock_tp.get_cdncheck_path.return_value = "/usr/bin/cdncheck"
            wrapper = CdncheckWrapper()

        output = json.dumps({"ip": "1.2.3.4"}) + "\n"
        with patch("subprocess.Popen", return_value=_make_mock_process(output)):
            result = wrapper.check("1.2.3.4")

        assert result["success"] is True
        assert result["is_cdn"] is False

    def test_检测超时(self):
        with patch("app.tools.cdncheck_wrapper.tool_paths") as mock_tp:
            mock_tp.get_cdncheck_path.return_value = "/usr/bin/cdncheck"
            wrapper = CdncheckWrapper()

        mock_proc = MagicMock()
        mock_proc.communicate.side_effect = subprocess.TimeoutExpired(cmd="cdncheck", timeout=30)
        mock_proc.kill = MagicMock()
        mock_proc.wait = MagicMock()

        with patch("subprocess.Popen", return_value=mock_proc):
            result = wrapper.check("1.2.3.4", timeout=30)

        assert result["success"] is False
        assert "超时" in result["error"]

    def test_使用i参数和o参数传入目标(self):
        with patch("app.tools.cdncheck_wrapper.tool_paths") as mock_tp:
            mock_tp.get_cdncheck_path.return_value = "/usr/bin/cdncheck"
            wrapper = CdncheckWrapper()

        output = json.dumps({"cdn": "cloudflare", "ip": "1.2.3.4"}) + "\n"
        with patch("subprocess.Popen", return_value=_make_mock_process(output)) as mock_popen:
            wrapper.check("1.2.3.4")
            popen_call = mock_popen.call_args
            cmd = popen_call[0][0]
            assert "-i" in cmd
            assert "1.2.3.4" in cmd
            assert "-o" in cmd
            assert "-" in cmd
            assert "-silent" in cmd


# ========== NucleiWrapper 测试 ==========

class TestNucleiWrapper:

    def test_工具不可用时返回错误(self):
        with patch("app.tools.nuclei_wrapper.tool_paths") as mock_tp:
            mock_tp.get_nuclei_path.side_effect = FileNotFoundError("未找到")
            wrapper = NucleiWrapper()
            result = wrapper.scan("https://example.com")
            assert result["success"] is False
            assert "工具未安装" in result["error"]

    def test_正常漏洞扫描(self):
        with patch("app.tools.nuclei_wrapper.tool_paths") as mock_tp:
            mock_tp.get_nuclei_path.return_value = "/usr/bin/nuclei"
            wrapper = NucleiWrapper()

        vuln_json = json.dumps({
            "info": {"name": "XSS", "severity": "high"},
            "templateID": "xss-basic",
            "type": "http",
            "host": "https://example.com",
        }) + "\n"

        with patch("subprocess.Popen", return_value=_make_mock_process("")), \
             patch("builtins.open", mock_open(read_data=vuln_json)), \
             patch("os.path.exists", return_value=True), \
             patch("os.remove"):
            result = wrapper.scan("https://example.com")

        assert result["success"] is True
        assert result["count"] == 1
        assert result["vulnerabilities"][0]["name"] == "XSS"
        assert result["vulnerabilities"][0]["severity"] == "high"

    def test_指定模板扫描(self):
        with patch("app.tools.nuclei_wrapper.tool_paths") as mock_tp:
            mock_tp.get_nuclei_path.return_value = "/usr/bin/nuclei"
            wrapper = NucleiWrapper()

        with patch("subprocess.Popen", return_value=_make_mock_process("")) as mock_popen:
            wrapper.scan("https://example.com", templates=["cves/2023", "xss"])
            popen_call = mock_popen.call_args
            cmd = popen_call[0][0]
            assert "-t" in cmd
            assert "cves/2023,xss" in cmd
            assert "-json-export" in cmd

    def test_扫描超时(self):
        with patch("app.tools.nuclei_wrapper.tool_paths") as mock_tp:
            mock_tp.get_nuclei_path.return_value = "/usr/bin/nuclei"
            wrapper = NucleiWrapper()

        mock_proc = MagicMock()
        mock_proc.communicate.side_effect = subprocess.TimeoutExpired(cmd="nuclei", timeout=300)
        mock_proc.kill = MagicMock()
        mock_proc.wait = MagicMock()

        with patch("subprocess.Popen", return_value=mock_proc), \
             patch("os.path.exists", return_value=False):
            result = wrapper.scan("https://example.com", timeout=300)

        assert result["success"] is False
        assert "超时" in result["error"]

    def test_临时文件不存在时返回空结果(self):
        with patch("app.tools.nuclei_wrapper.tool_paths") as mock_tp:
            mock_tp.get_nuclei_path.return_value = "/usr/bin/nuclei"
            wrapper = NucleiWrapper()

        with patch("subprocess.Popen", return_value=_make_mock_process("")), \
             patch("os.path.exists", return_value=False):
            result = wrapper.scan("https://example.com")

        assert result["success"] is True
        assert result["count"] == 0
        assert result["vulnerabilities"] == []

    def test_JSON数组格式解析(self):
        with patch("app.tools.nuclei_wrapper.tool_paths") as mock_tp:
            mock_tp.get_nuclei_path.return_value = "/usr/bin/nuclei"
            wrapper = NucleiWrapper()

        array_json = json.dumps([
            {"info": {"name": "XSS", "severity": "high"}, "templateID": "xss-1", "type": "http", "host": "https://example.com"},
            {"info": {"name": "SQLi", "severity": "critical"}, "templateID": "sqli-1", "type": "http", "host": "https://example.com"},
        ])

        with patch("subprocess.Popen", return_value=_make_mock_process("")), \
             patch("builtins.open", mock_open(read_data=array_json)), \
             patch("os.path.exists", return_value=True), \
             patch("os.remove"):
            result = wrapper.scan("https://example.com")

        assert result["success"] is True
        assert result["count"] == 2
        assert result["vulnerabilities"][0]["name"] == "XSS"
        assert result["vulnerabilities"][1]["severity"] == "critical"
