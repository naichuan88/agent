"""
CLI交互入口模块
提供命令行交互界面，集成SimpleAgent实现对话功能
"""

import os
import sys
import json
import threading
import time
import uuid
from typing import Optional

from dotenv import load_dotenv

from app.agent import SimpleAgent
from app.tools.tool_logger import set_event_callback, clear_event_callback
from app.nodes.report_generator import get_format_choices

from colorama import Fore, Style

# 加载.env文件中的环境变量
load_dotenv()


def print_colored_text(text: str, color: str = Fore.CYAN, style: str = Style.BRIGHT) -> None:
    """
    输出彩色文字
    
    Args:
        text: 要输出的文字内容
        color: 颜色代码，默认青色 (Fore.CYAN)
        style: 样式代码，默认高亮 (Style.BRIGHT)
        
    支持的颜色:
        Fore.RED - 红色
        Fore.GREEN - 绿色
        Fore.YELLOW - 黄色
        Fore.BLUE - 蓝色
        Fore.MAGENTA - 品红色
        Fore.CYAN - 青色
        Fore.WHITE - 白色
    """
    print(f"{style}{color}{text}{Style.RESET_ALL}")


def print_separator_start() -> None:
    """
    显示工具调用开始分隔符
    使用绿色高亮显示，增强工具调用的视觉区分度
    """
    print()
    print(f"{Style.BRIGHT}{Fore.GREEN}=== 工具调用开始 ==={Style.RESET_ALL}")


def print_separator_end() -> None:
    """
    显示工具调用结束分隔符
    使用绿色高亮显示，增强工具调用的视觉区分度
    """
    print(f"{Style.BRIGHT}{Fore.GREEN}=== 工具调用结束 ==={Style.RESET_ALL}")
    print()

def display_tool_call(tool_name: str, tool_args: Optional[dict] = None, status: str = "执行中") -> None:
    """
    显示工具调用信息
    
    使用绿色高亮显示工具调用过程，与普通文本输出有明显视觉区分
    
    参数:
        tool_name: 工具名称（如 'bash', 'read_file' 等）
        tool_args: 工具参数字典（可选）
        status: 执行状态，可选值：'执行中'、'成功'、'失败'（默认：'执行中'）
    
    显示格式示例:
        === 工具调用开始 ===
          [调用工具]: bash
          参数: {'command': 'ls -la'}
          状态: 执行中
        === 工具调用结束 ===
    """
    print_separator_start()
    
    print(f"{Style.BRIGHT}{Fore.GREEN}  [调用工具]: {tool_name}{Style.RESET_ALL}")
    
    if tool_args:
        print(f"{Style.BRIGHT}{Fore.GREEN}  参数: {tool_args}{Style.RESET_ALL}")
    
    print(f"{Style.BRIGHT}{Fore.GREEN}  状态: {status}{Style.RESET_ALL}")
    
    print_separator_end()

def 显示欢迎信息() -> None:
    """
    显示欢迎信息
    输出项目名称、版本号和基本使用提示
    """
    print()
    # ASCII艺术字 - Gongpei (ClaudeCode风格)
    print(Style.BRIGHT + Fore.CYAN + "    ██████╗   ██████╗  ███╗   ██╗  ██████╗  ██████╗  ███████╗  ██╗  " + Style.RESET_ALL)
    print(Style.BRIGHT + Fore.CYAN + "   ██╔════╝  ██╔═══██╗ ████╗  ██║ ██╔════╝  ██╔══██╗ ██╔════╝  ██║  " + Style.RESET_ALL)
    print(Style.BRIGHT + Fore.CYAN + "   ██║  ███╗ ██║   ██║ ██╔██╗ ██║ ██║  ███╗ ██████╔╝ ██████╗   ██║  " + Style.RESET_ALL)
    print(Style.BRIGHT + Fore.CYAN + "   ██║   ██║ ██║   ██║ ██║╚██╗██║ ██║   ██║ ██╔═══╝  ██╔═══╝   ██║  " + Style.RESET_ALL)
    print(Style.BRIGHT + Fore.CYAN + "   ╚██████╔╝ ╚██████╔╝ ██║ ╚████║ ╚██████╔╝ ██║      ███████╗  ██║  " + Style.RESET_ALL)
    print(Style.BRIGHT + Fore.CYAN + "    ╚═════╝   ╚═════╝  ╚═╝  ╚═══╝  ╚═════╝  ╚═╝      ╚══════╝  ╚═╝  " + Style.RESET_ALL)
    print()
    print(Style.BRIGHT + Fore.CYAN + "              █████╗  ██████╗ ███████╗███╗   ██╗████████╗  " + Style.RESET_ALL)
    print(Style.BRIGHT + Fore.CYAN + "             ██╔══██╗██╔════╝ ██╔════╝████╗  ██║╚══██╔══╝  " + Style.RESET_ALL)
    print(Style.BRIGHT + Fore.CYAN + "             ███████║██║  ███╗█████╗  ██╔██╗ ██║   ██║     " + Style.RESET_ALL)
    print(Style.BRIGHT + Fore.CYAN + "             ██╔══██║██║   ██║██╔══╝  ██║╚██╗██║   ██║     " + Style.RESET_ALL)
    print(Style.BRIGHT + Fore.CYAN + "             ██║  ██║╚██████╔╝███████╗██║ ╚████║   ██║     " + Style.RESET_ALL)
    print(Style.BRIGHT + Fore.CYAN + "             ╚═╝  ╚═╝ ╚═════╝ ╚══════╝╚═╝  ╚═══╝   ╚═╝     " + Style.RESET_ALL)
    print()
    print(Style.DIM + Fore.YELLOW + "    v1.4.0   " + Style.RESET_ALL)
    print()
    print("输入 'exit' 或 'quit' 退出。")


