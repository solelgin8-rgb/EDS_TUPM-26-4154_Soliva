"""Step 1-2: load the CSV, verify columns, standardize types."""
import os
import pandas as pd

from . import config as C


def load_data(path=None):
    """Read the CSV (.csv or .csv.gz). Raises readable errors, never returns fake data."""
    path = path or C.DATA_FILE
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Dataset not found: {path}. Put the file in the data/ folder.")
    try:
        header = pd.read_csv(path, nrows=0, sep=None, engine="python")
    except Exception as exc:
        raise ValueError(f"Could not read '{os.path.basename(path)}' as CSV: {exc}") from exc

    missing = [c for c in C.REQUIRED if c not in header.columns]
    if missing:
        raise KeyError(f"Required column(s) missing from dataset: {missing}")

    usecols = C.REQUIRED + [c for c in C.OPTIONAL if c in header.columns]
    df = pd.read_csv(path, usecols=usecols, sep=None, engine="python")
    if df.empty:
        raise ValueError("The dataset file contains no rows.")
    return df


def standardize(df, log):
    """Convert time to datetime and measurements to numeric. Failed conversions become NaN and are counted."""
    df = df.copy()
    log.add("loaded", len(df))

    bad_time = 0
    t = pd.to_datetime(df[C.COL_TIME], errors="coerce")
    bad_time = int(t.isna().sum() - df[C.COL_TIME].isna().sum())
    df[C.COL_TIME] = t
    log.note("unparseable timestamps", bad_time)

    for col in [C.COL_NACELLE, C.COL_AMBIENT, C.COL_POWER, C.COL_WIND]:
        if col in df.columns:
            before = int(df[col].isna().sum())
            df[col] = pd.to_numeric(df[col], errors="coerce")
            log.note(f"values that failed numeric conversion in {col}",
                     int(df[col].isna().sum()) - before)
    return df
