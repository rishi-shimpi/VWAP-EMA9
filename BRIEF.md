# Backtest brief: 9 EMA / VWAP cross on 3-minute bars

## Instructions for Claude Code

Read this whole file before writing anything. Then:

1. Ask me the questions in section 9, in one message. If I say "use defaults", use the defaults given there.
2. Build in the milestone order in section 8. Stop after each milestone, show me the result, and wait for my go-ahead.
3. Create a short `CLAUDE.md` in the project root holding the rules in section 2, so they apply in later sessions.

Goal: find out whether this strategy has a real edge after costs. A well-supported "no" is a successful outcome. Do not tune until it looks good.

Environment: macOS, Python 3.11 or later, run from Terminal. Use a virtual environment.

---

## 1. Where this comes from

An Instagram reel (timhutter.official, 22 Oct 2026) reacted to a trader claiming $84,937 in one day, then showed a backtest on a platform called Roboquant.

These notes were taken from still frames and the caption. **The audio was not heard**, so spoken rules may be missing.

### Rules shown on screen

| Item | On-screen rule |
|---|---|
| Timeframe | 3-minute |
| Indicators | VWAP and 9 EMA |
| Entry | Right before, or when, VWAP and EMA 9 cross |
| Stop 1 | A candle closes through the EMA 9 after the cross |
| Stop 2 | Or -25% to -30% |

Not seen in the frames: instrument, profit target, time-of-day filter, position size, and whether the trades were options. The -25% to -30% stop suggests option premium, but that is an inference.

### Backtest figures shown

| Metric | Larger size | Smaller size |
|---|---|---|
| Return | +381.87% | +127.29% |
| Net P&L | $95,467.63 | $31,822.54 |
| Trades | 396 | 396 |
| Win rate | 56.6% | 56.6% |
| Profit factor | 1.92 | 1.92 |
| Sharpe | 1.66 | 1.60 |
| Sortino | 2.46 | 2.37 |
| Max drawdown | -24.2% | -12.3% |
| Average win | $889.10 | $296.37 |
| Average loss | -$602.85 | -$200.95 |
| Worst losing streak | 5 | 5 |

- The period is roughly three years, ending late September 2026.
- Return and net P&L together imply $25,000 starting capital.
- Commission was included. No slippage assumption was visible.
- The backtest was titled "Daily Anchored VWAP Signal Strategy", with no visible mention of the EMA 9. **It may not be the strategy described in the clip.**

Treat these figures as unverified claims to compare against, never as targets to fit.

---

## 2. Non-negotiable rules

- **No look-ahead.** Signals use only data available at the bar's close. Fills happen at the next bar's open or later.
- **Costs always on.** Every headline result includes commission and slippage. Zero-cost runs are for diagnosis only and labelled as such.
- **Out-of-sample data stays locked.** Do not load, plot or summarise it until milestone 5, and then run it once.
- **Log every variant tried** in `results/trials.csv`, including the failures.
- **Never present synthetic or modelled data as real.** Put the data source on every chart and table.
- **Research only.** No live or paper order placement code.
- **Secrets** go in `.env`, which must be in `.gitignore`. Never print or commit keys.
- If a result looks excellent, assume there is a bug and look for it before reporting it.

---

## 3. Data

- Fetch 1-minute OHLCV bars and resample to 3-minute bars aligned to 09:30 ET.
- Use regular trading hours only: 09:30 to 16:00 America/New_York. Handle daylight saving and half days with an exchange calendar.
- Aim for at least three years, ideally five or more, so several market regimes are covered.
- Cache raw data as Parquet. Never overwrite the raw files.
- Put data access behind one interface, `load_bars(symbol, start, end)`, so the provider can be swapped.

Candidate sources: Interactive Brokers historical data, Alpaca, Polygon, Databento, or my own CSV files. Check current pricing, history limits and feed coverage before recommending one. A feed covering a single exchange has partial volume, which distorts VWAP.

Validation: report missing bars, duplicates, zero-volume bars, bad OHLC ordering and outlier returns. Fail loudly rather than filling gaps silently.

Also build a seeded synthetic data generator, for tests and for running the pipeline before real data is connected.

---

## 4. Strategy definition

### Indicators

- **VWAP:** resets at 09:30 ET each day. Cumulative sum of typical price x volume, divided by cumulative volume. Typical price = (high + low + close) / 3. Compute it from 1-minute bars and sample at each 3-minute close.
- **EMA 9:** on 3-minute closes, `adjust=False`, carried across sessions. Add a config option to reset it daily.

### Entry variants

Let `d[t] = EMA9[t] - VWAP[t]`.

**A. Confirmed cross (primary)**

- Bullish: `d[t-1] <= 0` and `d[t] > 0`
- Bearish: `d[t-1] >= 0` and `d[t] < 0`
- Enter at the open of bar `t+1`

Both bars must be in the same session, because the VWAP reset creates false crosses overnight.

**B. Anticipated cross**

"Right before the cross" is not testable until it is defined. Use this definition:

- Bullish: `d[t] < 0`, `abs(d[t]) < k * ATR14[t]`, and `d` has risen for `n` consecutive bars
- Bearish: the mirror image
- Defaults: `k = 0.10`, `n = 3`
- Enter at the open of bar `t+1`

Record what share of anticipated crosses never happen. A video example hides those cases.

### Exits (first one triggered)

1. **EMA stop:** bullish trade, a 3-minute close below EMA 9. Bearish trade, a close above it. Exit at the next bar's open. For variant B, activate this only once the cross has happened, and exit if there is no cross within 5 bars.
2. **Percentage stop:** options mode only, on premium. See section 5.
3. **End of day:** exit by 15:57 ET. No overnight positions.

