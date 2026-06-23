"""威胁建模节点模块 - 基于侦察汇总结果进行攻击面建模分析"""

import re

from langchain_core.messages import AIMessage, AIMessageChunk, HumanMessage

from app.nodes.llm import get_llm
from app.nodes.state import WorkflowState

FALLBACK_TEXT = "威胁建模出现异常，请稍后重试"

THREAT_MODELING_PROMPT = """你是一位实战经验丰富的渗透测试专家。你的任务是基于已经侦察到的数据，从攻击者视角对目标进行攻击面建模，方便后续的渗透测试队友根据建模结果进行攻击。

## 目标信息
- 目标：{target_asset}
- 侦察数据：
{recon_results}

## 风险信号（由规则引擎从侦察数据中自动提取）
{risk_signals}

---

## 本地 CVE 漏洞库数据（权威漏洞参考）
如果上面的"风险信号"中包含了 `=== CVE 漏洞库查询结果 ===` 小节，则表示规则引擎已经从本地 CVE 漏洞库中查询到了与目标技术栈相关的已知漏洞。

**你必须充分利用这些 CVE 数据：**
1. 在「3. 潜在风险方向」中，**必须**列出 CVE 查询结果中严重度最高的前 3 个漏洞，格式为 `[CVE-XXXX-XXXX] 中文标题（严重度/CVSS）`，并提供简短的风险依据。
2. 在「7. 风险优先级」中，CVE 查询结果中的 HIGH/CRITICAL 级别的漏洞应列为"紧急"或"高"优先级。
3. 如果 CVE 查询结果与侦察数据中的技术栈版本吻合，请在分析中明确说明"根据本地 CVE 漏洞库匹配，该版本存在以下已知漏洞"。

如果风险信号中**没有** `=== CVE 漏洞库查询结果 ===` 小节，则无需提及 CVE 数据，按正常流程分析。

---

## 分析原则（最重要，违反将导致分析无效）

**原则1：信息发现 ≠ 漏洞**
以下内容默认属于"信息发现"，不得列为漏洞或威胁：
- 技术栈识别（Nginx/PHP/Apache版本检测、Wappalyzer等）
- TLS/SSL版本与配置
- WAF/CDN检测结果
- HTTP安全头缺失
- DNS记录、CAA记录
- SSL证书信息
- Server Banner

只有同时满足以下条件之一，才能升级为"潜在风险方向"：
1. 侦察数据或漏洞扫描结果中已存在明确的漏洞编号（如 nuclei 输出 CVE-XXXX-XXXX）
2. 已找到对应的本地 CVE 漏洞库记录（见上文「本地 CVE 漏洞库数据」小节）
3. 已存在可验证的明确利用路径（如发现未授权访问的后台管理入口）
4. 已被漏洞扫描工具明确标记为 medium/high/critical 级别

**原则2：CVE 编号的使用规则**
- 你可以引用「本地 CVE 漏洞库数据」中的 CVE 编号作为权威参考，这是数据库匹配结果，不属于"推测"。
- 你也可以引用侦察数据中 nuclei 等扫描工具直接输出的 CVE 编号。
- **禁止**行为：不得自行编造 CVE 编号，不得假设不在上述两个来源中的漏洞存在。

**原则3：基于数据，不做模板填充**
- 如果侦察数据显示目标是 CTF 平台/测试环境，请如实分析，不要套用"教育机构数据泄露"模板。
- 如果目标性质无法从数据中判断，写"目标性质未明确"，不猜测。

**原则4：禁止空泛表达**
以下空泛表达禁止出现：
- "可能存在安全风险"
- "可能增加攻击面"
- "可能被攻击"
- "需要进一步验证"（除非说明了具体验证方向）

所有风险描述必须指向：明确的攻击面 + 明确的攻击方向 + 明确的影响后果。

## 分析框架

### 1. 目标性质判断（2-3句话）
基于首页源码、域名、标题等信息，判断目标是：
a) 教育机构真实业务系统
b) CTF/教学/测试平台
c) 无法判断
说明判断依据（引用侦察数据中的具体发现）。

### 2. 攻击面分析（Attack Surface）
从侦察数据中识别目标暴露出的主要攻击面。**只写已发现的，不推测不存在的功能。**

包括但不限于：
- Web入口（发现的URL、端点）
- 登录认证入口（发现的登录表单、认证页面）
- 暴露端口（端口扫描结果中发现的开放端口与服务）
- 后台管理入口（发现的管理路径）
- 文件上传点
- 子域名资产（子域名枚举结果）
- HTTP服务与技术栈特征
- 第三方组件/框架

对每个攻击面，用"发现了什么"描述，附侦察数据中的具体证据。

### 3. 潜在风险方向
基于攻击面分析，给出值得关注的渗透测试方向。**这不是已确认的漏洞，而是基于攻击面的合理推断。**

对每个方向，用以下结构：
```
[方向名称]
- 关联攻击面：（引用第2节中的攻击面条目）
- 测试方向：（SQL注入/弱口令/未授权访问/RCE/文件包含/...）
- 风险依据：（为什么这个攻击面值得测试）
- 预估影响：（如果存在漏洞，可能造成什么后果）
```

**过滤规则**：
- 如果 nuclei 没有输出 critical/high/medium 的漏洞，写"当前侦察数据中未发现可直接利用的高危漏洞"。
- 不要把 Nginx/PHP 版本检测、TLS 版本检测、WAF 检测、CAA 记录、SSL 证书信息列为潜在风险方向。

### 4. 信息发现（非风险，但值得注意）
把以下类型的信息发现放在这里，说明其安全含义但不列为风险方向：
- 技术栈版本过时（但未发现已知利用方式）
- 缺少安全 HTTP 头
- 未部署 WAF
- 通配符 DNS 配置
- SSL/TLS 配置信息

格式：`- [信息发现]：简述 + 安全含义（1句话）`

### 5. 建议后续验证方向
基于攻击面和潜在风险方向，给出推荐的下一步测试方向。

要求：
- 只给测试方向，不给攻击步骤
- 不生成 payload
- 不生成具体命令
- 每个方向指向第2节中的具体攻击面

示例方向（仅供参考，请根据实际侦察数据生成）：
- 登录表单弱口令测试
- 登录表单SQL注入测试
- 子域名进一步枚举
- 后台路径暴力破解
- 技术栈版本漏洞验证

### 6. 影响评估（结合目标性质）
- 目标为 CTF 平台：影响限于竞赛环境内的权限提升或题目泄露
- 目标为教育机构业务系统：分析对数据、服务、合规的影响
- 目标性质未明确：分情况简要说明

### 7. 风险优先级
**只列出真正需要优先处理的项**：
- 紧急：可直接利用的高危漏洞（nuclei critical/high）
- 高：需要简单条件的中危漏洞（nuclei medium）
- 中：需要较苛刻条件的漏洞或高风险攻击面
- 低：信息发现，无直接利用路径

如果没有任何高危漏洞，第一句话写"当前侦察数据中未发现需要紧急处理的高危漏洞"。

## 输出格式
只输出 Markdown 格式的分析报告。不要输出解释性文字。不要给出渗透测试执行命令。
"""


