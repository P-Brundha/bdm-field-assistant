import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules.visit_verification import verification_status


def test_missing_location():
    status, distance = verification_status(None, None, 13.0, 80.0)
    assert status == "Location Unavailable"
    assert distance is None


def test_missing_outlet_coordinates():
    status, distance = verification_status(13.0, 80.0, None, None)
    assert status == "Coordinates Missing"
    assert distance is None


def test_same_point_verified():
    status, distance = verification_status(13.0, 80.0, 13.0, 80.0)
    assert status == "Location Verified"
    assert distance == 0
