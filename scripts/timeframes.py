"""Variant A on bars from 1 minute to 1 week. Development period only.

Choices written before the first run:
  1, 3, 5, 15, 30, 60 minutes: the frozen rules. VWAP resets daily and every trade is closed the same day.
      Exits happen at bar opens, so the last one is the last open at or before 15:57 (15:30 on 30 and 60 minutes).
      A signal is skipped if its trade could not be closed by then.
  4 hours, 1 day, 1 week: a daily VWAP cannot work, so it resets weekly, monthly and yearly. Trades are held
      overnight until the EMA stop or the 4R target. No time-of-day limits. ATR includes overnight gaps.
      Prices are split-adjusted. Dividends and the cost of borrowing shares are left out.
  Random entries: same symbol, direction and holding time. Intraday: same time of day within 60 sessions.
      Held overnight: a random bar within half a year (one year for weekly bars).
  Pass marks: the five in config/default.yaml, unchanged.
"""

import zlib
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from run_in_sample import HINDSIGHT, RESULTS, SOURCE, log_trials, table, trial_row
from vwap_ema9.config import listed_from, load_config, symbols, verdict_groups
from vwap_ema9.costs import trade_costs
from vwap_ema9.data import MINUTE, load_bars, resample_bars, sessions
from vwap_ema9.engine import run
from vwap_ema9.indicators import add_indicators, atr, ema
from vwap_ema9.metrics import daily_returns, summarise
from vwap_ema9.robustness import add_bps, block_indices, per_trade_interval, percentile_of, random_days, random_entries
from vwap_ema9.signals import add_signals_a, confirmed_cross

RUNS, RESAMPLES, SEED = 1000, 5000, 20261225
INTRADAY = {"1 min": 1, "3 min": 3, "5 min": 5, "15 min": 15, "30 min": 30, "1 hour": 60}
SWING = {"4 hours": ("W", 240, 252), "1 day": ("M", 390, 126), "1 week": ("Y", 1950, 52)}  # VWAP reset, minutes, window in bars
FRAMES = [*INTRADAY, *SWING]


def intraday(bars, minutes, cfg):
    df = add_signals_a(add_indicators(resample_bars(bars, minutes).df, cfg), cfg)
    cutoff = df["session_close"] - cfg["exit"]["flat_minutes_before_close"] * MINUTE
    df["signal"] = df["signal"].where(df["close_time"] + minutes * MINUTE <= cutoff, 0)
    return df


def bar_keys(session, minute, name):
    """A sortable label for the bar each minute belongs to."""
    if name == "4 hours":
        return session + pd.to_timedelta(np.where(minute < 240, 0, 240), unit="min")
    return session if name == "1 day" else session.to_period("W").start_time


def swing(bars, name, cfg):
    """Longer bars in split-adjusted prices, shaped so that the engine never closes a trade for the day."""
    m = bars.df
    session = m.index.tz_localize(None).normalize()
    minute = (m.index.hour * 60 + m.index.minute - 570).to_numpy()
    f = m["split_factor"]
    p = m[["open", "high", "low", "close"]].mul(f, axis=0).assign(volume=m["volume"] / f)
    key = bar_keys(session, minute, name)
    anchor = key.to_period(SWING[name][0]).start_time
    typical = (p["high"] + p["low"] + p["close"]) / 3
    p["vwap"] = ((typical * p["volume"]).groupby(anchor).cumsum() / p["volume"].groupby(anchor).cumsum()).to_numpy()
    p["when"] = m.index
    df = p.groupby(key).agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"),
                            vwap=("vwap", "last"), when=("when", "first"), last=("when", "last"))
    df["key"], anchor = df.index, df.index.to_period(SWING[name][0]).start_time
    df.index = pd.DatetimeIndex(df.pop("when"), name="open_time")
    df["session"] = pd.Timestamp("2000-01-01")
    df["ema"] = ema(df["close"], cfg["indicators"]["ema_length"])
    df["atr"] = atr(df, cfg["indicators"]["atr_length"])
    df["signal"] = confirmed_cross(df["ema"] - df["vwap"], anchor)
    df["close_time"] = np.append(df.index[1:], [df["last"].iloc[-1] + MINUTE])  # the next open, where fills happen
    df["close_time"] = pd.DatetimeIndex(df["close_time"]).tz_convert(df.index.tz)
    df["session_close"] = pd.Timestamp("2100-01-01", tz=df.index.tz)
    return df


