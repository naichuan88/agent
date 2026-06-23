"""
网页源码抓取工具 - 基于 curl 命令

用于 Agent 信息收集阶段，抓取目标网页源码并提取关键信息。
支持速率控制、超时设置、自定义请求头等参数。

使用方法:
    from app.tools.web_fetcher import WebFetcher

    # 基本用法
    fetcher = WebFetcher()
    result = fetcher.fetch('https://example.com')
    print(result.title)
    print(result.status_code)

    # 自定义参数
    result = fetcher.fetch(
        url='https://example.com',
        timeout=15,
        delay=2,
        user_agent='Mozilla/5.0 ...',
        follow_redirects=True,
        max_redirects=5,
    )

    # 批量抓取
    results = fetcher.fetch_batch(
        urls=['https://a.com', 'https://b.com'],
        delay=1,
    )

    # 提取页面关键信息
    info = fetcher.extract_info(result)
    print(info['title'])
    print(info['meta_tags'])
    print(info['links'])

依赖:
    - curl 命令行工具（Windows 10+ 自带）
    - 无需额外 Python 库

注意事项:
    - 本工具仅用于授权范围内的信息收集
    - 速率控制参数 delay 用于避免对目标造成过大请求压力
    - 超时参数 timeout 同时控制连接超时和总超时
"""

import subprocess
import re
import time
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class FetchResult:
    """网页抓取结果"""
    url: str = ""
    status_code: int = 0
    content_type: str = ""
    title: str = ""
    body: str = ""
    headers: dict = field(default_factory=dict)
    redirect_url: str = ""
    elapsed: float = 0.0
    success: bool = False
    error: str = ""
    command: str = ""

    def to_dict(self) -> dict:
        return {
            "url": self.url,
            "status_code": self.status_code,
            "content_type": self.content_type,
            "title": self.title,
            "body": self.body,
            "headers": self.headers,
            "redirect_url": self.redirect_url,
            "elapsed": self.elapsed,
            "success": self.success,
            "error": self.error,
            "command": self.command,
        }


