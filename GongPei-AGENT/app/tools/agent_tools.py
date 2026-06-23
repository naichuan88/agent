"""
通用 Agent 工具函数模块

提供通用对话和渗透测试节点共享的 LangChain 工具函数
"""

from langchain_core.tools import tool

from app.tools.bash_tools import execute_command, is_dangerous_command, request_authorization
from app.tools.file_tools import read_file, write_file
from app.tools.hydra_wrapper import HydraWrapper
from app.tools.sqlmap_wrapper import SqlmapWrapper

_hydra = HydraWrapper()
_sqlmap = SqlmapWrapper()


@tool
def write_file_tool(file_path: str, content: str) -> str:
    """
    写入内容到指定文件

    参数:
        file_path: 文件路径（绝对路径或相对路径）
        content: 要写入的文件内容

    返回:
        成功消息字符串
    """
    return write_file(file_path, content)


@tool
def read_file_tool(file_path: str) -> str:
    """
    读取指定文件的内容

    参数:
        file_path: 文件路径（绝对路径或相对路径）

    返回:
        文件内容字符串
    """
    return read_file(file_path)


@tool
def bash_tool(command: str) -> str:
    """
    执行系统命令

    参数:
        command: 要执行的系统命令

    返回:
        命令执行结果
    """
    if not command or not command.strip():
        return "错误：命令不能为空"

    try:
        if is_dangerous_command(command):
            if request_authorization(command):
                return execute_command(command)
            else:
                return "⚠️ 用户明确拒绝执行此危险操作。请立即停止尝试删除、格式化或其他危险操作。"
        else:
            return execute_command(command)
    except FileNotFoundError as e:
        return f"错误：{str(e)}"
    except PermissionError as e:
        return f"错误：{str(e)}"
    except Exception as e:
        return f"错误：{str(e)}"


@tool
def hydra_ssh_brute(target: str, port: int = 22) -> str:
    """
    SSH 弱口令爆破

    参数:
        target: 目标主机（域名或IP）
        port: 目标端口，默认 22

    返回:
        爆破结果字符串
    """
    result = _hydra.brute_force_ssh(target, port)
    if result["success"]:
        credentials = "\n".join([f"  - {r['username']}/{r['password']}" for r in result["results"]])
        return f"✅ 找到 {result['count']} 组有效凭证:\n{credentials}\n扫描耗时: {result['scan_time']:.2f}秒"
    else:
        return f"❌ {result.get('error', '爆破失败')}"


@tool
def sqlmap_scan_url(url: str, data: str = None, cookie: str = None, level: int = 1, risk: int = 1, technique: str = "BEUSTQ", dbms: str = None, tamper: str = None) -> str:
    """
    对目标URL进行SQL注入检测

    参数:
        url: 目标URL（必须包含参数，如 http://target/page?id=1）
        data: POST数据（如 "username=admin&password=test"），GET请求不需要
        cookie: Cookie值（如 "PHPSESSID=abc123"）
        level: 检测级别（1-5），级别越高检测越全面但越慢，默认1
        risk: 风险级别（1-3），风险越高可能造成数据修改，默认1
        technique: 注入技术，默认BEUSTQ。B=布尔盲注,E=报错注入,U=联合查询,S=堆叠查询,T=时间盲注,Q=内联查询
        dbms: 指定后端数据库类型（如 mysql, mssql, oracle, pgsql），不指定则自动检测
        tamper: 混淆脚本名称（如 "space2comment,between"），用于绕过WAF

    返回:
        SQL注入检测结果字符串
    """
    result = _sqlmap.scan_url(url, data=data, cookie=cookie, level=level, risk=risk, technique=technique, dbms=dbms, tamper=tamper)
    if not result.get("success"):
        return f"❌ {result.get('error', '检测失败')}"
    if result.get("injection_found"):
        info_parts = ["✅ 发现SQL注入漏洞！"]
        if result.get("injections"):
            info_parts.append("注入参数: " + "; ".join(result["injections"]))
        if result.get("dbms"):
            info_parts.append(f"后端数据库: {result['dbms']}")
        if result.get("banner"):
            info_parts.append(f"数据库Banner: {result['banner']}")
        if result.get("current_db"):
            info_parts.append(f"当前数据库: {result['current_db']}")
        if result.get("current_user"):
            info_parts.append(f"当前用户: {result['current_user']}")
        if result.get("is_dba"):
            info_parts.append("⚠️ 当前用户为DBA（数据库管理员）")
        info_parts.append(f"扫描耗时: {result['scan_time']:.2f}秒")
        return "\n".join(info_parts)
    else:
        return f"❌ 未发现SQL注入漏洞。扫描耗时: {result.get('scan_time', 0):.2f}秒"


