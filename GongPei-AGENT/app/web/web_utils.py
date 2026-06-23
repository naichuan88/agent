"""
Web 展示界面工具函数模块

提供 MIME 类型映射、SSE 事件格式化、唯一线程ID生成等工具函数。
所有功能基于 Python 内置模块实现，不依赖第三方 Web 框架。
"""

import json
import uuid


MIME_TYPES: dict[str, str] = {
    ".html": "text/html; charset=utf-8",
    ".htm": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".svg": "image/svg+xml",
    ".ico": "image/x-icon",
    ".txt": "text/plain; charset=utf-8",
}

DEFAULT_MIME_TYPE = "application/octet-stream"


def getMimeType(filepath: str) -> str:
    """根据文件路径后缀返回对应的 MIME 类型"""
    import os
    ext = os.path.splitext(filepath)[1].lower()
    return MIME_TYPES.get(ext, DEFAULT_MIME_TYPE)


def formatSseEvent(event: dict) -> str:
    """将事件字典格式化为 SSE（Server-Sent Events）格式字符串

    SSE 格式要求：每条消息以 "data: " 开头，以 "\n\n" 结尾。
    若事件中包含 "event" 键，则额外输出 "event: ..." 行。

    参数:
        event: 事件字典，由 agent.streamInvoke() 产出

    返回:
        SSE 格式字符串，例如: data: {"type": "token", "content": "你好"}\n\n

    异常:
        TypeError: 当 event 包含不可 JSON 序列化的对象时
    """
    json_str = json.dumps(event, ensure_ascii=False, default=str)
    return f"data: {json_str}\n\n"


def generateThreadId() -> str:
    """生成唯一的线程ID，用于标识一次对话会话"""
    return uuid.uuid4().hex