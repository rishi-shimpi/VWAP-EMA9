import numpy as np
import pandas as pd


def session_vwap(df: pd.DataFrame, session) -> pd.Series:
    """Cumulative typical price x volume over cumulative volume, reset each session."""
    typical = (df["high"] + df["low"] + df["close"]) / 3
    session = np.asarray(session)
    pv = (typical * df["volume"]).groupby(session).cumsum()
    vol = df["volume"].groupby(session).cumsum()
    return pv / vol.where(vol > 0)


def ema(close: pd.Series, length: int, session=None) -> pd.Series:
    """EMA with adjust=False. Pass `session` to restart it each day."""
    if session is None:
        return close.ewm(span=length, adjust=False).mean()
    return close.groupby(np.asarray(session), group_keys=False).apply(
        lambda s: s.ewm(span=length, adjust=False).mean()
    )


def atr(df: pd.DataFrame, length: int) -> pd.Series:
    """Wilder ATR carried across sessions, with overnight gaps left out.

    A session's first bar uses high - low, so the gap does not inflate the
    intraday risk distance at the open.
    """
    prev_close = df.groupby("session")["close"].shift()
    true_range = pd.concat(
        [df["high"] - df["low"], (df["high"] - prev_close).abs(), (df["low"] - prev_close).abs()],
        axis=1,
    ).max(axis=1)
    return true_range.ewm(alpha=1 / length, adjust=False, min_periods=length).mean()


def add_indicators(df: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Add `ema` and `atr`, in the prices traded at the time.

    Both carry over from earlier days, so they are computed on split-continuous
    prices and scaled back. Otherwise a 4-for-1 split would leave the EMA far
    above the price for the rest of the morning.
    """
    ind = cfg["indicators"]
    reset = df["session"] if ind["ema_reset_daily"] else None
    factor = df["split_factor"]
    prices = df[["high", "low", "close"]].mul(factor, axis=0).assign(session=df["session"])
    out = df.copy()
    out["ema"] = ema(prices["close"], ind["ema_length"], reset) / factor
    out["atr"] = atr(prices, ind["atr_length"]) / factor
    return out
