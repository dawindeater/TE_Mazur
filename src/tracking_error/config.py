"""Central configuration: column names, windows and model specifications."""

# Market-wide controls (one value per date), from data/market_variables.*
MARKET_COLS = ["MarketRet_SP500", "MarketRet_Crypto", "VIX", "GEPU", "FearGreed"]

# Firm/token-level regressors (rolling-window statistics)
PAIR_COLS = ["Firm_Vol", "Firm_Liq", "Crypto_Vol", "Crypto_Liq", "TokenEquityCov"]

# Variables winsorized at 1%/99% on the estimation sample
WINSOR_COLS = ["Firm_Vol", "Crypto_Vol", "TokenEquityCov"]
WINSOR_LIMITS = (0.01, 0.99)

# Driscoll-Kraay (Bartlett kernel) bandwidth
DK_BANDWIDTH = 5

# Row order of the side-by-side regression table
TABLE_ORDER = PAIR_COLS + MARKET_COLS + ["Corr"]

SEED = 42
