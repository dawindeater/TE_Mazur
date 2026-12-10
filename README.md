# Tokenized stocks and tracking errors — a replication on 50 stock–xStock pairs

Independent replication of the empirical design in Mazur & Polyzos (2026), *"Tokenized stocks and tracking errors"* (Finance Research Letters), using data I collected myself for **50 equity / xStock pairs, July 2025 – March 2026**.
This is a student replication, not the authors' code or data.

> **Status.** Several known weaknesses are listed honestly in [Limitations](#limitations). Raw market data is **not** included (terms of use), see [Data](#data).

## Research question

How closely does a tokenized stock (an xStock traded on-chain) track the price of its underlying share, and which factors explain variation in the tracking error?

## Key findings

![AAPL token vs stock](figures/01_price_AAPL.png)

1. **Tokens track closely, with a small premium.** 65% of pair-days deviate by less than ±0.5% (median ≈ 0.1%), and tokens trade above the stock on 63% of days. Large gaps are concentrated in a few tickers (CMCSA alone accounts for 55 of the 78 days above +5%).
2. **The apparent worsening over time is mostly a sample effect.** The all-ticker median deviation rises from 0.1% to 0.6%, but for the 11 tokens listed from the start it only reaches about 0.2–0.25%. Later-listed, less liquid tokens pull the median up.
3. **Tracking error rises in risk-off markets.** Median TE correlates 0.60 with VIX and −0.66 with crypto Fear & Greed. Fear & Greed stays significant in every regression specification.
4. **Co-movement matters more than volatility.** ln(TE) correlates −0.62 with the token–stock correlation and 0.39 with token volatility (partly mechanical, see the note under Main results).

![TE vs market conditions](figures/04_te_vs_market.png)

All charts and their interpretation: [`docs/visualization.md`](docs/visualization.md).

## Data

| Block | Source | Notes |
|---|---|---|
| Stock close and volume | Yahoo Finance (`yfinance`), **unadjusted** close, split events un-adjusted | US trading days |
| Token price and volume | CoinMarketCap data-api, hourly candles | price = candle opening 16:00 ET (closing 17:00 ET); volume = CMC 24h rolling USD volume at that candle |
| Market controls | S&P 500 and VIX (FRED), Global EPU, CMC Fear & Greed, crypto market return | `Market_variable.xlsx`, one row per date |

Final analysis panel (panel B): 5,865 pair-days, 50 tickers, restricted to each ticker's window in Appendix A of the paper. The regressions use 48 tickers (PFE and TMO have too few observations). Details, exclusion rules and licensing caveats are in [`docs/data.md`](docs/data.md).

## Method

Let $r^{S}_{i,t}$ and $r^{T}_{i,t}$ be daily log returns of the stock and its token for pair $i$ on day $t$.

**Tracking difference and tracking error** (trailing window of $k\in\{7,30\}$ days):

$$d_{i,t}=r^{T}_{i,t}-r^{S}_{i,t},\qquad TE^{(k)}_{i,t}=\operatorname{sd}_k\!\big(d_{i,t}\big)$$

**Explanatory variables** (same window $k$): `Firm_Vol` $=\operatorname{sd}_k(r^S)$, `Crypto_Vol` $=\operatorname{sd}_k(r^T)$, `Firm_Liq` $=\ln \overline{V}^{S}_k$, `Crypto_Liq` $=\ln \overline{V}^{T}_k$, `TokenEquityCov` $=\operatorname{cov}_k(r^S,r^T)$ and

$$\text{Corr}_{i,t}=\frac{\operatorname{cov}_k(r^S,r^T)}{\operatorname{sd}_k(r^S)\,\operatorname{sd}_k(r^T)}$$

**Firm fixed-effects panel regression:**

$$\ln TE^{(k)}_{i,t}=\alpha_i+\beta^{\prime}X^{(k)}_{i,t}+\gamma^{\prime}M_t+\varepsilon_{i,t}$$

where $M_t$ = S&P 500 return, crypto-market return (self-built Polyzos–Youssef index: top-80%-of-market-cap basket, daily rebalanced), VIX, GEPU and Fear & Greed. *Spec A* excludes `Corr`, *Spec B* includes it. Headline standard errors are clustered by ticker; Driscoll–Kraay (Bartlett kernel, bandwidth 5) and unadjusted errors are reported alongside. `Firm_Vol`, `Crypto_Vol` and `TokenEquityCov` are winsorized at 1%/99%.

**Diagnostics:** F-test of poolability, Hausman (FE vs RE), Wooldridge serial-correlation test, modified Wald test for groupwise heteroskedasticity, Pesaran CD test, and VIF (pooled and within).

## Main results

Dependent variable $\ln TE^{(k)}$, firm FE, $t$-statistics clustered by ticker in parentheses (`*** p<0.01, ** p<0.05, * p<0.10`). Full output: [`results/`](results/).

| | 7d, Spec A | 7d, Spec B | 30d, Spec B |
|---|---|---|---|
| Firm_Vol | 12.09* (1.76) | 11.10** (2.24) | 31.43*** (4.76) |
| Crypto_Vol | 55.90*** (12.45) | 42.61*** (11.54) | 43.51*** (7.07) |
| TokenEquityCov | −679.63*** (−6.18) | −417.45*** (−6.29) | −575.69*** (−8.49) |
| Firm_Liq | 0.171 (1.43) | 0.142* (1.71) | 0.013 (0.06) |
| Crypto_Liq | −0.036 (−1.51) | −0.032* (−1.73) | −0.045 (−1.46) |
| Corr | – | −1.757*** (−11.74) | −3.313*** (−15.01) |
| FearGreed | −0.011*** (−5.74) | −0.009*** (−5.80) | −0.005** (−2.07) |
| R² within | 0.393 | 0.603 | 0.758 |
| N / tickers | 5,514 / 48 | 5,514 / 48 | 4,410 / 48 |

Takeaways: tracking error rises with token volatility, falls with the stock–token covariance and correlation, and is weakly related to liquidity once firm effects are absorbed. Residual tests reject homoskedasticity, no serial correlation and cross-sectional independence in all specifications, which is why clustered and Driscoll–Kraay errors are shown side by side.

> **Do not read individual coefficients as independent effects.** By construction $TE^2=\sigma_T^2+\sigma_S^2-2\,\operatorname{cov}(r^S,r^T)$ over the same window, so $\ln TE$ is mechanically related to `Crypto_Vol`, `Firm_Vol` and `TokenEquityCov` (and `Corr`). The high R² partly reflects that identity. A unit test checks this identity.

## Repository layout

```
src/tracking_error/
  collect.py       data collection (Yahoo + CMC), ported unchanged from the Colab notebook
  crypto_index_collect.py  daily crypto market index (Polyzos & Youssef style), top-200 CMC snapshots
  crypto_index.py  index returns aggregated onto the equity trading calendar
  panel.py         exclusion rules -> panel A / panel B
  variables.py     returns, rolling variables, ln(TE), merge with market controls
  models.py        FE specifications, winsorization, covariance estimators
  diagnostics.py   Hausman, Wooldridge, modified Wald, Pesaran CD, VIF
  report.py        runs all specs, writes the results workbook
scripts/           run_pipeline.py, build_panels.py, build_crypto_index.py
notebooks/         the two original notebooks (outputs stripped) for provenance,
                   plus visualize_TE_Mazur.ipynb (charts, run on Colab)
results/           result tables (xlsx)
figures/           charts used in this README and docs/visualization.md
data/sample/       tiny sample (3 tickers x 40 rows) for a smoke test
docs/              data notes, chart interpretation (visualization.md)
tests/             unit tests
```

## How to run

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 1) Collect data (optional; ~minutes; needs internet, no API key). Outputs go to data/raw/ (git-ignored)
python src/tracking_error/collect.py --no-cex --out data/raw/collector_output
python scripts/build_panels.py --raw data/raw/collector_output/panel_pairs_daily.csv \
       --summary data/raw/collector_output/_summary.csv --out data/raw

