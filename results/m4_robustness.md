# Milestone 4: variant B and robustness, development period

Source: Alpaca SIP (all US exchanges), 1-minute, unadjusted prices. 2016-01-04 to 2023-09-06. Shares, not options.
In-sample only, so this is **not** the verdict. The 20 stocks were chosen with 2026 information, so that group carries hindsight bias.
Costs are 1x unless stated. Both directions are included; bearish trades mean short selling and test the signal only.
LARGE_CAPS holds 17 stocks. GOOGL, AVGO, NOW are held out for data gaps.

- **Variant A:** enter after the cross is confirmed.
- **Variant B:** enter just before it. EMA 9 is within 0.1 x ATR of VWAP and has closed in for 3 bars running.

## The pass marks, applied to the development period

The verdict uses the same marks on the locked period. This table only shows where things stand.

|  | SPY | QQQ | LARGE_CAPS |
|---|---:|---:|---:|
| A: average net per trade, 95% interval above zero | $-2.78 to $-1.34, **fail** | $-3.22 to $-1.14, **fail** | $-4.61 to $-3.35, **fail** |
| A: profit factor above 1.2 | 0.81, **fail** | 0.85, **fail** | 0.74, **fail** |
| A: beats 95% of random entries (after costs) | 33%, **fail** | 69%, **fail** | 70%, **fail** |
| A: profitable at 2x costs | -67.2%, **fail** | -73.2%, **fail** | -94.7%, **fail** |
| A: at least 100 trades | 5,475, pass | 5,278, pass | 82,253, pass |
| B: average net per trade, 95% interval above zero | $-4.27 to $-1.24, **fail** | $-4.23 to $0.51, **fail** | $-7.55 to $-5.52, **fail** |
| B: profit factor above 1.2 | 0.79, **fail** | 0.90, **fail** | 0.73, **fail** |
| B: beats 95% of random entries (after costs) | 37%, **fail** | 81%, **fail** | 14%, **fail** |
| B: profitable at 2x costs | -37.9%, **fail** | -35.3%, **fail** | -74.2%, **fail** |
| B: at least 100 trades | 2,173, pass | 2,050, pass | 32,846, pass |

## Variant B at 1x costs

|  | SPY | QQQ | LARGE_CAPS |
|---|---:|---:|---:|
| Net return | -23.8% | -15.5% | -52.2% |
| CAGR | -3.5% | -2.2% | -9.2% |
| Volatility | 2.8% | 4.1% | 2.0% |
| Sharpe | -1.24 | -0.52 | -4.89 |
| Sortino | -1.81 | -0.80 | -5.83 |
| Max drawdown | -24.5% | -19.4% | -52.2% |
| Longest drawdown (days) | 1,921 | 1,931 | 1,932 |
| Trades | 2,173 | 2,050 | 32,846 |
| Win rate | 31.2% | 32.9% | 30.6% |
| Average win | $32.71 | $51.17 | $57.68 |
| Average loss | $-18.81 | $-27.94 | $-34.81 |
| Profit factor | 0.79 | 0.90 | 0.73 |
| Net per trade | $-2.73 | $-1.89 | $-6.53 |
| Before costs, per trade | $-0.68 | $1.03 | $-0.21 |
| Costs per trade | $2.06 | $2.93 | $6.32 |
| Longest losing streak | 17 | 18 | 29 |
| Minutes held | 23 | 23 | 23 |
| Time in market | 7% | 6% | 6% |
| Break-even slippage per side (bps) | -0.31 | 0.09 | -0.22 |

| Costs | SPY | QQQ | LARGE_CAPS |
|---|---:|---:|---:|
| 0x (diagnostic only) | -6.2% | 10.4% | -4.2% |
| 1x | -23.8% | -15.5% | -52.2% |
| 2x | -37.9% | -35.3% | -74.2% |
| 3x | -49.5% | -50.5% | -85.5% |

### Anticipated crosses that never happened

| Trades taken | SPY | QQQ | LARGE_CAPS |
|---|---:|---:|---:|
| No cross within 5 bars | 11.9% | 11.3% | 13.2% |
| No cross by the end of that day | 2.6% | 3.4% | 3.8% |

## Random entries

Each of 1,000 runs copies every real trade's direction, time of day and holding time, but moves it to a random day
within 60 sessions. Trades from one day move together, in every stock, because they share the same market.
The random trades have no EMA stop: they simply last as long as the real ones. Figures are the average per trade in basis points (1 bp = 0.01%).
The percentile is the share of random runs the strategy beats; luck alone averages 50%.

