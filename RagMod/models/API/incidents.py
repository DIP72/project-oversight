from datetime import datetime
from typing import List
from fastapi import APIRouter

from backend.app.models.incident import Incident

from backend.app.observability.signals import (
    get_error_rate,
    get_latency,
    get_recent_errors
)

from backend.app.risk.engine import compute_risk_score

router = APIRouter()

# In-memory incident store
INCIDENTS: List[Incident] = []


@router.post("/simulate/failure")
def simulate_failure():
    """
    Simulates a post-deployment failure by:
    - collecting metrics
    - collecting logs
    - computing risk score
    - creating an incident
    """

    # Collect signals
    error_rate = get_error_rate(failure=True)
    latency = get_latency(failure=True)
    logs = get_recent_errors(failure=True)

    # Compute risk
    risk_score = compute_risk_score(
        error_rate=error_rate,
        latency=latency,
        logs=logs
    )

    # Create incident
    incident = Incident(
        incident_id=f"INC-{len(INCIDENTS) + 1:04d}",
        service="payment-api",
        deployment_commit="abc123",
        timestamp=datetime.utcnow(),
        metrics_summary={
            "error_rate": f"{error_rate}",
            "latency": f"{latency}ms"
        },
        logs_summary=logs,
        risk_score=risk_score,
        status="open"
    )

    INCIDENTS.append(incident)

    return {
        "incident_id": incident.incident_id,
        "risk_score": risk_score,
        "status": incident.status
    }


@router.get("/analysis/latest")
def get_latest_incident():
    if not INCIDENTS:
        return {"message": "No incidents yet"}

    return INCIDENTS[-1]

