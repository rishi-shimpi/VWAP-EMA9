# vwap-ema9

Backtest of a 9 EMA / VWAP cross on 3-minute bars. Research only: it places no orders.
It covers SPY, QQQ and 20 large caps: 19 tech-centred stocks with high options volume, plus PG.
The full spec is in [BRIEF.md](BRIEF.md). Later decisions are in [CLAUDE.md](CLAUDE.md).

**Verdict: no demonstrated edge** on SPY, QQQ or the stock group. Start with the [final report](results/report.md).

- **Locked period** (7 September 2023 to 24 December 2026, run once): variant A, entering on the cross, returned -10.1% on SPY, -13.2% on QQQ and -38.8% on the stock group after costs. See [results/m5_out_of_sample.md](results/m5_out_of_sample.md).
- **Development period** (January 2016 to 6 September 2023): it lost money on all three, and so did all 64 other settings tried. See [results/m4_robustness.md](results/m4_robustness.md) and [results/m3_in_sample.md](results/m3_in_sample.md).
- **Follow-up tests** (development period, chosen after the verdict, so exploratory only):
  - The cross predicts neither direction by enough to cover costs, nor unusually large moves. See [results/event_study.md](results/event_study.md).
  - Bars from 1 minute to 1 week: no combination passed more than 3 of the 5 marks. See [results/timeframes.md](results/timeframes.md).
  - Options with a 20% stop, 50% target and trailing stop: all 70 combinations lost money. Option prices are **modelled**, not real. See [results/options_modelled.md](results/options_modelled.md).
  - A $50,000 account risking 1% or 2% per trade, on both periods: every ticker lost money. See `results/account_50k.csv`.
- **Left out for data gaps:** GOOGL, AVGO and NOW throughout, and NFLX in the locked period.
- The stocks were chosen with 2026 information, so that group carries hindsight bias.
- The settings and code used are recorded in `results/m5_freeze.json`. The locked data can only be loaded while they are unchanged.

## Setup

    python3 -m venv .venv
    .venv/bin/pip install -e '.[dev]'

## Run

    .venv/bin/python -m pytest -q
    .venv/bin/python scripts/download_data.py     # needs Alpaca keys in .env
    .venv/bin/python scripts/quality_report.py
    .venv/bin/python scripts/run_in_sample.py
    .venv/bin/python scripts/run_milestone4.py    # about 3 minutes
    .venv/bin/python scripts/run_milestone5.py --report    # rewrites the report; the run itself works only once
    .venv/bin/python scripts/event_study.py
    .venv/bin/python scripts/timeframes.py
    .venv/bin/python scripts/options_modelled.py  # about 3.5 minutes; needs VIX, VIX9D and VXN history from Cboe in data/raw/cboe
    .venv/bin/python scripts/account_50k.py       # resizes saved trades
    .venv/bin/python scripts/plot_account.py

Market data is not included in this repository. Research and education only, not investment advice.
