"""
工珮 AGENT Web 展示模式入口
启动 Web 服务器，提供渗透测试 Agent 的演示展示界面

依赖安装：pip install -r requirements.txt
运行方式：python main_web.py [--port PORT] [--host HOST] [--open]
适用 Python 版本：3.11+
"""

import os
import sys
import argparse
import webbrowser
import threading

from dotenv import load_dotenv

from app.web.server import WebDemoServer

load_dotenv()


def 检查环境变量() -> None:
    """检查必要的环境变量是否已设置"""
    api_key = os.getenv("OPENAI_API_KEY")
    api_base_url = os.getenv("OPENAI_API_BASE")
    model = os.getenv("OPENAI_MODEL")
    if not api_key:
        raise ValueError("缺少必要的环境变量: OPENAI_API_KEY")
    elif not api_base_url:
        raise ValueError("缺少必要的环境变量: OPENAI_API_BASE")
    elif not model:
        raise ValueError("缺少必要的环境变量: OPENAI_MODEL")


def 解析命令行参数() -> argparse.Namespace:
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description="工珮 AGENT Web 展示模式",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例：
  python main_web.py                    # 默认端口 9090
  python main_web.py --port 3000        # 指定端口
  python main_web.py --host 0.0.0.0     # 允许外部访问
  python main_web.py --open             # 自动打开浏览器
        """,
    )
    parser.add_argument(
        "--port", type=int, default=9090,
        help="Web 服务器端口（默认：9090）"
    )
    parser.add_argument(
        "--host", type=str, default="localhost",
        help="Web 服务器监听地址（默认：localhost）"
    )
    parser.add_argument(
        "--open", action="store_true",
        default=False,
        help="自动打开默认浏览器"
    )
    return parser.parse_args()


def main() -> None:
    """主入口函数"""
    args = 解析命令行参数()

    try:
        检查环境变量()
    except ValueError as e:
        print(f"初始化失败: {str(e)}")
        print(
            "请确保已设置 .env 环境变量"
            "（OPENAI_API_KEY、OPENAI_API_BASE、OPENAI_MODEL）"
        )
        sys.exit(1)

    print()
    print("  工珮 AGENT — Web 展示模式")
    print("  ─────────────────────────")
    print()

    # 自动打开浏览器
    if args.open:
        url = f"http://{args.host}:{args.port}"
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()

    # 启动 Web 服务器
    server = WebDemoServer(host=args.host, port=args.port)
    try:
        server.start()
    except KeyboardInterrupt:
        print("\n服务器已停止")
    except Exception as e:
        print(f"服务器启动失败: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
