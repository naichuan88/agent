"""
Cdncheck 工具封装模块

封装 cdncheck CDN/云/WAF 检测工具，提供统一的调用接口
"""

import json
import subprocess
import time

from app.tools import tool_paths


class CdncheckWrapper:

    def __init__(self):
        try:
            self.tool_path = tool_paths.get_cdncheck_path()
        except FileNotFoundError:
            self.tool_path = None

    def check(self, target: str, timeout: int = 30) -> dict:
        if self.tool_path is None:
            return {"success": False, "error": "工具未安装: cdncheck"}

        command = [self.tool_path, "-i", target, "-o", "-", "-silent"]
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
                    error_msg = stderr.strip() if stderr else f"检测失败，返回码: {process.returncode}"
                    return {"success": False, "error": error_msg, "scan_time": scan_time}

                cdn_provider = ""
                is_cdn = False
                ip = ""

                for line in stdout.strip().splitlines():
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        obj = json.loads(line)
                        cdn = obj.get("cdn", "")
                        cloud = obj.get("cloud", "")
                        waf = obj.get("waf", "")
                        if cdn:
                            is_cdn = True
                            cdn_provider = cdn if isinstance(cdn, str) else str(cdn)
                        elif cloud:
                            cdn_provider = cloud if isinstance(cloud, str) else str(cloud)
                        elif waf:
                            cdn_provider = waf if isinstance(waf, str) else str(waf)
                        candidate_ip = obj.get("ip", "")
                        if candidate_ip:
                            # 简单校验一下是不是 IP
                            if "." in candidate_ip or ":" in candidate_ip:
                                ip = candidate_ip
                        break
                    except json.JSONDecodeError:
                        continue

                return {
                    "success": True,
                    "is_cdn": is_cdn,
                    "cdn_provider": cdn_provider,
                    "ip": ip,
                    "scan_time": scan_time,
                    "command": ' '.join(command),
                }

            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                scan_time = time.time() - start_time
                return {"success": False, "error": f"检测超时（超过 {timeout} 秒）", "scan_time": scan_time}

        except FileNotFoundError:
            scan_time = time.time() - start_time
            return {"success": False, "error": "工具未安装: cdncheck", "scan_time": scan_time}

        except Exception as e:
            scan_time = time.time() - start_time
            return {"success": False, "error": f"检测异常: {str(e)}", "scan_time": scan_time}
