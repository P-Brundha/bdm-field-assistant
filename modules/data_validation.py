import pandas as pd


def dataset_quality(raw: dict[str, pd.DataFrame], cleaned: dict[str, pd.DataFrame]) -> dict:
    return {
        name: {
            "rows": len(df),
            "columns": list(df.columns),
            "missing": df.isna().sum()[df.isna().sum() > 0].to_dict(),
            "duplicate_rows": int(df.duplicated().sum()),
        }
        for name, df in raw.items()
    }


def relationship_report(data: dict[str, pd.DataFrame]) -> dict:
    outlets = set(data["outlets"]["Outlet Code"].dropna())
    bdms = set(data["bdms"]["BDM Code"].dropna())
    billing_outlets = set(data["billing"]["Outlet Code"].dropna())
    visits = data["visits"]
    return {
        "billing_unknown_outlets": sorted(billing_outlets - outlets),
        "visit_unknown_outlets": sorted(set(visits["Outlet Code"].dropna()) - outlets),
        "visit_unknown_bdms": sorted(set(visits["BDM Code"].dropna()) - bdms),
        "duplicate_outlet_codes": int(data["outlets"]["Outlet Code"].duplicated().sum()),
        "duplicate_bdm_codes": int(data["bdms"]["BDM Code"].duplicated().sum()),
        "duplicate_billing_outlet_month": int(data["billing"].duplicated(["Outlet Code", "Month"]).sum()),
        "duplicate_visit_ids": int(visits["Visit ID"].duplicated().sum()),
    }