def _extract_risk_signals(recon_text: str) -> str:
    """从侦察文本中提取风险信号，辅助 LLM 聚焦关键信息"""
    if not recon_text or not recon_text.strip():
        return "未提取到风险信号"

    signals: list[str] = []
    detected_frameworks: list[str] = []

    login_patterns = [
        r"登录|login|signin|用户名|username|密码|password|认证|auth",
    ]
    for pattern in login_patterns:
        if re.search(pattern, recon_text, re.IGNORECASE):
            signals.append("发现登录/认证入口")
            break

    if re.search(r"管理|admin|后台|backend|dashboard|panel", recon_text, re.IGNORECASE):
        signals.append("发现管理/后台相关路径")

    if re.search(r"文件|上传|upload|file", recon_text, re.IGNORECASE):
        signals.append("发现文件上传相关功能")

    if re.search(r"API|接口|api|endpoint|graphql", recon_text, re.IGNORECASE):
        signals.append("发现API接口")

    if re.search(r"PHP\s*\d+\.\d+|Nginx\s*\d+\.\d+|Apache\s*\d+\.\d+|Tomcat\s*\d+\.\d+", recon_text):
        signals.append("识别到具体技术栈版本（可针对性查找已知漏洞）")

    # 识别特定框架/CMS，同时记录框架名称用于 CVE 查询
    framework_patterns = {
        "ThinkPHP": r"ThinkPHP",
        "Laravel": r"Laravel",
        "Django": r"Django",
        "Spring": r"\bSpring\b",
        "WordPress": r"WordPress",
        "Drupal": r"Drupal",
        "Joomla": r"Joomla",
        "Struts": r"Struts",
        "PHP": r"\bPHP\b",
        "Tomcat": r"Tomcat",
        "Nginx": r"Nginx",
        "Apache": r"\bApache\b",
        "IIS": r"\bIIS\b",
        "Node.js": r"Node\.?js",
        "Express": r"\bExpress\b",
        "Flask": r"\bFlask\b",
        "Ruby on Rails": r"Ruby\s+on\s+Rails|Rails",
        "jQuery": r"jQuery",
        "Bootstrap": r"\bBootstrap\b",
    }
    for name, pattern in framework_patterns.items():
        if re.search(pattern, recon_text, re.IGNORECASE):
            detected_frameworks.append(name)

    if detected_frameworks:
        signals.append("识别到特定框架/CMS（存在框架级漏洞风险）")

    nucleus_high = re.findall(r"\[(?:HIGH|CRITICAL|MEDIUM)\]", recon_text, re.IGNORECASE)
    if nucleus_high:
        for match in nucleus_high:
            signals.append(f"漏洞扫描发现: {match}")

    port_matches = re.findall(r"(\d+)/(?:tcp|open)", recon_text, re.IGNORECASE)
    if port_matches:
        unique_ports = sorted(set(port_matches), key=int)
        signals.append(f"开放端口: {', '.join(unique_ports)}")

    cve_matches = re.findall(r"CVE-\d{4}-\d{4,}", recon_text, re.IGNORECASE)
    if cve_matches:
        for cve in cve_matches:
            signals.append(f"漏洞扫描报告CVE: {cve}")

    domain_matches = re.findall(r"(?:子域名|subdomain|domain)[:\s]*(.+?)(?:\n|$)", recon_text, re.IGNORECASE)
    if domain_matches:
        signals.append("发现子域名/多域名资产")

    # ---- CVE 漏洞库查询 ----
    if detected_frameworks:
        print(f"\n[威胁建模] CVE 查询: 检测到 {len(detected_frameworks)} 个框架/CMS: {', '.join(detected_frameworks[:5])}，查询本地漏洞库...")
        cve_report = _query_cve_for_frameworks(detected_frameworks)
        if cve_report:
            print("[威胁建模] CVE 查询: ✅ 已匹配到相关漏洞记录")
        else:
            print("[威胁建模] CVE 查询: 未在本地漏洞库中匹配到相关记录")
    else:
        print("[威胁建模] CVE 查询: 侦察数据中未识别到已知框架/CMS，跳过漏洞库查询")
        cve_report = ""

    # ---- CVE 指纹补充查询 ----
    fingerprint_report = _query_cve_fingerprints(recon_text)

    if not signals and not cve_report and not fingerprint_report:
        return "未能从侦察数据中提取到风险信号（CVE 查询: 无匹配框架）"

    signal_text = "\n".join(f"- {s}" for s in signals if s)
    parts = [signal_text]
    if cve_report:
        parts.append("\n\n=== CVE 漏洞库查询结果 ===\n\n" + cve_report)
    if fingerprint_report:
        parts.append("\n\n=== Struts2 OGNL 注入漏洞指纹 ===\n\n" + fingerprint_report)
    return "".join(parts)