There is no profit target by default, because none was visible.

### Other defaults

- One position at a time, no pyramiding.
- No entries before 09:45 or after 15:30 ET.
- Starting capital $25,000.

---

## 5. Two modes

Run underlying mode first. If the signal has no edge there, options are unlikely to rescue it.

### Underlying mode

- Tests whether the signal predicts direction.
- Report bullish and bearish trades separately. Bearish trades are a **signal test only**, since I do not short.
- Size by fixed fractional risk: 0.5% of equity, using 1.5 x ATR14 as the risk distance. Cap notional at 1x equity.

### Options mode

- Single-leg only. Bullish = buy a call, bearish = buy a put. No spreads and no short options.
- Run two profiles:

| Setting | Reel profile | My profile |
|---|---|---|
| Days to expiry | Unknown: test 0-1 and 7 | 14-28 |
| Strike | At the money | At the money |
| Premium stop | -25% and -30% | -20% |
| Size | 1% of account in premium | 1% of account in premium |

- Prefer real historical option quotes, buying at the ask and selling at the bid.
- If those are unavailable, use Black-Scholes with an implied volatility proxy and an explicit spread assumption. Label the output **MODELLED** and state that it is weak evidence, especially for 0-1 day options.
- Skip a trade if one contract exceeds the size limit, and report how many were skipped.

---

## 6. Costs

Make all of these configurable:

- Underlying: $0.005 per share commission, plus slippage of 1 cent per share per side.
- Options: $0.65 per contract per side, plus half the bid-ask spread per side.

These are placeholders. Confirm them against my broker's actual fees.

Run every final result at 0x, 1x, 2x and 3x costs, and report the break-even slippage per trade.

---

## 7. Evaluation

### Metrics

Net return, CAGR, annualised volatility, Sharpe and Sortino from **daily** returns including days without trades, max drawdown and its duration, trade count, win rate, average win and loss, profit factor, expectancy, longest losing streak, average holding time and exposure.

Break results down by year, long vs short, time of day and volatility regime.

### Robustness

1. **Split by time:** first 70% in-sample, last 30% out-of-sample. No shuffling.
2. **Parameter surface:** EMA length 5 to 20 and bar size 1, 2, 3, 5 minutes, in-sample only. Look for a broad plateau, not one good cell.
3. **Random-entry benchmark:** at least 1,000 runs matching trade count, direction mix, time of day and holding time. Report the strategy's percentile.
4. **Block bootstrap** on daily returns: 95% confidence intervals for Sharpe and expectancy.
5. **Multiple testing:** a deflated Sharpe ratio using the trial count from `trials.csv`.
6. **Outlier dependence:** results with the best 5 and best 10 trades removed.
7. **Buy and hold** of the same instrument, over the same period.

### Decision rule, fixed in advance

Call it promising only if **all** of these hold out-of-sample at 1x costs:

- Expectancy is positive, with a 95% interval that excludes zero
- Profit factor is above 1.2
- It beats the 95th percentile of random entries
- It is still profitable at 2x costs
- There are at least 100 trades

Otherwise the verdict is "no demonstrated edge". Do not change these thresholds after seeing results.

### Comparison with the reel

Put my results next to the figures in section 1. Compare trade frequency in particular: 396 trades in about three years is roughly one every two sessions. If the raw rules trade far more often, say that the reel's backtest probably used extra filters or different rules.

### Optional: prop challenge simulation

The reel claimed a 79.9% simulated pass rate with a $2,000 drawdown limit, trailing at end of day. The profit target was not visible, so ask me for it. Simulate with block-bootstrapped daily P&L, and include challenge fees and the chance of failing after passing.

---

## 8. Milestones

1. **Scaffold:** repo, config, synthetic data, indicators, tests.
2. **Real data:** loader, cache and a data quality report.
3. **Engine, variant A:** underlying mode, in-sample. Plot 10 random trades on price charts so I can check them by eye.
4. **Variant B and in-sample robustness checks.**
5. **Freeze the config, then run out-of-sample once.**
6. **Options mode,** only if I ask for it after milestone 5.
7. **Final report** in `results/report.md`, with the verdict first.

### Suggested layout

```
vwap-ema9/
  CLAUDE.md
  README.md
  pyproject.toml
  config/default.yaml
  data/            # gitignored
  src/vwap_ema9/
    data.py
    indicators.py
    signals.py
    engine.py
    costs.py
    options.py
    metrics.py
    robustness.py
  tests/
  results/
```

Suggested stack: pandas, numpy, scipy, pyarrow, matplotlib, pyyaml, exchange-calendars, pytest. Write a small explicit event loop rather than using a backtesting framework, so every fill can be audited.

### Required tests

- VWAP and EMA match small hand-calculated examples.
- VWAP resets each day, and no cross is detected across the session boundary.
- **Truncation test:** cutting the data at bar `t` leaves every signal up to `t` unchanged.
- No fill occurs at or before its signal bar's close.
- Every position is flat by the end of the day.
- Trade P&L minus costs reconciles with the change in equity.
- On driftless random-walk data, average P&L before costs is close to zero.

---

## 9. Questions to ask me first

1. **Instrument?** Default: SPY and QQQ.
2. **Data source, and do I have a key?** Default: start on synthetic data while I sort one out.
3. **Did the audio give any extra rules,** such as a profit target, time filter or trend filter? Default: none.
4. **What are my broker's actual fees?** Default: the placeholders in section 6.

---

*Research and education only, not investment advice.*
