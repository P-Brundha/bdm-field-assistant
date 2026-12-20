import sys
from pathlib import Path
from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st
import streamlit.components.v1 as components

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from modules.data_loader import load_all
from modules.data_cleaning import clean_all
from modules.outlet_prioritization import prioritize_outlets
from modules.visit_verification import verification_status
from modules.checklist_manager import checklist_for_outlet_type
from modules.followup_manager import followup_status
from modules.reporting import filter_application_visits
from modules.data_quality import quality_report
from modules.visit_management import visit_duration_minutes
from database.db_manager import DEFAULT_DB, init_db, seed_source_data


st.set_page_config(page_title="BDM Field Assistant", page_icon="📍", layout="wide")

CSS_PATH = ROOT / "assets" / "styles.css"
if CSS_PATH.exists():
    st.markdown(f"<style>{CSS_PATH.read_text()}</style>", unsafe_allow_html=True)


@st.cache_data
def source_data():
    raw = load_all(ROOT / "data")
    return raw, clean_all(raw)


def kpi(label, value, caption="", tone="blue"):
    st.markdown(
        f'<div class="kpi-card kpi-{tone}"><div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{value}</div><div class="kpi-caption">{caption}</div></div>',
        unsafe_allow_html=True,
    )


def page_header(title, subtitle):
    st.markdown(f'<div class="page-heading"><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)


def outlet_name_code(code, outlets):
    row = outlets.loc[outlets["Outlet Code"].eq(code)]
    name = row.iloc[0]["Outlet Name"] if not row.empty and pd.notna(row.iloc[0]["Outlet Name"]) else "Name unavailable"
    return f"{name} ({code})"


def billing_context(code, billing):
    rows = billing[billing["Outlet Code"].eq(code)].dropna(subset=["Month"]).sort_values("Month")
    if rows.empty:
        return None, None, "No records", "No billing records"
    latest = rows.iloc[-1]
    previous = rows.iloc[-2] if len(rows) > 1 else None
    latest_value = float(latest["Value"])
    previous_value = float(previous["Value"]) if previous is not None else None
    if previous is None:
        trend = "Baseline"
    elif previous_value == 0:
        trend = "N/A (0 previous)" if latest_value != 0 else "No change"
    elif latest_value > previous_value:
        trend = "Up"
    elif latest_value < previous_value:
        trend = "Down"
    else:
        trend = "Stable"
    return latest_value, previous_value, trend, latest["Month"].strftime("%b %Y")


raw, data = source_data()
outlets = data["outlets"]
billing = data["billing"]
visits = data["visits"]
bdms = data["bdms"]

conn = init_db(DEFAULT_DB)
if conn.execute("SELECT COUNT(*) FROM outlets").fetchone()[0] == 0:
    seed_source_data(conn, ROOT / "data")

with st.sidebar:
    st.markdown('<div class="brand-mark">BDM</div><div class="brand-name">Field Assistant</div>', unsafe_allow_html=True)
    st.markdown('<div class="nav-label">WORKSPACE</div>', unsafe_allow_html=True)
    view = st.radio(
        "Navigation",
        ["BDM Dashboard", "Outlet Directory", "Outlet Profile", "Outlet Prioritization",
         "Beat Planner", "Visit Execution", "Visit History", "Follow-up Actions", "Management Dashboard"],
        label_visibility="collapsed",
    )
    st.markdown('<div class="nav-label">CONTEXT</div>', unsafe_allow_html=True)
    bdm_code = st.selectbox(
        "BDM",
        bdms["BDM Code"].tolist(),
        format_func=lambda c: f"{c} · {bdms.loc[bdms['BDM Code'].eq(c), 'Name'].iloc[0]}",
    )
    bdm = bdms[bdms["BDM Code"].eq(bdm_code)].iloc[0]
    st.markdown(f'<div class="context-card"><strong>{bdm["Name"]}</strong><span>{bdm["Territory"]} territory</span></div>', unsafe_allow_html=True)


def observed_outlet_codes(code):
    return set(visits.loc[visits["BDM Code"].eq(code), "Outlet Code"].dropna())


priority = prioritize_outlets(outlets, billing)
priority_lookup = priority.set_index("Outlet Code")

if view == "BDM Dashboard":
    page_header("Good day", f"{bdm['Name']} · {bdm['Territory']} territory")
    codes = observed_outlet_codes(bdm_code)
    latest_month = billing["Month"].dropna().max()
    latest_positive = set(billing[(billing["Month"].eq(latest_month)) & (billing["Value"].gt(0))]["Outlet Code"])
    observed_priority = priority[priority["Outlet Code"].isin(codes)]
    attention_codes = set(observed_priority.loc[observed_priority["priority"].isin(["HIGH", "MEDIUM"]), "Outlet Code"])
    new_visits = conn.execute("SELECT COUNT(*) FROM visit_sessions WHERE bdm_code=?", (bdm_code,)).fetchone()[0]
    pending = conn.execute("SELECT COUNT(*) FROM followup_actions WHERE bdm_code=? AND status!='Completed'", (bdm_code,)).fetchone()[0]
    today_plans = pd.read_sql_query(
        "SELECT COUNT(*) AS n FROM beat_plan_outlets po JOIN beat_plans p ON p.plan_id=po.plan_id "
        "WHERE p.bdm_code=? AND po.planned_date=?",
        conn, params=(bdm_code, str(date.today())),
    ).iloc[0]["n"]

    k1, k2, k3, k4, k5, k6 = st.columns(6)
    with k1:
        kpi("Reliably assigned", "0", "No source assignment field", "amber")
    with k2:
        kpi("Active billing outlets", len(codes & latest_positive), "Among historically observed", "green")
    with k3:
        kpi("Require attention", len(attention_codes), "Observed outlets", "red")
    with k4:
        kpi("Historical visits", int(visits["BDM Code"].eq(bdm_code).sum()), "CSV records", "blue")
    with k5:
        kpi("New app visits", new_visits, "Not GPS-assumed", "purple")
    with k6:
        kpi("Pending follow-ups", pending, f"{today_plans} planned today", "amber")

    st.markdown('<div class="section-spacer"></div>', unsafe_allow_html=True)
    st.markdown('<div class="section-title">Performance overview</div>', unsafe_allow_html=True)
    monthly = billing[billing["Outlet Code"].isin(codes)].groupby("Month", as_index=False)["Value"].sum()
    visit_activity = visits[visits["BDM Code"].eq(bdm_code)].copy()
    visit_activity["Visit Date"] = pd.to_datetime(visit_activity["Visit Date"], errors="coerce")
    visit_activity = visit_activity.dropna(subset=["Visit Date"]).groupby("Visit Date").size().rename("Visits").reset_index()
    priority_counts = observed_priority["priority"].value_counts().rename_axis("Priority").reset_index(name="Outlets")

    c1, c2, c3 = st.columns([1.25, 1, 0.75])
    with c1:
        st.markdown('<div class="chart-card"><div class="chart-title">Monthly billing trend</div></div>', unsafe_allow_html=True)
        if monthly.empty:
            st.info("No billing records for historically observed outlets.")
        else:
            fig = px.area(monthly, x="Month", y="Value", labels={"Value": "Billing value", "Month": "Month"})
            fig.update_traces(line_color="#2563eb", fillcolor="rgba(37,99,235,.12)")
            fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=270)
            st.plotly_chart(fig, use_container_width=True)
    with c2:
        st.markdown('<div class="chart-card"><div class="chart-title">Historical visit activity</div></div>', unsafe_allow_html=True)
        if visit_activity.empty:
            st.info("No dated historical visits.")
        else:
            fig = px.bar(visit_activity, x="Visit Date", y="Visits", color_discrete_sequence=["#10b981"])
            fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=270)
            st.plotly_chart(fig, use_container_width=True)
    with c3:
        st.markdown('<div class="chart-card"><div class="chart-title">Outlet priority</div></div>', unsafe_allow_html=True)
        if priority_counts.empty:
            st.info("No historically observed outlets.")
        else:
            fig = px.pie(priority_counts, names="Priority", values="Outlets", hole=.58,
                         color="Priority", color_discrete_map={"HIGH": "#ef4444", "MEDIUM": "#f59e0b", "LOW": "#10b981"})
            fig.update_layout(margin=dict(l=5, r=5, t=5, b=5), height=270, showlegend=True)
            st.plotly_chart(fig, use_container_width=True)

    st.markdown('<div class="section-title">Today and follow-up</div>', unsafe_allow_html=True)
    left, right = st.columns([1.15, 0.85])
    with left:
        st.markdown('<div class="subheading">Today’s planned visits</div>', unsafe_allow_html=True)
        today = pd.read_sql_query(
            "SELECT po.outlet_code, po.status, po.visit_order FROM beat_plan_outlets po "
            "JOIN beat_plans p ON p.plan_id=po.plan_id WHERE p.bdm_code=? AND po.planned_date=? ORDER BY po.visit_order",
            conn, params=(bdm_code, str(date.today())),
        )
        if today.empty:
            st.info("No visits planned for today.")
        else:
            today["Outlet"] = today["outlet_code"].map(lambda c: outlet_name_code(c, outlets))
            st.dataframe(today[["Outlet", "status", "visit_order"]].rename(columns={"status": "Status", "visit_order": "Order"}), use_container_width=True, hide_index=True)
    with right:
        st.markdown('<div class="subheading">Upcoming follow-ups</div>', unsafe_allow_html=True)
        follows = pd.read_sql_query(
            "SELECT outlet_code, action_description, due_date, status FROM followup_actions "
            "WHERE bdm_code=? AND status!='Completed' ORDER BY due_date LIMIT 8",
            conn, params=(bdm_code,),
        )
        if follows.empty:
            st.info("No open follow-ups.")
        else:
            follows["Outlet"] = follows["outlet_code"].map(lambda c: outlet_name_code(c, outlets))
            st.dataframe(follows[["Outlet", "action_description", "due_date", "status"]].rename(columns={"action_description": "Action", "due_date": "Due", "status": "Status"}), use_container_width=True, hide_index=True)

    st.markdown('<div class="subheading">High-priority historically observed outlets</div>', unsafe_allow_html=True)
    high = observed_priority[observed_priority["priority"].eq("HIGH")].merge(
        outlets[["Outlet Code", "Outlet Name", "Town_clean", "Type"]], on="Outlet Code", how="left"
    )
    if high.empty:
        st.info("No high-priority outlets among this BDM’s historical observations.")
    else:
        high["Outlet"] = high.apply(lambda r: f"{r['Outlet Name'] if pd.notna(r['Outlet Name']) else 'Name unavailable'} ({r['Outlet Code']})", axis=1)
        st.dataframe(high[["Outlet", "Town_clean", "Type", "score", "explanation"]].rename(columns={"Town_clean": "Town", "score": "Score", "explanation": "Reason"}), use_container_width=True, hide_index=True)