| Variant, group | Strategy before costs | Random, middle 95% | Percentile | Strategy after costs | Random, middle 95% | Percentile |
|---|---:|---:|---:|---:|---:|---:|
| A, SPY | -0.15 | -0.56 to +0.51 | 33.1% | -1.12 | -1.53 to -0.45 | 33.0% |
| A, QQQ | +0.15 | -0.72 to +0.65 | 69.0% | -1.19 | -2.06 to -0.69 | 68.9% |
| A, LARGE_CAPS | +0.11 | -0.51 to +0.47 | 72.0% | -4.25 | -4.87 to -3.88 | 70.0% |
| B, SPY | -0.24 | -0.94 to +0.80 | 37.0% | -1.21 | -1.91 to -0.16 | 37.0% |
| B, QQQ | +0.53 | -1.15 to +1.14 | 81.0% | -0.79 | -2.47 to -0.18 | 81.0% |
| B, LARGE_CAPS | -0.34 | -0.63 to +0.66 | 14.4% | -4.71 | -4.98 to -3.70 | 13.9% |

## Confidence intervals

95% intervals from 5,000 resamples of the daily results, in blocks of 10 sessions.

| Variant, group | Sharpe | 95% interval | Net per trade | 95% interval | Before costs (bps) | 95% interval |
|---|---:|---:|---:|---:|---:|---:|
| A, SPY | -1.69 | -2.40 to -1.02 | $-2.05 | $-2.78 to $-1.34 | -0.15 | -0.60 to +0.29 |
| A, QQQ | -1.30 | -2.04 to -0.60 | $-2.19 | $-3.22 to $-1.14 | +0.15 | -0.47 to +0.79 |
| A, LARGE_CAPS | -5.20 | -6.12 to -4.33 | $-3.97 | $-4.61 to $-3.35 | +0.11 | -0.34 to +0.58 |
| B, SPY | -1.24 | -2.04 to -0.50 | $-2.73 | $-4.27 to $-1.24 | -0.24 | -0.98 to +0.49 |
| B, QQQ | -0.52 | -1.25 to 0.19 | $-1.89 | $-4.23 to $0.51 | +0.53 | -0.56 to +1.64 |
| B, LARGE_CAPS | -4.89 | -5.83 to -4.02 | $-6.53 | $-7.55 to $-5.52 | -0.34 | -0.96 to +0.30 |

## Other settings: EMA 5 to 20, bars of 1, 2, 3 and 5 minutes

Variant A, with the same exits. 64 settings for each group. "Best" is the highest Sharpe after costs.

| Group | Profitable after costs | Positive before costs | Best setting | Its net return | Its profit factor | Its Sharpe |
|---|---:|---:|---:|---:|---:|---:|
| SPY | 0 of 64 | 33 of 64 | EMA 14, 5-minute | -11.4% | 0.95 | -0.29 |
| QQQ | 0 of 64 | 64 of 64 | EMA 14, 5-minute | -10.1% | 0.97 | -0.19 |
| LARGE_CAPS | 0 of 64 | 38 of 64 | EMA 20, 5-minute | -46.8% | 0.84 | -2.28 |

![Average result per trade for every setting](m4_surface.png)

Average per trade in basis points, before costs / after costs. Full figures are in `m4_surface.csv`.

**SPY**

| EMA | 1-minute | 2-minute | 3-minute | 5-minute |
|---|---:|---:|---:|---:|
| 5 | +0.01 / -0.96 | -0.15 / -1.12 | -0.04 / -1.01 | -0.32 / -1.29 |
| 6 | -0.00 / -0.97 | -0.07 / -1.04 | -0.13 / -1.10 | -0.31 / -1.28 |
| 7 | -0.06 / -1.03 | +0.03 / -0.94 | -0.06 / -1.02 | -0.05 / -1.01 |
| 8 | -0.09 / -1.05 | +0.11 / -0.86 | -0.02 / -0.99 | +0.09 / -0.87 |
| 9 | -0.04 / -1.00 | +0.06 / -0.91 | -0.15 / -1.12 | +0.19 / -0.77 |
| 10 | -0.11 / -1.07 | -0.07 / -1.03 | -0.09 / -1.06 | +0.33 / -0.63 |
| 11 | -0.10 / -1.07 | -0.10 / -1.07 | -0.07 / -1.04 | +0.34 / -0.62 |
| 12 | -0.03 / -0.99 | +0.00 / -0.96 | -0.04 / -1.00 | +0.37 / -0.59 |
| 13 | -0.01 / -0.98 | -0.07 / -1.03 | +0.04 / -0.93 | +0.39 / -0.57 |
| 14 | +0.06 / -0.91 | -0.01 / -0.98 | +0.08 / -0.89 | +0.60 / -0.36 |
| 15 | +0.04 / -0.93 | +0.06 / -0.91 | +0.08 / -0.89 | +0.42 / -0.54 |
| 16 | +0.11 / -0.86 | +0.09 / -0.87 | +0.20 / -0.76 | +0.45 / -0.51 |
| 17 | +0.07 / -0.90 | +0.26 / -0.71 | +0.05 / -0.91 | +0.11 / -0.85 |
| 18 | -0.04 / -1.00 | +0.12 / -0.85 | +0.15 / -0.82 | +0.06 / -0.90 |
| 19 | -0.08 / -1.05 | -0.05 / -1.01 | +0.03 / -0.94 | +0.20 / -0.76 |
| 20 | -0.13 / -1.10 | +0.06 / -0.91 | -0.06 / -1.02 | -0.19 / -1.15 |

