# GongPei-AGENT

**工珮**（Gongpei）是基于LangGraph框架设计，专门面向中小型企业的半自动化渗透测试智能体AGENT

## 品牌寓意

"工珮"之名取自古代玉器文化：
- **工**：代表工匠精神，寓意精雕细琢的安全测试能力
- **珮**：古代玉佩，象征守护与诊断，如同"全科医生"般守护教育系统资产安全

工珮致力于成为中小型企业资产的"全科医生"，通过AI驱动的半自动化渗透测试，帮助管理人员巡检、诊断并给出修复建议。

## 功能特性

### Agent 核心功能
- **SimpleAgent**: 基于 LangGraph ReAct 模式的智能代理
- **流式输出**: 支持双层流式输出模式——节点级事件流（node_start/node_end/message/tool_call/tool_result）+ LLM逐token实时输出（token事件），消除响应等待时间
- **工具注册**: 支持文件操作工具（write_file_tool, read_file_tool）
- **短期记忆**: 使用 MemorySaver 实现对话历史记忆
- **多线程对话**: 支持通过 thread_id 维护独立的对话历史

### 工作流节点系统
- **Intent Router**: 意图路由节点，使用 LLM 判断用户意图并路由到对应工作流
- **Recon Planner**: 信息收集规划节点，根据目标资产特征生成信息收集计划
- **General React**: 通用对话节点，使用 ReAct 模式处理一般对话请求
- **Recon Aggregator**: 信息收集聚合节点，整合多源信息并格式化输出，包括漏洞去重、按严重程度排序
- **Threat Modeling**: 威胁建模节点，从攻击者视角进行攻击面分析，输出结构化威胁报告，包括目标性质判断、攻击面识别、潜在风险方向、后续验证建议，**集成CVE本地漏洞库查询**，自动识别框架/CMS并关联相关CVE漏洞信息（严重程度、测试方向、风险依据、预估影响）
- **Pentest ReAct**: 渗透测试节点，采用 ReAct 模式进行漏洞验证与利用，支持流式输出，使用唯一 thread_id 避免状态冲突
- **Report Generator**: 报告生成节点，基于 LLM 自动生成专业渗透测试报告，支持多种输出格式（Markdown/HTML/PDF/Word），包含详细的修复建议模块
- **意图分类**: 支持安全任务（security）、普通对话（general）、未知意图（unknown）三种分类
- **资产授权验证**: 支持精确域名、通配符域名、IP地址、CIDR范围的授权校验
- **安全边界**: 未授权资产自动拦截，确保渗透测试仅在授权范围内执行
- **子图嵌套**: security_workflow 作为子图嵌套在主工作流中，支持独立测试和扩展

### 工作流设计图

