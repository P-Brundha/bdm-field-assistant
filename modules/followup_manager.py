from datetime import date


def followup_status(due_date: str, status: str, today: date | None = None) -> str:
    today = today or date.today()
    if status == "Completed":
        return "Completed"
    try:
        due = date.fromisoformat(str(due_date))
    except (TypeError, ValueError):
        return "Pending"
    return "Overdue" if due < today else "Pending"
