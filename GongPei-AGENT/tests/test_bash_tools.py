"""
命令行执行工具的单元测试
测试 execute_command、is_dangerous_command、request_authorization 函数的各种场景
"""

from unittest.mock import patch
import pytest
from app.tools import bash_tools


class TestExecuteCommand:
    """测试 execute_command 函数"""

    def test_execute_normal_command_success(self):
        """测试成功执行普通命令"""
        # Given: 准备一个简单的系统命令
        command = "echo hello"

        # When: 调用 execute_command 执行命令
        result = bash_tools.execute_command(command)

        # Then: 应该返回命令的输出结果
        assert "hello" in result

    def test_execute_command_with_error(self):
        """测试执行失败的命令"""
        # Given: 准备一个不存在的命令
        command = "nonexistent_command_12345"

        # When: 调用 execute_command 执行命令
        # Then: 应该抛出异常或返回错误信息
        with pytest.raises(Exception):
            bash_tools.execute_command(command)

    def test_execute_command_with_multiline_output(self):
        """测试执行返回多行输出的命令"""
        # Given: 准备一个返回多行输出的命令
        command = "echo line1 && echo line2"

        # When: 调用 execute_command 执行命令
        result = bash_tools.execute_command(command)

        # Then: 应该包含所有输出行
        assert "line1" in result
        assert "line2" in result


class TestIsDangerousCommand:
    """测试 is_dangerous_command 函数"""

    def test_identify_rm_command(self):
        """测试识别 rm 删除命令"""
        # Given: 准备包含 rm 的命令
        command = "rm test.txt"

        # When: 调用 is_dangerous_command 检查命令
        result = bash_tools.is_dangerous_command(command)

        # Then: 应该识别为危险命令
        assert result is True

    def test_identify_format_command(self):
        """测试识别 format 格式化命令"""
        # Given: 准备包含 format 的命令
        command = "format c:"

        # When: 调用 is_dangerous_command 检查命令
        result = bash_tools.is_dangerous_command(command)

        # Then: 应该识别为危险命令
        assert result is True

    def test_identify_shutdown_command(self):
        """测试识别 shutdown 关机命令"""
        # Given: 准备包含 shutdown 的命令
        command = "shutdown /s"

        # When: 调用 is_dangerous_command 检查命令
        result = bash_tools.is_dangerous_command(command)

        # Then: 应该识别为危险命令
        assert result is True

    def test_identify_normal_command(self):
        """测试识别普通安全命令"""
        # Given: 准备普通的安全命令
        command = "ls -la"

        # When: 调用 is_dangerous_command 检查命令
        result = bash_tools.is_dangerous_command(command)

        # Then: 应该识别为安全命令
        assert result is False

    def test_identify_chmod_777_command(self):
        """测试识别 chmod 777 权限修改命令"""
        # Given: 准备包含 chmod 777 的命令
        command = "chmod 777 file.txt"

        # When: 调用 is_dangerous_command 检查命令
        result = bash_tools.is_dangerous_command(command)

        # Then: 应该识别为危险命令
        assert result is True

    def test_identify_dd_command(self):
        """测试识别 dd 磁盘操作命令"""
        # Given: 准备包含 dd 的命令
        command = "dd if=/dev/zero of=/dev/sda"

        # When: 调用 is_dangerous_command 检查命令
        result = bash_tools.is_dangerous_command(command)

        # Then: 应该识别为危险命令
        assert result is True

    def test_identify_powershell_remove_item(self):
        """测试识别 PowerShell Remove-Item 删除命令"""
        # Given: 准备 PowerShell Remove-Item 命令
        command = 'powershell -Command "Remove-Item text.txt -Force"'

        # When: 调用 is_dangerous_command 检查命令
        result = bash_tools.is_dangerous_command(command)

        # Then: 应该识别为危险命令
        assert result is True

    def test_identify_powershell_delete_item(self):
        """测试识别 PowerShell Delete-Item 删除命令"""
        # Given: 准备 PowerShell Delete-Item 命令
        command = 'powershell -Command "Delete-Item test.txt"'

        # When: 调用 is_dangerous_command 检查命令
        result = bash_tools.is_dangerous_command(command)

        # Then: 应该识别为危险命令
        assert result is True

    def test_identify_rmdir_command(self):
        """测试识别 rmdir 删除目录命令"""
        # Given: 准备 rmdir 命令
        command = "rmdir test_dir"

        # When: 调用 is_dangerous_command 检查命令
        result = bash_tools.is_dangerous_command(command)

        # Then: 应该识别为危险命令
        assert result is True

    def test_identify_rd_command(self):
        """测试识别 rd Windows删除目录命令"""
        # Given: 准备 rd 命令
        command = "rd /s test_dir"

        # When: 调用 is_dangerous_command 检查命令
        result = bash_tools.is_dangerous_command(command)

        # Then: 应该识别为危险命令
        assert result is True

    def test_identify_command_with_dangerous_keyword_in_path(self):
        """测试包含危险关键词但实际安全的命令（如路径中包含关键词）"""
        # Given: 准备路径中包含关键词但实际安全的命令
        command = "cat /var/log/format.log"

        # When: 调用 is_dangerous_command 检查命令
        result = bash_tools.is_dangerous_command(command)

        # Then: 应该识别为危险命令（保守策略，宁可误报）
        assert result is True


