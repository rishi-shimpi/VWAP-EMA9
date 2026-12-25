"""Milestone 3: variant A on the underlying, development period only.

Writes results/m3_in_sample.md, two charts and results/trials.csv.
"""

import copy
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from vwap_ema9.alpaca import SOURCE
from vwap_ema9.config import listed_from, load_config, symbols, verdict_groups
from vwap_ema9.data import MINUTE, load_bars, resample_bars, sessions
from vwap_ema9.engine import run
from vwap_ema9.indicators import add_indicators
from vwap_ema9.metrics import daily_returns, summarise
from vwap_ema9.signals import add_signals_a

ROOT = Path(__file__).resolve().parents[1]
RESULTS, DERIVED = ROOT / "results", ROOT / "data" / "derived"
MULTIPLES = [0, 1, 2, 3]
VARIANTS = {"A_target_4R": 4.0, "A_no_target": None}
PRIMARY = "A_target_4R"
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
BLUE, ORANGE, AQUA, GRAY = "#257de0", "#f47230", "#00b894", "#9c9c9c"
HINDSIGHT = "The 20 stocks were chosen with 2026 information, so that group carries hindsight bias."


def frame(symbol, cfg):
    bars = load_bars(symbol, listed_from(cfg, symbol), cfg["period"]["in_sample_end"], "alpaca")
    return add_signals_a(add_indicators(resample_bars(bars, cfg["bars"]["minutes"]).df, cfg), cfg)


def volatility_regime(df, start=None):
    """Calm, middle or volatile by session, from the 20 days before it, so it is known in advance."""
    close = df.groupby("session")["close"].last() * df.groupby("session")["split_factor"].last()
    vol = np.log(close).diff().rolling(20).std().shift().loc[start:]
    return pd.qcut(vol, 3, labels=["calm", "middle", "volatile"]).astype(object)


def with_target(cfg, target):
    cfg = copy.deepcopy(cfg)
    cfg["exit"]["take_profit_r"] = target
    return cfg


def backtest(symbol):
    cfg = load_config()
    df = frame(symbol, cfg)
    regime = volatility_regime(df)
    out = {}
    for name, target in VARIANTS.items():
        for m in MULTIPLES:
            t = run(df, with_target(cfg, target), symbol, m)
            out[name, m] = t.assign(regime=t["session"].map(regime))
    return symbol, out, int((df["signal"] != 0).sum())


def main():
    cfg = load_config()
    period = cfg["period"]
    quality = pd.read_csv(RESULTS / "data_quality.csv").set_index("symbol")["usable"]
    names = [s for s in symbols(cfg) if quality[s]]
    held_out = [s for s in symbols(cfg) if not quality[s]]
    groups = {g: [s for s in members if s in names] for g, members in verdict_groups(cfg).items()}
    with ProcessPoolExecutor(max_workers=4) as pool:
        done = list(pool.map(backtest, names))
    trades = {key: pd.concat([d[1][key] for d in done], ignore_index=True) for key in done[0][1]}
    signals = {d[0]: d[2] for d in done}
    days = {s: sessions(listed_from(cfg, s), period["in_sample_end"]) for s in names}

    def result(key, members):
        t = trades[key]
        t = t[t["symbol"].isin(members)]
        accounts = {s: days[s].index for s in members}
        returns = daily_returns(t, accounts, cfg["account"]["starting_capital"])
        minutes = sum(((days[s]["session_close"] - days[s]["session_open"]) / MINUTE).sum() for s in members)
        return summarise(t, returns, minutes), returns

    summary = {(v, m, g): result((v, m), members)[0] for v, m in trades for g, members in groups.items()}
    log_trials([trial_row(v, g, s, period) for (v, m, g), s in summary.items() if m == 1])
    DERIVED.mkdir(parents=True, exist_ok=True)
    base = trades[PRIMARY, 1]
    base.to_parquet(DERIVED / "m3_trades.parquet")
    write_report(cfg, summary, base, groups, names, held_out, days, signals, result)
    plot_equity({g: result((PRIMARY, 1), members)[1] for g, members in groups.items()}, period)
    plot_trades(base, cfg)


def trial_row(variant, group, s, period, ema=9, minutes=3):
    """One line of trials.csv, always at 1x costs."""
    return {"variant": variant, "group": group, "ema": ema, "bar_minutes": minutes,
            "period": f"{period['start']}..{period['in_sample_end']}", "source": SOURCE, "cost_multiple": 1,
            "trades": s["trades"], "net_return": round(s["net_return"], 5), "sharpe": round(s["sharpe"], 4),
            "profit_factor": round(s["profit_factor"], 4), "expectancy": round(s["expectancy"], 4)}


