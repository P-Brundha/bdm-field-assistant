import sys
from pathlib import Path
from datetime import date

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules.checklist_manager import checklist_for_outlet_type
from modules.followup_manager import followup_status
from modules.visit_verification import verification_status


def test_type_checklists_have_at_most_five():
    for outlet_type in ["Premium Reseller", "Mobile Specialist", "General Trade", "Multi-Yard"]:
        assert len(checklist_for_outlet_type(outlet_type)) <= 5


def test_followup_statuses():
    today = date(2026, 12, 20)
    assert followup_status("2026-12-19", "Pending", today) == "Overdue"
    assert followup_status("2026-12-21", "Pending", today) == "Pending"
    assert followup_status("2026-12-19", "Completed", today) == "Completed"


def test_verification_statuses():
    assert verification_status(None, None, 13, 80)[0] == "Location Unavailable"
    assert verification_status(13, 80, None, None)[0] == "Coordinates Missing"
