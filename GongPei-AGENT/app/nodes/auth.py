"""
资产授权验证模块

提供资产授权校验功能，支持域名、IP地址、CIDR范围等多种资产格式
"""

import ipaddress
import re
from enum import Enum


class AssetType(Enum):
    """资产类型枚举"""

    DOMAIN = "domain"
    WILDCARD_DOMAIN = "wildcard_domain"
    IP = "ip"
    CIDR = "cidr"
    INVALID = "invalid"


def detect_asset_type(asset: str) -> AssetType:
    """
    检测资产类型

    参数:
        asset: 资产字符串

    返回:
        AssetType 枚举值
    """
    asset = asset.strip()

    if not asset:
        return AssetType.INVALID

    if asset.startswith("*."):
        remaining = asset[2:]
        if _is_valid_domain(remaining):
            return AssetType.WILDCARD_DOMAIN
        return AssetType.INVALID

    if "/" in asset:
        try:
            ipaddress.ip_network(asset, strict=False)
            return AssetType.CIDR
        except ValueError:
            return AssetType.INVALID

    try:
        ipaddress.ip_address(asset)
        return AssetType.IP
    except ValueError:
        pass

    if _is_valid_domain(asset):
        return AssetType.DOMAIN

    return AssetType.INVALID


def _is_valid_domain(domain: str) -> bool:
    """
    验证是否为有效域名

    参数:
        domain: 域名字符串

    返回:
        True 如果是有效域名，否则 False
    """
    if not domain or len(domain) > 253:
        return False

    domain_pattern = r"^(?=.{1,253}$)(?!-)[A-Za-z0-9-]{1,63}(?<!-)(\.[A-Za-z0-9-]{1,63}(?<!-))*$"

    return bool(re.match(domain_pattern, domain))


def _strip_port(asset: str) -> str:
    """
    去除资产字符串中的端口号

    处理以下格式：
        120.27.240.129:8081 → 120.27.240.129
        example.com:8080 → example.com
        [::1]:8080 → ::1
        ::1 → ::1（纯IPv6保持不变）
        192.168.1.0/24 → 192.168.1.0/24（CIDR保持不变）

    参数:
        asset: 资产字符串（可能包含端口）

    返回:
        去除端口后的资产字符串
    """
    asset = asset.strip()
    if asset.startswith("["):
        bracket_end = asset.find("]")
        if bracket_end != -1:
            return asset[1:bracket_end]
        return asset
    try:
        ipaddress.ip_address(asset)
        return asset
    except ValueError:
        pass
    if ":" in asset and "/" not in asset:
        return asset.split(":", 1)[0]
    return asset


def is_authorized_asset(targetAsset: str, authorizedAssets: list[str]) -> bool:
    """
    验证目标资产是否在授权范围内

    支持目标资产带端口号（如 192.168.1.1:8080），
    匹配时自动剥离端口，按主机名/IP进行授权校验。

    参数:
        targetAsset: 目标资产（域名、IP、IP:端口、域名:端口、URL等）
        authorizedAssets: 授权资产列表

    返回:
        True 如果资产已授权，否则 False
    """
    targetAsset = targetAsset.strip()

    if not targetAsset or not authorizedAssets:
        return False

    targetNoPort = _strip_port(targetAsset)
    targetLower = targetNoPort.lower()

    for authorizedAsset in authorizedAssets:
        authorizedAsset = authorizedAsset.strip()

        if not authorizedAsset:
            continue

        authorizedNoPort = _strip_port(authorizedAsset)
        authorizedLower = authorizedNoPort.lower()

        if _match_exact_domain(targetLower, authorizedLower):
            return True

        if _match_wildcard_domain(targetLower, authorizedLower):
            return True

        if _match_ip_address(targetNoPort, authorizedNoPort):
            return True

        if _match_cidr_range(targetNoPort, authorizedNoPort):
            return True

    return False


def _match_exact_domain(target: str, authorized: str) -> bool:
    """
    精确域名匹配

    参数:
        target: 目标域名（已转小写）
        authorized: 授权域名（已转小写）

    返回:
        True 如果匹配成功，否则 False
    """
    authorizedType = detect_asset_type(authorized)
    if authorizedType != AssetType.DOMAIN:
        return False

    targetType = detect_asset_type(target)
    if targetType != AssetType.DOMAIN:
        return False

    return target == authorized


def _match_wildcard_domain(target: str, authorized: str) -> bool:
    """
    通配符域名匹配

    参数:
        target: 目标域名（已转小写）
        authorized: 授权域名（已转小写）

    返回:
        True 如果匹配成功，否则 False
    """
    if not authorized.startswith("*."):
        return False

    targetType = detect_asset_type(target)
    if targetType != AssetType.DOMAIN:
        return False

    suffix = authorized[2:]

    return target.endswith("." + suffix)


def _match_ip_address(target: str, authorized: str) -> bool:
    """
    IP地址精确匹配

    参数:
        target: 目标资产
        authorized: 授权资产

    返回:
        True 如果匹配成功，否则 False
    """
    try:
        targetIp = ipaddress.ip_address(target)
        authorizedIp = ipaddress.ip_address(authorized)
        return targetIp == authorizedIp
    except ValueError:
        return False


def _match_cidr_range(target: str, authorized: str) -> bool:
    """
    CIDR范围匹配

    参数:
        target: 目标资产
        authorized: 授权资产（CIDR格式）

    返回:
        True 如果目标IP在CIDR范围内，否则 False
    """
    try:
        targetIp = ipaddress.ip_address(target)
        network = ipaddress.ip_network(authorized, strict=False)
        return targetIp in network
    except ValueError:
        return False
