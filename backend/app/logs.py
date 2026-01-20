"""
Logs Router - Live Log Fetching from Loki

Provides endpoints for querying logs from Loki log aggregation system.
Supports filtering by service, time range, and text search.
"""

from fastapi import APIRouter, Query, HTTPException
from typing import Optional, List
import httpx
import logging
import os
from datetime import datetime, timedelta
from urllib.parse import quote

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/logs", tags=["logs"])

# Loki configuration
LOKI_URL = os.getenv("LOKI_URL", "http://loki:3100")


async def query_loki(query: str, start: str, end: str, limit: int = 100) -> dict:
    """
    Execute a LogQL query against Loki.
    
    Args:
        query: LogQL query string
        start: Start time in RFC3339 or Unix timestamp
        end: End time in RFC3339 or Unix timestamp
        limit: Maximum number of entries to return
    
    Returns:
        Parsed JSON response from Loki
    """
    url = f"{LOKI_URL}/loki/api/v1/query_range"
    params = {
        "query": query,
        "start": start,
        "end": end,
        "limit": limit,
        "direction": "backward"  # Newest first
    }
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            return response.json()
    except httpx.TimeoutException:
        logger.error("Loki query timed out")
        raise HTTPException(status_code=504, detail="Loki query timed out")
    except httpx.HTTPStatusError as e:
        logger.error(f"Loki query failed: {e.response.status_code} - {e.response.text}")
        raise HTTPException(status_code=502, detail=f"Loki query failed: {e.response.text}")
    except httpx.RequestError as e:
        logger.error(f"Failed to connect to Loki: {e}")
        raise HTTPException(status_code=503, detail="Failed to connect to Loki")


def parse_loki_response(data: dict) -> List[dict]:
    """
    Parse Loki query response into a list of log entries.
    
    Args:
        data: Raw Loki API response
    
    Returns:
        List of parsed log entries with timestamp, message, and labels
    """
    entries = []
    
    if data.get("status") != "success":
        return entries
    
    result = data.get("data", {}).get("result", [])
    
    for stream in result:
        labels = stream.get("stream", {})
        values = stream.get("values", [])
        
        for timestamp_ns, message in values:
            # Convert nanoseconds to datetime
            timestamp_s = int(timestamp_ns) / 1e9
            dt = datetime.fromtimestamp(timestamp_s)
            
            entries.append({
                "timestamp": dt.isoformat(),
                "timestamp_ns": timestamp_ns,
                "message": message,
                "labels": labels,
                "service": labels.get("container_name", labels.get("job", "unknown")),
                "level": detect_log_level(message)
            })
    
    # Sort by timestamp (newest first)
    entries.sort(key=lambda x: x["timestamp_ns"], reverse=True)
    
    return entries


def detect_log_level(message: str) -> str:
    """
    Detect log level from message content.
    """
    message_lower = message.lower()
    if "error" in message_lower or "exception" in message_lower or "fatal" in message_lower:
        return "error"
    elif "warn" in message_lower:
        return "warning"
    elif "debug" in message_lower:
        return "debug"
    return "info"


@router.get("/live")
async def get_live_logs(
    service: Optional[str] = Query(None, description="Filter by service/container name"),
    minutes: int = Query(5, ge=1, le=60, description="Time range in minutes"),
    limit: int = Query(100, ge=1, le=500, description="Maximum entries to return"),
    search: Optional[str] = Query(None, description="Text search within logs")
) -> dict:
    """
    Get live logs from the last N minutes.
    
    Returns recent log entries from all services or a specific service.
    Supports text search filtering.
    """
    # Calculate time range
    end = datetime.utcnow()
    start = end - timedelta(minutes=minutes)
    
    # Build LogQL query
    if service:
        # Query specific service
        query = f'{{container_name=~".*{service}.*"}} |~ ".*"'
        if search:
            query = f'{{container_name=~".*{service}.*"}} |~ "(?i){search}"'
    else:
        # Query all services with logging label
        query = '{job="containerlogs"} |~ ".*"'
        if search:
            query = f'{{job="containerlogs"}} |~ "(?i){search}"'
    
    logger.info(f"Querying Loki: {query}")
    
    data = await query_loki(
        query=query,
        start=str(int(start.timestamp())),
        end=str(int(end.timestamp())),
        limit=limit
    )
    
    entries = parse_loki_response(data)
    
    return {
        "count": len(entries),
        "query": {
            "service": service,
            "minutes": minutes,
            "search": search
        },
        "entries": entries
    }


