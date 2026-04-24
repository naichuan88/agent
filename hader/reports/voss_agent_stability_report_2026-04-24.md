# VOSS Agent 稳定性测试与异常修复报告

- 报告日期：2026-04-24
- 目标项目：`D:/agent/agent`
- 目标版本：`main`（含本次修复代码）

## 1. 测试目标

验证 VOSS Agent 在本地环境下是否可稳定运行，并针对已发现异常完成根因分析与修复：

1. `.env` 已配置 API key，但运行时仍报缺失并错误降级到 Mock。
2. Windows（GBK 终端）下 CLI 输出触发 `UnicodeEncodeError`，导致非 0 退出。

## 2. 测试矩阵

| 类别 | 用例 | 结果 |
|---|---|---|
| 自动化 | `python -m pytest -q` | 15/15 通过 |
| CLI 冒烟 | `voss`（默认 chat） | 通过（退出码 0） |
| CLI 冒烟 | `run voss` | 通过（退出码 0） |
| CLI 冒烟 | `voss run --request "..." --env-file .env` | 通过（退出码 0） |
| 真实 LLM 路径 | DeepSeek 配置 + `.env` key | 通过，不再触发 Missing API key 降级 |

## 3. 异常复现与错误代码（修复前）

### 3.1 异常 A：`.env` key 不生效

#### 现象
CLI 输出出现如下告警，实际走了 Mock：

```text
LLM unavailable, fallback to MockLLMClient: Missing API key in environment variable: DEEPSEEK_API_KEY
```

#### 根因
- 配置加载阶段虽然能从 `.env` 读到 `DEEPSEEK_API_KEY`，但仅用于切换 `api_key_env` 字段，**没有把 key 实值传到 LLM 客户端**。
- LLM 客户端仅调用 `os.getenv(api_key_env)` 取值，导致“配置里有 key、进程环境没 key”时误判缺失。

### 3.2 异常 B：Windows 控制台编码崩溃

#### 现象
真实 LLM 输出含特殊 Unicode 字符时，Rich 在 GBK 控制台写出崩溃：

```text
UnicodeEncodeError: 'gbk' codec can't encode character '\u2011' in position 11: illegal multibyte sequence
```

#### 关键堆栈（修复前）

```text
File ".../cli.py", line 70, in _print_result
  console.print(Panel(markdown_report, title="渗透测试方案书", expand=False))
...
File ".../rich/_win32_console.py", line 402, in write_text
  self.write(text)
UnicodeEncodeError: 'gbk' codec can't encode character '\u2011' ...
```

## 4. 修复方案与代码变更

### 4.1 修复 A：API key 传递链路

- 在配置模型中增加可选字段 `llm.api_key`（运行时用，不要求写入配置文件）。
- 在环境覆盖阶段把 `.env` 中的 `DEEPSEEK_API_KEY/OPENAI_API_KEY` 注入 `llm.api_key`。
- 在 LLM 客户端构造中使用“显式 key 优先、环境变量兜底”策略。

变更文件：
- `src/pentest_scoping_agent/settings.py`
- `src/pentest_scoping_agent/runtime.py`
- `src/pentest_scoping_agent/llm/openai_compatible.py`

### 4.2 修复 B：终端安全渲染

- CLI 增加编码安全函数：
  - `_safe_text_for_encoding(...)`
  - `_safe_text_for_terminal(...)`
- `_print_result(...)` 对 markdown/yaml/warnings 统一先做编码降级（`errors='replace'`）。
- 若 Rich 仍抛 `UnicodeEncodeError`，降级为纯文本 `print`，避免命令失败。

变更文件：
- `src/pentest_scoping_agent/cli.py`

### 4.3 可读性增强（中文注释）

已在关键非直观逻辑增加中文注释：
- 配置合并与优先级说明
- LLM 密钥解析优先级
- CLI 默认行为（无子命令进入 chat）
- 终端安全渲染与兜底路径
- fallback 与契约校验边界

变更文件：
- `src/pentest_scoping_agent/settings.py`
- `src/pentest_scoping_agent/llm/openai_compatible.py`
- `src/pentest_scoping_agent/agent.py`
- `src/pentest_scoping_agent/artifacts.py`
- `src/pentest_scoping_agent/cli.py`

## 5. 修复后验证结果

1. 自动化回归：`python -m pytest -q`  
   - 结果：`15 passed`
   - 新增覆盖：
     - `.env` key 可被 LLM 客户端直接使用
     - 编码安全函数可处理 `\u2011`（GBK 编码可写出）

2. CLI 冒烟：
   - `voss`：正常进入 chat，`/exit` 正常退出（码 0）
   - `run voss`：同上（码 0）
   - `voss run --request ... --env-file .env`：真实调用可返回结果（码 0）

3. 异常关闭确认：
   - 不再出现 `Missing API key in environment variable: DEEPSEEK_API_KEY`
   - 不再出现 `UnicodeEncodeError: 'gbk' codec can't encode character ...`

## 6. 残余风险与后续建议

### 6.1 残余风险（本轮未改）
- 模型输出可能不严格满足“双产物固定格式”，当前策略为解析失败后回退模板并告警，不会中断流程。

### 6.2 建议
1. 增加“澄清问答模式”检测：当模型返回澄清问题时，不应直接回退模板，可进入交互轮次。
2. 增加 CLI 输出长度阈值与分页，改善超长报告在 Windows 终端的可读性。
3. 将真实 LLM 冒烟加入可选集成测试（通过环境变量开关启用），防止线上配置回归。

## 7. 结论

本轮关键稳定性问题已修复并验证通过。VOSS Agent 在当前本地环境下可稳定完成：

- `voss`
- `run voss`
- `voss run --request "..."`

且不会因 `.env` key 传递缺失或 Windows GBK 编码冲突导致非预期降级/崩溃。
