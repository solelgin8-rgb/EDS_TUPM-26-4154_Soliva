"""Step 3-4: unique filter and cleaning, with a log of every decision."""
import pandas as pd

from . import config as C


class CleaningLog:
    """Records rows at each stage plus counted notes, for the paper and the dashboard."""

    def __init__(self):
        self.stages = []   # (stage, rows)
        self.notes = []    # (what, count)

    def add(self, stage, rows):
        self.stages.append((stage, int(rows)))

    def note(self, what, count):
        self.notes.append((what, int(count)))

    def to_frame(self):
        a = pd.DataFrame(self.stages, columns=["item", "count"]).assign(kind="rows after stage")
        b = pd.DataFrame(self.notes, columns=["item", "count"]).assign(kind="count")
        return pd.concat([a, b], ignore_index=True)


def apply_filter(df, log):
    """The project's unique filter (see config.py). Logs rows before and after each rule."""
    out = df[df[C.COL_ASSET] == C.FILTER_ASSET]
    log.add(f"{C.COL_ASSET} == {C.FILTER_ASSET}", len(out))
    out = out[out[C.COL_SPLIT] == C.FILTER_SPLIT]
    log.add(f"{C.COL_SPLIT} == '{C.FILTER_SPLIT}'", len(out))
    out = out[out[C.COL_STATUS] == C.FILTER_STATUS]
    log.add(f"{C.COL_STATUS} == {C.FILTER_STATUS}", len(out))
    if C.FILTER_START:
        out = out[out[C.COL_TIME] >= pd.Timestamp(C.FILTER_START)]
        log.add(f"time >= {C.FILTER_START}", len(out))
    if C.FILTER_END:
        out = out[out[C.COL_TIME] <= pd.Timestamp(C.FILTER_END)]
        log.add(f"time <= {C.FILTER_END}", len(out))
    if out.empty:
        raise ValueError("The filter removed every row. Check the filter values in analysis/config.py.")
    return out.copy()


def clean(df, log):
    """Drop duplicate timestamps and rows missing a key variable; flag (not delete) implausible values."""
    key = [C.COL_NACELLE, C.COL_AMBIENT, C.COL_POWER]

    dup = int(df.duplicated(subset=[C.COL_TIME, C.COL_ASSET]).sum())
    df = df.drop_duplicates(subset=[C.COL_TIME, C.COL_ASSET])
    log.note("duplicate timestamps removed", dup)
    log.add("after duplicate removal", len(df))

    for col in key:
        log.note(f"missing values in {col}", int(df[col].isna().sum()))
    # Rule: a row is only useful if all three analysis variables exist. No imputation, no zero-filling.
    n0 = len(df)
    df = df.dropna(subset=key)
    log.note("rows dropped for missing key variable", n0 - len(df))
    log.add("after missing-value rule", len(df))

    df = df.sort_values(C.COL_TIME).reset_index(drop=True)
    df["invalid_flag"] = False
    for col, (lo, hi) in C.LIMITS.items():
        bad = (df[col] < lo) | (df[col] > hi)
        log.note(f"{col} outside plausible range [{lo}, {hi}] (flagged)", int(bad.sum()))
        df["invalid_flag"] |= bad
    # Flagged rows are excluded from statistics because they are physically implausible.
    n1 = len(df)
    df = df[~df["invalid_flag"]].reset_index(drop=True)
    log.note("implausible rows excluded", n1 - len(df))
    log.add("final analysis rows", len(df))
    if len(df) < 100:
        raise ValueError(f"Only {len(df)} rows remain after cleaning; too few for analysis.")
    return df
