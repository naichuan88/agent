from __future__ import annotations

import json
import locale
import sys
import uuid
from pathlib import Path
from typing import Any

import typer
import yaml
from click import ClickException
from rich.console import Console
from rich.panel import Panel
from typer.main import get_command

from voss.agents.hader import PromptAdapterAgent
from voss.extensions.registry import ExtensionRegistry, build_paths_snapshot
from voss.llm import MockLLMClient
from voss.models import ScopeRequest
from voss.pathing import PathResolver
from voss.runtime import create_llm_client, create_session_store
from voss.settings import AppSettings, load_settings
from voss.state import SessionStore

app = typer.Typer(
    help="VOSS multi-agent CLI",
    add_completion=False,
    no_args_is_help=False,
    invoke_without_command=True,
)

hader_app = typer.Typer(help="Agent1: hader", add_completion=False)
agent2_app = typer.Typer(help="Reserved agent2", add_completion=False)
agent3_app = typer.Typer(help="Reserved agent3", add_completion=False)
ext_app = typer.Typer(help="Extension management", add_completion=False)

app.add_typer(hader_app, name="hader")
app.add_typer(agent2_app, name="agent2")
app.add_typer(agent3_app, name="agent3")
app.add_typer(ext_app, name="ext")

console = Console()


def _safe_text_for_encoding(text: str, encoding: str | None) -> str:
    target = encoding or "utf-8"
    try:
        return text.encode(target, errors="replace").decode(target, errors="replace")
    except LookupError:
        return text


def _safe_text_for_terminal(text: str) -> str:
    encoding = (
        getattr(getattr(console, "file", None), "encoding", None)
        or getattr(sys.stdout, "encoding", None)
        or locale.getpreferredencoding(False)
    )
    return _safe_text_for_encoding(text, encoding)


def _resolve_user_path(path: str) -> Path:
    candidate = Path(path).expanduser()
    if candidate.is_absolute():
        return candidate
    cwd_based = (Path.cwd() / candidate).resolve()
    if cwd_based.exists():
        return cwd_based
    return PathResolver.resolve_project_path(candidate)


def _load_optional_mapping(path: str | None) -> dict[str, Any] | None:
    if not path:
        return None

    p = _resolve_user_path(path)
    if not p.exists():
        raise FileNotFoundError(f"Input file not found: {p}")

    text = p.read_text(encoding="utf-8")
    if p.suffix.lower() in {".yaml", ".yml"}:
        data = yaml.safe_load(text) or {}
    else:
        data = json.loads(text)

    if not isinstance(data, dict):
        raise ValueError(f"Expected object-like content in {p}")
    return data


def _build_runtime(
    *,
    config_path: str | None,
    env: str | None,
    env_file: str | None,
) -> tuple[AppSettings, PromptAdapterAgent, SessionStore, str | None]:
    settings = load_settings(config_path=config_path, env=env, env_file=env_file)
    warning: str | None = None

    try:
        llm_client = create_llm_client(settings)
    except Exception as exc:  # noqa: BLE001
        warning = f"LLM unavailable, fallback to MockLLMClient: {exc}"
        llm_client = MockLLMClient(
            handoff_template_path=settings.prompt.handoff_template_path
        )

    agent = PromptAdapterAgent(settings=settings, llm_client=llm_client)
    store = create_session_store(settings)
    return settings, agent, store, warning


def _print_result(
    markdown_report: str,
    handoff_yaml: str,
    warnings: list[str],
    emit_yaml: bool,
) -> None:
    safe_markdown = _safe_text_for_terminal(markdown_report)
    safe_yaml = _safe_text_for_terminal(handoff_yaml)
    safe_warnings = [_safe_text_for_terminal(item) for item in warnings]

    try:
        console.print(Panel(safe_markdown, title="渗透测试方案书", expand=False))
        if emit_yaml:
            console.print(Panel(safe_yaml, title="handoff.yaml", expand=False))
        if safe_warnings:
            console.print("[yellow]Warnings:[/yellow]")
            for warning in safe_warnings:
                console.print(f"- {warning}")
    except UnicodeEncodeError:
        print("=== 渗透测试方案书 ===")
        print(safe_markdown)
        if emit_yaml:
            print("=== handoff.yaml ===")
            print(safe_yaml)
        if safe_warnings:
            print("Warnings:")
            for warning in safe_warnings:
                print(f"- {warning}")