elif view == "Outlet Directory":
    page_header("Outlet Directory", "Search, filter and compare source outlet records")
    search = st.text_input("Search outlet name or code")
    f1, f2, f3 = st.columns(3)
    with f1:
        town = st.selectbox("Town", ["All"] + sorted(outlets["Town_clean"].dropna().astype(str).unique()))
    with f2:
        outlet_type = st.selectbox("Outlet type", ["All"] + sorted(outlets["Type"].dropna().unique()))
    with f3:
        priority_filter = st.multiselect("Priority", ["HIGH", "MEDIUM", "LOW"], default=["HIGH", "MEDIUM", "LOW"])

    table = outlets.copy()
    if search:
        table = table[
            table["Outlet Name"].fillna("").str.contains(search, case=False, regex=False)
            | table["Outlet Code"].str.contains(search, case=False, regex=False)
        ]
    if town != "All":
        table = table[table["Town_clean"].eq(town)]
    if outlet_type != "All":
        table = table[table["Type"].eq(outlet_type)]

    rows = []
    last_visits = visits.dropna(subset=["Visit Date"]).sort_values("Visit Date").groupby("Outlet Code").tail(1).set_index("Outlet Code")
    for _, outlet in table.iterrows():
        code = outlet["Outlet Code"]
        latest, previous, trend, month = billing_context(code, billing)
        pri = priority_lookup.loc[code] if code in priority_lookup.index else None
        last = last_visits.loc[code, "Visit Date"] if code in last_visits.index else pd.NaT
        rows.append({
            "Outlet": f"{outlet['Outlet Name'] if pd.notna(outlet['Outlet Name']) else 'Name unavailable'} ({code})",
            "Town": outlet["Town_clean"],
            "Outlet type": outlet["Type"],
            "Latest billing": latest,
            "Previous billing": previous,
            "Trend": trend,
            "Latest billing month": month,
            "Last recorded visit": last.strftime("%d %b %Y") if pd.notna(last) else "None",
            "Priority": pri["priority"] if pri is not None else "—",
            "Reason": pri["explanation"] if pri is not None else "No priority result",
        })
    table_out = pd.DataFrame(rows)
    if not table_out.empty:
        table_out = table_out[table_out["Priority"].isin(priority_filter)].sort_values(["Priority", "Outlet"], ascending=[True, True])
    st.caption(f"{len(table_out)} outlets")
    st.dataframe(table_out, use_container_width=True, hide_index=True)

