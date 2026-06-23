"""
信息收集汇总节点模块（幂等聚合）

每次调用将本轮结果合并入 recon_results，不覆盖已有数据。
首次聚合合并基础侦察结果，二次聚合合并深度扫描结果。
生成纯数据罗列格式的 final_response。
"""

from typing import Any, Generator
from urllib.parse import urlparse

from langchain_core.messages import AIMessage

from app.nodes.state import WorkflowState


def _collect_directory_paths(recon_results: dict) -> list[str]:
    """从目录扫描结果中收集所有路径"""
    paths = []
    for key in ("directory_scan", "deep_directory_scan"):
        scan_data = recon_results.get(key)
        if not scan_data or not isinstance(scan_data, dict):
            continue
        if not scan_data.get("success"):
            continue
        for r in scan_data.get("results", []):
            path = urlparse(r.get("target_url", "")).path or r.get("target_url", "")
            if path:
                paths.append(path)
    return paths


def _format_dns(data: dict) -> str:
    """格式化DNS查询结果"""
    label_map = {
        "A": "A记录", "AAAA": "AAAA记录", "MX": "MX记录",
        "NS": "NS记录", "CNAME": "CNAME记录", "TXT": "TXT记录",
    }
    lines = []
    for key, value in data.items():
        label = label_map.get(key, key)
        if isinstance(value, list):
            lines.append(f"{label}: {', '.join(str(v) for v in value)}")
        else:
            lines.append(f"{label}: {value}")
    return "\n".join(lines)


def _format_ip_info(data: dict) -> str:
    """格式化IP信息查询结果"""
    label_map = {
        "ip": "IP", "city": "城市", "region": "地区",
        "country": "国家", "org": "组织", "isp": "运营商",
    }
    lines = []
    for key, value in data.items():
        label = label_map.get(key, key)
        lines.append(f"{label}: {value}")
    return "\n".join(lines)


def _format_whois(data: dict) -> str:
    """格式化WHOIS查询结果"""
    label_map = {
        "registrar": "注册机构", "creation_date": "注册时间",
        "expiration_date": "到期时间", "name_servers": "域名服务器",
        "registrant": "注册人", "status": "域名状态",
    }
    lines = []
    for key, value in data.items():
        label = label_map.get(key, key)
        if isinstance(value, list):
            lines.append(f"{label}: {', '.join(str(v) for v in value)}")
        else:
            lines.append(f"{label}: {value}")
    return "\n".join(lines)


def _format_subdomain(data: dict) -> str:
    """格式化子域名列表（从扫描结果字典中提取 subdomains 列表）"""
    if not isinstance(data, dict):
        return str(data)
    subdomains = data.get("subdomains", data.get("results", []))
    if subdomains is None:
        return ""
    if isinstance(subdomains, list):
        return "\n".join(str(item) for item in subdomains)
    return str(data)


def _format_port_scan(data: dict) -> str:
    """格式化端口扫描结果"""
    lines = []
    open_ports = data.get("open_ports", [])
    if isinstance(open_ports, list):
        for port_info in open_ports:
            if isinstance(port_info, dict):
                port = port_info.get("port", "")
                service = port_info.get("service", "")
                lines.append(f"{port}/{service}")
            else:
                lines.append(str(port_info))
    for key, value in data.items():
        if key != "open_ports":
            lines.append(f"{key}: {value}")
    return "\n".join(lines)


def _format_cdn_check(data: dict) -> str:
    """格式化CDN检测结果"""
    if not data.get("success"):
        return f"检测失败: {data.get('error', '未知错误')}"
    if data.get("is_cdn"):
        lines = ["是否使用CDN: 是"]
        if data.get("cdn_provider"):
            lines.append(f"CDN提供商: {data['cdn_provider']}")
        if data.get("ip"):
            lines.append(f"真实IP: {data['ip']}")
        return "\n".join(lines)
    lines = ["是否使用CDN: 否"]
    if data.get("ip"):
        lines.append(f"真实IP: {data['ip']}")
    return "\n".join(lines)


def _format_http_probe(data: dict) -> str:
    """格式化HTTP探测结果"""
    if not data.get("success"):
        return f"探测失败: {data.get('error', '未知错误')}"
    results = data.get("results", [])
    if not results:
        return "未探测到存活HTTP服务"
    blocks = []
    for r in results:
        lines = [f"URL: {r.get('url', '')}"]
        if r.get("status_code") is not None:
            lines.append(f"状态码: {r['status_code']}")
        if r.get("title"):
            lines.append(f"标题: {r['title']}")
        if r.get("tech"):
            lines.append(f"技术栈: {', '.join(str(t) for t in r['tech'])}")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


def _format_web_fetch(data: dict) -> str:
    """格式化网页源码抓取结果"""
    if not data.get("success"):
        return f"抓取失败: {data.get('error', '未知错误')}"
    lines = []
    if data.get("title"):
        lines.append(f"标题: {data['title']}")
    if data.get("status_code") is not None:
        lines.append(f"状态码: {data['status_code']}")
    body = data.get("body", "")
    if body:
        lines.append(f"源码摘要:\n{body[:500]}")
    else:
        lines.append("源码摘要: 未获取到")
    return "\n".join(lines)


