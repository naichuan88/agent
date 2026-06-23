"""
Apache Struts2 OGNL 注入漏洞自动化发现与验证 — 功能测试

覆盖范围：
- Nuclei 模板文件格式验证
- CVE 指纹数据查询功能
- NucleiWrapper Struts2 专项扫描
- 基础侦察集成
- 威胁建模集成
"""

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

import yaml


# ============================================================
# 零件1：Nuclei 模板文件格式验证
# ============================================================

class TestStruts2NucleiTemplates:

    def _get_template_dir(self) -> Path:
        return Path(__file__).resolve().parent.parent / "app" / "tools" / "nuclei-templates"

    def _load_template(self, filename: str) -> dict:
        template_path = self._get_template_dir() / filename
        with open(template_path, encoding="utf-8") as f:
            return yaml.safe_load(f)

    def test_模板目录存在(self):
        assert self._get_template_dir().is_dir()

    def test_CVE_2017_5638模板存在且格式正确(self):
        data = self._load_template("CVE-2017-5638.yaml")
        assert data["id"] == "CVE-2017-5638"
        assert data["info"]["severity"] == "critical"
        assert "CVE-2017-5638" in data["info"]["classification"]["cve-id"]
        assert "http" in data

    def test_CVE_2018_11776模板存在且格式正确(self):
        data = self._load_template("CVE-2018-11776.yaml")
        assert data["id"] == "CVE-2018-11776"
        assert data["info"]["severity"] == "critical"
        assert "CVE-2018-11776" in data["info"]["classification"]["cve-id"]
        assert "http" in data

    def test_CVE_2019_0230模板存在且格式正确(self):
        data = self._load_template("CVE-2019-0230.yaml")
        assert data["id"] == "CVE-2019-0230"
        assert data["info"]["severity"] == "high"
        assert "CVE-2019-0230" in data["info"]["classification"]["cve-id"]
        assert "http" in data

    def test_CVE_2020_17530模板存在且格式正确(self):
        data = self._load_template("CVE-2020-17530.yaml")
        assert data["id"] == "CVE-2020-17530"
        assert data["info"]["severity"] == "critical"
        assert "CVE-2020-17530" in data["info"]["classification"]["cve-id"]
        assert "http" in data

    @pytest.mark.parametrize("filename", [
        "CVE-2017-5638.yaml",
        "CVE-2018-11776.yaml",
        "CVE-2019-0230.yaml",
        "CVE-2020-17530.yaml",
    ])
    def test_模板包含必要字段(self, filename):
        data = self._load_template(filename)
        assert "id" in data
        assert "info" in data
        assert "name" in data["info"]
        assert "severity" in data["info"]
        assert "description" in data["info"]
        assert "tags" in data["info"]
        assert "classification" in data["info"]
        assert "cve-id" in data["info"]["classification"]
        assert "http" in data

    @pytest.mark.parametrize("filename", [
        "CVE-2017-5638.yaml",
        "CVE-2018-11776.yaml",
        "CVE-2019-0230.yaml",
        "CVE-2020-17530.yaml",
    ])
    def test_模板包含匹配规则(self, filename):
        data = self._load_template(filename)
        http_requests = data["http"]
        assert len(http_requests) > 0
        for req in http_requests:
            assert "matchers" in req or "matchers-condition" in req


# ============================================================
# 零件2：CVE 指纹数据查询功能
# ============================================================