elif view == "Outlet Profile":
    page_header("Outlet Profile", "Outlet master, billing and historical visit context")
    code = st.selectbox("Outlet", outlets["Outlet Code"].tolist(), format_func=lambda c: outlet_name_code(c, outlets))
    outlet = outlets[outlets["Outlet Code"].eq(code)].iloc[0]
    st.markdown(f'<div class="profile-title">{outlet["Outlet Name"] if pd.notna(outlet["Outlet Name"]) else "Name unavailable"} <span>{code}</span></div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    c1.write(f"**Type:** {outlet['Type']}  \n**Town:** {outlet['Town']}")
    c2.write(f"**Owner:** {outlet['Owner Name']}  \n**Phone:** {outlet['Phone'] if pd.notna(outlet['Phone']) else 'Unavailable'}")
    c3.write(f"**Status:** {outlet['Status_clean'] if pd.notna(outlet['Status_clean']) else 'Unavailable'}  \n**Coordinates:** {'Available' if pd.notna(outlet['Latitude']) and pd.notna(outlet['Longitude']) else 'Unavailable'}")
    rows = billing[billing["Outlet Code"].eq(code)].sort_values("Month")
    if rows.empty:
        st.warning("No billing records for this outlet.")
    else:
        fig = px.line(rows, x="Month", y="Value", markers=True, labels={"Value": "Billing value", "Month": "Month"})
        fig.update_traces(line_color="#2563eb")
        fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=320)
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(rows[["Month", "Units", "Value"]], use_container_width=True, hide_index=True)
    st.markdown('<div class="subheading">Historical visits</div>', unsafe_allow_html=True)
    hist = visits[visits["Outlet Code"].eq(code)][["Visit Date", "BDM Code", "Check In", "Duration (mins)", "Purpose", "Remarks"]]
    st.dataframe(hist, use_container_width=True, hide_index=True)

