"""
GitHub Webhook Handler

Parses workflow_run events from GitHub Actions and extracts
deployment metadata for processing.
"""

from fastapi import Request, HTTPException
from typing import Optional
import logging

from .redis_queue import enqueue_deploy_event

logger = logging.getLogger(__name__)


async def handle_github_webhook(request: Request, event_type: Optional[str] = None) -> dict:
    """
    Handle incoming GitHub webhook events.
    
    Filters for workflow_run events with 'completed' action,
    extracts deployment metadata, and queues for processing.
    
    Args:
        request: FastAPI request object
        event_type: X-GitHub-Event header value
        
    Returns:
        dict: Response message indicating the result
    """
    try:
        payload = await request.json()
    except Exception as e:
        logger.error(f"Failed to parse webhook payload: {e}")
        raise HTTPException(status_code=400, detail="Invalid JSON payload")
    
    # Log the event type
    logger.info(f"Received GitHub event: {event_type}")
    
    # Only process workflow_run events
    if event_type != "workflow_run":
        logger.info(f"Ignoring non-workflow_run event: {event_type}")
        return {"message": f"Ignored event type: {event_type}", "processed": False}
    
    # Get the action (requested, in_progress, completed)
    action = payload.get("action")
    if action != "completed":
        logger.info(f"Ignoring non-completed action: {action}")
        return {"message": f"Ignored action: {action}", "processed": False}
    
    # Extract workflow_run data
    workflow_run = payload.get("workflow_run", {})
    repository = payload.get("repository", {})
    
    # Only process push-triggered workflows (deployments)
    event_trigger = workflow_run.get("event")
    if event_trigger not in ["push", "release", "deployment"]:
        logger.info(f"Ignoring non-deployment trigger: {event_trigger}")
        return {"message": f"Ignored trigger: {event_trigger}", "processed": False}
    
    # Build deployment event data
    event_data = {
        "workflow_id": workflow_run.get("id"),
        "workflow_name": workflow_run.get("name"),
        "run_number": workflow_run.get("run_number"),
        "commit_sha": workflow_run.get("head_sha"),
        "branch": workflow_run.get("head_branch"),
        "status": workflow_run.get("status"),
        "conclusion": workflow_run.get("conclusion"),  # success, failure, cancelled, etc.
        "created_at": workflow_run.get("created_at"),
        "updated_at": workflow_run.get("updated_at"),
        "html_url": workflow_run.get("html_url"),
        "repository": {
            "full_name": repository.get("full_name"),
            "name": repository.get("name"),
            "owner": repository.get("owner", {}).get("login"),
            "html_url": repository.get("html_url")
        },
        "actor": {
            "login": workflow_run.get("actor", {}).get("login"),
            "avatar_url": workflow_run.get("actor", {}).get("avatar_url")
        },
        "event_trigger": event_trigger
    }
    
    # Log the deployment event
    logger.info(
        f"Processing deployment: {event_data['repository']['full_name']} "
        f"#{event_data['run_number']} - {event_data['conclusion']}"
    )
    
    # Queue the event for processing
    success = enqueue_deploy_event(event_data)
    
    if success:
        logger.info(f"Deployment event queued: workflow_id={event_data['workflow_id']}")
        return {
            "message": "Deployment event queued for processing",
            "processed": True,
            "workflow_id": event_data["workflow_id"],
            "conclusion": event_data["conclusion"]
        }
    else:
        logger.error("Failed to queue deployment event")
        return {
            "message": "Failed to queue event - Redis unavailable",
            "processed": False,
            "workflow_id": event_data["workflow_id"]
        }
