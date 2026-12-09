r"""Step 4: firm fixed-effects regressions of :math:`\ln TE` (ported from Tracking_error.ipynb).

.. math::
    \ln TE^{(k)}_{i,t} = \alpha_i + \beta' X^{(k)}_{i,t} + \gamma' M_t + \varepsilon_{i,t}

Spec A: :math:`X` = Firm_Vol, Firm_Liq, Crypto_Vol, Crypto_Liq, TokenEquityCov;
Spec B adds Corr. :math:`M_t` = S&P 500 return, crypto-market return, VIX, GEPU, Fear & Greed.
Standard errors: clustered by ticker (headline), Driscoll-Kraay (Bartlett, bandwidth 5),
and unadjusted (for comparison).
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
from linearmodels.panel import PanelOLS, PooledOLS

from . import config as C


def winsorize(s: pd.Series, lo: float = C.WINSOR_LIMITS[0], hi: float = C.WINSOR_LIMITS[1]) -> pd.Series:
    a, b = s.quantile([lo, hi])
    return s.clip(a, b)


@dataclass
class Spec:
    name: str
    window: int
    with_corr: bool

    @property
    def y(self):
        return f"lnTE_{self.window}d"

    @property
    def x(self):
        cols = [f"{c}_{self.window}d" for c in C.PAIR_COLS] + C.MARKET_COLS
        return cols + ([f"Corr_{self.window}d"] if self.with_corr else [])


DEFAULT_SPECS = [
    Spec("7d Spec A", 7, False),
    Spec("7d Spec B (+Corr)", 7, True),
    Spec("30d Spec B (+Corr)", 30, True),
]


def estimation_sample(df: pd.DataFrame, spec: Spec, drop_cols=None) -> pd.DataFrame:
    """Listwise deletion on y and X, drop tickers with < 2 rows, winsorize on the sample.

    ``drop_cols`` lets the 7d specs share one sample (the notebook dropped NaNs on
    Spec A's regressors; Corr is missing exactly when they are).
    """
    cols = [spec.y] + (drop_cols or spec.x)
    d = df.dropna(subset=cols).copy()
    d = d[d.groupby("ticker")["ticker"].transform("size") > 1]
    for c in C.WINSOR_COLS:
        col = f"{c}_{spec.window}d"
        d[col] = winsorize(d[col])
    return d.set_index(["ticker", "date"]).sort_index()


def fit_fe(P: pd.DataFrame, spec: Spec):
    """Return dict of fitted PanelOLS results under the three covariance estimators."""
    m = PanelOLS(P[spec.y], P[spec.x], entity_effects=True)
    return {
        "cluster": m.fit(cov_type="clustered", cluster_entity=True),
        "dk": m.fit(cov_type="kernel", kernel="bartlett", bandwidth=C.DK_BANDWIDTH),
        "unadjusted": m.fit(),
    }


def fit_pooled(P: pd.DataFrame, spec: Spec):
    import statsmodels.api as sm
    return PooledOLS(P[spec.y], sm.add_constant(P[spec.x])).fit(cov_type="clustered", cluster_entity=True)


def label(col: str) -> str:
    """'Firm_Vol_7d' -> 'Firm_Vol'."""
    for suf in ("_7d", "_30d"):
        if col.endswith(suf):
            return col[: -len(suf)]
    return col
