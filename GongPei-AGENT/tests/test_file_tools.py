"""
文件操作工具的单元测试
测试 write_file 和 read_file 函数的各种场景
"""

import os
import tempfile
import pytest
from app.tools.file_tools import write_file, read_file


class TestWriteFile:
    """测试 write_file 函数"""

    def test_write_file_success(self):
        """测试成功写入文件"""
        # Given: 准备一个临时文件路径和测试内容
        with tempfile.TemporaryDirectory() as temp_dir:
            file_path = os.path.join(temp_dir, "test_write.txt")
            content = "这是测试内容\n第二行内容"

            # When: 调用 write_file 写入文件
            result = write_file(file_path, content)

            # Then: 应该返回成功消息，且文件内容正确
            assert result == f"文件写入成功: {file_path}"
            assert os.path.exists(file_path)
            with open(file_path, "r", encoding="utf-8") as f:
                assert f.read() == content

    def test_write_file_permission_denied(self):
        """测试权限不足时的错误处理"""
        # Given: 准备一个只读目录
        with tempfile.TemporaryDirectory() as temp_dir:
            file_path = os.path.join(temp_dir, "readonly.txt")
            
            # 创建文件并设置为只读
            with open(file_path, "w", encoding="utf-8") as f:
                f.write("原始内容")
            os.chmod(file_path, 0o444)  # 只读权限

            # When: 尝试写入只读文件
            # Then: 应该抛出 PermissionError
            with pytest.raises(PermissionError):
                write_file(file_path, "新内容")


class TestReadFile:
    """测试 read_file 函数"""

    def test_read_file_success(self):
        """测试成功读取文件"""
        # Given: 准备一个包含内容的临时文件
        with tempfile.TemporaryDirectory() as temp_dir:
            file_path = os.path.join(temp_dir, "test_read.txt")
            content = "测试内容\n第二行"

            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)

            # When: 调用 read_file 读取文件
            result = read_file(file_path)

            # Then: 应该返回正确的文件内容
            assert result == content

    def test_read_file_not_found(self):
        """测试文件不存在时的错误处理"""
        # Given: 准备一个不存在的文件路径
        file_path = "/nonexistent/path/to/file.txt"

        # When: 尝试读取不存在的文件
        # Then: 应该抛出 FileNotFoundError
        with pytest.raises(FileNotFoundError):
            read_file(file_path)