```
┌──────────────────────────────┐
│            START             │
└──────────────┬───────────────┘
               │
               ▼
┌──────────────────────────────┐
│        Intent Router         │
│  LLM判断用户是否为安全任务      │
│  是安全任务 → authorized=True   │
│  判断是否授权资产              │
└──────────────┬───────────────┘
               │
      ┌────────┴────────┐
      │                 │
      ▼                 ▼
┌───────────────┐   ┌─────────────────┐
│ General ReAct │   │ Security Workflow│
│ 普通Agent对话  │    └────────┬────────┘
└───────────────┘            │
                              ▼
                ┌───────────────────────────┐
                │     Default Recon         │
                │   默认基础侦察模块          │
                │                           │
                │ - DNS查询                  │
                │ - 端口扫描                │
                │ - CDN检测                 │
                │ - HTTP探测                │
                │ - 首页源码抓取             │
                │ - Nuclei漏洞扫描          │
                └──────────┬─────────────────┘
                           │
                           ▼
                ┌───────────────────────────┐
                │   Deep Recon Planner      │
                │   LLM分析是否需要深度扫描   │
                └──────────┬─────────────────┘
                           │
              ┌────────────┴────────────┐
              │                         │
              ▼                         ▼
    ┌───────────────────┐       ┌───────────────────┐
    │   Tool Dispatcher │       │   Recon Aggregator │
    │   深度扫描调度器    │       │   信息聚合器        │
    │                   │       │                   │
    │ - 子域名枚举       │       │ - 漏洞去重          │
    │ - 目录扫描         │       │ - 按严重程度排序    │
    │ - WHOIS查询       │       │ - 格式化输出        │
    │ - IP信息查询       │       └─────────┬─────────┘
    │ - SpiderFoot OSINT│                 │
    └─────────┬─────────┘                 │
              │                           │
              ▼                           │
    ┌───────────────────┐                 │
    │   Recon Aggregator │◀───────────────┘
    │   信息聚合器(复用)  │
    │                   │
    │ - 漏洞去重         │
    │ - 按严重程度排序    │
    │ - 格式化输出        │
    └──────────┬─────────┘
               │
               ▼
    ┌───────────────────────────┐
    │    Threat Modeling        │
    │      威胁建模分析         │
    │                           │
    │ - 目标性质判断            │
    │ - 攻击面分析              │
    │ - 潜在风险方向            │
    │ - 信息发现分类            │
    │ - 后续验证建议            │
    │ - 风险优先级排序          │
    └──────────┬─────────────────┘
               │
               ▼
    ┌───────────────────────────┐
    │    Pentest ReAct          │
    │     渗透测试节点           │
    │                           │
    │ - ReAct模式推理          │
    │ - 漏洞验证与利用          │
    │ - 唯一thread_id隔离       │
    └──────────┬─────────────────┘
               │
               ▼
    ┌───────────────────────────┐
    │   Report Generator        │
    │     报告生成节点           │
    │                           │
    │ - LLM驱动报告生成         │
    │ - 多格式输出支持          │
    │   • Markdown (.md)        │
    │   • HTML (.html)          │
    │   • PDF (.pdf)           │
    │   • Word (.docx)          │
    │ - 专业修复建议模块        │
    └──────────┬─────────────────┘
               │
               ▼
    ┌──────────────────────────────┐
    │             END              │
    └──────────────────────────────┘
```

*版本: V1.2.0*

### 本地资产支持

工珮支持对本地靶场（localhost/内网IP）进行渗透测试：
- 自动识别 `localhost`、`127.x.x.x` 等回环地址
- 支持内网私有IP地址段（`10.x.x.x`、`172.16.x.x`、`192.168.x.x`）
- 针对本地资产优化侦察策略，避免不必要的外部查询

### 长期记忆系统
- **FTS5全文搜索**: 基于SQLite FTS5虚拟表的全文搜索引擎，支持中文CJK分词，无需网络下载向量化模型
- **多路召回**: FTS5全文召回 + CJK短语召回（SQL LIKE） + 实体召回，按匹配短语数量分级打分（3+短语→1.0, 2短语→0.9, 1短语→0.75）
- **加权融合排序**: 重要性×0.5 + 全文匹配×0.3 + 时间衰减×0.2，以重要性为主信号确保个人信息优先召回
- **重要性评分**: 基于关键词规则自动评估记忆重要性（1-10分），个人信息（我叫/名字/邮箱等）→高分，疑问句→1分
- **智能保留策略**: 根据重要性自动设置过期时间（永久/90天/30天）
- **去重合并**: 基于FTS5召回候选 + bigram Jaccard验证，相似度>0.8时自动合并更新
- **审计日志**: 记录所有记忆更新操作，便于追溯
- **上下文限制**: 默认1000 token上限，自动截断超长记忆
- **中央记忆库**: SQLite数据库作为所有LLM模型共享的中央记忆，支持跨场景记忆调用
- **数据库路径**: 默认存储在 `data/memory.db`，可通过环境变量 `MEMORY_DB_PATH` 自定义路径
- **Agent初始化时自动重评分**: 启动时对所有已有记忆重新评分，修复历史数据的重要性分数

