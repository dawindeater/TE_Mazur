"""Unit tests on synthetic data (no downloads needed)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from tracking_error.variables import base_returns, window_vars  # noqa: E402


def _panel(n=40, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for t in ["AAA", "BBB"]:
        ps = 100 * np.exp(np.cumsum(rng.normal(0, .01, n)))
        pt = ps * np.exp(rng.normal(0, .002, n))
        rows.append(pd.DataFrame({
            "date": pd.bdate_range("2025-07-01", periods=n), "ticker": t,
            "stock_close": ps, "stock_volume": rng.uniform(1e6, 2e6, n),
            "token_price_1700et": pt, "token_volume24h_usd_1700et": rng.uniform(1e5, 2e5, n),
            "ret_stock_log": np.nan, "ret_token_log": np.nan}))
    return pd.concat(rows, ignore_index=True)


def test_te_identity_and_windows():
    base = base_returns(_panel())
    v = window_vars(base, 7)
    assert v["TE"].isna().sum() == 2 * 7                      # k rows lost per ticker (1 return + k-1)
    # TE^2 = Vc^2 + Vf^2 - 2 Cov  (the mechanical link discussed in the README)
    lhs = v["TE"] ** 2
    rhs = v["Crypto_Vol"] ** 2 + v["Firm_Vol"] ** 2 - 2 * v["TokenEquityCov"]
    assert np.allclose(lhs.dropna(), rhs.dropna(), atol=1e-12)
    assert np.allclose(v["Corr"].dropna().abs().max(), v["Corr"].abs().max())
    assert v["Corr"].abs().max() <= 1 + 1e-9


def test_liquidity_nan_when_vol_nan():
    v = window_vars(base_returns(_panel()), 7)
    assert v.loc[v["Firm_Vol"].isna(), "Firm_Liq"].isna().all()
