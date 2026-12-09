r"""Aggregate the self-built Polyzos & Youssef (2025) crypto index onto the equity trading calendar.

The daily index return :math:`R_{m,t}=\sum_{i\in S_t} w_{i,t}R_{i,t}` (80% market-cap basket, daily
rebalancing, stablecoins included, weights from day-t market caps) is produced by
``crypto_index_collect.py`` (column ``R_cmi_80pct_daily``, calendar days, UTC close).

``MarketRet_Crypto`` for trading day :math:`d` = sum of :math:`R_{m,t}` over all calendar days after the
previous trading day up to and including :math:`d` (Monday = Sat + Sun + Mon), i.e. the difference of the
cumulated log return.
"""
from __future__ import annotations

import pandas as pd


def to_trading_days(r_day: pd.Series, trading_dates) -> pd.Series:
    """``r_day``: Series indexed by calendar date. Returns MarketRet_Crypto on ``trading_dates``."""
    cum = r_day.sort_index().cumsum()
    td = pd.DatetimeIndex(pd.to_datetime(trading_dates))
    return cum.reindex(td).diff().rename("MarketRet_Crypto")
