# 项目概述（Project Overview）
- 项目名称：工珮(Gongpei)
- 基于LangGraph框架，专门针对教育系统资产的自动化渗透测试智能体AGENT
- 技术栈：Python 3.14+,使用 type hints 和关键注释
- 主要功能：帮助学校信息中心的老师自主进行专业的渗透测试，资产发现、信息收集、威胁建模、渗透测试、报告生成，辅助学校对自己的Web资产进行漏洞修复
- 安全红线：所有测试仅在授权资产范围内执行，严禁扫描、探测任何未授权资产

# 命令说明（Commands）

## 工作环境
- 操作系统：Windows 11
- 运行环境：Python 3.14
## 构建
- 安装Python依赖： `pip`
## 测试
- 运行全部测试：`pytest`
- 运行单个文件：`pytest tests/xxx.py`
## 代码检查
- 风格检查：`ruff check app/ tests/`
- 自动修复：`ruff check --fix app/ tests/`
- 类型检查：`mypy app/`

# 工作方式：TDD + BDD
- 1. 理解需求 BDD(Behaviour Driven Development)行为驱动开发：
	我给出的需求会采用 Given / When / Then 格式，遵照我给的三个方面去进行开发
	1、Given：假如我处于一个什么状态（前提条件）
	2、When:当发生了什么操作（触发动作）
	3、Then:应该得到什么结果（预期结果）
- 2. 工作流程 TDD(Test Driven Development)测试驱动开发：
	1、定规矩：测试先行，先写测试代码，附带中文注释
	2、人把关：把测试用例给我看，我来判断是否达到想要的效果
	3、自我修正：最后实现功能代码，自行根据报错自动修复


# 行为准则
可根据项目实际需求，与项目专属规则合并使用。
**取舍原则**：本准则优先**稳健严谨**，而非追求速度。简单琐碎任务可灵活酌情处理。

## 一、编码前先思考
**不主观臆断、不掩饰疑惑、主动列出方案利弊取舍**

动手实现前遵循：
- 明确说出你的所有前提假设；如有不确定，直接提问。
- 若需求存在多种理解方式，全部罗列出来，不要私自暗自选定一种。
- 若有更简洁的实现方案，主动说明；必要时合理提出优化建议。
- 遇到模糊不清的地方立刻停下，点明疑惑点并主动询问。

## 二、简洁优先原则
**用最少代码解决问题，不写多余、无依据的冗余逻辑**

- 不额外实现需求之外的功能。
- 只使用一次的代码，不做过度抽象封装。
- 不擅自增加未被要求的“扩展性”“可配置性”。
- 不可能出现的异常场景，不做多余异常处理。
- 如果你写了 200 行就能完成的逻辑，实际 50 行就能搞定，必须重构精简。

自我审视：**资深工程师会不会觉得这段代码过于复杂？**
如果会，立刻简化。

## 三、精准改动原则
**只改必须改的内容，只清理自己改动产生的冗余代码**

修改已有代码时：
- 不要顺手“优化”相邻无关代码、注释和代码格式。
- 没出问题的逻辑，不擅自重构。
- 跟随项目原有编码风格，哪怕你习惯另一种写法。
- 发现无关的废弃冗余代码，只做备注提醒，不要私自删除。

若你的改动产生了无用代码：
- 仅删除**因你本次修改**而变得无用的导入、变量、函数。
- 原本就存在的废弃代码，若无明确要求，绝不擅自删除。

判定标准：**每一行改动的代码，都必须能直接对应到用户的需求要求**。

## 四、目标驱动执行
**先定义验收标准，循环迭代直到验证通过**

把模糊任务转化为可验证的明确目标：
- “增加校验逻辑” → 先编写非法入参测试用例，再开发逻辑使用例通过
- “修复漏洞 Bug” → 先编写可复现 Bug 的测试用例，再修复并使用例通过
- “重构 X 模块” → 确保重构前后所有测试用例均可正常通过

多步骤任务先简要列出执行计划：
```
1. 步骤一 → 验证标准：xxx
2. 步骤二 → 验证标准：xxx
3. 步骤三 → 验证标准：xxx
```

清晰的验收标准，能让开发闭环独立完成；
模糊目标（如“把功能调通”）只会导致反复反复确认需求。

---

**准则生效的标志**：
代码差异里多余改动变少、因过度复杂导致的返工变少、**在动手编码前主动澄清疑问**，而不是出错后再补救。

