"""
工具调用日志记录模块

记录工具执行信息，通过事件回调机制发射工具事件
"""

from datetime import datetime
from typing import Callable, Optional

_EventCallback = Optional[Callable[[dict], None]]
_event_callback: _EventCallback = None


def set_event_callback(callback: _EventCallback) -> None:
    """设置工具事件回调函数，由CLI层注册以控制输出格式"""
    global _event_callback
    _event_callback = callback


def clear_event_callback() -> None:
    """清除工具事件回调函数"""
    global _event_callback
    _event_callback = None


def _emit_event(event: dict) -> None:
    """发射工具事件到回调函数"""
    if _event_callback is not None:
        _event_callback(event)


class ToolLogger:
    """工具调用日志记录器"""

    def log_tool_call(
        self,
        tool_name: str,
        target: str,
        params: dict,
        result: dict,
        duration: float,
    ):
        from app.nodes.models import ToolLog

        status = "success" if result.get("success") else "error"
        result_summary = self._extract_summary(result)

        return ToolLog(
            tool_name=tool_name,
            target=target,
            params=params,
            status=status,
            duration=duration,
            result_summary=result_summary,
            timestamp=datetime.now().isoformat(),
        )

    def _extract_summary(self, result: dict) -> str:
        """从结果中提取摘要，不超过200字"""
        if "error" in result:
            summary = str(result["error"])
        elif "count" in result:
            summary = f"发现{result['count']}个结果"
        else:
            summary = str(result)[:200]

        return summary[:200]


def print_separator() -> dict:
    """发射分隔线事件"""
    event = {"type": "separator"}
    _emit_event(event)
    return event


def print_tool_start(tool_name: str, target: str, command: str = "") -> dict:
    """发射工具开始执行事件"""
    event = {
        "type": "tool_start",
        "tool_name": tool_name,
        "target": target,
        "command": command,
    }
    _emit_event(event)
    return event


def print_tool_result(tool_name: str, result: dict, duration: float) -> dict:
    """发射工具执行结果事件"""
    event = {
        "type": "tool_result",
        "tool_name": tool_name,
        "result": result,
        "duration": duration,
    }
    _emit_event(event)
    return event
