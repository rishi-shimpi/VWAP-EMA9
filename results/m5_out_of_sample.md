# Milestone 5: the locked period

Source: Alpaca SIP (all US exchanges), 1-minute, unadjusted prices. 2023-09-07 to 2026-12-24. Shares, not options.
Settings were frozen before this data was downloaded, and it was run once. The 20 stocks were chosen with 2026 information, from inside this period, so that group's results carry hindsight bias.
Costs are 1x unless stated. Both directions are included; bearish trades mean short selling and test the signal only.
LARGE_CAPS holds 16 stocks. Left out for data gaps: NFLX, GOOGL, AVGO, NOW.

## Verdict

| Group | Variant A |
|---|---:|
| SPY | **no demonstrated edge** |
| QQQ | **no demonstrated edge** |
| LARGE_CAPS | **no demonstrated edge** |

Variant A had to pass all five marks. They were fixed before any real data was seen.

|  | SPY | QQQ | LARGE_CAPS |
|---|---:|---:|---:|
| A: average net per trade, 95% interval above zero | $-2.64 to $0.43, **fail** | $-3.30 to $0.49, **fail** | $-5.63 to $-3.45, **fail** |
| A: profit factor above 1.2 | 0.91, **fail** | 0.92, **fail** | 0.84, **fail** |
| A: beats 95% of random entries (after costs) | 66%, **fail** | 51%, **fail** | 80%, **fail** |
| A: profitable at 2x costs | -22.0%, **fail** | -25.2%, **fail** | -63.1%, **fail** |
| A: at least 100 trades | 2,248, pass | 2,232, pass | 34,056, pass |

Variant B, for information only:

|  | SPY | QQQ | LARGE_CAPS |
|---|---:|---:|---:|
| B: average net per trade, 95% interval above zero | $-2.31 to $3.12, **fail** | $-6.17 to $0.16, **fail** | $-7.00 to $-3.11, **fail** |
| B: profit factor above 1.2 | 1.03, **fail** | 0.84, **fail** | 0.85, **fail** |
| B: beats 95% of random entries (after costs) | 88%, **fail** | 14%, **fail** | 83%, **fail** |
| B: profitable at 2x costs | -4.3%, **fail** | -16.1%, **fail** | -33.2%, **fail** |
| B: at least 100 trades | 897, pass | 878, pass | 13,888, pass |

## Variant A at 1x costs

|  | SPY | QQQ | LARGE_CAPS |
|---|---:|---:|---:|
| Net return | -10.1% | -13.2% | -38.8% |
| CAGR | -3.2% | -4.2% | -13.9% |
| Volatility | 4.3% | 5.6% | 3.6% |
| Sharpe | -0.73 | -0.74 | -4.08 |
| Sortino | -1.04 | -1.05 | -4.84 |
| Max drawdown | -13.1% | -14.0% | -39.0% |
| Longest drawdown (days) | 822 | 800 | 828 |
| Trades | 2,248 | 2,232 | 34,056 |
| Win rate | 33.1% | 33.8% | 31.1% |
| Average win | $35.55 | $47.88 | $75.20 |
| Average loss | $-19.27 | $-26.66 | $-40.48 |
| Profit factor | 0.91 | 0.92 | 0.84 |
| Net per trade | $-1.12 | $-1.48 | $-4.56 |
| Before costs, per trade | $0.33 | $0.10 | $0.42 |
| Costs per trade | $1.46 | $1.57 | $4.98 |
| Longest losing streak | 18 | 18 | 34 |
| Minutes held | 22 | 22 | 21 |
| Time in market | 15% | 15% | 14% |
| Break-even slippage per side (bps) | -0.08 | -0.13 | -0.03 |

| Costs | SPY | QQQ | LARGE_CAPS |
|---|---:|---:|---:|
| 0x (diagnostic only) | 3.4% | 0.8% | 5.1% |
| 1x | -10.1% | -13.2% | -38.8% |
| 2x | -22.0% | -25.2% | -63.1% |
| 3x | -32.2% | -35.6% | -77.2% |

![Value of $100 in variant A](m5_equity.png)

