"""
sqlmap SQL注入检测工具测试

测试覆盖：
- 工具不可用处理
- URL扫描命令构建
- 表单扫描命令构建
- 数据库枚举命令构建
- Banner获取命令构建
- 输出解析逻辑
- 超时处理
"""

import subprocess
from unittest.mock import MagicMock, patch

import pytest


class TestSqlmapWrapper:

    def test_工具不可用时返回错误(self):
        from app.tools.sqlmap_wrapper import SqlmapWrapper
        with patch("app.tools.sqlmap_wrapper._resolve_sqlmap_path", side_effect=FileNotFoundError("未找到")):
            wrapper = SqlmapWrapper()
            result = wrapper.scan_url("http://target/page?id=1")
            assert result["success"] is False
            assert "工具未安装" in result["error"]

    def test_url扫描构建正确命令(self):
        from app.tools.sqlmap_wrapper import SqlmapWrapper
        with patch("app.tools.sqlmap_wrapper._resolve_sqlmap_path", return_value="/path/sqlmap.py"):
            wrapper = SqlmapWrapper()

        with patch("subprocess.Popen") as mock_popen:
            mock_proc = MagicMock()
            mock_proc.communicate.return_value = ("all tested parameters do not appear to be injectable", "")
            mock_proc.returncode = 0
            mock_popen.return_value = mock_proc

            result = wrapper.scan_url("http://target/page?id=1")
            cmd = " ".join(mock_popen.call_args[0][0])
            assert "sqlmap.py" in cmd
            assert "--batch" in cmd
            assert "http://target/page?id=1" in cmd
            assert "--level" in cmd
            assert "--risk" in cmd

    def test_url扫描带POST数据(self):
        from app.tools.sqlmap_wrapper import SqlmapWrapper
        with patch("app.tools.sqlmap_wrapper._resolve_sqlmap_path", return_value="/path/sqlmap.py"):
            wrapper = SqlmapWrapper()

        with patch("subprocess.Popen") as mock_popen:
            mock_proc = MagicMock()
            mock_proc.communicate.return_value = ("all tested parameters do not appear to be injectable", "")
            mock_proc.returncode = 0
            mock_popen.return_value = mock_proc

            wrapper.scan_url("http://target/login", data="username=admin&password=test")
            cmd = " ".join(mock_popen.call_args[0][0])
            assert "--data" in cmd
            assert "username=admin" in cmd

    def test_url扫描带Cookie(self):
        from app.tools.sqlmap_wrapper import SqlmapWrapper
        with patch("app.tools.sqlmap_wrapper._resolve_sqlmap_path", return_value="/path/sqlmap.py"):
            wrapper = SqlmapWrapper()

        with patch("subprocess.Popen") as mock_popen:
            mock_proc = MagicMock()
            mock_proc.communicate.return_value = ("all tested parameters do not appear to be injectable", "")
            mock_proc.returncode = 0
            mock_popen.return_value = mock_proc

            wrapper.scan_url("http://target/page?id=1", cookie="PHPSESSID=abc123")
            cmd = " ".join(mock_popen.call_args[0][0])
            assert "--cookie" in cmd
            assert "PHPSESSID=abc123" in cmd

    def test_url扫描指定数据库类型(self):
        from app.tools.sqlmap_wrapper import SqlmapWrapper
        with patch("app.tools.sqlmap_wrapper._resolve_sqlmap_path", return_value="/path/sqlmap.py"):
            wrapper = SqlmapWrapper()

        with patch("subprocess.Popen") as mock_popen:
            mock_proc = MagicMock()
            mock_proc.communicate.return_value = ("all tested parameters do not appear to be injectable", "")
            mock_proc.returncode = 0
            mock_popen.return_value = mock_proc

            wrapper.scan_url("http://target/page?id=1", dbms="mysql")
            cmd = " ".join(mock_popen.call_args[0][0])
            assert "--dbms" in cmd
            assert "mysql" in cmd

    def test_url扫描使用混淆脚本(self):
        from app.tools.sqlmap_wrapper import SqlmapWrapper
        with patch("app.tools.sqlmap_wrapper._resolve_sqlmap_path", return_value="/path/sqlmap.py"):
            wrapper = SqlmapWrapper()

        with patch("subprocess.Popen") as mock_popen:
            mock_proc = MagicMock()
            mock_proc.communicate.return_value = ("all tested parameters do not appear to be injectable", "")
            mock_proc.returncode = 0
            mock_popen.return_value = mock_proc

            wrapper.scan_url("http://target/page?id=1", tamper="space2comment,between")
            cmd = " ".join(mock_popen.call_args[0][0])
            assert "--tamper" in cmd
            assert "space2comment" in cmd

    def test_表单扫描构建正确命令(self):
        from app.tools.sqlmap_wrapper import SqlmapWrapper
        with patch("app.tools.sqlmap_wrapper._resolve_sqlmap_path", return_value="/path/sqlmap.py"):
            wrapper = SqlmapWrapper()

        with patch("subprocess.Popen") as mock_popen:
            mock_proc = MagicMock()
            mock_proc.communicate.return_value = ("all tested parameters do not appear to be injectable", "")
            mock_proc.returncode = 0
            mock_popen.return_value = mock_proc

            wrapper.scan_forms("http://target/login")
            cmd = " ".join(mock_popen.call_args[0][0])
            assert "--forms" in cmd
            assert "http://target/login" in cmd

    def test_解析注入成功输出(self):
        from app.tools.sqlmap_wrapper import SqlmapWrapper
        with patch("app.tools.sqlmap_wrapper._resolve_sqlmap_path", return_value="/path/sqlmap.py"):
            wrapper = SqlmapWrapper()

        with patch("subprocess.Popen") as mock_popen:
            mock_proc = MagicMock()
            mock_proc.communicate.return_value = (
                "Parameter: id (GET)\n"
                "    Type: boolean-based blind\n"
                "back-end DBMS: MySQL >= 5.6\n"
                "banner: 'MySQL 5.7.32'\n"
                "current database: 'webapp_db'\n"
                "current user: 'root@localhost'\n"
                "is DBA: True\n",
                ""
            )
            mock_proc.returncode = 0
            mock_popen.return_value = mock_proc

            result = wrapper.scan_url("http://target/page?id=1")
            assert result["success"] is True
            assert result["injection_found"] is True
            assert result["dbms"] == "MySQL >= 5.6"
            assert result["banner"] == "MySQL 5.7.32"
            assert result["current_db"] == "webapp_db"
            assert result["current_user"] == "root@localhost"
            assert result["is_dba"] is True

    def test_解析未发现注入输出(self):
        from app.tools.sqlmap_wrapper import SqlmapWrapper
        with patch("app.tools.sqlmap_wrapper._resolve_sqlmap_path", return_value="/path/sqlmap.py"):
            wrapper = SqlmapWrapper()

        with patch("subprocess.Popen") as mock_popen:
            mock_proc = MagicMock()
            mock_proc.communicate.return_value = (
                "all tested parameters do not appear to be injectable",
                ""
            )
            mock_proc.returncode = 0
            mock_popen.return_value = mock_proc

            result = wrapper.scan_url("http://target/page?id=1")
            assert result["success"] is True
            assert result["injection_found"] is False

    def test_枚举数据库列表(self):
        from app.tools.sqlmap_wrapper import SqlmapWrapper
        with patch("app.tools.sqlmap_wrapper._resolve_sqlmap_path", return_value="/path/sqlmap.py"):
            wrapper = SqlmapWrapper()

        with patch("subprocess.Popen") as mock_popen:
            mock_proc = MagicMock()
            mock_proc.communicate.return_value = (
                "available databases [3]:\n"
                "[*] information_schema\n"
                "[*] mysql\n"
                "[*] webapp_db\n",
                ""
            )
            mock_proc.returncode = 0
            mock_popen.return_value = mock_proc

            result = wrapper.get_dbs("http://target/page?id=1")
            assert result["success"] is True
            assert result["count"] == 3
            assert "information_schema" in result["databases"]
            assert "webapp_db" in result["databases"]

    def test_获取Banner信息(self):
        from app.tools.sqlmap_wrapper import SqlmapWrapper
        with patch("app.tools.sqlmap_wrapper._resolve_sqlmap_path", return_value="/path/sqlmap.py"):
            wrapper = SqlmapWrapper()

        with patch("subprocess.Popen") as mock_popen:
            mock_proc = MagicMock()
            mock_proc.communicate.return_value = (
                "banner: 'MySQL 5.7.32'\n",
                ""
            )
            mock_proc.returncode = 0
            mock_popen.return_value = mock_proc

            result = wrapper.get_banner("http://target/page?id=1")
            assert result["success"] is True
            assert result["banner"] == "MySQL 5.7.32"

    def test_超时返回错误(self):
        from app.tools.sqlmap_wrapper import SqlmapWrapper
        with patch("app.tools.sqlmap_wrapper._resolve_sqlmap_path", return_value="/path/sqlmap.py"):
            wrapper = SqlmapWrapper()

        with patch("subprocess.Popen") as mock_popen:
            mock_proc = MagicMock()
            mock_proc.communicate.side_effect = subprocess.TimeoutExpired("", 1)
            mock_proc.kill = MagicMock()
            mock_proc.wait = MagicMock()
            mock_popen.return_value = mock_proc

            result = wrapper.scan_url("http://target/page?id=1", timeout=1)
            assert result["success"] is False
            assert "超时" in result["error"]

    def test_自定义level和risk(self):
        from app.tools.sqlmap_wrapper import SqlmapWrapper
        with patch("app.tools.sqlmap_wrapper._resolve_sqlmap_path", return_value="/path/sqlmap.py"):
            wrapper = SqlmapWrapper()

        with patch("subprocess.Popen") as mock_popen:
            mock_proc = MagicMock()
            mock_proc.communicate.return_value = ("all tested parameters do not appear to be injectable", "")
            mock_proc.returncode = 0
            mock_popen.return_value = mock_proc

            wrapper.scan_url("http://target/page?id=1", level=3, risk=2)
            cmd = mock_popen.call_args[0][0]
            assert "3" in cmd
            assert "2" in cmd

    def test_自定义注入技术(self):
        from app.tools.sqlmap_wrapper import SqlmapWrapper
        with patch("app.tools.sqlmap_wrapper._resolve_sqlmap_path", return_value="/path/sqlmap.py"):
            wrapper = SqlmapWrapper()

        with patch("subprocess.Popen") as mock_popen:
            mock_proc = MagicMock()
            mock_proc.communicate.return_value = ("all tested parameters do not appear to be injectable", "")
            mock_proc.returncode = 0
            mock_popen.return_value = mock_proc

            wrapper.scan_url("http://target/page?id=1", technique="EU")
            cmd = " ".join(mock_popen.call_args[0][0])
            assert "--technique" in cmd
            assert "EU" in cmd
