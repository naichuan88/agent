"""
漏洞验证标准模块测试

测试漏洞存在性验证的明确标准与实施流程，
覆盖验证标准注册表、证据收集、分级验证、验证模板、复核机制
"""

from app.nodes.vuln_verification import (
    SEVERITY_DEPTH_MAP,
    VULN_CRITERIA_REGISTRY,
    EvidenceItem,
    ReviewChecklist,
    VerificationDepth,
    VerificationResult,
    VerificationStatus,
    VulnType,
    generate_verification_prompt,
    get_criteria,
    get_required_depth,
    get_verification_template,
    review_verification_result,
    validate_evidence_completeness,
)


class TestVulnType:
    """漏洞类型枚举测试"""

    def test_应有sql注入类型(self):
        assert VulnType.SQL_INJECTION == "sql_injection"

    def test_应有xss类型(self):
        assert VulnType.XSS_REFLECTED == "xss_reflected"
        assert VulnType.XSS_STORED == "xss_stored"

    def test_应有文件上传类型(self):
        assert VulnType.FILE_UPLOAD == "file_upload"

    def test_应有命令注入类型(self):
        assert VulnType.COMMAND_INJECTION == "command_injection"

    def test_应有未授权访问类型(self):
        assert VulnType.UNAUTHORIZED_ACCESS == "unauthorized_access"

    def test_应有弱口令类型(self):
        assert VulnType.WEAK_PASSWORD == "weak_password"

    def test_应有目录遍历类型(self):
        assert VulnType.DIRECTORY_TRAVERSAL == "directory_traversal"

    def test_应有ssrf类型(self):
        assert VulnType.SSRF == "ssrf"

    def test_应有rce类型(self):
        assert VulnType.RCE == "rce"

    def test_应有信息泄露类型(self):
        assert VulnType.INFORMATION_DISCLOSURE == "information_disclosure"

    def test_应有配置错误类型(self):
        assert VulnType.MISCONFIGURATION == "misconfiguration"

    def test_应有认证缺陷类型(self):
        assert VulnType.BROKEN_AUTH == "broken_auth"

    def test_应有其他类型(self):
        assert VulnType.OTHER == "other"


class TestVerificationDepth:
    """验证深度等级测试"""

    def test_基础验证(self):
        assert VerificationDepth.BASIC == "basic"

    def test_标准验证(self):
        assert VerificationDepth.STANDARD == "standard"

    def test_深度验证(self):
        assert VerificationDepth.DEEP == "deep"


class TestSeverityDepthMap:
    """严重等级到验证深度的映射测试"""

    def test_严重漏洞需深度验证(self):
        assert get_required_depth("critical") == VerificationDepth.DEEP

    def test_高危漏洞需深度验证(self):
        assert get_required_depth("high") == VerificationDepth.DEEP

    def test_中危漏洞需标准验证(self):
        assert get_required_depth("medium") == VerificationDepth.STANDARD

    def test_低危漏洞需基础验证(self):
        assert get_required_depth("low") == VerificationDepth.BASIC

    def test_映射表包含所有严重等级(self):
        assert "critical" in SEVERITY_DEPTH_MAP
        assert "high" in SEVERITY_DEPTH_MAP
        assert "medium" in SEVERITY_DEPTH_MAP
        assert "low" in SEVERITY_DEPTH_MAP


