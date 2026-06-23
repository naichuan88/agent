"""
Dirsearch 工具封装模块

封装 dirsearch 目录扫描工具，提供统一的调用接口
"""

import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Optional

from app.nodes.models import DirectoryScanOutput, DirectoryScanResult

SCAN_MODE_CONFIG = {
    "quick": {"timeout": 120, "max_depth": 1, "threads": 5},
    "normal": {"timeout": 300, "max_depth": 2, "threads": 10},
    "deep": {"timeout": 900, "max_depth": 3, "threads": 20},
}

DEFAULT_WORDLIST = "db/dicc.txt"

RANDOM_USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
]


class DirsearchWrapper:
    """
    Dirsearch 工具封装类

    封装 dirsearch 目录扫描工具的调用、输出解析和结果处理
    """

    _scan_lock = threading.Lock()

    def __init__(self, tool_path: Optional[str] = None):
        """
        初始化 DirsearchWrapper

        参数:
            tool_path: dirsearch 工具目录路径，默认为 app/tools/dirsearch
        """
        if tool_path is None:
            self.tool_path = Path(__file__).parent
        else:
            self.tool_path = Path(tool_path)

        self.dirsearch_script = self.tool_path / "dirsearch.py"
        self._validate_tool()

    def _validate_tool(self) -> None:
        """
        验证工具是否存在

        异常:
            FileNotFoundError: 当 dirsearch.py 不存在时抛出
        """
        if not self.dirsearch_script.exists():
            raise FileNotFoundError(f"Dirsearch 工具不存在: {self.dirsearch_script}")

    def _build_command(
        self,
        target_url: str,
        extensions: Optional[list[str]] = None,
        wordlist: Optional[str] = None,
        threads: int = 10,
        max_depth: int = 2,
        output_file: Optional[str] = None,
        exclude_status_codes: Optional[list[int]] = None,
        follow_redirects: bool = True,
        random_agent: bool = True,
        http_timeout: Optional[int] = None,
        max_time: Optional[int] = None,
    ) -> list[str]:
        """
        构建 dirsearch 命令行参数

        参数:
            target_url: 目标URL
            extensions: 扩展名列表
            wordlist: 字典文件路径
            threads: 线程数
            max_depth: 递归深度
            output_file: 输出文件路径
            exclude_status_codes: 排除的状态码列表
            follow_redirects: 是否跟随重定向
            random_agent: 是否使用随机User-Agent
            http_timeout: HTTP连接超时时间（秒），默认10
            max_time: 扫描最大运行时间（秒）

        返回:
            命令行参数列表
        """
        command = [
            sys.executable,
            str(self.dirsearch_script),
            "-u",
            target_url,
        ]

        if extensions:
            command.extend(["-e", ",".join(extensions)])

        if wordlist:
            wordlist_path = Path(wordlist)
            if not wordlist_path.is_absolute():
                wordlist_path = self.tool_path / wordlist
            command.extend(["-w", str(wordlist_path)])
        else:
            default_wordlist = self.tool_path / DEFAULT_WORDLIST
            command.extend(["-w", str(default_wordlist)])

        command.extend(["-t", str(threads)])

        if max_depth > 0:
            command.extend(["-r", "-R", str(max_depth)])

        if output_file:
            command.extend(["-o", output_file, "-O", "json"])

        if exclude_status_codes:
            command.extend(["-x", ",".join(str(c) for c in exclude_status_codes)])

        if follow_redirects:
            command.append("--follow-redirects")

        if random_agent:
            command.append("--random-agent")

        if http_timeout is not None:
            command.extend(["--timeout", str(http_timeout)])

        if max_time is not None:
            command.extend(["--max-time", str(max_time)])

        command.extend(["--no-color", "-q"])

        return command

    def _parse_json_output(self, output_file: str) -> list[DirectoryScanResult]:
        """
        解析 JSON 输出文件

        参数:
            output_file: JSON 输出文件路径

        返回:
            目录扫描结果列表

        异常:
            json.JSONDecodeError: 当 JSON 解析失败时抛出
            FileNotFoundError: 当输出文件不存在时抛出
        """
        results: list[DirectoryScanResult] = []

        with open(output_file, encoding="utf-8") as f:
            data = json.load(f)

        for item in data.get("results", []):
            url = item.get("url", "")
            status = item.get("status", 0)
            
            result: DirectoryScanResult = {
                "target_url": url,
                "status": status,
                "content_length": item.get("contentLength", 0),
                "content_type": item.get("contentType", ""),
                "redirect": item.get("redirect"),
            }
            results.append(result)

        return results

    def scan(
        self,
        target_url: str,
        extensions: Optional[list[str]] = None,
        wordlist: Optional[str] = None,
        threads: Optional[int] = None,
        max_depth: Optional[int] = None,
        output_format: str = "json",
        scan_mode: str = "normal",
        timeout: Optional[int] = None,
        exclude_status_codes: Optional[list[int]] = None,
        follow_redirects: bool = True,
        random_agent: bool = True,
    ) -> DirectoryScanOutput:
        """
        执行目录扫描

        参数:
            target_url: 目标URL
            extensions: 扩展名列表 (如 ["php", "html"])
            wordlist: 字典文件路径
            threads: 线程数
            max_depth: 递归深度
            output_format: 输出格式 (默认json)
            scan_mode: 扫描模式 (quick/normal/deep)
            timeout: 扫描最大运行时间（秒），传给 --max-time
            exclude_status_codes: 排除的状态码列表
            follow_redirects: 是否跟随重定向
            random_agent: 是否使用随机User-Agent

        返回:
            DirectoryScanOutput 类型的字典
        """
        mode_config = SCAN_MODE_CONFIG.get(scan_mode, SCAN_MODE_CONFIG["normal"])

        actual_max_time = timeout if timeout is not None else mode_config["timeout"]
        actual_threads = threads if threads is not None else mode_config["threads"]
        actual_max_depth = max_depth if max_depth is not None else mode_config["max_depth"]
        http_timeout = 10

        if exclude_status_codes is None:
            exclude_status_codes = [404, 500, 502, 503]

        output_file = str(self.tool_path / f"scan_result_{int(time.time())}.json")

        command = self._build_command(
            target_url=target_url,
            extensions=extensions,
            wordlist=wordlist,
            threads=actual_threads,
            max_depth=actual_max_depth,
            output_file=output_file,
            exclude_status_codes=exclude_status_codes,
            follow_redirects=follow_redirects,
            random_agent=random_agent,
            http_timeout=http_timeout,
            max_time=actual_max_time,
        )

        if not DirsearchWrapper._scan_lock.acquire(timeout=30):
            return self._create_error_output("扫描实例繁忙，请稍后重试", 0.0)

        start_time = time.time()
        process = None

        try:
            process = subprocess.Popen(
                command,
                cwd=str(self.tool_path),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
            )

            try:
                stdout, stderr = process.communicate(timeout=actual_max_time + 10)
                scan_time = time.time() - start_time

                if process.returncode != 0:
                    error_msg = stderr.strip() if stderr else f"扫描失败，返回码: {process.returncode}"
                    return self._create_error_output(error_msg, scan_time)

                if not os.path.exists(output_file):
                    return self._create_error_output("扫描完成但未生成输出文件", scan_time)

                file_size = os.path.getsize(output_file)
                
                if file_size == 0:
                    return self._create_error_output(f"扫描完成但输出文件为空。stderr: {stderr[:500] if stderr else '无'}", scan_time)

                results = self._parse_json_output(output_file)

                return {
                    "success": True,
                    "error": None,
                    "results": results,
                    "scan_time": scan_time,
                    "total_found": len(results),
                    "command": ' '.join(command),
                    "params": {
                        "target_url": target_url,
                        "extensions": extensions,
                        "threads": actual_threads,
                        "max_depth": actual_max_depth,
                        "http_timeout": http_timeout,
                        "max_time": actual_max_time,
                    },
                }

            except subprocess.TimeoutExpired:
                if process:
                    process.kill()
                    process.wait()
                scan_time = time.time() - start_time
                return self._create_error_output(f"扫描超时（超过 {actual_max_time} 秒）", scan_time)

        except FileNotFoundError as e:
            scan_time = time.time() - start_time
            return self._create_error_output(f"工具不存在: {str(e)}", scan_time)

        except PermissionError as e:
            scan_time = time.time() - start_time
            return self._create_error_output(f"权限不足: {str(e)}", scan_time)

        except json.JSONDecodeError as e:
            scan_time = time.time() - start_time
            return self._create_error_output(f"JSON 解析失败: {str(e)}", scan_time)

        except Exception as e:
            scan_time = time.time() - start_time
            return self._create_error_output(f"扫描异常: {str(e)}", scan_time)

        finally:
            try:
                DirsearchWrapper._scan_lock.release()
            except RuntimeError:
                pass

            if os.path.exists(output_file):
                try:
                    os.remove(output_file)
                except Exception:
                    pass

    def _create_error_output(self, error: str, scan_time: float) -> DirectoryScanOutput:
        """
        创建错误输出

        参数:
            error: 错误信息
            scan_time: 扫描耗时

        返回:
            DirectoryScanOutput 类型的字典
        """
        return {
            "success": False,
            "error": error,
            "results": [],
            "scan_time": scan_time,
            "total_found": 0,
        }

    def check_tool_available(self) -> bool:
        """
        检查工具是否可用

        返回:
            True 表示工具可用，False 表示不可用
        """
        try:
            result = subprocess.run(
                [sys.executable, str(self.dirsearch_script), "--version"],
                capture_output=True,
                text=True,
                timeout=10,
                cwd=str(self.tool_path),
            )
            return result.returncode == 0
        except Exception:
            return False

    def get_default_wordlist(self) -> str:
        """
        获取默认字典路径

        返回:
            默认字典文件路径
        """
        return str(self.tool_path / DEFAULT_WORDLIST)
