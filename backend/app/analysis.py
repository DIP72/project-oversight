"""
Analysis Router - Get latest analysis results

Provides endpoints for retrieving recent analysis and incident data.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import logging

from .database import get_db
from .models import Incident

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/analysis", tags=["analysis"])


@router.get("/latest")
def get_latest_analysis(
    db: Session = Depends(get_db)
) -> dict:
    """
    Get the most recent analysis/incident result.
    
    Returns the latest incident with its risk analysis data.
    If no incidents exist, returns a placeholder response.
    """
    try:
        latest = db.query(Incident).order_by(
            Incident.created_at.desc()
        ).first()
        
        if latest:
            return {
                "found": True,
                "riskScore": latest.risk_score,
                "riskLevel": latest.risk_level,
                "issues": [latest.summary] if latest.summary else [],
                "repository": latest.repository,
                "commit": latest.commit_sha,
                "timestamp": latest.created_at.isoformat() if latest.created_at else None,
                "status": latest.status,
                "incident": latest.to_dict()
            }
        else:
            return {
                "found": False,
                "riskScore": 0,
                "riskLevel": "none",
                "issues": [],
                "message": "No analysis results yet. Upload a file or trigger a deployment."
            }
    
    except Exception as e:
        logger.error(f"Error getting latest analysis: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve analysis")


@router.get("/stats")
def get_analysis_stats(
    db: Session = Depends(get_db)
) -> dict:
    """
    Get aggregate statistics about incidents and risk analysis.
    """
    try:
        total = db.query(Incident).count()
        open_count = db.query(Incident).filter(Incident.status == "open").count()
        critical_count = db.query(Incident).filter(Incident.risk_level == "critical").count()
        high_count = db.query(Incident).filter(Incident.risk_level == "high").count()
        
        # Get average risk score
        from sqlalchemy import func
        avg_risk = db.query(func.avg(Incident.risk_score)).scalar() or 0
        
        return {
            "total_incidents": total,
            "open_incidents": open_count,
            "critical_incidents": critical_count,
            "high_risk_incidents": high_count,
            "average_risk_score": round(float(avg_risk), 1),
            "status_breakdown": {
                "open": open_count,
                "investigating": db.query(Incident).filter(Incident.status == "investigating").count(),
                "resolved": db.query(Incident).filter(Incident.status == "resolved").count(),
                "closed": db.query(Incident).filter(Incident.status == "closed").count()
            }
        }
    
    except Exception as e:
        logger.error(f"Error getting analysis stats: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve statistics")
