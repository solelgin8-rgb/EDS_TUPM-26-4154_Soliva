"""Reads the files written by the pipeline and prepares dashboard content.
Interpretations are generated from the real numbers with cautious wording
(associations only, no causation or fault claims)."""
import json
import os
import pandas as pd

from . import config as C
from .stats import VARS

NEEDED = ["descriptive_stats.csv", "correlations.csv", "load_groups.csv",
          "cleaning_log.csv", "run_info.json"]
FIGS = [("fig1_histogram.png", "Histogram of nacelle temperature"),
        ("fig2_scatter.png", "Nacelle temperature vs grid power (coloured by ambient)"),
        ("fig3_boxplot.png", "Nacelle temperature by load group"),
        ("fig4_heatmap.png", "Spearman correlation matrix")]
ANIMS = [("anim1_timeseries.html", "Animation 1: nacelle and ambient temperature over time"),
         ("anim2_scatter_by_month.html", "Animation 2: nacelle temperature vs power, month by month")]


def _strength(r):
    a = abs(r)
    if a < 0.1:
        return "negligible"
    word = "weak" if a < 0.3 else "moderate" if a < 0.5 else "fairly strong" if a < 0.7 else "strong"
    return f"{word} {'positive' if r > 0 else 'negative'}"


def _skew_word(s):
    a = abs(s)
    if a < 0.2:
        return "approximately symmetric"
    side = "right" if s > 0 else "left"
    return f"{'mildly' if a < 0.5 else 'moderately' if a < 1 else 'strongly'} {side}-skewed"


def _html(df, digits=3):
    return df.round(digits).to_html(classes="table", border=0, na_rep="")