### CLI 交互入口
- **命令行界面**: 提供交互式命令行界面，支持多轮对话
- **环境检查**: 启动时自动检查必要的环境变量
- **异常处理**: 完善的异常处理机制，避免程序崩溃
- **友好提示**: 显示欢迎信息和退出提示

### 内置渗透测试工具

#### Go 编译工具（独立可执行文件）

| 工具 | 用途 | 路径 |
|------|------|------|
| subfinder | 被动子域名枚举（30+ 数据源） | `app/tools/bin/subfinder.exe` |
| httpx-tool | HTTP 探测/指纹识别 | `app/tools/bin/httpx-tool.exe` |
| nuclei | 基于模板的漏洞扫描 | `app/tools/bin/nuclei.exe` |
| cdncheck | CDN/云服务/WAF 检测 | `app/tools/bin/cdncheck.exe` |
| naabu | 高速端口扫描 | `app/tools/bin/naabu.exe` |

#### Python 库依赖

| 库 | 用途 |
|----|------|
| dnspython | DNS 查询，支持所有记录类型 |
| shodan | Shodan 搜索引擎客户端 |

#### Python 封装工具

| 工具 | 用途 | 路径 |
|------|------|------|
| whois_tool | WHOIS 多源查询（爱站网/RDAP/Socket） | `app/tools/whois_tool.py` |
| web_fetcher | 网页源码抓取（基于 curl） | `app/tools/web_fetcher.py` |
| tool_paths | 工具路径统一解析 | `app/tools/tool_paths.py` |

#### 源码工具

| 工具 | 用途 | 路径 |
|------|------|------|
| dirsearch | Web 目录/文件扫描 | `app/tools/dirsearch/` |
| SpiderFoot | OSINT 自动化框架 | `app/tools/spiderfoot-src/` |

### 文件操作工具
- **write_file**: 写入内容到指定文件，支持异常处理
- **read_file**: 读取指定文件内容，支持异常处理

### 命令行执行工具
- **bash_tool**: 命令行执行工具，允许AGENT调用系统命令执行任务
- **危险命令识别**: 自动识别危险命令（如 `rm`、`del`、`format` 等）
- **授权机制**: 执行危险命令前强制要求用户确认，保障操作安全
- **可视化反馈**: 工具调用过程以绿色高亮显示，提供清晰的执行状态反馈

#### 使用示例

**普通命令执行**
```
用户: 请执行 ls 命令查看当前目录
AGENT: [调用工具]: bash - 执行命令: ls
结果: 显示当前目录文件列表
```

**危险命令授权**
```
用户: 请删除 test.txt 文件
AGENT: [调用工具]: bash - 执行命令: rm test.txt
⚠️  检测到危险命令: rm
是否允许执行？(y/n): y
结果: 文件已删除
```

**用户拒绝授权**
```
用户: 请删除 test.txt 文件
AGENT: [调用工具]: bash - 执行命令: rm test.txt
⚠️  检测到危险命令: rm
是否允许执行？(y/n): n
结果: 命令已取消，请提供合适的命令或自行操作
```

## 安装

### 方式一：一键安装（推荐）

在 Windows PowerShell 中运行：

```powershell
.\setup.ps1
```

脚本会自动：
- 安装 Python 依赖（`pip install -r requirements.txt`）
- 编译安装 Go 工具（subfinder、httpx、nuclei、cdncheck、naabu）
- 克隆 SpiderFoot 源码
- 验证所有工具可用性

### 方式二：手动安装

1. 安装 Python 依赖：
```bash
pip install -r requirements.txt
```

2. 安装 Go 工具（可选，已包含在 `app/tools/bin/`）：
```bash
go install -v github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest
go install -v github.com/projectdiscovery/httpx/cmd/httpx@latest
go install -v github.com/projectdiscovery/nuclei/v3/cmd/nuclei@latest
go install -v github.com/projectdiscovery/cdncheck/cmd/cdncheck@latest
go install -v github.com/projectdiscovery/naabu/v2/cmd/naabu@latest
```

