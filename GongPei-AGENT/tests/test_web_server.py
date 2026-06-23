"""
Web 服务器集成测试
测试 SSE 端点、静态文件服务、健康检查

注意：本测试为单元测试，不启动真实的 HTTP 服务器。
仅验证类结构、工具函数和核心逻辑的正确性。
"""

import json
import os
import shutil
import tempfile


class TestWebDemoServer:
    """WebDemoServer 类结构测试"""

    def test_服务器类可被导入且存在必要方法(self):
        """测试 WebDemoServer 可被导入且类存在必要属性和方法"""
        from app.web.server import WebDemoServer
        server = WebDemoServer(port=0)
        assert server is not None
        assert hasattr(server, 'start')
        assert hasattr(server, 'stop')

    def test_静态目录自动创建(self):
        """测试静态目录在服务器初始化时自动创建"""
        tmpdir = tempfile.mkdtemp()
        static_dir = os.path.join(tmpdir, "static")

        # 确保测试前目录不存在
        if os.path.exists(static_dir):
            shutil.rmtree(static_dir)

        from app.web.server import WebDemoServer
        WebDemoServer(port=0, static_dir=static_dir)
        assert os.path.exists(static_dir)

        # 清理
        shutil.rmtree(tmpdir)


class TestWebUtils:
    """web_utils 工具函数测试"""

    def test_mime类型映射(self):
        """测试 getMimeType 函数对各种文件扩展名的映射"""
        from app.web.web_utils import getMimeType
        assert getMimeType("test.html") == "text/html; charset=utf-8"
        assert getMimeType("test.css") == "text/css; charset=utf-8"
        assert getMimeType("test.js") == "application/javascript; charset=utf-8"
        assert getMimeType("test.json") == "application/json; charset=utf-8"
        assert getMimeType("test.png") == "image/png"
        assert getMimeType("test.jpg") == "image/jpeg"
        assert getMimeType("test.svg") == "image/svg+xml"
        assert getMimeType("test.unknown_ext") == "application/octet-stream"

    def test_sse事件格式化(self):
        """测试 formatSseEvent 函数的 SSE 格式输出"""
        from app.web.web_utils import formatSseEvent
        event = {"type": "node_start", "node": "test", "display_name": "测试"}
        result = formatSseEvent(event)
        # SSE 格式必须满足: data: <json>\n\n
        assert result.startswith("data: ")
        assert result.endswith("\n\n")
        # 提取 JSON 部分验证
        json_str = result[6:-2]
        parsed = json.loads(json_str)
        assert parsed["type"] == "node_start"
        assert parsed["node"] == "test"

    def test_sse事件格式化包含中文(self):
        """测试 formatSseEvent 正确处理中文字符"""
        from app.web.web_utils import formatSseEvent
        event = {"type": "token", "content": "你好世界", "node": "general_react"}
        result = formatSseEvent(event)
        json_str = result[6:-2]
        parsed = json.loads(json_str)
        assert parsed["content"] == "你好世界"

    def test_sse事件格式化处理不可序列化对象(self):
        """测试 formatSseEvent 使用 default=str 处理不可序列化对象"""
        from app.web.web_utils import formatSseEvent
        from datetime import datetime
        event = {"type": "message", "timestamp": datetime(2025, 1, 1, 12, 0, 0)}
        result = formatSseEvent(event)
        assert result.startswith("data: ")
        # 不应抛出 TypeError

    def test_线程ID生成长度(self):
        """测试 generateThreadId 生成的 ID 长度（uuid4 16字节 hex = 32字符）"""
        from app.web.web_utils import generateThreadId
        id1 = generateThreadId()
        id2 = generateThreadId()
        assert len(id1) == 32
        assert len(id2) == 32

    def test_线程ID唯一性(self):
        """测试 generateThreadId 每次生成不同的 ID"""
        from app.web.web_utils import generateThreadId
        ids = {generateThreadId() for _ in range(20)}
        assert len(ids) == 20  # 20 次调用应生成 20 个不同 ID


class TestWebInit:
    """app/web/__init__.py 导出测试"""

    def test_模块导出WebDemoServer(self):
        """测试 app.web 模块导出 WebDemoServer"""
        from app.web import WebDemoServer
        from app.web.server import WebDemoServer as Original
        assert WebDemoServer is Original