class WebFetcher:
    """基于 curl 的网页源码抓取工具"""

    def __init__(self, timeout: int = 10, delay: float = 0,
                 user_agent: str = "", follow_redirects: bool = True,
                 max_redirects: int = 5, verify_ssl: bool = False):
        """
        初始化抓取器

        参数:
            timeout: 请求超时时间（秒），默认 10
            delay: 每次请求之间的间隔时间（秒），默认 0（无延迟）
            user_agent: 自定义 User-Agent，默认使用 Chrome UA
            follow_redirects: 是否跟随重定向，默认 True
            max_redirects: 最大重定向次数，默认 5
            verify_ssl: 是否验证 SSL 证书，默认 False（渗透测试常遇自签名证书）
        """
        self.timeout = timeout
        self.delay = delay
        self.user_agent = user_agent or (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/125.0.0.0 Safari/537.36"
        )
        self.follow_redirects = follow_redirects
        self.max_redirects = max_redirects
        self.verify_ssl = verify_ssl
        self._last_request_time = 0.0

    def fetch(self, url: str, timeout: Optional[int] = None,
              delay: Optional[float] = None, user_agent: Optional[str] = None,
              follow_redirects: Optional[bool] = None,
              extra_headers: Optional[dict] = None,
              method: str = "GET") -> FetchResult:
        """
        抓取单个网页源码

        参数:
            url: 目标 URL（必须包含协议前缀 http:// 或 https://）
            timeout: 本次请求超时（秒），覆盖默认值
            delay: 本次请求前的等待时间（秒），覆盖默认值
            user_agent: 本次请求的 User-Agent，覆盖默认值
            follow_redirects: 是否跟随重定向，覆盖默认值
            extra_headers: 额外的 HTTP 请求头，如 {"X-Custom": "value"}
            method: HTTP 方法，默认 GET，支持 GET/POST/HEAD

        返回:
            FetchResult 对象，包含状态码、标题、源码、响应头等

        示例:
            fetcher = WebFetcher(timeout=15, delay=2)
            result = fetcher.fetch('https://example.com')
            if result.success:
                print(result.title)
                print(result.body[:500])
        """
        _timeout = timeout if timeout is not None else self.timeout
        _delay = delay if delay is not None else self.delay
        _ua = user_agent or self.user_agent
        _follow = follow_redirects if follow_redirects is not None else self.follow_redirects

        result = FetchResult(url=url)

        # 速率控制
        if _delay > 0 and self._last_request_time > 0:
            elapsed_since_last = time.time() - self._last_request_time
            if elapsed_since_last < _delay:
                time.sleep(_delay - elapsed_since_last)

        # 构建 curl 命令
        cmd = self._build_curl_command(
            url=url, method=method, timeout=_timeout, user_agent=_ua,
            follow_redirects=_follow, extra_headers=extra_headers,
        )

        result.command = ' '.join(cmd)

        try:
            start_time = time.time()
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=_timeout + 5,
                encoding="utf-8",
                errors="replace",
            )
            result.elapsed = round(time.time() - start_time, 2)

            if proc.returncode != 0 and not proc.stdout:
                result.error = proc.stderr.strip() or f"curl 返回码: {proc.returncode}"
                return result

            # 解析 curl 输出（响应头 + 响应体）
            self._parse_curl_output(proc.stdout, result)
            result.success = True

        except subprocess.TimeoutExpired:
            result.error = f"请求超时（超过 {_timeout} 秒）"
        except FileNotFoundError:
            result.error = "curl 命令未找到，请确认系统已安装 curl"
        except Exception as e:
            result.error = f"请求异常: {str(e)}"
        finally:
            self._last_request_time = time.time()

        return result

    def fetch_batch(self, urls: list, delay: Optional[float] = None,
                    timeout: Optional[int] = None) -> list:
        """
        批量抓取多个网页

        参数:
            urls: URL 列表
            delay: 每次请求之间的间隔（秒），覆盖默认值
            timeout: 每次请求超时（秒），覆盖默认值

        返回:
            FetchResult 列表，顺序与输入 URL 一致

        示例:
            results = fetcher.fetch_batch(
                urls=['https://a.com', 'https://b.com'],
                delay=1,
            )
            for r in results:
                print(f"{r.url}: {r.status_code}")
        """
        results = []
        for url in urls:
            r = self.fetch(url=url, timeout=timeout, delay=delay)
            results.append(r)
        return results

    def extract_info(self, result: FetchResult) -> dict:
        """
        从抓取结果中提取关键信息

        参数:
            result: fetch() 返回的 FetchResult 对象

        返回:
            包含提取信息的字典:
            - title: 页面标题
            - meta_tags: meta 标签信息（name -> content）
            - links: 页面中的链接列表
            - scripts: 外部脚本 src 列表
            - forms: 表单信息列表
            - comments: HTML 注释列表
            - emails: 页面中的邮箱地址
            - ips: 页面中的 IP 地址

        示例:
            info = fetcher.extract_info(result)
            print(info['title'])
            print(info['emails'])
        """
        if not result.success or not result.body:
            return {}

        body = result.body
        info = {
            "title": result.title,
            "meta_tags": {},
            "links": [],
            "scripts": [],
            "forms": [],
            "comments": [],
            "emails": [],
            "ips": [],
        }

        # meta 标签
        meta_pattern = r'<meta\s+[^>]*name\s*=\s*["\']([^"\']+)["\'][^>]*content\s*=\s*["\']([^"\']*)["\'][^>]*/?\s*>'
        meta_pattern2 = r'<meta\s+[^>]*content\s*=\s*["\']([^"\']*)["\'][^>]*name\s*=\s*["\']([^"\']+)["\'][^>]*/?\s*>'
        for match in re.finditer(meta_pattern, body, re.IGNORECASE):
            info["meta_tags"][match.group(1).lower()] = match.group(2)
        for match in re.finditer(meta_pattern2, body, re.IGNORECASE):
            info["meta_tags"][match.group(2).lower()] = match.group(1)

        # charset
        charset_match = re.search(
            r'<meta[^>]*charset\s*=\s*["\']?([^"\';\s>]+)', body, re.IGNORECASE
        )
        if charset_match:
            info["meta_tags"]["charset"] = charset_match.group(1)

        # 链接
        link_pattern = r'<(?:a|area|link)\s+[^>]*href\s*=\s*["\']([^"\']+)["\']'
        info["links"] = list(set(re.findall(link_pattern, body, re.IGNORECASE)))

        # 外部脚本
        script_pattern = r'<script\s+[^>]*src\s*=\s*["\']([^"\']+)["\']'
        info["scripts"] = list(set(re.findall(script_pattern, body, re.IGNORECASE)))

        # 表单
        form_pattern = r'<form\s+[^>]*(?:action\s*=\s*["\']([^"\']*)["\'])?[^>]*(?:method\s*=\s*["\']([^"\']*)["\'])?'
        for match in re.finditer(form_pattern, body, re.IGNORECASE):
            info["forms"].append({
                "action": match.group(1) or "",
                "method": (match.group(2) or "GET").upper(),
            })

        # HTML 注释
        info["comments"] = re.findall(r'<!--(.*?)-->', body, re.DOTALL)

        # 邮箱
        info["emails"] = list(set(re.findall(
            r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', body
        )))

        # IP 地址
        ip_pattern = r'\b(?:(?:25[0-5]|2[0-4]\d|1\d{2}|[1-9]?\d)\.){3}(?:25[0-5]|2[0-4]\d|1\d{2}|[1-9]?\d)\b'
        info["ips"] = list(set(re.findall(ip_pattern, body)))

        return info

    def _build_curl_command(self, url: str, method: str, timeout: int,
                            user_agent: str, follow_redirects: bool,
                            extra_headers: Optional[dict] = None) -> list:
        """构建 curl 命令参数列表"""
        cmd = [
            "curl",
            "-s",
            "-i",
            "--max-time", str(timeout),
            "--connect-timeout", str(min(timeout, 10)),
            "-A", user_agent,
        ]

        if not self.verify_ssl:
            cmd.append("-k")

        if follow_redirects:
            cmd.extend(["-L", "--max-redirs", str(self.max_redirects)])

        if method.upper() == "HEAD":
            cmd.append("-I")
        elif method.upper() == "POST":
            cmd.extend(["-X", "POST"])

        if extra_headers:
            for key, value in extra_headers.items():
                cmd.extend(["-H", f"{key}: {value}"])

        # 添加 -- 分隔符防止 URL 被 curl 解释为参数（如以 - 开头的 URL）
        cmd.extend(["--", url])
        return cmd

    def _parse_curl_output(self, output: str, result: FetchResult):
        """解析 curl -i 的输出（响应头 + 响应体）"""
        # curl -i 会在响应体前输出所有响应头
        # 重定向时会有多组 HTTP 响应，取最后一组

        # 按空行分割，找到所有 HTTP 响应块
        # 每个块以 HTTP/ 开头
        blocks = re.split(r'\r?\n\r?\n', output)

        # 找到最后一个 HTTP 响应头块和对应的响应体
        last_header_idx = -1
        for i, block in enumerate(blocks):
            if block.strip().startswith("HTTP/"):
                last_header_idx = i

        if last_header_idx == -1:
            result.body = output
            self._extract_title(result)
            return

        # 解析最后一个响应头块
        header_block = blocks[last_header_idx]
        for line in header_block.split("\n"):
            line = line.strip()
            if not line:
                continue
            if line.startswith("HTTP/"):
                parts = line.split(" ", 2)
                if len(parts) >= 2:
                    try:
                        result.status_code = int(parts[1])
                    except ValueError:
                        pass
            elif ":" in line:
                key, value = line.split(":", 1)
                key = key.strip().lower()
                value = value.strip()
                result.headers[key] = value
                if key == "content-type":
                    result.content_type = value.split(";")[0].strip()
                elif key == "location":
                    result.redirect_url = value

        # 响应体 = 最后一个响应头块之后的所有内容
        body_parts = blocks[last_header_idx + 1:]
        result.body = "\n\n".join(body_parts)
        self._extract_title(result)

    def _extract_title(self, result: FetchResult):
        """从 HTML 中提取标题"""
        if result.body:
            title_match = re.search(
                r'<title[^>]*>(.*?)</title>',
                result.body,
                re.IGNORECASE | re.DOTALL,
            )
            if title_match:
                result.title = title_match.group(1).strip()


