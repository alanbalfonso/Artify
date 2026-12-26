"""Thread-safe SQLite database layer with WAL mode and legacy JSON migration."""

from __future__ import annotations

import json
import logging
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Literal

from app.core.crypto import encrypt_secret

logger = logging.getLogger(__name__)

KVTable = Literal["color_cache", "lyrics_cache"]
_ALLOWED_KV_TABLES = {"color_cache", "lyrics_cache"}


class Database:
    """Thread-safe SQLite store for caches, OAuth states, and Spotify sessions."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._closed = False
        self._conn = sqlite3.connect(
            str(self.db_path),
            timeout=30.0,
            check_same_thread=False,
        )
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.execute("PRAGMA journal_mode=WAL;")
            self._conn.execute("PRAGMA synchronous=NORMAL;")
            self._conn.execute("PRAGMA busy_timeout=5000;")
            self._init_schema()

    def _init_schema(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS color_cache (
                cache_key TEXT PRIMARY KEY,
                payload_json TEXT NOT NULL,
                updated_at REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS lyrics_cache (
                cache_key TEXT PRIMARY KEY,
                payload_json TEXT NOT NULL,
                updated_at REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                token_info_blob TEXT NOT NULL,
                user_json TEXT,
                created_at REAL NOT NULL,
                last_accessed_at REAL NOT NULL,
                expires_at REAL NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_sessions_expires_at
                ON sessions (expires_at);

            CREATE TABLE IF NOT EXISTS oauth_states (
                state TEXT PRIMARY KEY,
                created_at REAL NOT NULL
            );
            """
        )
        self._conn.commit()

    @staticmethod
    def _validate_kv_table(table: str) -> str:
        if table not in _ALLOWED_KV_TABLES:
            raise ValueError(f"Tabla KV no permitida: {table}")
        return table

    def get_kv(self, table: KVTable, key: str) -> str | None:
        tbl = self._validate_kv_table(table)
        with self._lock:
            row = self._conn.execute(
                f"SELECT payload_json FROM {tbl} WHERE cache_key = ?",
                (key,),
            ).fetchone()
            return str(row["payload_json"]) if row else None

    def set_kv(self, table: KVTable, key: str, payload_json: str) -> None:
        tbl = self._validate_kv_table(table)
        now = time.time()
        with self._lock:
            self._conn.execute(
                f"""
                INSERT INTO {tbl} (cache_key, payload_json, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(cache_key) DO UPDATE SET
                    payload_json = excluded.payload_json,
                    updated_at = excluded.updated_at
                """,
                (key, payload_json, now),
            )
            self._conn.commit()

    def set_many_kv(self, table: KVTable, items: dict[str, str]) -> None:
        if not items:
            return
        tbl = self._validate_kv_table(table)
        now = time.time()
        rows = [(key, payload_json, now) for key, payload_json in items.items()]
        with self._lock:
            self._conn.executemany(
                f"""
                INSERT INTO {tbl} (cache_key, payload_json, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(cache_key) DO UPDATE SET
                    payload_json = excluded.payload_json,
                    updated_at = excluded.updated_at
                """,
                rows,
            )
            self._conn.commit()

    def count_rows(self, table: str) -> int:
        if table not in {"color_cache", "lyrics_cache", "sessions", "oauth_states"}:
            raise ValueError(f"Tabla no permitida: {table}")
        with self._lock:
            row = self._conn.execute(f"SELECT COUNT(*) AS cnt FROM {table}").fetchone()
            return int(row["cnt"]) if row else 0

    # --- OAuth CSRF states ---

    def put_oauth_state(self, state: str, max_age_seconds: int = 900) -> None:
        now = time.time()
        cutoff = now - max_age_seconds
        with self._lock:
            self._conn.execute("DELETE FROM oauth_states WHERE created_at < ?", (cutoff,))
            self._conn.execute(
                "INSERT OR REPLACE INTO oauth_states (state, created_at) VALUES (?, ?)",
                (state, now),
            )
            self._conn.commit()

    def pop_oauth_state(self, state: str, max_age_seconds: int = 900) -> bool:
        if not state:
            return False
        now = time.time()
        with self._lock:
            row = self._conn.execute(
                "SELECT created_at FROM oauth_states WHERE state = ?",
                (state,),
            ).fetchone()
            if not row:
                return False
            self._conn.execute("DELETE FROM oauth_states WHERE state = ?", (state,))
            self._conn.commit()
            return (now - float(row["created_at"])) <= max_age_seconds

    # --- Spotify sessions ---

    def get_session_row(self, session_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute(
                """
                SELECT session_id, token_info_blob, user_json, created_at, last_accessed_at, expires_at
                FROM sessions
                WHERE session_id = ?
                """,
                (session_id,),
            ).fetchone()
            return dict(row) if row else None

    def upsert_session_row(
        self,
        session_id: str,
        token_info_blob: str,
        user_json: str | None,
        expires_at: float,
        created_at: float | None = None,
        last_accessed_at: float | None = None,
    ) -> None:
        now = time.time()
        created = created_at if created_at is not None else now
        accessed = last_accessed_at if last_accessed_at is not None else now
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO sessions (
                    session_id, token_info_blob, user_json, created_at, last_accessed_at, expires_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(session_id) DO UPDATE SET
                    token_info_blob = excluded.token_info_blob,
                    user_json = excluded.user_json,
                    last_accessed_at = excluded.last_accessed_at,
                    expires_at = excluded.expires_at
                """,
                (session_id, token_info_blob, user_json, created, accessed, expires_at),
            )
            self._conn.commit()

    def touch_session(self, session_id: str, expires_at: float) -> None:
        now = time.time()
        with self._lock:
            self._conn.execute(
                "UPDATE sessions SET last_accessed_at = ?, expires_at = ? WHERE session_id = ?",
                (now, expires_at, session_id),
            )
            self._conn.commit()

    def delete_session_row(self, session_id: str) -> None:
        with self._lock:
            self._conn.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
            self._conn.commit()

    def purge_expired_sessions(self, now: float | None = None) -> int:
        ts = now if now is not None else time.time()
        with self._lock:
            cursor = self._conn.execute("DELETE FROM sessions WHERE expires_at < ?", (ts,))
            self._conn.commit()
            return int(cursor.rowcount)

    # --- One-time legacy JSON migration ---

    def migrate_legacy_json(
        self,
        data_dir: Path,
        session_secret: str = "",
        default_session_ttl: int = 60 * 60 * 24 * 14,
    ) -> dict[str, int]:
        """Import legacy JSON caches/sessions into empty SQLite tables (idempotent)."""
        imported = {"color_cache": 0, "lyrics_cache": 0, "sessions": 0}
        if not data_dir.exists():
            return imported

        imported["color_cache"] = self._migrate_kv_json("color_cache", data_dir / "color_cache.json")
        imported["lyrics_cache"] = self._migrate_kv_json("lyrics_cache", data_dir / "lyrics_cache.json")
        imported["sessions"] = self._migrate_sessions_json(
            data_dir / "sessions.json",
            session_secret=session_secret,
            default_session_ttl=default_session_ttl,
        )
        return imported

    def _migrate_kv_json(self, table: KVTable, json_path: Path) -> int:
        if not json_path.is_file() or self.count_rows(table) > 0:
            return 0
        try:
            with open(json_path, encoding="utf-8") as fh:
                raw = json.load(fh)
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("No se pudo migrar %s: %s", json_path.name, exc)
            return 0
        if not isinstance(raw, dict):
            return 0

        items: dict[str, str] = {}
        for key, value in raw.items():
            if isinstance(key, str) and isinstance(value, dict):
                items[key] = json.dumps(value, ensure_ascii=False)
        if items:
            self.set_many_kv(table, items)
            logger.info("Migrados %d registros desde %s a SQLite (%s).", len(items), json_path.name, table)
        return len(items)

    def _migrate_sessions_json(
        self,
        json_path: Path,
        session_secret: str,
        default_session_ttl: int,
    ) -> int:
        if not json_path.is_file() or self.count_rows("sessions") > 0:
            return 0
        try:
            with open(json_path, encoding="utf-8") as fh:
                raw = json.load(fh)
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("No se pudo migrar %s: %s", json_path.name, exc)
            return 0
        if not isinstance(raw, dict):
            return 0

        now = time.time()
        expires_at = now + default_session_ttl
        count = 0
        with self._lock:
            for sid, item in raw.items():
                if not isinstance(sid, str) or not isinstance(item, dict):
                    continue
                token_info = item.get("token_info")
                if not isinstance(token_info, dict):
                    continue
                token_blob = encrypt_secret(json.dumps(token_info, ensure_ascii=False), session_secret)
                user = item.get("user")
                user_json = json.dumps(user, ensure_ascii=False) if isinstance(user, dict) else None
                self._conn.execute(
                    """
                    INSERT OR IGNORE INTO sessions (
                        session_id, token_info_blob, user_json, created_at, last_accessed_at, expires_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (sid, token_blob, user_json, now, now, expires_at),
                )
                count += 1
            if count:
                self._conn.commit()
                logger.info("Migradas %d sesiones desde %s a SQLite.", count, json_path.name)
        return count

    def close(self) -> None:
        with self._lock:
            if not self._closed:
                self._closed = True
                self._conn.close()
