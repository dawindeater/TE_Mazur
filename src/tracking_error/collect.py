# NOTE: ported unchanged from cell 2 of notebooks/collect_50_pairs_colab.ipynb (Colab %%writefile line removed).
# Uses public endpoints only (Yahoo via yfinance, CoinMarketCap data-api); no API key. See docs/data.md for terms-of-use caveats.
"""
Thu thap du lieu 50 cap co phieu - tokenized stock (xStocks, token = ma + "X")
theo thiet ke Mazur & Polyzos (2026) "Tokenized stocks and tracking errors" (6.pdf, Appendix A).
Tham so hoa tu collect_tsla_tslax.py (ban da chay 13/11/2026).

Quy uoc (giong TSLA/TSLAx, Phong chot 13-14/11/2026):
  - Co phieu: Yahoo (yfinance) close CHUA dieu chinh + volume (co phieu), ngay giao dich My.
  - Token (nguon chinh): CMC data-api v3.1 historical, nen 1h.
      P_token  = close cua nen MO luc 16:00 ET (dong 17:00 ET); tz America/New_York tu xu ly DST.
      Volume_token = volume 24h cuon chieu (USD, tong cac san) tai chinh nen do, KHONG cong don.
  - Bybit (spot {T}XUSDT) va Gate.io ({T}X_USDT) 1h: chi de doi chieu gia 17:00 ET.
  - Du lieu thi truong chung (S&P, VIX, GEPU, Fear&Greed, crypto) da co o thu muc tsla-tslax, KHONG tai lai.

Chay:
  pip install pandas requests yfinance openpyxl
  python collect_50_pairs.py --probe-ids          # buoc 1: chi tim + kiem tra id CMC, ghi cmc_ids.csv
  python collect_50_pairs.py                      # buoc 2: thu thap tat ca (bo qua ma da co file, dung --force de tai lai)
  python collect_50_pairs.py --tickers AAPL NVDA  # chi vai ma
  python collect_50_pairs.py --start 2025-07-01 --end 2026-03-31 --no-cex

Id CMC: tu tim theo ky hieu {T}X va ten chua "xStock", roi goi thu API lich su de xac nhan.
Neu tu dong khong tim duoc, dien tay vao cmc_ids_manual.csv (cot ticker,cmc_id) - script van kiem tra lai id do.
Ma nao khong tim duoc / khong co du lieu -> ghi FAIL/NOT_FOUND trong log, KHONG dien so lieu.
"""
import argparse, io, json, sys, time, datetime as dt
from pathlib import Path
import requests
import pandas as pd

HERE = Path(__file__).resolve().parent
UA = {"User-Agent": "Mozilla/5.0 (research data download)", "Accept": "application/json"}

# Appendix A cua 6.pdf: ticker -> (ngay bat dau, ngay ket thuc, so quan sat) de doi chieu
APPX = {
 "ABBV": ("2025-07-30", "2026-03-31", 168), "ABT": ("2025-08-04", "2026-03-31", 165),
 "ACN": ("2025-07-31", "2026-03-31", 159), "GOOGL": ("2025-07-03", "2026-03-31", 187),
 "AMZN": ("2025-07-08", "2026-03-31", 185), "AAPL": ("2025-07-02", "2026-03-31", 188),
 "AZN": ("2025-07-30", "2026-03-31", 166), "BAC": ("2026-01-09", "2026-03-31", 56),
 "AVGO": ("2025-08-01", "2026-03-31", 145), "CVX": ("2025-12-10", "2026-03-31", 75),
 "CRCL": ("2025-07-02", "2026-03-31", 188), "CSCO": ("2025-07-28", "2026-03-31", 159),
 "KO": ("2025-07-31", "2026-03-31", 151), "COIN": ("2025-07-02", "2026-03-31", 188),
 "CMCSA": ("2025-07-29", "2026-03-31", 156), "CRWD": ("2025-07-31", "2026-03-31", 158),
 "DHR": ("2025-08-01", "2026-03-31", 159), "LLY": ("2025-07-29", "2026-03-31", 164),
 "XOM": ("2026-01-09", "2026-03-31", 56), "GME": ("2025-09-09", "2026-03-31", 141),
 "GS": ("2025-12-22", "2026-03-31", 68), "HD": ("2025-07-31", "2026-03-31", 161),
 "HON": ("2025-07-28", "2026-03-31", 168), "INTC": ("2025-09-15", "2026-03-31", 137),
 "IBM": ("2025-12-01", "2026-03-31", 83), "JPM": ("2025-12-10", "2026-03-31", 76),
 "JNJ": ("2026-01-15", "2026-03-31", 52), "LIN": ("2025-12-23", "2026-03-31", 67),
 "MRVL": ("2025-12-01", "2026-03-31", 83), "MA": ("2025-11-07", "2026-01-28", 54),
 "MCD": ("2025-07-08", "2026-03-31", 185), "MRK": ("2026-01-15", "2026-03-31", 52),
 "META": ("2025-09-04", "2026-03-31", 144), "MSFT": ("2025-09-04", "2026-03-31", 144),
 "NVDA": ("2025-07-02", "2026-03-31", 188), "NFLX": ("2025-07-31", "2026-03-31", 149),
 "NVO": ("2026-01-16", "2026-03-31", 51), "ORCL": ("2025-09-15", "2026-03-31", 137),
 "PLTR": ("2025-09-04", "2026-03-31", 144), "PEP": ("2025-07-29", "2026-03-31", 163),
 "PFE": ("2026-03-23", "2026-03-31", 7), "PM": ("2025-07-02", "2026-03-31", 185),
 "PG": ("2025-12-09", "2026-03-31", 77), "HOOD": ("2025-07-03", "2026-03-31", 187),
 "CRM": ("2025-12-22", "2026-03-31", 68), "MSTR": ("2025-07-08", "2026-03-31", 185),
 "TSLA": ("2025-07-03", "2026-03-31", 187), "TMO": ("2026-03-20", "2026-03-31", 8),
 "UNH": ("2025-07-30", "2026-03-31", 161), "V": ("2025-09-09", "2026-03-31", 141),
}
TICKERS = list(APPX)  # 50 ma (gom TSLA de panel day du va lam moc kiem tra: TSLAx phai ra id 37004)
KNOWN_IDS = {"TSLA": 37004}  # da xac nhan 13/11/2026