elif view == "Outlet Prioritization":
    page_header("Outlet Prioritization", "Explainable business-rule results from source evidence")
    priority_filter = st.multiselect("Priority", ["HIGH", "MEDIUM", "LOW"], default=["HIGH", "MEDIUM", "LOW"])
    table = priority.merge(outlets[["Outlet Code", "Outlet Name", "Type", "Town_clean"]], on="Outlet Code", how="left")
    table["Outlet"] = table.apply(lambda r: f"{r['Outlet Name'] if pd.notna(r['Outlet Name']) else 'Name unavailable'} ({r['Outlet Code']})", axis=1)
    table = table[table["priority"].isin(priority_filter)].sort_values(["score", "Outlet"], ascending=[False, True])
    st.dataframe(table[["Outlet", "Town_clean", "Type", "priority", "score", "explanation"]].rename(columns={"Town_clean": "Town", "priority": "Priority", "score": "Score", "explanation": "Reason"}), use_container_width=True, hide_index=True)
    st.caption("Rules: HIGH score >=50, MEDIUM >=25, LOW below 25. Stop/zero/latest missing =45; decline=35; 3+ positive months=15.")

elif view == "Beat Planner":
    page_header("Weekly Beat Planner", "Persist weekly plans and daily outlet visits")
    plan_name = st.text_input("Plan name", "Weekly beat")
    c1, c2 = st.columns(2)
    start = c1.date_input("Week start", date.today())
    end = c2.date_input("Week end", date.today())
    if st.button("Create plan", type="primary"):
        cur = conn.execute("INSERT INTO beat_plans (bdm_code,plan_start,plan_end,plan_name) VALUES (?,?,?,?)", (bdm_code, str(start), str(end), plan_name))
        conn.commit()
        st.session_state["plan_id"] = cur.lastrowid
        st.success("Plan created.")
    plan_id = st.session_state.get("plan_id")
    if plan_id:
        outlet_code = st.selectbox("Add outlet", outlets["Outlet Code"].tolist(), format_func=lambda c: outlet_name_code(c, outlets))
        planned_date = st.date_input("Planned date", date.today(), key="planned_date")
        if st.button("Add outlet to plan"):
            conn.execute("INSERT OR REPLACE INTO beat_plan_outlets (plan_id,outlet_code,planned_date,visit_order) VALUES (?,?,?,?)", (plan_id, outlet_code, str(planned_date), 0))
            conn.commit()
            st.success("Outlet added.")
        plan_items = pd.read_sql_query(
            "SELECT outlet_code, planned_date, visit_order, status FROM beat_plan_outlets "
            "WHERE plan_id=? ORDER BY planned_date, visit_order, outlet_code",
            conn, params=(plan_id,),
        )
        if not plan_items.empty:
            st.markdown('<div class="subheading">Plan outlets</div>', unsafe_allow_html=True)
            st.dataframe(plan_items, use_container_width=True, hide_index=True)
            remove_code = st.selectbox(
                "Remove planned outlet",
                plan_items["outlet_code"].tolist(),
                format_func=lambda c: outlet_name_code(c, outlets),
                key="remove_plan_outlet",
            )
            if st.button("Remove outlet"):
                conn.execute("DELETE FROM beat_plan_outlets WHERE plan_id=? AND outlet_code=?", (plan_id, remove_code))
                conn.commit()
                st.success("Outlet removed.")
            reorder_code = st.selectbox(
                "Outlet to reorder",
                plan_items["outlet_code"].tolist(),
                format_func=lambda c: outlet_name_code(c, outlets),
                key="reorder_plan_outlet",
            )
            new_order = st.number_input("New order", min_value=1, max_value=max(1, len(plan_items)), value=1, step=1)
            if st.button("Update order"):
                conn.execute(
                    "UPDATE beat_plan_outlets SET visit_order=? WHERE plan_id=? AND outlet_code=?",
                    (int(new_order), plan_id, reorder_code),
                )
                conn.commit()
                st.success("Visit order updated.")
            if st.checkbox("Show nearby outlets (registered coordinates only)"):
                selected = outlets[outlets["Outlet Code"].eq(outlet_code)].iloc[0]
                if pd.notna(selected["Latitude"]) and pd.notna(selected["Longitude"]):
                    candidates = outlets[
                        outlets["Latitude"].notna()
                        & outlets["Longitude"].notna()
                        & ~outlets["Outlet Code"].eq(outlet_code)
                    ].copy()
                    candidates["Approx. km"] = candidates.apply(
                        lambda r: round(
                            ((r["Latitude"] - selected["Latitude"]) ** 2
                             + (r["Longitude"] - selected["Longitude"]) ** 2) ** 0.5 * 111,
                            1,
                        ),
                        axis=1,
                    )
                    st.dataframe(
                        candidates.nsmallest(10, "Approx. km")[["Outlet Code", "Outlet Name", "Town_clean", "Approx. km"]],
                        use_container_width=True,
                        hide_index=True,
                    )
                else:
                    st.info("The selected outlet has no registered coordinates.")
    st.markdown('<div class="subheading">Existing plans</div>', unsafe_allow_html=True)
    plans = pd.read_sql_query("SELECT * FROM beat_plans WHERE bdm_code=? ORDER BY plan_id DESC", conn, params=(bdm_code,))
    st.dataframe(plans, use_container_width=True, hide_index=True)