def swing_random(trades, df, all_keys, moved_to, is_etf, costs):
    opens = df.set_index("key")["open"].reindex(all_keys).to_numpy()
    at = pd.Series(np.arange(len(df)), index=df.index)
    keys = all_keys.get_indexer(df["key"])
    start = at.reindex(trades["entry_time"]).to_numpy()
    stop = np.minimum(np.searchsorted(df.index, trades["exit_time"]), len(df) - 1)
    held, pick = np.maximum(stop - start, 1), moved_to[:, keys[start]]
    end = pick + held
    entry = opens[pick]
    exit_ = np.where(end < len(opens), opens[np.minimum(end, len(opens) - 1)], np.nan)
    side = trades["direction"].to_numpy()
    slip, fees = trade_costs(side, 1, entry, exit_, is_etf, costs)
    net = 1e4 * (side * (exit_ - entry) - slip - fees) / entry
    return {"net": np.nansum(net, axis=1), "n": np.isfinite(net).sum(axis=1)}


def marked_daily(trades, closes):
    """Daily P&L with open trades valued at each close. Costs are taken on the exit day."""
    pnl = np.zeros(len(closes))
    first = closes.index.searchsorted(trades["entry_time"].dt.tz_localize(None).dt.normalize())
    last = closes.index.searchsorted(trades["exit_time"].dt.tz_localize(None).dt.normalize())
    for t, a, b in zip(trades.itertuples(), first, last):
        path = np.r_[t.entry_price, closes.to_numpy()[a:b], t.exit_price]
        pnl[a:b + 1] += t.direction * t.shares * np.diff(path)
        pnl[b] -= t.slippage + t.fees
    return pd.Series(pnl, closes.index)


def study(symbol):
    cfg = load_config()
    period, is_etf = cfg["period"], symbol in cfg["universe"]["etfs"]
    calendar = sessions(period["start"], period["in_sample_end"])
    bars = load_bars(symbol, listed_from(cfg, symbol), period["in_sample_end"], "alpaca")
    out = {}
    moved = random_days(len(calendar), RUNS, 60, np.random.default_rng(SEED))
    for name, minutes in INTRADAY.items():
        df = intraday(bars, minutes, cfg)
        trades = {m: add_bps(run(df, cfg, symbol, m)) for m in (1, 2)}
        rng = np.random.default_rng([SEED, zlib.crc32(symbol.encode())])
        out[name] = trades, random_entries(trades[1], df, is_etf, cfg["costs"], minutes, calendar.index, moved, rng), None

    b = bars.df
    closes = (b["close"] * b["split_factor"]).groupby(b.index.tz_localize(None).normalize()).last()
    lengths = ((calendar["session_close"] - calendar["session_open"]) / MINUTE).astype(int)
    for name, (_, _, window) in SWING.items():
        df = swing(bars, name, cfg)
        days = calendar.index
        both = days.append(days[lengths > 240])
        minute = np.r_[np.zeros(len(days)), np.full((lengths > 240).sum(), 240)]
        all_keys = pd.DatetimeIndex(bar_keys(both, minute, name)).unique().sort_values()
        trades = {m: add_bps(run(df, cfg, symbol, m)) for m in (1, 2)}
        for t in trades.values():
            t["session"] = t["entry_time"].dt.tz_localize(None).dt.normalize()
        moved_bars = random_days(len(all_keys), RUNS, window, np.random.default_rng(SEED))
        daily = {m: marked_daily(t, closes) for m, t in trades.items()}
        out[name] = trades, swing_random(trades[1], df, all_keys, moved_bars, is_etf, cfg["costs"]), daily
    return symbol, out