def fetch_url(url: str, timeout: int = 10, delay: float = 0,
              user_agent: str = "", follow_redirects: bool = True,
              verify_ssl: bool = False) -> dict:
    """
    便捷函数：抓取单个网页

    参数:
        url: 目标 URL
        timeout: 超时时间（秒）
        delay: 请求间隔（秒）
        user_agent: 自定义 User-Agent
        follow_redirects: 是否跟随重定向
        verify_ssl: 是否验证 SSL

    返回:
        dict: 抓取结果
    """
    fetcher = WebFetcher(
        timeout=timeout, delay=delay, user_agent=user_agent,
        follow_redirects=follow_redirects, verify_ssl=verify_ssl,
    )
    result = fetcher.fetch(url)
    return result.to_dict()


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("用法: python web_fetcher.py <URL> [timeout] [delay]")
        print("示例: python web_fetcher.py https://example.com 10 1")
        sys.exit(1)

    target_url = sys.argv[1]
    req_timeout = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    req_delay = float(sys.argv[3]) if len(sys.argv) > 3 else 0

    fetcher = WebFetcher(timeout=req_timeout, delay=req_delay)
    result = fetcher.fetch(target_url)

    print(f"URL: {result.url}")
    print(f"状态码: {result.status_code}")
    print(f"标题: {result.title}")
    print(f"内容类型: {result.content_type}")
    print(f"耗时: {result.elapsed}s")
    print(f"成功: {result.success}")

    if result.error:
        print(f"错误: {result.error}")
    else:
        print("\n--- 提取信息 ---")
        info = fetcher.extract_info(result)
        print(f"Meta 标签: {info.get('meta_tags', {})}")
        print(f"链接数量: {len(info.get('links', []))}")
        print(f"脚本数量: {len(info.get('scripts', []))}")
        print(f"表单数量: {len(info.get('forms', []))}")
        print(f"邮箱: {info.get('emails', [])}")
        print(f"IP地址: {info.get('ips', [])}")

        print("\n--- 源码前 500 字符 ---")
        print(result.body[:500])
