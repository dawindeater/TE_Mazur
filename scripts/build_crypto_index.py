"""Put the daily crypto index on the equity trading calendar -> MarketRet_Crypto.

Step 1 (needs internet, run on your machine): python src/tracking_error/crypto_index_collect.py
        -> output/crypto_index_selfbuilt_daily.csv  (column R_cmi_80pct_daily)
Step 2: python scripts/build_crypto_index.py --daily output/crypto_index_selfbuilt_daily.csv \
            --dates data/raw/Market_variable.xlsx --out data/raw/crypto_index_trading_days.csv
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from tracking_error.crypto_index import to_trading_days  # noqa: E402
from tracking_error.variables import load_market  # noqa: E402

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("--daily", required=True)
p.add_argument("--column", default="R_cmi_80pct_daily", help="or R_cmi_80pct_daily_lagw (robustness)")
p.add_argument("--dates", required=True, help="file with a 'date' column = trading calendar")
p.add_argument("--out", default="data/raw/crypto_index_trading_days.csv")
a = p.parse_args()

d = pd.read_csv(a.daily, parse_dates=["date"]).set_index("date")[a.column].fillna(0.0)
cal = load_market(a.dates)["date"] if a.dates.lower().endswith((".xlsx", ".xls")) \
    else pd.read_csv(a.dates, parse_dates=["date"])["date"]
out = to_trading_days(d, cal)
Path(a.out).parent.mkdir(parents=True, exist_ok=True)
out.rename_axis("date").reset_index().to_csv(a.out, index=False)
print("written", a.out, "| non-missing:", int(out.notna().sum()))
