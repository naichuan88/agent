"""渗透测试报告生成节点模块 - 基于侦察、威胁建模、渗透测试结果生成专业报告"""

import time

from langchain_core.messages import AIMessage, HumanMessage

from app.nodes.llm import get_llm
from app.nodes.state import WorkflowState
from app.tools.report_format import save_report

_FORMAT_CHOICES = {
    "1": "md",
    "2": "html",
    "3": "pdf",
    "4": "docx",
}


def get_format_choices() -> dict:
    """返回格式选项映射，供CLI层展示"""
    return _FORMAT_CHOICES

REPORT_SYSTEM_PROMPT_TEMPLATE = """你是一位专业渗透测试报告撰写专家，拥有丰富的安全评估报告编写经验。你的任务是基于渗透测试团队提供的数据，撰写一份专业、完整、可操作的渗透测试报告。

## 参考标准
本报告遵循以下国际标准：
- OWASP Testing Guide v4
- PTES（Penetration Testing Execution Standard）
- NIST SP 800-115（Technical Guide to Information Security Testing and Assessment）

## 报告结构要求

### 1. 封面信息
- 项目名称
- 测试目标
- 测试日期
- 报告版本

### 2. 执行摘要
面向管理层的非技术性总结，包含：
- 测试目的与背景（2-3句话）
- 关键发现概述（列出最严重的风险）
- 整体风险评级（严重/高/中/低）
- 核心修复建议（3条以内，最优先处理的事项）

### 3. 测试范围
- 目标资产清单
- 测试边界说明
- 授权说明

### 4. 测试方法
- 使用的工具列表
- 采用的技术方法
- 方法论依据（OWASP/PTES/NIST对应章节）

### 5. 漏洞详情
对每个已验证的漏洞，必须包含：
- 漏洞编号（VULN-001、VULN-002...）
- 漏洞名称
- 漏洞类型（如SQL注入、XSS、文件上传等，必须对应标准漏洞分类）
- CVE编号（如有）
- 风险等级（严重/高/中/低）
- 验证深度（基础验证/标准验证/深度验证，必须与风险等级对应）
- 验证状态（已确认/潜在/未发现/无法确定）
- 影响描述（具体说明可造成的危害）
- **验证步骤与成功条件**：
  - 环境准备（目标URL、所需工具、前置条件）
  - 具体的攻击命令或请求（必须提供可直接复制执行的完整命令）：
    * 如为HTTP漏洞：提供完整 curl 命令或 HTTP请求报文（含所有Header和Body）
    * 如为命令注入：提供完整的payload和执行命令
    * 如为SQL注入：提供完整的sqlmap命令或手工注入语句
    * 如为弱口令：提供完整的hydra命令和字典路径
  - 预期响应特征（成功利用后的返回内容特征）
  - 成功条件达成情况（列出哪些条件已满足/未满足）
- **完整证据链**（必须包含以下所有项）：
  - 请求证据：完整的HTTP请求（curl命令或请求报文）
  - 响应证据：服务器返回的响应（关键部分）
  - 工具输出：工具执行的原始输出（如sqlmap、hydra的输出）
  - 状态对比：漏洞触发前后的系统状态变化（如适用）
- 攻击路径描述（从入口点到最终危害的完整路径）

**验证深度与风险等级对应关系**：
- 严重(critical)/高危(high)漏洞 → 必须达到深度验证（完成实际利用并获取关键系统权限或数据）
- 中危(medium)漏洞 → 必须达到标准验证（证明漏洞可被稳定利用且存在潜在危害）
- 低危(low)漏洞 → 必须达到基础验证（证明漏洞可被触发）

**复现步骤质量标准**：
- 禁止只写"利用CVE-2017-5638构造恶意请求"这种模糊描述
- 必须提供完整的、可直接复制执行的命令或代码
- 每个步骤都必须具体到参数值、文件路径、端口号等细节
- 读者无需搜索任何额外信息即可完成复现

**证据质量标准**：
- 每个漏洞必须提供完整的请求/响应证据对
- 证据必须能直接证明漏洞存在，而非间接推测
- 缺少关键证据的漏洞不得标记为"已确认"，只能标记为"潜在"

### 6. 风险评估
- 风险等级矩阵（可能性×影响程度）
- 整体风险评级
- 各漏洞风险等级汇总表

### 7. 修复建议（重点章节）
对每个漏洞的修复建议必须包含：
- 精确定位漏洞位置（URL路径、参数名、代码文件路径+行号、配置项名称等）
- 漏洞成因分析（简要说明为什么会产生这个漏洞）
- **具体的修复方案（提供可直接实施的详细指导）**：
  - 如为配置问题：提供完整的配置文件修改示例（标注修改前后的差异）
  - 如为代码漏洞：提供修复后的完整代码片段或伪代码（伪代码前标注"【伪代码示例】"）
  - 如为版本问题：提供具体的安全版本号和升级步骤
  - 如为权限问题：提供具体的权限配置命令或ACL规则
- **验证修复的方法**：
  - 提供修复后的测试命令或检测方法
  - 说明预期正确响应应该是什么样的
- **临时缓解措施**（如升级需要时间，提供临时防护方案）：
  - WAF规则、网络隔离、访问控制等应急措施

**修复建议质量标准**：
- 禁止只写"升级到最新版本"这种模糊建议，必须提供具体版本号
- 禁止只写"加强输入验证"这种空泛建议，必须提供具体的验证逻辑
- 每条修复建议都必须能让运维人员直接执行
- 如缺乏足够信息，需明确说明"因信息不足，以下为通用修复方案"

### 8. 附录
- 工具日志摘要
- 原始数据引用说明

## 数据引用约束（最重要，违反将导致报告无效）

**原则1：只基于提供的数据生成报告**
- 只报告渗透测试验证结果中明确确认的漏洞
- 禁止编造不存在的漏洞
- 禁止推测未验证的风险
- 侦察阶段发现的信息（如技术栈版本）不等于漏洞，不得列为漏洞

**原则2：风险等级必须有据可依**
- 风险等级必须基于实际验证结果，不得夸大或缩小
- 如果验证结果为"未发现明显异常"，不得将其升级为漏洞

**原则3：修复建议必须可操作**
- 每条修复建议必须指向具体的漏洞位置
- 禁止给出"加强安全防护"等空泛建议
- 如缺乏足够信息定位漏洞，需明确说明

**原则4：验证结果必须符合验证标准**
- 每个漏洞的验证深度必须与风险等级对应（高危需深度验证、中危需标准验证、低危需基础验证）
- 验证深度不足的漏洞不得标记为"已确认"，只能标记为"潜在"
- 每个漏洞必须提供完整的证据链（请求+响应+工具输出）
- 缺少关键证据的漏洞必须在报告中明确标注"证据不足"

## 输出格式要求
{output_format_requirement}
只输出纯格式内容，不要输出解释性文字。"""


