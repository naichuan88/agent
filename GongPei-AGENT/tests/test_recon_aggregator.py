"""
信息收集汇总节点测试模块

测试 recon_aggregator_node 的幂等聚合逻辑和 final_response 格式
"""

from langchain_core.messages import AIMessage, HumanMessage

from app.nodes.recon_nodes.recon_aggregator import (
    _collect_directory_paths,
    _format_cdn_check,
    _format_dns,
    _format_http_probe,
    _format_ip_info,
    _format_port_scan,
    _format_vuln_scan,
    _format_web_fetch,
    _format_whois,
    _generate_final_response,
    recon_aggregator_node,
)
from app.nodes.state import WorkflowState


def _run_node(state):
    """消费生成器节点，返回最后一个 yield（即实际结果）"""
    last = None
    for item in recon_aggregator_node(state):
        last = item
    return last


def _build_base_state(**overrides) -> WorkflowState:
    """构建基础测试状态"""
    state: WorkflowState = {
        "messages": [HumanMessage(content="扫描 test.edu.cn")],
        "intent": "security",
        "target_asset": "test.edu.cn",
        "session_id": "test-session-001",
        "authorized": True,
        "recon_plan": None,
        "selected_tools": None,
        "scan_config": None,
        "directory_scan_result": None,
        "final_response": None,
        "deep_scan_needed": False,
        "deep_scan_results": None,
        "recon_results": None,
        "scan_params": None,
    }
    state.update(overrides)
    return state


def _build_directory_scan_result(paths: list[str]) -> dict:
    """构建目录扫描结果"""
    results = []
    for path in paths:
        results.append(
            {
                "target_url": f"https://test.edu.cn{path}",
                "status": 200,
                "content_length": 1024,
                "content_type": "text/html",
                "redirect": None,
            }
        )
    return {
        "success": True,
        "error": None,
        "results": results,
        "scan_time": 5.0,
        "total_found": len(results),
    }


class TestFirstAggregation:
    """首次聚合：基础侦察结果合并"""

    def test_merge_directory_scan_result(self):
        """
        Given: state 包含 directory_scan_result，recon_results 为 None
        When: 调用 recon_aggregator_node
        Then: recon_results 包含 directory_scan 键，值为目录扫描结果
        """
        scan_result = _build_directory_scan_result(["/admin", "/login"])
        state = _build_base_state(directory_scan_result=scan_result)

        result = _run_node(state)

        assert result["recon_results"] is not None
        assert "directory_scan" in result["recon_results"]
        assert result["recon_results"]["directory_scan"] == scan_result

    def test_final_response_contains_directory_paths(self):
        """
        Given: state 包含 directory_scan_result
        When: 调用 recon_aggregator_node
        Then: final_response 包含"敏感目录"章节和路径列表
        """
        scan_result = _build_directory_scan_result(["/admin", "/config"])
        state = _build_base_state(directory_scan_result=scan_result)

        result = _run_node(state)

        assert result["final_response"] is not None
        assert "## 敏感目录：" in result["final_response"]
        assert "/admin" in result["final_response"]
        assert "/config" in result["final_response"]

    def test_first_aggregation_adds_ai_message(self):
        """
        Given: state 包含 directory_scan_result
        When: 调用 recon_aggregator_node
        Then: messages 中新增一条 AIMessage
        """
        scan_result = _build_directory_scan_result(["/admin"])
        state = _build_base_state(directory_scan_result=scan_result)

        result = _run_node(state)

        assert "messages" in result
        ai_msgs = [m for m in result["messages"] if isinstance(m, AIMessage)]
        assert len(ai_msgs) >= 1


