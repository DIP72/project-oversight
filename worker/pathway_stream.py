"""
Pathway Streaming Module with Integrated RAG - Post-Deployment Sentry

A real-time streaming pipeline that:
1. Ingests GitHub deployment webhooks
2. Queries Prometheus for real metrics
3. Queries Loki for real logs
4. Computes risk scores in the stream
5. Triggers RAG + Gemini LLM for high-risk explanations
6. Sends alerts with AI-generated insights

This implements the hackathon requirement: RAG executed in response to live streaming data.

Usage:
    python pathway_stream.py

Requirements:
    pathway>=0.6.0
    google-generativeai
    chromadb
    httpx
"""

import os
import sys
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

import httpx
import pathway as pw

# Configure logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("pathway_stream")

# Configuration
DATA_DIR = Path(os.getenv("DATA_DIR", "/app/data"))
DEPLOY_EVENTS_FILE = DATA_DIR / "deploy_events.jsonl"
RISK_THRESHOLD = float(os.getenv("RISK_THRESHOLD", "50"))
PROMETHEUS_URL = os.getenv("PROMETHEUS_URL", "http://prometheus:9090")
LOKI_URL = os.getenv("LOKI_URL", "http://loki:3100")
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL", "")


# =============================================================================
# Real Metrics Functions (Prometheus + Loki)
# =============================================================================

def fetch_prometheus_metrics(service_name: str = "sample-app") -> Dict[str, float]:
    """
    Fetch real metrics from Prometheus.
    
    Queries:
    - Error rate
    - Request latency
    - Request count
    """
    metrics = {
        "error_rate": 0.0,
        "latency_p95": 0.0,
        "request_count": 0.0
    }
    
    try:
        # Error rate query
        error_query = f'sum(rate(http_requests_total{{service="{service_name}",status=~"5.."}}[5m])) / sum(rate(http_requests_total{{service="{service_name}"}}[5m])) * 100'
        
        response = httpx.get(
            f"{PROMETHEUS_URL}/api/v1/query",
            params={"query": error_query},
            timeout=5.0
        )
        
        if response.status_code == 200:
            data = response.json()
            if data.get("data", {}).get("result"):
                metrics["error_rate"] = float(data["data"]["result"][0]["value"][1])
        
        # Latency query
        latency_query = f'histogram_quantile(0.95, rate(http_request_duration_seconds_bucket{{service="{service_name}"}}[5m])) * 1000'
        
        response = httpx.get(
            f"{PROMETHEUS_URL}/api/v1/query",
            params={"query": latency_query},
            timeout=5.0
        )
        
        if response.status_code == 200:
            data = response.json()
            if data.get("data", {}).get("result"):
                metrics["latency_p95"] = float(data["data"]["result"][0]["value"][1])
        
        logger.debug(f"Prometheus metrics for {service_name}: {metrics}")
        
    except Exception as e:
        logger.warning(f"Failed to fetch Prometheus metrics: {e}")
    
    return metrics


def fetch_loki_logs(service_name: str = "sample-app", limit: int = 10) -> str:
    """
    Fetch recent logs from Loki for context.
    
    Returns concatenated error logs for RAG context.
    """
    logs_text = ""
    
    try:
        query = f'{{job="containerlogs"}} |= "error" | json'
        
        response = httpx.get(
            f"{LOKI_URL}/loki/api/v1/query_range",
            params={
                "query": query,
                "limit": limit,
                "start": str(int((datetime.utcnow().timestamp() - 300) * 1e9)),  # Last 5 mins
                "end": str(int(datetime.utcnow().timestamp() * 1e9))
            },
            timeout=5.0
        )
        
        if response.status_code == 200:
            data = response.json()
            results = data.get("data", {}).get("result", [])
            
            for stream in results[:5]:
                for value in stream.get("values", [])[:3]:
                    logs_text += value[1] + "\n"
        
        logger.debug(f"Fetched {len(logs_text)} chars of logs from Loki")
        
    except Exception as e:
        logger.warning(f"Failed to fetch Loki logs: {e}")
    
    return logs_text[:2000]  # Limit context size


# =============================================================================
# Risk Score Computation
# =============================================================================

