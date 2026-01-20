"""
Sample FastAPI Application - Simulates a Deployed API

This app demonstrates a typical API with Prometheus metrics instrumentation
for monitoring error rates, latency, and request counts.
"""

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import PlainTextResponse
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
import logging
import time
import random

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("sample_app")

app = FastAPI(
    title="Sample Deployed App",
    description="A sample API that simulates a deployed application with observability",
    version="1.0.0"
)

# ============== Prometheus Metrics ==============

# Request counter - tracks total requests by endpoint and status
REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"]
)

# Request latency histogram
REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "endpoint"],
    buckets=[0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0]
)

# Error counter
ERROR_COUNT = Counter(
    "http_errors_total",
    "Total HTTP errors",
    ["method", "endpoint", "error_type"]
)

# Business metrics
ORDERS_PROCESSED = Counter(
    "orders_processed_total",
    "Total orders processed",
    ["status"]
)


# ============== Middleware for Metrics ==============

@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    """Middleware to track request metrics."""
    start_time = time.time()
    
    try:
        response = await call_next(request)
        duration = time.time() - start_time
        
        # Record metrics
        REQUEST_COUNT.labels(
            method=request.method,
            endpoint=request.url.path,
            status=response.status_code
        ).inc()
        
        REQUEST_LATENCY.labels(
            method=request.method,
            endpoint=request.url.path
        ).observe(duration)
        
        return response
        
    except Exception as e:
        duration = time.time() - start_time
        ERROR_COUNT.labels(
            method=request.method,
            endpoint=request.url.path,
            error_type=type(e).__name__
        ).inc()
        raise


# ============== Endpoints ==============

@app.get("/")
async def root():
    """Health check endpoint - always returns OK."""
    logger.info("Health check requested")
    return {"status": "OK", "message": "Sample app is running"}


@app.get("/health")
async def health():
    """Detailed health check."""
    return {
        "status": "healthy",
        "service": "sample-app",
        "version": "1.0.0"
    }


@app.get("/error")
async def error_endpoint():
    """
    Simulates an error - raises an exception.
    Use this to test error monitoring and alerting.
    """
    logger.error("Simulated error triggered!")
    ERROR_COUNT.labels(
        method="GET",
        endpoint="/error",
        error_type="SimulatedError"
    ).inc()
    raise HTTPException(status_code=500, detail="Simulated internal server error")


@app.get("/random-error")
async def random_error():
    """
    Randomly fails ~30% of the time.
    Useful for testing error rate monitoring.
    """
    if random.random() < 0.3:
        logger.error("Random error occurred!")
        ERROR_COUNT.labels(
            method="GET",
            endpoint="/random-error",
            error_type="RandomError"
        ).inc()
        raise HTTPException(status_code=500, detail="Random failure occurred")
    
    logger.info("Random error endpoint - success")
    return {"status": "OK", "message": "Lucky! No error this time."}


@app.get("/slow")
async def slow_endpoint():
    """
    Simulates a slow response (1-3 seconds).
    Useful for testing latency monitoring.
    """
    delay = random.uniform(1.0, 3.0)
    logger.info(f"Slow endpoint - sleeping for {delay:.2f}s")
    time.sleep(delay)
    return {"status": "OK", "delay_seconds": round(delay, 2)}


@app.post("/order")
async def create_order():
    """
    Simulates order processing.
    ~10% chance of failure.
    """
    if random.random() < 0.1:
        ORDERS_PROCESSED.labels(status="failed").inc()
        logger.error("Order processing failed!")
        raise HTTPException(status_code=500, detail="Order processing failed")
    
    ORDERS_PROCESSED.labels(status="success").inc()
    logger.info("Order processed successfully")
    return {"status": "OK", "message": "Order processed"}


@app.get("/metrics")
async def metrics():
    """
    Prometheus metrics endpoint.
    Exposes all collected metrics in Prometheus format.
    """
    return PlainTextResponse(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST
    )


# Run with: uvicorn main:app --host 0.0.0.0 --port 8001
