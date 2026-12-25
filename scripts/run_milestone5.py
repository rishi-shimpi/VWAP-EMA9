"""Milestone 5: the one run on the locked, out-of-sample period.

  --rehearse   the same steps on the end of the development period, written to data/derived/rehearsal
  --freeze     record the settings and code. Nothing locked can be loaded before this, or after a change
  (no option)  the run itself. It works once: a second start is refused
  --report     rewrite the report and chart from the saved run, without calculating anything
"""

import json
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from run_in_sample import (AQUA, BLUE, DERIVED, FORMATS, INK, MUTED, ORANGE, PRIMARY, RESULTS, SOURCE, breakdown,
                           log_trials, style, table, trial_row)
from run_milestone4 import (BLOCK, MULTIPLES, RESAMPLES, RUNS, WINDOW, WORKERS, hold_row, judge, pair, pass_marks,
                            robust_task, rule_rows)
from vwap_ema9.config import listed_from, load_config, symbols, verdict_groups
from vwap_ema9.data import sessions
from vwap_ema9.freeze import FREEZE_FILE, changed_since_freeze, fingerprints

WARM_UP = 40  # sessions loaded before the start so that indicators are settled; never traded
REHEARSAL = ("2021-06-01", "2023-09-06")
MARKER = RESULTS / "m5_run.json"
HINDSIGHT = ("The 20 stocks were chosen with 2026 information, from inside this period, "
             "so that group's results carry hindsight bias.")
NAMES = {"SPY": "SPY", "QQQ": "QQQ", "LARGE_CAPS": "Stock group"}


def freeze():
    if FREEZE_FILE.exists():
        sys.exit("already frozen")
    cfg = load_config()
    FREEZE_FILE.write_text(json.dumps({
        "frozen_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "verdict": "Variant A decides. Variant B is shown for information only.",
        "left_out": "GOOGL, AVGO and NOW, plus any symbol that fails the same data check on the locked period.",
        "checks": {"random_runs": RUNS, "random_window_sessions": WINDOW, "bootstrap_resamples": RESAMPLES,
                   "bootstrap_block_sessions": BLOCK, "warm_up_sessions": WARM_UP},
        "config": cfg, "files": fingerprints()}, indent=1))
    print("frozen", FREEZE_FILE)


def usable_symbols(cfg, rehearse):
    names = symbols(cfg)
    for file in ["data_quality.csv"] + ([] if rehearse else ["m5_data_quality.csv"]):
        passed = pd.read_csv(RESULTS / file).set_index("symbol")["usable"]
        names = [s for s in names if passed.get(s, False)]
    return names


def main():
    if "--freeze" in sys.argv:
        return freeze()
    rehearse, report_only = "--rehearse" in sys.argv, "--report" in sys.argv
    cfg = load_config()
    out, saved = RESULTS, DERIVED / "m5_calculations.pkl"
    start, end = cfg["period"]["out_of_sample_start"], cfg["period"]["end"]
    if rehearse:
        out = DERIVED / "rehearsal"
        out.mkdir(parents=True, exist_ok=True)
        saved, (start, end) = out / "m5_calculations.pkl", REHEARSAL
    elif not report_only:
        if changed_since_freeze() != []:
            sys.exit(f"not frozen, or changed since the freeze: {changed_since_freeze()}")
        if MARKER.exists():
            sys.exit(f"the locked period has already been run: {MARKER}")

    names = usable_symbols(cfg, rehearse)
    left_out = [s for s in symbols(cfg) if s not in names]
    groups = {g: [s for s in members if s in names] for g, members in verdict_groups(cfg).items()}
    days = {s: sessions(max(listed_from(cfg, s), pd.Timestamp(start)), end) for s in names}
    all_days = sessions(start, end).index

    if report_only:
        robust = pickle.loads(saved.read_bytes())
    else:
        if not rehearse:  # written first, so that even a run that fails is on record
            MARKER.write_text(json.dumps({"started": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                          "period": [start, end], "symbols": names}, indent=1))
        warm_from = sessions(cfg["period"]["start"], start).index[-1 - WARM_UP]
        with ProcessPoolExecutor(max_workers=WORKERS) as pool:
            robust = list(pool.map(robust_task, [(s, warm_from, start, end) for s in names]))
        saved.write_bytes(pickle.dumps(robust))

    trades, summary, res = judge(robust, groups, days, all_days, cfg["account"]["starting_capital"])
    if not rehearse:
        rule = cfg["entry"]["anticipated"]
        period = {"start": start, "in_sample_end": end}
        log_trials([trial_row(name, g, summary[v, 1, g], period)
                    for v, name in (("A", PRIMARY), ("B", f"B_k{rule['k']}_n{rule['n']}")) for g in groups])
    verdicts = {g: all(ok for *_, ok in pass_marks("A", cfg, summary, res, g)) for g in groups}
    title = "REHEARSAL on development data" if rehearse else "Milestone 5: the locked period"
    plot(res, start, end, out, title)
    write_report(cfg, title, start, end, groups, left_out, days, trades, summary, res, robust, verdicts, out)


