import pandas as pd


def outlet_billing_table(outlets: pd.DataFrame, billing: pd.DataFrame) -> pd.DataFrame:
    latest = billing.sort_values("Month").groupby("Outlet Code").tail(1).set_index("Outlet Code")
    previous_rows = []
    for code, rows in billing.sort_values("Month").groupby("Outlet Code"):
        if len(rows) > 1:
            previous_rows.append(rows.iloc[-2].to_dict())
    previous = (
        pd.DataFrame(previous_rows).set_index("Outlet Code")
        if previous_rows
        else pd.DataFrame(columns=["Value"], index=pd.Index([], name="Outlet Code"))
    )

    result = outlets[["Outlet Code", "Outlet Name", "Type", "Town_clean", "Status_clean"]].copy()
    result["Latest Billing"] = result["Outlet Code"].map(latest["Value"])
    result["Previous Billing"] = result["Outlet Code"].map(previous["Value"]) if "Value" in previous else None
    result["Billing Trend"] = result.apply(
        lambda r: "Not available"
        if pd.isna(r["Latest Billing"]) or pd.isna(r["Previous Billing"])
        else ("Up" if r["Latest Billing"] > r["Previous Billing"]
              else "Down" if r["Latest Billing"] < r["Previous Billing"] else "Stable"),
        axis=1,
    )
    return result
