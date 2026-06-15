# debate_store.py
import sqlite3
import json
from datetime import datetime

DB_PATH = "debates.db"


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS debates (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            topic       TEXT,
            winner      TEXT,
            for_score   INTEGER,
            against_score INTEGER,
            result_json TEXT,
            created_at  TEXT
        )
    """)
    conn.commit()
    conn.close()


def save_debate(topic: str, result: dict):
    conn    = get_conn()
    verdict = result.get("verdict", {})
    conn.execute(
        "INSERT INTO debates "
        "(topic, winner, for_score, against_score, result_json, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (
            topic,
            verdict.get("winner", ""),
            verdict.get("for_total", 0),
            verdict.get("against_total", 0),
            json.dumps(result),
            datetime.now().isoformat()
        )
    )
    conn.commit()
    conn.close()


def get_past_debates() -> list[dict]:
    conn = get_conn()
    rows = conn.execute(
        "SELECT id, topic, winner, for_score, against_score, created_at "
        "FROM debates ORDER BY created_at DESC LIMIT 20"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_debate(debate_id: int) -> dict:
    conn = get_conn()
    row  = conn.execute(
        "SELECT * FROM debates WHERE id = ?", (debate_id,)
    ).fetchone()
    conn.close()
    if row:
        d = dict(row)
        d["result"] = json.loads(d["result_json"])
        return d
    return {}