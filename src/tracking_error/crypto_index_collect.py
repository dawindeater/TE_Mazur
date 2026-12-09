# NOTE: author's original script (ported unchanged). Needs output/crypto_total_mcap_cmc.csv next to the script; uses CMC data-api (undocumented, see docs/data.md).
"""Tu dung Crypto Market Index (CMI) theo mo ta phuong phap Polyzos & Youssef (2025)
(tom tat tu ban SSRN do Phong gui - nguon thu cap, CHUA KIEM CHUNG voi PDF goc).

  S_t   : so coin NHO NHAT (xep theo von hoa giam dan) sao cho tong von hoa >= 80% tong von hoa
          toan thi truong ngay t. Stablecoin va token boc/staking KHONG bi loai (chi gan co).
  w_i,t : MC_i,t / sum_{j in S_t} MC_j,t      (von hoa CUNG ngay t)
  R_i,t : ln(P_i,t / P_i,t-1)
  R_m,t : sum_{i in S_t} w_i,t * R_i,t        -> cot R_cmi_80pct_daily
  Bien the kiem tra: S_{t-1}, w_{i,t-1}       -> cot R_cmi_80pct_daily_lagw
  Tai co cau hang ngay.

Nguon: snapshot lich su hang ngay cua CoinMarketCap (https://coinmarketcap.com/historical/YYYYMMDD/).
Trang chi render server 20 dong day du, nen lay JSON ma chinh trang goi:
data-api/v3/cryptocurrency/listings/historical?date=YYYY-MM-DD (top 200), cache trong raw_cmc_snapshots/.
Gia/von hoa = close ngay UTC (doi chieu BTC 2025-06-30 = 107,135.33 = close 23:59:59 UTC cua
data-api v3.1 historical id=1).
Mau so tong thi truong: output/crypto_total_mcap_cmc.csv. Dong co timestamp D+1 00:00Z khop voi
snapshot close ngay D (tong top-200 ~99% gia tri do), nen tong ngay t = dong timestamp t+1.
Thieu -> dung tong von hoa top-200 trong snapshot va ghi vao log.
Khong noi suy: coin thieu gia bi bo khoi ngay do, trong so chuan hoa lai, ghi vao log.
"""
import csv
import json
import math
import os
import re
import sys
import time
import urllib.request
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw_cmc_snapshots")
OUT = os.path.join(HERE, "output")
START, END = date(2025, 6, 30), date(2026, 3, 31)  # 2025-06-30 can cho r ngay 2025-07-01
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/130.0 Safari/537.36",
      "Accept-Language": "en-US,en;q=0.9"}

# Chi dung de GAN CO (khong loai coin nao)
STABLE = {"USDT", "USDC", "DAI", "USDE", "FDUSD", "USDS", "PYUSD", "TUSD", "USDD", "USD1",
          "BUIDL", "USDTB", "RLUSD", "USDF", "USDG", "USDX", "FRAX", "USDO", "USD0", "BFUSD",
          "SUSDE", "SUSDS", "USYC", "USTB", "OUSG", "GHO", "CRVUSD", "LUSD", "EURC", "USDP",
          "USDB", "USDL", "DEUSD", "USDA", "SRUSD", "USDAI"}
WRAPPED = {"WBTC", "WETH", "STETH", "WSTETH", "WEETH", "CBBTC", "BSC-USD", "RETH", "METH",
           "WBETH", "CBETH", "EZETH", "RSETH", "LBTC", "SOLVBTC", "BTCB", "JITOSOL", "MSOL",
           "BNSOL", "WBNB", "TBTC", "WTRX", "STSOL", "SAVAX", "OSETH", "SWETH", "BBTC",
           "CLBTC", "FBTC", "PUMPBTC", "UNIBTC", "SOLVBTC.BBN", "WHYPE", "KHYPE", "STHYPE",
           "JUPSOL", "SUPEROETHB", "RSWETH", "ETHX", "LSETH", "MEVETH", "UBTC", "XAUT0",
           "UETH", "USOL", "WSOL", "WAVAX", "WMATIC", "WPOL", "BTC.B", "ENZOBTC", "WSTUSR"}
NAME_STABLE_PAT = re.compile(r"\b(usd|dollar|stable)\b", re.I)
NAME_WRAP_PAT = re.compile(r"(wrapped|staked|liquid staking|restaked|bridged|coinbase wrapped)", re.I)

def fetch(d, errors):
    """Buoc (a): trang https://coinmarketcap.com/historical/YYYYMMDD/ chi render server 20 dong day du
    (183 dong con lai la placeholder, du lieu nap phia client). Vi vay lay JSON ma chinh trang do goi:
    api.coinmarketcap.com/data-api/v3/cryptocurrency/listings/historical?date=YYYY-MM-DD (200 coin)."""
    fn = os.path.join(RAW, d.strftime("%Y%m%d") + ".json")
    if os.path.exists(fn) and os.path.getsize(fn) > 10000:
        return json.load(open(fn, encoding="utf-8"))
    url = ("https://api.coinmarketcap.com/data-api/v3/cryptocurrency/listings/historical"
           f"?date={d.isoformat()}&limit=200&start=1&convertId=2781")
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                raw = r.read().decode("utf-8")
            js = json.loads(raw)
            if not js.get("data"):
                raise ValueError("response khong co data: " + raw[:300])
            open(fn, "w", encoding="utf-8").write(raw)
            time.sleep(1.0)
            return js
        except Exception as e:  # ghi nguyen van
            errors.append((d.isoformat(), url, repr(e)))
            time.sleep(3 * (attempt + 1))
    return None