def _format_vuln_scan(data: dict) -> str:
    """格式化漏洞扫描结果——去重、按严重程度排序"""
    if not data.get("success"):
        return f"扫描失败: {data.get('error', '未知错误')}"

    vulns = data.get("vulnerabilities", [])
    if not vulns:
        return "未发现已知漏洞"

    seen = set()
    unique_vulns = []
    for v in vulns:
        key = (v.get("name", ""), v.get("severity", ""), v.get("template", ""))
        if key not in seen:
            seen.add(key)
            unique_vulns.append(v)

    severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4, "unknown": 5}
    unique_vulns.sort(key=lambda v: severity_order.get(v.get("severity", "unknown"), 5))

    total = len(unique_vulns)
    critical_high = sum(1 for v in unique_vulns if v.get("severity") in ("critical", "high"))
    medium = sum(1 for v in unique_vulns if v.get("severity") == "medium")
    info_low = sum(1 for v in unique_vulns if v.get("severity") in ("info", "low"))

    lines = [f"共发现 {total} 个问题 (高危: {critical_high}, 中危: {medium}, 低危/信息: {info_low})", ""]

    for v in unique_vulns:
        severity = v.get("severity", "unknown").upper()
        name = v.get("name", "未知漏洞")
        host = v.get("host", v.get("matched-at", ""))
        line = f"[{severity}] {name}"
        if host:
            line += f" — {host}"
        lines.append(line)

    return "\n".join(lines)


def _format_spiderfoot(data: dict) -> str:
    """格式化SpiderFoot被动OSINT收集结果"""
    if not data.get("success"):
        return f"收集失败: {data.get('error', '未知错误')}"
    results = data.get("results", [])
    count = data.get("count", 0)
    if not results:
        return f"共收集 {count} 条结果，无关键发现"
    lines = [f"共收集 {count} 条OSINT结果，关键发现:"]
    for r in results[:20]:
        if isinstance(r, dict):
            data_type = r.get("type", "未知类型")
            data_value = r.get("data", "")
            if data_value:
                lines.append(f"[{data_type}] {data_value}")
        elif isinstance(r, str):
            lines.append(r)
    if count > 20:
        lines.append(f"... 及其他 {count - 20} 条结果")
    return "\n".join(lines)


def _generate_final_response(recon_results: dict) -> str:
    """从 recon_results 生成纯数据罗列格式的 final_response"""
    sections = []

    dir_paths = _collect_directory_paths(recon_results)
    if dir_paths:
        sections.append("## 敏感目录：\n" + "\n".join(dir_paths))

    dns_data = recon_results.get("dns")
    if dns_data and isinstance(dns_data, dict):
        dns_text = _format_dns(dns_data)
        if dns_text:
            sections.append("## DNS查询：\n" + dns_text)

    ip_data = recon_results.get("ip_info")
    if ip_data and isinstance(ip_data, dict):
        ip_text = _format_ip_info(ip_data)
        if ip_text:
            sections.append("## IP查询：\n" + ip_text)

    whois_data = recon_results.get("whois")
    if whois_data and isinstance(whois_data, dict):
        whois_text = _format_whois(whois_data)
        if whois_text:
            sections.append("## Whois信息：\n" + whois_text)

    subdomain_data = recon_results.get("subdomain_enum")
    if subdomain_data and isinstance(subdomain_data, dict):
        subdomain_text = _format_subdomain(subdomain_data)
        if subdomain_text:
            sections.append("## 子域名：\n" + subdomain_text)

    port_data = recon_results.get("port_scan")
    if port_data and isinstance(port_data, dict):
        port_text = _format_port_scan(port_data)
        if port_text:
            sections.append("## 端口扫描：\n" + port_text)

    cdn_data = recon_results.get("cdn_check")
    if cdn_data and isinstance(cdn_data, dict):
        cdn_text = _format_cdn_check(cdn_data)
        if cdn_text:
            sections.append("## CDN检测：\n" + cdn_text)

    http_data = recon_results.get("http_probe")
    if http_data and isinstance(http_data, dict):
        http_text = _format_http_probe(http_data)
        if http_text:
            sections.append("## HTTP探测：\n" + http_text)

    web_data = recon_results.get("web_fetch")
    if web_data and isinstance(web_data, dict):
        web_text = _format_web_fetch(web_data)
        if web_text:
            sections.append("## 首页源码：\n" + web_text)

    vuln_data = recon_results.get("vuln_scan")
    if vuln_data and isinstance(vuln_data, dict):
        vuln_text = _format_vuln_scan(vuln_data)
        if vuln_text:
            sections.append("## 漏洞扫描：\n" + vuln_text)

    httpx_deep_data = recon_results.get("httpx_deep")
    if httpx_deep_data and isinstance(httpx_deep_data, dict):
        httpx_text = _format_http_probe(httpx_deep_data)
        if httpx_text:
            sections.append("## 深度HTTP探测：\n" + httpx_text)

    spiderfoot_data = recon_results.get("spiderfoot")
    if spiderfoot_data and isinstance(spiderfoot_data, dict):
        spiderfoot_text = _format_spiderfoot(spiderfoot_data)
        if spiderfoot_text:
            sections.append("## 被动OSINT收集：\n" + spiderfoot_text)

    return "\n\n".join(sections)


def recon_aggregator_node(state: WorkflowState) -> Generator[dict[str, Any], None, None]:
    """
    信息收集汇总节点（生成器模式，幂等）

    首次 yield 空消息触发 node_start 事件，使 CLI 在聚合执行前
    就能显示"▶ [信息汇总] 开始执行..."。
    """
    yield {"messages": []}

    recon_results = dict(state.get("recon_results") or {})

    directory_scan_result = state.get("directory_scan_result")
    if directory_scan_result is not None and "directory_scan" not in recon_results:
        recon_results["directory_scan"] = directory_scan_result

    deep_scan_results = state.get("deep_scan_results")
    if deep_scan_results:
        for key, value in deep_scan_results.items():
            if key not in recon_results and value is not None:
                recon_results[key] = value

    final_response = _generate_final_response(recon_results)

    result: dict = {
        "recon_results": recon_results,
        "final_response": final_response if final_response else None,
    }

    if final_response:
        result["messages"] = [AIMessage(content=final_response)]

    yield result