def _hader_chat_impl(
    *,
    config_path: str | None,
    env: str | None,
    env_file: str | None,
    emit_yaml: bool,
) -> None:
    settings, agent, store, runtime_warning = _build_runtime(
        config_path=config_path,
        env=env,
        env_file=env_file,
    )

    if runtime_warning:
        console.print(f"[yellow]{runtime_warning}[/yellow]")

    session_id = str(uuid.uuid4())
    paused = False

    console.print("[bold cyan]VOSS / hader[/bold cyan] 输入 /help 查看命令。")

    while True:
        try:
            user_input = typer.prompt("you")
        except (EOFError, KeyboardInterrupt):
            console.print("\n[bold]会话结束。[/bold]")
            break

        command = user_input.strip()
        if not command:
            continue

        if command == "/help":
            console.print("Commands: /help /review /report /pause /resume /stop /exit")
            continue
        if command == "/exit":
            console.print("退出会话。")
            break
        if command == "/stop":
            store.append_event(session_id, "stop", {})
            console.print("任务已终止。")
            break
        if command == "/pause":
            paused = True
            store.set_paused(session_id, True)
            console.print("任务已暂停。")
            continue
        if command == "/resume":
            paused = False
            store.set_paused(session_id, False)
            console.print("任务已恢复。")
            continue
        if command == "/review":
            events = store.get_events(session_id)
            if not events:
                console.print("暂无记录。")
            else:
                for row in events:
                    console.print(f"{row['ts']} [{row['event_type']}] {row['payload']}")
            continue
        if command == "/report":
            report = store.load_last_report(session_id)
            if not report:
                console.print("暂无报告。")
            else:
                _print_result(
                    markdown_report=report.markdown_report,
                    handoff_yaml=report.handoff_yaml,
                    warnings=report.warnings,
                    emit_yaml=emit_yaml or settings.output.emit_yaml,
                )
            continue

        if paused:
            console.print("当前任务已暂停，请先执行 /resume。")
            continue

        store.append_event(session_id, "request", {"text": user_input})
        result = agent.run(ScopeRequest(user_request=user_input))
        store.save_report(session_id, result)
        store.append_event(session_id, "result", {"authorized": result.authorized})
        _print_result(
            markdown_report=result.markdown_report,
            handoff_yaml=result.handoff_yaml,
            warnings=result.warnings,
            emit_yaml=emit_yaml or settings.output.emit_yaml,
        )


@hader_app.callback(invoke_without_command=True)
def hader_root(
    ctx: typer.Context,
    config_path: str | None = typer.Option(None, "--config", help="Config path"),
    env: str | None = typer.Option(None, "--env", help="Environment profile"),
    env_file: str | None = typer.Option(None, "--env-file", help="Env file path"),
    emit_yaml: bool = typer.Option(False, "--emit-yaml", help="Print handoff YAML"),
) -> None:
    if ctx.invoked_subcommand is None:
        _hader_chat_impl(
            config_path=config_path,
            env=env,
            env_file=env_file,
            emit_yaml=emit_yaml,
        )


@app.callback(invoke_without_command=True)
def root(
    ctx: typer.Context,
    config_path: str | None = typer.Option(None, "--config", help="Config path"),
    env: str | None = typer.Option(None, "--env", help="Environment profile"),
    env_file: str | None = typer.Option(None, "--env-file", help="Env file path"),
    emit_yaml: bool = typer.Option(False, "--emit-yaml", help="Print handoff YAML"),
) -> None:
    if ctx.invoked_subcommand is None:
        _hader_chat_impl(
            config_path=config_path,
            env=env,
            env_file=env_file,
            emit_yaml=emit_yaml,
        )


