# Interpretation of the Visualizations for the Study "Price Deviation between Tokens and Stocks"

Charts from [`notebooks/visualize_TE_Mazur.ipynb`](../notebooks/visualize_TE_Mazur.ipynb).

![01_price_AAPL](../figures/01_price_AAPL.png)

Chart comparing Apple prices: AAPL tokenized stock and traditional stock.

Overall, the prices of the pair move almost identically, on almost every day the deviation is below 0.5%, meaning the token tracks very closely. Only a few bars jump to 1–4%, around August, September, November 2025 and February 2026.

Three of these four dates coincide with Apple releasing its earnings after market close. A preliminary conclusion is that the token price reflected the earnings release before the stock did, because the token trades 24/7 (in this study, its price is taken at 17:00), whereas the stock closes at 16:00.

![01_price_CMCSA](../figures/01_price_CMCSA.png)

The line chart shows that before December 2025 the prices tracked well, but after that they began to diverge, especially from around 8 Jan 2026, when the deviation reached 6% to 11%.

This gap persists until the end of the study window, so it is flagged as an unusual corporate event that has not yet been explained.

![02_deviation_hist](../figures/02_deviation_hist.png)

The histogram shows that the token price generally tracks the stock price closely, but tends to be higher than the stock price.

The bars are concentrated around 0 → Most of the time the token correctly reflects the stock price.

Skewed to the positive side, the right tail is thicker than the left tail → the token is more expensive than the stock.

This may be because investors accept paying extra to be able to trade 24/7, or because the token price is taken at 17:00 and has already absorbed news released after the close.

![03_trend_vs_sample](../figures/03_trend_vs_sample.png)

This chart examines whether the token tracks the price worse over time, or whether this is only because the data sample changes.

The blue line is the median price deviation, showing the deviation gradually rising from 0.1 to 0.6 → Looking only at the blue line, it is easy to conclude that the token tracks the price worse over time.

The orange line takes the price deviation of the 11 tickers with a full sample from the start of the study window (Aug 2025) → The price deviation increases only slightly.

Most of the increase in the blue line is due to the change in sample composition, not to the token tracking worse. There is still a small real increase, which may be because it coincides with a more volatile market period.

![04_te_vs_market](../figures/04_te_vs_market.png)

These 3 charts compare the movement of the median price deviation (Median Tracking Error) with market uncertainty indicators (VIX and Fear & Greed).

The charts show that TE rises exactly during periods of market panic:

- At the end of November 2025, VIX rose sharply, F&G fell, and TE also rose sharply.
- From the end of January 2026, VIX started to rise, F&G dropped sharply, and TE also fluctuated very strongly.

However, the three do not always move together: VIX jumped to about 25 in mid-October 2025, but TE barely increased. Part of the correlation may come from a common trend.

Combined with the regression results: Fear & Greed remains statistically significant, while VIX is significant only in the short-term model (7-day rolling window).

![05_te_drivers](../figures/05_te_drivers.png)

The left chart plots Tracking Error (TE) against token volatility

Overall, the more volatile the token, the higher the TE. However, the TE data points spread from -7 to -3 within the same range of token volatility (0.00 – 0.02), showing that the relationship is not tight. The reason is that a token can be volatile but still track the stock price.

The right chart plots TE against the token–stock correlation.

This is a stronger relationship. When Corr approaches 1, meaning the token moves in step with the stock, TE falls very quickly. The densest area is in the bottom-right corner. The shape is curved, almost vertical near 1, showing that even a small drop in correlation from 0.99 to 0.9 already multiplies TE several times.