**QQQ**

| EMA | 1-minute | 2-minute | 3-minute | 5-minute |
|---|---:|---:|---:|---:|
| 5 | +0.23 / -1.11 | +0.29 / -1.04 | +0.32 / -1.01 | +0.15 / -1.19 |
| 6 | +0.24 / -1.10 | +0.25 / -1.09 | +0.23 / -1.11 | +0.14 / -1.20 |
| 7 | +0.25 / -1.09 | +0.37 / -0.96 | +0.16 / -1.18 | +0.20 / -1.14 |
| 8 | +0.22 / -1.12 | +0.43 / -0.90 | +0.18 / -1.15 | +0.13 / -1.21 |
| 9 | +0.22 / -1.12 | +0.21 / -1.13 | +0.15 / -1.19 | +0.25 / -1.09 |
| 10 | +0.14 / -1.19 | +0.22 / -1.12 | +0.44 / -0.90 | +0.45 / -0.89 |
| 11 | +0.08 / -1.26 | +0.17 / -1.17 | +0.42 / -0.92 | +0.40 / -0.94 |
| 12 | +0.13 / -1.20 | +0.21 / -1.13 | +0.28 / -1.06 | +0.43 / -0.91 |
| 13 | +0.25 / -1.08 | +0.34 / -1.00 | +0.05 / -1.29 | +0.67 / -0.67 |
| 14 | +0.43 / -0.90 | +0.30 / -1.04 | +0.16 / -1.17 | +0.77 / -0.55 |
| 15 | +0.47 / -0.86 | +0.29 / -1.05 | +0.42 / -0.92 | +0.32 / -1.01 |
| 16 | +0.27 / -1.07 | +0.21 / -1.13 | +0.41 / -0.92 | +0.22 / -1.11 |
| 17 | +0.48 / -0.86 | +0.28 / -1.06 | +0.45 / -0.88 | +0.30 / -1.03 |
| 18 | +0.29 / -1.04 | +0.27 / -1.07 | +0.76 / -0.57 | +0.05 / -1.29 |
| 19 | +0.27 / -1.06 | +0.19 / -1.15 | +0.89 / -0.44 | +0.03 / -1.31 |
| 20 | +0.12 / -1.21 | +0.12 / -1.21 | +0.85 / -0.49 | +0.20 / -1.14 |

**LARGE_CAPS**

| EMA | 1-minute | 2-minute | 3-minute | 5-minute |
|---|---:|---:|---:|---:|
| 5 | -0.24 / -4.57 | -0.27 / -4.72 | -0.01 / -4.43 | +0.06 / -4.30 |
| 6 | -0.23 / -4.59 | -0.23 / -4.69 | +0.02 / -4.36 | +0.06 / -4.33 |
| 7 | -0.26 / -4.67 | -0.13 / -4.59 | +0.08 / -4.30 | +0.08 / -4.31 |
| 8 | -0.29 / -4.72 | -0.02 / -4.47 | +0.13 / -4.26 | -0.05 / -4.44 |
| 9 | -0.30 / -4.74 | -0.05 / -4.49 | +0.11 / -4.25 | -0.04 / -4.43 |
| 10 | -0.35 / -4.79 | -0.08 / -4.51 | +0.17 / -4.21 | +0.15 / -4.24 |
| 11 | -0.35 / -4.78 | +0.00 / -4.40 | +0.12 / -4.26 | +0.22 / -4.16 |
| 12 | -0.33 / -4.76 | -0.00 / -4.39 | +0.18 / -4.21 | +0.06 / -4.34 |
| 13 | -0.30 / -4.72 | +0.04 / -4.35 | +0.26 / -4.14 | +0.34 / -4.07 |
| 14 | -0.21 / -4.63 | -0.00 / -4.40 | +0.06 / -4.35 | +0.32 / -4.09 |
| 15 | -0.19 / -4.61 | +0.11 / -4.31 | +0.11 / -4.29 | +0.47 / -3.94 |
| 16 | -0.13 / -4.56 | +0.02 / -4.40 | +0.11 / -4.29 | +0.53 / -3.89 |
| 17 | -0.05 / -4.47 | +0.02 / -4.39 | +0.17 / -4.23 | +0.61 / -3.80 |
| 18 | -0.10 / -4.54 | +0.11 / -4.30 | +0.37 / -4.01 | +0.48 / -3.94 |
| 19 | -0.05 / -4.48 | +0.01 / -4.43 | +0.41 / -3.98 | +0.58 / -3.85 |
| 20 | +0.01 / -4.40 | +0.10 / -4.33 | +0.28 / -4.14 | +0.60 / -3.81 |

