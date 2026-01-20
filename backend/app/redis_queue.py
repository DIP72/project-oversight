"""
Redis Queue Handler

Manages the connection to Redis and provides functions
for queueing deployment events.
"""

import redis
import json
import os
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# Redis configuration from environment variables
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")
QUEUE_NAME = os.getenv("REDIS_QUEUE_NAME", "deploy_events")

# Redis client (lazy initialization)
_redis_client: Optional[redis.Redis] = None


def get_redis_client() -> redis.Redis:
    """
    Get or create Redis client instance.
    
    Returns:
        redis.Redis: Redis client instance
    """
    global _redis_client
    if _redis_client is None:
        _redis_client = redis.Redis.from_url(
            REDIS_URL,
            decode_responses=True,
            socket_connect_timeout=5
        )
    return _redis_client


def test_redis_connection() -> bool:
    """
    Test if Redis connection is working.
    
    Returns:
        bool: True if Redis is connected, False otherwise
    """
    try:
        client = get_redis_client()
        client.ping()
        return True
    except redis.ConnectionError as e:
        logger.warning(f"Redis connection failed: {e}")
        return False
    except Exception as e:
        logger.error(f"Redis error: {e}")
        return False


def enqueue_deploy_event(data: dict) -> bool:
    """
    Push a deployment event to the Redis queue.
    
    Args:
        data: Deployment event data dictionary
        
    Returns:
        bool: True if successfully queued, False otherwise
    """
    try:
        client = get_redis_client()
        event_json = json.dumps(data)
        client.rpush(QUEUE_NAME, event_json)
        logger.debug(f"Event queued: {data.get('workflow_id')}")
        return True
    except redis.ConnectionError as e:
        logger.error(f"Failed to queue event - Redis connection error: {e}")
        return False
    except Exception as e:
        logger.error(f"Failed to queue event: {e}")
        return False


def dequeue_deploy_event(timeout: int = 0) -> Optional[dict]:
    """
    Pop a deployment event from the Redis queue.
    
    Args:
        timeout: Blocking timeout in seconds (0 = non-blocking)
        
    Returns:
        dict: Deployment event data, or None if queue is empty
    """
    try:
        client = get_redis_client()
        if timeout > 0:
            # Blocking pop
            result = client.blpop(QUEUE_NAME, timeout=timeout)
            if result:
                _, event_json = result
                return json.loads(event_json)
        else:
            # Non-blocking pop
            event_json = client.lpop(QUEUE_NAME)
            if event_json:
                return json.loads(event_json)
        return None
    except Exception as e:
        logger.error(f"Failed to dequeue event: {e}")
        return None


def get_queue_length() -> int:
    """
    Get the current length of the deploy events queue.
    
    Returns:
        int: Number of events in the queue
    """
    try:
        client = get_redis_client()
        return client.llen(QUEUE_NAME)
    except Exception as e:
        logger.error(f"Failed to get queue length: {e}")
        return 0