def compute_risk_score(
    error_rate: float,
    latency: float,
    status: str,
    has_errors_in_logs: bool = False
) -> tuple:
    """
    Compute deployment risk score.
    
    Returns:
        (risk_score, risk_level)
    """
    score = 0.0
    
    # Error rate contribution (0-40 points)
    if error_rate >= 10:
        score += 40
    elif error_rate >= 5:
        score += 30
    elif error_rate >= 2:
        score += 20
    elif error_rate >= 1:
        score += 10
    else:
        score += error_rate * 10
    
    # Latency contribution (0-30 points)
    if latency >= 500:
        score += 30
    elif latency >= 300:
        score += 20
    elif latency >= 200:
        score += 10
    else:
        score += latency / 50
    
    # Workflow status (0-20 points)
    if status == "failure":
        score += 20
    elif status == "cancelled":
        score += 10
    
    # Log errors (0-10 points)
    if has_errors_in_logs:
        score += 10
    
    # Determine level
    if score >= 70:
        level = "critical"
    elif score >= 50:
        level = "high"
    elif score >= 30:
        level = "medium"
    else:
        level = "low"
    
    return min(100.0, score), level


# =============================================================================
# RAG + LLM Explanation (Executed in Stream!)
# =============================================================================

def generate_rag_explanation(event: Dict[str, Any]) -> str:
    """
    Generate RAG-based explanation using Gemini.
    
    This is called as a Pathway UDF transform on high-risk events.
    The RAG retrieval and LLM call happen INSIDE the streaming pipeline.
    """
    try:
        # Import RAG module
        from rag.llm_explainer import explain_with_rag
        
        explanation = explain_with_rag(event)
        logger.info(f"Generated RAG explanation for {event.get('repo')}")
        return explanation
        
    except Exception as e:
        logger.error(f"RAG explanation failed: {e}")
        return f"Unable to generate AI explanation: {str(e)[:100]}"


# =============================================================================
# Slack Alert with Explanation
# =============================================================================

def send_enriched_alert(event: Dict[str, Any], explanation: str) -> None:
    """
    Send Slack alert with AI-generated explanation.
    """
    risk_emoji = "🔴" if event.get("risk_score", 0) >= 70 else "🟠" if event.get("risk_score", 0) >= 50 else "🟡"
    
    alert_text = f"""
{risk_emoji} *HIGH RISK DEPLOYMENT DETECTED*

*Repository:* `{event.get('repo', 'unknown')}`
*Commit:* `{event.get('commit', 'unknown')[:7]}`
*Status:* {event.get('status', 'unknown')}
*Risk Score:* *{event.get('risk_score', 0):.1f}* / 100
*Error Rate:* {event.get('error_rate', 0):.2f}%
*Latency:* {event.get('latency', 0):.0f}ms

---
*🤖 AI Analysis:*
{explanation[:1000]}
"""
    
    # Log to console
    logger.warning(f"HIGH RISK ALERT: {event.get('repo')} - Score: {event.get('risk_score', 0):.1f}")
    print("\n" + "="*70)
    print("🚨 DEPLOYMENT RISK ALERT WITH AI EXPLANATION")
    print("="*70)
    print(alert_text)
    print("="*70 + "\n")
    
    # Send to Slack if configured
    if SLACK_WEBHOOK_URL:
        try:
            payload = {"text": alert_text}
            response = httpx.post(SLACK_WEBHOOK_URL, json=payload, timeout=10)
            response.raise_for_status()
            logger.info("Slack alert sent successfully")
        except Exception as e:
            logger.error(f"Failed to send Slack alert: {e}")


# =============================================================================
# Pathway Stream Pipeline with RAG Integration
# =============================================================================

