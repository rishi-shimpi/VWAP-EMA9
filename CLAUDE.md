# vwap-ema9

Tests whether a 9 EMA / VWAP cross on 3-minute bars has an edge after costs.
A well-supported "no" is a successful outcome. Full spec: `BRIEF.md`.

## Non-negotiable rules

- **No look-ahead.** Signals use only data available at the bar's close. Fills happen at the next bar's open or later.
- **Costs always on.** Every headline result includes commission and slippage. Zero-cost runs are diagnostic only, and labelled so.
- **Out-of-sample data stays locked** (from 2023-09-07). Do not load, plot or summarise it until milestone 5, then run it once.
- **Log every variant tried** in `results/trials.csv`, including failures.
- **Never present synthetic or modelled data as real.** Put the data source on every chart and table.
- **Research only.** No live or paper order placement code.
- **Secrets** go in `.env` (gitignored). Never print or commit keys.
- If a result looks excellent, assume a bug and look for it before reporting it.
- Do not change the `decision_rule` thresholds in `config/default.yaml` after seeing results.

## Decisions made by the user (25 Dec 2026, before any real data was seen)

- Universe: SPY, QQQ, and a tech-centred list of 19 stocks (PLTR added and BABA removed at the user's request) with high options volume plus PG (`config/default.yaml`). Do not swap names after seeing results.
- **The stock list was picked with 2026 information, so it carries hindsight bias.** Say so on every result for that group, and always show it against random entries in the same stocks.
- Bars: 3-minute. Other bar sizes are for the robustness check only.
- Take profit, chosen by Claude at the user's request: +100% of premium in options mode, 4R on the underlying. Also log an in-sample run with no target, for comparison only.
- PLTR has no data before its listing (first full day 1 October 2020). Never fill the gap; the group has 19 stocks until then.
- Broker: Webull US, $0 commission. Slippage and regulatory fees still apply.
- Period: January 2016 to 24 December 2026, split 70/30 by session.
- Verdicts: SPY, QQQ, and the 20 stocks as one group. Per-stock results are for information only.
- Capital: a separate $25,000 account per symbol, one position at a time in each.

## Workflow

Build in the milestone order in `BRIEF.md` section 8. Stop after each milestone, show the result, and wait for the go-ahead.

## Commands

- Tests: `.venv/bin/python -m pytest -q`
- Milestone 1 check: `.venv/bin/python scripts/milestone1_check.py`

## Conventions

- Bars are labelled by their **open** time in America/New_York. `close_time` is when the bar's data becomes known.
- `load_bars(symbol, start, end)` returns a `Bars` object that carries its `source`.
