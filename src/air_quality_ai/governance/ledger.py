"""Tamper-evident SHA-256 chained SQLite audit ledger."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

GENESIS_HASH = "0" * 64


def _compute_hash(seq: int, ts: str, stage: str, event_type: str, payload_json: str, prev_hash: str) -> str:
    msg = f"{seq}|{ts}|{stage}|{event_type}|{payload_json}|{prev_hash}".encode("utf-8")
    return hashlib.sha256(msg).hexdigest()


class AuditLedger:
    """Append-only SQLite ledger with cryptographic SHA-256 hash chaining."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.path) as con:
            con.execute(
                """
                CREATE TABLE IF NOT EXISTS audit_events (
                    seq INTEGER PRIMARY KEY,
                    ts_utc TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    prev_hash TEXT NOT NULL,
                    event_hash TEXT NOT NULL
                )
                """
            )
            con.commit()

    def reset(self) -> None:
        with sqlite3.connect(self.path) as con:
            con.execute("DELETE FROM audit_events")
            con.commit()

    def append(self, stage: str, event_type: str, payload: dict[str, Any]) -> str:
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        payload_json = json.dumps(payload, sort_keys=True, ensure_ascii=False)
        with sqlite3.connect(self.path) as con:
            row = con.execute(
                "SELECT seq, event_hash FROM audit_events ORDER BY seq DESC LIMIT 1"
            ).fetchone()
            if row is None:
                seq, prev_hash = 1, GENESIS_HASH
            else:
                seq, prev_hash = int(row[0]) + 1, str(row[1])
            ev_hash = _compute_hash(seq, ts, stage, event_type, payload_json, prev_hash)
            con.execute(
                "INSERT INTO audit_events VALUES (?,?,?,?,?,?,?)",
                (seq, ts, stage, event_type, payload_json, prev_hash, ev_hash),
            )
            con.commit()
        return ev_hash

    def verify(self) -> dict[str, Any]:
        with sqlite3.connect(self.path) as con:
            rows = con.execute(
                "SELECT seq, ts_utc, stage, event_type, payload_json, prev_hash, event_hash "
                "FROM audit_events ORDER BY seq ASC"
            ).fetchall()
        expected_prev = GENESIS_HASH
        for i, (seq, ts, stage, ev_type, payload_json, prev_h, ev_h) in enumerate(rows, start=1):
            if seq != i or prev_h != expected_prev:
                return {"valid": False, "rows": len(rows), "broken_at": seq, "reason": "chain_mismatch"}
            recomputed = _compute_hash(seq, ts, stage, ev_type, payload_json, prev_h)
            if recomputed != ev_h:
                return {"valid": False, "rows": len(rows), "broken_at": seq, "reason": "hash_tampered"}
            expected_prev = ev_h
        return {
            "valid": True,
            "rows": len(rows),
            "head_hash": expected_prev,
        }

    def recent_events(self, limit: int = 20) -> list[dict[str, Any]]:
        with sqlite3.connect(self.path) as con:
            rows = con.execute(
                "SELECT seq, ts_utc, stage, event_type, payload_json, event_hash "
                "FROM audit_events ORDER BY seq DESC LIMIT ?",
                (int(limit),),
            ).fetchall()
        return [
            {
                "seq": int(r[0]),
                "ts_utc": r[1],
                "stage": r[2],
                "event_type": r[3],
                "payload": json.loads(r[4]),
                "event_hash": r[5],
            }
            for r in rows
        ]