def create_streaming_pipeline():
    """
    Create the Pathway streaming pipeline with integrated RAG.
    
    Pipeline stages:
    1. Read JSONL events
    2. Parse and extract fields
    3. Fetch real metrics from Prometheus
    4. Fetch logs from Loki
    5. Compute risk score
    6. For high-risk: Generate RAG explanation
    7. Send enriched alerts
    """
    logger.info("="*60)
    logger.info("Starting Pathway RAG-Enabled Streaming Pipeline")
    logger.info(f"Data file: {DEPLOY_EVENTS_FILE}")
    logger.info(f"Risk threshold: {RISK_THRESHOLD}")
    logger.info(f"Prometheus: {PROMETHEUS_URL}")
    logger.info(f"Loki: {LOKI_URL}")
    logger.info("="*60)
    
    # Ensure data directory exists
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    
    if not DEPLOY_EVENTS_FILE.exists():
        logger.warning(f"Creating empty events file: {DEPLOY_EVENTS_FILE}")
        DEPLOY_EVENTS_FILE.touch()
    
    # Initialize RAG documents
    try:
        from rag.document_loader import ensure_documents_loaded
        doc_count = ensure_documents_loaded()
        logger.info(f"RAG vector store ready with {doc_count} documents")
    except Exception as e:
        logger.warning(f"RAG initialization failed: {e}")
    
    # Read streaming events
    raw_lines = pw.io.fs.read(
        path=str(DATA_DIR),
        mode="streaming",
        format="plaintext",
        autocommit_duration_ms=1000
    )
    
    # =========================================================================
    # UDF 1: Parse event and fetch real metrics
    # =========================================================================
    @pw.udf
    def enrich_event(raw_data: str) -> str:
        """
        Parse event, fetch Prometheus metrics, Loki logs, and compute risk.
        All external calls happen inside this UDF in the stream.
        """
        try:
            data = raw_data.strip()
            if not data:
                return ""
            
            payload = json.loads(data)
            if "workflow_run" not in payload:
                return ""
            
            wf = payload.get("workflow_run", {})
            repo = payload.get("repository", {})
            
            # Extract event fields
            event = {
                "repo": repo.get("full_name", "unknown"),
                "commit": (wf.get("head_sha", "") or "")[:7],
                "status": wf.get("conclusion", "unknown"),
                "timestamp": wf.get("updated_at", datetime.utcnow().isoformat()),
                "workflow_id": str(wf.get("id", ""))
            }
            
            # Fetch REAL metrics from Prometheus
            metrics = fetch_prometheus_metrics()
            event["error_rate"] = metrics.get("error_rate", 0.0)
            event["latency"] = metrics.get("latency_p95", 0.0)
            
            # Fetch logs from Loki for context
            logs = fetch_loki_logs()
            has_errors = "error" in logs.lower() if logs else False
            
            # Compute risk score
            risk_score, risk_level = compute_risk_score(
                error_rate=event["error_rate"],
                latency=event["latency"],
                status=event["status"],
                has_errors_in_logs=has_errors
            )
            
            event["risk_score"] = risk_score
            event["risk_level"] = risk_level
            event["logs_snippet"] = logs[:500] if logs else ""
            
            return json.dumps(event)
            
        except Exception as e:
            logger.error(f"Event enrichment failed: {e}")
            return ""
    
    # =========================================================================
    # UDF 2: Generate RAG explanation for high-risk events
    # =========================================================================
    @pw.udf
    def add_rag_explanation(enriched_json: str) -> str:
        """
        For high-risk events, generate RAG + LLM explanation.
        This is where RAG is executed IN THE STREAM.
        """
        if not enriched_json:
            return ""
        
        try:
            event = json.loads(enriched_json)
            risk_score = event.get("risk_score", 0)
            
            # Only generate explanation for high-risk events
            if risk_score >= RISK_THRESHOLD:
                logger.info(f"Generating RAG explanation for high-risk event (score: {risk_score})")
                explanation = generate_rag_explanation(event)
                event["ai_explanation"] = explanation
                
                # Send alert with explanation
                send_enriched_alert(event, explanation)
            else:
                event["ai_explanation"] = ""
                logger.info(f"Low risk ({risk_score:.1f}), skipping RAG")
            
            return json.dumps(event)
            
        except Exception as e:
            logger.error(f"RAG UDF failed: {e}")
            return enriched_json
    
    # Apply transformations
    enriched = raw_lines.select(
        enriched=enrich_event(pw.this.data)
    ).filter(pw.this.enriched != "")
    
    # Apply RAG for high-risk events
    with_explanation = enriched.select(
        final=add_rag_explanation(pw.this.enriched)
    ).filter(pw.this.final != "")
    
    return with_explanation


def run_pipeline():
    """Run the streaming pipeline."""
    events = create_streaming_pipeline()
    
    # Output to stdout for visibility
    pw.io.jsonlines.write(events, "-")
    
    # Subscribe for additional processing
    def on_change(key, row, time, is_addition):
        if is_addition:
            try:
                data = json.loads(row.get("final", "{}"))
                risk = data.get("risk_score", 0)
                if risk >= RISK_THRESHOLD:
                    logger.info(f"✅ Processed high-risk event: {data.get('repo')} (score: {risk})")
            except:
                pass
    
    pw.io.subscribe(events, on_change)
    
    logger.info("Pipeline started. Watching for deployment events...")
    logger.info(f"Add events to: {DEPLOY_EVENTS_FILE}")
    logger.info("Press Ctrl+C to stop.")
    
    pw.run(monitoring_level=pw.MonitoringLevel.NONE)


def main():
    """Entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Pathway RAG-enabled streaming pipeline for deployment monitoring"
    )
    parser.add_argument("--threshold", type=float, default=None)
    parser.add_argument("--data-file", type=str, default=None)
    
    args = parser.parse_args()
    
    global RISK_THRESHOLD, DEPLOY_EVENTS_FILE
    if args.threshold:
        RISK_THRESHOLD = args.threshold
    if args.data_file:
        DEPLOY_EVENTS_FILE = Path(args.data_file)
    
    try:
        run_pipeline()
    except KeyboardInterrupt:
        logger.info("\nShutdown requested. Goodbye!")
        sys.exit(0)
    except Exception as e:
        logger.exception(f"Pipeline error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
