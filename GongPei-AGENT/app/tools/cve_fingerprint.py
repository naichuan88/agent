"""
CVE 指纹查询工具 - 基于补充指纹数据的漏洞特征检索

用于威胁建模阶段，根据侦察文本识别框架指示器，
查询补充指纹数据库获取精确的漏洞特征信息。

与 CveQueryTool 的区别：
    - CveQueryTool 查询预构建的 CVE 数据库（只读，约 35 万条记录）
    - CveFingerprintTool 查询补充指纹数据（JSON 格式，含检测方法、响应模式等）

使用方法:
    from app.tools.cve_fingerprint import CveFingerprintTool

    tool = CveFingerprintTool()
    results = tool.search_by_framework("Struts2")
    results = tool.search_by_cve("CVE-2017-5638")
    indicators = tool.detect_framework_indicators(recon_text)
"""

import json
import re
from pathlib import Path
from typing import Optional


def _resolve_project_root() -> Path:
    return Path(__file__).resolve().parent.parent.parent


def _get_fingerprint_path() -> Path:
    return _resolve_project_root() / "data" / "cve_fingerprints.json"


class CveFingerprintTool:

    def __init__(self, data_path: Optional[str] = None) -> None:
        if data_path:
            self._data_path = Path(data_path)
        else:
            self._data_path = _get_fingerprint_path()
        self._data: dict = {}
        self._load_data()

    def _load_data(self) -> None:
        if not self._data_path.exists():
            return
        with open(self._data_path, encoding="utf-8") as f:
            self._data = json.load(f)

    def search_by_framework(self, framework_name: str) -> list[dict]:
        results = []
        name_lower = framework_name.lower()
        for key, entry in self._data.items():
            framework = entry.get("framework", "").lower()
            if name_lower in framework or framework in name_lower:
                results.append({"key": key, **entry})
        return results

    def search_by_cve(self, cve_id: str) -> list[dict]:
        results = []
        cve_upper = cve_id.upper()
        for key, entry in self._data.items():
            for cve in entry.get("cves", []):
                if cve.get("cve_id", "").upper() == cve_upper:
                    results.append({"framework_key": key, "framework": entry.get("framework", ""), **cve})
        return results

    def detect_framework_indicators(self, recon_text: str) -> list[dict]:
        if not recon_text or not recon_text.strip():
            return []

        detected = []
        for key, entry in self._data.items():
            fingerprints = entry.get("fingerprints", {})
            match_score = 0
            matched_indicators: list[str] = []

            for pattern in fingerprints.get("url_patterns", []):
                if re.search(re.escape(pattern), recon_text, re.IGNORECASE):
                    match_score += 2
                    matched_indicators.append(f"URL特征: {pattern}")

            for pattern in fingerprints.get("response_body_patterns", []):
                if re.search(re.escape(pattern), recon_text, re.IGNORECASE):
                    match_score += 1
                    matched_indicators.append(f"响应体特征: {pattern}")

            for pattern in fingerprints.get("error_page_indicators", []):
                if re.search(re.escape(pattern), recon_text, re.IGNORECASE):
                    match_score += 2
                    matched_indicators.append(f"错误页面特征: {pattern}")

            for pattern in fingerprints.get("response_headers", []):
                if re.search(re.escape(pattern), recon_text, re.IGNORECASE):
                    match_score += 1
                    matched_indicators.append(f"响应头特征: {pattern}")

            for path in fingerprints.get("default_paths", []):
                if path.lower() in recon_text.lower():
                    match_score += 3
                    matched_indicators.append(f"默认路径: {path}")

            if match_score >= 2:
                detected.append({
                    "key": key,
                    "framework": entry.get("framework", ""),
                    "match_score": match_score,
                    "matched_indicators": matched_indicators,
                })

        detected.sort(key=lambda x: x["match_score"], reverse=True)
        return detected

    def format_fingerprint_report(self, detected: list[dict]) -> str:
        if not detected:
            return ""

        sections: list[str] = []
        for item in detected:
            framework = item.get("framework", "")
            indicators = item.get("matched_indicators", [])
            score = item.get("match_score", 0)

            section = f"### 框架: {framework}（匹配度: {score}）\n\n"
            section += "**匹配的指示器**:\n"
            for ind in indicators:
                section += f"- {ind}\n"

            key = item.get("key", "")
            entry = self._data.get(key, {})
            cves = entry.get("cves", [])
            if cves:
                section += "\n**关联漏洞**:\n"
                for cve in cves:
                    cve_id = cve.get("cve_id", "")
                    s2_id = cve.get("s2_id", "")
                    title = cve.get("title_zh", "")
                    severity = cve.get("severity", "")
                    score_val = cve.get("cvss_score", "")
                    versions = cve.get("affected_versions", "")
                    section += f"- [{cve_id}]({s2_id}) {title}（{severity}/CVSS {score_val}）— 影响版本: {versions}\n"

            sections.append(section)

        return "\n".join(sections)

    def get_all_frameworks(self) -> list[str]:
        return [entry.get("framework", "") for entry in self._data.values()]
