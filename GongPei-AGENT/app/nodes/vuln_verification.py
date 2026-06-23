"""
漏洞验证标准模块

定义渗透测试中漏洞存在性验证的明确标准与实施流程，
解决验证阶段证据标准不明确、结论过于浅显的问题。

核心功能：
1. 针对各类漏洞定义明确的验证成功标准（含可量化的攻击结果）
2. 建立系统化的证据收集机制
3. 实施分级验证机制（根据漏洞严重程度制定不同深度的验证要求）
4. 提供漏洞验证输出模板
5. 建立验证结果复核机制
"""

from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field


class VulnType(str, Enum):
    """漏洞类型枚举"""
    SQL_INJECTION = "sql_injection"
    XSS_REFLECTED = "xss_reflected"
    XSS_STORED = "xss_stored"
    FILE_UPLOAD = "file_upload"
    COMMAND_INJECTION = "command_injection"
    UNAUTHORIZED_ACCESS = "unauthorized_access"
    WEAK_PASSWORD = "weak_password"
    DIRECTORY_TRAVERSAL = "directory_traversal"
    SSRF = "ssrf"
    CSRF = "csrf"
    RCE = "rce"
    INFORMATION_DISCLOSURE = "information_disclosure"
    MISCONFIGURATION = "misconfiguration"
    BROKEN_AUTH = "broken_auth"
    LFI = "lfi"
    RFI = "rfi"
    XXE = "xxe"
    OTHER = "other"


class VerificationDepth(str, Enum):
    """验证深度等级"""
    BASIC = "basic"
    STANDARD = "standard"
    DEEP = "deep"


class VerificationStatus(str, Enum):
    """验证结果状态"""
    CONFIRMED = "confirmed"
    POTENTIAL = "potential"
    NOT_FOUND = "not_found"
    INCONCLUSIVE = "inconclusive"


class ReviewStatus(str, Enum):
    """复核状态"""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    NEEDS_REVISION = "needs_revision"


SeverityLevel = Literal["low", "medium", "high", "critical"]


class SuccessCondition(BaseModel):
    """验证成功条件"""
    depth: VerificationDepth
    description: str
    measurable_result: str


class EvidenceRequirement(BaseModel):
    """证据要求"""
    evidence_type: Literal[
        "request", "response", "screenshot", "log",
        "state_before", "state_after", "tool_output", "other"
    ]
    description: str
    required: bool = True


class VulnCriteria(BaseModel):
    """单个漏洞类型的验证标准"""
    vuln_type: VulnType
    vuln_name: str
    description: str
    success_conditions: list[SuccessCondition]
    required_evidence: list[EvidenceRequirement]
    prohibited_actions: list[str] = Field(default_factory=list)


class EvidenceItem(BaseModel):
    """证据项"""
    evidence_type: str
    description: str
    content: str
    timestamp: str = ""


class VerificationResult(BaseModel):
    """漏洞验证结果"""
    vuln_id: str
    vuln_type: VulnType
    vuln_name: str = ""
    target: str
    severity: SeverityLevel
    verification_depth: VerificationDepth
    status: VerificationStatus
    met_conditions: list[str] = Field(default_factory=list)
    unmet_conditions: list[str] = Field(default_factory=list)
    evidence_chain: list[EvidenceItem] = Field(default_factory=list)
    attack_path: str = ""
    verification_steps: list[str] = Field(default_factory=list)
    review_status: ReviewStatus = ReviewStatus.PENDING
    review_notes: str = ""


