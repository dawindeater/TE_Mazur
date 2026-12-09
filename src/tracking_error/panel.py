"""Step 2: turn the raw daily pair panel into the final analysis panels.

Ported from the "Cell I" block of ``notebooks/collect_50_pairs_colab.ipynb``.
Exclusion rules (each one is written to ``excl_reason``):

* ``glitch_gia``         - price glitch (|deviation| > 100% or |return| > 50%)
* ``token_volume0``      - zero token volume (stale price, log volume undefined)
* ``nflx_gia_dung_yen``  - NFLX 2025-11-25/26, frozen token price

The return on the day *after* an excluded day is set to NaN.
Panel A keeps every matched day; panel B keeps only days inside the per-ticker
window listed in Appendix A of the paper (``in_paper_window == 1``).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

NFLX_FROZEN_DAYS = ["2025-11-25", "2025-11-26"]
CMCSA_FLAG_FROM = "2026-01-08"   # unexplained +5-6% token/stock gap, kept but flagged


def build_final_panels(raw: pd.DataFrame, summary: pd.DataFrame | None = None):
    """Return ``(panel_a, panel_b, exclusion_log, final_summary)``."""
    P = raw.copy()
    P["date"] = pd.to_datetime(P["date"])
    P = P.sort_values(["ticker", "date"]).reset_index(drop=True)

    P["excl_reason"] = ""

    def mark(mask, reason):
        P.loc[mask, "excl_reason"] = (P.loc[mask, "excl_reason"] + ";" + reason).str.strip(";")

    mark(P.flag_glitch == 1, "glitch_gia")
    mark(P.flag_vol0 == 1, "token_volume0")
    mark((P.ticker == "NFLX") & P.date.isin(pd.to_datetime(NFLX_FROZEN_DAYS)), "nflx_gia_dung_yen")

    bad = P.excl_reason != ""
    prev_bad = bad.groupby(P.ticker).shift(1, fill_value=False)
    for c in ["ret_stock_log", "ret_token_log"]:
        P.loc[prev_bad, c] = np.nan
    P["flag_cmcsa_after_0108"] = ((P.ticker == "CMCSA") & (P.date >= CMCSA_FLAG_FROM)).astype(int)

    log = P[bad].groupby(["ticker", "excl_reason"]).size().rename("n_days").reset_index()
    A = P[~bad].drop(columns=["excl_reason"])
    B = A[A.get("in_paper_window", 1) == 1]

    fs = None
    if summary is not None:
        fs = (summary[["ticker", "appx_obs"]]
              .merge(P.groupby("ticker").size().rename("n_before_excl"), on="ticker", how="left")
              .merge(A.groupby("ticker").size().rename("n_A"), on="ticker", how="left")
              .merge(B.groupby("ticker").size().rename("n_B"), on="ticker", how="left"))
    return A, B, log, fs


def collect_split_events(output_dir: str, sample_start: str = "2025-07-01") -> pd.DataFrame:
    """Gather every ``<TICKER>/<TICKER>_splits.csv`` written by the collector
    (ported from notebook cell 11)."""
    import glob
    import os

    rows = []
    for f in sorted(glob.glob(os.path.join(output_dir, "*", "*_splits.csv"))):
        t = os.path.basename(f).replace("_splits.csv", "")
        d = pd.read_csv(f)
        if len(d) == 0:
            continue
        d.insert(0, "ticker", t)
        rows.append(d)
    if not rows:
        return pd.DataFrame()
    s = pd.concat(rows, ignore_index=True)
    s["date"] = pd.to_datetime(s["date"]).dt.date
    s["in_sample"] = s["date"] >= pd.Timestamp(sample_start).date()
    return s.sort_values(["ticker", "date"]).reset_index(drop=True)
