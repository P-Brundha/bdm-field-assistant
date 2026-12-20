import pandas as pd


def outlet_billing_summary(billing: pd.DataFrame, outlet_code: str) -> dict:
    rows = billing[billing["Outlet Code"] == outlet_code].dropna(subset=["Month"]).sort_values("Month")
    if rows.empty:
        return {"latest": None, "previous": None, "absolute_change": None, "percentage_change": None, "unit_change": None}

    latest = rows.iloc[-1]
    previous = rows.iloc[-2] if len(rows) > 1 else None
    abs_change = None
    pct_change = None
    unit_change = None
    if previous is not None:
        abs_change = float(latest["Value"] - previous["Value"])
        unit_change = float(latest["Units"] - previous["Units"])
        if previous["Value"] != 0:
            pct_change = (latest["Value"] - previous["Value"]) / abs(previous["Value"]) * 100
    return {
        "latest": latest,
        "previous": previous,
        "absolute_change": abs_change,
        "percentage_change": pct_change,
        "unit_change": unit_change,
    }


def activity_status(rows: pd.DataFrame, reference_month: pd.Timestamp) -> str:
    if rows.empty:
        return "No billing records"
    recent = rows[rows["Month"] >= reference_month - pd.DateOffset(months=2)]
    if recent.empty:
        return "No recent billing"
    if (recent["Value"] > 0).any():
        return "Recent billing"
    return "Recorded zero billing"