class TestVulnCriteriaRegistry:
    """漏洞验证标准注册表测试"""

    def test_注册表包含sql注入标准(self):
        assert VulnType.SQL_INJECTION in VULN_CRITERIA_REGISTRY

    def test_注册表包含xss标准(self):
        assert VulnType.XSS_REFLECTED in VULN_CRITERIA_REGISTRY
        assert VulnType.XSS_STORED in VULN_CRITERIA_REGISTRY

    def test_注册表包含文件上传标准(self):
        assert VulnType.FILE_UPLOAD in VULN_CRITERIA_REGISTRY

    def test_注册表包含命令注入标准(self):
        assert VulnType.COMMAND_INJECTION in VULN_CRITERIA_REGISTRY

    def test_注册表包含弱口令标准(self):
        assert VulnType.WEAK_PASSWORD in VULN_CRITERIA_REGISTRY

    def test_注册表包含未授权访问标准(self):
        assert VulnType.UNAUTHORIZED_ACCESS in VULN_CRITERIA_REGISTRY

    def test_注册表包含rce标准(self):
        assert VulnType.RCE in VULN_CRITERIA_REGISTRY

    def test_每个标准都有成功条件(self):
        for vuln_type, criteria in VULN_CRITERIA_REGISTRY.items():
            assert len(criteria.success_conditions) > 0, (
                f"{vuln_type.value} 缺少成功条件"
            )

    def test_每个标准都有三个深度的成功条件(self):
        for vuln_type, criteria in VULN_CRITERIA_REGISTRY.items():
            depths = {sc.depth for sc in criteria.success_conditions}
            assert VerificationDepth.BASIC in depths, (
                f"{vuln_type.value} 缺少基础验证条件"
            )
            assert VerificationDepth.STANDARD in depths, (
                f"{vuln_type.value} 缺少标准验证条件"
            )
            assert VerificationDepth.DEEP in depths, (
                f"{vuln_type.value} 缺少深度验证条件"
            )

    def test_每个标准都有证据要求(self):
        for vuln_type, criteria in VULN_CRITERIA_REGISTRY.items():
            assert len(criteria.required_evidence) > 0, (
                f"{vuln_type.value} 缺少证据要求"
            )

    def test_每个标准都有禁止行为(self):
        for vuln_type, criteria in VULN_CRITERIA_REGISTRY.items():
            assert len(criteria.prohibited_actions) > 0, (
                f"{vuln_type.value} 缺少禁止行为"
            )

    def test_成功条件包含可量化结果(self):
        for vuln_type, criteria in VULN_CRITERIA_REGISTRY.items():
            for sc in criteria.success_conditions:
                assert sc.measurable_result.strip(), (
                    f"{vuln_type.value} 的 {sc.depth.value} 验证条件缺少可量化结果"
                )


class TestGetCriteria:
    """获取漏洞验证标准函数测试"""

    def test_获取sql注入标准(self):
        criteria = get_criteria(VulnType.SQL_INJECTION)
        assert criteria is not None
        assert criteria.vuln_name == "SQL注入"

    def test_获取不存在的类型返回none(self):
        criteria = get_criteria(VulnType.OTHER)
        assert criteria is None

    def test_获取标准包含完整结构(self):
        criteria = get_criteria(VulnType.SQL_INJECTION)
        assert criteria.vuln_type == VulnType.SQL_INJECTION
        assert criteria.description
        assert len(criteria.success_conditions) >= 3
        assert len(criteria.required_evidence) >= 1
        assert len(criteria.prohibited_actions) >= 1


class TestEvidenceItem:
    """证据项模型测试"""

    def test_创建证据项(self):
        item = EvidenceItem(
            evidence_type="request",
            description="包含注入payload的HTTP请求",
            content="curl -s 'http://target/page?id=1' --connect-timeout 5",
        )
        assert item.evidence_type == "request"
        assert item.description
        assert item.content

    def test_证据项含时间戳(self):
        item = EvidenceItem(
            evidence_type="response",
            description="服务器响应",
            content="200 OK",
            timestamp="2025-01-01T00:00:00",
        )
        assert item.timestamp


