"""
环境检查和测试脚本
用于验证项目是否可以正常启动
"""

import sys
import os
from pathlib import Path

def check_directory():
    print("=" * 50)
    print("  工珮 AGENT - 环境检查")
    print("=" * 50)
    print()
    
    current_dir = Path.cwd()
    print(f"当前目录: {current_dir}")
    print()
    
    if not (current_dir / "app" / "web" / "server.py").exists():
        print("❌ 错误: 未找到 app/web/server.py")
        print("   请确保在 GongPei-AGENT 根目录下运行此脚本")
        return False
    
    print("✅ 项目目录检查通过")
    return True

def check_dependencies():
    print()
    print("检查依赖...")
    
    required = ['dotenv', 'langchain', 'langchain_openai']
    missing = []
    
    for module in required:
        try:
            __import__(module.replace('-', '_'))
            print(f"  ✅ {module}")
        except ImportError:
            print(f"  ❌ {module}")
            missing.append(module)
    
    if missing:
        print()
        print(f"⚠️  缺少依赖: {', '.join(missing)}")
        print("   请运行: pip install -r requirements.txt")
        return False
    
    print("✅ 核心依赖已安装")
    return True

def check_env():
    print()
    print("检查配置文件...")
    
    if not Path(".env").exists():
        print("⚠️  未找到 .env 文件")
        if Path(".env.example").exists():
            print("   正在从 .env.example 创建...")
            import shutil
            shutil.copy(".env.example", ".env")
            print("   ✅ .env 文件已创建")
            print("   ⚠️  请编辑 .env 文件配置 OPENAI_API_KEY 等参数")
        else:
            print("   ❌ 也未找到 .env.example")
            return False
    else:
        print("✅ .env 文件已存在")
    
    return True

def test_module_import():
    print()
    print("测试模块导入...")
    
    try:
        sys.path.insert(0, str(Path.cwd()))
        from app.agent import SimpleAgent
        print("✅ app.agent 导入成功")
        return True
    except Exception as e:
        print(f"❌ 模块导入失败: {e}")
        return False

def main():
    print()
    
    checks = [check_directory, check_dependencies, check_env, test_module_import]
    for check in checks:
        if not check():
            print(f"\n❌ 环境检查失败")
            return 1
    
    print()
    print("=" * 50)
    print("  ✅ 环境检查全部通过！")
    print("=" * 50)
    print()
    print("  启动 Web 服务:")
    print("  python main_web.py --open")
    print()
    print("  或双击: start-dashboard.bat")
    print()
    
    return 0

if __name__ == '__main__':
    sys.exit(main())