class ReviewChecklist:
    """复核检查清单"""

    def __init__(self) -> None:
        self.items: list[dict] = [
            {
                "id": "depth_check",
                "description": "验证深度是否匹配漏洞严重等级要求",
                "check_fn": self._check_depth,
            },
            {
                "id": "evidence_check",
                "description": "必要证据是否完整收集",
                "check_fn": self._check_evidence,
            },
            {
                "id": "condition_check",
                "description": "成功条件是否明确标注满足/未满足",
                "check_fn": self._check_conditions,
            },
            {
                "id": "path_check",
                "description": "攻击路径是否清晰描述",
                "check_fn": self._check_attack_path,
            },
            {
                "id": "status_consistency",
                "description": "验证状态与条件满足情况是否一致",
                "check_fn": self._check_status_consistency,
            },
        ]

    def _check_depth(self, result: VerificationResult) -> dict:
        required = get_required_depth(result.severity)
        passed = _depth_satisfied(result.verification_depth, required)
        return {
            "passed": passed,
            "detail": (
                f"验证深度不足：要求{required.value}深度验证，实际仅{result.verification_depth.value}验证"
                if not passed
                else f"验证深度满足要求（{result.verification_depth.value}）"
            ),
        }

    def _check_evidence(self, result: VerificationResult) -> dict:
        criteria = get_criteria(result.vuln_type)
        if criteria is None:
            return {"passed": True, "detail": "无对应验证标准，跳过证据检查"}
        completeness = validate_evidence_completeness(criteria, result.evidence_chain)
        return {
            "passed": completeness["is_complete"],
            "detail": (
                "证据完整"
                if completeness["is_complete"]
                else f"缺少证据: {', '.join(completeness['missing_evidence'])}"
            ),
        }

    def _check_conditions(self, result: VerificationResult) -> dict:
        has_met = len(result.met_conditions) > 0
        return {
            "passed": has_met,
            "detail": (
                f"已满足{len(result.met_conditions)}个条件"
                if has_met
                else "未标注任何满足的条件"
            ),
        }

    def _check_attack_path(self, result: VerificationResult) -> dict:
        has_path = bool(result.attack_path and result.attack_path.strip())
        return {
            "passed": has_path,
            "detail": "攻击路径已描述" if has_path else "缺少攻击路径描述",
        }

    def _check_status_consistency(self, result: VerificationResult) -> dict:
        if result.status == VerificationStatus.CONFIRMED and not result.met_conditions:
            return {
                "passed": False,
                "detail": "状态为已确认但未标注满足的条件",
            }
        return {"passed": True, "detail": "状态与条件一致"}


class ReviewResult(BaseModel):
    """复核结果"""
    status: Literal["approved", "needs_revision", "rejected"]
    check_results: list[dict] = Field(default_factory=list)
    review_notes: list[str] = Field(default_factory=list)


SEVERITY_DEPTH_MAP: dict[str, VerificationDepth] = {
    "critical": VerificationDepth.DEEP,
    "high": VerificationDepth.DEEP,
    "medium": VerificationDepth.STANDARD,
    "low": VerificationDepth.BASIC,
}


def _depth_satisfied(actual: VerificationDepth, required: VerificationDepth) -> bool:
    """判断实际验证深度是否满足要求"""
    depth_order = {
        VerificationDepth.BASIC: 1,
        VerificationDepth.STANDARD: 2,
        VerificationDepth.DEEP: 3,
    }
    return depth_order[actual] >= depth_order[required]


def get_required_depth(severity: SeverityLevel) -> VerificationDepth:
    """根据严重等级获取最低验证深度要求"""
    return SEVERITY_DEPTH_MAP.get(severity, VerificationDepth.STANDARD)


def get_criteria(vuln_type: VulnType) -> Optional[VulnCriteria]:
    """获取指定漏洞类型的验证标准"""
    return VULN_CRITERIA_REGISTRY.get(vuln_type)


def validate_evidence_completeness(
    criteria: VulnCriteria,
    evidence: list[EvidenceItem],
) -> dict:
    """验证证据完整性"""
    collected_types = {item.evidence_type for item in evidence}
    missing: list[str] = []
    for req in criteria.required_evidence:
        if req.required and req.evidence_type not in collected_types:
            missing.append(req.description)
    return {
        "is_complete": len(missing) == 0,
        "missing_evidence": missing,
    }


def review_verification_result(result: VerificationResult) -> ReviewResult:
    """对验证结果进行复核"""
    checklist = ReviewChecklist()
    check_results: list[dict] = []
    notes: list[str] = []

    for item in checklist.items:
        check = item["check_fn"](result)
        check_results.append({
            "id": item["id"],
            "description": item["description"],
            "passed": check["passed"],
            "detail": check["detail"],
        })
        if not check["passed"]:
            notes.append(check["detail"])

    all_passed = all(cr["passed"] for cr in check_results)
    status = "approved" if all_passed else "needs_revision"

    return ReviewResult(
        status=status,
        check_results=check_results,
        review_notes=notes,
    )


