"""
Web 展示界面模块

提供基于 Python 内置 http.server 的轻量级 Web 服务器，
支持静态文件服务、SSE 流式推送和健康检查。
"""

from app.web.server import WebDemoServer

__all__ = ["WebDemoServer"]