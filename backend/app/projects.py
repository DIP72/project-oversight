"""
Projects Router - CRUD operations for monitored external projects

Provides endpoints for registering, listing, and managing projects to monitor.
Each project gets a unique webhook URL for log ingestion.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
import logging
import secrets

from .database import get_db
from .models import Project, ProjectLog

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/projects", tags=["projects"])


class ProjectCreate(BaseModel):
    """Request model for creating a new project."""
    name: str
    url: Optional[str] = None
    description: Optional[str] = None


class ProjectUpdate(BaseModel):
    """Request model for updating a project."""
    name: Optional[str] = None
    url: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[str] = None


def generate_webhook_token() -> str:
    """Generate a secure random token for webhook URL."""
    return secrets.token_urlsafe(32)


@router.post("")
def create_project(
    project: ProjectCreate,
    db: Session = Depends(get_db)
) -> dict:
    """
    Register a new project to monitor.
    
    Returns the project with its unique webhook URL for log ingestion.
    """
    try:
        # Generate unique webhook token
        webhook_token = generate_webhook_token()
        
        new_project = Project(
            name=project.name,
            url=project.url,
            description=project.description,
            webhook_token=webhook_token
        )
        
        db.add(new_project)
        db.commit()
        db.refresh(new_project)
        
        logger.info(f"Created project: {new_project.name} (ID: {new_project.id})")
        
        return {
            "message": "Project created successfully",
            "project": new_project.to_dict()
        }
    
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating project: {e}")
        raise HTTPException(status_code=500, detail="Failed to create project")


@router.get("")
def list_projects(
    include_inactive: bool = Query(False, description="Include paused/deleted projects"),
    db: Session = Depends(get_db)
) -> List[dict]:
    """
    List all registered projects.
    """
    try:
        query = db.query(Project)
        
        if not include_inactive:
            query = query.filter(Project.is_active == "active")
        
        projects = query.order_by(Project.created_at.desc()).all()
        
        return [p.to_dict() for p in projects]
    
    except Exception as e:
        logger.error(f"Error listing projects: {e}")
        raise HTTPException(status_code=500, detail="Failed to list projects")


@router.get("/{project_id}")
def get_project(
    project_id: int,
    db: Session = Depends(get_db)
) -> dict:
    """
    Get a single project by ID.
    """
    try:
        project = db.query(Project).filter(Project.id == project_id).first()
        
        if not project:
            raise HTTPException(status_code=404, detail=f"Project {project_id} not found")
        
        return project.to_dict()
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting project {project_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to get project")


@router.put("/{project_id}")
def update_project(
    project_id: int,
    updates: ProjectUpdate,
    db: Session = Depends(get_db)
) -> dict:
    """
    Update a project's configuration.
    """
    try:
        project = db.query(Project).filter(Project.id == project_id).first()
        
        if not project:
            raise HTTPException(status_code=404, detail=f"Project {project_id} not found")
        
        if updates.name is not None:
            project.name = updates.name
        if updates.url is not None:
            project.url = updates.url
        if updates.description is not None:
            project.description = updates.description
        if updates.is_active is not None:
            project.is_active = updates.is_active
        
        db.commit()
        db.refresh(project)
        
        logger.info(f"Updated project {project_id}")
        
        return {
            "message": "Project updated successfully",
            "project": project.to_dict()
        }
    
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating project {project_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to update project")


@router.delete("/{project_id}")
def delete_project(
    project_id: int,
    db: Session = Depends(get_db)
) -> dict:
    """
    Soft-delete a project (marks as deleted but keeps data).
    """
    try:
        project = db.query(Project).filter(Project.id == project_id).first()
        
        if not project:
            raise HTTPException(status_code=404, detail=f"Project {project_id} not found")
        
        project.is_active = "deleted"
        db.commit()
        
        logger.info(f"Deleted project {project_id}")
        
        return {"message": f"Project {project_id} deleted successfully"}
    
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error deleting project {project_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete project")


@router.post("/{project_id}/regenerate-token")
def regenerate_webhook_token(
    project_id: int,
    db: Session = Depends(get_db)
) -> dict:
    """
    Generate a new webhook token for a project.
    
    Useful if the old token is compromised.
    """
    try:
        project = db.query(Project).filter(Project.id == project_id).first()
        
        if not project:
            raise HTTPException(status_code=404, detail=f"Project {project_id} not found")
        
        old_token = project.webhook_token
        project.webhook_token = generate_webhook_token()
        db.commit()
        db.refresh(project)
        
        logger.info(f"Regenerated webhook token for project {project_id}")
        
        return {
            "message": "Webhook token regenerated",
            "old_token": old_token[:8] + "...",
            "new_webhook_url": f"/ingest/{project.webhook_token}"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error regenerating token for project {project_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to regenerate token")


@router.get("/{project_id}/logs")
def get_project_logs(
    project_id: int,
    level: Optional[str] = Query(None, description="Filter by log level"),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
) -> dict:
    """
    Get logs for a specific project.
    """
    try:
        project = db.query(Project).filter(Project.id == project_id).first()
        
        if not project:
            raise HTTPException(status_code=404, detail=f"Project {project_id} not found")
        
        query = db.query(ProjectLog).filter(ProjectLog.project_id == project_id)
        
        if level:
            query = query.filter(ProjectLog.level == level.lower())
        
        logs = query.order_by(ProjectLog.timestamp.desc()).offset(offset).limit(limit).all()
        
        return {
            "project_id": project_id,
            "project_name": project.name,
            "count": len(logs),
            "logs": [log.to_dict() for log in logs]
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting logs for project {project_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to get project logs")


@router.get("/{project_id}/insights")
def get_project_insights(
    project_id: int,
    minutes: int = Query(60, ge=5, le=1440, description="Time window in minutes"),
    db: Session = Depends(get_db)
) -> dict:
    """
    Get real-time insights for a project.
    
    Returns:
    - Error rates and trends
    - Risk score
    - Anomalies detected
    - Top recurring errors
    """
    from .insights import generate_insights
    
    try:
        project = db.query(Project).filter(Project.id == project_id).first()
        
        if not project:
            raise HTTPException(status_code=404, detail=f"Project {project_id} not found")
        
        insights = generate_insights(db, project_id, minutes)
        
        return {
            "project_id": project_id,
            "project_name": project.name,
            "insights": insights
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating insights for project {project_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate insights")