def log_trials(rows):
    path = RESULTS / "trials.csv"
    rows = pd.DataFrame(rows)
    if path.exists():  # a rerun replaces its own rows and keeps every other trial
        key = ["variant", "group", "ema", "bar_minutes", "period"]
        old = pd.read_csv(path)
        old = old[~old.set_index(key).index.isin(rows.set_index(key).index)]
        rows = pd.concat([old, rows]) if len(old) else rows
    rows.to_csv(path, index=False)


FORMATS = [
    ("Net return", "net_return", "{:.1%}"), ("CAGR", "cagr", "{:.1%}"), ("Volatility", "volatility", "{:.1%}"),
    ("Sharpe", "sharpe", "{:.2f}"), ("Sortino", "sortino", "{:.2f}"), ("Max drawdown", "max_drawdown", "{:.1%}"),
    ("Longest drawdown (days)", "drawdown_days", "{:,}"), ("Trades", "trades", "{:,}"),
    ("Win rate", "win_rate", "{:.1%}"), ("Average win", "avg_win", "${:.2f}"), ("Average loss", "avg_loss", "${:.2f}"),
    ("Profit factor", "profit_factor", "{:.2f}"), ("Net per trade", "expectancy", "${:.2f}"),
    ("Before costs, per trade", "gross_per_trade", "${:.2f}"), ("Costs per trade", "cost_per_trade", "${:.2f}"),
    ("Longest losing streak", "longest_losing_streak", "{}"), ("Minutes held", "avg_minutes_held", "{:.0f}"),
    ("Time in market", "exposure", "{:.0%}"),
    ("Break-even slippage per side (bps)", "breakeven_slippage_bps", "{:.2f}"),
]


def table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|---" + "|---:" * (len(header) - 1) + "|"]
    return "\n".join(lines + ["| " + " | ".join(str(x) for x in row) + " |" for row in rows])


def breakdown(base, groups, by):
    """Average result per trade in basis points of the position, before and after costs."""
    value = base["shares"] * base["entry_price"]
    t = base.assign(by=by, gross_bps=1e4 * base["gross"] / value, net_bps=1e4 * base["net"] / value)
    rows = []
    for label in sorted(t["by"].dropna().unique()):
        row = [label]
        for members in groups.values():
            x = t[(t["by"] == label) & t["symbol"].isin(members)]
            row.append(f"{x['gross_bps'].mean():+.2f} / {x['net_bps'].mean():+.2f} ({len(x):,})" if len(x) else "-")
        rows.append(row)
    return rows


def write_report(cfg, summary, base, groups, names, held_out, days, signals, result):
    g = list(groups)
    direction = base["direction"].map({1: "Bullish", -1: "Bearish (signal test only)"})
    hour = base["entry_time"].dt.strftime("%H:00")
    per_stock = []
    for s in names:
        r = result((PRIMARY, 1), [s])[0]
        per_stock.append([s, f"{r['trades']:,}", f"{r['trades'] / len(days[s]):.2f}", f"{r['win_rate']:.1%}",
                          f"{r['profit_factor']:.2f}", f"${r['gross_per_trade']:.2f}", f"${r['cost_per_trade']:.2f}",
                          f"${r['expectancy']:.2f}", f"{r['net_return']:.1%}"])
    reasons = base.groupby("exit_reason").agg(n=("net", "size"), gross=("gross", "mean"), net=("net", "mean"))
    text = f"""# Milestone 3: variant A, development period

Source: {SOURCE}. {cfg['period']['start']} to {cfg['period']['in_sample_end']}. Shares, not options.
In-sample only, so this is **not** the verdict. {HINDSIGHT}

Each symbol has its own ${cfg['account']['starting_capital']:,} account. Results include both directions and 1x costs
unless stated. Bearish trades mean short selling here, which tests the signal only.
LARGE_CAPS holds {len(groups['LARGE_CAPS'])} stocks. Held out for failing the data check: {', '.join(held_out) or 'none'}.

## Results at 1x costs

{table(["", *g], [[label, *(f.format(summary[PRIMARY, 1, x][k]) for x in g)] for label, k, f in FORMATS])}

## Cost sensitivity (net return)

{table(["Costs", *g], [[f"{m}x" + (" (diagnostic only)" if m == 0 else ""), *(f"{summary[PRIMARY, m, x]['net_return']:.1%}" for x in g)] for m in MULTIPLES])}

## With and without the take-profit (1x costs)

{table(["", *g], [[v, *(f"{summary[v, 1, x]['net_return']:.1%}, PF {summary[v, 1, x]['profit_factor']:.2f}" for x in g)] for v in VARIANTS])}

## Breakdowns

Average per trade in basis points of the position (1 bp = 0.01%), before costs / after costs, with trade count.

{table(["Direction", *g], breakdown(base, groups, direction))}

{table(["Year", *g], breakdown(base, groups, base["session"].dt.year))}

{table(["Entry hour (ET)", *g], breakdown(base, groups, hour))}

{table(["Prior 20-day volatility", *g], breakdown(base, groups, base["regime"]))}

{table(["Exit", "Trades", "Before costs", "After costs"], [[k, f"{int(r.n):,}", f"${r.gross:.2f}", f"${r.net:.2f}"] for k, r in reasons.iterrows()])}

## Each symbol (for information only)

{table(["Symbol", "Trades", "Per session", "Win rate", "Profit factor", "Before costs", "Costs", "Net per trade", "Net return"], per_stock)}

Signals seen: {sum(signals.values()):,}. Trades taken: {len(base):,}. The rest came while a trade was open or before a missing bar.
"""
    (RESULTS / "m3_in_sample.md").write_text(text)
    print(text)


