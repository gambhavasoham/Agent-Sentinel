
import sqlite3
from datetime import datetime

from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from database import connect
from detector import analyse_activity
from v8_inference import V8Inference
from rf_inference import RandomForestInference


app = FastAPI(title="AgentSentinel API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# Load models once when the API starts.
v8_model = V8Inference()
rf_model = RandomForestInference()


class Activity(BaseModel):
    agent_id: str
    requests_per_minute: int = Field(ge=0)
    error_rate: float = Field(ge=0, le=1)
    response_time_ms: int = Field(ge=0)
    token_usage: int = Field(ge=0)
    external_calls: int = Field(ge=0)
    event_timestamp: datetime | None = None
# --------------------------------------------------
# SHARED RISK CLASSIFICATION
# --------------------------------------------------

def get_risk_level(mad_flag, rf_flag, v8_flag):

    if mad_flag and rf_flag and v8_flag:
        return "Critical Risk"

    if mad_flag and rf_flag:
        return "High Risk"

    if mad_flag or rf_flag:
        return "Medium Risk"

    if v8_flag:
        return "Low Risk"

    return "Normal"


def activity_category(record):

    mad = record["mad_is_anomaly"]
    rf = record["rf_is_anomaly"]
    v8 = record["v8_is_anomaly"]

    # Historical suspicious records cannot be
    # reliably classified using detector defaults.
    if (
        mad == 0
        and rf == 0
        and v8 == 0
        and record["is_anomaly"] == 1
    ):
        return "Legacy / Unclassified"

    return get_risk_level(
        bool(mad),
        bool(rf),
        bool(v8)
    )


def alert_severity(alert):

    mad = alert["mad_is_anomaly"]
    rf = alert["rf_is_anomaly"]
    v8 = alert["v8_is_anomaly"]

    if (
        mad == 0
        and rf == 0
        and v8 == 0
    ):
        return "Legacy / Unclassified"

    return get_risk_level(
        bool(mad),
        bool(rf),
        bool(v8)
    )


def get_alert_category_sql():

    return """
        CASE
            WHEN COALESCE(mad_is_anomaly, 0) = 0
             AND COALESCE(rf_is_anomaly, 0) = 0
             AND COALESCE(v8_is_anomaly, 0) = 0
            THEN 'Legacy / Unclassified'

            WHEN mad_is_anomaly = 1
             AND rf_is_anomaly = 1
             AND v8_is_anomaly = 1
            THEN 'Critical Risk'

            WHEN mad_is_anomaly = 1
             AND rf_is_anomaly = 1
            THEN 'High Risk'

            WHEN mad_is_anomaly = 1
              OR rf_is_anomaly = 1
            THEN 'Medium Risk'

            WHEN v8_is_anomaly = 1
            THEN 'Low Risk'

            ELSE 'Normal'
        END
    """


# --------------------------------------------------
# HOME
# --------------------------------------------------

@app.get("/")
def home():
    return {
        "message": "AgentSentinel API is running"
    }


# --------------------------------------------------
# SUMMARY
# --------------------------------------------------

@app.get("/api/summary")
def summary():

    con = connect()
    con.row_factory = sqlite3.Row

    total = con.execute("""
        SELECT COUNT(*) AS total
        FROM activities
    """).fetchone()["total"]

    alerts = con.execute("""
        SELECT COUNT(*) AS total
        FROM alerts
    """).fetchone()["total"]

    rows = con.execute("""
        SELECT
            CASE
                WHEN COALESCE(mad_is_anomaly, 0) = 0
                 AND COALESCE(rf_is_anomaly, 0) = 0
                 AND COALESCE(v8_is_anomaly, 0) = 0
                 AND is_anomaly = 1
                THEN 'Legacy / Unclassified'

                WHEN COALESCE(mad_is_anomaly, 0) = 0
                 AND COALESCE(rf_is_anomaly, 0) = 0
                 AND COALESCE(v8_is_anomaly, 0) = 0
                THEN 'Normal'

                WHEN mad_is_anomaly = 1
                 AND rf_is_anomaly = 1
                 AND v8_is_anomaly = 1
                THEN 'Critical Risk'

                WHEN mad_is_anomaly = 1
                 AND rf_is_anomaly = 1
                THEN 'High Risk'

                WHEN mad_is_anomaly = 1
                  OR rf_is_anomaly = 1
                THEN 'Medium Risk'

                WHEN v8_is_anomaly = 1
                THEN 'Low Risk'

                ELSE 'Normal'
            END AS category,
            COUNT(*) AS total
        FROM activities
        GROUP BY category
    """).fetchall()

    con.close()

    risk_counts = {
        row["category"]: row["total"]
        for row in rows
    }

    return {
        "total_activities": total,
        "total_alerts": alerts,
        "normal_activities": risk_counts.get("Normal", 0),
        "legacy_activities": risk_counts.get(
            "Legacy / Unclassified", 0
        ),
        "classified_anomalies": sum(
            risk_counts.get(name, 0)
            for name in [
                "Low Risk",
                "Medium Risk",
                "High Risk",
                "Critical Risk"
            ]
        ),
        "risk_counts": risk_counts
    }


# --------------------------------------------------
# RECENT ACTIVITIES
# --------------------------------------------------

@app.get("/api/activities")
def activities(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0)
):
    con = connect()
    con.row_factory = sqlite3.Row

    rows = con.execute("""
        SELECT *
        FROM activities
        ORDER BY id DESC
        LIMIT ? OFFSET ?
    """, (limit, offset)).fetchall()

    con.close()

    return [dict(row) for row in rows]


