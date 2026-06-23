"""
Shodan 查询工具 - 封装 shodan 库

用于 Agent 信息收集阶段，查询 IP 地址的开放端口、操作系统、组织、漏洞等信息。
API Key 从环境变量 SHODAN_API_KEY 读取。

使用方法:
    from app.tools.shodan_tool import ShodanTool, query_shodan

    # 方式1: 使用类
    tool = ShodanTool()
    result = tool.host('1.2.3.4')
    if result['success']:
        print(result['ports'])
        print(result['vulns'])

    # 方式2: 便捷函数
    result = query_shodan('1.2.3.4')

依赖:
    shodan>=1.31.0（已在 requirements.txt 中声明）
    环境变量 SHODAN_API_KEY
"""

import os

import shodan


class ShodanTool:
    """Shodan 查询工具，封装 shodan 库"""

    def __init__(self):
        self.api_key = os.environ.get("SHODAN_API_KEY", "")

    def host(self, ip: str) -> dict:
        """
        查询 IP 地址的 Shodan 信息

        参数:
            ip: 目标 IP 地址

        返回:
            成功: {"success": True, "ip": "...", "ports": [...], "os": "...", "org": "...", "vulns": [...], "hostnames": [...]}
            API Key 未配置: {"success": False, "error": "Shodan API Key 未配置，请设置环境变量 SHODAN_API_KEY"}
            查询失败: {"success": False, "error": "Shodan查询失败: ..."}
        """
        if not self.api_key:
            return {"success": False, "error": "Shodan API Key 未配置，请设置环境变量 SHODAN_API_KEY"}

        try:
            api = shodan.Shodan(self.api_key)
            result = api.host(ip)

            return {
                "success": True,
                "ip": ip,
                "ports": result.get("ports", []),
                "os": result.get("os", "") or "",
                "org": result.get("org", "") or "",
                "vulns": result.get("vulns", []),
                "hostnames": result.get("hostnames", []),
                "command": f"Shodan查询: api.host({ip})",
            }
        except shodan.APIError as e:
            return {"success": False, "error": f"Shodan查询失败: {str(e)}"}
        except Exception as e:
            return {"success": False, "error": f"Shodan查询失败: {str(e)}"}


def query_shodan(ip: str) -> dict:
    """便捷函数：查询 IP 的 Shodan 信息"""
    tool = ShodanTool()
    return tool.host(ip)
