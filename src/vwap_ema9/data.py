"""Bar loading, session alignment and resampling.

Bars are labelled by their open time in America/New_York. `close_time` is the
moment a bar's data becomes known, and is what signals must be timed against.
"""

import zlib
from dataclasses import dataclass
from functools import lru_cache

import exchange_calendars as xcals
import numpy as np
import pandas as pd

from .config import load_config
from .freeze import changed_since_freeze
from .indicators import session_vwap

TZ = "America/New_York"
OHLCV = ["open", "high", "low", "close", "volume"]
MINUTE = pd.Timedelta(minutes=1)

SYNTHETIC_START = "2016-01-04"
_START_PRICE = {"SPY": 200.0, "QQQ": 110.0}


@dataclass(frozen=True)
class Bars:
    df: pd.DataFrame
    symbol: str
    source: str  # shown on every chart and table

    def with_df(self, df: pd.DataFrame) -> "Bars":
        return Bars(df, self.symbol, self.source)


@lru_cache(maxsize=1)
def _calendar():
    return xcals.get_calendar("XNYS")


def sessions(start, end) -> pd.DataFrame:
    """Regular-hours open and close, in ET, for each NYSE session (inclusive)."""
    sched = _calendar().schedule.loc[pd.Timestamp(start) : pd.Timestamp(end)]
    return pd.DataFrame(
        {
            "session_open": sched["open"].dt.tz_convert(TZ),
            "session_close": sched["close"].dt.tz_convert(TZ),
        },
        index=sched.index.rename("session"),
    )


def check_not_locked(end, cfg: dict) -> None:
    """Refuse real data from the out-of-sample period unless the settings are frozen and unchanged."""
    last = pd.Timestamp(cfg["period"]["in_sample_end"])
    if pd.Timestamp(end) <= last:
        return
    changed = changed_since_freeze()
    if changed is None:
        raise PermissionError(f"data after {last.date()} is locked until the settings are frozen")
    if changed:
        raise PermissionError(f"data after {last.date()} is locked: changed since the freeze: {', '.join(changed)}")


def load_bars(symbol: str, start, end, provider: str = "synthetic", seed: int = 0) -> Bars:
    """1-minute regular-hours OHLCV for sessions from start to end, inclusive.

    Prices are as traded at the time. `split_factor` is how many shares one
    share from the first loaded day has become by each bar, so
    price x split_factor is continuous across splits and never looks ahead.
    """
    if provider == "synthetic":
        df = _synthetic_minutes(symbol, start, end, seed).assign(split_factor=1.0)
        source = f"SYNTHETIC driftless random walk (seed {seed})"
    elif provider == "alpaca":
        from . import alpaca  # alpaca imports this module

        check_not_locked(end, load_config())
        df = alpaca.read_cached(symbol, start, end)
        df["split_factor"] = split_factor(df.index, alpaca.read_splits(symbol))
        source = alpaca.SOURCE
    else:
        raise ValueError(f"unknown provider {provider!r}")
    check_structure(df)
    return Bars(df, symbol, source)


def split_factor(index: pd.DatetimeIndex, splits: pd.Series) -> np.ndarray:
    """Cumulative split ratio at each bar, counting splits after the first bar's day."""
    day = index.tz_localize(None).normalize()
    factor = np.ones(len(index))
    for ex_date, ratio in splits.items():
        if ex_date > day[0]:
            factor[day >= ex_date] *= ratio
    return factor


def check_structure(df: pd.DataFrame) -> None:
    """Raise on malformed 1-minute bars. See quality.py for the full report."""
    if df.empty:
        raise ValueError("no bars")
    if str(df.index.tz) != TZ:
        raise ValueError(f"index must be in {TZ}, got {df.index.tz}")
    if not df.index.is_unique:
        raise ValueError("duplicate timestamps")
    if not df.index.is_monotonic_increasing:
        raise ValueError("timestamps out of order")
    if df[OHLCV].isna().any().any():
        raise ValueError("missing values in OHLCV")
    bad = (
        (df["high"] < df[["open", "close", "low"]].max(axis=1))
        | (df["low"] > df[["open", "close"]].min(axis=1))
        | (df["low"] <= 0)
        | (df["volume"] < 0)
    )
    if bad.any():
        raise ValueError(f"{int(bad.sum())} bars with impossible OHLCV, first at {df.index[bad][0]}")