@router.get("/query")
async def query_logs(
    service: Optional[str] = Query(None, description="Filter by service name"),
    start: Optional[str] = Query(None, description="Start time (ISO format or Unix timestamp)"),
    end: Optional[str] = Query(None, description="End time (ISO format or Unix timestamp)"),
    query: Optional[str] = Query(None, description="Text to search for"),
    level: Optional[str] = Query(None, description="Log level filter: error, warning, info, debug"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum entries")
) -> dict:
    """
    Query logs with advanced filtering options.
    
    Supports time range, service filtering, text search, and log level filtering.
    """
    # Default time range: last 15 minutes
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(minutes=15)
    
    if end:
        try:
            if end.isdigit():
                end_time = datetime.fromtimestamp(int(end))
            else:
                end_time = datetime.fromisoformat(end.replace("Z", "+00:00"))
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid end time format")
    
    if start:
        try:
            if start.isdigit():
                start_time = datetime.fromtimestamp(int(start))
            else:
                start_time = datetime.fromisoformat(start.replace("Z", "+00:00"))
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid start time format")
    
    # Build LogQL query
    label_selector = '{job="containerlogs"}'
    if service:
        label_selector = f'{{container_name=~".*{service}.*"}}'
    
    filters = []
    if query:
        filters.append(f'|~ "(?i){query}"')
    if level:
        level_pattern = level.lower()
        if level_pattern == "error":
            filters.append('|~ "(?i)(error|exception|fatal)"')
        elif level_pattern == "warning":
            filters.append('|~ "(?i)warn"')
        elif level_pattern == "debug":
            filters.append('|~ "(?i)debug"')
    
    logql = label_selector + " ".join(filters) if filters else label_selector + ' |~ ".*"'
    
    logger.info(f"LogQL query: {logql}")
    
    data = await query_loki(
        query=logql,
        start=str(int(start_time.timestamp())),
        end=str(int(end_time.timestamp())),
        limit=limit
    )
    
    entries = parse_loki_response(data)
    
    return {
        "count": len(entries),
        "query": {
            "service": service,
            "start": start_time.isoformat(),
            "end": end_time.isoformat(),
            "search": query,
            "level": level,
            "logql": logql
        },
        "entries": entries
    }


@router.get("/services")
async def list_services() -> dict:
    """
    List available services/containers that are being logged.
    
    Queries Loki for distinct container names.
    """
    url = f"{LOKI_URL}/loki/api/v1/labels"
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url)
            response.raise_for_status()
            data = response.json()
    except httpx.RequestError as e:
        logger.error(f"Failed to get labels from Loki: {e}")
        raise HTTPException(status_code=503, detail="Failed to connect to Loki")
    
    # Get container_name label values
    values_url = f"{LOKI_URL}/loki/api/v1/label/container_name/values"
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(values_url)
            response.raise_for_status()
            values_data = response.json()
    except httpx.RequestError:
        # Fallback: return empty list if label doesn't exist
        return {"services": [], "labels": data.get("data", [])}
    
    services = values_data.get("data", [])
    
    # Also try to get job labels
    job_url = f"{LOKI_URL}/loki/api/v1/label/job/values"
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(job_url)
            response.raise_for_status()
            job_data = response.json()
            jobs = job_data.get("data", [])
    except httpx.RequestError:
        jobs = []
    
    return {
        "services": services,
        "jobs": jobs,
        "labels": data.get("data", [])
    }


@router.get("/health")
async def logs_health() -> dict:
    """
    Check Loki connection health.
    """
    url = f"{LOKI_URL}/ready"
    
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(url)
            is_ready = response.status_code == 200
    except httpx.RequestError:
        is_ready = False
    
    return {
        "loki_url": LOKI_URL,
        "loki_status": "connected" if is_ready else "disconnected"
    }