class TestSecondAggregation:
    """二次聚合：深度扫描结果合并"""

    def test_merge_deep_scan_results(self):
        """
        Given: state 包含已有 recon_results 和 deep_scan_results
        When: 调用 recon_aggregator_node
        Then: recon_results 合并了深度扫描结果，已有数据不被覆盖
        """
        existing_results = {
            "directory_scan": _build_directory_scan_result(["/admin"]),
        }
        deep_results = {
            "whois": {"registrar": "阿里云", "creation_date": "2020-01-01"},
            "dns": {"A": "1.2.3.4", "MX": "mail.test.edu.cn"},
        }
        state = _build_base_state(
            recon_results=existing_results, deep_scan_results=deep_results
        )

        result = _run_node(state)

        assert "directory_scan" in result["recon_results"]
        assert "whois" in result["recon_results"]
        assert "dns" in result["recon_results"]
        assert result["recon_results"]["whois"]["registrar"] == "阿里云"

    def test_deep_scan_does_not_overwrite_existing(self):
        """
        Given: recon_results 已有 whois 数据，deep_scan_results 也有 whois
        When: 调用 recon_aggregator_node
        Then: 已有的 whois 数据不被覆盖
        """
        existing_results = {
            "whois": {"registrar": "原有注册商"},
        }
        deep_results = {
            "whois": {"registrar": "新注册商"},
        }
        state = _build_base_state(
            recon_results=existing_results, deep_scan_results=deep_results
        )

        result = _run_node(state)

        assert result["recon_results"]["whois"]["registrar"] == "原有注册商"

    def test_final_response_updated_with_deep_results(self):
        """
        Given: state 包含已有 recon_results 和 deep_scan_results
        When: 调用 recon_aggregator_node
        Then: final_response 包含深度扫描结果的章节
        """
        existing_results = {
            "directory_scan": _build_directory_scan_result(["/admin"]),
        }
        deep_results = {
            "whois": {"registrar": "阿里云", "creation_date": "2020-01-01"},
            "ip_info": {"ip": "1.2.3.4", "region": "北京"},
            "subdomain_enum": {"success": True, "subdomains": ["sub1.test.edu.cn", "sub2.test.edu.cn"], "count": 2},
        }
        state = _build_base_state(
            recon_results=existing_results, deep_scan_results=deep_results
        )

        result = _run_node(state)

        assert "## Whois信息：" in result["final_response"]
        assert "## IP查询：" in result["final_response"]
        assert "## 子域名：" in result["final_response"]
        assert "## 敏感目录：" in result["final_response"]


class TestEmptyResults:
    """空结果处理"""

    def test_all_results_none(self):
        """
        Given: state 中所有扫描结果为 None
        When: 调用 recon_aggregator_node
        Then: 不抛出异常，recon_results 为空字典，final_response 为 None
        """
        state = _build_base_state()

        result = _run_node(state)

        assert result["recon_results"] == {}
        assert result["final_response"] is None

    def test_failed_directory_scan(self):
        """
        Given: directory_scan_result 扫描失败
        When: 调用 recon_aggregator_node
        Then: recon_results 包含 directory_scan，final_response 中不显示敏感目录
        """
        scan_result = {
            "success": False,
            "error": "连接超时",
            "results": [],
            "scan_time": 0.0,
            "total_found": 0,
        }
        state = _build_base_state(directory_scan_result=scan_result)

        result = _run_node(state)

        assert "directory_scan" in result["recon_results"]
        assert "## 敏感目录：" not in (result["final_response"] or "")

    def test_deep_scan_results_with_none_values(self):
        """
        Given: deep_scan_results 中某些值为 None
        When: 调用 recon_aggregator_node
        Then: None 值不被合并进 recon_results
        """
        deep_results = {
            "whois": {"registrar": "阿里云"},
            "dns": None,
        }
        state = _build_base_state(deep_scan_results=deep_results)

        result = _run_node(state)

        assert "whois" in result["recon_results"]
        assert "dns" not in result["recon_results"]

    def test_empty_recon_results_no_messages(self):
        """
        Given: 所有扫描结果为空
        When: 调用 recon_aggregator_node
        Then: 不添加 AIMessage
        """
        state = _build_base_state()

        result = _run_node(state)

        assert "messages" not in result