class TestRequestAuthorization:
    """测试 request_authorization 函数"""

    @patch('builtins.input', return_value='y')
    def test_user_approves_dangerous_command(self, mock_input):
        """测试用户批准执行危险命令"""
        # Given: 准备一个危险命令
        command = "rm test.txt"

        # When: 调用 request_authorization 请求授权，用户输入 y
        result = bash_tools.request_authorization(command)

        # Then: 应该返回 True 表示授权通过
        assert result is True

    @patch('builtins.input', return_value='n')
    def test_user_rejects_dangerous_command(self, mock_input):
        """测试用户拒绝执行危险命令"""
        # Given: 准备一个危险命令
        command = "rm test.txt"

        # When: 调用 request_authorization 请求授权，用户输入 n
        result = bash_tools.request_authorization(command)

        # Then: 应该返回 False 表示授权被拒绝
        assert result is False

    @patch('builtins.input', side_effect=['invalid', 'y'])
    def test_user_inputs_invalid_then_valid(self, mock_input):
        """测试用户输入无效选项后输入有效选项"""
        # Given: 准备一个危险命令
        command = "rm test.txt"

        # When: 调用 request_authorization 请求授权，用户先输入无效值，再输入 y
        result = bash_tools.request_authorization(command)

        # Then: 应该最终返回 True 表示授权通过
        assert result is True

    @patch('builtins.input', return_value='Y')
    def test_user_approves_with_uppercase(self, mock_input):
        """测试用户使用大写 Y 批准"""
        # Given: 准备一个危险命令
        command = "rm test.txt"

        # When: 调用 request_authorization 请求授权，用户输入大写 Y
        result = bash_tools.request_authorization(command)

        # Then: 应该返回 True 表示授权通过
        assert result is True

    @patch('builtins.input', return_value='N')
    def test_user_rejects_with_uppercase(self, mock_input):
        """测试用户使用大写 N 拒绝"""
        # Given: 准备一个危险命令
        command = "rm test.txt"

        # When: 调用 request_authorization 请求授权，用户输入大写 N
        result = bash_tools.request_authorization(command)

        # Then: 应该返回 False 表示授权被拒绝
        assert result is False


class TestIntegration:
    """集成测试：测试危险命令检测与授权流程的组合"""

    @patch('builtins.input', return_value='y')
    @patch('app.tools.bash_tools.execute_command')
    def test_dangerous_command_with_authorization_approved(self, mock_execute, mock_input):
        """测试危险命令在授权通过后执行"""
        # Given: 准备一个危险命令
        command = "rm test.txt"
        mock_execute.return_value = "命令执行成功"

        # When: 检测到危险命令并请求授权，用户批准
        if bash_tools.is_dangerous_command(command):
            authorized = bash_tools.request_authorization(command)
            if authorized:
                bash_tools.execute_command(command)
            else:
                pass
        else:
            bash_tools.execute_command(command)

        # Then: 应该执行命令并返回结果
        assert authorized is True
        mock_execute.assert_called_once_with(command)

    @patch('builtins.input', return_value='n')
    def test_dangerous_command_with_authorization_rejected(self, mock_input):
        """测试危险命令在授权被拒绝后不执行"""
        # Given: 准备一个危险命令
        command = "rm test.txt"

        # When: 检测到危险命令并请求授权，用户拒绝
        if bash_tools.is_dangerous_command(command):
            authorized = bash_tools.request_authorization(command)
            if authorized:
                result = "执行命令"
            else:
                result = "用户拒绝执行"
        else:
            result = "执行命令"

        # Then: 应该返回拒绝消息
        assert result == "用户拒绝执行"

    def test_normal_command_executes_directly(self):
        """测试普通命令直接执行无需授权"""
        # Given: 准备一个普通命令
        command = "echo hello"

        # When: 检测命令是否危险
        is_dangerous = bash_tools.is_dangerous_command(command)

        # Then: 应该识别为安全命令，无需授权
        assert is_dangerous is False
