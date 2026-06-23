"""
Hydra 弱口令爆破工具测试

测试覆盖：
- 工具不可用处理
- SSH 爆破方法
- FTP 爆破方法
- HTTP Basic 爆破方法
- HTTP POST 表单爆破方法
"""

import subprocess
from unittest.mock import MagicMock, patch

import pytest


class TestHydraWrapper:

    def test_工具不可用时返回错误(self):
        from app.tools.hydra_wrapper import HydraWrapper
        with patch("app.tools.hydra_wrapper.tool_paths") as mock_tp:
            mock_tp.get_hydra_path.side_effect = FileNotFoundError("未找到")
            wrapper = HydraWrapper()
            result = wrapper.brute_force_ssh("192.168.1.1")
            assert result["success"] is False
            assert "工具未安装" in result["error"]

    def test_ssh爆破调用正确命令(self):
        from app.tools.hydra_wrapper import HydraWrapper
        with patch("app.tools.hydra_wrapper.tool_paths") as mock_tp:
            mock_tp.get_hydra_path.return_value = "/usr/bin/hydra"
            wrapper = HydraWrapper()

        with patch("subprocess.Popen") as mock_popen:
            mock_proc = MagicMock()
            mock_proc.communicate.return_value = ("", "")
            mock_proc.returncode = 0
            mock_popen.return_value = mock_proc

            wrapper.brute_force_ssh("192.168.1.1", port=22)
            cmd = mock_popen.call_args[0][0]
            # 协议在最后一个参数中，格式为 ssh://host:port
            assert "ssh://192.168.1.1:22" in " ".join(cmd)
            assert "-t" in cmd
            assert "-W" in cmd

    def test_ftp爆破调用正确命令(self):
        from app.tools.hydra_wrapper import HydraWrapper
        with patch("app.tools.hydra_wrapper.tool_paths") as mock_tp:
            mock_tp.get_hydra_path.return_value = "/usr/bin/hydra"
            wrapper = HydraWrapper()

        with patch("subprocess.Popen") as mock_popen:
            mock_proc = MagicMock()
            mock_proc.communicate.return_value = ("", "")
            mock_proc.returncode = 0
            mock_popen.return_value = mock_proc

            wrapper.brute_force_ftp("192.168.1.1", port=21)
            cmd = mock_popen.call_args[0][0]
            assert "ftp://192.168.1.1:21" in " ".join(cmd)

    def test_http_get爆破调用正确命令(self):
        from app.tools.hydra_wrapper import HydraWrapper
        with patch("app.tools.hydra_wrapper.tool_paths") as mock_tp:
            mock_tp.get_hydra_path.return_value = "/usr/bin/hydra"
            wrapper = HydraWrapper()

        with patch("subprocess.Popen") as mock_popen:
            mock_proc = MagicMock()
            mock_proc.communicate.return_value = ("", "")
            mock_proc.returncode = 0
            mock_popen.return_value = mock_proc

            wrapper.brute_force_http_get("example.com", port=80)
            cmd = mock_popen.call_args[0][0]
            assert "http-get://example.com:80/" in " ".join(cmd)

    def test_http_post爆破调用正确命令(self):
        from app.tools.hydra_wrapper import HydraWrapper
        with patch("app.tools.hydra_wrapper.tool_paths") as mock_tp:
            mock_tp.get_hydra_path.return_value = "/usr/bin/hydra"
            wrapper = HydraWrapper()

        with patch("subprocess.Popen") as mock_popen:
            mock_proc = MagicMock()
            mock_proc.communicate.return_value = ("", "")
            mock_proc.returncode = 0
            mock_popen.return_value = mock_proc

            form_params = {
                "url": "login",
                "data": "username=^USER^&password=^PASS^",
                "success": "Welcome"
            }
            wrapper.brute_force_http_post("example.com", port=80, form_params=form_params)
            cmd = mock_popen.call_args[0][0]
            full_cmd = " ".join(cmd)
            assert "http-post-form" in full_cmd
            assert "example.com" in full_cmd
            assert "login" in full_cmd
            assert "username=^USER^" in full_cmd
            assert "password=^PASS^" in full_cmd

    def test_爆破超时返回错误(self):
        from app.tools.hydra_wrapper import HydraWrapper
        with patch("app.tools.hydra_wrapper.tool_paths") as mock_tp:
            mock_tp.get_hydra_path.return_value = "/usr/bin/hydra"
            wrapper = HydraWrapper()

        with patch("subprocess.Popen") as mock_popen:
            mock_proc = MagicMock()
            mock_proc.communicate.side_effect = subprocess.TimeoutExpired("", 1)
            mock_proc.kill = MagicMock()
            mock_proc.wait = MagicMock()
            mock_popen.return_value = mock_proc

            result = wrapper.brute_force_ssh("192.168.1.1", timeout=1)
            assert result["success"] is False
            assert "超时" in result["error"]

    def test_自定义用户名和密码列表(self):
        from app.tools.hydra_wrapper import HydraWrapper
        with patch("app.tools.hydra_wrapper.tool_paths") as mock_tp:
            mock_tp.get_hydra_path.return_value = "/usr/bin/hydra"
            wrapper = HydraWrapper()

        with patch("subprocess.Popen") as mock_popen:
            mock_proc = MagicMock()
            mock_proc.communicate.return_value = ("", "")
            mock_proc.returncode = 0
            mock_popen.return_value = mock_proc

            wrapper.brute_force_ssh(
                "192.168.1.1",
                username="testuser",
                password_list="/custom/passwords.txt"
            )
            cmd = mock_popen.call_args[0][0]
            assert "-l" in cmd
            assert "testuser" in cmd
            assert "-P" in cmd
            assert "/custom/passwords.txt" in cmd

    def test_用户名列表文件(self):
        from app.tools.hydra_wrapper import HydraWrapper
        with patch("app.tools.hydra_wrapper.tool_paths") as mock_tp:
            mock_tp.get_hydra_path.return_value = "/usr/bin/hydra"
            wrapper = HydraWrapper()

        with patch("subprocess.Popen") as mock_popen:
            mock_proc = MagicMock()
            mock_proc.communicate.return_value = ("", "")
            mock_proc.returncode = 0
            mock_popen.return_value = mock_proc

            wrapper.brute_force_ssh(
                "192.168.1.1",
                username_list="/custom/users.txt"
            )
            cmd = mock_popen.call_args[0][0]
            assert "-L" in cmd
            assert "/custom/users.txt" in cmd

    def test_解析爆破成功结果(self):
        from app.tools.hydra_wrapper import HydraWrapper
        with patch("app.tools.hydra_wrapper.tool_paths") as mock_tp:
            mock_tp.get_hydra_path.return_value = "/usr/bin/hydra"
            wrapper = HydraWrapper()

        with patch("subprocess.Popen") as mock_popen:
            mock_proc = MagicMock()
            mock_proc.communicate.return_value = (
                "login: admin   password: password123\n",
                ""
            )
            mock_proc.returncode = 1
            mock_popen.return_value = mock_proc

            result = wrapper.brute_force_ssh("192.168.1.1")
            assert result["success"] is True
            assert result["count"] == 1
            assert result["results"][0]["username"] == "admin"
            assert result["results"][0]["password"] == "password123"

    def test_未找到凭证返回失败(self):
        from app.tools.hydra_wrapper import HydraWrapper
        with patch("app.tools.hydra_wrapper.tool_paths") as mock_tp:
            mock_tp.get_hydra_path.return_value = "/usr/bin/hydra"
            wrapper = HydraWrapper()

        with patch("subprocess.Popen") as mock_popen:
            mock_proc = MagicMock()
            mock_proc.communicate.return_value = ("", "")
            mock_proc.returncode = 0
            mock_popen.return_value = mock_proc

            result = wrapper.brute_force_ssh("192.168.1.1")
            assert result["success"] is False
            assert "未找到有效凭证" in result["error"]