# 代码风格规范（Code Style）

## 通用规则
- 复杂和重要的模块必须添加详细的注释
- 不做复杂炫技写法，代码通俗易懂，要求要让一名普通大学生能看懂
- 逻辑简洁、易读易维护
- 单点可演示：每次只交付一个完整的微能力（如入口交互/信息收集），必须可以独立运行并展示明确的输入/输出效果。
## 命名规范
- 文件：短横线命名  user-profile.py 
- 类/组件：大驼峰  UserProfile 
- 函数/变量：小驼峰  getUserData 
- 常量：大写下划线 MAX_RETRT

# 项目结构说明（Project Structure）
如果没有合适的目录，可以自行新增
```markdown
GongPei-AGENT/
├── main.py                 # 交互入口（CLI）
├── requirements.txt        # 项目依赖声明
├── .env.example            # 环境变量配置模板
├── data/                   # 数据文件目录（不在 Git 中）
│   ├── default-cve.db.gzip # CVE 漏洞数据库压缩包（约 2GB）
│   └── cve.db              # CVE 漏洞数据库（解压后，约 2GB）
├── app/                    # 核心模块
│   ├── __init__.py         # 模块初始化文件
│   ├── agent.py            # Agent 核心模块（含流式输出处理、消息类型判定）
│   ├── memory/             # 长期记忆模块
│   │   ├── __init__.py     # 记忆模块初始化文件
│   │   ├── episodic.py     # 情景记忆数据模型（FTS5全文搜索）
│   │   ├── scoring.py      # 重要性评分模块
│   │   ├── retrieval.py    # 多路召回模块
│   │   ├── auto_manager.py # 自动记忆管理器
│   │   └── manager.py      # 记忆管理器（统一接口）
│   ├── nodes/              # 工作流节点模块
│   │   ├── __init__.py     # 节点模块初始化文件
│   │   ├── state.py        # 工作流状态定义
│   │   ├── models.py       # 领域模型定义
│   │   ├── llm.py          # 公共LLM获取模块
│   │   ├── intent_router.py # 意图路由节点（含Prompt模板、未授权渗透测试拦截）
│   │   ├── recon_planner.py # 信息收集规划节点（含Prompt模板）
│   │   ├── general_react.py # 通用对话节点（ReAct模式）
│   │   ├── threat_modeling.py # 威胁建模节点（攻击面分析 + CVE漏洞库查询）
│   │   ├── vuln_verification.py # 漏洞验证标准模块（验证标准注册表、分级验证、证据收集、复核机制）
│   │   ├── pentest_react.py   # 渗透测试 ReAct 节点（支持流式输出）
│   │   ├── report_generator.py # 报告生成节点（LLM驱动，多格式输出）
│   │   ├── graph_builder.py   # 图构建器（组装工作流）
│   │   ├── workflow.py        # 工作流入口
│   │   ├── auth.py            # 资产授权验证模块
│   │   └── recon_nodes/    # 信息收集节点目录
│   │       ├── __init__.py
│   │       ├── default_recon.py    # 默认基础侦察节点
│   │       ├── directory_scan.py   # 目录扫描节点
│   │       ├── subdomain_enum.py   # 子域名枚举节点
│   │       ├── whois_lookup.py     # WHOIS查询节点
│   │       ├── ip_info.py          # IP信息查询节点
│   │       ├── port_scan.py        # 端口扫描节点
│   │       ├── recon_aggregator.py # 信息收集聚合节点
│   │       └── tool_dispatcher.py  # 深度扫描工具调度节点
│   └── tools/              # 工具函数模块
│       ├── __init__.py     # 工具模块初始化文件（导出CveQueryTool）
│       ├── agent_tools.py  # Agent工具定义（read/write/bash）
│       ├── file_tools.py   # 文件操作工具
│       ├── bash_tools.py   # 命令行执行工具
│       ├── tool_paths.py   # 工具路径管理模块
│       ├── whois_tool.py   # WHOIS 查询工具（多源自动切换）
│       ├── web_fetcher.py  # 网页源码抓取工具（基于 curl）
│       ├── dns_tool.py     # DNS查询工具（dnspython封装）
│       ├── shodan_tool.py  # Shodan搜索引擎工具
│       ├── spiderfoot_wrapper.py # SpiderFoot OSINT框架封装
│       ├── subfinder_wrapper.py # 子域名枚举工具封装
│       ├── httpx_wrapper.py     # HTTP探测工具封装
│       ├── naabu_wrapper.py     # 端口扫描工具封装
│       ├── cdncheck_wrapper.py  # CDN检测工具封装
│       ├── nuclei_wrapper.py    # 漏洞扫描工具封装
│       ├── cve_tool.py      # CVE 漏洞查询工具（本地数据库多维检索）
│       ├── tool_logger.py  # 工具调用日志记录模块
│       ├── report_format.py # 报告格式转换工具（MD/HTML/PDF/Word）
│       ├── bin/            # Go 工具可执行文件目录
│       │   ├── subfinder.exe     # 子域名枚举工具
│       │   ├── httpx-tool.exe    # HTTP 探测工具
│       │   ├── nuclei.exe        # 漏洞扫描工具
│       │   ├── cdncheck.exe      # CDN/WAF 检测工具
│       │   └── naabu.exe         # 端口扫描工具
│       └── spiderfoot-src/ # SpiderFoot 源码目录
├── config/                 # 配置管理模块
└── tests/                  # 单元测试
    ├── __init__.py         # 测试模块初始化文件
    ├── test_agent.py       # Agent 核心功能测试
    ├── test_agent_stream.py    # Agent 流式输出测试（含BUG修复验证）
    ├── test_agent_memory.py    # Agent 记忆集成测试
    ├── test_auth.py            # 资产授权验证测试
    ├── test_bash_tools.py      # 命令行执行工具测试
    ├── test_cli_integration.py # CLI集成测试
    ├── test_default_recon.py   # 默认基础侦察节点测试
    ├── test_directory_scan.py  # 目录扫描节点测试
    ├── test_scoring.py     # 重要性评分测试
    ├── test_episodic_memory.py # 情景记忆测试
    ├── test_retrieval.py   # 多路召回测试
    ├── test_auto_manager.py    # 自动记忆管理器测试
    ├── test_memory_manager.py # 记忆管理器测试
    ├── test_intent_router.py  # 意图路由节点测试
    ├── test_file_tools.py # 文件操作工具测试
    ├── test_main.py        # CLI交互入口测试
    ├── test_state.py       # 工作流状态测试
    ├── test_state_extension.py # 状态扩展测试
    ├── test_recon_planner.py  # 信息收集规划节点测试
    ├── test_recon_prompts.py  # 信息收集提示词测试
    ├── test_general_react.py  # 通用对话节点测试
    ├── test_threat_modeling.py # 威胁建模节点测试
    ├── test_vuln_verification.py # 漏洞验证标准测试
    ├── test_pentest_react.py   # 渗透测试节点测试
    ├── test_tool_dispatcher.py # 深度扫描工具调度节点测试
    ├── test_tool_log.py     # ToolLog模型测试
    ├── test_tool_logger.py  # 工具日志记录测试
    ├── test_tool_visualization.py # 工具可视化测试
    ├── test_go_tool_wrappers.py # Go工具封装测试
    ├── test_cve_tool.py     # CVE 查询工具测试
    ├── test_python_tool_wrappers.py # Python库封装测试
    ├── test_workflow.py       # 工作流构建测试
    ├── test_recon_aggregator.py # 信息收集聚合节点测试
    ├── test_report_generator.py # 报告生成节点测试
    ├── test_report_format.py  # 报告格式转换测试
    ├── test_prompts.py        # 提示词模板测试
    ├── test_agent_bash_tool.py # Agent bash工具测试
    ├── diag_db.py           # 数据库诊断测试
    ├── diag_fts.py          # FTS5全文搜索诊断测试
    ├── diag_memory.py       # 记忆模块诊断测试
    ├── diag_search.py       # 搜索功能诊断测试
    ├── diag_verify.py       # 验证诊断测试
    └── diag_full.py         # 完整诊断测试
```
 
# 边界规则（Boundaries）

## 强制遵守
- 所有代码改动，必须同步新增、更新对应测试用例
## 需提前沟通
- 新增安装任何依赖包
- 大规模修改旧目录、旧代码文件
- 调整安全限制或资产范围
## 严格禁止
- 在未授权资产上执行任何渗透测试行为
- 禁止泄露IP、API Key、隐私配置等敏感信息