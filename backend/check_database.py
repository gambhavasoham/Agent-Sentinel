import sqlite3

con = sqlite3.connect("agentsentinel.db")

for table in ["activities", "alerts"]:
    print("\n---", table.upper(), "---")

    columns = con.execute(
        f"PRAGMA table_info({table})"
    ).fetchall()

    print("Columns:", [c[1] for c in columns])

    if table == "activities":
        query = """
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN is_anomaly = 1 THEN 1 ELSE 0 END) AS suspicious,
            SUM(CASE WHEN mad_is_anomaly IS NULL THEN 1 ELSE 0 END) AS mad_missing,
            SUM(CASE WHEN v8_is_anomaly IS NULL THEN 1 ELSE 0 END) AS v8_missing,
            SUM(CASE WHEN rf_is_anomaly IS NULL THEN 1 ELSE 0 END) AS rf_missing,
            SUM(CASE
                WHEN is_anomaly = 1
                AND COALESCE(mad_is_anomaly, 0) = 0
                AND COALESCE(v8_is_anomaly, 0) = 0
                AND COALESCE(rf_is_anomaly, 0) = 0
                THEN 1 ELSE 0
            END) AS suspicious_without_detector_flags
        FROM activities
        """
        print("Data:", con.execute(query).fetchone())

con.close()
