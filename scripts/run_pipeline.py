"""Run the full analysis: panel B + market variables -> results workbook.

Usage:
    python scripts/run_pipeline.py --panel data/raw/panel_final_B_paper_window.csv \
        --market data/raw/Market_variable.xlsx --out results/fe_results_7d_30d.xlsx
"""
import argparse
import random
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from tracking_error import config as C  # noqa: E402
from tracking_error.report import run, write_excel  # noqa: E402
from tracking_error.variables import build_model_data, load_market  # noqa: E402


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--panel", default="data/raw/panel_final_B_paper_window.csv")
    p.add_argument("--market", default="data/raw/Market_variable.xlsx")
    p.add_argument("--out", default="results/fe_results_7d_30d.xlsx")
    p.add_argument("--model-data", default="results/model_data.csv",
                   help="also save the variable panel (set '' to skip)")
    p.add_argument("--respect-exclusion-gaps", action="store_true",
                   help="robustness: no return across an excluded day")
    a = p.parse_args()

    random.seed(C.SEED); np.random.seed(C.SEED)
    panel = pd.read_csv(a.panel, parse_dates=["date"])
    market = load_market(a.market)
    df = build_model_data(panel, market, respect_exclusion_gaps=a.respect_exclusion_gaps)
    if a.model_data:
        df.to_csv(a.model_data, index=False)
    out = run(df)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    write_excel(out, a.out)
    print(out["regression"].to_string())
    print("\nWritten:", a.out)


if __name__ == "__main__":
    main()
