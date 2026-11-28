"""
Database Client - PostgreSQL connection and operations

Provides database session management and incident CRUD operations.
"""

import os
import logging
from typing import Optional, List
from contextlib import contextmanager
from datetime import datetime

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import SQLAlchemyError

from models import Base, Incident

logger = logging.getLogger(__name__)

# Database configuration
DATABASE_URL = os.getenv(
    "DATABASE_URL", 
    "postgresql://sentry:sentry@postgres:5432/sentry_db"
)
# Ensure psycopg2 dialect is used if plain postgresql:// is provided
if DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg2://", 1)

# Create engine
engine = create_engine(
    DATABASE_URL,
    pool_size=5,
    max_overflow=10,
    pool_pre_ping=True,
    echo=os.getenv("SQL_ECHO", "false").lower() == "true"
)

# Session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_database():
    """Initialize database - create all tables."""
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables created successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise


def test_connection() -> bool:
    """Test database connection."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        return False


@contextmanager
def get_session() -> Session:
    """
    Context manager for database sessions.
    
    Usage:
        with get_session() as session:
            session.query(...)
    """
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except SQLAlchemyError as e:
        session.rollback()
        logger.error(f"Database error: {e}")
        raise
    finally:
        session.close()


class IncidentRepository:
    """Repository for Incident CRUD operations."""
    
    @staticmethod
    def create(
        workflow_id: str,
        commit_sha: str,
        repository: str,
        risk_score: float,
        risk_level: str,
        summary: str,
        metrics_snapshot: dict = None,
        github_logs: str = None,
        workflow_name: str = None,
        run_number: int = None,
        branch: str = None,
        event_trigger: str = None,
        workflow_url: str = None,
        triggered_by: str = None
    ) -> Optional[Incident]:
        """
        Create a new incident record.
        
        Args:
            workflow_id: GitHub workflow run ID
            commit_sha: Git commit SHA
            repository: Full repository name (owner/repo)
            risk_score: Computed risk score (0-100)
            risk_level: Risk level string
            summary: Analysis summary
            metrics_snapshot: Dict of metrics at incident time
            github_logs: Truncated GitHub Actions logs
            ... (additional fields)
            
        Returns:
            Created Incident or None if failed
        """
        try:
            with get_session() as session:
                incident = Incident(
                    workflow_id=str(workflow_id),
                    workflow_name=workflow_name,
                    run_number=run_number,
                    commit_sha=commit_sha,
                    branch=branch,
                    repository=repository,
                    event_trigger=event_trigger,
                    workflow_url=workflow_url,
                    risk_score=risk_score,
                    risk_level=risk_level,
                    metrics_snapshot=metrics_snapshot,
                    summary=summary,
                    github_logs=github_logs[:50000] if github_logs else None,  # Truncate
                    status="open",
                    triggered_by=triggered_by
                )
                session.add(incident)
                session.flush()  # Get the ID
                
                logger.info(f"Created incident {incident.id} for {repository}@{commit_sha[:7]}")
                return incident
                
        except SQLAlchemyError as e:
            logger.error(f"Failed to create incident: {e}")
            return None
    
    @staticmethod
    def get_by_id(incident_id: int) -> Optional[Incident]:
        """Get incident by ID."""
        try:
            with get_session() as session:
                return session.query(Incident).filter(Incident.id == incident_id).first()
        except SQLAlchemyError as e:
            logger.error(f"Failed to get incident: {e}")
            return None
    
    @staticmethod
    def get_by_workflow_id(workflow_id: str) -> Optional[Incident]:
        """Get incident by workflow ID."""
        try:
            with get_session() as session:
                return session.query(Incident).filter(
                    Incident.workflow_id == workflow_id
                ).first()
        except SQLAlchemyError as e:
            logger.error(f"Failed to get incident: {e}")
            return None
    
    @staticmethod
    def get_recent(limit: int = 50) -> List[Incident]:
        """Get recent incidents, ordered by creation time."""
        try:
            with get_session() as session:
                return session.query(Incident).order_by(
                    Incident.created_at.desc()
                ).limit(limit).all()
        except SQLAlchemyError as e:
            logger.error(f"Failed to get recent incidents: {e}")
            return []
    
    @staticmethod
    def get_open_incidents() -> List[Incident]:
        """Get all open incidents."""
        try:
            with get_session() as session:
                return session.query(Incident).filter(
                    Incident.status == "open"
                ).order_by(Incident.created_at.desc()).all()
        except SQLAlchemyError as e:
            logger.error(f"Failed to get open incidents: {e}")
            return []
    
    @staticmethod
    def update_status(incident_id: int, status: str) -> bool:
        """
        Update incident status.
        
        Args:
            incident_id: Incident ID
            status: New status (open, investigating, resolved, closed)
            
        Returns:
            True if updated successfully
        """
        try:
            with get_session() as session:
                incident = session.query(Incident).filter(
                    Incident.id == incident_id
                ).first()
                
                if incident:
                    incident.status = status
                    if status in ("resolved", "closed"):
                        incident.resolved_at = datetime.utcnow()
                    return True
                return False
                
        except SQLAlchemyError as e:
            logger.error(f"Failed to update incident status: {e}")
            return False
    
    @staticmethod
    def get_by_repository(repository: str, limit: int = 20) -> List[Incident]:
        """Get incidents for a specific repository."""
        try:
            with get_session() as session:
                return session.query(Incident).filter(
                    Incident.repository == repository
                ).order_by(Incident.created_at.desc()).limit(limit).all()
        except SQLAlchemyError as e:
            logger.error(f"Failed to get incidents by repository: {e}")
            return []
