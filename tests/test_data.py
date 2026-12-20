import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules.data_loader import load_all
from modules.data_cleaning import clean_all
from modules.data_validation import relationship_report


def test_load_and_clean():
    raw = load_all(ROOT / "data")
    cleaned = clean_all(raw)
    assert len(raw["outlets"]) == 820
    assert len(raw["billing"]) > 0
    assert len(raw["visits"]) == 5904
    assert not cleaned["billing"]["Month"].isna().any()
    assert cleaned["outlets"]["Town_clean"].notna().all()


def test_relationships():
    raw = load_all(ROOT / "data")
    report = relationship_report(raw)
    assert report["billing_unknown_outlets"] == []
    assert report["visit_unknown_outlets"] == []
    assert report["visit_unknown_bdms"] == []