elif view == "Visit Execution":
    page_header("Visit Execution", "Record a structured outlet conversation")
    outlet_code = st.selectbox("Outlet", outlets["Outlet Code"].tolist(), key="visit_outlet", format_func=lambda c: outlet_name_code(c, outlets))
    active = conn.execute("SELECT visit_id FROM visit_sessions WHERE bdm_code=? AND outlet_code=? AND status='Active'", (bdm_code, outlet_code)).fetchone()
    if active:
        st.warning("There is already an active visit for this BDM and outlet.")
        visit_id = active[0]
    elif st.button("Start visit", type="primary"):
        cur = conn.execute("INSERT INTO visit_sessions (bdm_code,outlet_code,started_at,status) VALUES (?, ?, datetime('now','localtime'),'Active')", (bdm_code, outlet_code))
        conn.commit()
        visit_id = cur.lastrowid
        st.session_state["active_visit_id"] = visit_id
        st.success("Visit started.")
    else:
        visit_id = st.session_state.get("active_visit_id")
    if visit_id:
        outlet = outlets[outlets["Outlet Code"].eq(outlet_code)].iloc[0]
        st.markdown(f'<div class="profile-title">{outlet["Outlet Name"] if pd.notna(outlet["Outlet Name"]) else "Name unavailable"} <span>{outlet_code}</span></div>', unsafe_allow_html=True)
        answers = {}
        questions = checklist_for_outlet_type(outlet["Type"])
        for i, question in enumerate(questions, 1):
            answers[f"q{i}"] = st.radio(question, ["Yes", "No", "Not applicable"], key=f"q{i}", horizontal=True)
        challenges = st.text_area("Business challenges")
        stock = st.text_area("Stock issues")
        payment = st.selectbox("Payment discussion", ["Not discussed", "Discussed", "Issue identified"])
        order = st.selectbox("Order interest", ["Unknown", "Interested", "Not interested", "Order agreed"])
        agreed = st.text_area("Agreed action")
        follow_date = st.date_input("Follow-up date")
        notes = st.text_area("Additional notes")
        st.caption("Browser location is optional. Permission, availability and registered outlet coordinates determine the verification status.")
        components.html("""
        <button id="geo" style="padding:8px 12px;border-radius:8px;border:1px solid #cbd5e1;background:#fff;">Capture browser location</button>
        <div id="geo-status" style="font-family:sans-serif;font-size:13px;margin-top:8px;"></div>
        <script>
        document.getElementById('geo').onclick = function() {
          var status = document.getElementById('geo-status');
          if (!navigator.geolocation) { status.textContent='Geolocation unavailable.'; return; }
          navigator.geolocation.getCurrentPosition(function(p) {
            status.textContent='Location captured; returning to application...';
            var u = new URL(window.top.location.href);
            u.searchParams.set('geo_lat', p.coords.latitude);
            u.searchParams.set('geo_lon', p.coords.longitude);
            window.top.location.href = u.toString();
          }, function(e) { status.textContent='Location unavailable: ' + e.message; }, {enableHighAccuracy:true, timeout:10000});
        };
        </script>
        """, height=70)
        geo_lat = st.query_params.get("geo_lat")
        geo_lon = st.query_params.get("geo_lon")
        device_lat = st.text_input("Device latitude (optional)", value=str(geo_lat) if geo_lat is not None else "")
        device_lon = st.text_input("Device longitude (optional)", value=str(geo_lon) if geo_lon is not None else "")
        if st.button("End visit", type="primary"):
            lat = float(device_lat) if device_lat else None
            lon = float(device_lon) if device_lon else None
            status, distance = verification_status(lat, lon, outlet["Latitude"] if pd.notna(outlet["Latitude"]) else None, outlet["Longitude"] if pd.notna(outlet["Longitude"]) else None)
            conn.execute("""UPDATE visit_sessions SET ended_at=datetime('now','localtime'), end_latitude=?, end_longitude=?,
                            verification_status=?, verification_distance_m=?, challenges=?, stock_issues=?, payment_discussion=?,
                            order_interest=?, agreed_action=?, follow_up_date=?, additional_notes=?, status='Completed' WHERE visit_id=?""",
                         (lat, lon, status, distance, challenges, stock, payment, order, agreed, str(follow_date), notes, visit_id))
            completed = conn.execute(
                "SELECT started_at, ended_at FROM visit_sessions WHERE visit_id=?",
                (visit_id,),
            ).fetchone()
            duration = visit_duration_minutes(completed["started_at"], completed["ended_at"])
            conn.execute(
                "UPDATE visit_sessions SET duration_mins=? WHERE visit_id=?",
                (duration, visit_id),
            )
            conn.execute("DELETE FROM visit_checklist_responses WHERE visit_id=?", (visit_id,))
            conn.executemany("INSERT INTO visit_checklist_responses (visit_id,question_key,response) VALUES (?,?,?)", [(visit_id, k, v) for k, v in answers.items()])
            if agreed.strip():
                conn.execute("INSERT INTO followup_actions (visit_id,bdm_code,outlet_code,action_description,due_date) VALUES (?,?,?,?,?)", (visit_id, bdm_code, outlet_code, agreed.strip(), str(follow_date)))
            conn.commit()
            st.session_state.pop("active_visit_id", None)
            st.success(f"Visit saved. Verification: {status}" + (f" ({distance:.0f} m)" if distance is not None else ""))

