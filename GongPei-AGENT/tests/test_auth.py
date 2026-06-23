"""
资产授权验证模块测试

测试 is_authorized_asset 函数对各种资产格式的验证能力
"""


class TestExactDomainMatch:
    """测试精确域名匹配"""

    def test_exact_domain_match(self):
        """验证精确域名可以匹配成功"""
        from app.nodes.auth import is_authorized_asset

        authorized_assets = ["example.com", "test.edu.cn"]

        assert is_authorized_asset("example.com", authorized_assets) is True
        assert is_authorized_asset("test.edu.cn", authorized_assets) is True

    def test_exact_domain_no_match(self):
        """验证不匹配的精确域名返回False"""
        from app.nodes.auth import is_authorized_asset

        authorized_assets = ["example.com"]

        assert is_authorized_asset("other.com", authorized_assets) is False
        assert is_authorized_asset("notexample.com", authorized_assets) is False

    def test_exact_domain_case_insensitive(self):
        """验证域名匹配不区分大小写"""
        from app.nodes.auth import is_authorized_asset

        authorized_assets = ["Example.com"]

        assert is_authorized_asset("example.com", authorized_assets) is True
        assert is_authorized_asset("EXAMPLE.COM", authorized_assets) is True


class TestWildcardDomainMatch:
    """测试通配符域名匹配"""

    def test_wildcard_subdomain_match(self):
        """验证通配符可以匹配子域名"""
        from app.nodes.auth import is_authorized_asset

        authorized_assets = ["*.example.com"]

        assert is_authorized_asset("www.example.com", authorized_assets) is True
        assert is_authorized_asset("api.example.com", authorized_assets) is True
        assert is_authorized_asset("sub.api.example.com", authorized_assets) is True

    def test_wildcard_not_match_root_domain(self):
        """验证通配符不匹配根域名本身"""
        from app.nodes.auth import is_authorized_asset

        authorized_assets = ["*.example.com"]

        assert is_authorized_asset("example.com", authorized_assets) is False

    def test_wildcard_exact_domain_priority(self):
        """验证精确域名优先于通配符匹配"""
        from app.nodes.auth import is_authorized_asset

        authorized_assets = ["example.com", "*.example.com"]

        assert is_authorized_asset("example.com", authorized_assets) is True
        assert is_authorized_asset("www.example.com", authorized_assets) is True

    def test_wildcard_multi_level_subdomain(self):
        """验证通配符匹配多级子域名"""
        from app.nodes.auth import is_authorized_asset

        authorized_assets = ["*.edu.cn"]

        assert is_authorized_asset("www.pku.edu.cn", authorized_assets) is True
        assert is_authorized_asset("api.tsinghua.edu.cn", authorized_assets) is True


class TestIpAddressMatch:
    """测试IP地址匹配"""

    def test_exact_ip_match(self):
        """验证精确IP地址可以匹配成功"""
        from app.nodes.auth import is_authorized_asset

        authorized_assets = ["192.168.1.1", "10.0.0.1"]

        assert is_authorized_asset("192.168.1.1", authorized_assets) is True
        assert is_authorized_asset("10.0.0.1", authorized_assets) is True

    def test_exact_ip_no_match(self):
        """验证不匹配的IP地址返回False"""
        from app.nodes.auth import is_authorized_asset

        authorized_assets = ["192.168.1.1"]

        assert is_authorized_asset("192.168.1.2", authorized_assets) is False
        assert is_authorized_asset("10.0.0.1", authorized_assets) is False


class TestIpRangeMatch:
    """测试IP范围匹配（CIDR）"""

    def test_cidr_match_within_range(self):
        """验证CIDR范围内的IP可以匹配成功"""
        from app.nodes.auth import is_authorized_asset

        authorized_assets = ["192.168.1.0/24"]

        assert is_authorized_asset("192.168.1.1", authorized_assets) is True
        assert is_authorized_asset("192.168.1.100", authorized_assets) is True
        assert is_authorized_asset("192.168.1.255", authorized_assets) is True

    def test_cidr_no_match_outside_range(self):
        """验证CIDR范围外的IP返回False"""
        from app.nodes.auth import is_authorized_asset

        authorized_assets = ["192.168.1.0/24"]

        assert is_authorized_asset("192.168.2.1", authorized_assets) is False
        assert is_authorized_asset("10.0.0.1", authorized_assets) is False

    def test_cidr_different_prefix_lengths(self):
        """验证不同前缀长度的CIDR"""
        from app.nodes.auth import is_authorized_asset

        authorized_assets = ["10.0.0.0/8", "172.16.0.0/12"]

        assert is_authorized_asset("10.1.2.3", authorized_assets) is True
        assert is_authorized_asset("10.255.255.255", authorized_assets) is True
        assert is_authorized_asset("172.16.0.1", authorized_assets) is True
        assert is_authorized_asset("172.31.255.255", authorized_assets) is True
        assert is_authorized_asset("172.32.0.1", authorized_assets) is False


