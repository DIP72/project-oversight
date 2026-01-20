"""
Database Models - SQLAlchemy models for incident storage

Defines the Incident model for storing high-risk deployment events.
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, Text, JSON
from datetime import datetime
import enum

from .database import Base


class RiskLevel(enum.Enum):
    """Risk level enumeration."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class IncidentStatus(enum.Enum):
    """Incident status enumeration."""
    OPEN = "open"
    INVESTIGATING = "investigating"
    RESOLVED = "resolved"
    CLOSED = "closed"


class Incident(Base):
    """
    Model for storing deployment incidents with risk analysis.
    
    Stores events that exceed the risk threshold, including
    metrics, GitHub logs, and analysis summary.
    """
    __tablename__ = "incidents"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # Deployment event info
    workflow_id = Column(String(100), nullable=False, index=True)
    workflow_name = Column(String(255))
    run_number = Column(Integer)
    commit_sha = Column(String(40), index=True)
    branch = Column(String(255))
    repository = Column(String(255), index=True)
    event_trigger = Column(String(50))
    workflow_url = Column(String(500))
    
    # Risk analysis
    risk_score = Column(Float, nullable=False, index=True)
    risk_level = Column(String(20), nullable=False)
    
    # Metrics at time of incident
    metrics_snapshot = Column(JSON)  # Stores current and baseline values
    
    # Analysis summary
    summary = Column(Text)
    
    # GitHub logs (truncated)
    github_logs = Column(Text)
    
    # Status tracking
    status = Column(String(20), default="open", index=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)
    
    # Actor info
    triggered_by = Column(String(100))  # GitHub username
    
    def __repr__(self):
        return f"<Incident {self.id}: {self.repository} @ {self.commit_sha[:7] if self.commit_sha else 'N/A'} - {self.risk_level}>"
    
    def to_dict(self) -> dict:
        """Convert to dictionary representation."""
        return {
            "id": self.id,
            "incident_id": f"INC-{self.id:04d}",
            "workflow_id": self.workflow_id,
            "workflow_name": self.workflow_name,
            "run_number": self.run_number,
            "commit_sha": self.commit_sha,
            "deployment_commit": self.commit_sha,  # Alias for frontend
            "branch": self.branch,
            "repository": self.repository,
            "service": self.repository,  # Alias for frontend
            "event_trigger": self.event_trigger,
            "workflow_url": self.workflow_url,
            "risk_score": self.risk_score,
            "risk_level": self.risk_level,
            "metrics_snapshot": self.metrics_snapshot,
            "metrics_summary": self.metrics_snapshot,  # Alias for frontend
            "summary": self.summary,
            "logs_summary": [self.summary] if self.summary else [],  # For frontend
            "status": self.status,
            "timestamp": self.created_at.isoformat() if self.created_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "triggered_by": self.triggered_by
        }


class Project(Base):
    """
    Model for storing monitored external projects.
    
    Each project gets a unique webhook URL for log ingestion.
    """
    __tablename__ = "projects"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # Project info
    name = Column(String(255), nullable=False)
    url = Column(String(500), nullable=True)  # Base URL of the project
    description = Column(Text)
    
    # Webhook settings
    webhook_token = Column(String(64), unique=True, nullable=False, index=True)
    
    # Status
    is_active = Column(String(10), default="active")  # active, paused, deleted
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_log_at = Column(DateTime, nullable=True)  # Last log received
    
    # Cached insights (updated periodically)
    cached_insights = Column(JSON, nullable=True)
    
    def __repr__(self):
        return f"<Project {self.id}: {self.name}>"
    
    def to_dict(self) -> dict:
        """Convert to dictionary representation."""
        return {
            "id": self.id,
            "name": self.name,
            "url": self.url,
            "description": self.description,
            "webhook_token": self.webhook_token,
            "webhook_url": f"/ingest/{self.webhook_token}",
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "last_log_at": self.last_log_at.isoformat() if self.last_log_at else None,
            "cached_insights": self.cached_insights
        }


class ProjectLog(Base):
    """
    Model for storing logs ingested from external projects.
    
    Logs are sent via webhook and stored for analysis.
    """
    __tablename__ = "project_logs"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # Project reference
    project_id = Column(Integer, nullable=False, index=True)
    
    # Log data
    level = Column(String(20), nullable=False, index=True)  # error, warning, info, debug
    message = Column(Text, nullable=False)
    source = Column(String(255))  # Service or file that generated log
    
    # Extra data (renamed from 'metadata' which is reserved in SQLAlchemy)
    extra_data = Column(JSON, nullable=True)  # Additional context
    
    # Timestamps
    timestamp = Column(DateTime, nullable=False, index=True)  # When log occurred
    ingested_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f"<ProjectLog {self.id}: [{self.level}] {self.message[:50]}>"
    
    def to_dict(self) -> dict:
        """Convert to dictionary representation."""
        return {
            "id": self.id,
            "project_id": self.project_id,
            "level": self.level,
            "message": self.message,
            "source": self.source,
            "metadata": self.extra_data,  # Keep 'metadata' in API response for compatibility
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "ingested_at": self.ingested_at.isoformat() if self.ingested_at else None
        }
