"""
sqlmap SQL注入检测工具封装模块

封装 sqlmap 自动化SQL注入检测工具，提供统一的调用接口。
支持多种注入检测模式：URL检测、POST数据检测、表单自动解析等。

安全注意事项：
1. 仅在授权资产范围内使用
2. 默认使用低风险检测级别（level=1, risk=1）
3. 禁止使用 --os-cmd、--os-shell 等系统命令执行功能
4. 禁止使用 --file-write、--file-read 等文件操作功能
5. 检测到注入后仅获取数据库基本信息，不进行数据导出
"""

import subprocess
import sys
import time
from pathlib import Path


def _resolve_sqlmap_path() -> str:
    """获取 sqlmap.py 脚本路径"""
    tools_dir = Path(__file__).resolve().parent
    sqlmap_script = tools_dir / "sqlmap" / "sqlmap.py"
    if sqlmap_script.exists():
        return str(sqlmap_script)
    raise FileNotFoundError(
        f"sqlmap.py 未找到。已检查: {sqlmap_script}"
    )


def _resolve_output_dir() -> str:
    """获取 sqlmap 输出目录"""
    output_dir = Path(__file__).resolve().parent.parent.parent / "data" / "sqlmap_output"
    output_dir.mkdir(parents=True, exist_ok=True)
    return str(output_dir)