# --------------------------------------------------
# COMPLETE RISK DISTRIBUTION
# --------------------------------------------------

@app.get("/api/risk-distribution")
def risk_distribution():

    con = connect()
    con.row_factory = sqlite3.Row

    rows = con.execute("""
        SELECT
            CASE
                WHEN COALESCE(mad_is_anomaly, 0) = 0
                 AND COALESCE(rf_is_anomaly, 0) = 0
                 AND COALESCE(v8_is_anomaly, 0) = 0
                 AND is_anomaly = 1
                THEN 'Legacy / Unclassified'

                WHEN COALESCE(mad_is_anomaly, 0) = 0
                 AND COALESCE(rf_is_anomaly, 0) = 0
                 AND COALESCE(v8_is_anomaly, 0) = 0
                THEN 'Normal'

                WHEN mad_is_anomaly = 1
                 AND rf_is_anomaly = 1
                 AND v8_is_anomaly = 1
                THEN 'Critical Risk'

                WHEN mad_is_anomaly = 1
                 AND rf_is_anomaly = 1
                THEN 'High Risk'

                WHEN mad_is_anomaly = 1
                  OR rf_is_anomaly = 1
                THEN 'Medium Risk'

                WHEN v8_is_anomaly = 1
                THEN 'Low Risk'

                ELSE 'Normal'
            END AS category,
            COUNT(*) AS total
        FROM activities
        GROUP BY category
    """).fetchall()

    con.close()

    return {
        row["category"]: row["total"]
        for row in rows
    }


# --------------------------------------------------
# COMPLETE TREND AGGREGATION
# --------------------------------------------------

@app.get("/api/activity-trends")
def activity_trends(
    interval: str = Query(default="hour")
):

    if interval not in ["hour", "day"]:
        raise HTTPException(
            status_code=400,
            detail="Interval must be hour or day"
        )

    if interval == "hour":
        time_format = "%Y-%m-%d %H:00:00"
    else:
        time_format = "%Y-%m-%d"

    category_sql = """
        CASE
            WHEN COALESCE(mad_is_anomaly, 0) = 0
             AND COALESCE(rf_is_anomaly, 0) = 0
             AND COALESCE(v8_is_anomaly, 0) = 0
             AND is_anomaly = 1
            THEN 'Legacy / Unclassified'

            WHEN COALESCE(mad_is_anomaly, 0) = 0
             AND COALESCE(rf_is_anomaly, 0) = 0
             AND COALESCE(v8_is_anomaly, 0) = 0
            THEN 'Normal'

            WHEN mad_is_anomaly = 1
             AND rf_is_anomaly = 1
             AND v8_is_anomaly = 1
            THEN 'Critical Risk'

            WHEN mad_is_anomaly = 1
             AND rf_is_anomaly = 1
            THEN 'High Risk'

            WHEN mad_is_anomaly = 1
              OR rf_is_anomaly = 1
            THEN 'Medium Risk'

            WHEN v8_is_anomaly = 1
            THEN 'Low Risk'

            ELSE 'Normal'
        END
    """

    con = connect()
    con.row_factory = sqlite3.Row

    query = f"""
        SELECT
            strftime(?, created_at) AS timestamp,
            {category_sql} AS category,
            COUNT(*) AS total
        FROM activities
        WHERE created_at IS NOT NULL
          AND strftime(?, created_at) IS NOT NULL
        GROUP BY timestamp, category
        ORDER BY timestamp
    """

    rows = con.execute(
        query,
        (time_format, time_format)
    ).fetchall()

    con.close()

    groups = {}

    for row in rows:

        timestamp = row["timestamp"]

        if timestamp not in groups:
            groups[timestamp] = {
                "timestamp": timestamp,
                "Normal": 0,
                "Low Risk": 0,
                "Medium Risk": 0,
                "High Risk": 0,
                "Critical Risk": 0,
                "Legacy / Unclassified": 0
            }

        groups[timestamp][row["category"]] = row["total"]

    return list(groups.values())


# --------------------------------------------------
# ALERTS
# --------------------------------------------------

