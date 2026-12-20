<<<<<<< HEAD
# BDM Field Assistant

A local Streamlit application for outlet review, beat planning, structured visits, follow-ups, prioritization and management reporting using the supplied CSV datasets.

## Business problem

The application supports BDM daily decisions and records structured application visits. It does not claim that a location check proves a conversation occurred or that outlet assignments exist in the source data.

## Run

Requirements: Python 3.11+ on Windows.

```powershell
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

## Data

Source files are in `data/`. The original files are also retained at project root for this workspace. Missing values and raw values are preserved. Cleaned values are exposed in columns ending `_clean` or in pandas-cleaned DataFrames.

## Data observations

- 820 outlets, 2,142 billing records, 5,904 visits and 12 BDMs.
- No outlet or billing relationship failures were found: billing and visit outlet codes all exist in outlets.
- No visit BDM codes are unknown.
- No duplicate primary keys or duplicate outlet-month billing keys were found.
- Outlets have 9 missing names, 57 missing phones, 108 missing coordinates, 77 missing statuses and 108 missing credit days.
- BDM master has 1 missing phone; outlets have no BDM assignment column.
- Town names and statuses contain case/alias variants. Historical visits contain mixed date formats.
- Missing historical durations (811), purposes (534), remarks (2,262) and 14 check-in values are not inferred.

## Assignment and territory assumptions

The outlets master has no direct BDM code and the prompt prohibits inferring assignment from town alone. The BDM dashboard therefore labels historical outlet counts as “historically observed” and does not present them as assigned territory. Territory is displayed from BDM master only.

## Prioritization

The configurable rule engine starts with: latest/zero/missing billing month +45, declining billing +35, and at least three positive billing months +15. HIGH is score >=50, MEDIUM >=25 and LOW below 25. Missing evidence is explained rather than treated as confirmed zero billing.

## Visit verification

Haversine distance compares optional captured coordinates with registered outlet coordinates. Statuses are Verified, Outside Radius, Unavailable or Coordinates Missing. A radius of 250 m is configurable in code. Location does not prove a conversation or prevent spoofing.

## Tests

```powershell
python -m pytest tests -q
```

## Current scope

The implementation includes source review, cleaned data, SQLite initialization/seeding, BDM overview, outlet directory/profile, prioritization, beat plan persistence and controls, visit start/end persistence, outlet-type checklists, browser geolocation capture (subject to browser permission), follow-ups with overdue status, filtered/exportable visit history and filtered management overview.

## Limitations and future work

The source data does not provide a reliable outlet-to-BDM assignment or enough context for a production route optimization. Browser geolocation depends on user permission and secure/browser-supported context, and should be treated only as proximity evidence. Production authentication, route optimization and a multi-user authorization model remain out of scope.

## Completion status

This repository is a working local MVP/prototype. Feasible local features are implemented, and unsupported source-data or infrastructure requirements are disclosed rather than inferred.

### Implemented

- Source CSV loading and cleaning
- Outlet, billing and visit relationship checks
- SQLite initialization and source-data seeding
- BDM dashboard and management overview
- Outlet directory, profile and explainable prioritization
- Beat-plan persistence, plan items, removal and reordering
- Structured visits, outlet-type checklists and follow-ups
- Optional browser geolocation capture and Haversine verification
- Visit-history filters and CSV export
- Management filters and data-quality export
- Automated unit and database workflow tests

### Explicit blockers and assumptions

- The outlet master has no BDM assignment field. “Reliably assigned outlets” is therefore zero/unknown in the application rather than inferred from town or territory.
- Historical visits are not presented as GPS-verified.
- Missing billing records are not silently converted to confirmed zero billing.
- Browser geolocation can be unavailable or denied and cannot prove a genuine conversation.
- Route “nearby” calculations are proximity aids, not optimized routing.
- Production login, authorization, GPS anti-spoofing and optimized routing require additional product/security infrastructure not supported by this dataset.

## Data dictionary

- `outlets.csv`: outlet master, outlet type/town/status and optional coordinates.
- `billing-monthly.csv`: outlet-month units and value.
- `visit-log.csv`: historical BDM/outlet visit records and optional notes/duration.
- `bdms.csv`: BDM master and territory label.
- SQLite: application-owned plans, visits, checklist responses and follow-ups.
=======
# bdm-field-assistant
A BDM-first field management platform for retail outlet prioritization, billing analytics, beat planning, visit tracking, GPS-based location verification, and business performance monitoring using Python, Streamlit, Pandas, Plotly, and SQLite.
>>>>>>> d9e42bc1396b593eb4d8b20e7039f5b694510bef
## Live Demo

Try the application here:

https://bdm-field-assistant-c5appppozxecjpgasnhzm7qg.streamlit.app/

## Run Locally

git clone https://github.com/P-Brundha/bdm-field-assistant.git

cd bdm-field-assistant

pip install -r requirements.txt

streamlit run app.py