@tool
def sqlmap_scan_forms(url: str, cookie: str = None, level: int = 1, risk: int = 1) -> str:
    """
    自动解析页面表单并进行SQL注入检测

    参数:
        url: 包含表单的目标页面URL
        cookie: Cookie值（如 "PHPSESSID=abc123"）
        level: 检测级别（1-5），默认1
        risk: 风险级别（1-3），默认1

    返回:
        SQL注入检测结果字符串
    """
    result = _sqlmap.scan_forms(url, cookie=cookie, level=level, risk=risk)
    if not result.get("success"):
        return f"❌ {result.get('error', '检测失败')}"
    if result.get("injection_found"):
        info_parts = ["✅ 发现SQL注入漏洞！"]
        if result.get("injections"):
            info_parts.append("注入参数: " + "; ".join(result["injections"]))
        if result.get("dbms"):
            info_parts.append(f"后端数据库: {result['dbms']}")
        if result.get("banner"):
            info_parts.append(f"数据库Banner: {result['banner']}")
        info_parts.append(f"扫描耗时: {result['scan_time']:.2f}秒")
        return "\n".join(info_parts)
    else:
        return f"❌ 未发现SQL注入漏洞。扫描耗时: {result.get('scan_time', 0):.2f}秒"


@tool
def sqlmap_get_dbs(url: str, data: str = None, cookie: str = None, dbms: str = None) -> str:
    """
    枚举后端数据库列表（需已确认存在SQL注入点）

    参数:
        url: 已确认存在注入的目标URL
        data: POST数据
        cookie: Cookie值
        dbms: 指定后端数据库类型（如 mysql, mssql, oracle, pgsql）

    返回:
        数据库列表字符串
    """
    result = _sqlmap.get_dbs(url, data=data, cookie=cookie, dbms=dbms)
    if not result.get("success"):
        return f"❌ {result.get('error', '枚举失败')}"
    if result.get("databases"):
        db_list = "\n".join([f"  - {db}" for db in result["databases"]])
        return f"✅ 发现 {result['count']} 个数据库:\n{db_list}\n扫描耗时: {result['scan_time']:.2f}秒"
    else:
        return f"❌ 未枚举到数据库。扫描耗时: {result.get('scan_time', 0):.2f}秒"


@tool
def sqlmap_get_banner(url: str, data: str = None, cookie: str = None, dbms: str = None) -> str:
    """
    获取数据库Banner信息（需已确认存在SQL注入点）

    参数:
        url: 已确认存在注入的目标URL
        data: POST数据
        cookie: Cookie值
        dbms: 指定后端数据库类型（如 mysql, mssql, oracle, pgsql）

    返回:
        数据库Banner信息字符串
    """
    result = _sqlmap.get_banner(url, data=data, cookie=cookie, dbms=dbms)
    if not result.get("success"):
        return f"❌ {result.get('error', '获取失败')}"
    if result.get("banner"):
        return f"✅ 数据库Banner: {result['banner']}\n扫描耗时: {result['scan_time']:.2f}秒"
    else:
        return f"❌ 未获取到Banner信息。扫描耗时: {result.get('scan_time', 0):.2f}秒"


@tool
def hydra_ftp_brute(target: str, port: int = 21) -> str:
    """
    FTP 弱口令爆破

    参数:
        target: 目标主机（域名或IP）
        port: 目标端口，默认 21

    返回:
        爆破结果字符串
    """
    result = _hydra.brute_force_ftp(target, port)
    if result["success"]:
        credentials = "\n".join([f"  - {r['username']}/{r['password']}" for r in result["results"]])
        return f"✅ 找到 {result['count']} 组有效凭证:\n{credentials}\n扫描耗时: {result['scan_time']:.2f}秒"
    else:
        return f"❌ {result.get('error', '爆破失败')}"


@tool
def hydra_http_get_brute(target: str, port: int = 80) -> str:
    """
    HTTP Basic/Digest 认证弱口令爆破

    参数:
        target: 目标主机（域名或IP）
        port: 目标端口，默认 80

    返回:
        爆破结果字符串
    """
    result = _hydra.brute_force_http_get(target, port)
    if result["success"]:
        credentials = "\n".join([f"  - {r['username']}/{r['password']}" for r in result["results"]])
        return f"✅ 找到 {result['count']} 组有效凭证:\n{credentials}\n扫描耗时: {result['scan_time']:.2f}秒"
    else:
        return f"❌ {result.get('error', '爆破失败')}"


@tool
def hydra_http_post_brute(target: str, port: int = 80, form_params: str = None) -> str:
    """
    HTTP POST 表单弱口令爆破

    参数:
        target: 目标主机（域名或IP）
        port: 目标端口，默认 80
        form_params: 表单参数（JSON格式，包含 url, data, success 字段）

    返回:
        爆破结果字符串
    """
    params = None
    if form_params:
        import json
        try:
            params = json.loads(form_params)
        except json.JSONDecodeError:
            return "❌ 表单参数格式错误，应为 JSON 格式"

    result = _hydra.brute_force_http_post(target, port, form_params=params)
    if result["success"]:
        credentials = "\n".join([f"  - {r['username']}/{r['password']}" for r in result["results"]])
        return f"✅ 找到 {result['count']} 组有效凭证:\n{credentials}\n扫描耗时: {result['scan_time']:.2f}秒"
    else:
        return f"❌ {result.get('error', '爆破失败')}"