## Development period against locked period, variant A

|  | SPY, development | SPY, locked | QQQ, development | QQQ, locked | LARGE_CAPS, development | LARGE_CAPS, locked |
|---|---:|---:|---:|---:|---:|---:|
| Net return | -44.9% | -10.1% | -46.3% | -13.2% | -79.0% | -38.8% |
| Sharpe | -1.69 | -0.73 | -1.30 | -0.74 | -5.20 | -4.08 |
| Profit factor | 0.81 | 0.91 | 0.85 | 0.92 | 0.74 | 0.84 |
| Net per trade | $-2.05 | $-1.12 | $-2.19 | $-1.48 | $-3.97 | $-4.56 |
| Trades | 5,475 | 2,248 | 5,278 | 2,232 | 82,253 | 34,056 |

The two periods differ in length, so compare the ratios and not the returns.

## Variant B at 1x costs (information only)

|  | SPY | QQQ | LARGE_CAPS |
|---|---:|---:|---:|
| Net return | 1.2% | -10.9% | -17.5% |
| CAGR | 0.4% | -3.5% | -5.7% |
| Volatility | 2.8% | 3.7% | 2.1% |
| Sharpe | 0.15 | -0.93 | -2.81 |
| Sortino | 0.25 | -1.38 | -3.75 |
| Max drawdown | -4.6% | -11.3% | -17.8% |
| Longest drawdown (days) | 362 | 818 | 829 |
| Trades | 897 | 878 | 13,888 |
| Win rate | 36.6% | 34.9% | 32.9% |
| Average win | $38.12 | $46.24 | $86.96 |
| Average loss | $-21.43 | $-29.52 | $-50.13 |
| Profit factor | 1.03 | 0.84 | 0.85 |
| Net per trade | $0.35 | $-3.11 | $-5.05 |
| Before costs, per trade | $1.91 | $-1.53 | $0.62 |
| Costs per trade | $1.57 | $1.58 | $5.67 |
| Longest losing streak | 22 | 12 | 24 |
| Minutes held | 24 | 23 | 23 |
| Time in market | 7% | 6% | 6% |
| Break-even slippage per side (bps) | 0.24 | -0.48 | -0.00 |

| Costs | SPY | QQQ | LARGE_CAPS |
|---|---:|---:|---:|
| 0x (diagnostic only) | 7.1% | -5.5% | 2.4% |
| 1x | 1.2% | -10.9% | -17.5% |
| 2x | -4.3% | -16.1% | -33.2% |
| 3x | -9.5% | -20.9% | -45.6% |

| Trades taken | SPY | QQQ | LARGE_CAPS |
|---|---:|---:|---:|
| No cross within 5 bars | 11.5% | 13.4% | 13.6% |
| No cross by the end of that day | 3.2% | 4.1% | 3.7% |

## Random entries

Each of 1,000 runs copies every real trade's direction, time of day and holding time, but moves it to a random day
within 60 sessions. Average per trade in basis points (1 bp = 0.01%). Luck alone averages the 50th percentile.

| Variant, group | Strategy before costs | Random, middle 95% | Percentile | Strategy after costs | Random, middle 95% | Percentile |
|---|---:|---:|---:|---:|---:|---:|
| A, SPY | +0.07 | -0.90 to +0.60 | 65.7% | -0.57 | -1.54 to -0.04 | 65.7% |
| A, QQQ | -0.04 | -1.04 to +1.01 | 50.8% | -0.72 | -1.72 to +0.33 | 50.7% |
| A, LARGE_CAPS | +0.22 | -0.92 to +0.72 | 80.5% | -2.54 | -3.68 to -2.03 | 79.8% |
| B, SPY | +0.67 | -1.48 to +1.16 | 87.5% | +0.03 | -2.12 to +0.52 | 87.5% |
| B, QQQ | -0.95 | -1.70 to +1.50 | 14.2% | -1.64 | -2.38 to +0.82 | 14.1% |
| B, LARGE_CAPS | +0.47 | -1.12 to +0.95 | 83.5% | -2.30 | -3.88 to -1.81 | 83.0% |

