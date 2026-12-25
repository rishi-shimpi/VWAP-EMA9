# Data quality: locked period

Source: Alpaca SIP (all US exchanges), 1-minute, unadjusted prices. Regular hours only, 2023-09-07 to 2026-12-24.
Only symbols that passed the development check are here. Any that fail this one are left out too.

## Result

- **NFLX**: 0.52% of minutes missing

| symbol | sessions | missing sessions | expected minutes | missing minutes | missing pct | worst session missing | zero volume | jumps | spikes | overnight moves | usable |
|---|---|---|---|---|---|---|---|---|---|---|---|
| SPY | 829 | 0 | 321690 | 0 | 0.000 | 0 | 0 | 0 | 0 | 0 | yes |
| QQQ | 829 | 0 | 321690 | 0 | 0.000 | 0 | 0 | 0 | 0 | 0 | yes |
| NVDA | 829 | 0 | 321690 | 0 | 0.000 | 0 | 0 | 0 | 0 | 1 | yes |
| TSLA | 829 | 0 | 321690 | 0 | 0.000 | 0 | 0 | 0 | 0 | 0 | yes |
| AAPL | 829 | 0 | 321690 | 0 | 0.000 | 0 | 0 | 0 | 0 | 0 | yes |
| AMZN | 829 | 0 | 321690 | 0 | 0.000 | 0 | 0 | 0 | 0 | 0 | yes |
| MSFT | 829 | 0 | 321690 | 0 | 0.000 | 0 | 0 | 0 | 0 | 0 | yes |
| INTC | 829 | 0 | 321690 | 4 | 0.001 | 4 | 0 | 0 | 2 | 4 | yes |
| MU | 829 | 0 | 321690 | 0 | 0.000 | 0 | 0 | 0 | 0 | 0 | yes |
| META | 829 | 0 | 321690 | 1 | 0.000 | 1 | 0 | 0 | 0 | 0 | yes |
| AMD | 829 | 0 | 321690 | 0 | 0.000 | 0 | 0 | 0 | 0 | 1 | yes |
| NFLX | 829 | 0 | 321690 | 1681 | 0.523 | 37 | 0 | 0 | 1 | 0 | NO |
| ORCL | 829 | 0 | 321690 | 28 | 0.009 | 2 | 0 | 0 | 1 | 1 | yes |
| TSM | 829 | 0 | 321690 | 0 | 0.000 | 0 | 0 | 0 | 0 | 1 | yes |
| PLTR | 829 | 0 | 321690 | 4 | 0.001 | 4 | 0 | 0 | 0 | 2 | yes |
| MRVL | 829 | 0 | 321690 | 1 | 0.000 | 1 | 0 | 0 | 0 | 0 | yes |
| QCOM | 829 | 0 | 321690 | 19 | 0.006 | 5 | 0 | 0 | 0 | 0 | yes |
| CRM | 829 | 0 | 321690 | 74 | 0.023 | 4 | 0 | 0 | 0 | 0 | yes |
| PG | 829 | 0 | 321690 | 39 | 0.012 | 2 | 0 | 0 | 0 | 0 | yes |

Missing minutes are left missing, never filled. Jumps are one-minute moves above 5%, spikes are wicks
3% beyond the surrounding prices, and overnight moves are above 20% after splits. Each one is listed in
`m5_data_quality_events.csv`.

## Splits applied to the indicators

- NVDA: 10-for-1 on 2024-06-10
- NFLX: 10-for-1 on 2025-11-17