elif view == "Visit History":
    page_header("Visit History", "New application visits are separate from historical CSV records")
    rows = pd.read_sql_query("""
        SELECT v.visit_id, v.bdm_code, v.outlet_code, v.started_at, v.ended_at, v.verification_status,
               v.status, v.additional_notes,
               (SELECT COUNT(*) FROM visit_checklist_responses c WHERE c.visit_id=v.visit_id) AS checklist_responses
        FROM visit_sessions v ORDER BY v.started_at DESC
    """, conn)
    f1, f2, f3 = st.columns(3)
    start = f1.date_input("From", value=None)
    end = f2.date_input("To", value=None)
    bdm_filter = f3.selectbox("BDM", ["All"] + bdms["BDM Code"].tolist())
    f4, f5 = st.columns(2)
    outlet_filter = f4.selectbox("Outlet", ["All"] + outlets["Outlet Code"].tolist())
    verification_filter = f5.selectbox(
        "Verification",
        ["All", "Location Verified", "Location Outside Radius", "Location Unavailable", "Coordinates Missing", "Verification Pending"],
    )
    filtered = filter_application_visits(
        rows, start=start, end=end, bdm_code=bdm_filter,
        outlet_code=outlet_filter, verification=verification_filter,
    )
    st.caption(f"{len(filtered)} application visits")
    st.dataframe(filtered, use_container_width=True, hide_index=True)
    st.download_button(
        "Export filtered visits as CSV",
        filtered.to_csv(index=False).encode("utf-8"),
        "visit-history.csv",
        "text/csv",
        use_container_width=True,
    )