def 显示告别信息() -> None:
    """显示告别信息"""
    print("感谢使用 GongPei-AGENT，再见！")


def 是否退出命令(input_str: str) -> bool:
    """
    检测用户输入是否为退出命令
    
    参数:
        input_str: 用户输入字符串
    
    返回:
        如果是退出命令返回True，否则返回False
    """
    return input_str.strip().lower() in ["exit", "quit"]


def 是否资产列表命令(input_str: str) -> bool:
    """
    检测用户输入是否为资产列表命令

    参数:
        input_str: 用户输入字符串

    返回:
        如果是资产列表命令返回True，否则返回False
    """
    return input_str.strip().lower() in ["assets", "资产列表"]


def 显示资产列表(use_color: bool = True) -> None:
    """
    显示授权资产列表

    已授权资产使用黄色高亮显示，支持彩色和纯文本两种视图模式。
    彩色模式使用 colorama 的 ANSI 颜色代码，纯文本模式使用 ★ 文字标记。

    参数:
        use_color: 是否使用彩色模式，True为彩色模式（默认），False为纯文本模式
    """
    from app.nodes.intent_router import _get_authorized_assets
    from app.nodes.auth import AssetType, detect_asset_type

    assets = _get_authorized_assets()

    if not assets:
        if use_color:
            print()
            print(f"{Style.BRIGHT}{Fore.YELLOW}⚠ 未配置任何授权资产{Style.RESET_ALL}")
        else:
            print()
            print("⚠ 未配置任何授权资产")
        print("如有授权需要，请在人工确认后在 .env 文件中配置")
        print()
        return

    type_names = {
        AssetType.DOMAIN: "域名",
        AssetType.WILDCARD_DOMAIN: "通配符域名",
        AssetType.IP: "IP地址",
        AssetType.CIDR: "CIDR范围",
    }

    print()
    if use_color:
        print(f"{Style.BRIGHT}📋 授权资产列表{Style.RESET_ALL}")
    else:
        print("📋 授权资产列表")
    print("─" * 50)
    for idx, asset in enumerate(assets, 1):
        asset_type = detect_asset_type(asset)
        type_name = type_names.get(asset_type, "未知")

        if use_color:
            asset_display = f"{Style.BRIGHT}{Fore.YELLOW}{asset}{Style.RESET_ALL}"
            status_display = f"{Style.BRIGHT}{Fore.GREEN}✓ 已授权{Style.RESET_ALL}"
        else:
            asset_display = asset
            status_display = "★ 已授权"

        print(f"  {idx}. {asset_display}  [{type_name}]  {status_display}")

    print("─" * 50)
    print("如有新的授权需要，请在人工确认后在 .env 文件中配置")
    print()


def 检查环境变量() -> None:
    """
    检查必要的环境变量是否设置
    
    异常:
        ValueError: 当缺少OPENAI_API_KEY等环境变量时抛出
    """
    api_key = os.getenv("OPENAI_API_KEY")
    api_base_url = os.getenv("OPENAI_API_BASE")
    model = os.getenv("OPENAI_MODEL")
    if not api_key:
        raise ValueError("缺少必要的环境变量: OPENAI_API_KEY")
    elif not api_base_url:
        raise ValueError("缺少必要的环境变量: OPENAI_API_BASE")
    elif not model:
        raise ValueError("缺少必要的环境变量: OPENAI_MODEL")