## Confidence intervals

95% intervals from 5,000 resamples of the daily results, in blocks of 10 sessions.

| Variant, group | Sharpe | 95% interval | Net per trade | 95% interval | Before costs (bps) | 95% interval |
|---|---:|---:|---:|---:|---:|---:|
| A, SPY | -0.73 | -1.85 to 0.33 | $-1.12 | $-2.64 to $0.43 | +0.07 | -0.61 to +0.77 |
| A, QQQ | -0.74 | -1.74 to 0.28 | $-1.48 | $-3.30 to $0.49 | -0.04 | -0.85 to +0.82 |
| A, LARGE_CAPS | -4.08 | -5.20 to -3.02 | $-4.56 | $-5.63 to $-3.45 | +0.22 | -0.48 to +0.96 |
| B, SPY | 0.15 | -0.96 to 1.15 | $0.35 | $-2.31 to $3.12 | +0.67 | -0.41 to +1.78 |
| B, QQQ | -0.93 | -1.98 to 0.08 | $-3.11 | $-6.17 to $0.16 | -0.95 | -2.50 to +0.60 |
| B, LARGE_CAPS | -2.81 | -4.04 to -1.66 | $-5.05 | $-7.00 to $-3.11 | +0.47 | -0.62 to +1.53 |

## Breakdowns, variant A

Average per trade in basis points, before costs / after costs, with trade count.

| Direction | SPY | QQQ | LARGE_CAPS |
|---|---:|---:|---:|
| Bearish (signal test only) | +0.09 / -0.55 (1,068) | +0.69 / +0.01 (1,063) | +0.37 / -2.40 (16,647) |
| Bullish | +0.04 / -0.59 (1,180) | -0.71 / -1.39 (1,169) | +0.08 / -2.67 (17,409) |

| Year | SPY | QQQ | LARGE_CAPS |
|---|---:|---:|---:|
| 2023 | -0.73 / -1.49 (223) | -0.82 / -1.65 (223) | +0.62 / -2.66 (3,421) |
| 2024 | -0.19 / -0.86 (709) | +0.28 / -0.45 (648) | +0.32 / -2.65 (10,355) |
| 2025 | +0.87 / +0.24 (647) | +0.54 / -0.13 (675) | +0.21 / -2.55 (10,554) |
| 2026 | -0.17 / -0.75 (669) | -0.67 / -1.27 (686) | -0.01 / -2.37 (9,726) |

| Entry hour (ET) | SPY | QQQ | LARGE_CAPS |
|---|---:|---:|---:|
| 09:00 | +2.50 / +1.88 (161) | +0.20 / -0.48 (197) | +0.04 / -2.76 (3,707) |
| 10:00 | -0.38 / -1.02 (789) | +0.37 / -0.31 (747) | +1.87 / -0.89 (10,672) |
| 11:00 | +0.52 / -0.12 (367) | -0.17 / -0.85 (359) | -0.63 / -3.36 (5,907) |
| 12:00 | +0.00 / -0.64 (305) | +0.29 / -0.39 (316) | -0.05 / -2.80 (4,373) |
| 13:00 | +1.33 / +0.69 (252) | -0.46 / -1.15 (255) | -0.01 / -2.81 (3,832) |
| 14:00 | -0.25 / -0.89 (243) | -0.97 / -1.65 (233) | -0.89 / -3.64 (3,580) |
| 15:00 | -3.19 / -3.83 (131) | -0.80 / -1.47 (125) | -2.71 / -5.45 (1,985) |

| Prior 20-day volatility | SPY | QQQ | LARGE_CAPS |
|---|---:|---:|---:|
| calm | -0.12 / -0.74 (743) | +0.59 / -0.10 (695) | +0.73 / -2.09 (11,482) |
| middle | +0.33 / -0.33 (746) | -0.85 / -1.54 (767) | +0.12 / -2.66 (11,384) |
| volatile | -0.01 / -0.65 (759) | +0.20 / -0.47 (770) | -0.20 / -2.88 (11,190) |

## Without the best trades