LOGROWS = []


def log(ticker, step, status, rows=0, note=""):
    LOGROWS.append(dict(ticker=ticker, step=step, status=status, rows=rows, note=str(note)[:400],
                        run_at=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")))
    print(f"[{status}] {ticker:6s} {step}: {rows} {note}"[:220], flush=True)


class Blocked(Exception):
    """Server tra 403/451 hoac khong phai JSON (thuong la chan IP/vung) -> khong retry."""


def get_json(url, tries=5, pause=1.0):
    """GET co retry + backoff cho loi mang, 429, 5xx. 403/451/khong-phai-JSON -> bao Blocked ngay."""
    last = None
    for k in range(tries):
        try:
            r = requests.get(url, headers=UA, timeout=40)
            if r.status_code == 429 or r.status_code >= 500:
                last = f"HTTP {r.status_code}"
                time.sleep(pause * 2 ** k + 2)
                continue
            try:
                return r.json()
            except ValueError:
                raise Blocked(f"HTTP {r.status_code}, khong phai JSON (co the bi chan IP/vung): {url[:100]}")
        except Blocked:
            raise
        except Exception as e:  # noqa
            last = repr(e)
            time.sleep(pause * 2 ** k)
    raise RuntimeError(f"het {tries} lan thu: {last} | {url[:120]}")


def ts(d):
    return int(pd.Timestamp(d, tz="UTC").timestamp())


# ------------------------------------------------------------------ 1. tim id CMC
def cmc_candidates():
    """Tra ve DataFrame id,name,symbol,slug cua toan bo coin tren CMC. Thu lan luot nhieu nguon."""
    errs = []
    # (a) map day du (dung tren web CMC)
    try:
        rows, start = [], 1
        while True:
            j = get_json("https://api.coinmarketcap.com/data-api/v3/map/all"
                         f"?listing_status=active,inactive,untracked&start={start}&limit=5000")
            lst = (j.get("data") or {}).get("cryptoCurrencyMap") or []
            rows += lst
            if len(lst) < 5000:
                break
            start += 5000
            time.sleep(0.5)
        if rows:
            df = pd.DataFrame(rows)[["id", "name", "symbol", "slug"]]
            return df, "data-api/v3/map/all"
        errs.append("map/all rong")
    except Exception as e:
        errs.append(f"map/all: {e!r}")
    # (b) file tinh cua CMC
    try:
        j = get_json("https://s3.coinmarketcap.com/generated/core/crypto/cryptos.json")
        f = j["fields"]
        df = pd.DataFrame(j["values"], columns=f)[["id", "name", "symbol", "slug"]]
        return df, "s3 cryptos.json"
    except Exception as e:
        errs.append(f"s3 cryptos.json: {e!r}")
    raise RuntimeError(" ; ".join(errs))


def cmc_verify(cid):
    """Goi historical 1 ngay de xac nhan id ton tai; tra ve (symbol, name, so nen) hoac raise."""
    now = int(time.time())
    j = get_json("https://api.coinmarketcap.com/data-api/v3.1/cryptocurrency/historical"
                 f"?id={cid}&convertId=2781&timeStart={now - 3 * 86400}&timeEnd={now}&interval=1h")
    d = j.get("data") if isinstance(j.get("data"), dict) else None
    if not d:
        raise RuntimeError(str(j)[:200])
    return d.get("symbol"), d.get("name"), len(d.get("quotes") or [])


def find_ids(tickers):
    path = HERE / "cmc_ids.csv"
    manual = {}
    mp = HERE / "cmc_ids_manual.csv"
    if mp.exists():
        manual = {r.ticker: int(r.cmc_id) for r in pd.read_csv(mp).itertuples() if pd.notna(r.cmc_id)}
    try:
        allc, src = cmc_candidates()
        log("*", "CMC map", "OK", len(allc), src)
    except Exception as e:
        allc, src = None, None
        log("*", "CMC map", "FAIL", 0, e)
    out = []
    for t in tickers:
        sym = t + "X"
        rec = dict(ticker=t, token=sym, cmc_id=None, cmc_name=None, cmc_slug=None, how="", n_candidates=0,
                   verify="", note="")
        cands = pd.DataFrame()
        if t in manual:
            rec.update(cmc_id=manual[t], how="manual")
        elif allc is not None:
            c = allc[allc["symbol"].str.upper() == sym.upper()]
            rec["n_candidates"] = len(c)
            cands = c[c["name"].str.contains("xstock", case=False, na=False)]
            if len(cands) == 1:
                r = cands.iloc[0]
                rec.update(cmc_id=int(r.id), cmc_name=r["name"], cmc_slug=r.slug, how=src)
            elif len(cands) > 1:
                rec["note"] = "nhieu ung vien xStock: " + "; ".join(f"{a}|{b}" for a, b in zip(cands.id, cands.name))
            else:
                rec["note"] = ("co ky hieu nhung ten khong co 'xStock': " +
                               "; ".join(f"{a}|{b}" for a, b in zip(c.id, c.name))) if len(c) else "khong co ky hieu"
        if rec["cmc_id"] is None and t in KNOWN_IDS:
            rec.update(cmc_id=KNOWN_IDS[t], how="known(13/11)")
        if rec["cmc_id"] is not None:
            try:
                s, n, k = cmc_verify(rec["cmc_id"])
                ok = (s or "").upper() == sym.upper()
                rec["verify"] = "OK" if ok else "SAI_KY_HIEU"
                rec["note"] = (rec["note"] + f" | historical tra ve symbol={s}, name={n}, {k} nen/3 ngay").strip(" |")
                rec["cmc_name"] = rec["cmc_name"] or n
                if not ok:
                    rec["cmc_id"] = None
            except Exception as e:
                rec["verify"] = "FAIL"
                rec["note"] += f" | verify loi: {e!r}"
                rec["cmc_id"] = None
            time.sleep(0.4)
        log(t, "CMC id", "OK" if rec["cmc_id"] else "NOT_FOUND", 0, f"id={rec['cmc_id']} {rec['note']}")
        out.append(rec)
    df = pd.DataFrame(out)
    old = pd.read_csv(path) if path.exists() else None
    if old is not None:  # giu ket qua cu cho ma khong chay lai
        df = pd.concat([old[~old.ticker.isin(df.ticker)], df])
    df.to_csv(path, index=False)
    if "TSLA" in tickers:
        tid = df.loc[df.ticker == "TSLA", "cmc_id"].iloc[0]
        log("TSLA", "Kiem tra moc id", "OK" if tid == 37004 else "CANH_BAO", 0, f"TSLAx id={tid}, ky vong 37004")
    return df


# ------------------------------------------------------------------ 2. co phieu (Yahoo)
def stock_yahoo(t, start, end, odir):
    import yfinance as yf
    end_plus = (pd.Timestamp(end) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    last = None
    for k in range(4):
        try:
            df = yf.download(t, start=start, end=end_plus, auto_adjust=False, actions=True,
                             progress=False, threads=False)
            if df is None or df.empty:
                raise RuntimeError("yfinance tra ve rong")
            break
        except Exception as e:
            last = e
            time.sleep(3 * 2 ** k)
    else:
        raise RuntimeError(repr(last))
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df = df.reset_index().rename(columns=str.lower)
    df["date"] = pd.to_datetime(df["date"]).dt.date
    keep = [c for c in ["date", "open", "high", "low", "close", "adj close", "volume", "dividends", "stock splits"]
            if c in df.columns]
    df = df[keep]
    df.to_csv(odir / f"{t}_stock_yahoo.csv", index=False)
    return df


# ------------------------------------------------------------------ 2b. un-adjust split cho gia co phieu
# Yahoo luon chia lai gia/volume LICH SU theo moi split (ke ca split xay ra SAU khi token ra mat), nen "close chua dieu chinh"
# cua yfinance van la gia da dieu chinh split. Token CMC thi niem yet theo gia thuc luc do -> phai nhan nguoc.
# Quy tac: gia_chua_dc(ngay d) = close_yahoo(d) * tich(ty le cac split co ngay split > d); volume chia cho cung he so.
def get_splits(t, odir, force):
    f = odir / f"{t}_splits.csv"
    if f.exists() and not force:
        d = pd.read_csv(f)
        d["date"] = pd.to_datetime(d["date"]).dt.date
        return d
    import yfinance as yf
    sp = yf.Ticker(t).splits
    d = pd.DataFrame({"date": [pd.Timestamp(i).tz_localize(None).date() if pd.Timestamp(i).tzinfo is None
                               else pd.Timestamp(i).tz_convert("America/New_York").tz_localize(None).date()
                               for i in sp.index], "ratio": [float(x) for x in sp.values]})
    d.to_csv(f, index=False)
    return d


def load_manual_factors():
    """stock_factor_manual.csv (cung thu muc script). Cot: ticker, factor, from_date, until_date, skip_auto_split
      - factor (tuy chon): he so nhan vao gia co phieu (volume chia cho he so) cho ngay d thoa from_date <= d < until_date;
        from_date/until_date de trong = khong gioi han.
      - skip_auto_split = 1: BO QUA viec nhan nguoc split cua Yahoo cho ma nay (dung khi CMC da tu dieu chinh split cho token).
    Vi du: AZN,0.5,2026-02-02,,   (token van theo gia ADR sau ngay Yahoo doi ty le)
           NFLX,,,,1               (gia token truoc split da o thang gia sau split)"""
    f = HERE / "stock_factor_manual.csv"
    if not f.exists():
        return []
    d = pd.read_csv(f)
    out = []
    def dt_(v):
        return pd.Timestamp(v).date() if pd.notna(v) and str(v).strip() else None
    for r in d.to_dict("records"):
        fac = r.get("factor")
        out.append(dict(ticker=str(r["ticker"]).upper(), factor=float(fac) if pd.notna(fac) and str(fac).strip() else 1.0,
                        from_date=dt_(r.get("from_date")), until_date=dt_(r.get("until_date")),
                        skip_auto=bool(pd.notna(r.get("skip_auto_split")) and int(r.get("skip_auto_split")) == 1)))
    return out


def split_factor(t, st, odir, force):
    sp = get_splits(t, odir, force)
    man = [m for m in load_manual_factors() if m["ticker"] == t]
    skip = any(m["skip_auto"] for m in man)
    fac = pd.Series(1.0, index=st.index)
    if not skip:
        for d, r in zip(sp.date, sp.ratio):
            fac[st["date"] < d] *= r
    for m in man:
        mask = pd.Series(True, index=st.index)
        if m["from_date"]:
            mask &= st["date"] >= m["from_date"]
        if m["until_date"]:
            mask &= st["date"] < m["until_date"]
        fac[mask] *= m["factor"]
    return fac, sp, skip


# ------------------------------------------------------------------ 3. token (CMC 1h)
def token_cmc(t, cid, start, end, odir):
    rows, s, cur = [], ts(start), ts(end) + 86400 * 2
    while cur > s:
        j = get_json("https://api.coinmarketcap.com/data-api/v3.1/cryptocurrency/historical"
                     f"?id={cid}&convertId=2781&timeStart={s}&timeEnd={cur}&interval=1h")
        q = j.get("data", {}).get("quotes") if isinstance(j.get("data"), dict) else None
        if not q:
            if rows:
                break  # da lui ve truoc ngay token bat dau giao dich
            raise RuntimeError("khong co nen: " + str(j)[:200])
        for x in q:
            qq = x["quote"]
            rows.append({"time_open": x["timeOpen"], "open": qq["open"], "high": qq["high"], "low": qq["low"],
                         "close": qq["close"], "volume_24h_usd": qq["volume"], "market_cap": qq.get("marketCap")})
        first = int(pd.Timestamp(q[0]["timeOpen"]).timestamp())
        if first >= cur:
            break
        cur = first - 1
        time.sleep(0.6)
    df = pd.DataFrame(rows)
    df["open_time_utc"] = pd.to_datetime(df["time_open"], utc=True)
    df = df.drop_duplicates("open_time_utc").sort_values("open_time_utc")
    df = df[df["open_time_utc"] >= pd.Timestamp(start, tz="UTC")]
    df["open_time_et"] = df["open_time_utc"].dt.tz_convert("America/New_York")
    df.drop(columns="time_open").to_csv(odir / f"{t}X_hourly_cmc.csv", index=False)
    d = df.copy()
    d["date"] = d["open_time_et"].dt.date
    p = d[d["open_time_et"].dt.hour == 16][["date", "close", "volume_24h_usd"]].rename(
        columns={"close": "price_1700_et", "volume_24h_usd": "volume_24h_usd_at_1700_et"})
    n = d.groupby("date").size().rename("n_hours").reset_index()
    daily = n.merge(p, on="date", how="left")
    daily.to_csv(odir / f"{t}X_daily_cmc.csv", index=False)
    return df, daily


# ------------------------------------------------------------------ 4. doi chieu Bybit / Gate.io
def cex_hourly_bybit(t, start, end):
    frames, cur, e = [], ts(start) * 1000, (ts(end) + 86400 * 2) * 1000
    step = 3600 * 1000 * 1000
    while cur < e:
        to = min(cur + step - 1, e)
        j = get_json("https://api.bybit.com/v5/market/kline?category=spot"
                     f"&symbol={t}XUSDT&interval=60&start={cur}&end={to}&limit=1000")
        if j.get("retCode") != 0:
            raise RuntimeError(str(j)[:200])
        if j["result"]["list"]:
            frames.append(pd.DataFrame(j["result"]["list"],
                                       columns=["t_ms", "open", "high", "low", "close", "base_volume", "quote_volume"]))
        cur = to + 1
        time.sleep(0.3)
    if not frames:
        raise RuntimeError("Bybit khong co nen (cap co the khong niem yet)")
    df = pd.concat(frames)
    df["t"] = df["t_ms"].astype("int64") // 1000
    df["close"] = df["close"].astype(float)
    return df[["t", "close"]].drop_duplicates("t")


def cex_hourly_gate(t, start, end):
    frames, s, e = [], ts(start), ts(end) + 86400 * 2
    earliest = (int(time.time()) // 3600 - 9990) * 3600  # Gate.io chi cho 10000 nen gan nhat
    s = max(s, earliest)
    if s >= e:
        raise RuntimeError("ngoai gioi han 10000 nen cua Gate.io")
    cur = s
    while cur < e:
        to = min(cur + 3600 * 900, e)
        data = get_json("https://api.gateio.ws/api/v4/spot/candlesticks"
                        f"?currency_pair={t}X_USDT&interval=1h&from={cur}&to={to}")
        if isinstance(data, dict):
            raise RuntimeError(str(data)[:200])
        if data:
            frames.append(pd.DataFrame([r[:3] for r in data], columns=["t", "quote_volume", "close"]))
        cur = to
        time.sleep(0.3)
    if not frames:
        raise RuntimeError("Gate.io khong co nen")
    df = pd.concat(frames)
    df["t"] = df["t"].astype(int)
    df["close"] = df["close"].astype(float)
    return df[["t", "close"]].drop_duplicates("t")


def p1700(h):
    et = pd.to_datetime(h["t"], unit="s", utc=True).dt.tz_convert("America/New_York")
    x = h.assign(date=et.dt.date, hr=et.dt.hour)
    return x[x.hr == 16][["date", "close"]]


# ------------------------------------------------------------------ 5. mot cap
def one_pair(t, cid, a):
    odir = a.out / t
    odir.mkdir(parents=True, exist_ok=True)
    s = dict(ticker=t, token=t + "X", cmc_id=cid)
    # co phieu
    try:
        f = odir / f"{t}_stock_yahoo.csv"
        st = pd.read_csv(f, parse_dates=["date"]) if (f.exists() and not a.force) else stock_yahoo(t, a.start, a.end, odir)
        st["date"] = pd.to_datetime(st["date"]).dt.date
        s["stock_rows"] = len(st)
        try:
            fac, sp, skip_auto = split_factor(t, st, odir, a.force)
            st["split_factor"] = fac.values
            s["split_events"] = "; ".join(f"{d}:x{r:g}" for d, r in zip(sp.date, sp.ratio))
            s["manual_override"] = ("skip_auto_split " if skip_auto else "") + (
                "manual_factor" if any(x["ticker"] == t for x in load_manual_factors()) else "")
            s["split_factor_max"] = float(fac.max())
            s["split_factor_min"] = float(fac.min())
            log(t, "Split co phieu", "OK", len(sp), s["split_events"] or "khong co split")
        except Exception as e:
            st["split_factor"] = 1.0
            s["split_events"] = "LOI_LAY_SPLIT"
            log(t, "Split co phieu", "FAIL", 0, e)
        sp = st[st.get("stock splits", pd.Series(0, index=st.index)).fillna(0) > 0] if "stock splits" in st else []
        s["stock_splits"] = "; ".join(f"{r.date}:{r._asdict().get('_9', '')}" for r in sp.itertuples()) if len(sp) else ""
        log(t, "Yahoo co phieu", "OK", len(st), f"{st.date.min()} -> {st.date.max()}")
    except Exception as e:
        st = None
        log(t, "Yahoo co phieu", "FAIL", 0, e)
    # token CMC
    tok = None
    if cid:
        try:
            f = odir / f"{t}X_daily_cmc.csv"
            if f.exists() and not a.force:
                tok = pd.read_csv(f, parse_dates=["date"])
                tok["date"] = tok["date"].dt.date
                note = "doc lai file da co"
            else:
                h, tok = token_cmc(t, cid, a.start, a.end, odir)
                note = f"nen dau tien {h.open_time_utc.iloc[0]}"
            s["token_first_day_et"] = str(tok.date.min())
            s["token_days"] = len(tok)
            s["days_n_hours_lt24"] = int((tok.n_hours < 24).sum())
            s["days_no_1700_candle"] = int(tok.price_1700_et.isna().sum())
            s["days_vol0"] = int((tok.volume_24h_usd_at_1700_et.fillna(0) <= 0).sum())
            log(t, "CMC token 1h", "OK", len(tok), note)
        except Exception as e:
            log(t, "CMC token 1h", "FAIL", 0, e)
    else:
        log(t, "CMC token 1h", "SKIP", 0, "khong co id CMC da xac nhan")
    # ghep cap (chi giu ngay giao dich My co ca 2 gia)
    if st is not None and tok is not None:
        st = st.assign(close_yahoo=st["close"], close=st["close"] * st["split_factor"],
                       volume=st["volume"] / st["split_factor"])
        m = st[["date", "close", "volume", "close_yahoo", "split_factor"]].rename(
            columns={"close": "stock_close", "volume": "stock_volume"}).merge(
            tok[["date", "price_1700_et", "volume_24h_usd_at_1700_et", "n_hours"]].rename(
                columns={"price_1700_et": "token_price_1700et", "volume_24h_usd_at_1700_et": "token_volume24h_usd_1700et",
                         "n_hours": "token_n_hours"}), on="date", how="inner")
        m = m.dropna(subset=["stock_close", "token_price_1700et"])
        m.insert(1, "ticker", t)
        m["dev_price_pct"] = (m.token_price_1700et / m.stock_close - 1) * 100
        m["ret_stock_log"] = (m.stock_close.apply(lambda v: __import__("math").log(v))).diff()
        m["ret_token_log"] = (m.token_price_1700et.apply(lambda v: __import__("math").log(v))).diff()
        m["ratio_token_stock"] = m.token_price_1700et / m.stock_close
        m["flag_dev_gt5"] = (m.dev_price_pct.abs() > 5).astype(int)
        m["flag_glitch"] = ((m.dev_price_pct.abs() > 100) | (m.ret_token_log.abs() > 0.5) | (m.ret_stock_log.abs() > 0.5)).astype(int)
        if t in APPX:
            m["in_paper_window"] = ((m.date >= pd.Timestamp(APPX[t][0]).date()) & (m.date <= pd.Timestamp(APPX[t][1]).date())).astype(int)
        m["flag_vol0"] = (m.token_volume24h_usd_1700et.fillna(0) <= 0).astype(int)
        m["flag_nhours_lt24"] = (m.token_n_hours < 24).astype(int)
        m["dev_price_raw_yahoo_pct"] = (m.token_price_1700et / m.close_yahoo - 1) * 100  # truoc khi nhan nguoc split
        m.to_csv(odir / f"{t}_pair_daily.csv", index=False)
        s.update(overlap_obs=len(m), overlap_start=str(m.date.min()) if len(m) else "",
                 overlap_end=str(m.date.max()) if len(m) else "",
                 n_dev_gt5pct=int((m.dev_price_pct.abs() > 5).sum()),
                 max_abs_dev_pct=round(m.dev_price_pct.abs().max(), 3) if len(m) else None,
                 median_dev_pct=round(m.dev_price_pct.median(), 3) if len(m) else None,
                 mean_abs_dev_pct=round(m.dev_price_pct.abs().mean(), 3) if len(m) else None,
                 n_abs_ret_gt20pct_stock=int((m.ret_stock_log.abs() > 0.2).sum()),
                 n_abs_ret_gt20pct_token=int((m.ret_token_log.abs() > 0.2).sum()),
                 ratio_median=float(m.ratio_token_stock.median()) if len(m) else None,
                 median_ratio=float(m.ratio_token_stock.median()) if len(m) else None,
                 raw_median_dev_pct=round(m.dev_price_raw_yahoo_pct.median(), 3) if len(m) else None,
                 ratio_first=float(m.ratio_token_stock.iloc[0]) if len(m) else None,
                 ratio_last=float(m.ratio_token_stock.iloc[-1]) if len(m) else None,
                 ratio_cv=float(m.ratio_token_stock.std() / m.ratio_token_stock.median()) if len(m) > 2 else None,
                 stock_close_first=float(m.stock_close.iloc[0]) if len(m) else None,
                 token_price_first=float(m.token_price_1700et.iloc[0]) if len(m) else None,
                 n_before_appx_start=int((m.date < pd.Timestamp(APPX[t][0]).date()).sum()) if t in APPX else None,
                 n_vol0_overlap=int((m.token_volume24h_usd_1700et.fillna(0) <= 0).sum()))
        s.update(n_glitch=int(m.flag_glitch.sum()),
                 glitch_dates="; ".join(str(x) for x in m.loc[m.flag_glitch == 1, "date"].head(5)),
                 n_in_paper_window=int(m.in_paper_window.sum()) if "in_paper_window" in m else None)
        bad = m[m.dev_price_pct.abs() > 5]
        s.update(bad_days=len(bad),
                 bad_first=str(bad.date.min()) if len(bad) else "", bad_last=str(bad.date.max()) if len(bad) else "",
                 bad_ratio_median=float(bad.ratio_token_stock.median()) if len(bad) else None,
                 bad_ratio_cv=float(bad.ratio_token_stock.std() / bad.ratio_token_stock.median()) if len(bad) > 2 else None,
                 bad_vol0_share=float(bad.flag_vol0.mean()) if len(bad) else None)
        log(t, "Ghep cap", "OK", len(m), f"lech gia >5%: {s['n_dev_gt5pct']} ngay; max {s['max_abs_dev_pct']}%")
        a.panel.append(m)
    # doi chieu san
    if not a.no_cex and tok is not None:
        for name, fn in ((("bybit", cex_hourly_bybit),) if a.bybit else ()) + (("gateio", cex_hourly_gate),):
            try:
                h = fn(t, a.start, a.end)
                c = p1700(h).merge(tok[["date", "price_1700_et"]], on="date").dropna()
                c["dev"] = (c.close / c.price_1700_et - 1).abs() * 100
                c.to_csv(odir / f"{t}X_compare_{name}.csv", index=False)
                s[f"{name}_days"] = len(c)
                s[f"{name}_mae_pct"] = round(c.dev.mean(), 3) if len(c) else None
                s[f"{name}_max_pct"] = round(c.dev.max(), 3) if len(c) else None
                log(t, f"Doi chieu {name}", "OK", len(c), f"MAE {s[f'{name}_mae_pct']}%, max {s[f'{name}_max_pct']}%")
            except Exception as e:
                log(t, f"Doi chieu {name}", "FAIL", 0, e)
    # so voi Appendix A
    ap = APPX.get(t)
    if ap:
        s.update(appx_start=ap[0], appx_end=ap[1], appx_obs=ap[2])
    return s


def quality_flags(r):
    """Co chat luong cho 1 dong summary. Chi la goi y de kiem tra, khong tu dong loai du lieu."""
    f = []
    g = lambda k: r.get(k) if pd.notna(r.get(k)) else None
    n, nd = g("overlap_obs"), g("n_dev_gt5pct")
    if not n:
        return "KHONG_GHEP_DUOC"
    rm = g("ratio_median")
    cv = g("ratio_cv")
    if rm is not None and not (0.9 <= rm <= 1.1) and cv is not None and cv < 0.05:
        f.append(f"const_ratio(token/co_phieu={rm:.4g} gan hang so; goi y: nhan gia co phieu them x{rm:.4g} qua stock_factor_manual.csv)")
    elif rm is not None and not (0.8 <= rm <= 1.25):
        f.append(f"SAI_THANG_GIA(token/co_phieu trung vi={rm:.4g})")
    if g("ratio_cv") is not None and g("ratio_cv") > 0.5:
        f.append(f"TY_LE_KHONG_ON_DINH(cv={g('ratio_cv'):.3g})")
    if nd is not None and nd / n > 0.5:
        f.append(f"LECH_KE_THUA(>5%: {nd}/{n} ngay)")
    elif g("max_abs_dev_pct") is not None and g("max_abs_dev_pct") > 15:
        f.append(f"DOT_BIEN_LE(max {g('max_abs_dev_pct'):.1f}%)")
    if g("n_glitch"):
        f.append(f"GLITCH_GIA({int(g('n_glitch'))} ngay: {g('glitch_dates')}; loai ngay do + lai suat ngay sau)")
    nb, brm, bcv = g("bad_days"), g("bad_ratio_median"), g("bad_ratio_cv")
    if nb and nb >= 5 and bcv is not None and bcv < 0.1 and abs(brm - 1) > 0.04:
        if g("bad_vol0_share") is not None and g("bad_vol0_share") > 0.8:
            f.append(f"TOKEN_CHUA_GIAO_DICH_THAT(cac ngay lech {g('bad_first')}..{g('bad_last')} deu volume=0; nen cat mau)")
        else:
            f.append(f"DOAN_LECH_HANG_SO(token/co_phieu~{brm:.4g} trong {int(nb)} ngay lech {g('bad_first')}..{g('bad_last')}; "
                     f"nghi split/spin-off/doi ty le khong khop -> xem stock_factor_manual.csv)")
    ap = g("appx_obs")
    if ap and n < 0.8 * ap:
        f.append(f"IT_QUAN_SAT_HON_BAI({int(n)}/{int(ap)})")
    if g("n_before_appx_start") and g("n_before_appx_start") > 5:
        f.append(f"CO_DU_LIEU_TRUOC_NGAY_BAT_DAU_BAI({int(g('n_before_appx_start'))} ngay; kiem tra token co giao dich san CEX chua)")
    if g("days_vol0") or g("n_vol0_overlap"):
        f.append("VOLUME_0")
    if g("days_n_hours_lt24"):
        f.append(f"THIEU_NEN({int(g('days_n_hours_lt24'))} ngay n_hours<24)")
    return "; ".join(f) if f else "OK"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--start", default="2025-07-01")
    p.add_argument("--end", default="2026-03-31")
    p.add_argument("--tickers", nargs="*", default=TICKERS)
    p.add_argument("--out", default=str(HERE / "output"))
    p.add_argument("--probe-ids", action="store_true", help="chi tim/kiem tra id CMC")
    p.add_argument("--force", action="store_true", help="tai lai ca ma da co file")
    p.add_argument("--no-cex", action="store_true", help="bo doi chieu Bybit/Gate.io")
    p.add_argument("--bybit", action="store_true", help="bat doi chieu Bybit (mac dinh TAT vi Bybit chan IP Colab/My)")
    a = p.parse_args()
    a.out = Path(a.out)
    a.out.mkdir(parents=True, exist_ok=True)
    a.tickers = [x.upper() for x in a.tickers]
    a.panel = []
    print(f"{len(a.tickers)} ma, {a.start} -> {a.end}, luu vao {a.out}")
    ids = find_ids(a.tickers)
    if a.probe_ids:
        pd.DataFrame(LOGROWS).to_csv(a.out / "_log_probe_ids.csv", index=False)
        print(ids.to_string())
        return
    idmap = {r.ticker: (int(r.cmc_id) if pd.notna(r.cmc_id) else None) for r in ids.itertuples()}
    summ = []
    for i, t in enumerate(a.tickers, 1):
        print(f"\n===== {i}/{len(a.tickers)} {t} / {t}X =====")
        try:
            summ.append(one_pair(t, idmap.get(t), a))
        except Exception as e:  # mot ma loi khong lam dung ca vong lap
            log(t, "one_pair", "FAIL", 0, e)
            summ.append(dict(ticker=t, token=t + "X", note=repr(e)[:300]))
        pd.DataFrame(LOGROWS).to_csv(a.out / "_log.csv", index=False)  # luu dan
        time.sleep(1.0)
    sm = pd.DataFrame(summ)
    if "overlap_obs" in sm:
        sm["obs_minus_appx"] = sm["overlap_obs"] - sm["appx_obs"]
    sm["quality_flags"] = [quality_flags(r) for r in sm.to_dict("records")]
    sm["const_ratio"] = sm["quality_flags"].str.contains("const_ratio")
    tag = "" if set(a.tickers) == set(TICKERS) else "_" + "-".join(a.tickers[:5])
    sm.to_csv(a.out / f"_summary{tag}.csv", index=False)
    if a.panel:
        pd.concat(a.panel).sort_values(["ticker", "date"]).to_csv(a.out / f"panel_pairs_daily{tag}.csv", index=False)
    pd.DataFrame(LOGROWS).to_csv(a.out / "_log.csv", index=False)
    print(f"\nXong. Xem {a.out / '_summary.csv'} va _log.csv")


if __name__ == "__main__":
    main()
