"""SQLite 数据存储实现。"""
from __future__ import annotations
import json, sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any
from .models import DataRecord, ExperimentSession, SessionSummary
from .store import DataStore
def _encode_parsed(val: Any) -> str | None:
    if val is None: return None
    return json.dumps(val, default=str, ensure_ascii=False)
def _decode_parsed(val: str | None) -> Any:
    if val is None: return None
    try: return json.loads(val)
    except (json.JSONDecodeError, TypeError): return val
class SQLiteStore(DataStore):
    def __init__(self, db_path: str | Path = "labctl_data.db") -> None:
        self.db_path = Path(db_path)
        self.conn: sqlite3.Connection | None = None
    def _get_conn(self) -> sqlite3.Connection:
        if self.conn is None:
            self.conn = sqlite3.connect(str(self.db_path))
            self.conn.execute("PRAGMA journal_mode=WAL")
            self.conn.execute("PRAGMA foreign_keys=ON")
            self._init_tables()
        return self.conn
    def _init_tables(self) -> None:
        c = self._get_conn()
        c.execute("""
            CREATE TABLE IF NOT EXISTS data_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                device_id TEXT NOT NULL,
                capability TEXT DEFAULT '',
                command TEXT DEFAULT '',
                raw_data BLOB,
                parsed_data TEXT,
                status TEXT DEFAULT 'success',
                session_id TEXT,
                error_message TEXT,
                elapsed_ms REAL DEFAULT 0.0
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS experiment_sessions (
                session_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                description TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                finished_at TEXT,
                status TEXT DEFAULT 'running',
                total_steps INTEGER DEFAULT 0,
                completed_steps INTEGER DEFAULT 0,
                failed_steps INTEGER DEFAULT 0
            )
        """)
        c.commit()
    def write(self, record: DataRecord) -> None:
        c = self._get_conn()
        c.execute(
            "INSERT INTO data_records (timestamp,device_id,capability,command,raw_data,parsed_data,status,session_id,error_message,elapsed_ms) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (record.timestamp.isoformat(), record.device_id, record.capability, record.command,
             record.raw_data, _encode_parsed(record.parsed_data), record.status,
             record.session_id, record.error_message, record.elapsed_ms),
        )
        c.commit()
    def write_batch(self, records: list[DataRecord]) -> None:
        c = self._get_conn()
        rows = [
            (r.timestamp.isoformat(), r.device_id, r.capability, r.command,
             r.raw_data, _encode_parsed(r.parsed_data), r.status,
             r.session_id, r.error_message, r.elapsed_ms)
            for r in records
        ]
        c.executemany("INSERT INTO data_records VALUES (NULL,?,?,?,?,?,?,?,?,?,?)", rows)
        c.commit()
    def query(
        self, device_id: str | None = None, session_id: str | None = None,
        command: str | None = None,
        start_time: datetime | None = None, end_time: datetime | None = None,
        limit: int = 1000,
    ) -> list[DataRecord]:
        c = self._get_conn()
        sql = "SELECT * FROM data_records WHERE 1=1"
        params: list[Any] = []
        if device_id: sql += " AND device_id=?"; params.append(device_id)
        if session_id: sql += " AND session_id=?"; params.append(session_id)
        if command: sql += " AND command=?"; params.append(command)
        if start_time: sql += " AND timestamp>=?"; params.append(start_time.isoformat())
        if end_time: sql += " AND timestamp<=?"; params.append(end_time.isoformat())
        sql += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)
        cur = c.execute(sql, params)
        cols = [d[0] for d in cur.description]
        out: list[DataRecord] = []
        for row in cur.fetchall():
            d = dict(zip(cols, row))
            raw = d.get("raw_data")
            out.append(DataRecord(
                timestamp=datetime.fromisoformat(d["timestamp"]),
                device_id=d["device_id"], capability=d.get("capability",""),
                command=d.get("command",""),
                raw_data=raw if isinstance(raw, bytes) else (raw.encode() if raw else None),
                parsed_data=_decode_parsed(d.get("parsed_data")),
                status=d.get("status","success"), session_id=d.get("session_id"),
                error_message=d.get("error_message"), elapsed_ms=float(d.get("elapsed_ms",0.0)),
            ))
        return out
    def replay_session(self, session_id: str) -> list[DataRecord]:
        return self.query(session_id=session_id, limit=100000)
    def create_session(self, session: ExperimentSession) -> None:
        c = self._get_conn()
        c.execute(
            "INSERT OR REPLACE INTO experiment_sessions VALUES (?,?,?,?,?,?,?,?,?)",
            (session.session_id, session.name, session.description,
             session.created_at.isoformat(),
             session.finished_at.isoformat() if session.finished_at else None,
             session.status, session.total_steps,
             session.completed_steps, session.failed_steps),
        )
        c.commit()
    def update_session(self, session: ExperimentSession) -> None:
        self.create_session(session)
    def get_session(self, session_id: str) -> ExperimentSession | None:
        row = self._get_conn().execute(
            "SELECT * FROM experiment_sessions WHERE session_id=?", (session_id,)
        ).fetchone()
        if row is None: return None
        return ExperimentSession(
            session_id=row[0], name=row[1], description=row[2],
            created_at=datetime.fromisoformat(row[3]),
            finished_at=datetime.fromisoformat(row[4]) if row[4] else None,
            status=row[5], total_steps=row[6],
            completed_steps=row[7], failed_steps=row[8],
        )
    def list_sessions(self, limit: int = 50, status: str | None = None) -> list[SessionSummary]:
        conn = self._get_conn()
        sql = "SELECT * FROM experiment_sessions WHERE 1=1"
        params: list[Any] = []
        if status: sql += " AND status=?"; params.append(status)
        sql += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        results: list[SessionSummary] = []
        for row in conn.execute(sql, params).fetchall():
            total = (row[6] or 1) if row[6] else 1
            results.append(SessionSummary(
                session_id=row[0], name=row[1], status=row[5],
                started=datetime.fromisoformat(row[3]),
                finished=datetime.fromisoformat(row[4]) if row[4] else None,
                total_steps=total,
                success_rate=(row[7] or 0) / total,
            ))
        return results
    def close(self) -> None:
        if self.conn is not None:
            self.conn.close()
            self.conn = None