class TestMixedAssetTypes:
    """测试混合资产类型"""

    def test_mixed_assets_all_types(self):
        """验证混合资产列表中各种类型都能正确匹配"""
        from app.nodes.auth import is_authorized_asset

        authorized_assets = [
            "example.com",
            "*.test.com",
            "192.168.1.1",
            "10.0.0.0/24",
        ]

        assert is_authorized_asset("example.com", authorized_assets) is True
        assert is_authorized_asset("www.test.com", authorized_assets) is True
        assert is_authorized_asset("192.168.1.1", authorized_assets) is True
        assert is_authorized_asset("10.0.0.50", authorized_assets) is True

    def test_mixed_assets_unauthorized(self):
        """验证混合资产列表中未授权资产返回False"""
        from app.nodes.auth import is_authorized_asset

        authorized_assets = [
            "example.com",
            "*.test.com",
            "192.168.1.1",
            "10.0.0.0/24",
        ]

        assert is_authorized_asset("other.com", authorized_assets) is False
        assert is_authorized_asset("www.other.com", authorized_assets) is False
        assert is_authorized_asset("192.168.2.1", authorized_assets) is False
        assert is_authorized_asset("172.16.0.1", authorized_assets) is False


class TestEdgeCases:
    """测试边界情况"""

    def test_empty_authorized_list(self):
        """验证空授权列表对所有资产返回False"""
        from app.nodes.auth import is_authorized_asset

        assert is_authorized_asset("example.com", []) is False
        assert is_authorized_asset("192.168.1.1", []) is False

    def test_invalid_ip_address(self):
        """验证无效IP地址返回False"""
        from app.nodes.auth import is_authorized_asset

        authorized_assets = ["192.168.1.0/24"]

        assert is_authorized_asset("invalid.ip.address", authorized_assets) is False
        assert is_authorized_asset("256.256.256.256", authorized_assets) is False

    def test_domain_with_port(self):
        """验证带端口的域名可以匹配（端口剥离后匹配主机名）"""
        from app.nodes.auth import is_authorized_asset

        authorized_assets = ["example.com"]

        assert is_authorized_asset("example.com:8080", authorized_assets) is True

    def test_ip_with_port(self):
        """验证带端口的IP可以匹配（端口剥离后匹配IP地址）"""
        from app.nodes.auth import is_authorized_asset

        authorized_assets = ["192.168.1.1"]

        assert is_authorized_asset("192.168.1.1:8080", authorized_assets) is True

    def test_whitespace_handling(self):
        """验证资产前后空格处理"""
        from app.nodes.auth import is_authorized_asset

        authorized_assets = ["example.com", "  test.com  "]

        assert is_authorized_asset(" example.com ", authorized_assets) is True
        assert is_authorized_asset("test.com", authorized_assets) is True

    def test_ipv6_address(self):
        """验证IPv6地址匹配"""
        from app.nodes.auth import is_authorized_asset

        authorized_assets = ["::1", "2001:db8::/32"]

        assert is_authorized_asset("::1", authorized_assets) is True
        assert is_authorized_asset("2001:db8::1", authorized_assets) is True
        assert is_authorized_asset("2001:db8:0:0:0:0:0:100", authorized_assets) is True


