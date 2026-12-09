"""Step 5: run every specification and write the results workbook."""
from __future__ import annotations

import pandas as pd

from . import config as C
from . import diagnostics as D
from .models import DEFAULT_SPECS, estimation_sample, fit_fe, label

NOTES = [
    "Dependent variable: ln(TE) over a 7-day or 30-day trailing window. Firm (ticker) fixed effects.",
    "Spec A = without Corr; Spec B = with Corr. Headline t-statistics are clustered by ticker.",
    "Firm_Vol, Crypto_Vol, TokenEquityCov winsorized at 1%/99% on each estimation sample.",
    "PFE and TMO drop out (too few observations); the first k rows of each ticker are lost to the window.",
    "*** p<0.01, ** p<0.05, * p<0.10.",
    "Wooldridge, modified Wald and Pesaran CD are implemented from their formulas; use as diagnostics.",
    "Caution: TE^2 = Crypto_Vol^2 + Firm_Vol^2 - 2*Cov mechanically, so Vol/Cov coefficients are not independent causal effects.",
]


def stars(p):
    return "***" if p < .01 else "**" if p < .05 else "*" if p < .1 else ""


def run(df: pd.DataFrame, specs=DEFAULT_SPECS):
    """Fit all specs; return dict of DataFrames (one per output sheet)."""
    fits, detail, diag, vifs, desc, corr, nobs = {}, [], {}, {}, {}, {}, {}
    for s in specs:
        P = estimation_sample(df, s)
        r = fit_fe(P, s)
        cl, dk, un = r["cluster"], r["dk"], r["unadjusted"]
        fits[s.name] = cl
        detail.append(pd.DataFrame({
            "Model": s.name, "Variable": [label(c) for c in s.x], "Coef": cl.params.values,
            "SE_cluster": cl.std_errors.values, "t_cluster": cl.tstats.values, "p_cluster": cl.pvalues.values,
            "SE_DK": dk.std_errors.values, "t_DK": dk.tstats.values, "p_DK": dk.pvalues.values,
            "t_unadjusted": un.tstats.values}))
        diag[s.name] = D.run_all(P, s.y, s.x)
        v = D.vif_table(P[s.x]); v.index = [label(c) for c in v.index]; vifs[s.name] = v
        c = P[[s.y] + s.x].rename(columns=label)
        desc[s.name] = c.describe().T[["count", "mean", "std", "min", "25%", "50%", "75%", "max"]]
        corr[s.name] = c.corr()
        nobs[s.name] = P.groupby(level=0).size()
    detail = pd.concat(detail, ignore_index=True)

    side = pd.DataFrame(index=sum([[v, ""] for v in C.TABLE_ORDER], []), columns=list(fits))
    for j, name in enumerate(fits):
        d = detail[detail.Model == name].set_index("Variable")
        for i, v in enumerate(C.TABLE_ORDER):
            if v in d.index:
                side.iloc[2 * i, j] = f"{d.loc[v, 'Coef']:.4f}{stars(d.loc[v, 'p_cluster'])}"
                side.iloc[2 * i + 1, j] = f"({d.loc[v, 't_cluster']:.2f})"
    foot = pd.DataFrame({n: [f"{f.rsquared_within:.4f}", f.nobs, f.entity_info["total"], "Yes",
                             "Clustered by ticker (t in parentheses)"] for n, f in fits.items()},
                        index=["R2 within", "N", "Tickers", "Firm FE", "Std. errors"])
    return {
        "notes": pd.DataFrame({"Notes": NOTES}),
        "regression": pd.concat([side, foot]),
        "regression_detail": detail,
        "diagnostics": pd.concat(diag, names=["Model"]).reset_index(0),
        "vif": pd.concat(vifs, names=["Model", "Variable"]).reset_index(),
        "descriptive": desc,
        "correlation": corr,
        "obs_by_ticker": pd.DataFrame(nobs).fillna(0).astype(int),
    }


def write_excel(out: dict, path: str):
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        for sheet, obj in out.items():
            if isinstance(obj, dict):          # stacked blocks, one per model
                r = 0
                for n, d in obj.items():
                    d.to_excel(xw, sheet_name=sheet, startrow=r + 1)
                    xw.sheets[sheet].cell(row=r + 1, column=1, value=n)
                    r += len(d) + 4
            else:
                obj.to_excel(xw, sheet_name=sheet, index=sheet in ("regression", "obs_by_ticker"))
        for ws in xw.sheets.values():
            for col in ws.columns:
                ws.column_dimensions[col[0].column_letter].width = min(
                    48, max(10, max(len(str(c.value or "")) for c in col) + 2))