def style(ax):
    ax.grid(color=GRID, lw=0.7)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=8)


def plot_equity(returns, period):
    fig, ax = plt.subplots(figsize=(11, 5.5), dpi=130)
    for (name, r), color in zip(returns.items(), [BLUE, ORANGE, AQUA]):
        curve = 100 * (1 + r).cumprod()
        ax.plot(curve.index, curve, color=color, lw=2, label=name.replace("_", " ").title() if "_" in name else name)
    ax.axhline(100, color=MUTED, lw=0.8)
    ax.set_title("Variant A after costs: value of $100, development period", loc="left", color=INK, fontsize=12)
    ax.set_ylabel("Value ($)", color=MUTED)
    ax.legend(frameon=False, labelcolor=INK, fontsize=9)
    style(ax)
    fig.text(0.07, 0.01, f"Data: {SOURCE}. In-sample only. {HINDSIGHT}", color=MUTED, fontsize=7.5)
    fig.savefig(RESULTS / "m3_equity.png", bbox_inches="tight")
    plt.close(fig)


def plot_trades(base, cfg, n=10, seed=3):
    """Ten trades drawn at random, whatever their result, for checking by eye."""
    picked = base.sample(n, random_state=seed).sort_values("entry_time")
    frames = {s: frame(s, cfg) for s in picked["symbol"].unique()}
    fig, axes = plt.subplots(5, 2, figsize=(14, 20), dpi=110)
    for ax, t in zip(axes.flat, picked.itertuples()):
        day = frames[t.symbol][frames[t.symbol]["session"] == t.session]
        view = day[(day.index >= t.signal_time - 60 * MINUTE) & (day.index <= t.exit_time + 30 * MINUTE)]
        x = view["close_time"].dt.tz_localize(None)
        ax.vlines(x, view["low"], view["high"], color=GRAY, lw=1.2)
        ax.plot(x, view["close"], ".", color=GRAY, ms=4, label="High-low range and close")
        ax.plot(x, view["ema"], color=BLUE, lw=2, label="EMA 9")
        ax.plot(x, view["vwap"], color=ORANGE, lw=2, label="VWAP")
        entry = "^" if t.direction > 0 else "v"
        ax.plot(t.entry_time.tz_localize(None), t.entry_price, entry, color=INK, ms=10, label="Entry")
        ax.plot(t.exit_time.tz_localize(None), t.exit_price, "X", color=INK, mfc="white", ms=10, label="Exit")
        ax.axvline(t.signal_time.tz_localize(None), color=MUTED, lw=0.8, ls=":", label="Signal bar closes")
        side = "Bullish" if t.direction > 0 else "Bearish"
        ax.set_title(f"{t.symbol} {t.session:%Y-%m-%d}, {side}: {t.exit_reason.replace('_', ' ')}, net ${t.net:+.2f}",
                     loc="left", color=INK, fontsize=10)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
        style(ax)
    handles, labels = axes.flat[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=6, frameon=False, bbox_to_anchor=(0.5, 0.915), labelcolor=INK)
    fig.suptitle("Ten randomly chosen trades, times in ET", y=0.93, color=INK, fontsize=13)
    fig.text(0.125, 0.09, f"Data: {SOURCE}. In-sample only.", color=MUTED, fontsize=9)
    fig.savefig(RESULTS / "m3_random_trades.png", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
