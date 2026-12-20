import pandas as pd


def filter_application_visits(rows: pd.DataFrame, start=None, end=None, bdm_code=None,
                              outlet_code=None, territory=None, verification=None) -> pd.DataFrame:
    result = rows.copy()
    if start:
        result = result[result["started_at"].astype(str) >= str(start)]
    if end:
        result = result[result["started_at"].astype(str) <= f"{end} 23:59:59"]
    if bdm_code and bdm_code != "All":
        result = result[result["bdm_code"].eq(bdm_code)]
    if outlet_code and outlet_code != "All":
        result = result[result["outlet_code"].eq(outlet_code)]
    if territory and territory != "All" and "territory" in result:
        result = result[result["territory"].eq(territory)]
    if verification and verification != "All":
        result = result[result["verification_status"].fillna("Verification Pending").eq(verification)]
    return result
