"""
WHOIS 查询工具 - 支持多种数据源自动切换

用于 Agent 信息收集阶段，查询域名注册信息（注册商、创建时间、过期时间、DNS 服务器等）。
内置 4 种数据源，按优先级自动切换，确保在国内网络环境下也能正常使用。

使用方法:
    from app.tools.whois_tool import WhoisTool, query_whois

    # 方式1: 使用类（可复用实例）
    tool = WhoisTool(timeout=15)
    result = tool.query('baidu.com')
    if result.success:
        print(result.registrar)        # 注册商
        print(result.creation_date)    # 创建时间
        print(result.expiration_date)  # 过期时间
        print(result.name_servers)     # DNS 服务器列表
        print(result.source)           # 数据来源

    # 方式2: 便捷函数（一行调用）
    result = query_whois('baidu.com')
    print(result['registrar'])

    # 获取完整字典
    result_dict = result.to_dict()

数据源优先级:
    1. 爱站网 (whois.aizhan.com)  - 国内首选，数据最全，无需翻墙
    2. RDAP (rdap.org)            - 国际标准 API，返回结构化 JSON
    3. RDAP (verisign)            - Verisign 备用 RDAP 服务
    4. Socket WHOIS               - 直接查询 WHOIS 服务器，最底层

参数说明:
    timeout: int  - 查询超时时间（秒），默认 10

返回字段 (WhoisResult):
    domain:         str   - 域名
    registrar:      str   - 注册商
    registrant:     str   - 注册人
    name_servers:   list  - DNS 服务器列表
    creation_date:  str   - 创建时间
    expiration_date:str   - 过期时间
    updated_date:   str   - 更新时间
    status:         str   - 域名状态
    raw_data:       str   - 原始数据
    source:         str   - 数据来源名称
    success:        bool  - 是否查询成功
    error:          str   - 错误信息（失败时）

注意事项:
    - 输入域名时不需要带 http:// 或 https:// 前缀
    - 工具会自动去除协议前缀，提取纯域名
    - 所有数据源均失败时，success=False，error 字段包含原因
    - 仅用于授权范围内的信息收集

命令行测试:
    python app/tools/whois_tool.py baidu.com
    python app/tools/whois_tool.py example.com
"""

import re
import urllib.request
import json
import socket
from dataclasses import dataclass


@dataclass
class WhoisResult:
    """WHOIS 查询结果"""
    domain: str = ""
    registrar: str = ""
    registrant: str = ""
    name_servers: list = None
    creation_date: str = ""
    expiration_date: str = ""
    updated_date: str = ""
    status: str = ""
    raw_data: str = ""
    source: str = ""
    success: bool = False
    error: str = ""
    command: str = ""
    
    def __post_init__(self):
        if self.name_servers is None:
            self.name_servers = []
    
    def to_dict(self) -> dict:
        return {
            "domain": self.domain,
            "registrar": self.registrar,
            "registrant": self.registrant,
            "name_servers": self.name_servers,
            "creation_date": self.creation_date,
            "expiration_date": self.expiration_date,
            "updated_date": self.updated_date,
            "status": self.status,
            "raw_data": self.raw_data,
            "source": self.source,
            "success": self.success,
            "error": self.error,
            "command": self.command,
        }