class LoadingAnimation:
    """工具执行加载动画，在独立线程中显示旋转动画"""

    SPINNER_CHARS = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
    ANIMATION_DELAY = 1.0
    FRAME_INTERVAL = 0.08

    def __init__(self):
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._start_time: float = 0
        self._tool_name: str = ""
        self._animation_shown: bool = False

    def start(self, tool_name: str) -> None:
        """启动加载动画"""
        self._tool_name = tool_name
        self._start_time = time.time()
        self._animation_shown = False
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._animate, daemon=True)
        self._thread.start()

    def _animate(self) -> None:
        """动画循环，在独立线程中运行"""
        if self._stop_event.wait(self.ANIMATION_DELAY):
            return
        self._animation_shown = True
        idx = 0
        while not self._stop_event.is_set():
            char = self.SPINNER_CHARS[idx % len(self.SPINNER_CHARS)]
            sys.stdout.write(f"\r  {char} {self._tool_name} 执行中...")
            sys.stdout.flush()
            idx += 1
            if self._stop_event.wait(self.FRAME_INTERVAL):
                break

    def stop(self) -> bool:
        """停止加载动画，返回是否显示了动画"""
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.0)
        if self._animation_shown:
            sys.stdout.write("\r" + " " * 60 + "\r")
            sys.stdout.flush()
        return self._animation_shown


def _create_tool_event_handler() -> tuple:
    """创建工具事件回调处理器，返回 (callback_func, animation_instance)"""
    animation = LoadingAnimation()

    def handle_tool_event(event: dict) -> None:
        eventType = event.get("type")

        if eventType == "tool_start":
            tool_name = event.get("tool_name", "")
            target = event.get("target", "")
            command = event.get("command", "")
            print(f"🔍 {Fore.CYAN}{tool_name}{Style.RESET_ALL} 正在检测 {Fore.YELLOW}{target}{Style.RESET_ALL} ...")
            if command:
                print(f"  {Fore.GREEN}正在使用工具：{Style.RESET_ALL}")
                print(f"  {Fore.GREEN}{command}{Style.RESET_ALL}")
            animation.start(tool_name)

        elif eventType == "tool_result":
            animation.stop()
            tool_name = event.get("tool_name", "")
            result = event.get("result", {})
            duration = event.get("duration", 0)
            if result.get("success"):
                result_json = json.dumps(result, ensure_ascii=False, indent=2)
                print(f"✅ {Fore.GREEN}[{tool_name}] 完成 (耗时{duration:.1f}s) - {result_json}{Style.RESET_ALL}")
            else:
                error_msg = result.get("error", "未知错误")
                print(f"❌ {Fore.RED}[{tool_name}] 失败 (耗时{duration:.1f}s) - {error_msg}{Style.RESET_ALL}")

        elif eventType == "separator":
            line = "─────────────────────────────────────"
            print(f"{Fore.WHITE}{Style.DIM}{line}{Style.RESET_ALL}")

    return handle_tool_event, animation


