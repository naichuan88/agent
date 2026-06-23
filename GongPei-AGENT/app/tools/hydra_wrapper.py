"""
Hydra 弱口令爆破工具封装模块

封装 Hydra 密码破解工具，提供统一的调用接口。
支持多种协议：HTTP Basic/Digest、HTTP Form、SSH、FTP、SMB 等。

安全注意事项：
1. 仅在授权资产范围内使用
2. 默认限制每秒 1 次请求，避免触发防护机制
3. 使用内置的弱口令字典，避免大规模爆破
"""

import subprocess
import tempfile
import time
from pathlib import Path

from app.tools import tool_paths


def _resolve_project_root() -> Path:
    return Path(__file__).resolve().parent.parent.parent


def _get_default_wordlist_path() -> str:
    """获取默认弱口令字典路径"""
    wordlist_path = _resolve_project_root() / "data" / "wordlists" / "common_passwords.txt"
    return str(wordlist_path)


def _get_default_username_list_path() -> str:
    """获取默认用户名列表路径"""
    wordlist_path = _resolve_project_root() / "data" / "wordlists" / "common_usernames.txt"
    return str(wordlist_path)


class HydraWrapper:

    def __init__(self):
        try:
            self.tool_path = tool_paths.get_hydra_path()
        except FileNotFoundError:
            self.tool_path = None

    def _build_command(self, protocol: str, target: str, port: int, username: str = None, 
                      username_list: str = None, password_list: str = None, 
                      form_params: dict = None, timeout: int = 120) -> list:
        """构建 Hydra 命令"""
        command = [
            self.tool_path,
            "-t", "1",  # 线程数，限制为1避免触发防护
            "-W", "1",  # 每次尝试间隔1秒
            "-vV",      # 详细输出
            "-f",       # 找到密码后立即停止
            "-T", str(timeout),  # 超时时间
        ]

        if username and not username_list:
            command.extend(["-l", username])
        elif username_list:
            command.extend(["-L", username_list])
        else:
            command.extend(["-L", _get_default_username_list_path()])

        if password_list:
            command.extend(["-P", password_list])
        else:
            command.extend(["-P", _get_default_wordlist_path()])

        if protocol.lower() == "http-get":
            command.extend([f"{protocol}://{target}:{port}/"])
        elif protocol.lower() == "http-post-form":
            if form_params:
                # 格式: "login_url:post_data:success_string"
                login_url = form_params.get("url", "/")
                post_data = form_params.get("data", "")
                success_str = form_params.get("success", "Welcome")
                command.extend([f"{protocol}://{target}:{port}/{login_url}:{post_data}:{success_str}"])
            else:
                command.extend([f"{protocol}://{target}:{port}/:username=^USER^&password=^PASS^:Welcome"])
        elif protocol.lower() == "http-get-form":
            if form_params:
                login_url = form_params.get("url", "/")
                success_str = form_params.get("success", "Welcome")
                command.extend([f"{protocol}://{target}:{port}/{login_url}:{success_str}"])
            else:
                command.extend([f"{protocol}://{target}:{port}/:{success_str}"])
        else:
            command.extend([f"{protocol}://{target}:{port}"])

        return command

    def brute_force(self, protocol: str, target: str, port: int = 80, 
                   username: str = None, username_list: str = None, 
                   password_list: str = None, form_params: dict = None, 
                   timeout: int = 120) -> dict:
        """
        执行弱口令爆破

        参数:
            protocol: 协议类型，支持 http-get, http-post-form, http-get-form, ssh, ftp, smb
            target: 目标主机（域名或IP）
            port: 目标端口，默认 80
            username: 单个用户名（与 username_list 二选一）
            username_list: 用户名列表文件路径
            password_list: 密码列表文件路径
            form_params: HTTP表单参数，dict格式，包含 url, data, success 字段
            timeout: 超时时间（秒），默认 120

        返回:
            dict: 包含 success, result, error, scan_time, command 字段
        """
        if self.tool_path is None:
            return {"success": False, "error": "工具未安装: hydra"}

        start_time = time.time()

        try:
            command = self._build_command(protocol, target, port, username, 
                                        username_list, password_list, form_params, timeout)

            process = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
            )

            try:
                stdout, stderr = process.communicate(timeout=timeout + 30)
                scan_time = time.time() - start_time

                if process.returncode == 0:
                    return {"success": False, "error": "未找到有效凭证", "scan_time": scan_time, "command": ' '.join(command)}

                results = []
                # Hydra 找到密码时返回码通常不是0，需要解析输出
                for line in stdout.strip().splitlines():
                    if "login:" in line.lower() and "password:" in line.lower():
                        parts = line.split()
                        user = None
                        pwd = None
                        for i, part in enumerate(parts):
                            if part.lower() == "login:" and i + 1 < len(parts):
                                user = parts[i + 1]
                            if part.lower() == "password:" and i + 1 < len(parts):
                                pwd = parts[i + 1]
                        if user and pwd:
                            results.append({"username": user, "password": pwd})

                if results:
                    return {
                        "success": True,
                        "results": results,
                        "count": len(results),
                        "scan_time": scan_time,
                        "command": ' '.join(command),
                    }
                else:
                    return {"success": False, "error": "未找到有效凭证", "scan_time": scan_time, "command": ' '.join(command)}

            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                scan_time = time.time() - start_time
                return {"success": False, "error": f"爆破超时（超过 {timeout} 秒）", "scan_time": scan_time}

        except FileNotFoundError:
            scan_time = time.time() - start_time
            return {"success": False, "error": "工具未安装: hydra", "scan_time": scan_time}

        except Exception as e:
            scan_time = time.time() - start_time
            return {"success": False, "error": f"爆破异常: {str(e)}", "scan_time": scan_time}

    def brute_force_http_get(self, target: str, port: int = 80, **kwargs) -> dict:
        """HTTP GET 认证爆破（Basic/Digest）"""
        return self.brute_force("http-get", target, port, **kwargs)

    def brute_force_http_post(self, target: str, port: int = 80, form_params: dict = None, **kwargs) -> dict:
        """HTTP POST 表单爆破"""
        return self.brute_force("http-post-form", target, port, form_params=form_params, **kwargs)

    def brute_force_ssh(self, target: str, port: int = 22, **kwargs) -> dict:
        """SSH 服务爆破"""
        return self.brute_force("ssh", target, port, **kwargs)

    def brute_force_ftp(self, target: str, port: int = 21, **kwargs) -> dict:
        """FTP 服务爆破"""
        return self.brute_force("ftp", target, port, **kwargs)
