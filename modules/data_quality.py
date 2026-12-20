import pandas as pd


def quality_report(raw: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    for name, frame in raw.items():
        for column in frame.columns:
            missing = int(frame[column].isna().sum())
            if missing:
                rows.append({
                    "Dataset": name,
                    "Column": column,
                    "Missing": missing,
                    "Rows": len(frame),
                    "Missing %": round(missing / len(frame) * 100, 2),
                })
    return pd.DataFrame(rows)
