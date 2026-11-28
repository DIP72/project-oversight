"""
Background Worker - Risk Analysis Pipeline

Main worker that:
1. Consumes deployment events from Redis queue
2. Queries Prometheus for metrics
3. Computes risk scores
4. Fetches GitHub logs for high-risk events
5. Stores incidents in PostgreSQL
"""

import os
import sys
import time
import signal
import logging
from typing import Optional, Dict, Any
import json
from pathlib import Path

# Load environment variables from root .env file
from dotenv import load_dotenv
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(env_path)

# Add parent directory for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import redis

from prometheus_client_module import get_metrics_for_risk_analysis
from risk_score import compute_risk_score, RiskAnalysisResult
from github_api import fetch_workflow_logs
from database import init_database, test_connection, IncidentRepository

# Configure logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("worker")

# Configuration
REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379")
QUEUE_NAME = os.getenv("REDIS_QUEUE_NAME", "deploy_events")
RISK_THRESHOLD = float(os.getenv("RISK_THRESHOLD", "50"))
POLL_INTERVAL = int(os.getenv("POLL_INTERVAL", "5"))  # seconds
SERVICE_NAME = os.getenv("MONITORED_SERVICE", "sample-app")

# Graceful shutdown flag
shutdown_requested = False


def signal_handler(signum, frame):
    """Handle shutdown signals gracefully."""
    global shutdown_requested
    logger.info(f"Received signal {signum}, initiating graceful shutdown...")
    shutdown_requested = True