@hader_app.command("chat")
def hader_chat(
    config_path: str | None = typer.Option(None, "--config", help="Config path"),
    env: str | None = typer.Option(None, "--env", help="Environment profile"),
    env_file: str | None = typer.Option(None, "--env-file", help="Env file path"),
    emit_yaml: bool = typer.Option(False, "--emit-yaml", help="Print handoff YAML"),
) -> None:
    _hader_chat_impl(
        config_path=config_path,
        env=env,
        env_file=env_file,
        emit_yaml=emit_yaml,
    )


@hader_app.command("run")
def hader_run(
    request: str | None = typer.Option(None, "--request", "-r", help="Request text"),
    request_file: str | None = typer.Option(None, "--request-file", help="Request file"),
    user_profile_file: str | None = typer.Option(
        None,
        "--user-profile-file",
        help="JSON/YAML file for user_profile",
    ),
    project_scope_file: str | None = typer.Option(
        None,
        "--project-scope-file",
        help="JSON/YAML file for project_scope",
    ),
    emit_yaml: bool = typer.Option(False, "--emit-yaml", help="Print handoff YAML"),
    config_path: str | None = typer.Option(None, "--config", help="Config path"),
    env: str | None = typer.Option(None, "--env", help="Environment profile"),
    env_file: str | None = typer.Option(None, "--env-file", help="Env file path"),
) -> None:
    if not request and not request_file:
        raise typer.BadParameter("Either --request or --request-file must be provided.")
    if request and request_file:
        raise typer.BadParameter("Use only one of --request or --request-file.")

    request_text = request
    if request_file:
        request_text = _resolve_user_path(request_file).read_text(encoding="utf-8")
    assert request_text is not None

    settings, agent, store, runtime_warning = _build_runtime(
        config_path=config_path,
        env=env,
        env_file=env_file,
    )

    if runtime_warning:
        console.print(f"[yellow]{runtime_warning}[/yellow]")

    session_id = str(uuid.uuid4())
    profile = _load_optional_mapping(user_profile_file)
    scope = _load_optional_mapping(project_scope_file)

    store.append_event(session_id, "request", {"text": request_text})
    result = agent.run(
        ScopeRequest(user_request=request_text, user_profile=profile, project_scope=scope)
    )
    store.save_report(session_id, result)
    store.append_event(session_id, "result", {"authorized": result.authorized})

    _print_result(
        markdown_report=result.markdown_report,
        handoff_yaml=result.handoff_yaml,
        warnings=result.warnings,
        emit_yaml=emit_yaml or settings.output.emit_yaml,
    )


@agent2_app.command("status")
def agent2_status() -> None:
    console.print("agent2 is reserved and not implemented yet.")


@agent3_app.command("status")
def agent3_status() -> None:
    console.print("agent3 is reserved and not implemented yet.")


@ext_app.command("init")
def ext_init(
    config_path: str | None = typer.Option(None, "--config", help="Extensions config path"),
) -> None:
    registry = ExtensionRegistry(config_path)
    created = registry.ensure_initialized()
    for key, path in created.items():
        console.print(f"{key}: {path}")


@ext_app.command("paths")
def ext_paths() -> None:
    snapshot = build_paths_snapshot()
    console.print(yaml.safe_dump(snapshot, sort_keys=False, allow_unicode=True).strip())


@ext_app.command("list")
def ext_list(
    item_type: str = typer.Option(
        "all",
        "--type",
        help="Extension type: skill|mcp|mco|all",
    ),
    config_path: str | None = typer.Option(None, "--config", help="Extensions config path"),
) -> None:
    registry = ExtensionRegistry(config_path)
    items = registry.list_items(item_type)
    console.print(yaml.safe_dump(items, sort_keys=False, allow_unicode=True).strip())