def parse(js):
    rows = []
    for c in js["data"]:
        q = next((q for q in c.get("quotes", []) if str(q.get("name")) == "2781"), None)
        rows.append({"rank": c.get("cmcRank"), "symbol": c.get("symbol", ""), "name": c.get("name", ""),
                     "slug": c.get("id"), "tags": c.get("tags") or [],
                     "price_usd": q.get("price") if q else None,
                     "market_cap_usd": q.get("marketCap") if q else None})
    return rows


def flag(r):
    s = r["symbol"].upper()
    if s in STABLE or "stablecoin" in r["tags"] or NAME_STABLE_PAT.search(r["name"]):
        return "stablecoin"
    if s in WRAPPED or NAME_WRAP_PAT.search(r["name"]):
        return "wrapped_or_staked"
    return ""


def load_total():
    tot = {}
    with open(os.path.join(OUT, "crypto_total_mcap_cmc.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            d = date.fromisoformat(r["timestamp"][:10]) - timedelta(days=1)  # 00:00Z ngay D+1 = close D
            if r["total_market_cap"]:
                tot[d] = float(r["total_market_cap"])
    return tot


def basket(rows, total):
    rows = sorted([r for r in rows if r["market_cap_usd"]], key=lambda r: -r["market_cap_usd"])
    cum, out = 0.0, []
    for r in rows:
        out.append(r)
        cum += r["market_cap_usd"]
        if cum >= 0.8 * total:
            return out, cum / total, True
    return out, cum / total, False


def index_return(S, prices_prev, prices_cur):
    used = []
    for r in S:
        p0, p1 = prices_prev.get(r["slug"]), prices_cur.get(r["slug"])
        if p0 and p1 and p0 > 0 and p1 > 0:
            used.append((r, math.log(p1 / p0)))
    tot = sum(r["market_cap_usd"] for r, _ in used)
    R = sum(r["market_cap_usd"] / tot * x for r, x in used) if tot > 0 else None
    dropped = [r["symbol"] for r in S if r["slug"] not in {u["slug"] for u, _ in used}]
    return R, used, tot, dropped


def main():
    os.makedirs(RAW, exist_ok=True)
    errors, snaps = [], {}
    d = START
    while d <= END:
        js = fetch(d, errors)
        rows = parse(js) if js else []
        if js and not rows:
            errors.append((d.isoformat(), "parse", "data rong"))
        snaps[d] = rows
        print(d, len(rows), flush=True)
        d += timedelta(days=1)

    with open(os.path.join(OUT, "crypto_cmc_snapshots_parsed.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["date", "rank", "symbol", "name", "cmc_id", "price_usd", "market_cap_usd", "flag_stable_or_wrapped"])
        for d, rows in snaps.items():
            for r in rows:
                w.writerow([d.isoformat(), r["rank"], r["symbol"], r["name"], r["slug"],
                            r["price_usd"], r["market_cap_usd"], flag(r)])

    total = load_total()
    notes, B = [], {}
    for d, rows in snaps.items():
        if not rows:
            notes.append((d.isoformat(), "S_t", "khong co snapshot -> khong tao duoc S_t"))
            continue
        T = total.get(d)
        if T is None:
            T = sum(r["market_cap_usd"] or 0 for r in rows)
            notes.append((d.isoformat(), "total", "thieu total_market_cap -> dung tong top-200 snapshot"))
        S, cov, ok = basket(rows, T)
        if not ok:
            notes.append((d.isoformat(), "S_t", f"top-200 chi dat {cov:.4f} tong thi truong (<80%)"))
        B[d] = (S, cov)

    px = {d: {r["slug"]: r["price_usd"] for r in rows} for d, rows in snaps.items()}
    daily, cons = [], []
    d = START + timedelta(days=1)
    while d <= END:
        dp = d - timedelta(days=1)
        out = {"date": d.isoformat(), "R_cmi_80pct_daily": None, "R_cmi_80pct_daily_lagw": None,
               "n_coins_S_t": None, "coverage_S_t": None, "n_coins_used_returns": 0}
        if d in B:
            S, cov = B[d]
            R, used, tot, dropped = index_return(S, px.get(dp, {}), px.get(d, {}))
            out.update(R_cmi_80pct_daily=R, n_coins_S_t=len(S), coverage_S_t=cov, n_coins_used_returns=len(used))
            if dropped:
                notes.append((d.isoformat(), "main", "thieu gia t-1, bo va chuan hoa lai: " + ";".join(dropped)))
            for r, x in used:
                cons.append([d.isoformat(), r["symbol"], r["slug"], r["market_cap_usd"],
                             r["market_cap_usd"] / tot, x, flag(r)])
        if dp in B:
            Rl, _, _, dropped = index_return(B[dp][0], px.get(dp, {}), px.get(d, {}))
            out["R_cmi_80pct_daily_lagw"] = Rl
            if dropped:
                notes.append((d.isoformat(), "lagw", "thieu gia t, bo va chuan hoa lai: " + ";".join(dropped)))
        daily.append(out)
        d += timedelta(days=1)

    with open(os.path.join(OUT, "crypto_index_selfbuilt_daily.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["date", "R_cmi_80pct_daily", "R_cmi_80pct_daily_lagw", "n_coins_S_t",
                               "coverage_S_t", "n_coins_used_returns"])
        w.writeheader()
        w.writerows(daily)
    with open(os.path.join(OUT, "crypto_index_selfbuilt_constituents.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["date", "symbol", "cmc_id", "mcap_t", "weight_t", "r_t", "flag_stable_or_wrapped"])
        w.writerows(cons)
    with open(os.path.join(OUT, "crypto_index_selfbuilt_log.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["date", "item", "note_or_error"])
        w.writerows(errors)
        w.writerows(notes)
    print("errors:", len(errors), "notes:", len(notes))


if __name__ == "__main__":
    sys.exit(main())
