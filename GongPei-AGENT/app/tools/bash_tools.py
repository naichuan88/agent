"""
命令行执行工具模块
提供安全的命令执行功能，包含危险命令检测和授权机制
"""

import re
import shlex
import subprocess


def execute_command(command: str, timeout: int = 30) -> str:
    """
    执行系统命令并返回结果
    
    参数:
        command: 要执行的系统命令字符串
        timeout: 命令执行超时时间（秒），默认30秒
    
    返回:
        命令执行的标准输出内容
    
    异常:
        FileNotFoundError: 当命令不存在时抛出
        PermissionError: 当权限不足时抛出
        subprocess.TimeoutExpired: 当命令执行超时时抛出
        Exception: 当命令执行失败时抛出
    """
    try:
        # shell=True 支持管道/重定向等复杂命令（渗透测试必需）
        # 安全防护由 is_dangerous_command + request_authorization 双层保障
        if len(command) > 10000:
            raise Exception(f"命令过长（{len(command)}字符），已拒绝执行")

        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout,
            encoding='utf-8',
            errors='replace'
        )
        
        if result.returncode != 0:
            error_msg = result.stderr.strip() if result.stderr else f"命令执行失败，返回码: {result.returncode}"
            raise Exception(error_msg)
        
        return result.stdout.strip()
        
    except subprocess.TimeoutExpired:
        raise Exception(f"命令执行超时（超过 {timeout} 秒）")
    except FileNotFoundError:
        raise FileNotFoundError(f"命令不存在: {command}")
    except PermissionError:
        raise PermissionError(f"权限不足，无法执行命令: {command}")
    except Exception as e:
        if isinstance(e, (FileNotFoundError, PermissionError)):
            raise
        raise Exception(f"命令执行异常: {str(e)}")


def is_dangerous_command(command: str) -> bool:
    """
    检测命令是否为危险命令
    
    参数:
        command: 要检测的命令字符串
    
    返回:
        True 表示危险命令，False 表示安全命令
    
    说明:
        危险命令关键词包括：
        - rm: 删除文件/目录
        - del: Windows删除命令
        - format: 格式化磁盘
        - shutdown: 关机命令
        - reboot: 重启命令
        - fdisk: 磁盘分区工具
        - mkfs: 创建文件系统
        - dd: 磁盘复制工具
        - chmod 777: 危险权限设置
        - chown: 修改文件所有者
        - Remove-Item: PowerShell删除命令
        - Delete-Item: PowerShell删除命令
        - rmdir: 删除目录
        - rd: Windows删除目录命令
    """
    dangerous_keywords = [
        r'\brm\b',
        r'\bdel\b',
        r'\bformat\b',
        r'\bshutdown\b',
        r'\breboot\b',
        r'\bfdisk\b',
        r'\bmkfs\b',
        r'\bdd\b',
        r'chmod\s+777',
        r'\bchown\b',
        r'\brmdir\b',
        r'\brd\b',
        r'Remove-Item',
        r'Delete-Item',
        r'\bRemove\b.*-Item',
    ]
    
    command_lower = command.lower()
    
    for pattern in dangerous_keywords:
        if re.search(pattern, command_lower, re.IGNORECASE):
            return True
    
    return False


def request_authorization(command: str) -> bool:
    """
    请求用户授权执行危险命令
    
    参数:
        command: 待授权的危险命令字符串
    
    返回:
        True 表示授权通过，False 表示授权被拒绝
    
    说明:
        在CLI显示授权确认界面，包括：
        - 待执行命令
        - 潜在风险说明
        - 授权选项（y执行/n取消）
    """
    print("\n" + "="*60)
    print("⚠️  危险命令授权确认")
    print("="*60)
    print(f"待执行命令: {command}")
    print("\n潜在风险:")
    print("  • 该命令可能会对系统造成不可逆的损害")
    print("  • 可能会导致数据丢失或系统不稳定")
    print("  • 建议在确认命令安全后再执行")
    print("\n授权选项:")
    print("  [y] 执行命令")
    print("  [n] 取消执行")
    print("="*60)
    
    while True:
        try:
            user_input = input("请输入您的选择 (y/n): ").strip().lower()
            
            if user_input in ['y', 'yes']:
                print("✓ 授权通过，准备执行命令...")
                return True
            elif user_input in ['n', 'no']:
                print("✗ 授权被拒绝，取消执行命令。")
                return False
            else:
                print("⚠️  无效输入，请输入 'y' 或 'n'")
        except KeyboardInterrupt:
            print("\n✗ 用户中断操作，授权被拒绝。")
            return False
        except EOFError:
            print("\n✗ 输入异常，授权被拒绝。")
            return False
