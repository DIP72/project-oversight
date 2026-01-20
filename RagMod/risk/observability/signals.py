# backend/app/observability/signals.py

def get_error_rate(failure=False):
    if failure:
        return 10
    return 1


def get_latency(failure=False):
    if failure:
        return 1500
    return 100


def get_recent_errors(failure=False):
    if failure:
        return ["DB timeout", "Connection refused"]
    return []
