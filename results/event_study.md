# Does the cross itself carry information? Development period

Source: Alpaca SIP (all US exchanges), 1-minute, unadjusted prices. 2016-01-04 to 2023-09-06. Shares, not options.
A signal check without exits or costs, so **not** a strategy result. The 20 stocks were chosen with 2026 information, so that group carries hindsight bias.
Method and pass marks, fixed before the first run, are at the top of `scripts/event_study.py`.

## Test 1: direction

Average move in the direction of the cross, in basis points (1 bp = 0.01%). Luck alone averages the 50th percentile.

| Group, horizon | Crosses | After a cross | 95% interval | Random, middle 95% | Percentile | Round-trip cost |
|---|---:|---:|---:|---:|---:|---:|
| SPY, 3 min | 5,528 | +0.07 | -0.12 to +0.26 | -0.20 to +0.20 | 77% | 0.97 |
| SPY, 6 min | 5,528 | -0.01 | -0.27 to +0.26 | -0.32 to +0.25 | 51% | 0.97 |
| SPY, 9 min | 5,529 | +0.03 | -0.27 to +0.36 | -0.35 to +0.30 | 62% | 0.97 |
| SPY, 15 min | 5,529 | +0.15 | -0.23 to +0.54 | -0.45 to +0.38 | 82% | 0.97 |
| SPY, 30 min | 5,496 | +0.26 | -0.19 to +0.70 | -0.57 to +0.52 | 87% | 0.97 |
| SPY, 60 min | 5,203 | +0.48 | -0.08 to +1.04 | -0.71 to +0.62 | 94% | 0.97 |
| SPY, to 15:57 | 5,529 | +1.19 | +0.36 to +2.11 | -0.90 to +0.79 | 100% | 0.97 |
| QQQ, 3 min | 5,317 | +0.29 | +0.01 to +0.59 | -0.23 to +0.28 | 98% | 1.34 |
| QQQ, 6 min | 5,317 | +0.07 | -0.26 to +0.40 | -0.37 to +0.36 | 62% | 1.34 |
| QQQ, 9 min | 5,317 | -0.02 | -0.39 to +0.35 | -0.47 to +0.42 | 46% | 1.34 |
| QQQ, 15 min | 5,317 | +0.21 | -0.28 to +0.73 | -0.51 to +0.53 | 78% | 1.34 |
| QQQ, 30 min | 5,283 | +0.37 | -0.29 to +1.04 | -0.69 to +0.68 | 85% | 1.34 |
| QQQ, 60 min | 5,019 | +0.25 | -0.58 to +1.10 | -0.89 to +0.82 | 78% | 1.34 |
| QQQ, to 15:57 | 5,317 | +1.75 | +0.75 to +2.83 | -1.16 to +1.16 | 100% | 1.34 |
| LARGE_CAPS, 3 min | 82,698 | -0.05 | -0.19 to +0.09 | -0.13 to +0.15 | 21% | 4.37 |
| LARGE_CAPS, 6 min | 82,697 | +0.03 | -0.19 to +0.25 | -0.21 to +0.21 | 62% | 4.37 |
| LARGE_CAPS, 9 min | 82,695 | +0.06 | -0.19 to +0.31 | -0.28 to +0.25 | 68% | 4.37 |
| LARGE_CAPS, 15 min | 82,689 | +0.35 | +0.01 to +0.69 | -0.35 to +0.34 | 98% | 4.37 |
| LARGE_CAPS, 30 min | 82,275 | +0.55 | +0.03 to +1.10 | -0.50 to +0.45 | 99% | 4.37 |
| LARGE_CAPS, 60 min | 77,825 | +0.50 | -0.11 to +1.15 | -0.69 to +0.66 | 93% | 4.37 |
| LARGE_CAPS, to 15:57 | 82,699 | +1.82 | +0.95 to +2.77 | -1.06 to +0.89 | 100% | 4.37 |

## Test 2: size of the move, either way

| Group, horizon | After a cross (bps) | Random (bps) | Difference | Percentile | Difference relative to ATR | Percentile |
|---|---:|---:|---:|---:|---:|---:|
| SPY, 3 min | 4.94 | 4.79 | +3.0% | 92% | +0.1% | 54% |
| SPY, 6 min | 6.71 | 6.74 | -0.5% | 42% | -2.1% | 4% |
| SPY, 9 min | 8.11 | 8.24 | -1.6% | 26% | -2.6% | 1% |
| SPY, 15 min | 10.60 | 10.53 | +0.6% | 62% | -1.1% | 19% |
| SPY, 30 min | 14.98 | 14.74 | +1.6% | 77% | -0.2% | 45% |
| SPY, 60 min | 20.95 | 20.37 | +2.9% | 89% | -0.1% | 47% |
| SPY, to 15:57 | 40.46 | 40.27 | +0.5% | 57% | -1.7% | 22% |
| QQQ, 3 min | 6.45 | 6.52 | -1.1% | 29% | -1.6% | 8% |
| QQQ, 6 min | 9.01 | 9.23 | -2.4% | 10% | -2.7% | 1% |
| QQQ, 9 min | 11.04 | 11.24 | -1.8% | 17% | -2.3% | 3% |
| QQQ, 15 min | 14.50 | 14.38 | +0.8% | 67% | -0.1% | 48% |
| QQQ, 30 min | 20.33 | 20.06 | +1.3% | 75% | -0.1% | 46% |
| QQQ, 60 min | 28.36 | 27.69 | +2.4% | 88% | +0.6% | 67% |
| QQQ, to 15:57 | 52.20 | 52.29 | -0.2% | 48% | -2.1% | 16% |
| LARGE_CAPS, 3 min | 11.77 | 11.91 | -1.1% | 9% | +0.2% | 73% |
| LARGE_CAPS, 6 min | 16.47 | 16.69 | -1.3% | 6% | -0.4% | 10% |
| LARGE_CAPS, 9 min | 20.00 | 20.25 | -1.2% | 7% | -0.6% | 4% |
| LARGE_CAPS, 15 min | 25.35 | 25.66 | -1.2% | 9% | -0.8% | 2% |
| LARGE_CAPS, 30 min | 34.87 | 35.13 | -0.7% | 22% | -0.6% | 10% |
| LARGE_CAPS, 60 min | 47.46 | 47.76 | -0.6% | 27% | -0.3% | 26% |
| LARGE_CAPS, to 15:57 | 83.24 | 83.29 | -0.1% | 49% | +0.1% | 54% |
