from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from voss.models import ScopeResult


class SessionStore:
    def __init__(self, *, session_dir: str, event_log_path: str) -> None:
        self._session_dir = Path(session_dir)
        self._event_log_path = Path(event_log_path)
        self._session_dir.mkdir(parents=True, exist_ok=True)
        self._event_log_path.parent.mkdir(parents=True, exist_ok=True)
        self._reports: dict[str, ScopeResult] = {}
        self._paused: dict[str, bool] = {}

    def append_event(self, session_id: str, event_type: str, payload: dict[str, Any]) -> None:
        record = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "session_id": session_id,
            "event_type": event_type,
            "payload": payload,
        }
        with self._event_log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    def get_events(self, session_id: str) -> list[dict[str, Any]]:
        if not self._event_log_path.exists():
            return []
        rows: list[dict[str, Any]] = []
        for line in self._event_log_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            if row.get("session_id") == session_id:
                rows.append(row)
        return rows

    def save_report(self, session_id: str, result: ScopeResult) -> None:
        self._reports[session_id] = result
        report_path = self._session_dir / f"{session_id}.json"
        report_path.write_text(
            json.dumps(
                {
                    "markdown_report": result.markdown_report,
                    "handoff_yaml": result.handoff_yaml,
                    "authorized": result.authorized,
                    "warnings": result.warnings,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

    def load_last_report(self, session_id: str) -> ScopeResult | None:
        if session_id in self._reports:
            return self._reports[session_id]
        report_path = self._session_dir / f"{session_id}.json"
        if not report_path.exists():
            return None
        row = json.loads(report_path.read_text(encoding="utf-8"))
        return ScopeResult(
            markdown_report=row["markdown_report"],
            handoff_yaml=row["handoff_yaml"],
            authorized=row["authorized"],
            warnings=row.get("warnings", []),
        )

    def set_paused(self, session_id: str, paused: bool) -> None:
        self._paused[session_id] = paused
        self.append_event(session_id, "pause_state", {"paused": paused})

    def is_paused(self, session_id: str) -> bool:
        return self._paused.get(session_id, False)