def main():
    cfg = load_config()
    period, capital, rule = cfg["period"], cfg["account"]["starting_capital"], cfg["decision_rule"]
    usable = pd.read_csv(RESULTS / "data_quality.csv").set_index("symbol")["usable"]
    names = [s for s in symbols(cfg) if usable[s]]
    with ProcessPoolExecutor(5) as pool:
        done = dict(pool.map(study, names))
    all_days = sessions(period["start"], period["in_sample_end"])
    rows, log = [], []
    for g, members in verdict_groups(cfg).items():
        members = [s for s in members if s in done]
        days = {s: all_days.loc[listed_from(cfg, s):] for s in members}
        minutes = sum(((d["session_close"] - d["session_open"]) / MINUTE).sum() for d in days.values())
        for name in FRAMES:
            parts = [done[s][name] for s in members]
            held = name in SWING
            stats = {}
            for m in (1, 2):
                t = pd.concat([p[0][m] for p in parts], ignore_index=True)
                if held:
                    pnl = pd.DataFrame({s: p[2][m] for s, p in zip(members, parts)})
                    before = capital + pnl.cumsum() - pnl
                    returns = pnl.sum(axis=1) / before.where(pnl.notna()).sum(axis=1)
                else:
                    returns = daily_returns(t, {s: d.index for s, d in days.items()}, capital)
                stats[m] = summarise(t, returns, minutes)
            t = pd.concat([p[0][1] for p in parts], ignore_index=True)
            chance = sum(p[1]["net"] for p in parts) / sum(p[1]["n"] for p in parts)
            idx = block_indices(len(all_days), 63 if held else 10, RESAMPLES, np.random.default_rng(SEED))
            low, high = per_trade_interval(t, "net", all_days.index, idx)
            s = stats[1]
            marks = [low > rule["min_expectancy_ci_lower"], s["profit_factor"] > rule["min_profit_factor"],
                     percentile_of(t["net_bps"].mean(), chance) > rule["min_random_entry_percentile"],
                     stats[2]["net_return"] > 0, s["trades"] >= rule["min_trades"]]
            long, short = t[t["direction"] > 0], t[t["direction"] < 0]
            rows.append({"group": g, "bars": name, "trades": s["trades"], "win_rate": s["win_rate"],
                         "profit_factor": s["profit_factor"], "gross_bps": t["gross_bps"].mean(),
                         "net_bps": t["net_bps"].mean(), "net_usd": s["expectancy"], "ci_low": low, "ci_high": high,
                         "percentile": percentile_of(t["net_bps"].mean(), chance), "random_net_bps": chance.mean(),
                         "net_return": s["net_return"], "net_return_2x": stats[2]["net_return"], "sharpe": s["sharpe"],
                         "max_drawdown": s["max_drawdown"], "exposure": s["exposure"],
                         "bull_net_bps": long["net_bps"].mean(), "bull_trades": len(long),
                         "bear_net_bps": short["net_bps"].mean(), "bear_trades": len(short),
                         "marks_passed": sum(marks), "marks": "".join("PF"[not x] for x in marks)})
            size = INTRADAY.get(name) or SWING[name][1]
            log.append(trial_row("A_swing_4R" if held else "A_target_4R", g, s, period, minutes=size))
    out = pd.DataFrame(rows)
    out.round(5).to_csv(RESULTS / "timeframes.csv", index=False)

    key = ["variant", "group", "ema", "bar_minutes", "period"]
    old = pd.read_csv(RESULTS / "trials.csv").set_index(key)
    fresh = []
    for r in log:  # settings already on record must reproduce; only new ones are added
        k = tuple(r[c] for c in key)
        if k in old.index:
            same = np.allclose([old.loc[k, c] for c in ("trades", "net_return", "sharpe")], [r["trades"], r["net_return"], r["sharpe"]])
            print("on record", k[1], k[3], "reproduced" if same else f"DIFFERENT {old.loc[k].to_dict()} {r}")
        else:
            fresh.append(r)
    if fresh:
        log_trials(fresh)

    def block(g):
        x = out[out["group"] == g]
        return table(["Bars", "Trades", "Win rate", "Profit factor", "Before costs (bps)", "After costs (bps)", "Net per trade, 95% interval",
                      "Random entries beaten", "Net return", "At 2x costs", "Sharpe", "Bullish / bearish after costs (bps)", "Marks passed"],
                     [[r.bars, f"{r.trades:,}", f"{r.win_rate:.1%}", f"{r.profit_factor:.2f}", f"{r.gross_bps:+.2f}", f"{r.net_bps:+.2f}",
                       f"${r.ci_low:,.2f} to ${r.ci_high:,.2f}", f"{r.percentile:.0f}%", f"{r.net_return:+.1%}", f"{r.net_return_2x:+.1%}",
                       f"{r.sharpe:.2f}", f"{r.bull_net_bps:+.1f} / {r.bear_net_bps:+.1f}", f"{r.marks_passed} of 5"] for r in x.itertuples()])

    text = f"""# Variant A on bars from 1 minute to 1 week: development period

Source: {SOURCE}. {period['start']} to {period['in_sample_end']}. Shares, not options. 1x costs unless stated.
In-sample only, so this is **not** a verdict. {HINDSIGHT}

- **1 minute to 1 hour:** the frozen rules. VWAP resets daily and every trade closes the same day.
- **4 hours, 1 day, 1 week:** an adapted version. VWAP resets weekly, monthly and yearly, and trades are held overnight.
  Dividends and the cost of borrowing shares are left out. Bearish trades mean short selling and test the signal only.
- Every choice was fixed before the first run and is listed at the top of `scripts/timeframes.py`.
- Marks: 95% interval above zero, profit factor above 1.2, beats 95% of random entries, profitable at 2x costs, 100 trades.

""" + "\n\n".join(f"## {g}\n\n{block(g)}" for g in verdict_groups(cfg)) + "\n"
    (RESULTS / "timeframes.md").write_text(text)
    print(text)
    print(out[["group", "bars", "marks", "random_net_bps", "max_drawdown", "exposure", "bull_trades", "bear_trades"]].round(3).to_string())


if __name__ == "__main__":
    main()
