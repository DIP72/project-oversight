"""
Insights Engine - Real-time log analysis and insights generation

Provides functions for analyzing project logs to generate:
- Error rates and trends
- Anomaly detection
- Risk scoring
"""

from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from datetime import datetime, timedelta
import logging

from .models import Project, ProjectLog

logger = logging.getLogger(__name__)


def calculate_error_rate(logs: List[ProjectLog]) -> dict:
    """
    Calculate error rate from log entries.
    
    Returns:
        {
            "total_logs": int,
            "error_count": int,
            "warning_count": int,
            "error_rate": float (percentage),
            "warning_rate": float (percentage)
        }
    """
    if not logs:
        return {
            "total_logs": 0,
            "error_count": 0,
            "warning_count": 0,
            "error_rate": 0.0,
            "warning_rate": 0.0
        }
    
    total = len(logs)
    errors = sum(1 for log in logs if log.level == "error")
    warnings = sum(1 for log in logs if log.level == "warning")
    
    return {
        "total_logs": total,
        "error_count": errors,
        "warning_count": warnings,
        "error_rate": round((errors / total) * 100, 2),
        "warning_rate": round((warnings / total) * 100, 2)
    }


def detect_trend(current_rate: float, previous_rate: float) -> str:
    """
    Detect if error rate is increasing, decreasing, or stable.
    
    Returns: "increasing", "decreasing", or "stable"
    """
    if previous_rate == 0:
        if current_rate > 0:
            return "increasing"
        return "stable"
    
    change_percent = ((current_rate - previous_rate) / previous_rate) * 100
    
    if change_percent > 20:
        return "increasing"
    elif change_percent < -20:
        return "decreasing"
    return "stable"


def detect_anomalies(logs: List[ProjectLog], window_minutes: int = 5) -> List[dict]:
    """
    Detect anomalies in log patterns.
    
    Looks for:
    - Sudden error spikes
    - Unusual error patterns
    - High error concentration in short time windows
    """
    if not logs:
        return []
    
    anomalies = []
    now = datetime.utcnow()
    
    # Group logs by minute
    minute_buckets = {}
    for log in logs:
        if log.timestamp:
            minute_key = log.timestamp.replace(second=0, microsecond=0)
            if minute_key not in minute_buckets:
                minute_buckets[minute_key] = {"total": 0, "errors": 0}
            minute_buckets[minute_key]["total"] += 1
            if log.level == "error":
                minute_buckets[minute_key]["errors"] += 1
    
    # Check for error spikes
    if minute_buckets:
        avg_errors = sum(b["errors"] for b in minute_buckets.values()) / len(minute_buckets)
        
        for minute, counts in minute_buckets.items():
            if counts["errors"] > avg_errors * 3 and counts["errors"] >= 3:
                anomalies.append({
                    "type": "error_spike",
                    "severity": "high" if counts["errors"] > avg_errors * 5 else "medium",
                    "timestamp": minute.isoformat(),
                    "message": f"Error spike detected: {counts['errors']} errors in 1 minute (avg: {avg_errors:.1f})",
                    "error_count": counts["errors"]
                })
    
    # Check for sustained high error rate
    recent_logs = [l for l in logs if l.timestamp and (now - l.timestamp).total_seconds() < 300]
    if len(recent_logs) >= 10:
        error_rate = sum(1 for l in recent_logs if l.level == "error") / len(recent_logs)
        if error_rate > 0.3:
            anomalies.append({
                "type": "sustained_errors",
                "severity": "high" if error_rate > 0.5 else "medium",
                "timestamp": now.isoformat(),
                "message": f"Sustained high error rate: {error_rate*100:.1f}% in last 5 minutes",
                "error_rate": round(error_rate * 100, 1)
            })
    
    return anomalies


def compute_risk_score(
    error_rate: float,
    trend: str,
    anomalies: List[dict],
    total_logs: int
) -> dict:
    """
    Compute overall risk score (0-100) based on multiple factors.
    
    Factors:
    - Error rate contributes 40%
    - Trend contributes 20%
    - Anomalies contribute 30%
    - Log volume contributes 10%
    """
    # Base score from error rate (0-40 points)
    if error_rate >= 50:
        error_score = 40
    elif error_rate >= 20:
        error_score = 30
    elif error_rate >= 10:
        error_score = 20
    elif error_rate >= 5:
        error_score = 10
    else:
        error_score = error_rate * 2  # 0-10
    
    # Trend score (0-20 points)
    trend_score = 0
    if trend == "increasing":
        trend_score = 20
    elif trend == "stable" and error_rate > 5:
        trend_score = 10
    
    # Anomaly score (0-30 points)
    anomaly_score = 0
    for anomaly in anomalies:
        if anomaly["severity"] == "high":
            anomaly_score += 15
        else:
            anomaly_score += 8
    anomaly_score = min(anomaly_score, 30)
    
    # Volume score (0-10 points) - more logs = more confident
    if total_logs < 10:
        volume_score = 0  # Not enough data
    elif total_logs < 50:
        volume_score = 3
    elif total_logs < 200:
        volume_score = 7
    else:
        volume_score = 10
    
    total_score = min(error_score + trend_score + anomaly_score + volume_score, 100)
    
    # Determine risk level
    if total_score >= 70:
        risk_level = "critical"
    elif total_score >= 50:
        risk_level = "high"
    elif total_score >= 30:
        risk_level = "medium"
    else:
        risk_level = "low"
    
    return {
        "score": round(total_score),
        "level": risk_level,
        "breakdown": {
            "error_rate_score": round(error_score),
            "trend_score": trend_score,
            "anomaly_score": anomaly_score,
            "volume_score": volume_score
        }
    }


