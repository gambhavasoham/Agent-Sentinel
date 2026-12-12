
import csv
from datetime import datetime, timedelta
from database import connect

CSV_FILE = "DATA/risk_test_logs.csv"

RISK_FLAGS = {
    "Normal": (0, 0, 0),
    "Low": (0, 0, 1),
    "Medium": (1, 0, 0),
    "High": (1, 1, 0),
    "Critical": (1, 1, 1)
}

RISK_NAMES = {
    "Normal": "Normal",
    "Low": "Low Risk",
    "Medium": "Medium Risk",
    "High": "High Risk",
    "Critical": "Critical Risk"
}

with open(CSV_FILE, newline="") as file:
    source_rows = list(csv.DictReader(file))

if len(source_rows) != 200:
    raise ValueError("Expected exactly 200 source records.")

demo_rows = []
alert_rows = []

start_time = datetime.now().astimezone() - timedelta(days=7)

for repeat in range(10):
    for index, row in enumerate(source_rows):

        category = row["scenario_category"].strip()

        if category not in RISK_FLAGS:
            raise ValueError(f"Unknown category: {category}")

        mad, rf, v8 = RISK_FLAGS[category]
        risk_name = RISK_NAMES[category]

        agent_id = f"DEMO_{repeat + 1}_{row['agent_id']}"

        event_time = (
            start_time + timedelta(minutes=repeat * 200 + index)
        ).isoformat(timespec="seconds")

        is_anomaly = 0 if category == "Normal" else 1

        demo_rows.append((
            agent_id,
            int(row["requests_per_minute"]),
            float(row["error_rate"]),
            int(row["response_time_ms"]),
            int(row["token_usage"]),
            int(row["external_calls"]),
            is_anomaly,
            event_time,
            mad,
            None,
            v8,
            risk_name,
            None,
            rf
        ))

        if is_anomaly:
            alert_rows.append((
                agent_id,
                None,
                f"Synthetic demo scenario: {category}",
                event_time,
                mad,
                None,
                v8,
                risk_name,
                None,
                rf
            ))

con = connect()

try:
    # This script uses the separate test database.
    con.execute("DELETE FROM activities")
    con.execute("DELETE FROM alerts")

    con.executemany("""
        INSERT INTO activities (
            agent_id, requests, error_rate, response_time,
            token_usage, external_calls, is_anomaly, created_at,
            mad_is_anomaly, v8_score, v8_is_anomaly,
            risk_level, rf_probability, rf_is_anomaly
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, demo_rows)

    con.executemany("""
        INSERT INTO alerts (
            agent_id, anomaly_score, unusual_features, created_at,
            mad_is_anomaly, v8_score, v8_is_anomaly,
            risk_level, rf_probability, rf_is_anomaly
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, alert_rows)

    con.commit()

    print("Demo data imported successfully!")
    print("Activities:", len(demo_rows))
    print("Alerts:", len(alert_rows))

    print("\nRisk distribution:")
    for category, count in con.execute("""
        SELECT risk_level, COUNT(*)
        FROM activities
        GROUP BY risk_level
    """):
        print(category, ":", count)

except Exception:
    con.rollback()
    raise

finally:
    con.close()
