"""SQLite persistence for sessions and decisions."""
import json
import os
import sqlite3
import stat
from datetime import datetime, timezone

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def db_path():
    env = os.environ.get("CYBERSIM_DB")
    if env:
        return env
    return os.path.join(PROJECT_ROOT, "data", "cybersim.db")


def _connect():
    p = db_path()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    new = not os.path.exists(p)
    conn = sqlite3.connect(p, timeout=10)
    conn.row_factory = sqlite3.Row
    if new:
        try:
            os.chmod(p, stat.S_IRUSR | stat.S_IWUSR)
        except OSError:
            pass
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    conn = _connect()
    try:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS sessions (
            sessionId TEXT PRIMARY KEY,
            scenarioId TEXT NOT NULL,
            state TEXT NOT NULL,
            createdAt TEXT NOT NULL,
            updatedAt TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS decisions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sessionId TEXT NOT NULL,
            node TEXT NOT NULL,
            choice TEXT NOT NULL,
            effects TEXT,
            feedback TEXT,
            ts TEXT NOT NULL,
            FOREIGN KEY (sessionId) REFERENCES sessions(sessionId) ON DELETE CASCADE
        );
        """)
        conn.commit()
    finally:
        conn.close()


def _now():
    return datetime.now(timezone.utc).isoformat()


def create_session(state):
    conn = _connect()
    try:
        now = _now()
        conn.execute(
            "INSERT INTO sessions (sessionId, scenarioId, state, createdAt, updatedAt) VALUES (?,?,?,?,?)",
            (state["sessionId"], state["scenarioId"], json.dumps(state), now, now),
        )
        conn.commit()
    finally:
        conn.close()


def get_session(session_id):
    conn = _connect()
    try:
        row = conn.execute("SELECT state FROM sessions WHERE sessionId=?", (session_id,)).fetchone()
        if row is None:
            return None
        return json.loads(row["state"])
    finally:
        conn.close()


def update_session(state):
    conn = _connect()
    try:
        conn.execute(
            "UPDATE sessions SET scenarioId=?, state=?, updatedAt=? WHERE sessionId=?",
            (state["scenarioId"], json.dumps(state), _now(), state["sessionId"]),
        )
        if conn.total_changes == 0:
            create_session(state)
        conn.commit()
    finally:
        conn.close()


def record_decision(session_id, node, choice, effects, feedback):
    conn = _connect()
    try:
        conn.execute(
            "INSERT INTO decisions (sessionId, node, choice, effects, feedback, ts) VALUES (?,?,?,?,?,?)",
            (session_id, node, choice, json.dumps(effects or {}), feedback or "", _now()),
        )
        conn.commit()
    finally:
        conn.close()


def list_sessions():
    conn = _connect()
    try:
        rows = conn.execute(
            "SELECT sessionId, scenarioId, state, createdAt, updatedAt FROM sessions ORDER BY updatedAt DESC"
        ).fetchall()
        out = []
        for r in rows:
            st = json.loads(r["state"])
            out.append({
                "sessionId": r["sessionId"],
                "scenarioId": r["scenarioId"],
                "status": st.get("status"),
                "startedAt": st.get("startedAt"),
                "endedAt": st.get("endedAt"),
                "scores": st.get("scores"),
                "createdAt": r["createdAt"],
                "updatedAt": r["updatedAt"],
            })
        return out
    finally:
        conn.close()


def delete_session(session_id):
    conn = _connect()
    try:
        conn.execute("DELETE FROM decisions WHERE sessionId=?", (session_id,))
        cur = conn.execute("DELETE FROM sessions WHERE sessionId=?", (session_id,))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    print("db initialized at", db_path())
