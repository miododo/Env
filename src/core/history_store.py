from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence


class VerificationHistoryStore:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _ensure_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS verification_runs (
                    id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    logical_report_id TEXT,
                    report_title TEXT,
                    file_names TEXT NOT NULL,
                    standard_key TEXT,
                    standard_name TEXT,
                    use_ai INTEGER NOT NULL DEFAULT 0,
                    ai_provider TEXT,
                    ai_model TEXT,
                    ai_base_url TEXT,
                    total_records INTEGER NOT NULL DEFAULT 0,
                    pass_count INTEGER NOT NULL DEFAULT 0,
                    fail_count INTEGER NOT NULL DEFAULT 0,
                    review_count INTEGER NOT NULL DEFAULT 0,
                    compliance_rate REAL NOT NULL DEFAULT 0,
                    brief_summary TEXT,
                    downloads_json TEXT NOT NULL DEFAULT '{}',
                    warnings_json TEXT NOT NULL DEFAULT '[]',
                    result_json TEXT NOT NULL,
                    raw_json_path TEXT
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_verification_runs_created ON verification_runs(created_at DESC)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_verification_runs_report ON verification_runs(report_title)")

    def save(
        self,
        result: Dict[str, Any],
        file_paths: Sequence[str],
        use_ai: bool,
        ai_config: Optional[Dict[str, str]] = None,
        raw_json_path: str = "",
    ) -> Dict[str, Any]:
        ai_config = ai_config or {}
        stats = result.get("statistics") or {}
        file_names = [Path(path).name for path in file_paths]
        report_title = self._report_title(result, file_names)
        history_id = uuid.uuid4().hex
        created_at = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
        downloads = result.get("downloads") or {}
        warnings = result.get("warnings") or []

        safe_result = json.loads(json.dumps(result, ensure_ascii=False, default=str))
        safe_result["history"] = {
            "id": history_id,
            "created_at": created_at,
            "database_path": str(self.db_path),
        }

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO verification_runs (
                    id, created_at, logical_report_id, report_title, file_names,
                    standard_key, standard_name, use_ai, ai_provider, ai_model, ai_base_url,
                    total_records, pass_count, fail_count, review_count, compliance_rate,
                    brief_summary, downloads_json, warnings_json, result_json, raw_json_path
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    history_id,
                    created_at,
                    str(result.get("logical_report_id") or ""),
                    report_title,
                    json.dumps(file_names, ensure_ascii=False),
                    str(result.get("standard_key") or ""),
                    str(result.get("standard_name") or ""),
                    1 if use_ai else 0,
                    str(ai_config.get("ai_provider") or ""),
                    str(ai_config.get("ai_model") or ""),
                    str(ai_config.get("ai_base_url") or ""),
                    int(stats.get("total_records") or len(result.get("records") or [])),
                    int(stats.get("pass_count") or 0),
                    int(stats.get("fail_count") or 0),
                    int(stats.get("review_count") or 0),
                    float(stats.get("compliance_rate") or 0),
                    str(result.get("brief_summary") or ""),
                    json.dumps(downloads, ensure_ascii=False),
                    json.dumps(warnings, ensure_ascii=False),
                    json.dumps(safe_result, ensure_ascii=False),
                    raw_json_path,
                ),
            )

        return self._row_to_summary(
            {
                "id": history_id,
                "created_at": created_at,
                "logical_report_id": str(result.get("logical_report_id") or ""),
                "report_title": report_title,
                "file_names": json.dumps(file_names, ensure_ascii=False),
                "standard_key": str(result.get("standard_key") or ""),
                "standard_name": str(result.get("standard_name") or ""),
                "use_ai": 1 if use_ai else 0,
                "ai_provider": str(ai_config.get("ai_provider") or ""),
                "ai_model": str(ai_config.get("ai_model") or ""),
                "ai_base_url": str(ai_config.get("ai_base_url") or ""),
                "total_records": int(stats.get("total_records") or len(result.get("records") or [])),
                "pass_count": int(stats.get("pass_count") or 0),
                "fail_count": int(stats.get("fail_count") or 0),
                "review_count": int(stats.get("review_count") or 0),
                "compliance_rate": float(stats.get("compliance_rate") or 0),
                "brief_summary": str(result.get("brief_summary") or ""),
                "downloads_json": json.dumps(downloads, ensure_ascii=False),
                "warnings_json": json.dumps(warnings, ensure_ascii=False),
                "raw_json_path": raw_json_path,
            }
        )

    def list(self, limit: int = 30, offset: int = 0, query: str = "") -> Dict[str, Any]:
        limit = max(1, min(200, int(limit or 30)))
        offset = max(0, int(offset or 0))
        pattern = f"%{query.strip()}%"
        where = ""
        params: List[Any] = []
        if query.strip():
            where = "WHERE report_title LIKE ? OR file_names LIKE ? OR standard_name LIKE ? OR brief_summary LIKE ?"
            params = [pattern, pattern, pattern, pattern]
        with self._connect() as conn:
            total = conn.execute(f"SELECT COUNT(*) FROM verification_runs {where}", params).fetchone()[0]
            rows = conn.execute(
                f"""
                SELECT id, created_at, logical_report_id, report_title, file_names, standard_key, standard_name,
                       use_ai, ai_provider, ai_model, ai_base_url, total_records, pass_count, fail_count,
                       review_count, compliance_rate, brief_summary, downloads_json, warnings_json, raw_json_path
                FROM verification_runs
                {where}
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
                """,
                params + [limit, offset],
            ).fetchall()
        return {
            "total": int(total),
            "limit": limit,
            "offset": offset,
            "items": [self._row_to_summary(row) for row in rows],
        }

    def get(self, history_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM verification_runs WHERE id = ?", (history_id,)).fetchone()
        if row is None:
            return None
        result = json.loads(row["result_json"])
        result["history_summary"] = self._row_to_summary(row)
        return result

    def delete(self, history_id: str) -> bool:
        with self._connect() as conn:
            cursor = conn.execute("DELETE FROM verification_runs WHERE id = ?", (history_id,))
        return cursor.rowcount > 0

    def stats(self) -> Dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT COUNT(*) AS total_runs,
                       COALESCE(SUM(total_records), 0) AS total_records,
                       COALESCE(SUM(fail_count), 0) AS fail_count,
                       COALESCE(SUM(review_count), 0) AS review_count
                FROM verification_runs
                """
            ).fetchone()
        return dict(row)

    def _row_to_summary(self, row: Any) -> Dict[str, Any]:
        getter = row.get if isinstance(row, dict) else row.__getitem__
        return {
            "id": getter("id"),
            "created_at": getter("created_at"),
            "logical_report_id": getter("logical_report_id"),
            "report_title": getter("report_title"),
            "file_names": self._loads(getter("file_names"), []),
            "standard_key": getter("standard_key"),
            "standard_name": getter("standard_name"),
            "use_ai": bool(getter("use_ai")),
            "ai_provider": getter("ai_provider"),
            "ai_model": getter("ai_model"),
            "ai_base_url": getter("ai_base_url"),
            "total_records": getter("total_records"),
            "pass_count": getter("pass_count"),
            "fail_count": getter("fail_count"),
            "review_count": getter("review_count"),
            "compliance_rate": getter("compliance_rate"),
            "brief_summary": getter("brief_summary"),
            "downloads": self._loads(getter("downloads_json"), {}),
            "warnings": self._loads(getter("warnings_json"), []),
            "raw_json_path": getter("raw_json_path"),
        }

    def _report_title(self, result: Dict[str, Any], file_names: Sequence[str]) -> str:
        metadata = result.get("processing_trace", {}).get("document_metadata", {})
        report_no = metadata.get("report_no") if isinstance(metadata, dict) else ""
        if report_no:
            return str(report_no)
        if file_names:
            return ", ".join(file_names[:2]) + (" ..." if len(file_names) > 2 else "")
        return str(result.get("logical_report_id") or "未命名核验记录")

    def _loads(self, value: str, default: Any) -> Any:
        try:
            return json.loads(value or "")
        except Exception:
            return default
