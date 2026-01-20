# backend/app/risk/engine.py

def compute_risk_score(error_rate: int, latency: int, logs: list) -> float:
    """
    Computes a simple risk score between 0.0 and 1.0
    based on metrics and logs.

    This is intentionally simple and explainable.
    """

    score = 0.0

    # Error rate impact
    if error_rate > 5:
        score += 0.4

    # Latency impact
    if latency > 1000:
        score += 0.3

    # Logs impact
    if len(logs) > 0:
        score += 0.3

    # Cap score at 1.0
    return min(score, 1.0)
