from pathlib import Path
import pandas as pd


DATA_FILES = {
    "bdms": "bdms.csv",
    "billing": "billing-monthly.csv",
    "outlets": "outlets.csv",
    "visits": "visit-log.csv",
}


def load_csv(name: str, data_dir: str | Path = "data") -> pd.DataFrame:
    path = Path(data_dir) / DATA_FILES[name]
    if not path.exists():
        raise FileNotFoundError(f"Required dataset not found: {path}")
    return pd.read_csv(path)


def load_all(data_dir: str | Path = "data") -> dict[str, pd.DataFrame]:
    return {name: load_csv(name, data_dir) for name in DATA_FILES}