def _query_cve_for_frameworks(frameworks: list[str]) -> str:
    """
    对识别到的框架/CMS 技术栈查询 CVE 数据库

    优先使用 vendor/product 精确匹配，确保返回的 CVE 与目标技术栈直接相关。
    对于通用技术（PHP、Nginx 等），keyword 搜索会匹配到不相关的产品，
    所以必须用 vendor/product 过滤。

    参数:
        frameworks: 检测到的框架名称列表

    返回:
        CVE 查询结果的中文 Markdown 文本，查询失败或无结果时返回空字符串
    """
    if not frameworks:
        return ""

    # 框架名 → CVE 库中的 (vendor, product) 映射
    # 优先精确匹配，避免 keyword 搜索返回不相关产品的 CVE
    vendor_product_map = {
        "ThinkPHP": ("thinkphp", "thinkphp"),
        "Laravel": ("laravel", "laravel"),
        "Django": ("djangoproject", "django"),
        "Spring": ("pivotal", "spring_framework"),
        "WordPress": ("wordpress", "wordpress"),
        "Drupal": ("drupal", "drupal"),
        "Joomla": ("joomla", "joomla"),
        "Struts": ("apache", "struts"),
        "PHP": ("php", "php"),
        "Tomcat": ("apache", "tomcat"),
        "Nginx": ("nginx", "nginx"),
        "Apache": ("apache", "http_server"),
        "IIS": ("microsoft", "internet_information_services"),
        "Node.js": ("nodejs", "node.js"),
        "Express": ("expressjs", "express"),
        "Flask": ("palletsprojects", "flask"),
        "Ruby on Rails": ("rubyonrails", "rails"),
        "jQuery": ("jquery", "jquery"),
        "Bootstrap": ("getbootstrap", "bootstrap"),
    }

    # 限制最多查询 5 个技术栈
    query_list = frameworks[:5]

    try:
        from app.tools.cve_tool import CveQueryTool

        all_sections: list[str] = []
        seen_cves: set[str] = set()

        with CveQueryTool() as cve_tool:
            for name in query_list:
                results = []
                if name in vendor_product_map:
                    vendor, product = vendor_product_map[name]
                    results = cve_tool.search_by_vendor_product(vendor, product, limit=5)

                # vendor/product 无结果时，回退到 keyword 搜索
                if not results:
                    results = cve_tool.search_by_keyword(name, limit=5)

                if not results:
                    continue

                # 去重
                unique = [r for r in results if r.get("cve", "") not in seen_cves]
                if not unique:
                    continue
                for r in unique:
                    seen_cves.add(r.get("cve", ""))

                section = f"### 技术栈: {name}（匹配 {len(unique)} 条 CVE）\n\n"
                section += cve_tool._format_rows(unique)
                all_sections.append(section)

        if not all_sections:
            return ""

        return "\n".join(all_sections)
    except FileNotFoundError:
        print("[威胁建模] CVE 查询: CVE 数据库文件未找到，跳过 CVE 查询")
        return ""
    except Exception:
        print("[威胁建模] CVE 查询: 查询出现异常，跳过 CVE 查询")
        return ""


