"""Does the cross itself carry information? Development period only, no exit rules, no trades.

Test 1 (direction): price change after a cross, in the direction of the cross.
Test 2 (size): how far price moves after a cross, either way. Buying options needs large moves.

Every cross in the entry window counts, measured from the next bar's open. The comparison is the same
symbol, direction and time of day on a random day within 60 sessions, 1,000 times. All symbols share the
random days, so crosses that fell together stay together.

Pass marks, written before the first run:
  Test 1: beats 95% of random runs at two neighbouring horizons, and the average there exceeds a round trip's costs.
  Test 2: beats 95% of random runs at two neighbouring horizons, both in basis points and relative to ATR.
"""

from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from run_in_sample import HINDSIGHT, RESULTS, SOURCE, frame, table
from vwap_ema9.config import load_config, symbols, verdict_groups
from vwap_ema9.costs import trade_costs
from vwap_ema9.data import sessions
from vwap_ema9.robustness import block_indices, interval, random_days

RUNS, WINDOW, BLOCK, RESAMPLES, SEED = 1000, 60, 10, 5000, 20261225
HORIZONS = [1, 2, 3, 5, 10, 20, None]  # in 3-minute bars; None is 3 minutes before the close
LABELS = ["3 min", "6 min", "9 min", "15 min", "30 min", "60 min", "to 15:57"]
KINDS = ["direction", "size_bps", "size_atr"]


def study(symbol):
    cfg = load_config()
    df = frame(symbol, cfg)
    calendar = sessions(cfg["period"]["start"], cfg["period"]["in_sample_end"])
    row, col = calendar.index.get_indexer(df["session"]), df["bar"].to_numpy()
    price, atr = np.full((len(calendar), 160), np.nan), np.full((len(calendar), 160), np.nan)
    price[row, col] = df["open"]
    atr[row, col + 1] = df["atr"]  # known at the close of the bar before the entry
    last = (((calendar["session_close"] - calendar["session_open"]).dt.total_seconds() / 180).astype(int) - 1).to_numpy()

    s = np.flatnonzero(df["signal"].to_numpy())
    day, slot, side = row[s], col[s] + 1, df["signal"].to_numpy()[s]
    moved = random_days(len(calendar), RUNS, WINDOW, np.random.default_rng(SEED))

    def measure(d):
        """Sum and count for each kind and horizon, plus the raw values, for crosses placed on days `d`."""
        start, scale = price[d, slot], atr[d, slot]
        out = []
        for h in HORIZONS:
            end = last[d] if h is None else slot + h
            move = price[d, end] - start
            move = np.where((end <= last[d]) & (end > slot), move, np.nan)
            out.append([1e4 * side * move / start, 1e4 * np.abs(move) / start, np.abs(move) / scale])
        return np.array(out)  # horizon, kind, cross

    real = measure(day)
    sums, counts = [], []
    for r in moved:
        x = measure(r[day])
        ok = np.isfinite(x)
        sums.append(np.where(ok, x, 0).sum(axis=2))
        counts.append(ok.sum(axis=2))
    entry = price[day, slot]
    slip, fees = trade_costs(side, 1, entry, entry, symbol in cfg["universe"]["etfs"], cfg["costs"])
    cost = 1e4 * (slip + fees) / entry
    return symbol, day, real, np.array(sums), np.array(counts), cost


def main():
    cfg = load_config()
    usable = pd.read_csv(RESULTS / "data_quality.csv").set_index("symbol")["usable"]
    names = [s for s in symbols(cfg) if usable[s]]
    with ProcessPoolExecutor(4) as pool:
        done = {r[0]: r for r in pool.map(study, names)}
    n_days = len(sessions(cfg["period"]["start"], cfg["period"]["in_sample_end"]))
    idx = block_indices(n_days, BLOCK, RESAMPLES, np.random.default_rng(SEED))
    rows = []
    for g, members in verdict_groups(cfg).items():
        parts = [done[s] for s in members if s in done]
        day, real = np.concatenate([p[1] for p in parts]), np.concatenate([p[2] for p in parts], axis=2)
        chance = sum(p[3] for p in parts) / sum(p[4] for p in parts)
        cost = np.nanmean(np.concatenate([p[5] for p in parts]))
        for i, label in enumerate(LABELS):
            for k, kind in enumerate(KINDS):
                x, c = real[i, k], chance[:, i, k]
                ok = np.isfinite(x)
                total = np.bincount(day[ok], x[ok], n_days)[idx].sum(axis=1)
                low, high = interval(total / np.bincount(day[ok], minlength=n_days)[idx].sum(axis=1))
                rows.append({"group": g, "horizon": label, "kind": kind, "crosses": int(ok.sum()),
                             "after_cross": x[ok].mean(), "ci_low": low, "ci_high": high, "random_mean": c.mean(),
                             "random_low": np.percentile(c, 2.5), "random_high": np.percentile(c, 97.5),
                             "percentile": 100 * (c < x[ok].mean()).mean(), "round_trip_cost_bps": cost})
    out = pd.DataFrame(rows)
    out.round(4).to_csv(RESULTS / "event_study.csv", index=False)

    direction = out[out["kind"] == "direction"]
    size = out[out["kind"] == "size_bps"].merge(out[out["kind"] == "size_atr"], on=["group", "horizon"],
                                                suffixes=("", "_atr"), sort=False)
    pct = lambda a, b: f"{100 * (a / b - 1):+.1f}%"
    text = f"""# Does the cross itself carry information? Development period

Source: {SOURCE}. {cfg['period']['start']} to {cfg['period']['in_sample_end']}. Shares, not options.
A signal check without exits or costs, so **not** a strategy result. {HINDSIGHT}
Method and pass marks, fixed before the first run, are at the top of `scripts/event_study.py`.

## Test 1: direction

Average move in the direction of the cross, in basis points (1 bp = 0.01%). Luck alone averages the 50th percentile.

{table(["Group, horizon", "Crosses", "After a cross", "95% interval", "Random, middle 95%", "Percentile", "Round-trip cost"],
       [[f"{r.group}, {r.horizon}", f"{r.crosses:,}", f"{r.after_cross:+.2f}", f"{r.ci_low:+.2f} to {r.ci_high:+.2f}", f"{r.random_low:+.2f} to {r.random_high:+.2f}", f"{r.percentile:.0f}%", f"{r.round_trip_cost_bps:.2f}"] for r in direction.itertuples()])}

## Test 2: size of the move, either way

{table(["Group, horizon", "After a cross (bps)", "Random (bps)", "Difference", "Percentile", "Difference relative to ATR", "Percentile"],
       [[f"{r.group}, {r.horizon}", f"{r.after_cross:.2f}", f"{r.random_mean:.2f}", pct(r.after_cross, r.random_mean), f"{r.percentile:.0f}%", pct(r.after_cross_atr, r.random_mean_atr), f"{r.percentile_atr:.0f}%"] for r in size.itertuples()])}
"""
    (RESULTS / "event_study.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