3. 克隆 SpiderFoot 源码（可选，已包含在 `app/tools/spiderfoot-src/`）：
```bash
git clone https://github.com/smicallef/spiderfoot.git app/tools/spiderfoot-src
```

### 环境要求

- Python 3.11+
- Git
- Go 1.21+（如需重新编译 Go 工具）

## 配置

### 环境变量配置

1. 复制环境变量示例文件：
```bash
cp .env.example .env
```

2. 编辑 `.env` 文件，配置你的大模型 API：

```env
# API Key（必填）
OPENAI_API_KEY=your-api-key-here

# API Base URL（可选，用于国内大模型）
# 示例：
# 智谱AI: https://open.bigmodel.cn/api/paas/v4/
# 通义千问: https://dashscope.aliyuncs.com/compatible-mode/v1
# DeepSeek: https://api.deepseek.com/v1
OPENAI_API_BASE=https://api.openai.com/v1

# 模型名称（可选，默认使用 gpt-3.5-turbo）
# 示例：
# 智谱AI: glm-4
# 通义千问: qwen-turbo
# DeepSeek: deepseek-chat
OPENAI_MODEL=gpt-3.5-turbo

# LangGraph 递归限制（可选，默认 100）
# 控制 Agent 最大推理步数，复杂任务可能需要更大值
RECURSION_LIMIT=100

# 渗透测试递归限制（可选，默认 100，最大 150）
# 控制渗透测试 ReAct 节点的最大推理步数
PENTEST_RECURSION_LIMIT=100
```

### 国内大模型配置示例

#### 智谱AI (GLM-4)
```env
OPENAI_API_KEY=your-zhipu-api-key
OPENAI_API_BASE=https://open.bigmodel.cn/api/paas/v4/
OPENAI_MODEL=glm-4
```

#### 通义千问 (Qwen)
```env
OPENAI_API_KEY=your-qwen-api-key
OPENAI_API_BASE=https://dashscope.aliyuncs.com/compatible-mode/v1
OPENAI_MODEL=qwen-turbo
```

#### DeepSeek
```env
OPENAI_API_KEY=your-deepseek-api-key
OPENAI_API_BASE=https://api.deepseek.com/v1
OPENAI_MODEL=deepseek-chat
```

## 测试

```bash
# 运行全部测试
pytest

# 运行单个测试文件
pytest tests/test_file_tools.py -v
```

## 项目结构

