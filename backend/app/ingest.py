"""
Log Ingestion Router - Webhook endpoint for external log ingestion

Receives logs from external projects via webhook and stores them for analysis.
"""

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional, Union
import logging
from datetime import datetime

from .database import get_db
from .models import Project, ProjectLog

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ingest", tags=["ingestion"])


class LogEntry(BaseModel):
    """Single log entry from external project."""
    level: str = "info"  # error, warning, info, debug
    message: str
    source: Optional[str] = None
    timestamp: Optional[str] = None  # ISO format
    metadata: Optional[dict] = None


class LogBatch(BaseModel):
    """Batch of log entries."""
    logs: List[LogEntry]


def parse_timestamp(ts_str: Optional[str]) -> datetime:
    """Parse timestamp string or return current time."""
    if not ts_str:
        return datetime.utcnow()
    
    try:
        # Try ISO format first
        if "T" in ts_str:
            return datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
        # Try common formats
        for fmt in ["%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M:%S.%f"]:
            try:
                return datetime.strptime(ts_str, fmt)
            except ValueError:
                continue
    except Exception:
        pass
    
    return datetime.utcnow()


@router.post("/{webhook_token}")
async def ingest_logs(
    webhook_token: str,
    request: Request,
    db: Session = Depends(get_db)
) -> dict:
    """
    Ingest logs from an external project.
    
    Accepts either a single log entry or a batch:
    
    Single log:
    ```json
    {
        "level": "error",
        "message": "Connection failed",
        "source": "api-service",
        "timestamp": "2024-01-15T10:30:00Z"
    }
    ```
    
    Batch:
    ```json
    {
        "logs": [
            {"level": "error", "message": "Error 1"},
            {"level": "info", "message": "Log 2"}
        ]
    }
    ```
    """
    # Validate webhook token
    project = db.query(Project).filter(
        Project.webhook_token == webhook_token,
        Project.is_active == "active"
    ).first()
    
    if not project:
        raise HTTPException(status_code=401, detail="Invalid or inactive webhook token")
    
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON body")
    
    # Handle single log or batch
    logs_to_insert = []
    
    if "logs" in body:
        # Batch format
        for log_data in body["logs"]:
            logs_to_insert.append(log_data)
    else:
        # Single log format
        logs_to_insert.append(body)
    
    # Insert logs
    inserted_count = 0
    for log_data in logs_to_insert:
        try:
            log_entry = ProjectLog(
                project_id=project.id,
                level=log_data.get("level", "info").lower(),
                message=log_data.get("message", ""),
                source=log_data.get("source"),
                timestamp=parse_timestamp(log_data.get("timestamp")),
                extra_data=log_data.get("metadata")
            )
            db.add(log_entry)
            inserted_count += 1
        except Exception as e:
            logger.warning(f"Failed to parse log entry: {e}")
            continue
    
    # Update project's last_log_at timestamp
    project.last_log_at = datetime.utcnow()
    
    db.commit()
    
    logger.info(f"Ingested {inserted_count} logs for project {project.name}")
    
    return {
        "status": "ok",
        "project": project.name,
        "ingested": inserted_count
    }


@router.get("/{webhook_token}/test")
def test_webhook(
    webhook_token: str,
    db: Session = Depends(get_db)
) -> dict:
    """
    Test if a webhook token is valid.
    
    Use this to verify your webhook configuration.
    """
    project = db.query(Project).filter(
        Project.webhook_token == webhook_token
    ).first()
    
    if not project:
        raise HTTPException(status_code=404, detail="Webhook token not found")
    
    return {
        "valid": True,
        "project_name": project.name,
        "is_active": project.is_active,
        "message": "Webhook is configured correctly. Send logs via POST to this endpoint."
    }
