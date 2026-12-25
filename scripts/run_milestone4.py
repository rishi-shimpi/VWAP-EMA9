"""Milestone 4: variant B and the robustness checks, development period only.

Writes results/m4_robustness.md, results/m4_surface.csv, one chart, and adds every
setting tried to results/trials.csv.

The calculations take a few minutes and are saved in data/derived. To reuse saved ones, add
--keep-surface (the 64-setting grid) or --keep-checks (everything else), or both to
rewrite only the report and chart.
"""

import copy
import pickle
import sys
import zlib
from concurrent.futures import ProcessPoolExecutor

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from run_in_sample import (DERIVED, FORMATS, HINDSIGHT, INK, MUTED, PRIMARY, RESULTS, SOURCE, log_trials, style, table,
                           trial_row, volatility_regime)
from vwap_ema9.config import listed_from, load_config, symbols, verdict_groups
from vwap_ema9.data import MINUTE, load_bars, resample_bars, sessions
from vwap_ema9.engine import run
from vwap_ema9.indicators import add_indicators
from vwap_ema9.metrics import daily_returns, summarise
from vwap_ema9.robustness import (add_bps, block_indices, buy_and_hold, cross_follow_through, deflated_sharpe,
                                  per_trade_interval, percentile_of, random_days,
                                  random_entries, sharpe_interval, without_best)
from vwap_ema9.signals import add_signals_a, add_signals_b

