"""
Database Models - SQLAlchemy models for incident storage

Defines the Incident model for storing high-risk deployment events.
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, Text, JSON, Enum
from sqlalchemy.orm import declarative_base
from datetime import datetime
import enum

Base = declarative_base()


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
        return f"<Incident {self.id}: {self.repository} @ {self.commit_sha[:7]} - {self.risk_level}>"
    
    def to_dict(self) -> dict:
        """Convert to dictionary representation."""
        return {
            "id": self.id,
            "workflow_id": self.workflow_id,
            "workflow_name": self.workflow_name,
            "run_number": self.run_number,
            "commit_sha": self.commit_sha,
            "branch": self.branch,
            "repository": self.repository,
            "event_trigger": self.event_trigger,
            "workflow_url": self.workflow_url,
            "risk_score": self.risk_score,
            "risk_level": self.risk_level,
            "metrics_snapshot": self.metrics_snapshot,
            "summary": self.summary,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "triggered_by": self.triggered_by
        }
