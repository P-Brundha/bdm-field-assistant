import sqlite3
from pathlib import Path
import pandas as pd


DEFAULT_DB = Path(__file__).resolve().parents[1] / "bdm_field_assistant.db"


def connect(db_path=DEFAULT_DB) -> sqlite3.Connection:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


SCHEMA = """
CREATE TABLE IF NOT EXISTS bdms (
    bdm_code TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    territory TEXT,
    phone TEXT,
    joined TEXT
);

CREATE TABLE IF NOT EXISTS outlets (
    outlet_code TEXT PRIMARY KEY,
    outlet_name TEXT,
    type TEXT,
    town TEXT,
    owner_name TEXT,
    phone TEXT,
    latitude REAL,
    longitude REAL,
    status TEXT
);

CREATE TABLE IF NOT EXISTS billing_monthly (
    outlet_code TEXT NOT NULL REFERENCES outlets(outlet_code),
    month TEXT NOT NULL,
    units INTEGER,
    value INTEGER,
    PRIMARY KEY (outlet_code, month)
);

CREATE TABLE IF NOT EXISTS historical_visits (
    visit_id TEXT PRIMARY KEY,
    bdm_code TEXT REFERENCES bdms(bdm_code),
    outlet_code TEXT REFERENCES outlets(outlet_code),
    visit_date TEXT,
    check_in TEXT,
    duration_mins REAL,
    purpose TEXT,
    remarks TEXT
);

CREATE TABLE IF NOT EXISTS beat_plans (
    plan_id INTEGER PRIMARY KEY AUTOINCREMENT,
    bdm_code TEXT NOT NULL REFERENCES bdms(bdm_code),
    plan_start TEXT NOT NULL,
    plan_end TEXT NOT NULL,
    plan_name TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS beat_plan_outlets (
    plan_id INTEGER NOT NULL REFERENCES beat_plans(plan_id) ON DELETE CASCADE,
    outlet_code TEXT NOT NULL REFERENCES outlets(outlet_code),
    planned_date TEXT NOT NULL,
    visit_order INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'Planned',
    PRIMARY KEY (plan_id, outlet_code, planned_date)
);

CREATE TABLE IF NOT EXISTS visit_sessions (
    visit_id INTEGER PRIMARY KEY AUTOINCREMENT,
    bdm_code TEXT NOT NULL REFERENCES bdms(bdm_code),
    outlet_code TEXT NOT NULL REFERENCES outlets(outlet_code),
    started_at TEXT NOT NULL,
    ended_at TEXT,
    duration_mins REAL,
    start_latitude REAL,
    start_longitude REAL,
    end_latitude REAL,
    end_longitude REAL,
    verification_status TEXT,
    verification_distance_m REAL,
    challenges TEXT,
    stock_issues TEXT,
    payment_discussion TEXT,
    order_interest TEXT,
    agreed_action TEXT,
    follow_up_date TEXT,
    additional_notes TEXT,
    status TEXT NOT NULL DEFAULT 'Active',
    UNIQUE(bdm_code, outlet_code, started_at)
);

CREATE TABLE IF NOT EXISTS visit_checklist_responses (
    response_id INTEGER PRIMARY KEY AUTOINCREMENT,
    visit_id INTEGER NOT NULL REFERENCES visit_sessions(visit_id) ON DELETE CASCADE,
    question_key TEXT NOT NULL,
    response TEXT NOT NULL,
    UNIQUE(visit_id, question_key)
);

CREATE TABLE IF NOT EXISTS followup_actions (
    followup_id INTEGER PRIMARY KEY AUTOINCREMENT,
    visit_id INTEGER REFERENCES visit_sessions(visit_id),
    bdm_code TEXT NOT NULL REFERENCES bdms(bdm_code),
    outlet_code TEXT NOT NULL REFERENCES outlets(outlet_code),
    action_description TEXT NOT NULL,
    due_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Pending',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


def init_db(db_path=DEFAULT_DB) -> sqlite3.Connection:
    conn = connect(db_path)
    conn.executescript(SCHEMA)
    visit_columns = {row["name"] for row in conn.execute("PRAGMA table_info(visit_sessions)")}
    if "duration_mins" not in visit_columns:
        conn.execute("ALTER TABLE visit_sessions ADD COLUMN duration_mins REAL")
    conn.commit()
    return conn


def seed_source_data(conn: sqlite3.Connection, data_dir: str | Path):
    """Load source-master records for foreign keys; raw CSVs remain authoritative."""
    data_dir = Path(data_dir)
    bdms = pd.read_csv(data_dir / "bdms.csv")
    outlets = pd.read_csv(data_dir / "outlets.csv")
    billing = pd.read_csv(data_dir / "billing-monthly.csv")
    visits = pd.read_csv(data_dir / "visit-log.csv")

    conn.executemany(
        "INSERT OR IGNORE INTO bdms (bdm_code,name,territory,phone,joined) VALUES (?,?,?,?,?)",
        [(r["BDM Code"], r["Name"], r["Territory"], r["Phone"], r["Joined"]) for _, r in bdms.iterrows()],
    )
    conn.executemany(
        "INSERT OR IGNORE INTO outlets (outlet_code,outlet_name,type,town,owner_name,phone,latitude,longitude,status) VALUES (?,?,?,?,?,?,?,?,?)",
        [(r["Outlet Code"], r["Outlet Name"], r["Type"], r["Town"], r["Owner Name"], r["Phone"], r["Latitude"], r["Longitude"], r["Status"]) for _, r in outlets.iterrows()],
    )
    conn.executemany(
        "INSERT OR IGNORE INTO billing_monthly (outlet_code,month,units,value) VALUES (?,?,?,?)",
        [(r["Outlet Code"], r["Month"], r["Units"], r["Value"]) for _, r in billing.iterrows()],
    )
    conn.executemany(
        "INSERT OR IGNORE INTO historical_visits (visit_id,bdm_code,outlet_code,visit_date,check_in,duration_mins,purpose,remarks) VALUES (?,?,?,?,?,?,?,?)",
        [(r["Visit ID"], r["BDM Code"], r["Outlet Code"], r["Visit Date"], r["Check In"], r["Duration (mins)"], r["Purpose"], r["Remarks"]) for _, r in visits.iterrows()],
    )
    conn.commit()
