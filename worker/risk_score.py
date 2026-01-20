"""
Risk Score Calculator

Computes a risk score (0-100) based on z-score analysis of metrics
comparing current values to baseline measurements.
"""

import logging
import math
from typing import Dict, Optional, List, Tuple
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class MetricAnalysis:
    """Analysis result for a single metric."""
    name: str
    current_value: Optional[float]
    baseline_value: Optional[float]
    z_score: Optional[float]
    is_anomaly: bool
    contribution: float  # Contribution to overall risk score
    severity: str  # "normal", "warning", "critical"


@dataclass
class RiskAnalysisResult:
    """Complete risk analysis result."""
    risk_score: float  # 0-100
    risk_level: str  # "low", "medium", "high", "critical"
    metrics: List[MetricAnalysis]
    summary: str
    
    def to_dict(self) -> dict:
        return {
            "risk_score": self.risk_score,
            "risk_level": self.risk_level,
            "summary": self.summary,
            "metrics": [
                {
                    "name": m.name,
                    "current": m.current_value,
                    "baseline": m.baseline_value,
                    "z_score": m.z_score,
                    "is_anomaly": m.is_anomaly,
                    "contribution": m.contribution,
                    "severity": m.severity
                }
                for m in self.metrics
            ]
        }


class RiskScoreCalculator:
    """
    Calculates risk scores using z-score based anomaly detection.
    
    The risk score is computed by:
    1. Calculating z-scores for each metric (how many std devs from baseline)
    2. Weighting metrics by importance
    3. Combining into a 0-100 score
    """
    
    # Metric weights (must sum to 1.0)
    METRIC_WEIGHTS = {
        "error_rate": 0.5,      # Errors are most critical
        "latency_p95": 0.35,    # Latency is important
        "total_requests": 0.15  # Traffic changes less critical
    }
    
    # Z-score thresholds
    WARNING_THRESHOLD = 1.5   # 1.5 std devs from mean
    CRITICAL_THRESHOLD = 3.0  # 3 std devs from mean
    
    # Assumed standard deviation as fraction of baseline
    # (used when we can't calculate actual std dev from historical data)
    ASSUMED_STD_FRACTION = 0.25
    
    def __init__(self, threshold: float = 50.0):
        """
        Initialize the risk calculator.
        
        Args:
            threshold: Risk score threshold for triggering alerts (0-100)
        """
        self.threshold = threshold
    
    def calculate_z_score(
        self, 
        current: Optional[float], 
        baseline: Optional[float]
    ) -> Tuple[Optional[float], float]:
        """
        Calculate z-score for a metric.
        
        Args:
            current: Current metric value
            baseline: Baseline metric value (treated as mean)
            
        Returns:
            Tuple of (z_score, assumed_std)
        """
        if current is None or baseline is None:
            return None, 0.0
        
        if baseline == 0:
            # Handle zero baseline - any current value is anomalous
            if current > 0:
                return 3.0, 0.0  # Treat as high z-score
            return 0.0, 0.0
        
        # Assume std is a fraction of baseline
        assumed_std = abs(baseline) * self.ASSUMED_STD_FRACTION
        
        if assumed_std == 0:
            assumed_std = 0.01  # Avoid division by zero
        
        z_score = (current - baseline) / assumed_std
        return z_score, assumed_std
    
    def analyze_metric(
        self, 
        name: str, 
        current: Optional[float], 
        baseline: Optional[float],
        weight: float
    ) -> MetricAnalysis:
        """
        Analyze a single metric and determine its risk contribution.
        
        Args:
            name: Metric name
            current: Current value
            baseline: Baseline value
            weight: Weight in overall score (0-1)
            
        Returns:
            MetricAnalysis with z-score and contribution
        """
        z_score, _ = self.calculate_z_score(current, baseline)
        
        # Determine severity and if anomalous
        if z_score is None:
            severity = "unknown"
            is_anomaly = False
            contribution = 0.0
        elif abs(z_score) >= self.CRITICAL_THRESHOLD:
            severity = "critical"
            is_anomaly = True
            # Cap contribution at 100 per metric before weighting
            contribution = min(100, abs(z_score) * 20) * weight
        elif abs(z_score) >= self.WARNING_THRESHOLD:
            severity = "warning"
            is_anomaly = True
            contribution = abs(z_score) * 15 * weight
        else:
            severity = "normal"
            is_anomaly = False
            contribution = abs(z_score) * 5 * weight  # Small contribution for normal variance
        
        return MetricAnalysis(
            name=name,
            current_value=current,
            baseline_value=baseline,
            z_score=round(z_score, 2) if z_score else None,
            is_anomaly=is_anomaly,
            contribution=round(contribution, 2),
            severity=severity
        )
    
    def compute_risk_score(
        self, 
        metrics: Dict[str, Dict[str, Optional[float]]]
    ) -> RiskAnalysisResult:
        """
        Compute overall risk score from metrics.
        
        Args:
            metrics: Dict with metric names as keys, each containing
                    'current' and 'baseline' values
                    
        Returns:
            RiskAnalysisResult with score, level, and detailed analysis
        """
        analyzed_metrics = []
        total_contribution = 0.0
        anomaly_count = 0
        
        for metric_name, values in metrics.items():
            weight = self.METRIC_WEIGHTS.get(metric_name, 0.1)
            
            analysis = self.analyze_metric(
                name=metric_name,
                current=values.get("current"),
                baseline=values.get("baseline"),
                weight=weight
            )
            
            analyzed_metrics.append(analysis)
            total_contribution += analysis.contribution
            
            if analysis.is_anomaly:
                anomaly_count += 1
        
        # Cap risk score at 100
        risk_score = min(100, total_contribution)
        
        # Determine risk level
        if risk_score >= 75:
            risk_level = "critical"
        elif risk_score >= 50:
            risk_level = "high"
        elif risk_score >= 25:
            risk_level = "medium"
        else:
            risk_level = "low"
        
        # Generate summary
        summary = self._generate_summary(risk_score, risk_level, analyzed_metrics, anomaly_count)
        
        return RiskAnalysisResult(
            risk_score=round(risk_score, 1),
            risk_level=risk_level,
            metrics=analyzed_metrics,
            summary=summary
        )
    
    def _generate_summary(
        self, 
        score: float, 
        level: str, 
        metrics: List[MetricAnalysis],
        anomaly_count: int
    ) -> str:
        """Generate human-readable summary of the risk analysis."""
        
        if anomaly_count == 0:
            return f"All metrics within normal range. Risk score: {score:.1f}"
        
        # Find the most critical metrics
        critical = [m for m in metrics if m.severity == "critical"]
        warnings = [m for m in metrics if m.severity == "warning"]
        
        parts = [f"Risk Level: {level.upper()} (Score: {score:.1f})"]
        
        if critical:
            critical_names = ", ".join([m.name for m in critical])
            parts.append(f"Critical: {critical_names}")
        
        if warnings:
            warning_names = ", ".join([m.name for m in warnings])
            parts.append(f"Warning: {warning_names}")
        
        # Add specific insights
        for m in metrics:
            if m.is_anomaly and m.z_score:
                direction = "above" if m.z_score > 0 else "below"
                parts.append(
                    f"{m.name}: {abs(m.z_score):.1f}σ {direction} baseline "
                    f"(current: {m.current_value:.2f}, baseline: {m.baseline_value:.2f})"
                )
        
        return " | ".join(parts)
    
    def should_alert(self, result: RiskAnalysisResult) -> bool:
        """
        Determine if the risk score should trigger an alert.
        
        Args:
            result: Risk analysis result
            
        Returns:
            True if alert should be triggered
        """
        return result.risk_score >= self.threshold


# Convenience function
def compute_risk_score(
    metrics: Dict[str, Dict[str, Optional[float]]],
    threshold: float = 50.0
) -> RiskAnalysisResult:
    """
    Compute risk score from metrics.
    
    Args:
        metrics: Dict with 'error_rate', 'latency_p95', 'total_requests',
                each containing 'current' and 'baseline' values
        threshold: Alert threshold (default 50)
        
    Returns:
        RiskAnalysisResult
    """
    calculator = RiskScoreCalculator(threshold=threshold)
    return calculator.compute_risk_score(metrics)