class TestAssetTypeDetection:
    """测试资产类型检测功能"""

    def test_detect_domain_type(self):
        """验证域名类型检测"""
        from app.nodes.auth import detect_asset_type, AssetType

        assert detect_asset_type("example.com") == AssetType.DOMAIN
        assert detect_asset_type("www.example.com") == AssetType.DOMAIN
        assert detect_asset_type("*.example.com") == AssetType.WILDCARD_DOMAIN

    def test_detect_ip_type(self):
        """验证IP类型检测"""
        from app.nodes.auth import detect_asset_type, AssetType

        assert detect_asset_type("192.168.1.1") == AssetType.IP
        assert detect_asset_type("10.0.0.1") == AssetType.IP

    def test_detect_cidr_type(self):
        """验证CIDR类型检测"""
        from app.nodes.auth import detect_asset_type, AssetType

        assert detect_asset_type("192.168.1.0/24") == AssetType.CIDR
        assert detect_asset_type("10.0.0.0/8") == AssetType.CIDR

    def test_detect_invalid_type(self):
        """验证无效类型检测"""
        from app.nodes.auth import detect_asset_type, AssetType

        assert detect_asset_type("invalid asset") == AssetType.INVALID
        assert detect_asset_type("") == AssetType.INVALID


class TestStripPort:
    """测试端口剥离函数"""

    def test_ipv4_with_port(self):
        """验证IPv4:端口格式剥离端口后返回纯IP"""
        from app.nodes.auth import _strip_port

        assert _strip_port("120.27.240.129:8081") == "120.27.240.129"

    def test_domain_with_port(self):
        """验证域名:端口格式剥离端口后返回纯域名"""
        from app.nodes.auth import _strip_port

        assert _strip_port("example.com:8080") == "example.com"

    def test_ipv6_bracket_with_port(self):
        """验证[IPv6]:端口格式剥离端口后返回纯IPv6地址"""
        from app.nodes.auth import _strip_port

        assert _strip_port("[::1]:8080") == "::1"

    def test_pure_ipv6_no_port(self):
        """验证纯IPv6地址不含端口时保持不变"""
        from app.nodes.auth import _strip_port

        assert _strip_port("::1") == "::1"
        assert _strip_port("2001:db8::1") == "2001:db8::1"

    def test_pure_ipv4_no_port(self):
        """验证纯IPv4地址不含端口时保持不变"""
        from app.nodes.auth import _strip_port

        assert _strip_port("192.168.1.1") == "192.168.1.1"

    def test_pure_domain_no_port(self):
        """验证纯域名不含端口时保持不变"""
        from app.nodes.auth import _strip_port

        assert _strip_port("example.com") == "example.com"

    def test_cidr_no_strip(self):
        """验证CIDR格式不受端口剥离影响"""
        from app.nodes.auth import _strip_port

        assert _strip_port("192.168.1.0/24") == "192.168.1.0/24"

    def test_whitespace_handling(self):
        """验证前后空格被正确处理"""
        from app.nodes.auth import _strip_port

        assert _strip_port("  192.168.1.1:8080  ") == "192.168.1.1"


class TestPortAwareAuthorization:
    """测试端口感知的授权匹配"""

    def test_ip_with_port_matches_authorized_ip(self):
        """验证IP:端口可以匹配授权列表中的纯IP"""
        from app.nodes.auth import is_authorized_asset

        authorized_assets = ["120.27.240.129"]

        assert is_authorized_asset("120.27.240.129:8081", authorized_assets) is True

    def test_ip_with_port_matches_cidr(self):
        """验证IP:端口可以匹配授权列表中的CIDR范围"""
        from app.nodes.auth import is_authorized_asset

        authorized_assets = ["192.168.1.0/24"]

        assert is_authorized_asset("192.168.1.100:8080", authorized_assets) is True

    def test_domain_with_port_matches_wildcard(self):
        """验证域名:端口可以匹配授权列表中的通配符域名"""
        from app.nodes.auth import is_authorized_asset

        authorized_assets = ["*.example.com"]

        assert is_authorized_asset("api.example.com:443", authorized_assets) is True

    def test_ip_with_port_no_match_different_ip(self):
        """验证IP:端口不匹配不同的授权IP"""
        from app.nodes.auth import is_authorized_asset

        authorized_assets = ["192.168.1.1"]

        assert is_authorized_asset("192.168.1.2:8080", authorized_assets) is False

    def test_authorized_ip_with_port_matches_target_ip(self):
        """验证授权列表中IP:端口格式也能正确匹配纯IP目标"""
        from app.nodes.auth import is_authorized_asset

        authorized_assets = ["192.168.1.1:8080"]

        assert is_authorized_asset("192.168.1.1", authorized_assets) is True