class TestOutputFormat:
    """输出格式验证"""

    def test_no_analysis_or_suggestions(self):
        """
        Given: state 包含各种扫描结果
        When: 调用 recon_aggregator_node
        Then: final_response 不包含分析、建议或风险评估
        """
        existing_results = {
            "directory_scan": _build_directory_scan_result(["/admin"]),
            "whois": {"registrar": "阿里云"},
            "dns": {"A": "1.2.3.4"},
            "ip_info": {"ip": "1.2.3.4", "region": "北京"},
            "subdomain_enum": {"success": True, "subdomains": ["sub.test.edu.cn"], "count": 1},
        }
        state = _build_base_state(recon_results=existing_results)

        result = _run_node(state)

        response = result["final_response"]
        assert response is not None
        for keyword in ["建议", "风险", "评估", "总结", "摘要", "分析", "注意"]:
            assert keyword not in response

    def test_directory_paths_format(self):
        """
        Given: 目录扫描结果包含多个路径
        When: 生成 final_response
        Then: 敏感目录章节逐行罗列路径
        """
        scan_result = _build_directory_scan_result(["/admin", "/backup", "/config"])
        state = _build_base_state(directory_scan_result=scan_result)

        result = _run_node(state)

        response = result["final_response"]
        assert response is not None
        lines = response.split("\n")
        dir_section_start = None
        for i, line in enumerate(lines):
            if line.startswith("## 敏感目录："):
                dir_section_start = i
                break
        assert dir_section_start is not None
        assert "/admin" in lines[dir_section_start + 1]
        assert "/backup" in lines[dir_section_start + 2]
        assert "/config" in lines[dir_section_start + 3]

    def test_whois_format(self):
        """
        Given: WHOIS 查询结果
        When: 生成 final_response
        Then: Whois信息章节按字段罗列
        """
        existing_results = {
            "whois": {"registrar": "阿里云", "creation_date": "2020-01-01"},
        }
        state = _build_base_state(recon_results=existing_results)

        result = _run_node(state)

        response = result["final_response"]
        assert "注册机构: 阿里云" in response
        assert "注册时间: 2020-01-01" in response

    def test_dns_format(self):
        """
        Given: DNS 查询结果
        When: 生成 final_response
        Then: DNS查询章节按记录类型罗列
        """
        existing_results = {
            "dns": {"A": "1.2.3.4", "MX": "mail.test.edu.cn"},
        }
        state = _build_base_state(recon_results=existing_results)

        result = _run_node(state)

        response = result["final_response"]
        assert "A记录: 1.2.3.4" in response
        assert "MX记录: mail.test.edu.cn" in response

    def test_ip_info_format(self):
        """
        Given: IP 信息查询结果
        When: 生成 final_response
        Then: IP查询章节按字段罗列
        """
        existing_results = {
            "ip_info": {"ip": "1.2.3.4", "region": "北京"},
        }
        state = _build_base_state(recon_results=existing_results)

        result = _run_node(state)

        response = result["final_response"]
        assert "IP: 1.2.3.4" in response
        assert "地区: 北京" in response

    def test_subdomain_format(self):
        """
        Given: 子域名列表
        When: 生成 final_response
        Then: 子域名章节逐行罗列
        """
        existing_results = {
            "subdomain_enum": {"success": True, "subdomains": ["sub1.test.edu.cn", "sub2.test.edu.cn"], "count": 2},
        }
        state = _build_base_state(recon_results=existing_results)

        result = _run_node(state)

        response = result["final_response"]
        assert "sub1.test.edu.cn" in response
        assert "sub2.test.edu.cn" in response

    def test_port_scan_format(self):
        """
        Given: 端口扫描结果
        When: 生成 final_response
        Then: 端口扫描章节按 port/service 格式罗列
        """
        existing_results = {
            "port_scan": {
                "open_ports": [
                    {"port": 80, "service": "http"},
                    {"port": 443, "service": "https"},
                ]
            },
        }
        state = _build_base_state(recon_results=existing_results)

        result = _run_node(state)

        response = result["final_response"]
        assert "## 端口扫描：" in response
        assert "80/http" in response
        assert "443/https" in response


