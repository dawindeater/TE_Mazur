r"""Residual diagnostics for the FE models (ported from Tracking_error.ipynb).

All tests are implemented from their textbook formulas, not from a packaged
routine; treat them as diagnostics. Implemented:

* F-test of poolability (FE vs pooled OLS), from linearmodels.
* Hausman (FE vs RE): :math:`H = (b_{FE}-b_{RE})'[V_{FE}-V_{RE}]^{+}(b_{FE}-b_{RE})`.
  Reported as NaN when :math:`H<0` (difference matrix not positive definite).
* Wooldridge (2002) serial correlation: regress first-differenced residuals on their
  lag; under :math:`H_0` the slope is :math:`-0.5`; :math:`F = ((\hat\rho+0.5)/se)^2 \sim F(1, N-1)`.
* Modified Wald (Greene) for groupwise heteroskedasticity, :math:`\chi^2(N)`.
* Pesaran (2004) CD for cross-sectional dependence on an unbalanced panel:
  :math:`CD = \sum_{i<j}\sqrt{T_{ij}}\hat\rho_{ij} / \sqrt{\#\text{pairs}}`, pairs with :math:`T_{ij}\ge 3`.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import scipy.stats as st
import statsmodels.api as sm
from linearmodels.panel import PanelOLS, PooledOLS, RandomEffects
from statsmodels.stats.outliers_influence import variance_inflation_factor


def hausman(P, y, cols):
    fe = PanelOLS(P[y], P[cols], entity_effects=True).fit()
    re = RandomEffects(P[y], P[cols]).fit()
    b = fe.params - re.params.reindex(fe.params.index)
    V = fe.cov - re.cov.reindex(index=fe.params.index, columns=fe.params.index)
    H = float(b @ np.linalg.pinv(V) @ b)
    k = len(b)
    if H < 0:
        return np.nan, k, np.nan
    return H, k, 1 - st.chi2.cdf(H, k)


def wooldridge(P, y, cols):
    N = P.index.get_level_values(0).nunique()
    D = P[[y] + cols].groupby(level=0).diff().dropna()
    ed = (D[y] - D[cols] @ np.linalg.lstsq(D[cols].values, D[y].values, rcond=None)[0]).rename("ed")
    Z = pd.concat([ed, ed.groupby(level=0).shift(1).rename("lag")], axis=1).dropna()
    r = PooledOLS(Z["ed"], Z[["lag"]]).fit(cov_type="clustered", cluster_entity=True)
    rho = r.params["lag"]
    F = ((rho + 0.5) / r.std_errors["lag"]) ** 2
    return rho, F, N, 1 - st.f.cdf(F, 1, N - 1)


def modified_wald(e: pd.Series):
    g = e.groupby(level=0)
    N = g.ngroups
    s2 = g.apply(lambda s: (s ** 2).mean())
    Vi = g.apply(lambda s: ((s ** 2 - (s ** 2).mean()) ** 2).sum() / (len(s) * (len(s) - 1)))
    W = float((((s2 - s2.mean()) ** 2) / Vi).sum())
    return W, N, 1 - st.chi2.cdf(W, N)


def pesaran_cd(e: pd.Series, min_overlap: int = 3):
    R = e.unstack(0)
    ok = R.notna().astype(int)
    Tij = ok.T @ ok
    rho = R.corr(min_periods=min_overlap)
    iu = np.triu(np.ones(rho.shape, bool), 1) & (Tij.values >= min_overlap)
    CD = float((np.sqrt(Tij.values[iu]) * rho.values[iu]).sum() / np.sqrt(iu.sum()))
    return CD, np.abs(rho.values[iu]).mean(), int(iu.sum()), 2 * (1 - st.norm.cdf(abs(CD)))


def run_all(P, y, cols) -> pd.DataFrame:
    fe = PanelOLS(P[y], P[cols], entity_effects=True).fit()
    e = fe.resids
    rows = []
    fp = fe.f_pooled
    rows.append(["F-test poolability (FE vs pooled)", fp.stat, f"F({fp.df},{fp.df_denom})", fp.pval,
                 "H0: no firm effects"])
    H, k, p = hausman(P, y, cols)
    rows.append(["Hausman (FE vs RE)", H, f"chi2({k})", p,
                 "H0: RE consistent" if not np.isnan(H) else "Not computable (V_FE - V_RE not positive definite)"])
    rho, F, N, p = wooldridge(P, y, cols)
    rows.append([f"Wooldridge serial correlation (rho={rho:.3f})", F, f"F(1,{N-1})", p, "H0: no serial correlation"])
    W, N, p = modified_wald(e)
    rows.append(["Modified Wald (groupwise heteroskedasticity)", W, f"chi2({N})", p, "H0: equal variances across tickers"])
    CD, mabs, npairs, p = pesaran_cd(e)
    rows.append([f"Pesaran CD (mean|rho|={mabs:.3f}, {npairs} pairs)", CD, "N(0,1)", p, "H0: no cross-sectional dependence"])
    return pd.DataFrame(rows, columns=["Test", "Statistic", "Distribution", "p-value", "H0"])


def vif_table(X: pd.DataFrame) -> pd.DataFrame:
    """VIF on pooled data and on within (ticker-demeaned) data."""
    def v(M):
        M = sm.add_constant(M)
        return [variance_inflation_factor(M.values, i) for i in range(1, M.shape[1])]
    Xw = X - X.groupby(level=0).transform("mean")
    return pd.DataFrame({"VIF_pooled": v(X), "VIF_within": v(Xw)}, index=X.columns)