class TestCveFingerprint:

    def _create_test_data(self, tmp_path) -> str:
        data = {
            "struts2_ognl": {
                "framework": "Apache Struts2",
                "description": "测试描述",
                "fingerprints": {
                    "url_patterns": [".action", ".do"],
                    "response_headers": ["Struts"],
                    "response_body_patterns": ["Apache Struts"],
                    "error_page_indicators": ["No result defined for action"],
                    "default_paths": ["/struts/webconsole.html"]
                },
                "version_ranges": {
                    "struts_2_3_x": {
                        "min": "2.3.5",
                        "max": "2.3.37",
                        "affected_cves": ["CVE-2017-5638"]
                    }
                },
                "cves": [
                    {
                        "cve_id": "CVE-2017-5638",
                        "s2_id": "S2-045",
                        "title_zh": "Jakarta Multipart 解析器 OGNL 注入",
                        "severity": "critical",
                        "cvss_score": 10.0,
                        "affected_versions": "Struts 2.3.5 - 2.3.31",
                        "detection_method": "Content-Type 头注入",
                        "nuclei_template": "CVE-2017-5638.yaml"
                    }
                ]
            }
        }
        data_path = tmp_path / "test_fingerprints.json"
        with open(data_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        return str(data_path)

    def test_按框架名查询(self, tmp_path):
        from app.tools.cve_fingerprint import CveFingerprintTool
        data_path = self._create_test_data(tmp_path)
        tool = CveFingerprintTool(data_path=data_path)
        results = tool.search_by_framework("Struts2")
        assert len(results) == 1
        assert "Apache Struts2" in results[0]["framework"]

    def test_按CVE编号查询(self, tmp_path):
        from app.tools.cve_fingerprint import CveFingerprintTool
        data_path = self._create_test_data(tmp_path)
        tool = CveFingerprintTool(data_path=data_path)
        results = tool.search_by_cve("CVE-2017-5638")
        assert len(results) == 1
        assert results[0]["cve_id"] == "CVE-2017-5638"
        assert results[0]["s2_id"] == "S2-045"

    def test_按CVE编号查询不区分大小写(self, tmp_path):
        from app.tools.cve_fingerprint import CveFingerprintTool
        data_path = self._create_test_data(tmp_path)
        tool = CveFingerprintTool(data_path=data_path)
        results = tool.search_by_cve("cve-2017-5638")
        assert len(results) == 1

    def test_查询不存在的CVE返回空列表(self, tmp_path):
        from app.tools.cve_fingerprint import CveFingerprintTool
        data_path = self._create_test_data(tmp_path)
        tool = CveFingerprintTool(data_path=data_path)
        results = tool.search_by_cve("CVE-2099-99999")
        assert results == []

    def test_从侦察文本检测框架指示器_action后缀(self, tmp_path):
        from app.tools.cve_fingerprint import CveFingerprintTool
        data_path = self._create_test_data(tmp_path)
        tool = CveFingerprintTool(data_path=data_path)
        recon_text = "URL: http://target:8080/login.action\n状态码: 200"
        detected = tool.detect_framework_indicators(recon_text)
        assert len(detected) >= 1
        assert any("Struts2" in d["framework"] for d in detected)

    def test_从侦察文本检测框架指示器_错误页面(self, tmp_path):
        from app.tools.cve_fingerprint import CveFingerprintTool
        data_path = self._create_test_data(tmp_path)
        tool = CveFingerprintTool(data_path=data_path)
        recon_text = "No result defined for action and result input"
        detected = tool.detect_framework_indicators(recon_text)
        assert len(detected) >= 1

    def test_从侦察文本检测框架指示器_无匹配(self, tmp_path):
        from app.tools.cve_fingerprint import CveFingerprintTool
        data_path = self._create_test_data(tmp_path)
        tool = CveFingerprintTool(data_path=data_path)
        recon_text = "这是一个普通的网页，没有任何 Struts 特征"
        detected = tool.detect_framework_indicators(recon_text)
        assert detected == []

    def test_从侦察文本检测框架指示器_空文本(self, tmp_path):
        from app.tools.cve_fingerprint import CveFingerprintTool
        data_path = self._create_test_data(tmp_path)
        tool = CveFingerprintTool(data_path=data_path)
        detected = tool.detect_framework_indicators("")
        assert detected == []

    def test_格式化指纹报告(self, tmp_path):
        from app.tools.cve_fingerprint import CveFingerprintTool
        data_path = self._create_test_data(tmp_path)
        tool = CveFingerprintTool(data_path=data_path)
        recon_text = "URL: http://target:8080/login.action"
        detected = tool.detect_framework_indicators(recon_text)
        report = tool.format_fingerprint_report(detected)
        assert "Apache Struts2" in report
        assert "CVE-2017-5638" in report

    def test_格式化指纹报告_空结果(self, tmp_path):
        from app.tools.cve_fingerprint import CveFingerprintTool
        data_path = self._create_test_data(tmp_path)
        tool = CveFingerprintTool(data_path=data_path)
        report = tool.format_fingerprint_report([])
        assert report == ""

    def test_数据文件不存在时初始化不报错(self):
        from app.tools.cve_fingerprint import CveFingerprintTool
        tool = CveFingerprintTool(data_path="/nonexistent/path.json")
        results = tool.search_by_framework("Struts2")
        assert results == []

    def test_获取所有框架名(self, tmp_path):
        from app.tools.cve_fingerprint import CveFingerprintTool
        data_path = self._create_test_data(tmp_path)
        tool = CveFingerprintTool(data_path=data_path)
        frameworks = tool.get_all_frameworks()
        assert "Apache Struts2" in frameworks


# ============================================================
# 零件3：NucleiWrapper Struts2 专项扫描
# ============================================================

class TestNucleiWrapperStruts2:

    def test_scan_struts2_ognl调用scan并传入模板目录(self):
        from app.tools.nuclei_wrapper import NucleiWrapper
        with patch("app.tools.nuclei_wrapper.tool_paths") as mock_tp:
            mock_tp.get_nuclei_path.return_value = "/usr/bin/nuclei"
            wrapper = NucleiWrapper()

        with patch.object(wrapper, "scan", return_value={"success": True, "vulnerabilities": []}) as mock_scan:
            wrapper.scan_struts2_ognl("https://target:8080/")
            mock_scan.assert_called_once()
            call_kwargs = mock_scan.call_args
            assert call_kwargs[1]["target"] == "https://target:8080/"
            assert "nuclei-templates" in call_kwargs[1]["template_dir"]

    def test_scan_struts2_ognl工具不可用时返回错误(self):
        from app.tools.nuclei_wrapper import NucleiWrapper
        with patch("app.tools.nuclei_wrapper.tool_paths") as mock_tp:
            mock_tp.get_nuclei_path.side_effect = FileNotFoundError("未找到")
            wrapper = NucleiWrapper()
            result = wrapper.scan_struts2_ognl("https://target:8080/")
            assert result["success"] is False

    def test_scan支持template_dir参数(self):
        from app.tools.nuclei_wrapper import NucleiWrapper
        with patch("app.tools.nuclei_wrapper.tool_paths") as mock_tp:
            mock_tp.get_nuclei_path.return_value = "/usr/bin/nuclei"
            wrapper = NucleiWrapper()

        with patch("subprocess.Popen") as mock_popen:
            mock_proc = MagicMock()
            mock_proc.communicate.return_value = ("", "")
            mock_proc.returncode = 0
            mock_popen.return_value = mock_proc

            with patch("os.path.exists", return_value=False):
                wrapper.scan("https://target:8080/", template_dir="/custom/templates")

            cmd = mock_popen.call_args[0][0]
            assert "-t" in cmd
            assert "/custom/templates" in cmd

    def test_get_struts2_template_dir返回正确路径(self):
        from app.tools.nuclei_wrapper import _get_struts2_template_dir
        template_dir = _get_struts2_template_dir()
        assert "nuclei-templates" in template_dir
        assert Path(template_dir).name == "nuclei-templates"


# ============================================================
# 零件5：威胁建模集成
# ============================================================

class TestStruts2ThreatModeling:

    def test_query_cve_fingerprints函数存在(self):
        from app.nodes.threat_modeling import _query_cve_fingerprints
        assert callable(_query_cve_fingerprints)

    def test_query_cve_fingerprints检测到Struts2指示器(self):
        from app.nodes.threat_modeling import _query_cve_fingerprints
        with patch("app.tools.cve_fingerprint.CveFingerprintTool") as mock_cls:
            mock_instance = MagicMock()
            mock_instance.detect_framework_indicators.return_value = [
                {"framework": "Apache Struts2", "match_score": 2, "matched_indicators": ["URL特征: .action"]}
            ]
            mock_instance.format_fingerprint_report.return_value = "### 框架: Apache Struts2"
            mock_cls.return_value = mock_instance
            result = _query_cve_fingerprints("URL: http://target:8080/login.action")
            assert "Apache Struts2" in result

    def test_extract_risk_signals包含指纹信息(self):
        from app.nodes.threat_modeling import _extract_risk_signals
        recon_text = "## Struts2 OGNL注入专项扫描：\n发现 1 个 Struts2 OGNL 注入漏洞:\n[CRITICAL] S2-045"

        with patch("app.nodes.threat_modeling._query_cve_for_frameworks", return_value=""), \
             patch("app.nodes.threat_modeling._query_cve_fingerprints", return_value="### 框架: Apache Struts2"):
            result = _extract_risk_signals(recon_text)
            assert "Struts2 OGNL 注入漏洞指纹" in result

    def test_extract_risk_signals无指纹时不包含指纹区块(self):
        from app.nodes.threat_modeling import _extract_risk_signals
        recon_text = "## HTTP探测：\nURL: http://example.com\n状态码: 200"

        with patch("app.nodes.threat_modeling._query_cve_for_frameworks", return_value=""), \
             patch("app.nodes.threat_modeling._query_cve_fingerprints", return_value=""):
            result = _extract_risk_signals(recon_text)
            assert "Struts2 OGNL 注入漏洞指纹" not in result

    def test_query_cve_fingerprints异常时返回空字符串(self):
        from app.nodes.threat_modeling import _query_cve_fingerprints
        with patch("app.tools.cve_fingerprint.CveFingerprintTool", side_effect=Exception("测试异常"), create=True):
            result = _query_cve_fingerprints("test text")
            assert result == ""