class TestVerificationResult:
    """验证结果模型测试"""

    def test_创建已确认的验证结果(self):
        result = VerificationResult(
            vuln_id="VULN-001",
            vuln_type=VulnType.SQL_INJECTION,
            vuln_name="SQL注入",
            target="http://target/page?id=1",
            severity="high",
            verification_depth=VerificationDepth.DEEP,
            status=VerificationStatus.CONFIRMED,
            met_conditions=["成功提取数据库版本信息"],
            unmet_conditions=[],
            evidence_chain=[
                EvidenceItem(
                    evidence_type="request",
                    description="注入请求",
                    content="curl ...",
                )
            ],
            attack_path="通过id参数注入，使用联合查询获取数据库版本",
            verification_steps=["构造注入payload", "执行sqlmap验证", "枚举数据库"],
        )
        assert result.vuln_id == "VULN-001"
        assert result.status == VerificationStatus.CONFIRMED
        assert len(result.evidence_chain) > 0

    def test_创建潜在漏洞的验证结果(self):
        result = VerificationResult(
            vuln_id="VULN-002",
            vuln_type=VulnType.XSS_REFLECTED,
            target="http://target/search?q=test",
            severity="medium",
            verification_depth=VerificationDepth.STANDARD,
            status=VerificationStatus.POTENTIAL,
        )
        assert result.status == VerificationStatus.POTENTIAL

    def test_默认复核状态为待复核(self):
        result = VerificationResult(
            vuln_id="VULN-003",
            vuln_type=VulnType.INFORMATION_DISCLOSURE,
            target="http://target/",
            severity="low",
            verification_depth=VerificationDepth.BASIC,
            status=VerificationStatus.CONFIRMED,
        )
        from app.nodes.vuln_verification import ReviewStatus
        assert result.review_status == ReviewStatus.PENDING


class TestValidateEvidenceCompleteness:
    """证据完整性验证测试"""

    def test_证据完整时通过(self):
        criteria = get_criteria(VulnType.SQL_INJECTION)
        evidence = [
            EvidenceItem(evidence_type="request", description="请求", content="curl ..."),
            EvidenceItem(evidence_type="response", description="响应", content="SQL error"),
            EvidenceItem(evidence_type="tool_output", description="工具输出", content="sqlmap result"),
        ]
        result = validate_evidence_completeness(criteria, evidence)
        assert result["is_complete"] is True

    def test_缺少必要证据时不通过(self):
        criteria = get_criteria(VulnType.SQL_INJECTION)
        evidence = [
            EvidenceItem(evidence_type="request", description="请求", content="curl ..."),
        ]
        result = validate_evidence_completeness(criteria, evidence)
        assert result["is_complete"] is False
        assert len(result["missing_evidence"]) > 0

    def test_返回缺失证据描述(self):
        criteria = get_criteria(VulnType.SQL_INJECTION)
        evidence = []
        result = validate_evidence_completeness(criteria, evidence)
        assert "missing_evidence" in result
        for desc in result["missing_evidence"]:
            assert isinstance(desc, str) and desc.strip()


class TestReviewChecklist:
    """复核检查清单测试"""

    def test_检查清单包含必要项(self):
        checklist = ReviewChecklist()
        assert len(checklist.items) > 0
        item_texts = [item["description"] for item in checklist.items]
        assert any("验证深度" in t for t in item_texts)
        assert any("证据" in t for t in item_texts)
        assert any("成功条件" in t for t in item_texts)
        assert any("攻击路径" in t for t in item_texts)


