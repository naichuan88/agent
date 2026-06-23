"""
Httpx 工具封装模块

封装 httpx-tool HTTP 探测工具，提供统一的调用接口
"""

import json
import subprocess
import time

from app.tools import tool_paths


class HttpxWrapper:

    def __init__(self):
        try:
            self.tool_path = tool_paths.get_httpx_tool_path()
        except FileNotFoundError:
            self.tool_path = None

    def scan(self, targets: str | list[str], timeout: int = 120) -> dict:
        if self.tool_path is None:
            return {"success": False, "error": "工具未安装: httpx-tool"}

        if isinstance(targets, str):
            targets = [targets]

        start_time = time.time()

        try:
            if len(targets) == 1:
                command = [self.tool_path, "-u", targets[0], "-json"]
                process = subprocess.Popen(
                    command,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                )
            else:
                command = [self.tool_path, "-json"]
                input_data = "\n".join(targets) + "\n"
                process = subprocess.Popen(
                    command,
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                )

            try:
                if len(targets) == 1:
                    stdout, stderr = process.communicate(timeout=timeout)
                else:
                    stdout, stderr = process.communicate(input=input_data, timeout=timeout)

                scan_time = time.time() - start_time

                if process.returncode != 0:
                    error_msg = stderr.strip() if stderr else f"扫描失败，返回码: {process.returncode}"
                    return {"success": False, "error": error_msg, "scan_time": scan_time}

                results = []
                for line in stdout.strip().splitlines():
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        obj = json.loads(line)
                        results.append({
                            "url": obj.get("url", ""),
                            "status_code": obj.get("status_code", 0),
                            "title": obj.get("title", ""),
                            "tech": obj.get("tech", []),
                            "content_length": obj.get("content_length", 0),
                        })
                    except json.JSONDecodeError:
                        continue

                return {
                    "success": True,
                    "results": results,
                    "count": len(results),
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
            return {"success": False, "error": "工具未安装: httpx-tool", "scan_time": scan_time}

        except Exception as e:
            scan_time = time.time() - start_time
            return {"success": False, "error": f"扫描异常: {str(e)}", "scan_time": scan_time}
