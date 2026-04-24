from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Iterable

import tomllib

REPO_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_PATH = Path(r"D:/agent/本地环境.md")


def run_command(cmd: list[str]) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except OSError as exc:
        return 1, str(exc)
    output = (proc.stdout or "").strip()
    err = (proc.stderr or "").strip()
    if not output and err:
        output = err
    return proc.returncode, output


def first_success(candidates: Iterable[list[str]]) -> str:
    for cmd in candidates:
        rc, out = run_command(cmd)
        if rc == 0 and out:
            return out.splitlines()[0]
    return "N/A"


def where_entries(command: str) -> list[str]:
    rc, out = run_command(["where", command])
    if rc != 0 or not out:
        return []
    return [line.strip() for line in out.splitlines() if line.strip()]


def powershell_version() -> str:
    rc, out = run_command(
        [
            "powershell",
            "-NoProfile",
            "-Command",
            "$PSVersionTable.PSVersion.ToString()",
        ]
    )
    if rc == 0 and out:
        return out
    return "N/A"


def powershell_policies() -> list[str]:
    rc, out = run_command(
        [
            "powershell",
            "-NoProfile",
            "-Command",
            "Get-ExecutionPolicy -List | Format-Table -HideTableHeaders | Out-String",
        ]
    )
    if rc != 0 or not out:
        return ["N/A"]
    return [line.strip() for line in out.splitlines() if line.strip()]


def load_project_scripts() -> dict[str, str]:
    pyproject = REPO_ROOT / "pyproject.toml"
    if not pyproject.exists():
        return {}
    data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    return data.get("project", {}).get("scripts", {})


def collect_tool_versions() -> dict[str, str]:
    return {
        "python": first_success([["python", "--version"]]),
        "pip": first_success(
            [[sys.executable, "-m", "pip", "--version"], ["pip", "--version"]]
        ),
        "git": first_success([["git", "--version"]]),
        "node": first_success([["node", "--version"]]),
        "npm": first_success([["npm", "--version"], ["npm", "-v"]]),
        "java": first_success([["java", "-version"]]),
        "dotnet": first_success([["dotnet", "--version"]]),
        "choco": first_success([["choco", "--version"]]),
        "wsl": first_success([["wsl", "--version"]]),
        "uv": first_success([["uv", "--version"]]),
    }


def collect_pip_freeze() -> list[str]:
    rc, out = run_command([sys.executable, "-m", "pip", "list", "--format=freeze"])
    if rc != 0 or not out:
        return ["N/A"]
    return out.splitlines()


def markdown_list(items: list[str], default: str = "- N/A") -> str:
    if not items:
        return default
    return "\n".join(f"- {item}" for item in items)


def render() -> str:
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    tools = collect_tool_versions()
    policies = powershell_policies()
    scripts = load_project_scripts()
    path_entries = os.environ.get("PATH", "").split(os.pathsep)
    env_items = sorted(os.environ.items(), key=lambda kv: kv[0].lower())
    pip_freeze = collect_pip_freeze()

    sections: list[str] = []
    sections.append("# 本地环境\n")
    sections.append(f"- 生成时间: {now}")
    sections.append(f"- 主机名: {platform.node() or 'N/A'}")
    sections.append(f"- 平台: {platform.platform()}")
    sections.append(f"- 系统: {platform.system()} {platform.release()} ({platform.version()})")
    sections.append(f"- 架构: {platform.machine()}")
    sections.append(f"- PowerShell 版本: {powershell_version()}\n")

    sections.append("## PowerShell 执行策略")
    sections.append(markdown_list(policies))
    sections.append("")

    sections.append("## 项目与 CLI 入口")
    sections.append(f"- 项目目录: {REPO_ROOT}")
    sections.append(f"- Python 可执行文件: {sys.executable}")
    sections.append("- 当前 project.scripts:")
    if scripts:
        sections.append("\n".join(f"  - `{k}` -> `{v}`" for k, v in scripts.items()))
    else:
        sections.append("  - N/A")
    sections.append("")

    sections.append("## 命令路径解析")
    for name in ("python", "pip", "voss", "run", "pentest-scope"):
        entries = where_entries(name)
        sections.append(f"### {name}")
        sections.append(markdown_list(entries))
    sections.append("")

    sections.append("## 关键工具版本")
    for tool, version in tools.items():
        sections.append(f"- {tool}: {version}")
    sections.append("")

    sections.append("## PATH 列表")
    sections.append(markdown_list([p for p in path_entries if p.strip()]))
    sections.append("")

    sections.append("## 全量环境变量（明文）")
    sections.append("> 注意：以下内容包含敏感信息明文。")
    for key, value in env_items:
        sections.append(f"- `{key}` = `{value}`")
    sections.append("")

    sections.append("## Python 已安装包（当前解释器）")
    sections.append(markdown_list(pip_freeze))
    sections.append("")

    sections.append("## 运行建议")
    sections.append("- 默认基线: `python -m pip`")
    sections.append("- 可选: 安装 `uv` 用于加速依赖同步")
    sections.append("- 启动命令: `voss` / `run voss` / `voss run --request \"...\"`")
    return "\n".join(sections) + "\n"


def main() -> int:
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(render(), encoding="utf-8")
    print(f"Wrote local environment report: {OUTPUT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
