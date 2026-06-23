"""
通用对话节点模块

使用 ReAct 模式处理一般对话请求
"""

import os
from typing import Any, Generator, Optional

from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import create_react_agent

from app.nodes.llm import get_llm
from app.nodes.state import WorkflowState
from app.tools.bash_tools import execute_command, is_dangerous_command, request_authorization
from app.tools.file_tools import read_file, write_file


@tool
def write_file_tool(file_path: str, content: str) -> str:
    """
    写入内容到指定文件
    
    参数:
        file_path: 文件路径（绝对路径或相对路径）
        content: 要写入的文件内容
    
    返回:
        成功消息字符串
    """
    return write_file(file_path, content)


@tool
def read_file_tool(file_path: str) -> str:
    """
    读取指定文件的内容
    
    参数:
        file_path: 文件路径（绝对路径或相对路径）
    
    返回:
        文件内容字符串
    """
    return read_file(file_path)


@tool
def bash_tool(command: str) -> str:
    """
    执行系统命令
    
    参数:
        command: 要执行的系统命令
    
    返回:
        命令执行结果
    """
    if not command or not command.strip():
        return "错误：命令不能为空"
    
    try:
        if is_dangerous_command(command):
            if request_authorization(command):
                return execute_command(command)
            else:
                return "⚠️ 用户明确拒绝执行此危险操作。请立即停止尝试删除、格式化或其他危险操作。"
        else:
            return execute_command(command)
    except FileNotFoundError as e:
        return f"错误：{str(e)}"
    except PermissionError as e:
        return f"错误：{str(e)}"
    except Exception as e:
        return f"错误：{str(e)}"


def _create_tools() -> list[Any]:
    """
    创建并返回工具列表

    返回:
        工具对象列表
    """
    return [write_file_tool, read_file_tool, bash_tool]


class GeneralReactGraph:
    """
    通用对话 ReAct 图管理器

    封装 ReAct 模式的图构建和执行
    """

    def __init__(self) -> None:
        """初始化 GeneralReactGraph 实例"""
        self.llm = get_llm()
        self.tools = _create_tools()
        self.memory = MemorySaver()
        self.graph = create_react_agent(
            self.llm,
            tools=self.tools,
            checkpointer=self.memory,
        )

    def invoke(
        self,
        messages: list[BaseMessage],
        thread_id: str,
        recursion_limit: int = 100,
    ) -> dict[str, Any]:
        """
        执行 ReAct 对话

        参数:
            messages: 消息列表
            thread_id: 线程ID
            recursion_limit: 递归限制

        返回:
            包含对话消息的字典
        """
        config: RunnableConfig = {
            "configurable": {
                "thread_id": thread_id
            },
            "recursion_limit": recursion_limit
        }

        return self.graph.invoke(
            {"messages": messages},
            config=config
        )

    def stream(
        self,
        messages: list[BaseMessage],
        thread_id: str,
        recursion_limit: int = 100,
    ):
        """
        流式执行 ReAct 对话

        参数:
            messages: 消息列表
            thread_id: 线程ID
            recursion_limit: 递归限制

        产出:
            事件字典
        """
        config: RunnableConfig = {
            "configurable": {
                "thread_id": thread_id
            },
            "recursion_limit": recursion_limit
        }

        yield from self.graph.stream(
            {"messages": messages},
            config=config,
            stream_mode="updates"
        )


_general_react_graph: Optional[GeneralReactGraph] = None


def _get_general_react_graph() -> GeneralReactGraph:
    """
    获取全局 GeneralReactGraph 实例（单例模式）

    返回:
        GeneralReactGraph 实例
    """
    global _general_react_graph
    if _general_react_graph is None:
        _general_react_graph = GeneralReactGraph()
    return _general_react_graph


def _build_base_state(state: WorkflowState) -> dict[str, Any]:
    """构建基础状态，排除会被本节点覆盖的字段"""
    return {
        k: v for k, v in state.items()
        if k not in ["messages", "final_response"]
    }


def general_react_node(state: WorkflowState) -> Generator[dict[str, Any], None, None]:
    """
    通用对话节点（生成器模式，支持流式输出）

    使用 ReAct 模式处理一般对话请求。
    每个 ReAct 循环迭代的中间步骤（工具调用、工具结果、AI思考）
    都会逐步 yield 输出，让用户能够实时看到对话进展。

    参数:
        state: 当前工作流状态

    产出:
        包含中间状态和最终状态的 dict
    """
    messages = state.get("messages", [])
    session_id = state.get("session_id", "")
    stream_msg_id = f"gr_stream_{session_id}"

    if not messages:
        yield {
            "messages": messages,
            "final_response": None,
            **_build_base_state(state),
        }
        return

    try:
        graph = _get_general_react_graph()
        recursion_limit = int(os.getenv("RECURSION_LIMIT", "100"))

        final_response = None
        all_messages: list[BaseMessage] = list(messages)

        for chunk in graph.stream(
            messages=messages,
            thread_id=session_id,
            recursion_limit=recursion_limit,
        ):
            chunk_messages: list[BaseMessage] = []
            for node_name, node_output in chunk.items():
                for msg in node_output.get("messages", []):
                    all_messages.append(msg)
                    chunk_messages.append(msg)
                    if isinstance(msg, AIMessage) and msg.content and not msg.tool_calls:
                        final_response = str(msg.content)

            if chunk_messages:
                yield {
                    "messages": chunk_messages,
                    "final_response": final_response,
                    **_build_base_state(state),
                }

        if not final_response and all_messages:
            last = all_messages[-1]
            if isinstance(last, AIMessage) and last.content:
                final_response = str(last.content)

        yield {
            "messages": all_messages,
            "final_response": final_response,
            **_build_base_state(state),
        }

    except Exception as e:
        error_msg = f"通用对话处理异常: {str(e)}"
        yield {
            "messages": [AIMessage(content=error_msg, id=stream_msg_id)],
            "final_response": error_msg,
            **_build_base_state(state),
        }
