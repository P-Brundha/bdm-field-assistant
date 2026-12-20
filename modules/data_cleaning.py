import re
import pandas as pd


TOWN_ALIASES = {
    "CBE": "Coimbatore",
    "COIMBATORE": "Coimbatore",
    "MADRAS": "Chennai",
    "CHENNAI": "Chennai",
    "MDU": "Madurai",
    "MADURAI": "Madurai",
    "KARUR": "Karur",
    "VELLORE": "Vellore",
    "TIRUPUR": "Tirupur",
    "TIRUPPUR": "Tirupur",
    "TRICHY": "Trichy",
    "TIRUCHIRAPPALLI": "Trichy",
    "TIRUNELVELI": "Tirunelveli",
    "NELLAI": "Tirunelveli",
    "TANJORE": "Thanjavur",
    "THANJAVUR": "Thanjavur",
    "DINDIGUL": "Dindigul",
    "ERODE": "Erode",
    "SALEM": "Salem",
}


def clean_text(value):
    if pd.isna(value):
        return value
    text = str(value).strip()
    return text if text else pd.NA


def canonical_town(value):
    text = clean_text(value)
    if pd.isna(text):
        return pd.NA
    key = re.sub(r"[^A-Z]", "", str(text).upper())
    return TOWN_ALIASES.get(key, str(text).strip().title())


def canonical_status(value):
    text = clean_text(value)
    if pd.isna(text):
        return pd.NA
    normalized = str(text).strip().lower()
    return {"active": "Active", "inactive": "Inactive", "dormant": "Dormant", "hold": "Hold"}.get(normalized, str(text).strip())


def parse_mixed_date(value):
    if pd.isna(value):
        return pd.NaT
    text = str(value).strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return pd.to_datetime(text, format="%Y-%m-%d", errors="coerce")
    if re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}", text):
        return pd.to_datetime(text, format="%d/%m/%Y", errors="coerce")
    return pd.to_datetime(text, dayfirst=True, errors="coerce")


def clean_outlets(raw: pd.DataFrame) -> pd.DataFrame:
    cleaned = raw.copy()
    cleaned["Town_clean"] = cleaned["Town"].map(canonical_town)
    cleaned["Status_clean"] = cleaned["Status"].map(canonical_status)
    cleaned["Latitude"] = pd.to_numeric(cleaned["Latitude"], errors="coerce")
    cleaned["Longitude"] = pd.to_numeric(cleaned["Longitude"], errors="coerce")
    return cleaned


def clean_billing(raw: pd.DataFrame) -> pd.DataFrame:
    cleaned = raw.copy()
    cleaned["Month"] = pd.to_datetime(cleaned["Month"], format="%Y-%m", errors="coerce")
    cleaned["Units"] = pd.to_numeric(cleaned["Units"], errors="coerce")
    cleaned["Value"] = pd.to_numeric(cleaned["Value"], errors="coerce")
    return cleaned


def clean_visits(raw: pd.DataFrame) -> pd.DataFrame:
    cleaned = raw.copy()
    cleaned["Visit Date"] = cleaned["Visit Date"].map(parse_mixed_date)
    cleaned["Duration (mins)"] = pd.to_numeric(cleaned["Duration (mins)"], errors="coerce")
    return cleaned


def clean_all(data: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    return {
        "bdms": data["bdms"].copy(),
        "outlets": clean_outlets(data["outlets"]),
        "billing": clean_billing(data["billing"]),
        "visits": clean_visits(data["visits"]),
    }
