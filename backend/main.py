
import sqlite3
from datetime import datetime

from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from database import connect
from detector import analyse_activity

app = FastAPI(title="AgentSentinel API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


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

    cur.execute(
        "SELECT COUNT(*) FROM activities WHERE is_anomaly = 0"
    )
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

        if severity == "Low":
            query += " AND anomaly_score = 1"
        elif severity == "Medium":
            query += " AND anomaly_score BETWEEN 2 AND 3"
        else:
            query += " AND anomaly_score >= 4"

    query += " ORDER BY id DESC LIMIT ?"
    params.append(limit)

    rows = con.execute(query, params).fetchall()

    con.close()

    results = []

    for row in rows:
        alert = dict(row)
        alert["severity"] = get_severity(alert["anomaly_score"])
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
    alert["severity"] = get_severity(alert["anomaly_score"])

    return alert


@app.post("/api/analyse")
def analyse(data: Activity):

    activity = data.model_dump()
    result = analyse_activity(activity)

    created_at = datetime.now().astimezone().isoformat(
        timespec="seconds"
    )

    con = connect()
    cur = con.cursor()

    cur.execute("""
    INSERT INTO activities
    (agent_id, requests, error_rate, response_time,
     token_usage, external_calls, is_anomaly, created_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        activity["agent_id"],
        activity["requests_per_minute"],
        activity["error_rate"],
        activity["response_time_ms"],
        activity["token_usage"],
        activity["external_calls"],
        int(result["is_anomaly"]),
        created_at
    ))

    if result["is_anomaly"]:
        cur.execute("""
        INSERT INTO alerts
        (agent_id, anomaly_score, unusual_features, created_at)
        VALUES (?, ?, ?, ?)
        """, (
            activity["agent_id"],
            result["anomaly_score"],
            ", ".join(result["unusual_features"]),
            created_at
        ))

    con.commit()
    con.close()

    return {
        "agent_id": activity["agent_id"],
        "created_at": created_at,
        **result,
        "severity": get_severity(result["anomaly_score"])
        if result["is_anomaly"] else None
    }