class TestIdempotency:
    """幂等性验证"""

    def test_repeated_call_same_results(self):
        """
        Given: recon_results 已有数据
        When: 多次调用 recon_aggregator_node
        Then: 已有数据不被覆盖，结果一致
        """
        scan_result = _build_directory_scan_result(["/admin"])
        state = _build_base_state(directory_scan_result=scan_result, recon_results=None)

        result1 = _run_node(state)
        state2 = _build_base_state(
            directory_scan_result=scan_result,
            recon_results=result1["recon_results"],
        )
        result2 = _run_node(state2)

        assert result1["recon_results"] == result2["recon_results"]

    def test_directory_scan_not_overwritten_on_second_call(self):
        """
        Given: 首次聚合后有 directory_scan 数据
        When: 第二次调用时 state 中 directory_scan_result 不同
        Then: recon_results 中的 directory_scan 保持首次的值
        """
        first_scan = _build_directory_scan_result(["/admin"])
        state = _build_base_state(directory_scan_result=first_scan)
        result1 = _run_node(state)

        second_scan = _build_directory_scan_result(["/new-path"])
        state2 = _build_base_state(
            directory_scan_result=second_scan,
            recon_results=result1["recon_results"],
        )
        result2 = _run_node(state2)

        assert result2["recon_results"]["directory_scan"] == first_scan

    def test_incremental_merge(self):
        """
        Given: 首次聚合只有目录扫描结果
        When: 二次聚合传入 deep_scan_results 包含 whois 和 dns
        Then: recon_results 同时包含目录扫描、whois、dns
        """
        scan_result = _build_directory_scan_result(["/admin"])
        state = _build_base_state(directory_scan_result=scan_result)
        result1 = _run_node(state)

        deep_results = {
            "whois": {"registrar": "阿里云"},
            "dns": {"A": "1.2.3.4"},
        }
        state2 = _build_base_state(
            recon_results=result1["recon_results"],
            deep_scan_results=deep_results,
        )
        result2 = _run_node(state2)

        assert "directory_scan" in result2["recon_results"]
        assert "whois" in result2["recon_results"]
        assert "dns" in result2["recon_results"]


class TestHelperFunctions:
    """辅助格式化函数测试"""

    def test_format_dns_with_list_values(self):
        """
        Given: DNS 数据中包含列表类型的值
        When: 调用 _format_dns
        Then: 列表值用逗号连接
        """
        data = {"A": ["1.2.3.4", "5.6.7.8"], "MX": "mail.test.edu.cn"}
        result = _format_dns(data)
        assert "A记录: 1.2.3.4, 5.6.7.8" in result
        assert "MX记录: mail.test.edu.cn" in result

    def test_format_whois_with_list_values(self):
        """
        Given: WHOIS 数据中 name_servers 为列表
        When: 调用 _format_whois
        Then: 列表值用逗号连接
        """
        data = {"name_servers": ["ns1.test.cn", "ns2.test.cn"]}
        result = _format_whois(data)
        assert "域名服务器: ns1.test.cn, ns2.test.cn" in result

    def test_format_port_scan(self):
        """
        Given: 端口扫描数据
        When: 调用 _format_port_scan
        Then: 端口信息按 port/service 格式罗列
        """
        data = {
            "open_ports": [
                {"port": 80, "service": "http"},
                {"port": 443, "service": "https"},
            ]
        }
        result = _format_port_scan(data)
        assert "80/http" in result
        assert "443/https" in result

    def test_collect_directory_paths_from_deep_scan(self):
        """
        Given: recon_results 包含 deep_directory_scan
        When: 调用 _collect_directory_paths
        Then: 同时收集基础和深度扫描的路径
        """
        recon_results = {
            "directory_scan": _build_directory_scan_result(["/admin"]),
            "deep_directory_scan": _build_directory_scan_result(["/secret"]),
        }
        paths = _collect_directory_paths(recon_results)
        assert "/admin" in paths
        assert "/secret" in paths

    def test_generate_final_response_empty(self):
        """
        Given: 空的 recon_results
        When: 调用 _generate_final_response
        Then: 返回空字符串
        """
        result = _generate_final_response({})
        assert result == ""

    def test_format_ip_info_unknown_key(self):
        """
        Given: IP 信息中包含未知键
        When: 调用 _format_ip_info
        Then: 未知键直接用键名显示
        """
        data = {"ip": "1.2.3.4", "custom_field": "自定义值"}
        result = _format_ip_info(data)
        assert "IP: 1.2.3.4" in result
        assert "custom_field: 自定义值" in result


