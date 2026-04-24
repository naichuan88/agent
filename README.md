# VOSS Prompt Adapter Agent

基于 LangChain 的“提示词适配层 Agent”脚手架，用于将渗透测试需求转换为：

1. 人类可读的《渗透测试方案书》（Markdown）
2. 机器可读的 `handoff` YAML

当前版本只实现提示词适配层与扩展接口桩，不包含渗透执行 SubAgent。

## 1. Agent 需要与适配的环境

- 操作系统：Windows（已按 PowerShell 场景适配）
- Python：>= 3.11（推荐 3.11.x）
- Shell：Windows PowerShell 5.1+（已提供 Profile 注入脚本）
- 包管理基线：`python -m pip`（避免 `python` 与 `pip` 指向不同解释器）
- 可选工具：`uv`（加速依赖安装，非必需）

## 2. 项目能力

- 可配置运行时（`config/app.yaml` + `config/app.<env>.yaml` + `.env`）
- 安全门禁（未授权/破坏性/隐私窃取拦截）
- 双产物解析与契约校验（Markdown + YAML）
- 向量库扩展接口（内存 Mock）
- Agent 通信扩展接口（内存 Mock）
- 会话状态持久化（内存 + JSONL）
- CLI：`voss`（默认进入 chat）与 `run voss`

## 3. 启动命令（简化后）

主命令：

- `voss`（默认启动交互式 chat）
- `voss run --request "已授权测试 ..."`（单次执行）
- `run voss`（等价 `voss`）
- `run voss run --request "..."`（等价 `voss run ...`）

兼容命令（过渡期）：

- `pentest-scope ...`（已标记 deprecated）

## 4. 本地安装与引导（Python + pip）

推荐方式（不依赖 uv）：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\voss.exe
```

一键引导脚本：

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\bootstrap.ps1
```

可选 uv 方式（非必需）：

```powershell
uv sync
uv run voss
```

## 5. 全局 `run voss` 支持

本项目同时提供两种方案：

1. `run` 控制台脚本（来自 `project.scripts`）
2. PowerShell Profile 函数包装（推荐）

安装 Profile 包装：

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\install_run_profile.ps1
```

该脚本会在需要时将 `CurrentUser` 执行策略调整为 `RemoteSigned`，避免 profile 加载被拦截。

安装后重开终端，执行：

```powershell
run voss
```

## 6. 本地环境导出

导出本机环境清单到固定文件（全量明文环境变量）：

```powershell
python .\scripts\export_local_env.py
```

输出文件：

- `D:/agent/本地环境.md`

## 7. 配置与模板

- 基础配置：`config/app.yaml`
- 环境覆盖：`config/app.dev.yaml`
- 配置修改模板：`config/change_request_template.md`
- 允许键路径：`config/change_request_template.yaml`

## 8. 测试

```powershell
python -m pytest
```
