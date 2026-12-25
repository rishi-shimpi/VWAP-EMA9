"""Checks on whether a result could be luck: random entries, bootstrap, deflated Sharpe, outliers."""

import numpy as np
import pandas as pd
from scipy import stats

from .costs import trade_costs
from .data import MINUTE

DAYS = 252


def add_bps(trades: pd.DataFrame) -> pd.DataFrame:
    """Add each trade's result in basis points of the position (1 bp = 0.01%)."""
    value = trades["shares"] * trades["entry_price"]
    return trades.assign(gross_bps=1e4 * trades["gross"] / value, net_bps=1e4 * trades["net"] / value)


def random_days(n: int, runs: int, window: int, rng: np.random.Generator) -> np.ndarray:
    """For each run and each of `n` sessions, another session up to `window` sessions away."""
    day = np.arange(n)
    pick = rng.integers(np.maximum(day - window, 0), np.minimum(day + window, n - 1), (runs, n))
    return pick + (pick >= day)  # the draw stops one short, because the real day is skipped


def random_entries(trades: pd.DataFrame, bars: pd.DataFrame, is_etf: bool, costs: dict, minutes: int,
                   calendar: pd.DatetimeIndex, moved_to: np.ndarray, rng: np.random.Generator,
                   chunk: int = 250) -> dict[str, np.ndarray]:
    """Repeat one symbol's trades on randomly chosen days, once per row of `moved_to`.

    Each random trade copies a real trade's direction, time of day and holding
    time. Only the day changes, to the one `random_days` gives in `moved_to`.
    Sharing that table between symbols keeps trades that fell on one day
    together. Otherwise a group's random results would vary too little and be
    too easy to beat. Costs are the strategy's own.

    Returns, for each run, the summed `gross` and `net` result in basis points
    and the number of trades `n`, ready to add up across symbols.
    """
    # Opening price of every bar, one row per session, with the close added after the last bar.
    row = calendar.get_indexer(bars["session"])
    col = bars["bar"].to_numpy()
    grid = np.full((len(calendar), col.max() + 2), np.nan)
    grid[row, col] = bars["open"]
    last = np.append(row[1:] != row[:-1], True)
    grid[row[last], col[last] + 1] = bars["close"].to_numpy()[last]

    day = calendar.get_indexer(trades["session"])
    opens = trades["session"].map(bars.groupby("session")["session_open"].first())
    step = minutes * MINUTE
    start = ((trades["entry_time"] - opens) // step).to_numpy()
    held = np.ceil((trades["exit_time"] - trades["entry_time"]) / step).to_numpy().astype(int)
    side = trades["direction"].to_numpy()

    def prices(pick, which):
        return grid[pick, start[which]], grid[pick, start[which] + held[which]]

    out = {"gross": [], "net": [], "n": []}
    for first in range(0, len(moved_to), chunk):
        table = moved_to[first:first + chunk]
        which = np.tile(np.arange(len(trades)), (len(table), 1))
        entry, exit_ = prices(table[:, day], which)
        for _ in range(20):  # borrow another run's day where this one was too short or a bar is missing
            bad = np.isnan(entry) | np.isnan(exit_)
            if not bad.any():
                break
            again = moved_to[rng.integers(0, len(moved_to), bad.sum()), day[which[bad]]]
            entry[bad], exit_[bad] = prices(again, which[bad])
        slippage, fees = trade_costs(side, 1, entry, exit_, is_etf, costs)
        gross = side * (exit_ - entry)
        out["gross"].append(np.nansum(1e4 * gross / entry, axis=1))
        out["net"].append(np.nansum(1e4 * (gross - slippage - fees) / entry, axis=1))
        out["n"].append((~np.isnan(gross)).sum(axis=1))
    return {k: np.concatenate(v) for k, v in out.items()}


def percentile_of(value: float, runs: np.ndarray) -> float:
    """Share of random runs the strategy beats, in percent."""
    return 100 * float(np.mean(runs < value))


def block_indices(n: int, block: int, resamples: int, rng: np.random.Generator) -> np.ndarray:
    """Day numbers for a circular block bootstrap, one resample per row."""
    starts = rng.integers(0, n, (resamples, -(-n // block)))
    return ((starts[:, :, None] + np.arange(block)) % n).reshape(resamples, -1)[:, :n]


def interval(values: np.ndarray, level: float = 0.95) -> tuple[float, float]:
    tail = 100 * (1 - level) / 2
    return tuple(float(x) for x in np.percentile(values, [tail, 100 - tail]))


def sharpe_interval(returns: pd.Series, idx: np.ndarray) -> tuple[float, float]:
    sample = returns.to_numpy()[idx]
    return interval(sample.mean(axis=1) / sample.std(axis=1, ddof=1) * np.sqrt(DAYS))


def per_trade_interval(trades: pd.DataFrame, column: str, days: pd.DatetimeIndex, idx: np.ndarray) -> tuple[float, float]:
    """Interval for the average of `column` per trade, resampling whole days so trades on one day stay together."""
    daily = trades.groupby("session")[column].agg(["sum", "size"]).reindex(days, fill_value=0).to_numpy(dtype=float)
    return interval(daily[:, 0][idx].sum(axis=1) / daily[:, 1][idx].sum(axis=1))


def deflated_sharpe(returns: pd.Series, trial_sharpes) -> tuple[float, float]:
    """(luck benchmark, probability), after Bailey and Lopez de Prado (2014).

    The benchmark is the best annualised Sharpe expected by luck from this many
    trials with no true edge. The probability is that the true Sharpe exceeds it.
    """
    trials = np.asarray(trial_sharpes, dtype=float) / np.sqrt(DAYS)
    n = len(trials)
    euler = 0.5772156649015329
    luck = trials.std(ddof=1) * ((1 - euler) * stats.norm.ppf(1 - 1 / n) + euler * stats.norm.ppf(1 - 1 / (n * np.e)))
    r = returns.to_numpy()
    sr = r.mean() / r.std(ddof=1)
    spread = np.sqrt(1 - stats.skew(r) * sr + (stats.kurtosis(r, fisher=False) - 1) / 4 * sr**2)
    return float(luck * np.sqrt(DAYS)), float(stats.norm.cdf((sr - luck) * np.sqrt(len(r) - 1) / spread))


def without_best(trades: pd.DataFrame, count: int) -> dict:
    """Net result with the `count` most profitable trades removed."""
    net = trades["net"].sort_values(ascending=False).iloc[count:]
    return {"net": net.sum(), "expectancy": net.mean(), "profit_factor": net[net > 0].sum() / -net[net <= 0].sum()}


def buy_and_hold(bars: pd.DataFrame, days: pd.DatetimeIndex) -> pd.Series:
    """Daily price returns from the first open to the last close, across splits. Dividends are left out."""
    by_day = bars.groupby("session")
    close = by_day["close"].last() * by_day["split_factor"].last()
    first = bars["open"].iloc[0] * bars["split_factor"].iloc[0]
    returns = close / close.shift(fill_value=first) - 1
    return returns.reindex(days, fill_value=0.0)


def cross_follow_through(df: pd.DataFrame, signal_times, max_wait: int) -> pd.DataFrame:
    """For each anticipated signal, whether the cross came within `max_wait` bars, and at all that day."""
    ahead = (df["ema"] - df["vwap"]).to_numpy()
    session = df["session"].to_numpy()
    side = df["signal"].to_numpy()
    closes = pd.Index(df["close_time"])
    rows = []
    for s in closes.get_indexer(signal_times):
        end = np.searchsorted(session, session[s], side="right")
        done = np.flatnonzero(ahead[s + 1:end] * side[s] > 0)
        rows.append((len(done) > 0 and done[0] < max_wait, len(done) > 0))
    return pd.DataFrame(rows, columns=["in_time", "same_day"])