## Allowing for the number of settings tried

The deflated Sharpe ratio asks whether a result beats the best Sharpe that luck alone would give, after this many tries.
A convincing result would be above 95%. The luck benchmark comes from how much Sharpe varies between settings. Here
that is mostly because some settings trade more and pay more costs, so the benchmark is too high, most of all for the
stock group. It makes no difference to the conclusion, because every Sharpe is below zero. Many settings are close relatives, so the true number of independent tries is lower.

| Group | Result | Settings tried | Sharpe | Luck benchmark | Probability of beating it |
|---|---:|---:|---:|---:|---:|
| SPY | A | 66 | -1.69 | 2.01 | 0.0% |
| SPY | B | 66 | -1.24 | 2.01 | 0.0% |
| SPY | Best grid cell | 66 | -0.29 | 2.01 | 0.0% |
| QQQ | A | 66 | -1.30 | 1.67 | 0.0% |
| QQQ | B | 66 | -0.52 | 1.67 | 0.0% |
| QQQ | Best grid cell | 66 | -0.19 | 1.67 | 0.0% |
| LARGE_CAPS | A | 66 | -5.20 | 7.14 | 0.0% |
| LARGE_CAPS | B | 66 | -4.89 | 7.14 | 0.0% |
| LARGE_CAPS | Best grid cell | 66 | -2.28 | 7.14 | 0.0% |

## Without the best trades

| Variant, group | Total net | Without best 5 | Without best 10 | Profit factor | Without best 10 |
|---|---:|---:|---:|---:|---:|
| A, SPY | $-11,237 | $-12,788 | $-13,859 | 0.808 | 0.763 |
| A, QQQ | $-11,583 | $-13,256 | $-14,571 | 0.851 | 0.813 |
| A, LARGE_CAPS | $-326,244 | $-328,729 | $-331,149 | 0.741 | 0.737 |
| B, SPY | $-5,939 | $-7,112 | $-7,970 | 0.789 | 0.717 |
| B, QQQ | $-3,878 | $-5,445 | $-6,673 | 0.899 | 0.826 |
| B, LARGE_CAPS | $-214,519 | $-217,015 | $-219,431 | 0.730 | 0.724 |

## Buy and hold over the same period

Price change only, without dividends. The stock group puts equal money in each stock and does not rebalance.
Its return is inflated by hindsight: these are stocks already known to have done well.

| Group | Buy and hold | Sharpe | Worst fall | Variant A, net | Variant B, net |
|---|---:|---:|---:|---:|---:|
| SPY | +123% | 0.65 | -34% | -44.9% | -23.8% |
| QQQ | +243% | 0.81 | -36% | -46.3% | -15.5% |
| LARGE_CAPS | +886% | 1.06 | -56% | -79.0% | -52.2% |

## Next to the reel

The reel's figures are unverified claims, over a different and unstated instrument and period.

|  | Reel | A, SPY | A, QQQ | A, LARGE_CAPS | B, SPY | B, QQQ | B, LARGE_CAPS |
|---|---:|---:|---:|---:|---:|---:|---:|
| Trades per session | about 0.5 | 2.83 | 2.73 | 2.60 | 1.12 | 1.06 | 1.04 |
| Win rate | 56.6% | 30.4% | 31.0% | 29.0% | 31.2% | 32.9% | 30.6% |
| Profit factor | 1.92 | 0.81 | 0.85 | 0.74 | 0.79 | 0.90 | 0.73 |
| Sharpe | 1.60 to 1.66 | -1.69 | -1.30 | -5.20 | -1.24 | -0.52 | -4.89 |

The rate for the stock group is per stock.
