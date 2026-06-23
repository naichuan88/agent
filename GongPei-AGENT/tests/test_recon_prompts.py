"""
资产类型检测测试模块

测试 recon_planner 模块中的资产类型检测函数
"""

from app.nodes.recon_planner import (
    is_domain_asset,
    is_ip_asset,
)


class TestAssetTypeDetection:
    """测试资产类型判断函数"""

    def test_is_domain_asset_with_valid_domain(self):
        """
        Given: 有效的域名
        When: 调用 is_domain_asset
        Then: 返回 True
        """
        assert is_domain_asset("example.com") is True
        assert is_domain_asset("sub.example.com") is True
        assert is_domain_asset("test.edu.cn") is True

    def test_is_domain_asset_with_ip(self):
        """
        Given: IP地址
        When: 调用 is_domain_asset
        Then: 返回 False
        """
        assert is_domain_asset("192.168.1.1") is False
        assert is_domain_asset("10.0.0.1") is False

    def test_is_domain_asset_with_invalid_string(self):
        """
        Given: 无效字符串
        When: 调用 is_domain_asset
        Then: 返回 False
        """
        assert is_domain_asset("invalid") is False
        assert is_domain_asset("") is False

    def test_is_ip_asset_with_valid_ip(self):
        """
        Given: 有效的IP地址
        When: 调用 is_ip_asset
        Then: 返回 True
        """
        assert is_ip_asset("192.168.1.1") is True
        assert is_ip_asset("10.0.0.1") is True
        assert is_ip_asset("127.0.0.1") is True

    def test_is_ip_asset_with_domain(self):
        """
        Given: 域名
        When: 调用 is_ip_asset
        Then: 返回 False
        """
        assert is_ip_asset("example.com") is False
        assert is_ip_asset("test.edu.cn") is False

    def test_is_ip_asset_with_invalid_string(self):
        """
        Given: 无效字符串
        When: 调用 is_ip_asset
        Then: 返回 False
        """
        assert is_ip_asset("invalid") is False
        assert is_ip_asset("") is False