def get_top_errors(logs: List[ProjectLog], limit: int = 5) -> List[dict]:
    """
    Get the most frequent error messages.
    """
    error_counts = {}
    
    for log in logs:
        if log.level == "error":
            # Truncate long messages for grouping
            msg = log.message[:200] if log.message else "Unknown error"
            if msg not in error_counts:
                error_counts[msg] = {"count": 0, "first_seen": log.timestamp, "last_seen": log.timestamp}
            error_counts[msg]["count"] += 1
            if log.timestamp:
                if log.timestamp < error_counts[msg]["first_seen"]:
                    error_counts[msg]["first_seen"] = log.timestamp
                if log.timestamp > error_counts[msg]["last_seen"]:
                    error_counts[msg]["last_seen"] = log.timestamp
    
    # Sort by count descending
    sorted_errors = sorted(error_counts.items(), key=lambda x: x[1]["count"], reverse=True)
    
    return [
        {
            "message": msg,
            "count": data["count"],
            "first_seen": data["first_seen"].isoformat() if data["first_seen"] else None,
            "last_seen": data["last_seen"].isoformat() if data["last_seen"] else None
        }
        for msg, data in sorted_errors[:limit]
    ]


def generate_insights(
    db: Session,
    project_id: int,
    minutes: int = 60
) -> dict:
    """
    Generate comprehensive insights for a project.
    
    Args:
        db: Database session
        project_id: Project ID to analyze
        minutes: Time window for analysis (default 60 minutes)
    
    Returns:
        Complete insights dictionary
    """
    now = datetime.utcnow()
    start_time = now - timedelta(minutes=minutes)
    prev_start = start_time - timedelta(minutes=minutes)
    
    # Get current period logs
    current_logs = db.query(ProjectLog).filter(
        ProjectLog.project_id == project_id,
        ProjectLog.timestamp >= start_time
    ).order_by(ProjectLog.timestamp.desc()).all()
    
    # Get previous period logs for trend comparison
    previous_logs = db.query(ProjectLog).filter(
        ProjectLog.project_id == project_id,
        ProjectLog.timestamp >= prev_start,
        ProjectLog.timestamp < start_time
    ).all()
    
    # Calculate metrics
    current_rates = calculate_error_rate(current_logs)
    previous_rates = calculate_error_rate(previous_logs)
    
    trend = detect_trend(current_rates["error_rate"], previous_rates["error_rate"])
    anomalies = detect_anomalies(current_logs)
    
    risk = compute_risk_score(
        error_rate=current_rates["error_rate"],
        trend=trend,
        anomalies=anomalies,
        total_logs=current_rates["total_logs"]
    )
    
    top_errors = get_top_errors(current_logs)
    
    return {
        "generated_at": now.isoformat(),
        "time_window_minutes": minutes,
        "error_rates": {
            "current": current_rates,
            "previous": previous_rates,
            "trend": trend
        },
        "risk": risk,
        "anomalies": anomalies,
        "top_errors": top_errors,
        "summary": {
            "status": "critical" if risk["score"] >= 70 else "warning" if risk["score"] >= 30 else "healthy",
            "message": _generate_summary_message(risk, trend, anomalies, current_rates)
        }
    }


def _generate_summary_message(risk: dict, trend: str, anomalies: List[dict], rates: dict) -> str:
    """Generate a human-readable summary message."""
    if risk["score"] >= 70:
        return f"Critical: High error rate ({rates['error_rate']}%) with {len(anomalies)} anomalies detected. Immediate attention required."
    elif risk["score"] >= 50:
        return f"Warning: Elevated error rate ({rates['error_rate']}%). Error trend is {trend}."
    elif risk["score"] >= 30:
        return f"Moderate risk: Error rate at {rates['error_rate']}%. Monitor closely."
    elif rates["total_logs"] == 0:
        return "No logs received in this time window."
    else:
        return f"Healthy: Error rate at {rates['error_rate']}%. System operating normally."
