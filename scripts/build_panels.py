"""Build panel A / panel B from the collector output (notebook "Cell I").

Usage:
    python src/tracking_error/collect.py --no-cex --out data/raw/collector_output
    python scripts/build_panels.py --raw data/raw/collector_output/panel_pairs_daily.csv \
        --summary data/raw/collector_output/_summary.csv --out data/raw
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from tracking_error.panel import build_final_panels  # noqa: E402

p = argparse.ArgumentParser()
p.add_argument("--raw", required=True)
p.add_argument("--summary", default=None)
p.add_argument("--out", default="data/raw")
a = p.parse_args()

summary = pd.read_csv(a.summary) if a.summary else None
A, B, log, fs = build_final_panels(pd.read_csv(a.raw, parse_dates=["date"]), summary)
out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
A.to_csv(out / "panel_final_A_all_overlap.csv", index=False)
B.to_csv(out / "panel_final_B_paper_window.csv", index=False)
log.to_csv(out / "data_exclusion_log.csv", index=False)
if fs is not None:
    fs.to_csv(out / "panel_final_summary.csv", index=False)
print(f"rows A={len(A)} B={len(B)} tickers={A.ticker.nunique()}")
print(log.groupby("excl_reason").n_days.sum())