def load_report(out_dir=None):
    """Returns None if the pipeline has not been run yet."""
    out_dir = out_dir or C.OUTPUT_DIR
    t = os.path.join(out_dir, "tables")
    if not all(os.path.isfile(os.path.join(t, f)) for f in NEEDED):
        return None

    desc = pd.read_csv(os.path.join(t, "descriptive_stats.csv"), index_col=0)
    corr = pd.read_csv(os.path.join(t, "correlations.csv"), index_col=0)
    grp = pd.read_csv(os.path.join(t, "load_groups.csv"), index_col=0)
    log = pd.read_csv(os.path.join(t, "cleaning_log.csv"))
    with open(os.path.join(t, "run_info.json")) as fh:
        info = json.load(fh)

    nl, al, pl = VARS[C.COL_NACELLE], VARS[C.COL_AMBIENT], VARS[C.COL_POWER]
    n = int(desc.loc["n", nl])
    r_na = float(corr.loc["nacelle vs ambient", "spearman"])
    r_np = float(corr.loc["nacelle vs power", "spearman"])
    r_ap = float(corr.loc["ambient vs power", "spearman"])
    lo, hi = grp.loc["low load"], grp.loc["high load"]
    diff = float(hi["nacelle median"] - lo["nacelle median"])
    rise_lo = float(lo["nacelle minus ambient (mean)"])
    rise_hi = float(hi["nacelle minus ambient (mean)"])
    out_n = int(desc.loc["outliers (IQR rule)", nl])
    out_a = int(desc.loc["outliers (IQR rule)", al])
    out_p = int(desc.loc["outliers (IQR rule)", pl])
    caveat = ("This is an association in 10-minute time-series data, whose neighbouring readings are not "
              "independent, so it does not show cause and effect.")

    interp = {
        "distribution": (
            f"Nacelle temperature is {_skew_word(float(desc.loc['skewness (sample)', nl]))} "
            f"(skewness {desc.loc['skewness (sample)', nl]:.2f}), ambient temperature is "
            f"{_skew_word(float(desc.loc['skewness (sample)', al]))}, and grid power is "
            f"{_skew_word(float(desc.loc['skewness (sample)', pl]))}. A power distribution with a long right "
            "tail means the turbine spent most of its normal-operation time at low output."),
        "outliers": (
            f"The IQR rule flags {out_n} nacelle, {out_a} ambient and {out_p} power readings. They are kept "
            "and treated as observations to interpret, for example unusually warm days or high-output "
            "periods, not as automatic faults. Sensor values are whole degrees Celsius, so many readings repeat."),
        "correlation": (
            f"Nacelle and ambient temperature show a {_strength(r_na)} association (Spearman {r_na:.2f}). "
            f"Nacelle temperature and power show a {_strength(r_np)} association (Spearman {r_np:.2f}). "
            f"Ambient temperature and power show a {_strength(r_ap)} association (Spearman {r_ap:.2f})"
            + (", so ambient conditions and load vary largely independently in this subset. "
               if abs(r_ap) < 0.3 else ". ") + caveat),
        "groups": (
            f"In high-load periods the median nacelle temperature is {hi['nacelle median']:.1f} degC, compared "
            f"with {lo['nacelle median']:.1f} degC in low-load periods (difference {diff:.1f} degC). The mean "
            f"nacelle-minus-ambient difference is {rise_lo:.1f} degC at low load and {rise_hi:.1f} degC at high "
            "load. This describes the two groups; it does not by itself explain why they differ."),
        "fig1_histogram.png": (
            f"Mean {desc.loc['mean', nl]:.1f} degC and median {desc.loc['median', nl]:.1f} degC are close, "
            f"and the distribution is {_skew_word(float(desc.loc['skewness (sample)', nl]))}. Each bar is one "
            "whole degree because the sensor reports whole degrees."),
        "fig2_scatter.png": (
            f"Higher power tends to go with higher nacelle temperature (Spearman {r_np:.2f}), but the points "
            "are widely spread. Colour shows ambient temperature, so compare colours at the same power level "
            "to see how much of the spread relates to ambient conditions. " + caveat),
        "fig3_boxplot.png": (
            f"The high-load group has a higher median ({hi['nacelle median']:.1f} vs "
            f"{lo['nacelle median']:.1f} degC) and the boxes show how much the two groups overlap. Low load is "
            "power at or below the 25th percentile and high load is at or above the 75th percentile."),
        "fig4_heatmap.png": (
            f"Nacelle-ambient {r_na:.2f}, nacelle-power {r_np:.2f}, ambient-power {r_ap:.2f}. Spearman rank "
            "correlation is used because power is strongly skewed and the sensors have whole-degree resolution."),
        "anim1_timeseries.html": (
            "Press Play to reveal daily mean nacelle and ambient temperature through the data period and watch "
            "how closely the nacelle curve follows the ambient curve and stays above it. The dataset authors "
            "shifted timestamps by whole years, so the time of year is preserved but the calendar year shown is not real."),
        "anim2_scatter_by_month.html": (
            "Each frame is one month of nacelle temperature against power, with the axes fixed so frames can be "
            "compared. Watch whether the cloud moves up or down as ambient temperature (colour) changes. "
            "Months keep their time-of-year meaning, but the year is not the real one because timestamps were shifted by whole years."),
    }

    stages = log[log["kind"] == "rows after stage"][["item", "count"]]
    notes = log[log["kind"] == "count"][["item", "count"]]
    preview = None
    cpath = os.path.join(C.BASE_DIR, "data", "cleaned_data.csv")
    if os.path.isfile(cpath):
        cols = [C.COL_TIME, C.COL_ASSET, C.COL_NACELLE, C.COL_AMBIENT, C.COL_POWER, "load_group"]
        pv = pd.read_csv(cpath, nrows=10)
        preview = pv[[c for c in cols if c in pv.columns]]

    present = lambda sub, items: [(f, ttl, interp[f]) for f, ttl in items
                                  if os.path.isfile(os.path.join(out_dir, sub, f))]
    return {
        "info": info, "n": n,
        "tables": {"descriptive": _html(desc), "correlations": _html(corr),
                   "groups": _html(grp), "stages": _html(stages.set_index("item"), 0),
                   "notes": _html(notes.set_index("item"), 0),
                   "preview": _html(preview, 3) if preview is not None else None},
        "interp": interp,
        "figures": present("static", FIGS),
        "animations": present("animations", ANIMS),
    }