"""
打开 Web 仪表盘的简单脚本
"""

import webbrowser
import time

def main():
    print("=" * 50)
    print("  工珮 AGENT - 启动前端")
    print("=" * 50)
    print()
    print("正在打开浏览器...")
    
    url = "http://localhost:9090"
    webbrowser.open(url)
    
    print()
    print("=" * 50)
    print("  🌐 仪表盘已在浏览器中打开！")
    print("=" * 50)
    print()
    print(f"地址: {url}")
    print()
    print("如果未自动打开，请手动访问该地址")
    print()

if __name__ == '__main__':
    main()
