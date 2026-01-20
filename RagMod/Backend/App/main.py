from fastapi import FastAPI, HTTPException
from datetime import datetime
from typing import List

from models.incident import Incident

app = FastAPI(title="Post-Deployment Sentry")

# In-memory incident storage
INCIDENTS: List[Incident] = []


@app.get("/")
def health_check():
    return {"status": "ok"}


@app.post("/simulate/failure")
def simulate_failure():
    """
    Simulates a post-deployment failure.
    Creates an Incident and stores it in memory.
    """

    incident = Incident(
        incident_id=f"INC-{len(INCIDENTS) + 1:04d}",
        service="payment-api",
        deployment_commit="abc123",
        timestamp=datetime.utcnow(),
        metrics_summary={
            "error_rate": "5x increase",
            "latency": "300% increase"
        },
        logs_summary=[
            "DB timeout",
            "Connection refused"
        ],
        risk_score=0.82,
        status="open"
    )

    INCIDENTS.append(incident)

    return {
        "incident_id": incident.incident_id,
        "status": incident.status
    }


@app.get("/analysis/latest")
def get_latest_incident():
    """
    Returns the most recent Incident.
    Used by frontend, RAG, and teammates.
    """

    if not INCIDENTS:
        return {"message": "No incidents yet"}

    return INCIDENTS[-1]


@app.get("/incidents")
def get_all_incidents():
    """
    Returns a list of all incidents.
    """
    return INCIDENTS


@app.put("/incidents/{incident_id}/status")
def update_incident_status(incident_id: str, status: str):
    """
    Updates the status of a specific incident.
    """
    for incident in INCIDENTS:
        if incident.incident_id == incident_id:
            incident.status = status
            return {"message": f"Incident {incident_id} status updated to {status}"}
    raise HTTPException(status_code=404, detail="Incident not found")