# 2) Regressions: needs data/raw/panel_final_B_paper_window.csv and data/raw/Market_variable.xlsx
python scripts/run_pipeline.py
pytest -q

# 3) Charts: open notebooks/visualize_TE_Mazur.ipynb in Colab, upload the input files it lists, Run all
```

Re-collecting will not give identical numbers: CMC and Yahoo history can change, and the collector needed manual split fixes (`docs/data.md`). Market controls (`Market_variable.xlsx`) are assembled from FRED, policyuncertainty.com and CMC; the assembly step was done by hand in Excel and has no script yet.

## Limitations

1. **Mechanical link of $\ln TE$ with Vol/Cov** (above). The regression is better read as a decomposition than as causal evidence.
2. **Short, uneven panel.** 7-day and 30-day windows overlap heavily, so observations are strongly autocorrelated. 23 tickers have fewer observations than in the paper because CMC history starts 18 Sep / 23 Oct 2025 and the paper's token source (TradingView/Bloomberg) was not available to me.
3. **One token price per day (17:00 ET)** vs the stock close at 16:00 ET, so part of the "tracking difference" is timing, not mispricing.
4. **Units differ:** stock volume is in shares, token volume in USD. Fixed effects absorb the level, but `Firm_Liq` and `Crypto_Liq` are not comparable in magnitude.
5. **Hausman test:** it favours FE in Spec A and B (7d) but is not computable in the 30d model (the covariance difference is not positive definite). I use FE throughout and do not claim RE is rejected there.
6. **Residual diagnostics reject** serial correlation, heteroskedasticity and cross-sectional dependence everywhere. With $N=48$ clusters, clustered errors are acceptable but not conservative. Wooldridge, modified Wald and Pesaran CD are my own implementations from textbook formulas, not validated against Stata `xtserial`/`xttest3`/`xtcsd`.
7. **Cross-sectional (Hansen-type) part of the paper is not replicated:** no code exists for it yet.
8. **Data caveats:** CMCSA token/stock gap of +5–6% from 8 Jan 2026 is unexplained (kept, flagged). Six returns span an excluded day (CRWD 1, MSFT 4, NFLX 1) because the original workbook differenced consecutive panel rows; `--respect-exclusion-gaps` gives the stricter alternative but was not part of the headline results.
9. **Look-ahead in winsorization:** the 1%/99% cut-offs use the full estimation sample.

## References

Mazur, M., & Polyzos, E. (2026). Tokenized stocks and tracking errors. *Finance Research Letters*.
Polyzos, E., & Youssef, M. (2025). Crypto market index, SSRN 5290272.

## License

Code: MIT (see `LICENSE`). Data are not covered by this license and are not redistributed.