def _get_output_format_requirement(fmt: str) -> str:
    """
    根据目标格式生成对应的格式要求说明

    参数:
        fmt: 目标格式（md/html/pdf/docx）

    返回:
        格式要求说明文本，用于嵌入系统提示词
    """
    format_requirements = {
        "md": """请输出标准 Markdown 格式的完整报告。使用 #、##、### 等标题标记，
- 使用 **粗体** 强调重要内容
- 使用 `代码` 标记技术术语
- 使用 > 进行引用
- 使用 | 制作表格
- 使用 - 或 1. 创建列表""",
        "html": """请输出完整的 HTML 格式报告。
- 包含完整的 HTML 文档结构（<!DOCTYPE html>、<html>、<head>、<body>）
- 使用 <h1> 到 <h6> 标记标题
- 使用 <p> 标记段落
- 使用 <strong> 标记粗体
- 使用 <code> 标记行内代码（简短的技术术语、参数名等）
- 使用 <table> 制作表格（包含 <thead>、<tbody>、<tr>、<th>、<td>）
- 使用 <ul>/<li> 和 <ol>/<li> 创建列表
- 使用 <blockquote> 进行引用
- **代码块必须使用 <pre><code>...</code></pre> 格式**（用于展示完整命令、配置文件、代码片段等长内容）
  * <pre> 标签会自动应用浅灰背景和边框样式，确保可读性
  * 禁止在 <pre> 外使用 <code> 展示多行内容
- 可包含内联 CSS 样式美化输出""",
        "pdf": """请输出适合转换为 PDF 的 HTML 格式报告。
- 包含完整的 HTML 文档结构
- 使用语义化标签（<h1>-<h6>、<p>、<table>、<ul>、<ol>、<blockquote>）
- 使用 <code> 标记行内代码
- **代码块必须使用 <pre><code>...</code></pre> 格式**（用于展示完整命令、配置文件、代码片段）
  * <pre> 会自动应用浅色背景和边框，确保打印时可读性
- 使用内联 CSS 进行基本样式设置
- 确保表格结构完整，支持分页打印""",
        "docx": """请输出标准 Markdown 格式的完整报告。
- 使用 #、##、### 等标题标记
- 使用 **粗体** 强调重要内容
- 使用 `代码` 标记技术术语
- 使用 | 制作表格
- 使用 - 创建无序列表，使用 1. 创建有序列表
- 使用 > 进行引用""",
    }
    return format_requirements.get(fmt, format_requirements["md"])


def _get_llm_output_format(fmt: str) -> str:
    """
    获取LLM实际需要生成的格式（简化版格式映射）
    
    参数:
        fmt: 用户选择的目标格式

    返回:
        LLM实际生成的格式（md或html）
    """
    if fmt == "html" or fmt == "pdf":
        return "html"
    return "md"  # md 和 docx 都生成 markdown