@app.get("/api/alerts")
def alerts(
    search: str = "",
    severity: str = "",
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0)
):
    con = connect()
    con.row_factory = sqlite3.Row

    query = "SELECT * FROM alerts WHERE 1=1"
    params = []

    if search:
        query += """
            AND (
                agent_id LIKE ?
                OR unusual_features LIKE ?
            )
        """
        params.extend([
            f"%{search}%",
            f"%{search}%"
        ])

    if severity:
        severity_map = {
            "low": "Low Risk",
            "medium": "Medium Risk",
            "high": "High Risk",
            "critical": "Critical Risk",
            "legacy": "Legacy / Unclassified",
            "unclassified": "Legacy / Unclassified"
        }

        selected = severity_map.get(severity.lower())

        if selected is None:
            con.close()
            raise HTTPException(
                status_code=400,
                detail="Invalid severity"
            )

        query += f"""
            AND ({get_alert_category_sql()}) = ?
        """
        params.append(selected)

    query += " ORDER BY id DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    rows = con.execute(query, params).fetchall()

    con.close()

    results = []

    for row in rows:
        alert = dict(row)
        alert["severity"] = alert_severity(alert)
        results.append(alert)

    return results

# --------------------------------------------------
# ALERT DETAILS
# --------------------------------------------------

@app.get("/api/alerts/{alert_id}")
def alert_details(alert_id: int):

    con = connect()
    con.row_factory = sqlite3.Row

    row = con.execute("""
        SELECT *
        FROM alerts
        WHERE id = ?
    """, (alert_id,)).fetchone()

    con.close()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Alert not found"
        )

    alert = dict(row)
    alert["severity"] = alert_severity(alert)

    return alert


# --------------------------------------------------
# ANALYSE ACTIVITY
# --------------------------------------------------

@app.post("/api/analyse")
def analyse(data: Activity):

    activity = data.model_dump()

    # Run all three detectors independently.
    mad_result = analyse_activity(activity)
    v8_result = v8_model.predict(activity)
    rf_result = rf_model.predict(activity)

    mad_flag = bool(mad_result["is_anomaly"])
    v8_flag = bool(v8_result["is_anomaly"])
    rf_flag = bool(rf_result["is_anomaly"])

    # One shared three-model risk policy.
    risk_level = get_risk_level(
        mad_flag,
        rf_flag,
        v8_flag
    )

    # Any detector-positive result is anomalous.
    any_anomaly = (
        mad_flag or rf_flag or v8_flag
    )

    reasons = []

    if mad_flag:
        reasons.extend(
            [
                "MAD: " + feature
                for feature in mad_result["unusual_features"]
            ]
        )

    if v8_flag:
        reasons.append(
            "Isolation Forest V8 detected unusual behaviour"
        )

    if rf_flag:
        reasons.append(
            "Random Forest V1 classified activity as suspicious"
        )

    if activity["event_timestamp"]:
        created_at = activity["event_timestamp"].astimezone().isoformat(
            timespec="seconds"
    )
    else:
        created_at = datetime.now().astimezone().isoformat(
            timespec="seconds"
    )

    con = connect()
    cur = con.cursor()

    cur.execute("""
        INSERT INTO activities (
            agent_id,
            requests,
            error_rate,
            response_time,
            token_usage,
            external_calls,
            is_anomaly,
            created_at,
            mad_is_anomaly,
            v8_score,
            v8_is_anomaly,
            risk_level,
            rf_probability,
            rf_is_anomaly
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        activity["agent_id"],
        activity["requests_per_minute"],
        activity["error_rate"],
        activity["response_time_ms"],
        activity["token_usage"],
        activity["external_calls"],
        int(any_anomaly),
        created_at,
        int(mad_flag),
        v8_result["anomaly_score"],
        int(v8_flag),
        risk_level,
        rf_result["anomaly_probability"],
        int(rf_flag)
    ))

    # Every detector-positive activity creates an alert.
    if any_anomaly:

        cur.execute("""
            INSERT INTO alerts (
                agent_id,
                anomaly_score,
                unusual_features,
                created_at,
                mad_is_anomaly,
                v8_score,
                v8_is_anomaly,
                risk_level,
                rf_probability,
                rf_is_anomaly
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            activity["agent_id"],
            mad_result["anomaly_score"],
            ", ".join(reasons),
            created_at,
            int(mad_flag),
            v8_result["anomaly_score"],
            int(v8_flag),
            risk_level,
            rf_result["anomaly_probability"],
            int(rf_flag)
        ))

    con.commit()
    con.close()

    return {
        "agent_id": activity["agent_id"],
        "created_at": created_at,

        **mad_result,

        "mad_is_anomaly": mad_flag,

        "v8_score": v8_result["anomaly_score"],
        "v8_is_anomaly": v8_flag,
        "v8_threshold": v8_result["threshold"],

        "rf_prediction": rf_result["prediction"],
        "rf_probability": rf_result["anomaly_probability"],
        "rf_normal_probability": rf_result["normal_probability"],
        "rf_is_anomaly": rf_flag,

        "is_anomaly": any_anomaly,
        "risk_level": risk_level,
        "severity": risk_level if any_anomaly else None,
        "alert_reasons": reasons
    }