EMAS, SIZES = range(5, 21), [1, 2, 3, 5]
MULTIPLES = [0, 1, 2, 3]
RUNS, WINDOW, RESAMPLES, BLOCK, SEED = 1000, 60, 5000, 10, 20261225
WORKERS = 6  # leaves two of the eight cores free
SIZE_COLORS = ["#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]


def bars_for(symbol, cfg, minutes, start=None, end=None):
    first = max(listed_from(cfg, symbol), pd.Timestamp(start or cfg["period"]["start"]))
    return resample_bars(load_bars(symbol, first, end or cfg["period"]["in_sample_end"], "alpaca"), minutes).df


def surface_task(job):
    """Variant A at every EMA length for one symbol and bar size, totalled by day."""
    symbol, minutes = job
    cfg = copy.deepcopy(load_config())
    bars = bars_for(symbol, cfg, minutes)
    out = {}
    for length in EMAS:
        cfg["indicators"]["ema_length"] = length
        t = add_bps(run(add_signals_a(add_indicators(bars, cfg), cfg), cfg, symbol))
        t = t.assign(trades=1, wins=t["net"].clip(lower=0), losses=-t["net"].clip(upper=0))
        daily = t.groupby("session")[["net", "gross_bps", "net_bps", "trades", "wins", "losses"]].sum()
        out[length, minutes] = daily.reset_index().assign(symbol=symbol)
    return out


def robust_task(job):
    """Both variants at the standard settings, with random entries and buy and hold.

    `warm_from` loads earlier days so that the indicators are settled by `start`.
    No trade, random day or statistic uses them.
    """
    symbol, warm_from, start, end = job
    cfg = load_config()
    bars = add_indicators(bars_for(symbol, cfg, cfg["bars"]["minutes"], warm_from, end), cfg)
    is_etf = symbol in cfg["universe"]["etfs"]
    regime = volatility_regime(bars, start)
    a, b = add_signals_a(bars, cfg), add_signals_b(bars, cfg)
    a, b, bars = (x[x["session"] >= pd.Timestamp(start)] for x in (a, b, bars))
    trades = {("A", m): add_bps(run(a, cfg, symbol, m)) for m in MULTIPLES}
    trades |= {("B", m): add_bps(run(b, cfg, symbol, m, anticipated=True)) for m in MULTIPLES}
    trades = {k: t.assign(regime=t["session"].map(regime)) for k, t in trades.items()}
    calendar = sessions(start, end).index
    moved_to = random_days(len(calendar), RUNS, WINDOW, np.random.default_rng(SEED))  # the same for every symbol
    chance = {
        v: random_entries(trades[v, 1], bars, is_etf, cfg["costs"], cfg["bars"]["minutes"], calendar, moved_to,
                          np.random.default_rng([SEED, zlib.crc32(symbol.encode()), k]))
        for k, v in enumerate("AB")
    }
    wait = cfg["entry"]["anticipated"]["max_bars_to_cross"]
    follow = cross_follow_through(b, trades["B", 1]["signal_time"], wait).assign(symbol=symbol)
    hold = buy_and_hold(bars, sessions(max(listed_from(cfg, symbol), pd.Timestamp(start)), end).index)
    return symbol, trades, chance, follow, hold


def saved_or_run(name, task, jobs):
    path = DERIVED / f"m4_{name}.pkl"
    if f"--keep-{name}" in sys.argv:
        return pickle.loads(path.read_bytes())
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        done = list(pool.map(task, jobs))
    path.write_bytes(pickle.dumps(done))
    return done


def returns_of(t, members, days, capital):
    return daily_returns(t, {s: days[s].index for s in members}, capital)


def judge(robust, groups, days, all_days, capital):
    """Headline figures for every variant, cost level and group, and the luck checks at 1x costs."""
    trades = {k: pd.concat([r[1][k] for r in robust], ignore_index=True) for k in robust[0][1]}
    idx = block_indices(len(all_days), BLOCK, RESAMPLES, np.random.default_rng(SEED))
    summary, res = {}, {}
    for (v, m), t in trades.items():
        for g, members in groups.items():
            x = t[t["symbol"].isin(members)]
            r = returns_of(x, members, days, capital)
            minutes = sum(((days[s]["session_close"] - days[s]["session_open"]) / MINUTE).sum() for s in members)
            summary[v, m, g] = summarise(x, r, minutes)
            if m != 1:
                continue
            chance = {k: sum(rb[2][v][k] for rb in robust if rb[0] in members) for k in ("gross", "net", "n")}
            random = {k: chance[k] / chance["n"] for k in ("gross", "net")}
            res[v, g] = {
                "returns": r, "random": random, "gross_bps": x["gross_bps"].mean(), "net_bps": x["net_bps"].mean(),
                "pct_gross": percentile_of(x["gross_bps"].mean(), random["gross"]),
                "pct_net": percentile_of(x["net_bps"].mean(), random["net"]),
                "ci_sharpe": sharpe_interval(r, idx),
                "ci_net": per_trade_interval(x, "net", all_days, idx),
                "ci_gross_bps": per_trade_interval(x, "gross_bps", all_days, idx),
                "best": {n: without_best(x, n) for n in (0, 5, 10)},
            }
    return trades, summary, res


def main():
    cfg = load_config()
    period, capital = cfg["period"], cfg["account"]["starting_capital"]
    quality = pd.read_csv(RESULTS / "data_quality.csv").set_index("symbol")["usable"]
    names = [s for s in symbols(cfg) if quality[s]]
    held_out = [s for s in symbols(cfg) if not quality[s]]
    groups = {g: [s for s in members if s in names] for g, members in verdict_groups(cfg).items()}
    days = {s: sessions(listed_from(cfg, s), period["in_sample_end"]) for s in names}
    all_days = sessions(period["start"], period["in_sample_end"]).index

    # 1-minute jobs are the longest, so they start first.
    surface = saved_or_run("surface", surface_task, [(s, m) for m in SIZES for s in names])
    whole = (period["start"], period["start"], period["in_sample_end"])
    robust = saved_or_run("checks", robust_task, [(s, *whole) for s in names])

    # Parameter surface
    cells, cell_returns = [], {}
    for key in {k: None for part in surface for k in part}:
        t = pd.concat([part[key] for part in surface if key in part])
        for g, members in groups.items():
            x = t[t["symbol"].isin(members)]
            r = returns_of(x, members, days, capital)
            cell_returns[(g, *key)] = r
            total = x[["net", "gross_bps", "net_bps", "trades", "wins", "losses"]].sum()
            cells.append({"group": g, "ema": key[0], "bar_minutes": key[1], "trades": int(total["trades"]),
                          "net_return": (1 + r).prod() - 1, "sharpe": r.mean() / r.std() * np.sqrt(252),
                          "profit_factor": total["wins"] / total["losses"],
                          "expectancy": total["net"] / total["trades"],
                          "gross_bps": total["gross_bps"] / total["trades"],
                          "net_bps": total["net_bps"] / total["trades"]})
    cells = pd.DataFrame(cells)
    cells.assign(source=SOURCE).round(5).to_csv(RESULTS / "m4_surface.csv", index=False)

    # Standard settings, both variants
    follow = pd.concat([r[3] for r in robust])
    hold = {r[0]: r[4] for r in robust}
    _, summary, res = judge(robust, groups, days, all_days, capital)

    rule = cfg["entry"]["anticipated"]
    b_name = f"B_k{rule['k']}_n{rule['n']}"
    log_trials([trial_row(PRIMARY, c["group"], c, period, int(c["ema"]), int(c["bar_minutes"]))
                for c in cells.to_dict("records")]
               + [trial_row(b_name, g, summary["B", 1, g], period) for g in groups])
    trials = pd.read_csv(RESULTS / "trials.csv")

    plot_surface(cells, groups)
    write_report(cfg, groups, cells, cell_returns, summary, res, follow, hold, trials, days, held_out)


def pair(ci, f="{:.2f}"):
    return f"{f.format(ci[0])} to {f.format(ci[1])}"


def pass_marks(v, cfg, summary, res, x):
    """The decision rule for one variant and group: (what is asked, the figure, whether it passed)."""
    d, s, r = cfg["decision_rule"], summary[v, 1, x], res[v, x]
    assert d["profitable_at_cost_multiple"] == 2
    double = summary[v, 2, x]["net_return"]
    return [
        ("average net per trade, 95% interval above zero", pair(r["ci_net"], "${:.2f}"),
         s["expectancy"] > 0 and r["ci_net"][0] > d["min_expectancy_ci_lower"]),
        (f"profit factor above {d['min_profit_factor']}", f"{s['profit_factor']:.2f}",
         s["profit_factor"] > d["min_profit_factor"]),
        (f"beats {d['min_random_entry_percentile']}% of random entries (after costs)", f"{r['pct_net']:.0f}%",
         r["pct_net"] > d["min_random_entry_percentile"]),
        ("profitable at 2x costs", f"{double:.1%}", double > 0),
        (f"at least {d['min_trades']} trades", f"{s['trades']:,}", s["trades"] >= d["min_trades"]),
    ]


def rule_rows(v, cfg, summary, res, g):
    marks = [pass_marks(v, cfg, summary, res, x) for x in g]
    return [[f"{v}: {row[0][0]}", *(f"{shown}, {'pass' if ok else '**fail**'}" for _, shown, ok in row)]
            for row in zip(*marks)]


def hold_row(x, members, hold, summary):
    # Equal money in each stock at its first open, never rebalanced.
    value = pd.DataFrame({s: (1 + hold[s]).cumprod() for s in members}).fillna(1.0)
    start = pd.concat([pd.Series([float(len(members))]), value.sum(axis=1)])
    r = start.pct_change().dropna()
    total = value.sum(axis=1).iloc[-1] / len(members) - 1
    drop = (start / start.cummax() - 1).min()
    return [x, f"{total:+.0%}", f"{r.mean() / r.std() * np.sqrt(252):.2f}", f"{drop:.0%}",
            f"{summary['A', 1, x]['net_return']:+.1%}", f"{summary['B', 1, x]['net_return']:+.1%}"]


def write_report(cfg, groups, cells, cell_returns, summary, res, follow, hold, trials, days, held_out):
    g = list(groups)
    def surface_rows(name):
        rows = []
        for e in EMAS:
            row = [e]
            for m in SIZES:
                c = cells[(cells["group"] == name) & (cells["ema"] == e) & (cells["bar_minutes"] == m)].iloc[0]
                row.append(f"{c['gross_bps']:+.2f} / {c['net_bps']:+.2f}")
            rows.append(row)
        return rows

    def surface_summary(name):
        c = cells[cells["group"] == name]
        best = c.loc[c["sharpe"].idxmax()]
        return [name, f"{(c['net_return'] > 0).sum()} of {len(c)}", f"{(c['gross_bps'] > 0).sum()} of {len(c)}",
                f"EMA {best['ema']:.0f}, {best['bar_minutes']:.0f}-minute",
                f"{best['net_return']:.1%}", f"{best['profit_factor']:.2f}", f"{best['sharpe']:.2f}"]

    def deflated_rows():
        rows = []
        for x in g:
            sharpes = trials.loc[trials["group"] == x, "sharpe"]
            c = cells[cells["group"] == x]
            best = c.loc[c["sharpe"].idxmax()]
            for label, r in [("A", res["A", x]["returns"]), ("B", res["B", x]["returns"]),
                             ("Best grid cell", cell_returns[x, int(best["ema"]), int(best["bar_minutes"])])]:
                luck, p = deflated_sharpe(r, sharpes)
                rows.append([x, label, len(sharpes), f"{r.mean() / r.std() * np.sqrt(252):.2f}", f"{luck:.2f}", f"{p:.1%}"])
        return rows

    in_group = lambda x: follow["symbol"].isin(groups[x])
    rate = lambda v, x: summary[v, 1, x]["trades"] / sum(len(days[s]) for s in groups[x])
    rule = cfg["entry"]["anticipated"]
    a_and_b = [(v, x) for v in "AB" for x in g]
    label = lambda v, x: f"{v}, {x}"

    text = f"""# Milestone 4: variant B and robustness, development period

Source: {SOURCE}. {cfg['period']['start']} to {cfg['period']['in_sample_end']}. Shares, not options.
In-sample only, so this is **not** the verdict. {HINDSIGHT}
Costs are 1x unless stated. Both directions are included; bearish trades mean short selling and test the signal only.
LARGE_CAPS holds {len(groups['LARGE_CAPS'])} stocks. {', '.join(held_out)} are held out for data gaps.

- **Variant A:** enter after the cross is confirmed.
- **Variant B:** enter just before it. EMA 9 is within {rule['k']} x ATR of VWAP and has closed in for {rule['n']} bars running.

## The pass marks, applied to the development period

The verdict uses the same marks on the locked period. This table only shows where things stand.

{table(["", *g], rule_rows("A", cfg, summary, res, g) + rule_rows("B", cfg, summary, res, g))}

## Variant B at 1x costs

{table(["", *g], [[name, *(f.format(summary["B", 1, x][k]) for x in g)] for name, k, f in FORMATS])}

{table(["Costs", *g], [[f"{m}x" + (" (diagnostic only)" if m == 0 else ""), *(f"{summary['B', m, x]['net_return']:.1%}" for x in g)] for m in MULTIPLES])}

### Anticipated crosses that never happened

{table(["Trades taken", *g], [
    [f"No cross within {rule['max_bars_to_cross']} bars", *(f"{1 - follow.loc[in_group(x), 'in_time'].mean():.1%}" for x in g)],
    ["No cross by the end of that day", *(f"{1 - follow.loc[in_group(x), 'same_day'].mean():.1%}" for x in g)]])}

## Random entries

Each of {RUNS:,} runs copies every real trade's direction, time of day and holding time, but moves it to a random day
within {WINDOW} sessions. Trades from one day move together, in every stock, because they share the same market.
The random trades have no EMA stop: they simply last as long as the real ones. Figures are the average per trade in basis points (1 bp = 0.01%).
The percentile is the share of random runs the strategy beats; luck alone averages 50%.

{table(["Variant, group", "Strategy before costs", "Random, middle 95%", "Percentile", "Strategy after costs", "Random, middle 95%", "Percentile"],
       [[label(v, x), f"{res[v, x]['gross_bps']:+.2f}", pair(np.percentile(res[v, x]['random']['gross'], [2.5, 97.5]), '{:+.2f}'), f"{res[v, x]['pct_gross']:.1f}%",
         f"{res[v, x]['net_bps']:+.2f}", pair(np.percentile(res[v, x]['random']['net'], [2.5, 97.5]), '{:+.2f}'), f"{res[v, x]['pct_net']:.1f}%"] for v, x in a_and_b])}

## Confidence intervals

95% intervals from {RESAMPLES:,} resamples of the daily results, in blocks of {BLOCK} sessions.

{table(["Variant, group", "Sharpe", "95% interval", "Net per trade", "95% interval", "Before costs (bps)", "95% interval"],
       [[label(v, x), f"{summary[v, 1, x]['sharpe']:.2f}", pair(res[v, x]['ci_sharpe']), f"${summary[v, 1, x]['expectancy']:.2f}", pair(res[v, x]['ci_net'], '${:.2f}'),
         f"{res[v, x]['gross_bps']:+.2f}", pair(res[v, x]['ci_gross_bps'], '{:+.2f}')] for v, x in a_and_b])}

## Other settings: EMA 5 to 20, bars of 1, 2, 3 and 5 minutes

Variant A, with the same exits. {len(EMAS) * len(SIZES)} settings for each group. "Best" is the highest Sharpe after costs.

{table(["Group", "Profitable after costs", "Positive before costs", "Best setting", "Its net return", "Its profit factor", "Its Sharpe"], [surface_summary(x) for x in g])}

![Average result per trade for every setting](m4_surface.png)

Average per trade in basis points, before costs / after costs. Full figures are in `m4_surface.csv`.

""" + "\n\n".join(f"**{x}**\n\n" + table(["EMA", *(f"{m}-minute" for m in SIZES)], surface_rows(x)) for x in g) + f"""

## Allowing for the number of settings tried

The deflated Sharpe ratio asks whether a result beats the best Sharpe that luck alone would give, after this many tries.
A convincing result would be above 95%. The luck benchmark comes from how much Sharpe varies between settings. Here
that is mostly because some settings trade more and pay more costs, so the benchmark is too high, most of all for the
stock group. It makes no difference to the conclusion, because every Sharpe is below zero. Many settings are close relatives, so the true number of independent tries is lower.

{table(["Group", "Result", "Settings tried", "Sharpe", "Luck benchmark", "Probability of beating it"], deflated_rows())}

## Without the best trades

{table(["Variant, group", "Total net", "Without best 5", "Without best 10", "Profit factor", "Without best 10"],
       [[label(v, x), *(f"${res[v, x]['best'][n]['net']:,.0f}" for n in (0, 5, 10)), f"{res[v, x]['best'][0]['profit_factor']:.3f}", f"{res[v, x]['best'][10]['profit_factor']:.3f}"] for v, x in a_and_b])}

## Buy and hold over the same period

Price change only, without dividends. The stock group puts equal money in each stock and does not rebalance.
Its return is inflated by hindsight: these are stocks already known to have done well.

{table(["Group", "Buy and hold", "Sharpe", "Worst fall", "Variant A, net", "Variant B, net"], [hold_row(x, groups[x], hold, summary) for x in g])}

## Next to the reel

The reel's figures are unverified claims, over a different and unstated instrument and period.

{table(["", "Reel", *(f"A, {x}" for x in g), *(f"B, {x}" for x in g)], [
    ["Trades per session", "about 0.5", *(f"{rate(v, x):.2f}" for v, x in a_and_b)],
    ["Win rate", "56.6%", *(f"{summary[v, 1, x]['win_rate']:.1%}" for v, x in a_and_b)],
    ["Profit factor", "1.92", *(f"{summary[v, 1, x]['profit_factor']:.2f}" for v, x in a_and_b)],
    ["Sharpe", "1.60 to 1.66", *(f"{summary[v, 1, x]['sharpe']:.2f}" for v, x in a_and_b)]])}

The rate for the stock group is per stock.
"""
    (RESULTS / "m4_robustness.md").write_text(text)
    print(text)


def plot_surface(cells, groups):
    fig, axes = plt.subplots(2, 3, figsize=(13, 7.5), dpi=130, sharex=True, sharey="row")
    for col, name in enumerate(groups):
        for row, (column, title) in enumerate([("gross_bps", "before costs (diagnostic only)"), ("net_bps", "after costs")]):
            ax = axes[row, col]
            for size, color in zip(SIZES, SIZE_COLORS):
                c = cells[(cells["group"] == name) & (cells["bar_minutes"] == size)].sort_values("ema")
                ax.plot(c["ema"], c[column], color=color, lw=2, label=f"{size}-minute bars")
            here = cells[(cells["group"] == name) & (cells["bar_minutes"] == 3) & (cells["ema"] == 9)]
            ax.plot(here["ema"], here[column], "o", color=INK, ms=8, mec="white", mew=2, ls="none", label="The tested rule: EMA 9, 3-minute")
            ax.axhline(0, color=MUTED, lw=1)
            ax.set_title(f"{name}, {title}", loc="left", color=INK, fontsize=10)
            ax.set_xticks([5, 8, 11, 14, 17, 20])
            style(ax)
        axes[1, col].set_xlabel("EMA length", color=MUTED, fontsize=9)
    for ax in axes[:, 0]:
        ax.set_ylabel("Average per trade (bps)", color=MUTED, fontsize=9)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper left", ncol=5, frameon=False, bbox_to_anchor=(0.08, 0.955), labelcolor=INK, fontsize=9)
    fig.suptitle("Variant A at 64 settings: average result per trade, development period", x=0.085, y=0.985, ha="left", color=INK, fontsize=13)
    fig.text(0.085, 0.015, f"Data: {SOURCE}. In-sample only. {HINDSIGHT}", color=MUTED, fontsize=7.5)
    fig.subplots_adjust(top=0.87, bottom=0.1, left=0.085, right=0.98, hspace=0.2, wspace=0.08)
    fig.savefig(RESULTS / "m4_surface.png")
    plt.close(fig)


if __name__ == "__main__":
    main()
