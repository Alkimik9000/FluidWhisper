"""SQLite-backed searchable dictation history."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from fluidvoice_linux.config import get_data_dir


@dataclass(slots=True)
class HistoryEntry:
    id: int
    created_at: str
    raw_text: str
    final_text: str
    stt_provider: str
    stt_model: str
    llm_provider: str
    llm_model: str
    audio_duration_s: float
    total_latency_ms: float


class HistoryStore:
    def __init__(self, db_path: Path | None = None) -> None:
        self._db_path = db_path or (get_data_dir() / "history.db")
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    raw_text TEXT NOT NULL,
                    final_text TEXT NOT NULL,
                    stt_provider TEXT NOT NULL,
                    stt_model TEXT NOT NULL,
                    llm_provider TEXT NOT NULL,
                    llm_model TEXT NOT NULL,
                    audio_duration_s REAL NOT NULL,
                    total_latency_ms REAL NOT NULL
                )
                """
            )

    def add_entry(
        self,
        raw_text: str,
        final_text: str,
        stt_provider: str,
        stt_model: str,
        llm_provider: str = "none",
        llm_model: str = "",
        audio_duration_s: float = 0.0,
        total_latency_ms: float = 0.0,
    ) -> int:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO history (
                    created_at, raw_text, final_text,
                    stt_provider, stt_model, llm_provider, llm_model,
                    audio_duration_s, total_latency_ms
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    now,
                    raw_text,
                    final_text,
                    stt_provider,
                    stt_model,
                    llm_provider,
                    llm_model,
                    audio_duration_s,
                    total_latency_ms,
                ),
            )
            return int(cur.lastrowid or 0)

    def list_entries(self, search: str = "", limit: int = 100, offset: int = 0) -> list[HistoryEntry]:
        with self._connect() as conn:
            if search.strip():
                like = f"%{search.strip()}%"
                rows = conn.execute(
                    """
                    SELECT * FROM history
                    WHERE raw_text LIKE ? OR final_text LIKE ? OR stt_provider LIKE ? OR llm_provider LIKE ?
                    ORDER BY id DESC LIMIT ? OFFSET ?
                    """,
                    (like, like, like, like, limit, offset),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM history ORDER BY id DESC LIMIT ? OFFSET ?",
                    (limit, offset),
                ).fetchall()

        return [
            HistoryEntry(
                id=int(r["id"]),
                created_at=str(r["created_at"]),
                raw_text=str(r["raw_text"]),
                final_text=str(r["final_text"]),
                stt_provider=str(r["stt_provider"]),
                stt_model=str(r["stt_model"]),
                llm_provider=str(r["llm_provider"]),
                llm_model=str(r["llm_model"]),
                audio_duration_s=float(r["audio_duration_s"]),
                total_latency_ms=float(r["total_latency_ms"]),
            )
            for r in rows
        ]

    def delete_entry(self, entry_id: int) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM history WHERE id = ?", (entry_id,))

    def clear(self) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM history")