def generate_verification_prompt() -> str:
    """生成漏洞验证标准Prompt文本，用于注入pentest_react的系统提示词"""
    sections: list[str] = []

    sections.append("## 漏洞验证标准（必须严格遵守）")
    sections.append("")
    sections.append("### 一、验证深度与严重等级对应关系")
    sections.append("")
    sections.append("| 严重等级 | 最低验证深度 | 说明 |")
    sections.append("|---------|------------|------|")
    sections.append("| 严重(critical) | 深度验证 | 必须完成实际利用并获取关键系统权限或数据 |")
    sections.append("| 高危(high) | 深度验证 | 必须完成实际利用并证明可造成严重危害 |")
    sections.append("| 中危(medium) | 标准验证 | 必须证明漏洞可被稳定利用且存在潜在危害 |")
    sections.append("| 低危(low) | 基础验证 | 必须证明漏洞可被触发 |")
    sections.append("")

    sections.append("### 二、各类漏洞验证成功标准")
    sections.append("")

    for vuln_type, criteria in VULN_CRITERIA_REGISTRY.items():
        sections.append(f"#### {criteria.vuln_name}（{vuln_type.value}）")
        sections.append(f"- 描述：{criteria.description}")
        sections.append("")
        sections.append("| 验证深度 | 成功条件 | 可量化结果 |")
        sections.append("|---------|---------|-----------|")
        for sc in criteria.success_conditions:
            depth_label = {
                VerificationDepth.BASIC: "基础",
                VerificationDepth.STANDARD: "标准",
                VerificationDepth.DEEP: "深度",
            }[sc.depth]
            sections.append(
                f"| {depth_label} | {sc.description} | {sc.measurable_result} |"
            )
        sections.append("")
        sections.append("**必要证据：**")
        for ev in criteria.required_evidence:
            tag = "必须" if ev.required else "可选"
            sections.append(f"- [{tag}] {ev.description}（类型: {ev.evidence_type}）")
        sections.append("")
        sections.append("**禁止行为：**")
        for action in criteria.prohibited_actions:
            sections.append(f"- {action}")
        sections.append("")

    sections.append("### 三、验证结果输出模板")
    sections.append("")
    sections.append(get_verification_template())

    return "\n".join(sections)


def get_verification_template() -> str:
    """获取漏洞验证结果输出模板"""
    return """```
【漏洞验证报告】
漏洞编号: VULN-XXX
漏洞类型: [漏洞类型名称]
漏洞名称: [具体漏洞名称]
目标地址: [URL/IP]
风险等级: [严重/高/中/低]

一、验证步骤
1. [步骤1：具体操作描述]
2. [步骤2：具体操作描述]
...

二、成功条件达成情况
✅ [已满足的条件1]
✅ [已满足的条件2]
❌ [未满足的条件1]（说明原因）

三、攻击路径
[描述完整的攻击路径，从入口点到最终危害]

四、证据链
1. [请求证据] 完整的HTTP请求（curl命令或请求报文）
2. [响应证据] 服务器返回的响应（关键部分）
3. [工具输出] 工具执行的原始输出
4. [状态对比] 漏洞触发前后的系统状态变化（如适用）

五、验证结论
[已确认/潜在/未发现/无法确定] - [一句话总结]
```"""