| Variant, group | Total net | Without best 5 | Without best 10 |
|---|---:|---:|---:|
| A, SPY | $-2,524 | $-3,846 | $-4,732 |
| A, QQQ | $-3,298 | $-5,055 | $-6,440 |
| A, LARGE_CAPS | $-155,197 | $-157,946 | $-160,557 |
| B, SPY | $311 | $-814 | $-1,576 |
| B, QQQ | $-2,734 | $-4,097 | $-5,095 |
| B, LARGE_CAPS | $-70,092 | $-72,810 | $-75,442 |

## Buy and hold over the same period

Price change only, without dividends. The stock group puts equal money in each stock and does not rebalance. Its return
is inflated by hindsight.

| Group | Buy and hold | Sharpe | Worst fall | Variant A, net | Variant B, net |
|---|---:|---:|---:|---:|---:|
| SPY | +67% | 1.08 | -19% | -10.1% | +1.2% |
| QQQ | +84% | 0.97 | -23% | -13.2% | -10.9% |
| LARGE_CAPS | +242% | 1.22 | -34% | -38.8% | -17.5% |

## Next to the reel

The reel's figures are unverified claims, on an unstated instrument.

|  | Reel | A, SPY | A, QQQ | A, LARGE_CAPS | B, SPY | B, QQQ | B, LARGE_CAPS |
|---|---:|---:|---:|---:|---:|---:|---:|
| Trades per session (per symbol) | about 0.5 | 2.71 | 2.69 | 2.57 | 1.08 | 1.06 | 1.05 |
| Win rate | 56.6% | 33.1% | 33.8% | 31.1% | 36.6% | 34.9% | 32.9% |
| Profit factor | 1.92 | 0.91 | 0.92 | 0.84 | 1.03 | 0.84 | 0.85 |
| Sharpe | 1.60 to 1.66 | -0.73 | -0.74 | -4.08 | 0.15 | -0.93 | -2.81 |

## Each symbol, variant A (for information only)

| Symbol | Trades | Win rate | Profit factor | Before costs | Net per trade | Net return |
|---|---:|---:|---:|---:|---:|---:|
| SPY | 2,248 | 33.1% | 0.91 | $0.33 | $-1.12 | -10.1% |
| QQQ | 2,232 | 33.8% | 0.92 | $0.10 | $-1.48 | -13.2% |
| NVDA | 2,056 | 33.2% | 0.93 | $2.87 | $-2.37 | -19.5% |
| TSLA | 2,228 | 31.7% | 0.89 | $0.44 | $-4.06 | -36.2% |
| AAPL | 2,141 | 31.7% | 0.87 | $2.00 | $-2.79 | -23.9% |
| AMZN | 2,157 | 31.0% | 0.83 | $0.25 | $-4.31 | -37.2% |
| MSFT | 2,143 | 29.1% | 0.72 | $-1.33 | $-5.30 | -45.4% |
| INTC | 2,075 | 31.3% | 0.83 | $5.10 | $-5.39 | -44.7% |
| MU | 2,120 | 31.7% | 0.84 | $-0.61 | $-4.42 | -37.4% |
| META | 2,116 | 31.6% | 0.87 | $1.39 | $-3.69 | -31.2% |
| AMD | 2,150 | 31.7% | 0.87 | $-0.47 | $-4.67 | -40.1% |
| ORCL | 2,185 | 30.1% | 0.81 | $-0.88 | $-4.88 | -42.6% |
| TSM | 1,929 | 33.3% | 0.90 | $1.88 | $-2.89 | -22.3% |
| PLTR | 2,102 | 30.6% | 0.76 | $0.29 | $-6.86 | -57.7% |
| MRVL | 2,098 | 31.6% | 0.81 | $-1.34 | $-6.09 | -51.1% |
| QCOM | 2,236 | 28.3% | 0.73 | $-2.79 | $-6.47 | -57.9% |
| CRM | 2,072 | 31.6% | 0.88 | $1.25 | $-3.52 | -29.2% |
| PG | 2,248 | 29.0% | 0.70 | $-0.66 | $-4.92 | -44.3% |
