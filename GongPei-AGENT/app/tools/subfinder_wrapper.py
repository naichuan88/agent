"""
Subfinder 工具封装模块

封装 subfinder 子域名枚举工具，提供统一的调用接口
"""

import json
import subprocess
import time

from app.tools import tool_paths


class SubfinderWrapper:

    def __init__(self):
        try:
            self.tool_path = tool_paths.get_subfinder_path()
        except FileNotFoundError:
            self.tool_path = None

    def scan(self, domain: str, timeout: int = 120) -> dict:
        if self.tool_path is None:
            return {"success": False, "error": "工具未安装: subfinder"}

        command = [self.tool_path, "-d", domain, "-json"]
        start_time = time.time()

        try:
            process = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
            )

            try:
                stdout, stderr = process.communicate(timeout=timeout)
                scan_time = time.time() - start_time

                if process.returncode != 0:
                    error_msg = stderr.strip() if stderr else f"扫描失败，返回码: {process.returncode}"
                    return {"success": False, "error": error_msg, "scan_time": scan_time}

                subdomains = []
                for line in stdout.strip().splitlines():
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        obj = json.loads(line)
                        host = obj.get("host", "")
                        if host:
                            subdomains.append(host)
                    except json.JSONDecodeError:
                        continue

                return {
                    "success": True,
                    "subdomains": subdomains,
                    "count": len(subdomains),
                    "scan_time": scan_time,
                    "command": ' '.join(command),
                }

            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                scan_time = time.time() - start_time
                return {"success": False, "error": f"扫描超时（超过 {timeout} 秒）", "scan_time": scan_time}

        except FileNotFoundError:
            scan_time = time.time() - start_time
            return {"success": False, "error": "工具未安装: subfinder", "scan_time": scan_time}

        except Exception as e:
            scan_time = time.time() - start_time
            return {"success": False, "error": f"扫描异常: {str(e)}", "scan_time": scan_time}
