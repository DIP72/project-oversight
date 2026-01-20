"""
Incidents Router - CRUD operations for deployment incidents

Provides endpoints for listing, viewing, and updating incident status.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
import logging

from .database import get_db
from .models import Incident

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/incidents", tags=["incidents"])


@router.get("")
def list_incidents(
    status: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(50, ge=1, le=100, description="Maximum results"),
    offset: int = Query(0, ge=0, description="Skip results"),
    db: Session = Depends(get_db)
) -> List[dict]:
    """
    List all incidents with optional filtering.
    
    Returns incidents ordered by creation time (newest first).
    """
    try:
        query = db.query(Incident)
        
        if status:
            query = query.filter(Incident.status == status)
        
        incidents = query.order_by(
            Incident.created_at.desc()
        ).offset(offset).limit(limit).all()
        
        return [incident.to_dict() for incident in incidents]
    
    except Exception as e:
        logger.error(f"Error listing incidents: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve incidents")


@router.get("/{incident_id}")
def get_incident(
    incident_id: int,
    db: Session = Depends(get_db)
) -> dict:
    """
    Get a single incident by ID.
    """
    try:
        incident = db.query(Incident).filter(Incident.id == incident_id).first()
        
        if not incident:
            raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found")
        
        return incident.to_dict()
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting incident {incident_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve incident")


@router.put("/{incident_id}/status")
def update_incident_status(
    incident_id: int,
    status: str = Query(..., description="New status: open, investigating, resolved, closed"),
    db: Session = Depends(get_db)
) -> dict:
    """
    Update the status of an incident.
    
    Valid statuses: open, investigating, resolved, closed
    """
    valid_statuses = ["open", "investigating", "resolved", "closed"]
    
    if status not in valid_statuses:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
        )
    
    try:
        incident = db.query(Incident).filter(Incident.id == incident_id).first()
        
        if not incident:
            raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found")
        
        old_status = incident.status
        incident.status = status
        
        # Set resolved_at timestamp if closing/resolving
        if status in ("resolved", "closed") and old_status not in ("resolved", "closed"):
            from datetime import datetime
            incident.resolved_at = datetime.utcnow()
        
        db.commit()
        
        logger.info(f"Incident {incident_id} status updated: {old_status} -> {status}")
        
        return {
            "message": f"Incident {incident_id} status updated to {status}",
            "incident_id": incident_id,
            "old_status": old_status,
            "new_status": status
        }
    
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating incident {incident_id} status: {e}")
        raise HTTPException(status_code=500, detail="Failed to update incident status")


@router.get("/repository/{repo_name:path}")
def get_incidents_by_repository(
    repo_name: str,
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
) -> List[dict]:
    """
    Get incidents for a specific repository.
    
    Args:
        repo_name: Full repository name (e.g., "owner/repo")
    """
    try:
        incidents = db.query(Incident).filter(
            Incident.repository == repo_name
        ).order_by(Incident.created_at.desc()).limit(limit).all()
        
        return [incident.to_dict() for incident in incidents]
    
    except Exception as e:
        logger.error(f"Error getting incidents for {repo_name}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve incidents")
