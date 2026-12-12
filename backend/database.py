import sqlite3
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

DB_PATH = Path(
    os.environ.get(
        "AGENTSENTINEL_DB",
        str(BASE_DIR / "agentsentinel.db")
    )
)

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

    # Additive migrations: preserve existing records and columns.
    migrations = {
        "activities": {
            "mad_is_anomaly": "INTEGER DEFAULT 0",
            "v8_score": "REAL",
            "v8_is_anomaly": "INTEGER DEFAULT 0",
            "risk_level": "TEXT DEFAULT 'Low'",
            "rf_probability": "REAL",
            "rf_is_anomaly": "INTEGER DEFAULT 0"
        },
        "alerts": {
            "mad_is_anomaly": "INTEGER DEFAULT 0",
            "v8_score": "REAL",
            "v8_is_anomaly": "INTEGER DEFAULT 0",
            "risk_level": "TEXT DEFAULT 'Low'",
            "rf_probability": "REAL",
            "rf_is_anomaly": "INTEGER DEFAULT 0"
        }
    }

    for table, columns in migrations.items():
        cur.execute(f"PRAGMA table_info({table})")
        existing = {row[1] for row in cur.fetchall()}

        for column, definition in columns.items():
            if column not in existing:
                cur.execute(
                    f"ALTER TABLE {table} "
                    f"ADD COLUMN {column} {definition}"
                )

    con.commit()
    con.close()


if __name__ == "__main__":
    create_tables()
    print("AgentSentinel database updated!")