def _query_cve_fingerprints(recon_text: str) -> str:
    """从侦察文本中检测框架指示器，查询补充 CVE 指纹数据库

    与 _query_cve_for_frameworks 的区别：
    - _query_cve_for_frameworks 基于已识别的框架名查询 CVE 数据库
    - _query_cve_fingerprints 基于侦察文本中的 URL 特征、响应特征等指示器查询指纹数据

    参数:
        recon_text: 侦察汇总文本

    返回:
        指纹查询结果的中文 Markdown 文本，无结果时返回空字符串
    """
    try:
        from app.tools.cve_fingerprint import CveFingerprintTool

        tool = CveFingerprintTool()
        detected = tool.detect_framework_indicators(recon_text)
        if not detected:
            return ""

        print(f"[威胁建模] CVE 指纹: 检测到 {len(detected)} 个框架指示器匹配")
        return tool.format_fingerprint_report(detected)
    except Exception:
        print("[威胁建模] CVE 指纹: 查询出现异常，跳过指纹查询")
        return ""


def threat_modeling_node(state: WorkflowState):
    """
    威胁建模节点（生成器模式，支持流式输出）

    在 LLM 流式生成过程中，每积累一定量文本就 yield 一次部分结果，
    使上层消费者能实时看到分析进展，避免长时间无输出。

    使用固定 msg_id 使 add_messages reducer 替换而非追加消息，
    streamInvoke 的增量检测确保 CLI 只输出新增内容。
    """
    target_asset = state.get("target_asset")
    recon_text = state.get("final_response") or str(state.get("recon_results") or "")
    session_id = state.get("session_id", "unknown")
    stream_msg_id = f"tm_stream_{session_id}"

    if not target_asset or not recon_text.strip():
        analysis = FALLBACK_TEXT
        yield {
            "threat_analysis": analysis,
            "messages": [AIMessage(content=analysis, id=stream_msg_id)],
            **{k: v for k, v in state.items() if k not in ["threat_analysis", "messages"]},
        }
        return

    risk_signals = _extract_risk_signals(recon_text)

    # 安全填充：对数据中的花括号进行转义，防止 .format() 因 JSON 等数据中的 {} 崩溃
    prompt = THREAT_MODELING_PROMPT.format(
        target_asset=str(target_asset).replace("{", "{{").replace("}", "}}"),
        recon_results=recon_text.replace("{", "{{").replace("}", "}}"),
        risk_signals=risk_signals.replace("{", "{{").replace("}", "}}"),
    )

    try:
        llm = get_llm()
        chunks: list[str] = []
        last_yield_len = 0
        STREAM_YIELD_INTERVAL = 50

        for chunk in llm.stream([HumanMessage(content=prompt)]):
            # 兼容 AIMessageChunk 和 BaseMessageChunk 的 content 访问
            content = chunk.content if isinstance(chunk, AIMessageChunk) else getattr(chunk, 'content', None)
            if content:
                chunks.append(str(content))

            current_len = sum(len(c) for c in chunks)
            if current_len - last_yield_len >= STREAM_YIELD_INTERVAL:
                partial = "".join(chunks)
                yield {
                    "threat_analysis": partial,
                    "messages": [AIMessage(content=partial, id=stream_msg_id)],
                    **{k: v for k, v in state.items() if k not in ["threat_analysis", "messages"]},
                }
                last_yield_len = current_len

        analysis = "".join(chunks) or FALLBACK_TEXT
        if not analysis.strip():
            analysis = FALLBACK_TEXT

    except Exception as e:
        analysis = f"{FALLBACK_TEXT}（原因：{str(e)}）"

    yield {
        "threat_analysis": analysis,
        "messages": [AIMessage(content=analysis, id=stream_msg_id)],
        **{k: v for k, v in state.items() if k not in ["threat_analysis", "messages"]},
    }