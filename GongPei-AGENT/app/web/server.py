"""
Web 展示界面后端服务器模块

基于 Python 内置 http.server.ThreadingHTTPServer 实现的轻量级 Web 服务器，
提供静态文件服务、SSE（Server-Sent Events）流式推送和健康检查端点。
不依赖任何第三方 Web 框架（Flask/FastAPI 等）。
"""

import json
import logging
import os
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Optional
from urllib.parse import urlparse

from dotenv import load_dotenv

from app.web.web_utils import formatSseEvent, generateThreadId, getMimeType

load_dotenv()

logger = logging.getLogger(__name__)

_DEFAULT_HOST = "0.0.0.0"
_DEFAULT_PORT = 9090
_CORS_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, Authorization",
}
_SSE_HEADERS = {
    "Content-Type": "text/event-stream; charset=utf-8",
    "Cache-Control": "no-cache",
    "Connection": "keep-alive",
}


def _checkEnvVars() -> None:
    """检查必要的环境变量是否已设置（与 main.py 保持一致的校验逻辑）"""
    api_key = os.getenv("OPENAI_API_KEY")
    api_base_url = os.getenv("OPENAI_API_BASE")
    model = os.getenv("OPENAI_MODEL")
    if not api_key:
        raise ValueError("缺少必要的环境变量: OPENAI_API_KEY")
    if not api_base_url:
        raise ValueError("缺少必要的环境变量: OPENAI_API_BASE")
    if not model:
        raise ValueError("缺少必要的环境变量: OPENAI_MODEL")


class WebDemoHandler(BaseHTTPRequestHandler):
    """Web Demo 请求处理器

    类属性（由 WebDemoServer 在启动时设置）:
        agent: SimpleAgent 实例
        static_dir: 静态文件目录绝对路径
    """

    agent: Any = None
    static_dir: str = ""

    def handle_one_request(self) -> None:
        """重写 handle_one_request，静默忽略 SSE 长连接断开的 ConnectionError

        Python 3.14 标准库的 handle_one_request 只捕获 TimeoutError，
        不捕获 ConnectionAbortedError / ConnectionResetError / BrokenPipeError。
        SSE 长连接被浏览器端断开时这些异常会直接穿透到 socketserver，
        打印冗余的错误堆栈，干扰评委演示。

        此重写在异常发生时设置 close_connection = True，
        优雅关闭连接，不打印堆栈。
        """
        try:
            super().handle_one_request()
        except ConnectionError:
            self.close_connection = True

    def log_message(self, format: str, *args: object) -> None:
        """重写日志方法，使用项目 logger 输出"""
        logger.info("%s - %s", self.client_address[0], format % args)

    def _setCorsHeaders(self) -> None:
        """为所有响应设置 CORS 头，允许跨域访问"""
        for key, value in _CORS_HEADERS.items():
            self.send_header(key, value)

    def _sendJsonResponse(self, status: int, data: dict) -> None:
        """发送 JSON 格式的 HTTP 响应"""
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self._setCorsHeaders()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _serveStaticFile(self, filepath: str) -> None:
        """提供静态文件服务

        仅允许 .html / .css / .js 等前端资源文件，
        其他扩展名返回 404 以防止路径遍历泄露服务端代码。
        """
        ext = os.path.splitext(filepath)[1].lower()
        allowed_exts = {".html", ".htm", ".css", ".js", ".json", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico", ".txt"}
        if ext not in allowed_exts:
            self._sendJsonResponse(404, {"error": "不支持的文件类型"})
            return

        if not os.path.isfile(filepath):
            self._sendJsonResponse(404, {"error": "文件不存在"})
            return

        mime_type = getMimeType(filepath)
        try:
            with open(filepath, "rb") as f:
                content = f.read()
            self.send_response(200)
            self._setCorsHeaders()
            self.send_header("Content-Type", mime_type)
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
        except OSError as e:
            self._sendJsonResponse(500, {"error": f"读取文件失败: {str(e)}"})

    def _handleHealth(self) -> None:
        """健康检查端点 GET /api/health"""
        self._sendJsonResponse(200, {"status": "ok", "service": "GongPei-AGENT Web Demo"})

    def _handleSseConnect(self) -> None:
        """SSE 连接检测端点 GET /api/stream

        前端使用 EventSource（仅支持 GET）建立初始连接以检测后端可用性。
        此端点返回 SSE headers 和 connected 事件，并通过定期心跳保持连接存活，
        直到客户端主动断开或网络异常。
        """
        # 禁用 Nagle 算法，确保 SSE 事件立即发送不延迟
        try:
            self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        except (OSError, AttributeError):
            pass

        self.send_response(200)
        self._setCorsHeaders()
        for key, value in _SSE_HEADERS.items():
            self.send_header(key, value)
        self.end_headers()

        # 额外 flush 确保响应头立即发送
        try:
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            return

        connected_event = formatSseEvent({"type": "connected", "thread_id": generateThreadId()})
        logger.info("SSE GET 连接已建立: thread_id=%s", generateThreadId())
        try:
            self.wfile.write(connected_event.encode("utf-8"))
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            return

        while True:
            try:
                time.sleep(15)
                self.wfile.write(": heartbeat\n\n".encode("utf-8"))
                self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, OSError):
                break

    def _handleSseStream(self) -> None:
        """SSE 流式推送端点 POST /api/stream

        接收 JSON body: {"message": "用户输入"}
        先发送 {"type": "connected"} 确认连接，
        然后调用 agent.streamInvoke() 将每个事件转为 SSE 格式推送。
        支持客户端断开时自动清理资源。
        """
        content_length = int(self.headers.get("Content-Length", 0))
        if content_length == 0:
            self._sendJsonResponse(400, {"error": "请求体为空"})
            return

        raw_body = self.rfile.read(content_length)
        try:
            body = json.loads(raw_body.decode("utf-8"))
            message = body.get("message", "").strip()
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._sendJsonResponse(400, {"error": "请求体不是有效的 JSON"})
            return

        if not message:
            self._sendJsonResponse(400, {"error": "缺少 message 字段"})
            return

        thread_id = body.get("thread_id") or generateThreadId()

        # 禁用 Nagle 算法，确保 SSE 事件立即发送不延迟
        try:
            self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        except (OSError, AttributeError):
            pass

        self.send_response(200)
        self._setCorsHeaders()
        for key, value in _SSE_HEADERS.items():
            self.send_header(key, value)
        self.end_headers()

        # 额外 flush 确保响应头立即发送
        try:
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            logger.info("SSE 客户端在响应头发送后断开: %s", thread_id)
            return

        connected_event = formatSseEvent({"type": "connected", "thread_id": thread_id})
        logger.info("SSE POST 连接已建立，thread_id=%s，消息=%s", thread_id, message[:50])
        try:
            self.wfile.write(connected_event.encode("utf-8"))
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            logger.info("SSE 客户端在 connected 事件后断开: %s", thread_id)
            return

        try:
            for event in self.__class__.agent.streamInvoke(message, thread_id):
                try:
                    sse_line = formatSseEvent(event)
                    self.wfile.write(sse_line.encode("utf-8"))
                    self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError, OSError):
                    logger.info("SSE 客户端断开连接: %s", thread_id)
                    return
        except Exception as e:
            logger.error("SSE 流式推送异常: %s", str(e))
            try:
                error_event = formatSseEvent({
                    "type": "error",
                    "content": f"处理请求时发生异常: {str(e)}",
                })
                self.wfile.write(error_event.encode("utf-8"))
                self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, OSError):
                pass

    def do_OPTIONS(self) -> None:
        """处理 CORS 预检请求"""
        self.send_response(204)
        self._setCorsHeaders()
        self.end_headers()

    def do_GET(self) -> None:
        """处理 GET 请求，路由分发"""
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"

        if path == "/api/health":
            self._handleHealth()
            return

        if path == "/api/stream":
            self._handleSseConnect()
            return

        if path.endswith("/"):
            path += "index.html"

        if path == "/":
            path = "/index.html"

        static_path = os.path.normpath(os.path.join(self.__class__.static_dir, path.lstrip("/")))
        real_static = os.path.normpath(self.__class__.static_dir)
        if not static_path.startswith(real_static):
            self._sendJsonResponse(403, {"error": "禁止访问"})
            return

        self._serveStaticFile(static_path)

    def do_POST(self) -> None:
        """处理 POST 请求，路由分发"""
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")

        if path == "/api/stream":
            self._handleSseStream()
            return

        self._sendJsonResponse(404, {"error": "未找到该接口"})