VULN_CRITERIA_REGISTRY: dict[VulnType, VulnCriteria] = {
    VulnType.SQL_INJECTION: VulnCriteria(
        vuln_type=VulnType.SQL_INJECTION,
        vuln_name="SQL注入",
        description="通过构造恶意SQL语句注入到应用程序的数据库查询中",
        success_conditions=[
            SuccessCondition(
                depth=VerificationDepth.BASIC,
                description="触发SQL错误信息",
                measurable_result="响应中包含数据库错误信息（如SQL语法错误、数据库类型标识）",
            ),
            SuccessCondition(
                depth=VerificationDepth.STANDARD,
                description="成功提取数据库信息",
                measurable_result="获取数据库版本/Banner信息，或确认注入参数可控制查询逻辑",
            ),
            SuccessCondition(
                depth=VerificationDepth.DEEP,
                description="成功枚举数据库结构或读取敏感数据",
                measurable_result="枚举出数据库名/表名/列名，或读取到用户敏感数据",
            ),
        ],
        required_evidence=[
            EvidenceRequirement(
                evidence_type="request",
                description="包含注入payload的完整HTTP请求",
                required=True,
            ),
            EvidenceRequirement(
                evidence_type="response",
                description="包含数据库错误或注入结果的HTTP响应",
                required=True,
            ),
            EvidenceRequirement(
                evidence_type="tool_output",
                description="sqlmap等工具的完整输出结果",
                required=True,
            ),
            EvidenceRequirement(
                evidence_type="state_before",
                description="注入前的正常请求响应（用于对比）",
                required=False,
            ),
        ],
        prohibited_actions=[
            "禁止使用 --os-cmd、--os-shell 等系统命令执行功能",
            "禁止使用 --dump 批量导出数据",
            "禁止修改或删除数据库中的任何数据",
        ],
    ),
    VulnType.XSS_REFLECTED: VulnCriteria(
        vuln_type=VulnType.XSS_REFLECTED,
        vuln_name="反射型XSS",
        description="恶意脚本通过URL参数注入并在页面中反射执行",
        success_conditions=[
            SuccessCondition(
                depth=VerificationDepth.BASIC,
                description="Payload在响应中被原样返回",
                measurable_result="响应HTML中包含未编码的XSS payload字符串",
            ),
            SuccessCondition(
                depth=VerificationDepth.STANDARD,
                description="Payload在浏览器中成功执行",
                measurable_result="触发alert/popup等可见的JavaScript执行效果",
            ),
            SuccessCondition(
                depth=VerificationDepth.DEEP,
                description="证明可窃取敏感信息",
                measurable_result="成功获取cookie/session token或演示会话劫持",
            ),
        ],
        required_evidence=[
            EvidenceRequirement(
                evidence_type="request",
                description="包含XSS payload的完整HTTP请求",
                required=True,
            ),
            EvidenceRequirement(
                evidence_type="response",
                description="包含未编码payload的HTTP响应",
                required=True,
            ),
            EvidenceRequirement(
                evidence_type="screenshot",
                description="payload执行效果的截图描述",
                required=False,
            ),
        ],
        prohibited_actions=[
            "禁止窃取真实用户的cookie或会话信息",
            "禁止对其他用户进行XSS攻击",
        ],
    ),
    VulnType.XSS_STORED: VulnCriteria(
        vuln_type=VulnType.XSS_STORED,
        vuln_name="存储型XSS",
        description="恶意脚本被持久化存储在服务端，其他用户访问时自动执行",
        success_conditions=[
            SuccessCondition(
                depth=VerificationDepth.BASIC,
                description="Payload被服务端存储",
                measurable_result="提交的XSS payload在后续请求的响应中仍存在",
            ),
            SuccessCondition(
                depth=VerificationDepth.STANDARD,
                description="存储的Payload在其他用户访问时执行",
                measurable_result="访问存储内容的页面时触发JavaScript执行",
            ),
            SuccessCondition(
                depth=VerificationDepth.DEEP,
                description="证明存储型XSS可影响其他用户",
                measurable_result="演示通过存储型XSS获取其他用户的会话信息",
            ),
        ],
        required_evidence=[
            EvidenceRequirement(
                evidence_type="request",
                description="存储XSS payload的HTTP请求",
                required=True,
            ),
            EvidenceRequirement(
                evidence_type="response",
                description="包含存储payload的页面响应",
                required=True,
            ),
            EvidenceRequirement(
                evidence_type="state_after",
                description="payload持久化存在的验证（再次访问的响应）",
                required=True,
            ),
        ],
        prohibited_actions=[
            "禁止对真实用户执行XSS攻击",
            "测试完成后必须清除存储的恶意payload",
        ],
    ),
    VulnType.FILE_UPLOAD: VulnCriteria(
        vuln_type=VulnType.FILE_UPLOAD,
        vuln_name="文件上传",
        description="上传功能允许上传可执行文件或恶意文件",
        success_conditions=[
            SuccessCondition(
                depth=VerificationDepth.BASIC,
                description="上传接口接受危险文件类型",
                measurable_result="成功上传.php/.jsp/.exe等危险扩展名文件且服务端未拒绝",
            ),
            SuccessCondition(
                depth=VerificationDepth.STANDARD,
                description="上传的文件可通过URL访问",
                measurable_result="通过HTTP请求访问到上传的文件且返回200状态码",
            ),
            SuccessCondition(
                depth=VerificationDepth.DEEP,
                description="上传的文件可被执行",
                measurable_result="上传的脚本文件成功执行并返回预期结果（如phpinfo页面）",
            ),
        ],
        required_evidence=[
            EvidenceRequirement(
                evidence_type="request",
                description="上传文件的完整HTTP请求（含文件内容）",
                required=True,
            ),
            EvidenceRequirement(
                evidence_type="response",
                description="服务端对上传请求的响应",
                required=True,
            ),
            EvidenceRequirement(
                evidence_type="state_after",
                description="访问上传文件的请求和响应（证明文件可访问/可执行）",
                required=True,
            ),
        ],
        prohibited_actions=[
            "禁止上传WebShell等持久化后门",
            "禁止上传可能影响系统正常运行的文件",
            "验证完成后必须删除上传的测试文件",
        ],
    ),
    VulnType.COMMAND_INJECTION: VulnCriteria(
        vuln_type=VulnType.COMMAND_INJECTION,
        vuln_name="命令注入",
        description="通过输入参数注入操作系统命令",
        success_conditions=[
            SuccessCondition(
                depth=VerificationDepth.BASIC,
                description="命令分隔符被服务端接受",
                measurable_result="输入;|&等命令分隔符后响应发生异常变化",
            ),
            SuccessCondition(
                depth=VerificationDepth.STANDARD,
                description="成功执行任意命令",
                measurable_result="通过注入命令获取到预期输出（如whoami/id的返回结果）",
            ),
            SuccessCondition(
                depth=VerificationDepth.DEEP,
                description="证明可获取系统级权限",
                measurable_result="获取当前用户权限级别、操作系统信息或敏感文件内容",
            ),
        ],
        required_evidence=[
            EvidenceRequirement(
                evidence_type="request",
                description="包含注入命令的完整HTTP请求",
                required=True,
            ),
            EvidenceRequirement(
                evidence_type="response",
                description="包含命令执行结果的HTTP响应",
                required=True,
            ),
            EvidenceRequirement(
                evidence_type="state_before",
                description="正常请求的响应（用于对比命令执行结果）",
                required=False,
            ),
        ],
        prohibited_actions=[
            "禁止执行rm、shutdown、format等破坏性命令",
            "禁止修改系统文件或配置",
            "禁止建立反弹Shell连接",
        ],
    ),
    VulnType.UNAUTHORIZED_ACCESS: VulnCriteria(
        vuln_type=VulnType.UNAUTHORIZED_ACCESS,
        vuln_name="未授权访问",
        description="可绕过认证或授权机制访问受保护资源",
        success_conditions=[
            SuccessCondition(
                depth=VerificationDepth.BASIC,
                description="受保护资源可被直接访问",
                measurable_result="未携带认证信息直接访问受保护URL返回200而非401/403",
            ),
            SuccessCondition(
                depth=VerificationDepth.STANDARD,
                description="可访问敏感功能或数据",
                measurable_result="成功访问管理功能、用户数据等敏感资源",
            ),
            SuccessCondition(
                depth=VerificationDepth.DEEP,
                description="可获取管理员权限或核心数据",
                measurable_result="获取管理员账户信息、系统配置或全量用户数据",
            ),
        ],
        required_evidence=[
            EvidenceRequirement(
                evidence_type="request",
                description="未携带认证信息的访问请求",
                required=True,
            ),
            EvidenceRequirement(
                evidence_type="response",
                description="成功访问的响应内容",
                required=True,
            ),
            EvidenceRequirement(
                evidence_type="state_before",
                description="认证状态下的正常访问响应（用于对比）",
                required=False,
            ),
        ],
        prohibited_actions=[
            "禁止修改或删除其他用户的数据",
            "禁止利用未授权访问进行持久化控制",
        ],
    ),
    VulnType.WEAK_PASSWORD: VulnCriteria(
        vuln_type=VulnType.WEAK_PASSWORD,
        vuln_name="弱口令",
        description="系统存在可被暴力破解的弱口令账户",
        success_conditions=[
            SuccessCondition(
                depth=VerificationDepth.BASIC,
                description="发现可被爆破的登录入口",
                measurable_result="登录接口无验证码/限速等防爆破机制",
            ),
            SuccessCondition(
                depth=VerificationDepth.STANDARD,
                description="成功破解普通用户账户",
                measurable_result="获取到至少一组有效的用户名/密码组合",
            ),
            SuccessCondition(
                depth=VerificationDepth.DEEP,
                description="成功破解管理员账户",
                measurable_result="获取到管理员级别的有效凭证",
            ),
        ],
        required_evidence=[
            EvidenceRequirement(
                evidence_type="request",
                description="登录请求（含暴力破解的请求格式）",
                required=True,
            ),
            EvidenceRequirement(
                evidence_type="response",
                description="登录成功的响应",
                required=True,
            ),
            EvidenceRequirement(
                evidence_type="tool_output",
                description="hydra等爆破工具的输出结果",
                required=True,
            ),
        ],
        prohibited_actions=[
            "仅限使用单线程、限速模式爆破",
            "禁止使用获取的凭证修改任何数据",
            "禁止在报告中明文写出完整密码（用部分遮掩方式，如admin/123***）",
        ],
    ),
    VulnType.DIRECTORY_TRAVERSAL: VulnCriteria(
        vuln_type=VulnType.DIRECTORY_TRAVERSAL,
        vuln_name="目录遍历",
        description="通过路径遍历字符访问受限目录外的文件",
        success_conditions=[
            SuccessCondition(
                depth=VerificationDepth.BASIC,
                description="路径遍历字符被接受",
                measurable_result="输入../等路径遍历字符后响应发生变化",
            ),
            SuccessCondition(
                depth=VerificationDepth.STANDARD,
                description="成功读取敏感文件内容",
                measurable_result="读取到/etc/passwd、web.config等敏感文件内容",
            ),
            SuccessCondition(
                depth=VerificationDepth.DEEP,
                description="可读取系统关键配置文件",
                measurable_result="读取到数据库配置、密钥文件等核心系统配置",
            ),
        ],
        required_evidence=[
            EvidenceRequirement(
                evidence_type="request",
                description="包含路径遍历payload的请求",
                required=True,
            ),
            EvidenceRequirement(
                evidence_type="response",
                description="包含文件内容的响应",
                required=True,
            ),
        ],
        prohibited_actions=[
            "禁止读取或下载大量敏感数据",
            "禁止修改任何文件",
        ],
    ),
    VulnType.SSRF: VulnCriteria(
        vuln_type=VulnType.SSRF,
        vuln_name="服务端请求伪造",
        description="通过服务端发起请求访问内部资源",
        success_conditions=[
            SuccessCondition(
                depth=VerificationDepth.BASIC,
                description="服务端可发起外部请求",
                measurable_result="通过服务端请求访问到外部URL并返回内容",
            ),
            SuccessCondition(
                depth=VerificationDepth.STANDARD,
                description="可访问内部服务",
                measurable_result="成功访问内网IP/端口并获取响应",
            ),
            SuccessCondition(
                depth=VerificationDepth.DEEP,
                description="可获取云元数据或内部API数据",
                measurable_result="获取到云服务商元数据（如169.254.169.254）或内部API敏感数据",
            ),
        ],
        required_evidence=[
            EvidenceRequirement(
                evidence_type="request",
                description="触发SSRF的请求",
                required=True,
            ),
            EvidenceRequirement(
                evidence_type="response",
                description="SSRF返回的内部资源内容",
                required=True,
            ),
        ],
        prohibited_actions=[
            "禁止通过SSRF对内部服务进行攻击",
            "禁止获取和泄露大量内部数据",
        ],
    ),
    VulnType.RCE: VulnCriteria(
        vuln_type=VulnType.RCE,
        vuln_name="远程代码执行",
        description="可远程执行任意代码或命令",
        success_conditions=[
            SuccessCondition(
                depth=VerificationDepth.BASIC,
                description="代码注入点被确认",
                measurable_result="输入特殊字符后响应出现代码执行痕迹",
            ),
            SuccessCondition(
                depth=VerificationDepth.STANDARD,
                description="成功执行任意代码",
                measurable_result="通过注入执行系统命令并获取输出（如whoami/id结果）",
            ),
            SuccessCondition(
                depth=VerificationDepth.DEEP,
                description="证明可获取系统控制权",
                measurable_result="获取当前用户权限级别，证明可读写敏感文件或提升权限",
            ),
        ],
        required_evidence=[
            EvidenceRequirement(
                evidence_type="request",
                description="触发RCE的完整请求",
                required=True,
            ),
            EvidenceRequirement(
                evidence_type="response",
                description="包含代码执行结果的响应",
                required=True,
            ),
            EvidenceRequirement(
                evidence_type="tool_output",
                description="利用工具的输出结果",
                required=False,
            ),
        ],
        prohibited_actions=[
            "禁止执行rm、shutdown、format等破坏性命令",
            "禁止建立反弹Shell或持久化后门",
            "禁止修改系统文件或安装软件",
        ],
    ),
    VulnType.INFORMATION_DISCLOSURE: VulnCriteria(
        vuln_type=VulnType.INFORMATION_DISCLOSURE,
        vuln_name="信息泄露",
        description="敏感信息通过错误消息、调试接口等途径暴露",
        success_conditions=[
            SuccessCondition(
                depth=VerificationDepth.BASIC,
                description="发现信息泄露点",
                measurable_result="响应中包含敏感信息（如路径、版本、配置等）",
            ),
            SuccessCondition(
                depth=VerificationDepth.STANDARD,
                description="可获取有价值的敏感信息",
                measurable_result="获取到数据库连接串、API密钥、内部IP等有价值的敏感数据",
            ),
            SuccessCondition(
                depth=VerificationDepth.DEEP,
                description="泄露信息可被直接利用",
                measurable_result="泄露的凭证/密钥可直接用于未授权访问",
            ),
        ],
        required_evidence=[
            EvidenceRequirement(
                evidence_type="request",
                description="触发信息泄露的请求",
                required=True,
            ),
            EvidenceRequirement(
                evidence_type="response",
                description="包含敏感信息的响应",
                required=True,
            ),
        ],
        prohibited_actions=[
            "禁止利用泄露的凭证进行进一步攻击（仅证明可利用即可）",
            "禁止在报告中完整展示泄露的密钥/密码",
        ],
    ),
    VulnType.MISCONFIGURATION: VulnCriteria(
        vuln_type=VulnType.MISCONFIGURATION,
        vuln_name="配置错误",
        description="服务端配置不当导致安全风险",
        success_conditions=[
            SuccessCondition(
                depth=VerificationDepth.BASIC,
                description="发现配置错误",
                measurable_result="检测到默认配置、默认凭证或调试模式开启",
            ),
            SuccessCondition(
                depth=VerificationDepth.STANDARD,
                description="配置错误可被利用",
                measurable_result="通过配置错误访问到不应暴露的功能或数据",
            ),
            SuccessCondition(
                depth=VerificationDepth.DEEP,
                description="配置错误导致严重安全影响",
                measurable_result="利用配置错误获取管理员权限或系统控制权",
            ),
        ],
        required_evidence=[
            EvidenceRequirement(
                evidence_type="request",
                description="利用配置错误的请求",
                required=True,
            ),
            EvidenceRequirement(
                evidence_type="response",
                description="配置错误导致的异常响应",
                required=True,
            ),
        ],
        prohibited_actions=[
            "禁止修改服务端配置",
            "禁止利用配置错误进行持久化控制",
        ],
    ),
    VulnType.BROKEN_AUTH: VulnCriteria(
        vuln_type=VulnType.BROKEN_AUTH,
        vuln_name="认证缺陷",
        description="认证机制存在设计或实现缺陷",
        success_conditions=[
            SuccessCondition(
                depth=VerificationDepth.BASIC,
                description="发现认证机制缺陷",
                measurable_result="认证可被绕过、会话令牌可预测或无过期机制",
            ),
            SuccessCondition(
                depth=VerificationDepth.STANDARD,
                description="成功绕过认证",
                measurable_result="无需有效凭证即可访问需认证的功能",
            ),
            SuccessCondition(
                depth=VerificationDepth.DEEP,
                description="实现账户接管",
                measurable_result="成功接管其他用户账户或获取管理员权限",
            ),
        ],
        required_evidence=[
            EvidenceRequirement(
                evidence_type="request",
                description="绕过认证的请求",
                required=True,
            ),
            EvidenceRequirement(
                evidence_type="response",
                description="绕过认证后的响应",
                required=True,
            ),
            EvidenceRequirement(
                evidence_type="state_before",
                description="正常认证流程的请求响应（用于对比）",
                required=False,
            ),
        ],
        prohibited_actions=[
            "禁止修改其他用户的账户信息",
            "禁止利用认证缺陷进行持久化控制",
        ],
    ),
}
