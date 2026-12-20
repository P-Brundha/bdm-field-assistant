import pandas as pd


DEFAULT_WEIGHTS = {"decline": 35, "stopped": 45, "consistency": 15, "old_visit": 5}


def prioritize_outlets(outlets: pd.DataFrame, billing: pd.DataFrame, visits: pd.DataFrame | None = None,
                       weights: dict | None = None) -> pd.DataFrame:
    weights = weights or DEFAULT_WEIGHTS
    latest_dataset_month = billing["Month"].dropna().max()
    previous_month = latest_dataset_month - pd.DateOffset(months=1)
    output = []

    for _, outlet in outlets.iterrows():
        code = outlet["Outlet Code"]
        rows = billing[billing["Outlet Code"] == code].dropna(subset=["Month"]).sort_values("Month")
        latest = rows[rows["Month"] == latest_dataset_month]
        previous = rows[rows["Month"] == previous_month]
        reasons = []
        score = 0

        if not latest.empty and latest.iloc[0]["Value"] == 0:
            score += weights["stopped"]
            reasons.append("Latest month has recorded zero billing.")
        elif latest.empty and not rows.empty:
            score += weights["stopped"]
            reasons.append("No billing record in the latest dataset month.")

        if not previous.empty and not latest.empty and previous.iloc[0]["Value"] > 0:
            pct = (latest.iloc[0]["Value"] - previous.iloc[0]["Value"]) / previous.iloc[0]["Value"] * 100
            if pct < 0:
                score += weights["decline"]
                reasons.append(f"Billing declined {abs(pct):.1f}% from the previous month.")

        regular_months = int((rows["Value"] > 0).sum())
        if regular_months >= 3:
            score += weights["consistency"]
            reasons.append("Positive billing is recorded in at least three months.")

        if not reasons:
            reasons.append("No strong attention rule triggered in the available billing evidence.")
        priority = "HIGH" if score >= 50 else ("MEDIUM" if score >= 25 else "LOW")
        output.append({
            "Outlet Code": code,
            "priority": priority,
            "score": score,
            "explanation": " ".join(reasons),
        })
    return pd.DataFrame(output)
