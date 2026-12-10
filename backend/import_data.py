
import csv
from pathlib import Path
from database import connect, create_tables
from detector import analyse_activity

BASE_DIR = Path(__file__).resolve().parent

create_tables()
con = connect()
cur = con.cursor()

with open(BASE_DIR / "data" / "agent_logs.csv") as f:
    rows = csv.DictReader(f)

    for row in rows:

        result = analyse_activity(row)

        cur.execute("""
        INSERT INTO activities
        (agent_id, requests, error_rate, response_time,
         token_usage, external_calls, is_anomaly)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            row["agent_id"],
            int(row["requests_per_minute"]),
            float(row["error_rate"]),
            int(row["response_time_ms"]),
            int(row["token_usage"]),
            int(row["external_calls"]),
            int(result["is_anomaly"])
        ))

        if result["is_anomaly"]:
            cur.execute("""
            INSERT INTO alerts
            (agent_id, anomaly_score, unusual_features)
            VALUES (?, ?, ?)
            """, (
                row["agent_id"],
                result["anomaly_score"],
                ", ".join(result["unusual_features"])
            ))

con.commit()

cur.execute("SELECT COUNT(*) FROM activities")
print("Activities imported:", cur.fetchone()[0])

cur.execute("SELECT COUNT(*) FROM alerts")
print("Alerts generated:", cur.fetchone()[0])

con.close()
