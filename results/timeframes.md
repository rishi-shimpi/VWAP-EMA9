# Variant A on bars from 1 minute to 1 week: development period

Source: Alpaca SIP (all US exchanges), 1-minute, unadjusted prices. 2016-01-04 to 2023-09-06. Shares, not options. 1x costs unless stated.
In-sample only, so this is **not** a verdict. The 20 stocks were chosen with 2026 information, so that group carries hindsight bias.

- **1 minute to 1 hour:** the frozen rules. VWAP resets daily and every trade closes the same day.
- **4 hours, 1 day, 1 week:** an adapted version. VWAP resets weekly, monthly and yearly, and trades are held overnight.
  Dividends and the cost of borrowing shares are left out. Bearish trades mean short selling and test the signal only.
- Every choice was fixed before the first run and is listed at the top of `scripts/timeframes.py`.
- Marks: 95% interval above zero, profit factor above 1.2, beats 95% of random entries, profitable at 2x costs, 100 trades.

## SPY

| Bars | Trades | Win rate | Profit factor | Before costs (bps) | After costs (bps) | Net per trade, 95% interval | Random entries beaten | Net return | At 2x costs | Sharpe | Bullish / bearish after costs (bps) | Marks passed |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 min | 9,025 | 28.6% | 0.73 | -0.04 | -1.00 | $-1.99 to $-1.28 | 36% | -59.5% | -82.6% | -2.80 | -1.1 / -0.9 | 1 of 5 |
| 3 min | 5,475 | 30.4% | 0.81 | -0.15 | -1.12 | $-2.78 to $-1.34 | 33% | -44.9% | -67.2% | -1.69 | -0.7 / -1.5 | 1 of 5 |
| 5 min | 4,102 | 32.6% | 0.89 | +0.19 | -0.77 | $-2.98 to $-0.24 | 70% | -26.2% | -49.9% | -0.75 | -0.2 / -1.4 | 1 of 5 |
| 15 min | 2,111 | 36.1% | 1.06 | +1.66 | +0.69 | $-1.77 to $4.81 | 98% | +12.5% | -7.4% | 0.33 | +1.1 / +0.2 | 2 of 5 |
| 30 min | 1,157 | 45.2% | 1.06 | +2.05 | +1.08 | $-2.20 to $4.96 | 98% | +5.7% | -4.6% | 0.25 | +1.0 / +1.2 | 2 of 5 |
| 1 hour | 261 | 47.9% | 1.11 | +2.85 | +1.89 | $-4.89 to $9.19 | 92% | +2.3% | +0.4% | 0.24 | +1.3 / +2.7 | 2 of 5 |
| 4 hours | 220 | 41.4% | 0.81 | -11.33 | -12.30 | $-23.49 to $6.29 | 4% | -8.3% | -9.4% | -0.36 | +0.6 / -34.1 | 1 of 5 |
| 1 day | 121 | 37.2% | 0.93 | -9.92 | -10.88 | $-30.46 to $25.54 | 8% | -1.7% | -2.1% | -0.09 | -7.8 / -15.3 | 1 of 5 |
| 1 week | 17 | 29.4% | 0.59 | -71.40 | -72.31 | $-76.36 to $27.46 | 7% | -1.8% | -1.8% | -0.26 | +47.6 / -243.6 | 0 of 5 |

## QQQ

