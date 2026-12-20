import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules.outlet_prioritization import prioritize_outlets
from modules.visit_verification import haversine_m


def test_prioritization_returns_categories():
    outlets = pd.DataFrame({"Outlet Code": ["O1", "O2"]})
    billing = pd.DataFrame({
        "Outlet Code": ["O1", "O1", "O1", "O2", "O2"],
        "Month": pd.to_datetime(["2026-05", "2026-06", "2026-07", "2026-05", "2026-06"]),
        "Units": [1, 1, 1, 1, 1],
        "Value": [100, 50, 0, 100, 90],
    })
    result = prioritize_outlets(outlets, billing)
    assert set(result["priority"]) <= {"HIGH", "MEDIUM", "LOW"}
    assert result.loc[result["Outlet Code"] == "O1", "priority"].iloc[0] == "HIGH"


def test_haversine_same_point():
    assert haversine_m(13.0, 80.0, 13.0, 80.0) == 0