```
GongPei-AGENT/
├── main.py                 # 交互入口（CLI）
├── requirements.txt        # 项目依赖声明
├── app/                    # 核心模块
│   ├── __init__.py         # 模块初始化文件
│   ├── agent.py            # Agent 核心模块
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
│   │   ├── intent_router.py # 意图路由节点（含Prompt模板）
│   │   ├── recon_planner.py # 信息收集规划节点（含Prompt模板）
│   │   ├── general_react.py # 通用对话节点（ReAct模式）
│   │   ├── threat_modeling.py # 威胁建模节点（攻击面分析）
│   │   ├── pentest_react.py   # 渗透测试 ReAct 节点（支持流式输出）
│   │   ├── report_generator.py # 报告生成节点（LLM驱动，多格式输出）
│   │   ├── graph_builder.py   # 图构建器（组装工作流）
│   │   ├── workflow.py        # 工作流入口
│   │   ├── auth.py            # 资产授权验证模块
│   │   └── recon_nodes/    # 信息收集节点目录
│   │       ├── __init__.py
│   │       ├── directory_scan.py   # 目录扫描节点
│   │       ├── subdomain_enum.py   # 子域名枚举节点
│   │       ├── whois_lookup.py     # WHOIS查询节点
│   │       ├── ip_info.py          # IP信息查询节点
│   │       ├── port_scan.py        # 端口扫描节点
│   │       ├── default_recon.py    # 默认基础侦察节点
│   │       ├── tool_dispatcher.py  # 深度扫描工具调度节点
│   │       └── recon_aggregator.py # 信息收集聚合节点
│   └── tools/              # 工具函数模块
│       ├── __init__.py     # 工具模块初始化文件
│       ├── tool_paths.py   # 工具路径解析模块
│       ├── whois_tool.py   # WHOIS 多源查询工具
│       ├── web_fetcher.py  # 网页源码抓取工具
│       ├── file_tools.py   # 文件操作工具
│       ├── bash_tools.py   # 命令行执行工具
│       ├── dns_tool.py     # DNS查询工具（dnspython封装）
│       ├── shodan_tool.py  # Shodan搜索引擎工具
│       ├── spiderfoot_wrapper.py # SpiderFoot OSINT框架封装
│       ├── subfinder_wrapper.py # 子域名枚举工具封装
│       ├── httpx_wrapper.py     # HTTP探测工具封装
│       ├── naabu_wrapper.py     # 端口扫描工具封装
│       ├── cdncheck_wrapper.py  # CDN检测工具封装
│       ├── nuclei_wrapper.py    # 漏洞扫描工具封装
│       ├── tool_logger.py  # 工具调用日志记录模块
│       ├── report_format.py # 报告格式转换工具（MD/HTML/PDF/Word）
│       ├── bin/            # Go 工具可执行文件
│       │   ├── subfinder.exe    # 被动子域名枚举
│       │   ├── httpx-tool.exe   # HTTP 探测工具
│       │   ├── nuclei.exe       # 漏洞扫描器
│       │   ├── cdncheck.exe     # CDN/云/WAF 检测
│       │   └── naabu.exe       # 高速端口扫描
│       ├── dirsearch/       # Web 目录扫描工具
│       └── spiderfoot-src/  # OSINT 自动化框架
├── config/                 # 配置管理模块
└── tests/                  # 单元测试
    ├── __init__.py         # 测试模块初始化文件
    ├── test_agent.py       # Agent 核心功能测试
    ├── test_agent_stream.py    # Agent 流式输出测试
    ├── test_agent_memory.py    # Agent 记忆集成测试
    ├── test_file_tools.py # 文件操作工具测试
    ├── test_main.py        # CLI交互入口测试
    ├── test_scoring.py     # 重要性评分测试
    ├── test_episodic_memory.py # 情景记忆测试
    ├── test_retrieval.py   # 多路召回测试
    ├── test_auto_manager.py    # 自动记忆管理器测试
    ├── test_memory_manager.py # 记忆管理器测试
    ├── test_state.py       # 工作流状态测试
    ├── test_intent_router.py   # 意图路由节点测试
    ├── test_recon_planner.py   # 信息收集规划节点测试
    ├── test_general_react.py   # 通用对话节点测试
    ├── test_threat_modeling.py # 威胁建模节点测试
    ├── test_default_recon.py   # 默认基础侦察节点测试
    ├── test_tool_dispatcher.py # 深度扫描工具调度节点测试
    ├── test_recon_aggregator.py # 信息收集聚合节点测试
    ├── test_workflow.py    # 工作流构建测试
    ├── test_auth.py        # 资产授权验证测试
    ├── test_pentest_react.py   # 渗透测试节点测试
    ├── test_report_generator.py # 报告生成节点测试
    └── test_report_format.py  # 报告格式转换测试
```

## 技术栈

- Python 3.11+
- LangGraph
- SQLite (内置，无需额外依赖)
- dnspython (DNS 查询)
- shodan (Shodan 客户端)
- whois (WHOIS 查询)
- ipinfo (IP 信息)
- pytest

## 安全红线

所有测试仅在授权资产范围内执行，严禁扫描、探测任何未授权资产