class WebDemoServer:
    """Web 展示界面服务器

    封装 ThreadingHTTPServer，管理服务器生命周期（启动/停止）。
    每个请求在独立线程中处理，支持并发访问。

    用法:
        server = WebDemoServer(port=8080)
        server.start()
        # ... 使用中 ...
        server.stop()
    """

    def __init__(
        self,
        host: str = _DEFAULT_HOST,
        port: int = _DEFAULT_PORT,
        static_dir: Optional[str] = None,
    ) -> None:
        self._host = host
        self._port = port
        self._httpd: Optional[ThreadingHTTPServer] = None
        self._server_thread: Optional[threading.Thread] = None

        if static_dir is None:
            static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
        self._static_dir = os.path.abspath(static_dir)
        self._ensureStaticDir()

    def _ensureStaticDir(self) -> None:
        """确保静态文件目录存在，不存在则自动创建"""
        if not os.path.isdir(self._static_dir):
            os.makedirs(self._static_dir, exist_ok=True)
            logger.info("已创建静态文件目录: %s", self._static_dir)

    def _createHandler(self) -> type:
        """创建配置好的请求处理器类（动态注入 agent 和 static_dir）"""
        server_self = self

        class ConfiguredHandler(WebDemoHandler):
            agent = server_self._agent
            static_dir = server_self._static_dir

        return ConfiguredHandler

    def start(self) -> None:
        """启动 Web 服务器（阻塞当前线程）

        可在独立线程中调用以实现非阻塞启动:
            thread = threading.Thread(target=server.start, daemon=True)
            thread.start()
        """
        _checkEnvVars()

        from app.agent import SimpleAgent
        self._agent = SimpleAgent()

        handler_class = self._createHandler()
        self._httpd = ThreadingHTTPServer((self._host, self._port), handler_class)
        print(f"GongPei Demo Server running at http://localhost:{self._port}")
        logger.info("Web Demo 服务器已启动: http://%s:%s", self._host, self._port)

        try:
            self._httpd.serve_forever()
        except KeyboardInterrupt:
            logger.info("收到中断信号，正在关闭服务器...")
        finally:
            self._httpd.server_close()
            logger.info("Web Demo 服务器已关闭")

    def stop(self) -> None:
        """停止 Web 服务器"""
        if self._httpd is not None:
            self._httpd.shutdown()
            self._httpd.server_close()
            logger.info("Web Demo 服务器已手动停止")