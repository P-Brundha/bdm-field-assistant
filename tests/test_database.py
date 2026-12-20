import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from database.db_manager import init_db, seed_source_data


def test_database_initializes(tmp_path):
    db = tmp_path / "test.db"
    conn = init_db(db)
    tables = {
        row["name"]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        )
    }
    assert {
        "visit_sessions",
        "visit_checklist_responses",
        "beat_plans",
        "beat_plan_outlets",
        "followup_actions",
    }.issubset(tables)
    conn.close()


def test_source_seed(tmp_path):
    db = tmp_path / "test.db"
    conn = init_db(db)
    seed_source_data(conn, ROOT / "data")
    assert conn.execute("SELECT COUNT(*) FROM bdms").fetchone()[0] == 12
    assert conn.execute("SELECT COUNT(*) FROM outlets").fetchone()[0] == 820
    conn.close()


def test_visit_completion_persists(tmp_path):
    db = tmp_path / "test.db"
    conn = init_db(db)
    seed_source_data(conn, ROOT / "data")
    outlet_code = "OA0001"
    bdm_code = "BDM001"
    cur = conn.execute(
        "INSERT INTO visit_sessions (bdm_code,outlet_code,started_at,status) "
        "VALUES (?, ?, datetime('now','localtime'), 'Active')",
        (bdm_code, outlet_code),
    )
    visit_id = cur.lastrowid
    conn.execute(
        "UPDATE visit_sessions SET ended_at=datetime('now','localtime'), "
        "status='Completed', agreed_action=?, follow_up_date=? WHERE visit_id=?",
        ("Arrange owner follow-up", "2026-12-30", visit_id),
    )
    conn.execute(
        "INSERT INTO visit_checklist_responses (visit_id,question_key,response) "
        "VALUES (?, ?, ?)",
        (visit_id, "q1", "Yes"),
    )
    conn.execute(
        "INSERT INTO followup_actions "
        "(visit_id,bdm_code,outlet_code,action_description,due_date,status) "
        "VALUES (?, ?, ?, ?, ?, 'Pending')",
        (visit_id, bdm_code, outlet_code, "Arrange owner follow-up", "2026-12-30"),
    )
    conn.commit()

    assert conn.execute("SELECT status FROM visit_sessions WHERE visit_id=?", (visit_id,)).fetchone()[0] == "Completed"
    assert conn.execute("SELECT COUNT(*) FROM visit_checklist_responses WHERE visit_id=?", (visit_id,)).fetchone()[0] == 1
    assert conn.execute("SELECT COUNT(*) FROM followup_actions WHERE visit_id=?", (visit_id,)).fetchone()[0] == 1
    conn.close()
