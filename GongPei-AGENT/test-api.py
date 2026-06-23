"""
API 测试脚本 - 测试 SSE 流式推送接口
"""

import sys
import requests
import json
import time

API_BASE = "http://localhost:9090"

def test_health():
    print("1. 测试健康检查接口...")
    try:
        response = requests.get(f"{API_BASE}/api/health", timeout=5)
        if response.status_code == 200:
            print(f"   ✅ 成功! 响应: {response.json()}")
            return True
        else:
            print(f"   ❌ 失败! 状态码: {response.status_code}")
            return False
    except Exception as e:
        print(f"   ❌ 错误: {e}")
        return False

def test_stream():
    print("\n2. 测试 SSE 流式推送...")
    try:
        response = requests.post(
            f"{API_BASE}/api/stream",
            json={"message": "你好，简要介绍一下你自己"},
            timeout=30,
            stream=True
        )
        
        if response.status_code != 200:
            print(f"   ❌ 失败! 状态码: {response.status_code}")
            print(f"   {response.text[:200]}")
            return False
        
        event_count = 0
        print("   ✅ SSE 连接成功，正在接收事件...")
        
        for line in response.iter_lines(decode_unicode=True):
            if line and line.startswith('data: '):
                event_count += 1
                try:
                    evt = json.loads(line[6:])
                    t = evt.get('type', '?')
                    preview = str(evt.get('content', evt.get('display_name', '')))[:60]
                    print(f"   事件 #{event_count}: {t} {preview}")
                except:
                    pass
            if event_count >= 20:
                print(f"   (已收到 {event_count} 个事件，提前结束测试)")
                response.close()
                break
        
        print(f"   ✅ 共收到 {event_count} 个 SSE 事件")
        return event_count > 0
        
    except Exception as e:
        print(f"   ❌ 错误: {e}")
        return False

def main():
    print("=" * 50)
    print("  GongPei API 测试工具 (SSE)")
    print("=" * 50)
    print()
    
    if not test_health():
        print("\n❌ API 服务可能未启动！")
        print("请先运行: python main_web.py")
        return 1
    
    if not test_stream():
        print("\n❌ SSE 流式推送失败")
        return 1
    
    print()
    print("=" * 50)
    print("  ✅ API 测试全部通过！")
    print("=" * 50)
    print()
    print("访问仪表盘: http://localhost:9090")
    print()
    
    return 0

if __name__ == '__main__':
    sys.exit(main())
