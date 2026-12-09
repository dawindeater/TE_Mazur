r"""Step 3: build the regression variables from the final panel (panel B).

This replaces the Excel workbook ``Data_model.xlsx`` used in the original
analysis (7-day window) and computes the 30-day variables as well.

For pair :math:`i` on day :math:`t`, with log returns :math:`r^{S}_{i,t}` (stock)
and :math:`r^{T}_{i,t}` (token) and a trailing window of :math:`k` observations:

* tracking difference  :math:`d_{i,t} = r^{T}_{i,t} - r^{S}_{i,t}`
* tracking error       :math:`TE^{(k)}_{i,t} = \mathrm{sd}_k(d)`, dependent variable :math:`\ln TE`
* ``Firm_Vol`` / ``Crypto_Vol`` = :math:`\mathrm{sd}_k(r^S)` / :math:`\mathrm{sd}_k(r^T)`
* ``Firm_Liq`` / ``Crypto_Liq`` = :math:`\ln \overline{V}_k` (stock share volume / token USD 24h volume)
* ``TokenEquityCov`` = :math:`\mathrm{cov}_k(r^S, r^T)`, ``Corr`` = Cov / (Firm_Vol x Crypto_Vol)

All windows require ``k`` non-missing observations (``min_periods = k``). The
liquidity variables are set to NaN whenever the volatility is NaN, as in the
original workbook.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def base_returns(panel_b: pd.DataFrame, respect_exclusion_gaps: bool = False) -> pd.DataFrame:
    """Rename panel columns and compute daily log returns.

    ``respect_exclusion_gaps=False`` (default) follows Data_model.xlsx: returns
    are log-price differences between consecutive rows of panel B, so a return can
    span a day that was excluded (6 rows: CRWD x1, MSFT x4, NFLX x1). Set it to
    True to use the panel's own ``ret_*_log`` columns, which are NaN after an
    excluded day (a robustness check, not the headline result).
    """
    d = panel_b.copy()
    d["date"] = pd.to_datetime(d["date"])
    d = d.sort_values(["ticker", "date"]).reset_index(drop=True)
    out = pd.DataFrame({
        "date": d["date"], "ticker": d["ticker"],
        "stock_price": d["stock_close"], "stock_volume": d["stock_volume"],
        "token_price": d["token_price_1700et"], "token_volume": d["token_volume24h_usd_1700et"],
    })
    g = out.groupby("ticker")
    out["stock_return"] = g["stock_price"].transform(lambda s: np.log(s).diff())
    out["token_return"] = g["token_price"].transform(lambda s: np.log(s).diff())
    if respect_exclusion_gaps:
        first = g.cumcount() == 0
        out.loc[d["ret_stock_log"].isna() & ~first, "stock_return"] = np.nan
        out.loc[d["ret_token_log"].isna() & ~first, "token_return"] = np.nan
    out["Tracking difference"] = out["token_return"] - out["stock_return"]
    return out


def window_vars(base: pd.DataFrame, k: int, suffix: str = "") -> pd.DataFrame:
    """Rolling-window regressors and ln(TE) for window ``k`` (index aligned to ``base``)."""
    b = base.sort_values(["ticker", "date"])
    g = b.groupby("ticker")

    def roll(col, how):
        return g[col].transform(lambda s: getattr(s.rolling(k, min_periods=k), how)())

    v = pd.DataFrame(index=b.index)
    v["Firm_Vol"] = roll("stock_return", "std")
    v["Crypto_Vol"] = roll("token_return", "std")
    v["Firm_Liq"] = np.log(roll("stock_volume", "mean")).where(v["Firm_Vol"].notna())
    v["Crypto_Liq"] = np.log(roll("token_volume", "mean")).where(v["Crypto_Vol"].notna())
    cov = pd.Series(np.nan, index=b.index)
    for _, x in b.groupby("ticker"):
        cov.loc[x.index] = x["stock_return"].rolling(k, min_periods=k).cov(x["token_return"])
    v["TokenEquityCov"] = cov
    v["Corr"] = v["TokenEquityCov"] / (v["Firm_Vol"] * v["Crypto_Vol"])
    te = roll("Tracking difference", "std")
    v["TE"] = te
    v["lnTE"] = np.log(te)
    return v.add_suffix(suffix).loc[base.index]


def build_model_data(panel_b: pd.DataFrame, market: pd.DataFrame, windows=(7, 30),
                     respect_exclusion_gaps: bool = False) -> pd.DataFrame:
    """One row per (ticker, date) with base series, ``*_{k}d`` variables and market controls."""
    base = base_returns(panel_b, respect_exclusion_gaps)
    parts = [base] + [window_vars(base, k, suffix=f"_{k}d") for k in windows]
    df = pd.concat(parts, axis=1)
    m = market.copy()
    m["date"] = pd.to_datetime(m["date"])
    return df.merge(m, on="date", how="left", validate="m:1")


def load_market(path: str) -> pd.DataFrame:
    """Read the market-variable sheet (``variable``) or a CSV with the same columns."""
    if str(path).lower().endswith((".xlsx", ".xls")):
        xl = pd.ExcelFile(path)
        sheet = "variable" if "variable" in xl.sheet_names else xl.sheet_names[0]
        m = pd.read_excel(xl, sheet_name=sheet)
    else:
        m = pd.read_csv(path)
    m["date"] = pd.to_datetime(m["date"])
    for c in m.columns:
        if c != "date":
            m[c] = pd.to_numeric(m[c], errors="coerce")
    return m