class WhoisTool:
    """WHOIS 查询工具，支持多种数据源自动切换"""
    
    def __init__(self, timeout: int = 10):
        self.timeout = timeout
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        }
    
    def query(self, domain: str) -> WhoisResult:
        """
        查询域名的 WHOIS 信息
        
        Args:
            domain: 要查询的域名 (如 baidu.com)
            
        Returns:
            WhoisResult 对象，包含查询结果或错误信息
        """
        domain = domain.lower().strip()
        # 移除协议前缀，兼容 http:// 和 https://
        domain = re.sub(r'^https?://', '', domain)
        # 提取域名部分（去除路径）
        domain = domain.split('/')[0]
        
        result = WhoisResult(domain=domain)
        
        methods = [
            ("爱站网 (chinaz)", self._query_aizhan),
            ("RDAP (rdap.org)", self._query_rdap),
            ("RDAP (verisign)", self._query_rdap_verisign),
            ("Socket WHOIS", self._query_socket),
        ]

        result.command = f"WHOIS查询: {domain} 数据源: {', '.join(n for n, _ in methods)}"
        
        for name, method in methods:
            try:
                data = method(domain)
                if data and data.get("success"):
                    result = self._merge_result(result, data)
                    result.source = name
                    return result
            except Exception:
                continue
        
        result.error = "所有数据源均无法访问"
        return result
    
    def _query_rdap(self, domain: str) -> dict:
        """通过 RDAP 查询"""
        url = f"https://rdap.org/domain/{domain}"
        req = urllib.request.Request(url, headers=self.headers)
        
        with urllib.request.urlopen(req, timeout=self.timeout) as response:
            data = json.loads(response.read().decode('utf-8'))
        
        result = {"success": True}
        result["raw_data"] = json.dumps(data, ensure_ascii=False)
        
        result["domain"] = data.get("name", "")
        
        if "events" in data:
            for event in data.get("events", []):
                action = event.get("eventAction", "")
                date = event.get("eventDate", "")
                if "creation" in action.lower():
                    result["creation_date"] = date
                elif "expiration" in action.lower():
                    result["expiration_date"] = date
                elif "last changed" in action.lower():
                    result["updated_date"] = date
        
        if "nameservers" in data:
            result["name_servers"] = [ns.get("ldhName", "") for ns in data.get("nameservers", [])]
        
        if "status" in data:
            result["status"] = ", ".join(data.get("status", []))
        
        return result
    
    def _query_rdap_verisign(self, domain: str) -> dict:
        """通过 Verisign RDAP 查询"""
        url = f"https://rdap.verisign.com/com/v1/{domain}"
        req = urllib.request.Request(url, headers=self.headers)
        
        with urllib.request.urlopen(req, timeout=self.timeout) as response:
            data = json.loads(response.read().decode('utf-8'))
        
        result = {"success": True}
        result["raw_data"] = json.dumps(data, ensure_ascii=False)
        result["domain"] = data.get("name", "")
        
        if "events" in data:
            for event in data.get("events", []):
                action = event.get("eventAction", "")
                date = event.get("eventDate", "")
                if "creation" in action.lower():
                    result["creation_date"] = date
                elif "expiration" in action.lower():
                    result["expiration_date"] = date
        
        if "nameservers" in data:
            result["name_servers"] = [ns.get("ldhName", "") for ns in data.get("nameservers", [])]
        
        return result
    
    def _query_socket(self, domain: str) -> dict:
        """通过 Socket 直接查询 WHOIS 服务器"""
        tld = domain.split('.')[-1] if '.' in domain else 'com'
        
        servers = {
            'com': 'com.whois-servers.net',
            'net': 'net.whois-servers.net',
            'org': 'org.whois-servers.net',
            'cn': 'cn.whois-servers.net',
            'io': 'io.whois-servers.net',
            'cc': 'ccwhois.verisign.com',
            'show': 'ccwhois.verisign.com',
            'top': 'top.whois-servers.net',
            'vip': 'vip.whois-servers.net',
        }
        
        whois_server = servers.get(tld, 'whois.verisign-grs.com')
        
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(self.timeout)
        try:
            s.connect((whois_server, 43))
            s.send((domain + '\r\n').encode('utf-8'))

            response = b''
            while True:
                data = s.recv(4096)
                if not data:
                    break
                response += data
        finally:
            s.close()
        raw = response.decode('utf-8', errors='ignore')
        
        result = {"success": True, "raw_data": raw}
        
        lines = raw.split('\n')
        for line in lines:
            line = line.strip()
            if ':' in line:
                key, value = line.split(':', 1)
                key = key.strip().lower()
                value = value.strip()
                
                if 'registrar' in key and not result.get('registrar'):
                    result['registrar'] = value
                elif 'creation' in key or 'created' in key:
                    if not result.get('creation_date'):
                        result['creation_date'] = value
                elif 'expir' in key or 'expiration' in key:
                    if not result.get('expiration_date'):
                        result['expiration_date'] = value
                elif 'name server' in key or 'name servers' in key or 'nserver' in key:
                    if 'name_servers' not in result:
                        result['name_servers'] = []
                    result['name_servers'].append(value)
        
        return result
    
    def _query_aizhan(self, domain: str) -> dict:
        """通过爱站网查询 (国内可用)"""
        url = f"https://whois.aizhan.com/{domain}/"
        req = urllib.request.Request(url, headers=self.headers)
        
        with urllib.request.urlopen(req, timeout=self.timeout) as response:
            content = response.read().decode('utf-8')
        
        result = {"success": True, "raw_data": content[:2000]}

        # 匹配格式: <td>注册商</td>...<td>实际值</td>
        patterns = {
            'registrar': r'注册商\s*</td>\s*<td[^>]*>([^<]+)',
            'creation_date': r'创建时间\s*</td>\s*<td[^>]*><span[^>]*>([^<]+)',
            'expiration_date': r'过期时间\s*</td>\s*<td[^>]*><span[^>]*>([^<]+)',
            'updated_date': r'更新时间\s*</td>\s*<td[^>]*><span[^>]*>([^<]+)',
        }
        
        for key, pattern in patterns.items():
            match = re.search(pattern, content)
            if match:
                result[key] = match.group(1).strip()
        
        # DNS 服务器 - 格式: <td>DNS服务器</td>...<td>ns1.baidu.com - 1.2.3.4</td>
        ns_pattern = r'DNS服务器\s*</td>\s*<td[^>]*>([^<]+)'
        ns_matches = re.findall(ns_pattern, content)
        if ns_matches:
            result['name_servers'] = []
            for ns in ns_matches:
                ns_clean = ns.strip().split(' - ')[0]
                # 过滤掉 JavaScript 代码片段
                if ns_clean and '+' not in ns_clean and len(ns_clean) > 3:
                    result['name_servers'].append(ns_clean)
        
        if len(result.get('raw_data', '')) < 100:
            result['success'] = False
        
        return result
    
    def _merge_result(self, result: WhoisResult, data: dict) -> WhoisResult:
        """合并查询结果"""
        for key in ['registrar', 'creation_date', 'expiration_date', 
                    'updated_date', 'name_servers', 'status', 'raw_data']:
            if key in data and data[key]:
                setattr(result, key, data[key])
        
        result.success = True
        return result


def query_whois(domain: str) -> dict:
    """
    便捷函数：查询域名的 WHOIS 信息
    
    Args:
        domain: 要查询的域名
        
    Returns:
        dict: WHOIS 查询结果
    """
    tool = WhoisTool()
    result = tool.query(domain)
    return result.to_dict()


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        domain = sys.argv[1]
    else:
        domain = "baidu.com"
    
    print(f"查询: {domain}")
    print("-" * 50)
    
    result = query_whois(domain)
    
    if result["success"]:
        print(f"数据来源: {result['source']}")
        print(f"域名: {result['domain']}")
        print(f"注册商: {result['registrar']}")
        print(f"创建时间: {result['creation_date']}")
        print(f"过期时间: {result['expiration_date']}")
        print(f"DNS服务器: {', '.join(result['name_servers'])}")
    else:
        print(f"查询失败: {result['error']}")