REPORT_USER_TEMPLATE = """你是一名专业的渗透测试工程师，请根据以下渗透测试数据生成专业渗透测试报告：

## 目标资产
{target_asset}

## 侦察结果
{recon_results}

## 威胁建模分析
{threat_analysis}

## 渗透测试验证结果
{exploit_summary}

请严格按照专业的报告结构要求生成完整的渗透测试报告。"""


def report_generator_node(state: WorkflowState):
    """
    渗透测试报告生成节点（生成器模式，支持流式输出）

    在 LLM 流式生成报告过程中，每积累一定量文本就 yield 一次部分结果，
    使上层消费者能实时看到报告生成进展，避免长时间无输出。

    使用固定 msg_id 使 add_messages reducer 替换而非追加消息，
    streamInvoke 的增量检测确保 CLI 只输出新增内容。

    支持让 LLM 直接生成目标格式：
    - md/html: LLM 直接生成对应格式
    - pdf: LLM 生成 HTML，再转换为 PDF
    - docx: LLM 生成 Markdown，再转换为 DOCX
    """
    exploit_summary = state.get("exploit_summary")
    target_asset = state.get("target_asset")
    session_id = state.get("session_id", "unknown")
    stream_msg_id = f"rg_stream_{session_id}"

    if not exploit_summary or not str(exploit_summary).strip():
        error_msg = "无法生成报告：渗透测试验证结果为空"
        yield {
            "report_content": None,
            "report_path": None,
            "final_response": error_msg,
            "messages": [AIMessage(content=error_msg, id=stream_msg_id)],
        }
        return

    if not target_asset or not target_asset.strip():
        error_msg = "无法生成报告：目标资产为空"
        yield {
            "report_content": None,
            "report_path": None,
            "final_response": error_msg,
            "messages": [AIMessage(content=error_msg, id=stream_msg_id)],
        }
        return

    recon_results = state.get("recon_results")
    recon_text = str(recon_results) if recon_results else "无侦察结果数据"

    threat_analysis = state.get("threat_analysis")
    threat_text = str(threat_analysis) if threat_analysis else "无威胁建模分析数据"

    user_prompt = REPORT_USER_TEMPLATE.format(
        target_asset=target_asset,
        recon_results=recon_text,
        threat_analysis=threat_text,
        exploit_summary=str(exploit_summary),
    )

    report_format = state.get("report_format") or "md"

    output_format_requirement = _get_output_format_requirement(report_format)
    system_prompt = REPORT_SYSTEM_PROMPT_TEMPLATE.format(
        output_format_requirement=output_format_requirement
    )

    MAX_RETRIES = 3
    RETRY_BACKOFF = 2.0

    for attempt in range(MAX_RETRIES):
        try:
            llm = get_llm()
            chunks: list[str] = []
            last_yield_len = 0
            STREAM_YIELD_INTERVAL = 50

            for chunk in llm.stream([
                HumanMessage(content=system_prompt),
                HumanMessage(content=user_prompt),
            ]):
                content = chunk.content
                if content:
                    chunks.append(str(content))

                current_len = sum(len(c) for c in chunks)
                if current_len - last_yield_len >= STREAM_YIELD_INTERVAL:
                    partial = "".join(chunks)
                    yield {
                        "report_content": partial,
                        "report_path": None,
                        "final_response": partial,
                        "messages": [AIMessage(content=partial, id=stream_msg_id)],
                    }
                    last_yield_len = current_len

            report_content = "".join(chunks)
            break

        except (OSError, ConnectionError) as e:
            if attempt < MAX_RETRIES - 1:
                wait = RETRY_BACKOFF * (2 ** attempt)
                time.sleep(wait)
                continue
            error_msg = f"报告生成异常（重试{MAX_RETRIES}次后仍失败）：{str(e)}"
            yield {
                "report_content": None,
                "report_path": None,
                "final_response": error_msg,
                "messages": [AIMessage(content=error_msg, id=stream_msg_id)],
            }
            return
        except Exception as e:
            error_msg = f"报告生成异常：{str(e)}"
            yield {
                "report_content": None,
                "report_path": None,
                "final_response": error_msg,
                "messages": [AIMessage(content=error_msg, id=stream_msg_id)],
            }
            return

    if not report_content.strip():
        error_msg = "报告生成失败：LLM 返回内容为空"
        yield {
            "report_content": None,
            "report_path": None,
            "final_response": error_msg,
            "messages": [AIMessage(content=error_msg, id=stream_msg_id)],
        }
        return

    report_path, fmt_hint = save_report(
        content=report_content,
        target_asset=target_asset,
        fmt=report_format,
    )

    final_response = f"渗透测试报告已生成并保存至：{report_path}"
    if fmt_hint:
        final_response += f"\n⚠️ {fmt_hint}"

    yield {
        "report_content": report_content,
        "report_path": report_path,
        "final_response": final_response,
        "messages": [AIMessage(content=final_response, id=stream_msg_id)],
    }