| Bars | Trades | Win rate | Profit factor | Before costs (bps) | After costs (bps) | Net per trade, 95% interval | Random entries beaten | Net return | At 2x costs | Sharpe | Bullish / bearish after costs (bps) | Marks passed |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 min | 8,414 | 29.2% | 0.75 | +0.22 | -1.12 | $-2.27 to $-1.39 | 89% | -61.3% | -87.0% | -2.37 | -1.0 / -1.2 | 1 of 5 |
| 3 min | 5,278 | 31.0% | 0.85 | +0.15 | -1.19 | $-3.22 to $-1.14 | 69% | -46.3% | -73.2% | -1.30 | -1.4 / -0.9 | 1 of 5 |
| 5 min | 3,985 | 32.4% | 0.89 | +0.25 | -1.09 | $-3.64 to $-0.58 | 68% | -34.0% | -60.8% | -0.81 | -0.8 / -1.4 | 1 of 5 |
| 15 min | 2,119 | 37.5% | 0.99 | +1.21 | -0.12 | $-3.42 to $3.19 | 86% | -1.6% | -24.2% | -0.01 | +1.6 / -2.4 | 1 of 5 |
| 30 min | 1,172 | 44.1% | 0.88 | +0.73 | -0.61 | $-5.98 to $0.57 | 72% | -12.9% | -23.8% | -0.48 | -0.2 / -1.2 | 1 of 5 |
| 1 hour | 261 | 48.7% | 0.96 | +0.73 | -0.62 | $-8.20 to $6.45 | 58% | -1.0% | -3.5% | -0.08 | +2.7 / -6.9 | 1 of 5 |
| 4 hours | 212 | 42.5% | 1.31 | +14.02 | +12.67 | $-5.21 to $38.79 | 46% | +13.3% | +12.1% | 0.51 | +11.5 / +14.6 | 3 of 5 |
| 1 day | 115 | 40.9% | 0.89 | -6.38 | -7.68 | $-24.67 to $14.50 | 10% | -2.7% | -3.1% | -0.14 | +34.0 / -75.0 | 1 of 5 |
| 1 week | 13 | 30.8% | 1.28 | +67.56 | +66.28 | $-60.70 to $120.73 | 18% | +0.8% | +0.7% | 0.13 | +428.8 / -513.8 | 2 of 5 |

## LARGE_CAPS

| Bars | Trades | Win rate | Profit factor | Before costs (bps) | After costs (bps) | Net per trade, 95% interval | Random entries beaten | Net return | At 2x costs | Sharpe | Bullish / bearish after costs (bps) | Marks passed |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 min | 123,379 | 25.3% | 0.55 | -0.30 | -4.74 | $-3.79 to $-2.64 | 0% | -94.1% | -99.3% | -11.60 | -4.6 / -4.9 | 1 of 5 |
| 3 min | 82,253 | 29.0% | 0.74 | +0.11 | -4.25 | $-4.61 to $-3.35 | 70% | -79.0% | -94.7% | -5.20 | -3.8 / -4.7 | 1 of 5 |
| 5 min | 62,876 | 30.2% | 0.78 | -0.04 | -4.43 | $-5.31 to $-3.75 | 54% | -68.9% | -88.8% | -3.99 | -4.0 / -4.9 | 1 of 5 |
| 15 min | 33,753 | 34.6% | 0.86 | +0.74 | -3.64 | $-5.44 to $-2.65 | 86% | -33.4% | -59.0% | -1.84 | -1.7 / -5.8 | 1 of 5 |
| 30 min | 18,771 | 42.8% | 0.86 | +1.96 | -2.41 | $-5.26 to $-1.93 | 99% | -16.9% | -34.7% | -1.56 | -2.0 / -2.9 | 2 of 5 |
| 1 hour | 4,216 | 44.0% | 0.88 | +2.46 | -1.97 | $-4.52 to $-0.66 | 96% | -2.7% | -6.8% | -0.95 | -1.1 / -2.9 | 2 of 5 |
| 4 hours | 3,634 | 39.0% | 1.05 | +1.68 | -2.66 | $-3.16 to $8.44 | 6% | +2.2% | +0.5% | 0.23 | +28.1 / -39.2 | 2 of 5 |
| 1 day | 1,931 | 34.7% | 0.92 | -22.29 | -26.87 | $-10.69 to $2.30 | 0% | -2.1% | -2.7% | -0.28 | +39.7 / -111.7 | 1 of 5 |
| 1 week | 232 | 37.1% | 1.55 | +241.41 | +236.73 | $-1.75 to $54.58 | 58% | +1.5% | +1.5% | 0.62 | +598.5 / -275.8 | 3 of 5 |
