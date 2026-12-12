
import sqlite3
from datetime import datetime

from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from database import connect
from detector import analyse_activity
from v8_inference import V8Inference


app = FastAPI(title="AgentSentinel API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# Load V8 once when the API starts.
v8_model = V8Inference()


class Activity(BaseModel):
    agent_id: str
    requests_per_minute: int = Field(ge=0)
    error_rate: float = Field(ge=0, le=1)
    response_time_ms: int = Field(ge=0)
    token_usage: int = Field(ge=0)
    external_calls: int = Field(ge=0)


def get_severity(score):
    if score >= 4:
        return "High"
    elif score >= 2:
        return "Medium"
    return "Low"


def get_risk_level(mad_result, v8_result):
    mad_flag = mad_result["is_anomaly"]
    v8_flag = v8_result["is_anomaly"]

    if mad_flag and v8_flag:
        return "High"
    elif mad_flag:
        return "Medium"
    elif v8_flag:
        return "Low"

    return "Low"


def alert_severity(alert):
    # New alerts use the hybrid risk policy.
    if alert.get("mad_is_anomaly") or alert.get("v8_is_anomaly"):
        return alert["risk_level"]

    # Compatibility with alerts created before the hybrid integration.
    return get_severity(alert["anomaly_score"])


@app.get("/")
def home():
    return {"message": "AgentSentinel API is running"}


@app.get("/api/summary")
def summary():
    con = connect()
    cur = con.cursor()

    cur.execute("SELECT COUNT(*) FROM activities")
    total = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM alerts")
    alerts = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM activities WHERE is_anomaly = 0")
    normal = cur.fetchone()[0]

    con.close()

    return {
        "total_activities": total,
        "total_alerts": alerts,
        "normal_activities": normal
    }


@app.get("/api/activities")
def activities():
    con = connect()
    con.row_factory = sqlite3.Row

    rows = con.execute(
        "SELECT * FROM activities ORDER BY id DESC LIMIT 100"
    ).fetchall()

    con.close()
    return [dict(row) for row in rows]


@app.get("/api/alerts")
def alerts(
    search: str = "",
    severity: str = "",
    limit: int = Query(default=100, ge=1, le=500)
):
    con = connect()
    con.row_factory = sqlite3.Row

    query = "SELECT * FROM alerts WHERE 1=1"
    params = []

    if search:
        query += """
        AND (agent_id LIKE ? OR unusual_features LIKE ?)
        """
        params.extend([f"%{search}%", f"%{search}%"])

    if severity:
        severity = severity.capitalize()

        if severity not in ["Low", "Medium", "High"]:
            con.close()
            raise HTTPException(
                status_code=400,
                detail="Invalid severity"
            )

        query += """
        AND (
            CASE
                WHEN mad_is_anomaly = 1 OR v8_is_anomaly = 1
                THEN risk_level
                ELSE CASE
                    WHEN anomaly_score >= 4 THEN 'High'
                    WHEN anomaly_score BETWEEN 2 AND 3 THEN 'Medium'
                    ELSE 'Low'
                END
            END
        ) = ?
        """
        params.append(severity)

    query += " ORDER BY id DESC LIMIT ?"
    params.append(limit)

    rows = con.execute(query, params).fetchall()
    con.close()

    results = []

    for row in rows:
        alert = dict(row)
        alert["severity"] = alert_severity(alert)
        results.append(alert)

    return results


@app.get("/api/alerts/{alert_id}")
def alert_details(alert_id: int):
    con = connect()
    con.row_factory = sqlite3.Row

    row = con.execute(
        "SELECT * FROM alerts WHERE id = ?",
        (alert_id,)
    ).fetchone()

    con.close()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Alert not found"
        )

    alert = dict(row)
    alert["severity"] = alert_severity(alert)

    return alert


@app.post("/api/analyse")
def analyse(data: Activity):
    activity = data.model_dump()

    # Run both detectors independently.
    mad_result = analyse_activity(activity)
    v8_result = v8_model.predict(activity)

    # Apply the hybrid risk policy.
    risk_level = get_risk_level(mad_result, v8_result)

    mad_flag = mad_result["is_anomaly"]
    v8_flag = v8_result["is_anomaly"]

    any_anomaly = mad_flag or v8_flag

    reasons = []

    if mad_flag:
        reasons.extend(
            ["MAD: " + feature
             for feature in mad_result["unusual_features"]]
        )

    if v8_flag:
        reasons.append("V8 Isolation Forest detected unusual behaviour")

    created_at = datetime.now().astimezone().isoformat(
        timespec="seconds"
    )

    con = connect()
    cur = con.cursor()

    cur.execute("""
    INSERT INTO activities (
        agent_id, requests, error_rate, response_time,
        token_usage, external_calls, is_anomaly, created_at,
        mad_is_anomaly, v8_score, v8_is_anomaly, risk_level
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
        risk_level
    ))

    # Store every detector alert, including V8-only low-risk events.
    if any_anomaly:
        cur.execute("""
        INSERT INTO alerts (
            agent_id, anomaly_score, unusual_features, created_at,
            mad_is_anomaly, v8_score, v8_is_anomaly, risk_level
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            activity["agent_id"],
            mad_result["anomaly_score"],
            ", ".join(reasons),
            created_at,
            int(mad_flag),
            v8_result["anomaly_score"],
            int(v8_flag),
            risk_level
        ))

    con.commit()
    con.close()

    return {
        "agent_id": activity["agent_id"],
        "created_at": created_at,

        # Existing MAD response fields.
        **mad_result,

        # Individual V8 result.
        "v8_score": v8_result["anomaly_score"],
        "v8_is_anomaly": v8_flag,
        "v8_threshold": v8_result["threshold"],

        # Combined risk assessment.
        "mad_is_anomaly": mad_flag,
        "is_anomaly": any_anomaly,
        "risk_level": risk_level,
        "severity": risk_level if any_anomaly else None,
        "alert_reasons": reasons
    }