class TestFormatCdnCheck:
    """CDN检测格式化函数测试"""

    def test_cdn_true(self):
        """
        Given: CDN检测结果为使用CDN
        When: 调用 _format_cdn_check
        Then: 显示是否使用CDN为是、CDN提供商和真实IP
        """
        data = {"success": True, "is_cdn": True, "cdn_provider": "Cloudflare", "ip": "1.2.3.4"}
        result = _format_cdn_check(data)
        assert "是否使用CDN: 是" in result
        assert "CDN提供商: Cloudflare" in result
        assert "真实IP: 1.2.3.4" in result

    def test_cdn_false(self):
        """
        Given: CDN检测结果为未使用CDN
        When: 调用 _format_cdn_check
        Then: 显示是否使用CDN为否，不显示CDN提供商
        """
        data = {"success": True, "is_cdn": False, "ip": "5.6.7.8"}
        result = _format_cdn_check(data)
        assert "是否使用CDN: 否" in result
        assert "CDN提供商" not in result
        assert "真实IP: 5.6.7.8" in result

    def test_cdn_failed(self):
        """
        Given: CDN检测失败
        When: 调用 _format_cdn_check
        Then: 显示错误信息
        """
        data = {"success": False, "error": "查询超时"}
        result = _format_cdn_check(data)
        assert "检测失败: 查询超时" in result


class TestFormatHttpProbe:
    """HTTP探测格式化函数测试"""

    def test_with_results(self):
        """
        Given: HTTP探测有结果
        When: 调用 _format_http_probe
        Then: 按格式显示URL、状态码、标题、技术栈
        """
        data = {
            "success": True,
            "results": [
                {"url": "https://example.edu.cn", "status_code": 200, "title": "测试站", "tech": ["PHP", "Nginx"]},
            ],
            "count": 1,
        }
        result = _format_http_probe(data)
        assert "URL: https://example.edu.cn" in result
        assert "状态码: 200" in result
        assert "标题: 测试站" in result
        assert "技术栈: PHP, Nginx" in result

    def test_no_results(self):
        """
        Given: HTTP探测无结果
        When: 调用 _format_http_probe
        Then: 显示未探测到存活HTTP服务
        """
        data = {"success": True, "results": [], "count": 0}
        result = _format_http_probe(data)
        assert "未探测到存活HTTP服务" in result

    def test_failed(self):
        """
        Given: HTTP探测失败
        When: 调用 _format_http_probe
        Then: 显示错误信息
        """
        data = {"success": False, "error": "连接被拒绝"}
        result = _format_http_probe(data)
        assert "探测失败: 连接被拒绝" in result

    def test_multiple_results_separated(self):
        """
        Given: HTTP探测有多个结果
        When: 调用 _format_http_probe
        Then: 多个结果之间用空行分隔
        """
        data = {
            "success": True,
            "results": [
                {"url": "https://a.edu.cn", "status_code": 200, "title": "A站"},
                {"url": "https://b.edu.cn", "status_code": 301, "title": "B站"},
            ],
            "count": 2,
        }
        result = _format_http_probe(data)
        assert "URL: https://a.edu.cn" in result
        assert "URL: https://b.edu.cn" in result
        assert "\n\n" in result


