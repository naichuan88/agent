# VOSS / Hader

VOSS 是多 Agent 脚手架项目，当前可用主 Agent1：`hader`。

- `hader`：提示词适配层 Agent（渗透测试需求分析与方案交接）
- `agent2`：预留
- `agent3`：预留

## 目录结构

- 仓库根目录：`D:/agent/voss`
- 工程目录：`D:/agent/voss/hader`
- 代码包：`src/voss`

## 全局命令安装（一次）

在 `D:/agent/voss/hader` 执行：

```powershell
python -m pip install -e ".[dev]"
```

安装后可在任意目录直接执行 `voss`。

验证：

```powershell
voss --help
voss hader --help
```

## CLI 命令

```powershell
voss                           # 默认进入 hader chat
voss hader chat
voss hader run --request "已授权测试 student.example.edu.cn，黑盒评估"

voss agent2 status             # 预留状态
voss agent3 status             # 预留状态

voss ext init
voss ext paths
voss ext list --type all
voss ext add --type skill --name local --path skills
voss ext add --type mcp --name local-mcp --command mcp-server.exe
voss ext add --type mco --name mco-demo --url https://example.com
voss ext validate
voss ext test --type mcp --name local-mcp
voss ext test --type mco --name mco-demo
voss ext remove --type skill --name local
```

## 路径策略（不依赖 cwd）

VOSS 内部路径解析优先级：

1. CLI 显式参数
2. 环境变量
3. 默认路径

默认关键路径：

- `VOSS_HOME`：`C:/Users/woker/.voss`
- 全局技能路径：`C:/Users/woker/.voss/skills`
- 插件技能缓存：`C:/Users/woker/.voss/plugins/cache/**/skills`
- 项目相对技能路径：`./skills`（相对 `D:/agent/voss/hader`）

说明：已按要求完全切换到 `.voss`，不回退 `.codex`。

## 配置文件

- 主配置：`config/app.yaml`
- 环境覆盖：`config/app.dev.yaml`
- 扩展配置：`config/extensions.yaml`
- 配置修改模板：`config/change_request_template.md`

## 测试

```powershell
python -m pytest -q
```

## 本机环境导出

```powershell
python .\scripts\export_local_env.py
```

输出文件固定为：`D:/agent/本地环境.md`