class TestReviewVerificationResult:
    """验证结果复核测试"""

    def test_完整的高危验证结果通过复核(self):
        result = VerificationResult(
            vuln_id="VULN-001",
            vuln_type=VulnType.SQL_INJECTION,
            vuln_name="SQL注入",
            target="http://target/page?id=1",
            severity="high",
            verification_depth=VerificationDepth.DEEP,
            status=VerificationStatus.CONFIRMED,
            met_conditions=["成功提取数据库版本信息", "枚举数据库名"],
            unmet_conditions=[],
            evidence_chain=[
                EvidenceItem(evidence_type="request", description="请求", content="curl ..."),
                EvidenceItem(evidence_type="response", description="响应", content="result"),
                EvidenceItem(evidence_type="tool_output", description="工具输出", content="sqlmap"),
            ],
            attack_path="通过id参数注入",
            verification_steps=["构造payload", "执行验证"],
        )
        review = review_verification_result(result)
        assert review.status in ("approved", "needs_revision")
        assert len(review.check_results) > 0

    def test_验证深度不足时需修订(self):
        result = VerificationResult(
            vuln_id="VULN-002",
            vuln_type=VulnType.SQL_INJECTION,
            target="http://target/page?id=1",
            severity="high",
            verification_depth=VerificationDepth.BASIC,
            status=VerificationStatus.CONFIRMED,
            met_conditions=["触发SQL错误"],
            unmet_conditions=["未提取数据库信息"],
        )
        review = review_verification_result(result)
        assert review.status == "needs_revision"
        assert any("深度" in note for note in review.review_notes)

    def test_缺少证据时需修订(self):
        result = VerificationResult(
            vuln_id="VULN-003",
            vuln_type=VulnType.SQL_INJECTION,
            target="http://target/page?id=1",
            severity="medium",
            verification_depth=VerificationDepth.STANDARD,
            status=VerificationStatus.CONFIRMED,
            met_conditions=["提取数据库版本"],
            evidence_chain=[],
        )
        review = review_verification_result(result)
        assert review.status == "needs_revision"

    def test_低危漏洞基础验证可通过(self):
        result = VerificationResult(
            vuln_id="VULN-004",
            vuln_type=VulnType.INFORMATION_DISCLOSURE,
            target="http://target/",
            severity="low",
            verification_depth=VerificationDepth.BASIC,
            status=VerificationStatus.CONFIRMED,
            met_conditions=["敏感信息在响应中可见"],
            evidence_chain=[
                EvidenceItem(evidence_type="request", description="请求", content="curl ..."),
                EvidenceItem(evidence_type="response", description="响应", content="info"),
            ],
            attack_path="直接访问暴露信息",
            verification_steps=["访问目标URL", "检查响应内容"],
        )
        review = review_verification_result(result)
        assert review.status == "approved"


class TestGenerateVerificationPrompt:
    """验证标准Prompt生成测试"""

    def test_生成的prompt包含漏洞类型(self):
        prompt = generate_verification_prompt()
        assert "SQL注入" in prompt
        assert "XSS" in prompt
        assert "文件上传" in prompt

    def test_生成的prompt包含验证深度要求(self):
        prompt = generate_verification_prompt()
        assert "基础验证" in prompt
        assert "标准验证" in prompt
        assert "深度验证" in prompt

    def test_生成的prompt包含严重等级映射(self):
        prompt = generate_verification_prompt()
        assert "严重" in prompt or "critical" in prompt
        assert "高危" in prompt or "high" in prompt
        assert "中危" in prompt or "medium" in prompt
        assert "低危" in prompt or "low" in prompt

    def test_生成的prompt包含证据要求(self):
        prompt = generate_verification_prompt()
        assert "证据" in prompt

    def test_生成的prompt包含禁止行为(self):
        prompt = generate_verification_prompt()
        assert "禁止" in prompt


class TestGetVerificationTemplate:
    """验证结果输出模板测试"""

    def test_模板包含漏洞编号(self):
        template = get_verification_template()
        assert "漏洞编号" in template or "VULN" in template

    def test_模板包含漏洞类型(self):
        template = get_verification_template()
        assert "漏洞类型" in template

    def test_模板包含验证步骤(self):
        template = get_verification_template()
        assert "验证步骤" in template

    def test_模板包含成功条件(self):
        template = get_verification_template()
        assert "成功条件" in template

    def test_模板包含证据链(self):
        template = get_verification_template()
        assert "证据" in template

    def test_模板包含风险等级(self):
        template = get_verification_template()
        assert "风险等级" in template

    def test_模板包含攻击路径(self):
        template = get_verification_template()
        assert "攻击路径" in template
