"""
DNS 查询工具 - 基于 dnspython 库

用于 Agent 信息收集阶段，查询域名的各类 DNS 记录（A、AAAA、MX、NS、CNAME、TXT）。
对每种记录类型独立查询，部分记录无答案不影响其他记录返回。

使用方法:
    from app.tools.dns_tool import DnsTool, query_dns

    # 方式1: 使用类（可复用实例）
    tool = DnsTool()
    result = tool.query('example.edu.cn')
    if result['success']:
        print(result['records']['A'])
        print(result['records']['MX'])

    # 方式2: 便捷函数
    result = query_dns('example.edu.cn')

依赖:
    dnspython>=2.8.0（已在 requirements.txt 中声明）
"""

import dns.resolver
import dns.exception


class DnsTool:
    """DNS 查询工具，封装 dnspython 库"""

    RECORD_TYPES = ["A", "AAAA", "MX", "NS", "CNAME", "TXT"]

    def __init__(self, timeout: int = 10):
        self.timeout = timeout

    def query(self, domain: str) -> dict:
        """
        查询域名的多种 DNS 记录

        参数:
            domain: 目标域名（如 example.edu.cn）

        返回:
            成功: {"success": True, "records": {"A": [...], ...}, "domain": "..."}
            失败: {"success": False, "error": "DNS查询失败: ...", "domain": "..."}
        """
        domain = domain.lower().strip()
        if domain.startswith(("http://", "https://")):
            domain = domain.split("/")[2]

        resolver = dns.resolver.Resolver()
        resolver.timeout = self.timeout
        resolver.lifetime = self.timeout

        command_str = f"DNS查询: {domain} 记录类型: {', '.join(self.RECORD_TYPES)}"

        records: dict[str, list[str]] = {}
        has_any_record = False
        first_error: str | None = None

        for rtype in self.RECORD_TYPES:
            try:
                answers = resolver.resolve(domain, rtype)
                values = []
                for rdata in answers:
                    if rtype == "MX":
                        values.append(str(rdata.exchange).rstrip("."))
                    else:
                        values.append(str(rdata).rstrip("."))
                if values:
                    records[rtype] = values
                    has_any_record = True
            except dns.resolver.NXDOMAIN:
                if first_error is None:
                    first_error = f"域名 {domain} 不存在（NXDOMAIN）"
            except dns.resolver.NoNameservers:
                if first_error is None:
                    first_error = "DNS 服务器无响应"
            except dns.exception.Timeout:
                if first_error is None:
                    first_error = f"DNS 查询超时（超过 {self.timeout} 秒）"
            except dns.resolver.NoAnswer:
                pass
            except Exception as e:
                if first_error is None:
                    first_error = f"DNS 查询异常: {e}"

        if has_any_record:
            return {"success": True, "records": records, "domain": domain, "command": command_str}

        error_msg = first_error or f"域名 {domain} 无任何记录"
        return {"success": False, "error": f"DNS查询失败: {error_msg}", "domain": domain, "command": command_str}


def query_dns(domain: str) -> dict:
    """便捷函数：查询域名 DNS 记录"""
    tool = DnsTool()
    return tool.query(domain)
