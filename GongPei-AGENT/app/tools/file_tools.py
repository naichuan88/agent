"""
文件操作工具模块
提供文件读写功能，包含完善的异常处理和类型注解
"""


def write_file(file_path: str, content: str) -> str:
    """
    写入内容到指定文件
    
    参数:
        file_path: 文件路径（绝对路径或相对路径）
        content: 要写入的文件内容
    
    返回:
        成功消息字符串
    
    异常:
        PermissionError: 当权限不足时抛出
        IOError: 当文件写入失败时抛出
    """
    try:
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
        return f"文件写入成功: {file_path}"
    except PermissionError:
        raise PermissionError(f"权限不足，无法写入文件: {file_path}")
    except IOError as e:
        raise IOError(f"文件写入失败: {file_path}, 错误: {e}")


def read_file(file_path: str) -> str:
    """
    读取指定文件的内容
    
    参数:
        file_path: 文件路径（绝对路径或相对路径）
    
    返回:
        文件内容字符串
    
    异常:
        FileNotFoundError: 当文件不存在时抛出
        PermissionError: 当权限不足时抛出
        IOError: 当文件读取失败时抛出
    """
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        raise FileNotFoundError(f"文件不存在: {file_path}")
    except PermissionError:
        raise PermissionError(f"权限不足，无法读取文件: {file_path}")
    except IOError as e:
        raise IOError(f"文件读取失败: {file_path}, 错误: {e}")