@ext_app.command("add")
def ext_add(
    item_type: str = typer.Option(..., "--type", help="skill|mcp|mco"),
    name: str = typer.Option(..., "--name", help="Extension name"),
    path: str | None = typer.Option(None, "--path", help="Skill path"),
    command: str | None = typer.Option(None, "--command", help="MCP command"),
    url: str | None = typer.Option(None, "--url", help="MCO URL"),
    token_env: str | None = typer.Option(None, "--token-env", help="MCO token env name"),
    arg_values: list[str] = typer.Option([], "--arg", help="MCP arg, repeatable"),
    enabled: bool = typer.Option(True, "--enabled/--disabled", help="Enable state"),
    config_path: str | None = typer.Option(None, "--config", help="Extensions config path"),
) -> None:
    registry = ExtensionRegistry(config_path)

    if item_type == "skill":
        if not path:
            raise typer.BadParameter("--path is required for skill")
        registry.add_skill(name=name, path=path, enabled=enabled)
    elif item_type == "mcp":
        if not command:
            raise typer.BadParameter("--command is required for mcp")
        registry.add_mcp(name=name, command=command, args=arg_values, enabled=enabled)
    elif item_type == "mco":
        if not url:
            raise typer.BadParameter("--url is required for mco")
        registry.add_mco(name=name, url=url, token_env=token_env, enabled=enabled)
    else:
        raise typer.BadParameter("--type must be one of: skill|mcp|mco")

    console.print(f"Added {item_type}: {name}")


@ext_app.command("remove")
def ext_remove(
    item_type: str = typer.Option(..., "--type", help="skill|mcp|mco"),
    name: str = typer.Option(..., "--name", help="Extension name"),
    config_path: str | None = typer.Option(None, "--config", help="Extensions config path"),
) -> None:
    registry = ExtensionRegistry(config_path)
    deleted = registry.remove(item_type=item_type, name=name)
    if not deleted:
        raise typer.BadParameter(f"No item removed for {item_type}:{name}")
    console.print(f"Removed {item_type}: {name}")


@ext_app.command("validate")
def ext_validate(
    config_path: str | None = typer.Option(None, "--config", help="Extensions config path"),
) -> None:
    registry = ExtensionRegistry(config_path)
    errors, warnings = registry.validate()

    if warnings:
        console.print("[yellow]Warnings:[/yellow]")
        for warning in warnings:
            console.print(f"- {warning}")

    if errors:
        console.print("[red]Errors:[/red]")
        for error in errors:
            console.print(f"- {error}")
        raise typer.Exit(code=1)

    console.print("Extensions config is valid.")


@ext_app.command("test")
def ext_test(
    item_type: str = typer.Option(..., "--type", help="mcp|mco"),
    name: str = typer.Option(..., "--name", help="Extension name"),
    timeout_sec: int = typer.Option(5, "--timeout", help="Probe timeout seconds"),
    config_path: str | None = typer.Option(None, "--config", help="Extensions config path"),
) -> None:
    if item_type not in {"mcp", "mco"}:
        raise typer.BadParameter("--type must be mcp or mco")

    registry = ExtensionRegistry(config_path)
    ok, message = registry.test_target(
        item_type=item_type,
        name=name,
        timeout_sec=timeout_sec,
    )

    if ok:
        console.print(f"[green]OK[/green] {message}")
    else:
        console.print(f"[red]FAILED[/red] {message}")
        raise typer.Exit(code=1)


def main(argv: list[str] | None = None) -> int:
    command = get_command(app)
    try:
        command.main(args=argv, prog_name="voss", standalone_mode=False)
        return 0
    except SystemExit as exc:
        if isinstance(exc.code, int):
            return exc.code
        return 0 if exc.code is None else 1
    except ClickException as exc:
        exc.show()
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
