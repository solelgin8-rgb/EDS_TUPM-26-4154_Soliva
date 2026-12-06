"""Step 5: NumPy statistics. Sample statistics (ddof=1) are used throughout."""
import numpy as np
import pandas as pd
from scipy import stats as sps

from . import config as C

VARS = {C.COL_NACELLE: "Nacelle temperature (degC)",
        C.COL_AMBIENT: "Ambient temperature (degC)",
        C.COL_POWER: "Grid power (fraction of rated power)"}


def iqr_outliers(x):
    """Tukey rule: below Q1 - 1.5*IQR or above Q3 + 1.5*IQR. Flagged, never deleted."""
    q1, q3 = np.percentile(x, [25, 75])
    iqr = q3 - q1
    lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    mask = (x < lo) | (x > hi)
    return mask, lo, hi, iqr


def describe_series(x):
    x = np.asarray(x, dtype=float)
    mask, lo, hi, iqr = iqr_outliers(x)
    return {
        "n": int(x.size),
        "mean": float(np.mean(x)),
        "median": float(np.median(x)),
        "std (ddof=1)": float(np.std(x, ddof=1)),
        "variance (ddof=1)": float(np.var(x, ddof=1)),
        "skewness (sample)": float(sps.skew(x, bias=False)),
        "min": float(np.min(x)),
        "max": float(np.max(x)),
        "IQR": float(iqr),
        "outlier lower fence": float(lo),
        "outlier upper fence": float(hi),
        "outliers (IQR rule)": int(mask.sum()),
    }


def safe_corr(a, b):
    """Pearson and Spearman; refuses constant inputs instead of returning NaN silently."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    if np.ptp(a) == 0 or np.ptp(b) == 0:
        return {"pearson": None, "spearman": None, "note": "constant variable; correlation undefined"}
    return {"pearson": float(np.corrcoef(a, b)[0, 1]),
            "spearman": float(sps.spearmanr(a, b)[0]), "note": ""}


def assign_load_groups(df):
    p = df[C.COL_POWER].to_numpy()
    q_lo, q_hi = np.quantile(p, [C.LOW_Q, C.HIGH_Q])
    group = np.where(p <= q_lo, "low load", np.where(p >= q_hi, "high load", "mid"))
    return pd.Series(group, index=df.index, name="load_group"), float(q_lo), float(q_hi)


def compute_stats(df):
    """Returns dict with descriptive table, correlations, and load-group comparison."""
    desc = pd.DataFrame({VARS[c]: describe_series(df[c]) for c in VARS})

    corr = {
        "nacelle vs ambient": safe_corr(df[C.COL_NACELLE], df[C.COL_AMBIENT]),
        "nacelle vs power": safe_corr(df[C.COL_NACELLE], df[C.COL_POWER]),
        "ambient vs power": safe_corr(df[C.COL_AMBIENT], df[C.COL_POWER]),
    }
    corr_df = pd.DataFrame(corr).T

    groups, q_lo, q_hi = assign_load_groups(df)
    rows = {}
    for g in ["low load", "high load"]:
        sub = df.loc[groups == g]
        if sub.empty:
            raise ValueError(f"Load group '{g}' is empty.")
        rows[g] = {
            "n": len(sub),
            "nacelle mean": sub[C.COL_NACELLE].mean(),
            "nacelle median": sub[C.COL_NACELLE].median(),
            "nacelle std (ddof=1)": sub[C.COL_NACELLE].std(ddof=1),
            "ambient mean": sub[C.COL_AMBIENT].mean(),
            "power mean": sub[C.COL_POWER].mean(),
        }
    grp_df = pd.DataFrame(rows).T
    # Nacelle-minus-ambient is a simple, interpretable heat-rise indicator (descriptive only)
    delta = df[C.COL_NACELLE] - df[C.COL_AMBIENT]
    grp_df["nacelle minus ambient (mean)"] = [delta[groups == g].mean() for g in grp_df.index]

    return {"descriptive": desc, "correlations": corr_df, "groups": grp_df,
            "group_labels": groups, "power_q_low": q_lo, "power_q_high": q_hi}