elif view == "Follow-up Actions":
    page_header("Follow-up Actions", "Open actions agreed during application visits")
    rows = pd.read_sql_query("SELECT * FROM followup_actions WHERE bdm_code=? ORDER BY due_date", conn, params=(bdm_code,))
    if not rows.empty:
        rows["effective_status"] = [
            followup_status(due, status)
            for due, status in zip(rows["due_date"], rows["status"])
        ]
    st.dataframe(rows, use_container_width=True, hide_index=True)
    if not rows.empty:
        follow_id = st.selectbox("Follow-up", rows["followup_id"].tolist())
        if st.button("Mark completed"):
            conn.execute("UPDATE followup_actions SET status='Completed' WHERE followup_id=?", (follow_id,))
            conn.commit()
            st.success("Follow-up completed.")

elif view == "Management Dashboard":
    page_header("Management Dashboard", "Source-data overview and application visit activity")
    mf1, mf2, mf3, mf4 = st.columns(4)
    mgmt_bdm = mf1.selectbox("BDM filter", ["All"] + bdms["BDM Code"].tolist(), key="mgmt_bdm")
    mgmt_territory = mf2.selectbox("Territory", ["All"] + sorted(bdms["Territory"].dropna().unique()), key="mgmt_territory")
    mgmt_type = mf3.selectbox("Outlet type", ["All"] + sorted(outlets["Type"].dropna().unique()), key="mgmt_type")
    mgmt_range = mf4.selectbox("Visit period", ["All dates", "Last 30 days", "Last 90 days"], key="mgmt_range")
    management_visits = visits.copy()
    if mgmt_bdm != "All":
        management_visits = management_visits[management_visits["BDM Code"].eq(mgmt_bdm)]
    if mgmt_territory != "All":
        territory_bdms = bdms.loc[bdms["Territory"].eq(mgmt_territory), "BDM Code"]
        management_visits = management_visits[management_visits["BDM Code"].isin(territory_bdms)]
    if mgmt_type != "All":
        type_outlets = outlets.loc[outlets["Type"].eq(mgmt_type), "Outlet Code"]
        management_visits = management_visits[management_visits["Outlet Code"].isin(type_outlets)]
    management_visits["Visit Date"] = pd.to_datetime(management_visits["Visit Date"], errors="coerce")
    if mgmt_range == "Last 30 days":
        management_visits = management_visits[management_visits["Visit Date"] >= pd.Timestamp(date.today()) - pd.Timedelta(days=30)]
    elif mgmt_range == "Last 90 days":
        management_visits = management_visits[management_visits["Visit Date"] >= pd.Timestamp(date.today()) - pd.Timedelta(days=90)]
    with st.expander("Data quality report", expanded=False):
        dq = quality_report(raw)
        st.dataframe(dq, use_container_width=True, hide_index=True)
        st.download_button(
            "Export data quality report",
            dq.to_csv(index=False).encode("utf-8"),
            "data-quality.csv",
            "text/csv",
        )
    c1, c2, c3, c4 = st.columns(4)
    with c1: kpi("Outlets", len(outlets), "Master records")
    with c2: kpi("Billing records", len(billing), "Source CSV")
    with c3: kpi("Historical visits", len(management_visits), "Not GPS verified")
    with c4: kpi("New app visits", conn.execute("SELECT COUNT(*) FROM visit_sessions").fetchone()[0], "Application database")
    left, right = st.columns(2)
    with left:
        counts = management_visits.groupby("BDM Code").size().rename("Visits").reset_index()
        fig = px.bar(counts, x="BDM Code", y="Visits", color_discrete_sequence=["#2563eb"])
        fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=320)
        st.plotly_chart(fig, use_container_width=True)
    with right:
        monthly = billing.groupby("Month", as_index=False)["Value"].sum()
        fig = px.area(monthly, x="Month", y="Value", color_discrete_sequence=["#10b981"])
        fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=320)
        st.plotly_chart(fig, use_container_width=True)
