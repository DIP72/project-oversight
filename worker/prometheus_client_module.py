"""
Prometheus Client - Query metrics from Prometheus

Provides functions to query error rates, latency percentiles,
and compute baseline comparisons for risk analysis.
"""

import httpx
import logging
from typing import Optional, Dict, Any, Tuple
from datetime import datetime, timedelta
import os

logger = logging.getLogger(__name__)

# Configuration
PROMETHEUS_URL = os.getenv("PROMETHEUS_URL", "http://prometheus:9090")


class PrometheusClient:
    """Client for querying Prometheus metrics."""
    
    def __init__(self, base_url: str = None):
        self.base_url = base_url or PROMETHEUS_URL
        self.client = httpx.Client(timeout=30.0)
    
    def query(self, promql: str) -> Optional[Dict[str, Any]]:
        """
        Execute an instant query against Prometheus.
        
        Args:
            promql: PromQL query string
            
        Returns:
            Query result data or None if failed
        """
        try:
            response = self.client.get(
                f"{self.base_url}/api/v1/query",
                params={"query": promql}
            )
            response.raise_for_status()
            data = response.json()
            
            if data.get("status") == "success":
                return data.get("data", {})
            else:
                logger.error(f"Prometheus query failed: {data.get('error')}")
                return None
                
        except Exception as e:
            logger.error(f"Prometheus query error: {e}")
            return None
    
    def query_range(
        self, 
        promql: str, 
        start: datetime, 
        end: datetime, 
        step: str = "1m"
    ) -> Optional[Dict[str, Any]]:
        """
        Execute a range query against Prometheus.
        
        Args:
            promql: PromQL query string
            start: Start time
            end: End time
            step: Query resolution step
            
        Returns:
            Query result data or None if failed
        """
        try:
            response = self.client.get(
                f"{self.base_url}/api/v1/query_range",
                params={
                    "query": promql,
                    "start": start.timestamp(),
                    "end": end.timestamp(),
                    "step": step
                }
            )
            response.raise_for_status()
            data = response.json()
            
            if data.get("status") == "success":
                return data.get("data", {})
            else:
                logger.error(f"Prometheus range query failed: {data.get('error')}")
                return None
                
        except Exception as e:
            logger.error(f"Prometheus range query error: {e}")
            return None
    
    def get_scalar_value(self, result: Dict[str, Any]) -> Optional[float]:
        """Extract scalar value from Prometheus query result."""
        try:
            results = result.get("result", [])
            if results and len(results) > 0:
                value = results[0].get("value", [])
                if len(value) >= 2:
                    return float(value[1])
            return None
        except (ValueError, TypeError, IndexError):
            return None
    
    def get_error_rate(self, service: str = "sample-app", window: str = "10m") -> Optional[float]:
        """
        Get error rate (5xx responses / total requests) for a service.
        
        Args:
            service: Service name (job label)
            window: Time window for rate calculation
            
        Returns:
            Error rate as percentage (0-100) or None
        """
        # Query: (rate of 5xx errors) / (rate of all requests) * 100
        query = f"""
            100 * (
                sum(rate(http_requests_total{{job="{service}", status=~"5.."}}[{window}])) or vector(0)
            ) / (
                sum(rate(http_requests_total{{job="{service}"}}[{window}])) > 0
            )
        """
        result = self.query(query.strip())
        return self.get_scalar_value(result) if result else None
    
    def get_latency_p95(self, service: str = "sample-app", window: str = "10m") -> Optional[float]:
        """
        Get 95th percentile latency for a service.
        
        Args:
            service: Service name (job label)
            window: Time window for calculation
            
        Returns:
            P95 latency in seconds or None
        """
        query = f"""
            histogram_quantile(0.95,
                sum(rate(http_request_duration_seconds_bucket{{job="{service}"}}[{window}])) by (le)
            )
        """
        result = self.query(query.strip())
        return self.get_scalar_value(result) if result else None
    
    def get_total_requests(self, service: str = "sample-app", window: str = "10m") -> Optional[float]:
        """
        Get total request count for a service in the given window.
        
        Args:
            service: Service name (job label)
            window: Time window
            
        Returns:
            Request count or None
        """
        query = f"""
            sum(increase(http_requests_total{{job="{service}"}}[{window}]))
        """
        result = self.query(query.strip())
        return self.get_scalar_value(result) if result else None
    
    def get_metrics_with_baseline(
        self, 
        service: str = "sample-app"
    ) -> Dict[str, Dict[str, Optional[float]]]:
        """
        Get current metrics (last 10 min) and baseline (last 2 hours) for comparison.
        
        Args:
            service: Service name (job label)
            
        Returns:
            Dict with 'current' and 'baseline' metrics
        """
        metrics = {
            "error_rate": {
                "current": self.get_error_rate(service, "10m"),
                "baseline": self.get_error_rate(service, "2h")
            },
            "latency_p95": {
                "current": self.get_latency_p95(service, "10m"),
                "baseline": self.get_latency_p95(service, "2h")
            },
            "total_requests": {
                "current": self.get_total_requests(service, "10m"),
                "baseline": self.get_total_requests(service, "2h") 
            }
        }
        
        # Normalize baseline request count to 10-minute equivalent
        if metrics["total_requests"]["baseline"]:
            metrics["total_requests"]["baseline"] /= 12  # 2h = 12 x 10min
        
        return metrics
    
    def close(self):
        """Close the HTTP client."""
        self.client.close()


# Convenience functions for direct use
_client: Optional[PrometheusClient] = None

def get_client() -> PrometheusClient:
    """Get or create the global Prometheus client."""
    global _client
    if _client is None:
        _client = PrometheusClient()
    return _client


def get_metrics_for_risk_analysis(service: str = "sample-app") -> Dict[str, Dict[str, Optional[float]]]:
    """
    Get metrics needed for risk score calculation.
    
    Returns current values and baseline for comparison.
    """
    return get_client().get_metrics_with_baseline(service)
