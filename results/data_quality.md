# Data quality: development period

Source: Alpaca SIP (all US exchanges), 1-minute, unadjusted prices. Regular hours only, 2016-01-04 to 2023-09-06.
The locked period from 2023-09-07 has not been downloaded.

## Result

- **GOOGL**: 2.82% of minutes missing
- **AVGO**: 1.15% of minutes missing
- **NOW**: 3.23% of minutes missing

| symbol | sessions | missing sessions | expected minutes | missing minutes | missing pct | worst session missing | zero volume | jumps | spikes | overnight moves | usable |
|---|---|---|---|---|---|---|---|---|---|---|---|
| SPY | 1932 | 0 | 750960 | 74 | 0.010 | 14 | 0 | 0 | 0 | 0 | yes |
| QQQ | 1932 | 0 | 750960 | 115 | 0.015 | 50 | 0 | 0 | 1 | 0 | yes |
| NVDA | 1932 | 0 | 750960 | 126 | 0.017 | 50 | 0 | 0 | 3 | 1 | yes |
| TSLA | 1932 | 0 | 750960 | 607 | 0.081 | 96 | 0 | 1 | 1 | 0 | yes |
| AAPL | 1932 | 0 | 750960 | 115 | 0.015 | 50 | 0 | 0 | 2 | 0 | yes |
| AMZN | 1932 | 0 | 750960 | 1807 | 0.241 | 50 | 0 | 0 | 1 | 0 | yes |
| MSFT | 1932 | 0 | 750960 | 115 | 0.015 | 50 | 0 | 0 | 0 | 0 | yes |
| INTC | 1932 | 0 | 750960 | 115 | 0.015 | 50 | 0 | 0 | 1 | 0 | yes |
| MU | 1932 | 0 | 750960 | 116 | 0.015 | 50 | 0 | 0 | 0 | 0 | yes |
| META | 1932 | 0 | 750960 | 115 | 0.015 | 50 | 0 | 0 | 2 | 2 | yes |
| AMD | 1932 | 0 | 750960 | 369 | 0.049 | 50 | 0 | 0 | 0 | 2 | yes |
| NFLX | 1932 | 0 | 750960 | 652 | 0.087 | 50 | 0 | 0 | 1 | 2 | yes |
| GOOGL | 1932 | 0 | 750960 | 21152 | 2.817 | 98 | 0 | 0 | 0 | 0 | NO |
| ORCL | 1932 | 0 | 750960 | 190 | 0.025 | 47 | 0 | 0 | 1 | 0 | yes |
| AVGO | 1932 | 0 | 750960 | 8669 | 1.154 | 53 | 0 | 0 | 0 | 0 | NO |
| TSM | 1932 | 0 | 750960 | 688 | 0.092 | 16 | 0 | 0 | 2 | 0 | yes |
| PLTR | 737 | 0 | 286530 | 18 | 0.006 | 9 | 0 | 1 | 5 | 0 | yes |
| MRVL | 1932 | 0 | 750960 | 3072 | 0.409 | 68 | 0 | 0 | 2 | 1 | yes |
| NOW | 1932 | 0 | 750960 | 24279 | 3.233 | 114 | 0 | 0 | 1 | 1 | NO |
| QCOM | 1932 | 0 | 750960 | 128 | 0.017 | 50 | 0 | 1 | 1 | 0 | yes |
| CRM | 1932 | 0 | 750960 | 335 | 0.045 | 20 | 0 | 0 | 1 | 0 | yes |
| PG | 1932 | 0 | 750960 | 216 | 0.029 | 19 | 0 | 0 | 0 | 0 | yes |

Missing minutes are left missing, never filled. Jumps are one-minute moves above 5%, spikes are wicks
3% beyond the surrounding prices, and overnight moves are above 20% after splits. Each one is listed in
`data_quality_events.csv`.

## Splits applied to the indicators

- NVDA: 4-for-1 on 2021-07-20
- TSLA: 5-for-1 on 2020-08-31
- TSLA: 3-for-1 on 2022-08-25
- AAPL: 4-for-1 on 2020-08-31
- AMZN: 20-for-1 on 2022-06-06
- GOOGL: 20-for-1 on 2022-07-18