def write_report(cfg, title, start, end, groups, left_out, days, trades, summary, res, robust, verdicts, out):
    g = list(groups)
    follow = pd.concat([r[3] for r in robust])
    hold = {r[0]: r[4] for r in robust}
    base = trades["A", 1]
    before = pd.read_csv(RESULTS / "trials.csv")
    before = before[(before["ema"] == 9) & (before["bar_minutes"] == 3) & (before["variant"] == PRIMARY)
                    & before["period"].str.endswith(cfg["period"]["in_sample_end"])].set_index("group")
    in_group = lambda x: follow["symbol"].isin(groups[x])
    a_and_b = [(v, x) for v in "AB" for x in g]
    label = lambda v, x: f"{v}, {x}"
    word = lambda x: "promising" if verdicts[x] else "**no demonstrated edge**"
    split = lambda v: table(["Costs", *g], [[f"{m}x" + (" (diagnostic only)" if m == 0 else ""),
                                             *(f"{summary[v, m, x]['net_return']:.1%}" for x in g)] for m in MULTIPLES])
    headline = lambda v: table(["", *g], [[name, *(f.format(summary[v, 1, x][k]) for x in g)] for name, k, f in FORMATS])
    per_stock = []
    for s in [s for members in groups.values() for s in members]:
        t = base[base["symbol"] == s]
        net = t["net"]
        per_stock.append([s, f"{len(t):,}", f"{(net > 0).mean():.1%}", f"{net[net > 0].sum() / -net[net <= 0].sum():.2f}",
                          f"${t['gross'].mean():.2f}", f"${net.mean():.2f}",
                          f"{net.sum() / cfg['account']['starting_capital']:.1%}"])
    direction = base["direction"].map({1: "Bullish", -1: "Bearish (signal test only)"})

    text = f"""# {title}

Source: {SOURCE}. {start} to {end}. Shares, not options.
Settings were frozen before this data was downloaded, and it was run once. {HINDSIGHT}
Costs are 1x unless stated. Both directions are included; bearish trades mean short selling and test the signal only.
LARGE_CAPS holds {len(groups['LARGE_CAPS'])} stocks. Left out for data gaps: {', '.join(left_out) or 'none'}.

## Verdict

{table(["Group", "Variant A"], [[x, word(x)] for x in g])}

Variant A had to pass all five marks. They were fixed before any real data was seen.

{table(["", *g], rule_rows("A", cfg, summary, res, g))}

Variant B, for information only:

{table(["", *g], rule_rows("B", cfg, summary, res, g))}

## Variant A at 1x costs

{headline("A")}

{split("A")}

![Value of $100 in variant A](m5_equity.png)

## Development period against locked period, variant A

{table(["", *(f"{x}, {p}" for x in g for p in ("development", "locked"))], [
    [name, *(f.format(v) for x in g for v in (before.loc[x, k], summary["A", 1, x][k]))]
    for name, k, f in (("Net return", "net_return", "{:.1%}"), ("Sharpe", "sharpe", "{:.2f}"),
                       ("Profit factor", "profit_factor", "{:.2f}"), ("Net per trade", "expectancy", "${:.2f}"),
                       ("Trades", "trades", "{:,}"))])}

The two periods differ in length, so compare the ratios and not the returns.

## Variant B at 1x costs (information only)

{headline("B")}

{split("B")}

{table(["Trades taken", *g], [
    [f"No cross within {cfg['entry']['anticipated']['max_bars_to_cross']} bars", *(f"{1 - follow.loc[in_group(x), 'in_time'].mean():.1%}" for x in g)],
    ["No cross by the end of that day", *(f"{1 - follow.loc[in_group(x), 'same_day'].mean():.1%}" for x in g)]])}

## Random entries

Each of {RUNS:,} runs copies every real trade's direction, time of day and holding time, but moves it to a random day
within {WINDOW} sessions. Average per trade in basis points (1 bp = 0.01%). Luck alone averages the 50th percentile.

{table(["Variant, group", "Strategy before costs", "Random, middle 95%", "Percentile", "Strategy after costs", "Random, middle 95%", "Percentile"],
       [[label(v, x), f"{res[v, x]['gross_bps']:+.2f}", pair(pd.Series(res[v, x]['random']['gross']).quantile([.025, .975]).tolist(), '{:+.2f}'), f"{res[v, x]['pct_gross']:.1f}%",
         f"{res[v, x]['net_bps']:+.2f}", pair(pd.Series(res[v, x]['random']['net']).quantile([.025, .975]).tolist(), '{:+.2f}'), f"{res[v, x]['pct_net']:.1f}%"] for v, x in a_and_b])}

## Confidence intervals

95% intervals from {RESAMPLES:,} resamples of the daily results, in blocks of {BLOCK} sessions.

{table(["Variant, group", "Sharpe", "95% interval", "Net per trade", "95% interval", "Before costs (bps)", "95% interval"],
       [[label(v, x), f"{summary[v, 1, x]['sharpe']:.2f}", pair(res[v, x]['ci_sharpe']), f"${summary[v, 1, x]['expectancy']:.2f}", pair(res[v, x]['ci_net'], '${:.2f}'),
         f"{res[v, x]['gross_bps']:+.2f}", pair(res[v, x]['ci_gross_bps'], '{:+.2f}')] for v, x in a_and_b])}

## Breakdowns, variant A

Average per trade in basis points, before costs / after costs, with trade count.

{table(["Direction", *g], breakdown(base, groups, direction))}

{table(["Year", *g], breakdown(base, groups, base["session"].dt.year))}

{table(["Entry hour (ET)", *g], breakdown(base, groups, base["entry_time"].dt.strftime("%H:00")))}

{table(["Prior 20-day volatility", *g], breakdown(base, groups, base["regime"]))}

## Without the best trades

{table(["Variant, group", "Total net", "Without best 5", "Without best 10"],
       [[label(v, x), *(f"${res[v, x]['best'][n]['net']:,.0f}" for n in (0, 5, 10))] for v, x in a_and_b])}

## Buy and hold over the same period

Price change only, without dividends. The stock group puts equal money in each stock and does not rebalance. Its return
is inflated by hindsight.

{table(["Group", "Buy and hold", "Sharpe", "Worst fall", "Variant A, net", "Variant B, net"], [hold_row(x, groups[x], hold, summary) for x in g])}

## Next to the reel

The reel's figures are unverified claims, on an unstated instrument.

{table(["", "Reel", *(label(v, x) for v, x in a_and_b)], [
    ["Trades per session (per symbol)", "about 0.5", *(f"{summary[v, 1, x]['trades'] / sum(len(days[s]) for s in groups[x]):.2f}" for v, x in a_and_b)],
    ["Win rate", "56.6%", *(f"{summary[v, 1, x]['win_rate']:.1%}" for v, x in a_and_b)],
    ["Profit factor", "1.92", *(f"{summary[v, 1, x]['profit_factor']:.2f}" for v, x in a_and_b)],
    ["Sharpe", "1.60 to 1.66", *(f"{summary[v, 1, x]['sharpe']:.2f}" for v, x in a_and_b)]])}

## Each symbol, variant A (for information only)

{table(["Symbol", "Trades", "Win rate", "Profit factor", "Before costs", "Net per trade", "Net return"], per_stock)}
"""
    (out / "m5_out_of_sample.md").write_text(text)
    print(text)


def plot(res, start, end, out, title):
    fig, ax = plt.subplots(figsize=(11, 5.5), dpi=130)
    for g, color in zip(NAMES, [BLUE, ORANGE, AQUA]):
        curve = 100 * (1 + res["A", g]["returns"]).cumprod()
        ax.plot(curve.index, curve, color=color, lw=2, label=f"{NAMES[g]}: ${curve.iloc[-1]:.0f} at the end")
    ax.axhline(100, color=MUTED, lw=0.8)
    ax.set_title(f"{title}. Variant A after costs: value of $100", loc="left", color=INK, fontsize=12)
    ax.set_ylabel("Value ($)", color=MUTED)
    ax.legend(frameon=False, labelcolor=INK, fontsize=9)
    style(ax)
    fig.text(0.07, 0.01, f"Data: {SOURCE}. {start} to {end}. {HINDSIGHT}", color=MUTED, fontsize=7)
    fig.savefig(out / "m5_equity.png", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
