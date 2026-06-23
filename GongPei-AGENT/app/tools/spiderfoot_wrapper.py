"""
SpiderFoot 封装工具 - 基于 SpiderFoot CLI

用于 Agent 信息收集阶段，对目标执行被动信息收集扫描。
通过 tool_paths 获取 SpiderFoot 入口脚本路径，执行 CLI 命令并解析 JSON 输出。

使用方法:
    from app.tools.spiderfoot_wrapper import SpiderFootWrapper, query_spiderfoot

    # 方式1: 使用类
    wrapper = SpiderFootWrapper()
    result = wrapper.scan('example.edu.cn')
    if result['success']:
        print(f"发现 {result['count']} 条结果")

    # 方式2: 便捷函数
    result = query_spiderfoot('example.edu.cn')

依赖:
    SpiderFoot 源码位于 app/tools/spiderfoot-src/sf.py
"""

import json
import subprocess
import sys
import time

from app.tools.tool_paths import get_spiderfoot_path


class SpiderFootWrapper:
    """SpiderFoot CLI 封装工具"""

    def __init__(self):
        try:
            self.sf_path = get_spiderfoot_path()
        except FileNotFoundError as e:
            self.sf_path = ""
            self._init_error = str(e)

    def scan(self, target: str, timeout: int = 600) -> dict:
        """
        对目标执行被动信息收集扫描

        参数:
            target: 扫描目标（域名或 IP）
            timeout: 扫描超时时间（秒），默认 600

        返回:
            成功: {"success": True, "results": [...], "count": N, "scan_time": T}
            SpiderFoot 不可用: {"success": False, "error": "SpiderFoot未安装: ..."}
        """
        if not self.sf_path:
            return {"success": False, "error": f"SpiderFoot未安装: {self._init_error}"}

        cmd = [sys.executable, self.sf_path, "-s", target, "-U", "passive", "-o", "json"]

        try:
            start_time = time.time()
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                encoding="utf-8",
                errors="replace",
            )
            scan_time = round(time.time() - start_time, 2)

            if proc.returncode != 0 and not proc.stdout:
                return {"success": False, "error": f"SpiderFoot执行失败: {proc.stderr.strip()}"}

            try:
                results = json.loads(proc.stdout)
            except json.JSONDecodeError:
                results = []
                for line in proc.stdout.strip().splitlines():
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        parsed = json.loads(line)
                        results.append(parsed)
                    except json.JSONDecodeError:
                        continue
                if not results:
                    return {"success": False, "error": f"SpiderFoot输出解析失败: {proc.stdout[:200]}"}

            if not isinstance(results, list):
                results = [results]

            return {
                "success": True,
                "results": results,
                "count": len(results),
                "scan_time": scan_time,
                "command": ' '.join(cmd),
            }
        except subprocess.TimeoutExpired:
            return {"success": False, "error": f"SpiderFoot扫描超时（超过 {timeout} 秒）"}
        except Exception as e:
            return {"success": False, "error": f"SpiderFoot执行异常: {str(e)}"}


def query_spiderfoot(target: str, timeout: int = 600) -> dict:
    """便捷函数：执行 SpiderFoot 被动扫描"""
    wrapper = SpiderFootWrapper()
    return wrapper.scan(target, timeout)
