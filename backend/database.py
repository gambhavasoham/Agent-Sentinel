
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "agentsentinel.db"


def connect():
    return sqlite3.connect(DB_PATH)


def create_tables():

    con = connect()
    cur = con.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS activities (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        agent_id TEXT,
        requests INTEGER,
        error_rate REAL,
        response_time INTEGER,
        token_usage INTEGER,
        external_calls INTEGER,
        is_anomaly INTEGER,
        created_at TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS alerts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        agent_id TEXT,
        anomaly_score INTEGER,
        unusual_features TEXT,
        created_at TEXT
    )
    """)

    # Add timestamp columns to existing databases
    cur.execute("PRAGMA table_info(activities)")
    activity_columns = [row[1] for row in cur.fetchall()]

    if "created_at" not in activity_columns:
        cur.execute("ALTER TABLE activities ADD COLUMN created_at TEXT")

    cur.execute("PRAGMA table_info(alerts)")
    alert_columns = [row[1] for row in cur.fetchall()]

    if "created_at" not in alert_columns:
        cur.execute("ALTER TABLE alerts ADD COLUMN created_at TEXT")

    con.commit()
    con.close()


if __name__ == "__main__":
    create_tables()
    print("AgentSentinel database updated!")
