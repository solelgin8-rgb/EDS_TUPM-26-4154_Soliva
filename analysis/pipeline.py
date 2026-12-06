"""Orchestrates the whole analysis. Flask calls run_pipeline(); you can also run:  python -m analysis.pipeline"""
import json
import os
import time
from datetime import datetime

from . import config as C
from .loader import load_data, standardize
from .cleaning import CleaningLog, apply_filter, clean
from .stats import compute_stats
from .plots import make_static, make_animations


def run_pipeline(path=None, out_dir=None, animations=True):
    t0 = time.perf_counter()
    out_dir = out_dir or C.OUTPUT_DIR
    tables = os.path.join(out_dir, "tables")
    os.makedirs(tables, exist_ok=True)

    log = CleaningLog()
    raw = load_data(path)
    df = standardize(raw, log)
    df = apply_filter(df, log)
    df = clean(df, log)
    st = compute_stats(df)

    st["descriptive"].round(3).to_csv(os.path.join(tables, "descriptive_stats.csv"))
    st["correlations"].to_csv(os.path.join(tables, "correlations.csv"))
    st["groups"].round(3).to_csv(os.path.join(tables, "load_groups.csv"))
    log.to_frame().to_csv(os.path.join(tables, "cleaning_log.csv"), index=False)
    os.makedirs(os.path.join(C.BASE_DIR, "data"), exist_ok=True)
    df.assign(load_group=st["group_labels"]).to_csv(
        os.path.join(C.BASE_DIR, "data", "cleaned_data.csv"), index=False)

    figs = make_static(df, st, os.path.join(out_dir, "static"))
    anims, anim_error = [], None
    if animations:
        try:
            anims = make_animations(df, os.path.join(out_dir, "animations"))
        except ImportError as exc:
            anim_error = str(exc)

    flt = (f"{C.COL_ASSET} == {C.FILTER_ASSET}; {C.COL_SPLIT} == '{C.FILTER_SPLIT}'; "
           f"{C.COL_STATUS} == {C.FILTER_STATUS}")
    if C.FILTER_START or C.FILTER_END:
        flt += f"; time {C.FILTER_START or '...'} to {C.FILTER_END or '...'}"
    info = {"rows_raw": len(raw), "rows_final": len(df), "seconds": round(time.perf_counter() - t0, 2),
            "ran_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "filter": flt,
            "source_file": os.path.basename(path or C.DATA_FILE),
            "time_min": str(df[C.COL_TIME].min()), "time_max": str(df[C.COL_TIME].max())}
    with open(os.path.join(tables, "run_info.json"), "w") as fh:
        json.dump(info, fh, indent=2)

    return {"rows_raw": len(raw), "rows_final": len(df), "seconds": round(time.perf_counter() - t0, 2),
            "figures": [os.path.basename(p) for p in figs],
            "animations": [os.path.basename(p) for p in anims], "animation_error": anim_error,
            "log": log, "stats": st}


if __name__ == "__main__":
    r = run_pipeline()
    print(f"{r['rows_raw']} raw rows -> {r['rows_final']} analysed in {r['seconds']} s")
    print(r["stats"]["descriptive"].round(2).to_string())
    print(r["stats"]["correlations"].to_string())
    print(r["stats"]["groups"].round(2).to_string())
    print("Figures:", r["figures"], "Animations:", r["animations"], r["animation_error"] or "")