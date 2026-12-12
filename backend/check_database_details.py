import sqlite3

con = sqlite3.connect("agentsentinel.db")

print("\n--- ACTIVITY DETECTOR COMBINATIONS ---")

query = """
SELECT
    mad_is_anomaly,
    rf_is_anomaly,
    v8_is_anomaly,
    is_anomaly,
    risk_level,
    COUNT(*)
FROM activities
GROUP BY
    mad_is_anomaly,
    rf_is_anomaly,
    v8_is_anomaly,
    is_anomaly,
    risk_level
ORDER BY COUNT(*) DESC
"""

for row in con.execute(query):
    print(row)

print("\n--- ALERT SUMMARY ---")

query = """
SELECT
    COUNT(*),
    SUM(CASE WHEN mad_is_anomaly = 1 THEN 1 ELSE 0 END),
    SUM(CASE WHEN rf_is_anomaly = 1 THEN 1 ELSE 0 END),
    SUM(CASE WHEN v8_is_anomaly = 1 THEN 1 ELSE 0 END)
FROM alerts
"""

print(con.execute(query).fetchone())

print("\n--- ACTIVITY AND ALERT TOTALS ---")

print("Activities:", con.execute(
    "SELECT COUNT(*) FROM activities"
).fetchone()[0])

print("Suspicious activities:", con.execute(
    "SELECT COUNT(*) FROM activities WHERE is_anomaly = 1"
).fetchone()[0])

print("Alerts:", con.execute(
    "SELECT COUNT(*) FROM alerts"
).fetchone()[0])

con.close()
