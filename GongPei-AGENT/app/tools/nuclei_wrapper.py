"""
Nuclei 工具封装模块

封装 nuclei 漏洞扫描工具，提供统一的调用接口
使用 -json-export 参数输出 JSON 结果到临时文件，再读取解析
支持自定义模板目录和 Struts2 OGNL 注入专项扫描
"""

import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

from app.tools import tool_paths


def _get_struts2_template_dir() -> str:
    """获取 Struts2 OGNL 注入专用 Nuclei 模板目录路径"""
    return str(Path(__file__).resolve().parent / "nuclei-templates")


class NucleiWrapper:

    def __init__(self):
        try:
            self.tool_path = tool_paths.get_nuclei_path()
        except FileNotFoundError:
            self.tool_path = None

    def _parse_vulns(self, content: str) -> list[dict]:
        """解析 nuclei 输出，兼容 JSON 数组和 NDJSON 两种格式"""
        raw_objects: list[dict] = []

        try:
            parsed = json.loads(content)
            if isinstance(parsed, list):
                for item in parsed:
                    if isinstance(item, dict):
                        raw_objects.append(item)
            elif isinstance(parsed, dict):
                raw_objects.append(parsed)
        except json.JSONDecodeError:
            for line in content.splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                    if isinstance(obj, dict):
                        raw_objects.append(obj)
                except json.JSONDecodeError:
                    continue

        vulnerabilities = []
        for obj in raw_objects:
            info = obj.get("info", {})
            vulnerabilities.append({
                "name": info.get("name", ""),
                "severity": info.get("severity", ""),
                "template_id": obj.get("templateID", info.get("templateID", "")),
                "type": obj.get("type", ""),
                "host": obj.get("host", ""),
            })
        return vulnerabilities

    def scan(
        self,
        target: str,
        templates: list[str] | None = None,
        template_dir: str | None = None,
        timeout: int = 300,
    ) -> dict:
        if self.tool_path is None:
            return {"success": False, "error": "工具未安装: nuclei"}

        tmp_fd, tmp_file = tempfile.mkstemp(suffix=".json", prefix="nuclei_")
        os.close(tmp_fd)
        command = [self.tool_path, "-u", target, "-json-export", tmp_file, "-silent"]
        if templates:
            command.extend(["-t", ",".join(templates)])
        if template_dir:
            command.extend(["-t", template_dir])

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

                if process.returncode == 0:
                    pass  # 正常完成，无漏洞
                elif process.returncode == 1:
                    # nuclei 返回 1 表示正常运行但有漏洞发现，非错误
                    pass
                else:
                    error_msg = stderr.strip() if stderr else f"扫描失败，返回码: {process.returncode}"
                    return {"success": False, "error": error_msg, "scan_time": scan_time}

                vulnerabilities = []
                if os.path.exists(tmp_file):
                    try:
                        with open(tmp_file, encoding="utf-8", errors="replace") as f:
                            content = f.read().strip()
                        if content:
                            vulnerabilities = self._parse_vulns(content)
                    finally:
                        os.remove(tmp_file)

                return {
                    "success": True,
                    "vulnerabilities": vulnerabilities,
                    "count": len(vulnerabilities),
                    "scan_time": scan_time,
                    "command": ' '.join(command),
                }

            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                scan_time = time.time() - start_time
                if os.path.exists(tmp_file):
                    os.remove(tmp_file)
                return {"success": False, "error": f"扫描超时（超过 {timeout} 秒）", "scan_time": scan_time}

        except FileNotFoundError:
            scan_time = time.time() - start_time
            return {"success": False, "error": "工具未安装: nuclei", "scan_time": scan_time}

        except Exception as e:
            scan_time = time.time() - start_time
            return {"success": False, "error": f"扫描异常: {str(e)}", "scan_time": scan_time}

    def scan_struts2_ognl(self, target: str, timeout: int = 300) -> dict:
        """使用 Struts2 OGNL 注入专用模板进行漏洞扫描

        参数:
            target: 扫描目标 URL
            timeout: 超时时间（秒），默认 300

        返回:
            与 scan() 相同的结果字典
        """
        template_dir = _get_struts2_template_dir()
        return self.scan(target=target, template_dir=template_dir, timeout=timeout)