class TestFormatWebFetch:
    """网页源码抓取格式化函数测试"""

    def test_with_body(self):
        """
        Given: 网页源码抓取成功且有body
        When: 调用 _format_web_fetch
        Then: 显示标题、状态码和源码摘要
        """
        data = {"success": True, "body": "<html>hello world</html>", "title": "测试页", "status_code": 200}
        result = _format_web_fetch(data)
        assert "标题: 测试页" in result
        assert "状态码: 200" in result
        assert "源码摘要:" in result
        assert "<html>hello world</html>" in result

    def test_no_body(self):
        """
        Given: 网页源码抓取成功但body为空
        When: 调用 _format_web_fetch
        Then: 显示源码摘要: 未获取到
        """
        data = {"success": True, "body": "", "title": "空页", "status_code": 200}
        result = _format_web_fetch(data)
        assert "源码摘要: 未获取到" in result

    def test_failed(self):
        """
        Given: 网页源码抓取失败
        When: 调用 _format_web_fetch
        Then: 显示错误信息
        """
        data = {"success": False, "error": "DNS解析失败"}
        result = _format_web_fetch(data)
        assert "抓取失败: DNS解析失败" in result

    def test_body_truncated(self):
        """
        Given: body超过500字符
        When: 调用 _format_web_fetch
        Then: 源码摘要只显示前500字符
        """
        long_body = "a" * 600
        data = {"success": True, "body": long_body, "title": "长页面", "status_code": 200}
        result = _format_web_fetch(data)
        assert "源码摘要:" in result
        assert len(result.split("源码摘要:\n", 1)[1]) == 500


class TestFormatVulnScan:
    """漏洞扫描格式化函数测试"""

    def test_with_important_vulnerabilities(self):
        """
        Given: 漏洞扫描发现高危和中危漏洞
        When: 调用 _format_vuln_scan
        Then: 显示统计摘要和重要发现详情
        """
        data = {
            "success": True,
            "vulnerabilities": [
                {"template": "cve-2021-44228", "severity": "high", "name": "Log4j RCE", "host": "https://example.edu.cn"},
                {"template": "cve-2023-12345", "severity": "medium", "name": "XSS漏洞"},
            ],
            "count": 2,
        }
        result = _format_vuln_scan(data)
        assert "共发现 2 个问题 (高危: 1, 中危: 1, 低危/信息: 0)" in result
        assert "[HIGH] Log4j RCE — https://example.edu.cn" in result
        assert "[MEDIUM] XSS漏洞" in result

    def test_with_info_only_vulnerabilities(self):
        """
        Given: 漏洞扫描仅发现info级别漏洞
        When: 调用 _format_vuln_scan
        Then: 显示统计摘要，列出所有info漏洞（去重后）
        """
        data = {
            "success": True,
            "vulnerabilities": [
                {"template": "tech-detect", "severity": "info", "name": "Nginx检测"},
                {"template": "favicon", "severity": "info", "name": "Favicon检测"},
            ],
            "count": 2,
        }
        result = _format_vuln_scan(data)
        assert "共发现 2 个问题 (高危: 0, 中危: 0, 低危/信息: 2)" in result
        assert "[INFO] Nginx检测" in result
        assert "[INFO] Favicon检测" in result

    def test_deduplication(self):
        """
        Given: 存在重复漏洞记录
        When: 调用 _format_vuln_scan
        Then: 去重后只显示唯一漏洞
        """
        data = {
            "success": True,
            "vulnerabilities": [
                {"template": "cve-2021-44228", "severity": "high", "name": "Log4j RCE"},
                {"template": "cve-2021-44228", "severity": "high", "name": "Log4j RCE"},
            ],
            "count": 2,
        }
        result = _format_vuln_scan(data)
        assert "共发现 1 个问题" in result
        assert result.count("[HIGH] Log4j RCE") == 1

    def test_severity_sorting(self):
        """
        Given: 漏洞按乱序严重程度排列
        When: 调用 _format_vuln_scan
        Then: 按critical→high→medium→low→info排序
        """
        data = {
            "success": True,
            "vulnerabilities": [
                {"template": "t3", "severity": "medium", "name": "中危漏洞"},
                {"template": "t1", "severity": "critical", "name": "严重漏洞"},
                {"template": "t2", "severity": "high", "name": "高危漏洞"},
            ],
            "count": 3,
        }
        result = _format_vuln_scan(data)
        lines = result.split("\n")
        important_lines = [ln for ln in lines if ln.startswith("[")]
        assert important_lines[0] == "[CRITICAL] 严重漏洞"
        assert important_lines[1] == "[HIGH] 高危漏洞"
        assert important_lines[2] == "[MEDIUM] 中危漏洞"

    def test_no_vulnerabilities(self):
        """
        Given: 漏洞扫描未发现漏洞
        When: 调用 _format_vuln_scan
        Then: 显示未发现已知漏洞
        """
        data = {"success": True, "vulnerabilities": [], "count": 0}
        result = _format_vuln_scan(data)
        assert "未发现已知漏洞" in result

    def test_failed(self):
        """
        Given: 漏洞扫描失败
        When: 调用 _format_vuln_scan
        Then: 显示错误信息
        """
        data = {"success": False, "error": "目标不可达"}
        result = _format_vuln_scan(data)
        assert "扫描失败: 目标不可达" in result


