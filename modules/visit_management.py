from datetime import datetime


def visit_duration_minutes(started_at: str, ended_at: str) -> float | None:
    try:
        start = datetime.fromisoformat(str(started_at))
        end = datetime.fromisoformat(str(ended_at))
    except (TypeError, ValueError):
        return None
    minutes = (end - start).total_seconds() / 60
    return round(minutes, 2) if minutes >= 0 else None