class SqlmapWrapper:

    def __init__(self):
        try:
            self.sqlmap_path = _resolve_sqlmap_path()
        except FileNotFoundError:
            self.sqlmap_path = None

    def _build_base_command(self) -> list:
        """构建基础命令（公共参数）"""
        return [
            sys.executable,
            self.sqlmap_path,
            "--batch",
            "--output-dir", _resolve_output_dir(),
        ]

    def _parse_output(self, stdout: str) -> dict:
        """解析 sqlmap 输出，提取关键信息"""
        result = {
            "injection_found": False,
            "injections": [],
            "dbms": None,
            "banner": None,
            "current_db": None,
            "current_user": None,
            "is_dba": False,
            "databases": [],
            "raw_output": stdout,
        }

        lines = stdout.splitlines()
        for line in lines:
            stripped = line.strip()

            if "is vulnerable" in stripped.lower() or "injection" in stripped.lower():
                if "parameter" in stripped.lower() or "is vulnerable" in stripped.lower():
                    result["injection_found"] = True

            if stripped.startswith("Parameter:"):
                result["injections"].append(stripped)
                result["injection_found"] = True

            if "back-end DBMS:" in stripped:
                result["dbms"] = stripped.split("back-end DBMS:")[-1].strip()

            if "banner:" in stripped and "web application" not in stripped.lower():
                banner_val = stripped.split("banner:")[-1].strip().strip("'")
                if banner_val:
                    result["banner"] = banner_val

            if "current database:" in stripped:
                result["current_db"] = stripped.split("current database:")[-1].strip().strip("'")

            if "current user:" in stripped:
                result["current_user"] = stripped.split("current user:")[-1].strip().strip("'")

            if "is DBA:" in stripped:
                result["is_dba"] = "True" in stripped

            if "available databases" in stripped.lower():
                pass

        return result

    def scan_url(
        self,
        url: str,
        data: str = None,
        cookie: str = None,
        level: int = 1,
        risk: int = 1,
        technique: str = "BEUSTQ",
        dbms: str = None,
        tamper: str = None,
        timeout: int = 300,
    ) -> dict:
        """
        对目标URL进行SQL注入检测

        参数:
            url: 目标URL（必须包含参数，如 http://target/page?id=1）
            data: POST数据（如 "username=admin&password=test"）
            cookie: Cookie值（如 "PHPSESSID=abc123"）
            level: 检测级别（1-5），级别越高检测越全面但越慢，默认1
            risk: 风险级别（1-3），风险越高可能造成数据修改，默认1
            technique: 注入技术，默认 BEUSTQ（全部）
                B=布尔盲注, E=报错注入, U=联合查询, S=堆叠查询, T=时间盲注, Q=内联查询
            dbms: 指定后端数据库类型（如 mysql, mssql, oracle, pgsql）
            tamper: 混淆脚本（如 "space2comment,between"）
            timeout: 超时时间（秒），默认300

        返回:
            dict: 包含 injection_found, injections, dbms, banner 等字段
        """
        if self.sqlmap_path is None:
            return {"success": False, "error": "工具未安装: sqlmap"}

        start_time = time.time()

        try:
            command = self._build_base_command()
            command.extend([
                "-u", url,
                "--level", str(level),
                "--risk", str(risk),
                "--technique", technique,
            ])

            if data:
                command.extend(["--data", data])
            if cookie:
                command.extend(["--cookie", cookie])
            if dbms:
                command.extend(["--dbms", dbms])
            if tamper:
                command.extend(["--tamper", tamper])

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

                parsed = self._parse_output(stdout)
                parsed["success"] = True
                parsed["scan_time"] = scan_time
                parsed["command"] = " ".join(command)

                if not parsed["injection_found"] and "all tested parameters do not appear to be injectable" in stdout.lower():
                    parsed["injection_found"] = False
                    parsed["message"] = "未发现SQL注入漏洞"

                return parsed

            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                scan_time = time.time() - start_time
                return {"success": False, "error": f"检测超时（超过 {timeout} 秒）", "scan_time": scan_time}

        except FileNotFoundError:
            scan_time = time.time() - start_time
            return {"success": False, "error": "工具未安装: sqlmap", "scan_time": scan_time}

        except Exception as e:
            scan_time = time.time() - start_time
            return {"success": False, "error": f"检测异常: {str(e)}", "scan_time": scan_time}

    def scan_forms(
        self,
        url: str,
        cookie: str = None,
        level: int = 1,
        risk: int = 1,
        timeout: int = 300,
    ) -> dict:
        """
        自动解析页面表单并进行SQL注入检测

        参数:
            url: 包含表单的目标页面URL
            cookie: Cookie值
            level: 检测级别（1-5），默认1
            risk: 风险级别（1-3），默认1
            timeout: 超时时间（秒），默认300

        返回:
            dict: 包含 injection_found, injections, dbms 等字段
        """
        if self.sqlmap_path is None:
            return {"success": False, "error": "工具未安装: sqlmap"}

        start_time = time.time()

        try:
            command = self._build_base_command()
            command.extend([
                "-u", url,
                "--forms",
                "--level", str(level),
                "--risk", str(risk),
            ])

            if cookie:
                command.extend(["--cookie", cookie])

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

                parsed = self._parse_output(stdout)
                parsed["success"] = True
                parsed["scan_time"] = scan_time
                parsed["command"] = " ".join(command)

                if not parsed["injection_found"] and "all tested parameters do not appear to be injectable" in stdout.lower():
                    parsed["injection_found"] = False
                    parsed["message"] = "未发现SQL注入漏洞"

                return parsed

            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                scan_time = time.time() - start_time
                return {"success": False, "error": f"检测超时（超过 {timeout} 秒）", "scan_time": scan_time}

        except Exception as e:
            scan_time = time.time() - start_time
            return {"success": False, "error": f"检测异常: {str(e)}", "scan_time": scan_time}

    def get_dbs(
        self,
        url: str,
        data: str = None,
        cookie: str = None,
        dbms: str = None,
        timeout: int = 300,
    ) -> dict:
        """
        枚举后端数据库（需已确认存在注入点）

        参数:
            url: 已确认存在注入的目标URL
            data: POST数据
            cookie: Cookie值
            dbms: 指定后端数据库类型
            timeout: 超时时间（秒），默认300

        返回:
            dict: 包含 databases 列表
        """
        if self.sqlmap_path is None:
            return {"success": False, "error": "工具未安装: sqlmap"}

        start_time = time.time()

        try:
            command = self._build_base_command()
            command.extend([
                "-u", url,
                "--dbs",
                "--level", "1",
                "--risk", "1",
            ])

            if data:
                command.extend(["--data", data])
            if cookie:
                command.extend(["--cookie", cookie])
            if dbms:
                command.extend(["--dbms", dbms])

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

                databases = []
                in_db_section = False
                for line in stdout.splitlines():
                    stripped = line.strip()
                    if "available databases" in stripped.lower():
                        in_db_section = True
                        continue
                    if in_db_section:
                        if stripped.startswith("[*]"):
                            databases.append(stripped[3:].strip())
                        elif stripped == "" and databases:
                            break

                return {
                    "success": True,
                    "databases": databases,
                    "count": len(databases),
                    "scan_time": scan_time,
                    "command": " ".join(command),
                }

            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                scan_time = time.time() - start_time
                return {"success": False, "error": f"枚举超时（超过 {timeout} 秒）", "scan_time": scan_time}

        except Exception as e:
            scan_time = time.time() - start_time
            return {"success": False, "error": f"枚举异常: {str(e)}", "scan_time": scan_time}

    def get_banner(
        self,
        url: str,
        data: str = None,
        cookie: str = None,
        dbms: str = None,
        timeout: int = 300,
    ) -> dict:
        """
        获取数据库Banner信息（需已确认存在注入点）

        参数:
            url: 已确认存在注入的目标URL
            data: POST数据
            cookie: Cookie值
            dbms: 指定后端数据库类型
            timeout: 超时时间（秒），默认300

        返回:
            dict: 包含 banner 信息
        """
        if self.sqlmap_path is None:
            return {"success": False, "error": "工具未安装: sqlmap"}

        start_time = time.time()

        try:
            command = self._build_base_command()
            command.extend([
                "-u", url,
                "--banner",
                "--level", "1",
                "--risk", "1",
            ])

            if data:
                command.extend(["--data", data])
            if cookie:
                command.extend(["--cookie", cookie])
            if dbms:
                command.extend(["--dbms", dbms])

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

                banner = None
                for line in stdout.splitlines():
                    stripped = line.strip()
                    if "banner:" in stripped and "web application" not in stripped.lower():
                        banner = stripped.split("banner:")[-1].strip().strip("'")

                return {
                    "success": True,
                    "banner": banner,
                    "scan_time": scan_time,
                    "command": " ".join(command),
                }

            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                scan_time = time.time() - start_time
                return {"success": False, "error": f"获取超时（超过 {timeout} 秒）", "scan_time": scan_time}

        except Exception as e:
            scan_time = time.time() - start_time
            return {"success": False, "error": f"获取异常: {str(e)}", "scan_time": scan_time}
