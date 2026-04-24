from __future__ import annotations

import re
from pathlib import Path

import yaml


REQUIRED_OBJECTIVE_KEYS = {
    "ptes_phase",
    "goal",
    "success_criteria",
    "priority",
    "dependencies",
    "stop_conditions",
}

REPORT_HEADING = "# 渗透测试方案书"


class ArtifactParser:
    def __init__(self, handoff_template_path: str) -> None:
        self._template_path = Path(handoff_template_path)

    def parse(self, text: str) -> tuple[str, str, list[str]]:
        warnings: list[str] = []
        markdown_report = self._extract_markdown_report(text)
        handoff_yaml = self._extract_handoff_yaml(text)

        if not markdown_report:
            warnings.append("Missing markdown report heading; fallback generated.")
            markdown_report = f"{REPORT_HEADING}\n\n## 1. 项目概述\n待补全。\n"

        if not handoff_yaml:
            warnings.append("Missing handoff YAML block; fallback template used.")
            handoff_yaml = self.load_template_yaml()

        return markdown_report.strip(), handoff_yaml.strip(), warnings

    def enforce_contract(self, handoff_yaml: str) -> list[str]:
        warnings: list[str] = []
        try:
            data = yaml.safe_load(handoff_yaml) or {}
        except yaml.YAMLError:
            return ["Invalid YAML syntax in handoff output."]

        handoff = data.get("handoff")
        if not isinstance(handoff, dict):
            return ["Missing top-level 'handoff' object."]

        tree = handoff.get("objective_tree")
        if not isinstance(tree, list) or not tree:
            warnings.append("handoff.objective_tree is missing or empty.")
            return warnings

        for index, node in enumerate(tree):
            if not isinstance(node, dict):
                warnings.append(f"objective_tree[{index}] is not an object.")
                continue
            missing = REQUIRED_OBJECTIVE_KEYS - set(node.keys())
            if missing:
                warnings.append(
                    f"objective_tree[{index}] missing keys: {', '.join(sorted(missing))}."
                )
        return warnings

    @staticmethod
    def normalize_authorized(handoff_yaml: str, authorized: bool) -> str:
        try:
            data = yaml.safe_load(handoff_yaml) or {}
        except yaml.YAMLError:
            return handoff_yaml

        if "handoff" not in data or not isinstance(data["handoff"], dict):
            return handoff_yaml
        data["handoff"]["authorized"] = bool(authorized)
        return yaml.safe_dump(
            data, sort_keys=False, allow_unicode=True, default_flow_style=False
        )

    @staticmethod
    def extract_authorized(handoff_yaml: str) -> bool:
        try:
            data = yaml.safe_load(handoff_yaml) or {}
        except yaml.YAMLError:
            return False
        handoff = data.get("handoff", {})
        if not isinstance(handoff, dict):
            return False
        return bool(handoff.get("authorized", False))

    def _extract_markdown_report(self, text: str) -> str:
        yaml_match = self._find_yaml_fence(text)
        content = text[: yaml_match.start()] if yaml_match else text
        heading_pos = content.find(REPORT_HEADING)
        if heading_pos == -1:
            return ""
        return content[heading_pos:].strip()

    def _extract_handoff_yaml(self, text: str) -> str:
        yaml_match = self._find_yaml_fence(text)
        if yaml_match:
            candidate = yaml_match.group("body").strip()
            if "handoff:" in candidate:
                return candidate

        direct_match = re.search(r"(?ms)^handoff:\n.*$", text)
        if direct_match:
            return direct_match.group(0).strip()
        return ""

    @staticmethod
    def _find_yaml_fence(text: str) -> re.Match[str] | None:
        pattern = re.compile(r"```yaml\s*(?P<body>.*?)```", re.DOTALL | re.IGNORECASE)
        matches = list(pattern.finditer(text))
        for match in matches:
            if "handoff:" in match.group("body"):
                return match
        return matches[0] if matches else None

    def load_template_yaml(self) -> str:
        if not self._template_path.exists():
            return "handoff:\n  version: '1.0'\n  authorized: false\n  objective_tree: []\n"
        return self._template_path.read_text(encoding="utf-8")