def resample_bars(bars: Bars, minutes: int) -> Bars:
    """Aggregate 1-minute bars into bars aligned to each session's open.

    VWAP is accumulated on the 1-minute bars and sampled at each bar's close.
    """
    df = bars.df
    check_structure(df)
    session = df.index.tz_localize(None).normalize()
    sched = sessions(session[0], session[-1])
    unknown = session.difference(sched.index)
    if len(unknown):
        raise ValueError(f"bars on non-trading days: {list(unknown[:3])}")
    sched = sched.reindex(session)
    opens = pd.DatetimeIndex(sched["session_open"])
    closes = pd.DatetimeIndex(sched["session_close"])
    if ((df.index < opens) | (df.index >= closes)).any():
        raise ValueError("bars outside regular trading hours")

    offset = np.asarray((df.index - opens) // MINUTE)
    work = df[OHLCV].assign(
        session=session,
        bar=offset // minutes,
        vwap=session_vwap(df, session).to_numpy(),
        split_factor=df["split_factor"] if "split_factor" in df else 1.0,
    )
    out = work.groupby(["session", "bar"], sort=True).agg(
        open=("open", "first"),
        high=("high", "max"),
        low=("low", "min"),
        close=("close", "last"),
        volume=("volume", "sum"),
        vwap=("vwap", "last"),
        split_factor=("split_factor", "last"),
        n_minutes=("close", "size"),
    ).reset_index()
    out = out.join(sessions(session[0], session[-1]), on="session")
    out.index = pd.DatetimeIndex(out["session_open"] + out["bar"] * minutes * MINUTE, name="open_time")
    out["close_time"] = out.index + minutes * MINUTE
    return bars.with_df(out)


def _synthetic_minutes(symbol: str, start, end, seed: int, steps: int = 6) -> pd.DataFrame:
    """Driftless random walk with U-shaped intraday volatility and volume.

    Each session has its own random stream and the walk always starts from
    SYNTHETIC_START, so any two overlapping date ranges agree on shared days.
    """
    if pd.Timestamp(start) < pd.Timestamp(SYNTHETIC_START):
        raise ValueError(f"synthetic data starts at {SYNTHETIC_START}")
    sched = sessions(SYNTHETIC_START, end)
    symbol_key = zlib.crc32(symbol.encode())
    day_vol = 0.16 / np.sqrt(252)
    price = _START_PRICE.get(symbol, 100.0)
    first = pd.Timestamp(start)
    frames = []

    for day, row in sched.iterrows():
        rng = np.random.default_rng([seed, symbol_key, day.toordinal()])
        n = int((row["session_close"] - row["session_open"]) / MINUTE)
        x = np.linspace(-1, 1, n)
        shape = 0.6 + 1.2 * x**2
        # 20% of daily variance arrives overnight, 80% during the session.
        gap_sd = day_vol * np.sqrt(0.2)
        step_sd = np.repeat(shape / np.sqrt((shape**2).sum()), steps) * day_vol * np.sqrt(0.8 / steps)
        gap = rng.normal(0, gap_sd) - gap_sd**2 / 2
        # The -sd^2/2 term makes the price itself, not its log, driftless.
        moves = rng.normal(0, step_sd) - step_sd**2 / 2
        day_open = price * np.exp(gap)
        path = day_open * np.exp(np.concatenate([[0.0], np.cumsum(moves)]))
        price = path[-1]
        volume = rng.lognormal(np.log(150_000 * shape), 0.5)
        if day < first:
            continue

        # Each minute sees its opening price plus `steps` further prices.
        window = path[np.arange(n)[:, None] * steps + np.arange(steps + 1)]
        frames.append(
            pd.DataFrame(
                {
                    "open": window[:, 0],
                    "high": window.max(axis=1),
                    "low": window.min(axis=1),
                    "close": window[:, -1],
                    "volume": volume.astype("int64"),
                },
                index=pd.date_range(row["session_open"], periods=n, freq="min", name="open_time"),
            )
        )
    if not frames:
        raise ValueError(f"no NYSE sessions between {start} and {end}")
    return pd.concat(frames).round({"open": 2, "high": 2, "low": 2, "close": 2})