class TestNewFormatInFinalResponse:
    """新增格式化函数在 _generate_final_response 中的集成测试"""

    def test_cdn_check_in_final_response(self):
        """
        Given: recon_results 包含 cdn_check 数据
        When: 调用 _generate_final_response
        Then: final_response 包含 CDN检测 章节
        """
        recon_results = {
            "cdn_check": {"success": True, "is_cdn": True, "cdn_provider": "Cloudflare", "ip": "1.2.3.4"},
        }
        result = _generate_final_response(recon_results)
        assert "## CDN检测：" in result
        assert "是否使用CDN: 是" in result

    def test_http_probe_in_final_response(self):
        """
        Given: recon_results 包含 http_probe 数据
        When: 调用 _generate_final_response
        Then: final_response 包含 HTTP探测 章节
        """
        recon_results = {
            "http_probe": {
                "success": True,
                "results": [{"url": "https://test.edu.cn", "status_code": 200, "title": "测试"}],
                "count": 1,
            },
        }
        result = _generate_final_response(recon_results)
        assert "## HTTP探测：" in result
        assert "URL: https://test.edu.cn" in result

    def test_web_fetch_in_final_response(self):
        """
        Given: recon_results 包含 web_fetch 数据
        When: 调用 _generate_final_response
        Then: final_response 包含 首页源码 章节
        """
        recon_results = {
            "web_fetch": {"success": True, "body": "<html>test</html>", "title": "首页", "status_code": 200},
        }
        result = _generate_final_response(recon_results)
        assert "## 首页源码：" in result
        assert "标题: 首页" in result

    def test_vuln_scan_in_final_response(self):
        """
        Given: recon_results 包含 vuln_scan 数据
        When: 调用 _generate_final_response
        Then: final_response 包含 漏洞扫描 章节
        """
        recon_results = {
            "vuln_scan": {
                "success": True,
                "vulnerabilities": [{"template": "cve-2021-44228", "severity": "high", "name": "Log4j RCE"}],
                "count": 1,
            },
        }
        result = _generate_final_response(recon_results)
        assert "## 漏洞扫描：" in result
        assert "[HIGH] Log4j RCE" in result

    def test_httpx_deep_in_final_response(self):
        """
        Given: recon_results 包含 httpx_deep 数据
        When: 调用 _generate_final_response
        Then: final_response 包含 深度HTTP探测 章节
        """
        recon_results = {
            "httpx_deep": {
                "success": True,
                "results": [{"url": "https://deep.test.edu.cn", "status_code": 200, "title": "深度探测"}],
                "count": 1,
            },
        }
        result = _generate_final_response(recon_results)
        assert "## 深度HTTP探测：" in result
        assert "URL: https://deep.test.edu.cn" in result
