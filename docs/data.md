# Data notes

## What is NOT in the repo
Raw and processed price/volume series from Yahoo Finance and CoinMarketCap (CMC) are **not committed**. Both providers restrict redistribution in their terms of use, and a public repo of full series could breach them. `data/raw/` is git-ignored. Only a 120-row sample (`data/sample/`) is included for a smoke test; delete it if you want zero redistribution risk. Keep the repo private unless you have checked the terms.
The data-api endpoints used by the collector are not an official CMC API; they can change or be blocked (they were blocked from some cloud hosts and from Bybit/Gate.io from Colab). For a public version, prefer the official CMC API with your own key and keep the key in an environment variable, never in code (none is used today).

## Re-creating the data
1. `src/tracking_error/collect.py` downloads stock (Yahoo) and token (CMC id found by symbol `{TICKER}X`) data per ticker.
2. `scripts/build_panels.py` applies the exclusion rules to produce panels A and B.
3. `Market_variable.xlsx` (sheet `variable`, columns `date, MarketRet_SP500, MarketRet_Crypto, VIX, GEPU, FearGreed`) is assembled manually from FRED (S&P 500, VIX), policyuncertainty.com (GEPU, monthly), CMC Fear & Greed and a crypto-market return series. `MarketRet_Crypto` is the **self-built Polyzos & Youssef (2025) crypto market index**. `src/tracking_error/crypto_index_collect.py downloads CMC daily top-200 snapshots (30 Jun 2025 - 31 Mar 2026, UTC close), selects the smallest basket reaching 80% of total market cap (stablecoins and wrapped tokens kept, only flagged), uses day-t market-cap weights, daily rebalancing, log returns. `scripts/build_crypto_index.py` then sums calendar-day returns onto the equity trading calendar (Monday = Sat+Sun+Mon).
   Total market cap alignment: the CMC total-market-cap row stamped D+1 00:00Z is the close of day D.

## Conventions
* Token price = CMC hourly candle opening 16:00 ET (closing 17:00 ET), DST handled via `America/New_York`.
* Token volume = CMC 24h rolling USD volume at that candle (not cumulated).
* Stock close = Yahoo unadjusted close; split factors re-applied. Manual fixes (`stock_factor_manual.csv`, written in the Colab notebook): AZN x0.5 from 2026-02-02 (token still tracks ADR price); NFLX: skip automatic split (token price already post-split).

## Exclusion rules (panel A/B)
| Rule | Days |
|---|---|
| price glitch (CRWD 2026-02-02 token price ~1.1m USD) | 2 |
| token volume = 0 (GME 72, MSFT 13, UNH 1) | 86 |
| NFLX 2025-11-25/26 frozen token price | 2 |

The return on the day after an excluded day is set to missing. Panel B keeps only dates inside each ticker's Appendix A window.

## Split events
Stock splits inside the sample: HON (30 Oct 2025), NFLX (17 Nov 2025, 10:1), CMCSA (5 Jan 2026), AZN (2 Feb 2026). CMCSA still shows an unexplained +5–6% gap from 8 Jan 2026.