class DeployEventProcessor:
    """Processes deployment events from the queue."""
    
    def __init__(self):
        self.redis_client = redis.Redis.from_url(
            REDIS_URL,
            decode_responses=True,
            socket_connect_timeout=5,
            socket_timeout=None
        )
        self.risk_threshold = RISK_THRESHOLD
        self.service_name = SERVICE_NAME
    
    def process_event(self, event_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Process a single deployment event.
        
        Args:
            event_data: Deployment event from queue
            
        Returns:
            Processing result dict or None
        """
        workflow_id = event_data.get("workflow_id")
        repository = event_data.get("repository", {})
        repo_full_name = repository.get("full_name", "unknown/unknown")
        commit_sha = event_data.get("commit_sha", "unknown")
        
        logger.info(f"Processing deployment: {repo_full_name}@{commit_sha[:7]}")
        
        # Step 1: Query Prometheus metrics
        logger.debug("Querying Prometheus for metrics...")
        metrics = get_metrics_for_risk_analysis(self.service_name)
        
        if not any(m.get("current") is not None for m in metrics.values()):
            logger.warning("No metrics available from Prometheus, skipping analysis")
            return {
                "status": "skipped",
                "reason": "no_metrics",
                "workflow_id": workflow_id
            }
        
        # Step 2: Compute risk score
        logger.debug("Computing risk score...")
        risk_result = compute_risk_score(metrics, threshold=self.risk_threshold)
        
        logger.info(
            f"Risk analysis complete: score={risk_result.risk_score}, "
            f"level={risk_result.risk_level}"
        )
        
        # Step 3: Check if above threshold
        if risk_result.risk_score < self.risk_threshold:
            logger.info(f"Risk score {risk_result.risk_score} below threshold {self.risk_threshold}, no action needed")
            return {
                "status": "ok",
                "risk_score": risk_result.risk_score,
                "risk_level": risk_result.risk_level,
                "workflow_id": workflow_id,
                "stored": False
            }
        
        # Step 4: Fetch GitHub logs for high-risk events
        github_logs = None
        if risk_result.risk_score >= self.risk_threshold:
            logger.info("High risk detected, fetching GitHub logs...")
            owner, repo = self._parse_repo_name(repo_full_name)
            if owner and repo and workflow_id:
                try:
                    github_logs = fetch_workflow_logs(owner, repo, int(workflow_id))
                    if github_logs:
                        logger.info(f"Retrieved {len(github_logs)} characters of logs")
                except Exception as e:
                    logger.warning(f"Failed to fetch GitHub logs: {e}")
        
        # Step 5: Store incident in database
        logger.info("Storing incident in database...")
        incident = IncidentRepository.create(
            workflow_id=str(workflow_id),
            commit_sha=commit_sha,
            repository=repo_full_name,
            risk_score=risk_result.risk_score,
            risk_level=risk_result.risk_level,
            summary=risk_result.summary,
            metrics_snapshot=risk_result.to_dict().get("metrics"),
            github_logs=github_logs,
            workflow_name=event_data.get("workflow_name"),
            run_number=event_data.get("run_number"),
            branch=event_data.get("branch"),
            event_trigger=event_data.get("event_trigger"),
            workflow_url=event_data.get("html_url"),
            triggered_by=event_data.get("actor", {}).get("login")
        )
        
        if incident:
            logger.info(f"✅ Incident #{incident.id} created for {repo_full_name}")
            return {
                "status": "incident_created",
                "incident_id": incident.id,
                "risk_score": risk_result.risk_score,
                "risk_level": risk_result.risk_level,
                "workflow_id": workflow_id,
                "stored": True
            }
        else:
            logger.error("Failed to store incident in database")
            return {
                "status": "error",
                "reason": "database_error",
                "workflow_id": workflow_id,
                "stored": False
            }
    
    def _parse_repo_name(self, full_name: str) -> tuple:
        """Parse owner/repo from full repository name."""
        if "/" in full_name:
            parts = full_name.split("/", 1)
            return parts[0], parts[1]
        return None, None
    
    def dequeue_event(self, timeout: int = 5) -> Optional[Dict[str, Any]]:
        """
        Pop an event from the Redis queue.
        
        Args:
            timeout: Blocking timeout in seconds
            
        Returns:
            Event data or None
        """
        try:
            result = self.redis_client.blpop(QUEUE_NAME, timeout=timeout)
            if result:
                _, event_json = result
                return json.loads(event_json)
            return None
        except (redis.ConnectionError, redis.TimeoutError) as e:
            logger.debug(f"Redis queue timeout: {e}")
            return None
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in queue: {e}")
            return None
    
    def run(self):
        """Main worker loop."""
        logger.info("=" * 50)
        logger.info("Starting Post-Deployment Sentry Worker")
        logger.info(f"Redis: {REDIS_URL}")
        logger.info(f"Queue: {QUEUE_NAME}")
        logger.info(f"Risk Threshold: {self.risk_threshold}")
        logger.info(f"Service: {self.service_name}")
        logger.info("=" * 50)
        
        # Test connections
        if not test_connection():
            logger.error("Database connection failed, exiting")
            return
        
        try:
            self.redis_client.ping()
            logger.info("✅ Redis connection OK")
        except redis.ConnectionError:
            logger.error("Redis connection failed, exiting")
            return
        
        processed = 0
        errors = 0
        
        while not shutdown_requested:
            try:
                event = self.dequeue_event(timeout=POLL_INTERVAL)
                
                if event:
                    try:
                        result = self.process_event(event)
                        processed += 1
                        logger.debug(f"Processed event: {result}")
                    except Exception as e:
                        errors += 1
                        logger.exception(f"Error processing event: {e}")
                else:
                    # No event, just continue polling
                    logger.debug("Queue empty, waiting...")
                    
            except KeyboardInterrupt:
                break
            except Exception as e:
                errors += 1
                logger.exception(f"Worker error: {e}")
                time.sleep(1)  # Backoff on error
        
        logger.info(f"Worker shutting down. Processed: {processed}, Errors: {errors}")


def main():
    """Entry point."""
    # Register signal handlers
    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)
    
    # Initialize database
    logger.info("Initializing database...")
    init_database()
    
    # Start worker
    processor = DeployEventProcessor()
    processor.run()


if __name__ == "__main__":
    main()