def 处理用户输入(message: str, thread_id: str, agent: SimpleAgent) -> None:
    """
    处理用户输入并流式显示AGENT响应

    使用 agent.streamInvoke() 逐步产出事件，实时显示节点进度、
    工具调用和最终回复。token 事件实现逐字输出，format_required
    事件触发报告格式选择后通过 resumeAfterInterrupt 恢复工作流。

    参数:
        message: 用户输入的消息
        thread_id: 线程ID，用于维护对话历史
        agent: SimpleAgent实例
    """
    isStreaming = False
    hasOutput = False
    pendingToolCalls: dict = {}

    tool_callback, animation = _create_tool_event_handler()
    set_event_callback(tool_callback)

    def endStreaming() -> None:
        nonlocal isStreaming
        if isStreaming:
            print()
            isStreaming = False

    def flushToolCall(tcEvent: dict, status: str = "执行中") -> None:
        display_tool_call(
            tool_name=tcEvent["name"],
            tool_args=tcEvent.get("args"),
            status=status
        )

    def processEvents(eventGen) -> None:
        nonlocal isStreaming, hasOutput
        for event in eventGen:
            eventType = event["type"]

            if eventType == "node_start":
                endStreaming()
                node_name = event.get("node", "")
                if node_name in ("intent_router", "general_react", "agent",
                                 "default_recon", "__interrupt__"):
                    pass
                else:
                    display_name = event.get("display_name", node_name)
                    print()
                    print(f"{Style.BRIGHT}{Fore.YELLOW}▶ [{display_name}] 开始执行...{Style.RESET_ALL}")
                    hasOutput = True

            elif eventType == "node_end":
                endStreaming()
                node_name = event.get("node", "")
                display_name = event.get("display_name", node_name)
                if node_name in ("intent_router", "general_react", "agent",
                                 "default_recon", "__interrupt__"):
                    pass
                elif node_name == "report_generator":
                    print(f"{Style.BRIGHT}{Fore.GREEN}✓ [{display_name}] 执行完成{Style.RESET_ALL}")
                    print()
                    print(f"{Style.BRIGHT}{Fore.GREEN}✓ 渗透测试工作流程执行完毕，感谢您的使用{Style.RESET_ALL}")
                    hasOutput = True
                else:
                    print(f"{Style.BRIGHT}{Fore.GREEN}✓ [{display_name}] 执行完成{Style.RESET_ALL}")
                    print()
                    hasOutput = True

            elif eventType == "flow_transition":
                endStreaming()
                flow = event.get("flow", "")
                if flow == "pentest":
                    print()
                    print(f"{Style.BRIGHT}{Fore.YELLOW}▶ 已为你转到渗透测试工作流程{Style.RESET_ALL}")
                    hasOutput = True

            elif eventType == "token":
                content = event.get("content", "")
                if content:
                    if not isStreaming:
                        print()
                        sys.stdout.write("Gongpei: ")
                        isStreaming = True
                    sys.stdout.write(content)
                    sys.stdout.flush()
                    hasOutput = True

            elif eventType == "message":
                endStreaming()
                content = event.get("content", "").strip()
                if content:
                    msg_type = event.get("message_type", "ai_response")
                    if msg_type == "error":
                        print()
                        print(f"{Style.BRIGHT}{Fore.RED}Gongpei: ❌ {content}{Style.RESET_ALL}")
                        print()
                        hasOutput = True
                    elif msg_type == "system_data":
                        print()
                        print(content)
                        print()
                        hasOutput = True
                    else:
                        print()
                        print(f"Gongpei: {content}")
                        print()
                        hasOutput = True

            elif eventType == "tool_call":
                endStreaming()
                pendingToolCalls[event["id"]] = event

            elif eventType == "tool_result":
                endStreaming()
                content = event.get("content", "")
                if "错误" in content or "失败" in content:
                    status = "执行失败"
                elif "拒绝" in content or "取消" in content:
                    status = "被拒绝"
                else:
                    status = "执行成功"
                tcId = event.get("tool_call_id", "")
                if tcId and tcId in pendingToolCalls:
                    flushToolCall(pendingToolCalls.pop(tcId), status)
                    hasOutput = True

            elif eventType == "format_required":
                endStreaming()
                choices = get_format_choices()
                print("渗透测试执行完毕，请选择报告输出格式：")
                print("  1. Markdown (.md)")
                print("  2. HTML (.html)")
                print("  3. PDF (.pdf)")
                print("  4. Word (.docx)")
                choice = input("请输入选项编号 (1-4，默认1): ").strip()
                fmt = choices.get(choice, "md")
                processEvents(agent.resumeAfterInterrupt(thread_id, fmt))

    try:
        processEvents(agent.streamInvoke(message, thread_id))
        endStreaming()

        for tcEvent in pendingToolCalls.values():
            flushToolCall(tcEvent, "执行中")
            hasOutput = True

        if not hasOutput:
            print("Gongpei: 抱歉，我暂时无法理解您的问题。")

    except KeyboardInterrupt:
        endStreaming()
        animation.stop()
        print()
        print("Gongpei: 操作已被用户中断。")
        if hasOutput:
            print("已输出的内容仍然可用。")
    except Exception as e:
        endStreaming()
        animation.stop()
        print(f"错误: 处理您的请求时发生异常 - {str(e)}")
    finally:
        clear_event_callback()


def main() -> None:
    """
    主程序入口
    启动CLI交互界面，处理用户输入
    """
    try:
        检查环境变量()
        
        agent = SimpleAgent()
        
        thread_id = str(uuid.uuid4())
        
        显示欢迎信息()
        显示资产列表()
        
        while True:
            try:
                print("-" * 70)
                user_input = input(Style.BRIGHT + Fore.RED + "您> " + Style.RESET_ALL).strip()
                print("-" * 70)

                if not user_input:
                    continue
                
                if 是否退出命令(user_input):
                    显示告别信息()
                    break

                if 是否资产列表命令(user_input):
                    显示资产列表()
                    continue
                
                处理用户输入(user_input, thread_id, agent)
            
            except KeyboardInterrupt:
                print("\n")
                显示告别信息()
                break
            except Exception as e:
                print(f"错误: {str(e)}")
                continue
    
    except ValueError as e:
        print(f"初始化失败: {str(e)}")
        print("请确保已设置 .env 环境变量")
    except Exception as e:
        print(f"程序启动失败: {str(e)}")


if __name__ == "__main__":
    main()
