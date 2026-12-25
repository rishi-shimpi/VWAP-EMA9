import numpy as np
import pandas as pd

from .data import MINUTE


def confirmed_cross(d: pd.Series, session) -> pd.Series:
    """Variant A: +1 where d = EMA - VWAP crosses above zero, -1 below, else 0.

    The previous bar must be in the same session, because the VWAP reset
    would otherwise create false crosses overnight.
    """
    prev = d.groupby(np.asarray(session)).shift()
    bullish = (prev <= 0) & (d > 0)
    bearish = (prev >= 0) & (d < 0)
    return bullish.astype(int) - bearish.astype(int)


def entry_allowed(df: pd.DataFrame, cfg: dict) -> pd.Series:
    """Whether a fill at the next bar's open lands inside the entry window.

    That open is scheduled for this bar's close_time, so the check needs only
    the exchange calendar and never looks at the next bar.
    """
    entry = cfg["entry"]
    earliest = df["session_open"] + entry["no_entry_first_minutes"] * MINUTE
    latest = df["session_close"] - entry["no_entry_last_minutes"] * MINUTE
    return (df["close_time"] >= earliest) & (df["close_time"] <= latest)


def add_signals_a(df: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Add `cross` (every cross) and `signal` (crosses inside the entry window)."""
    out = df.copy()
    out["cross"] = confirmed_cross(df["ema"] - df["vwap"], df["session"])
    out["signal"] = out["cross"].where(entry_allowed(df, cfg), 0)
    return out


def anticipated_cross(d: pd.Series, atr: pd.Series, session, k: float, n: int) -> pd.Series:
    """Variant B: +1 where d is just below zero and has risen for n bars running, -1 for the mirror image.

    "Just below" means within k x ATR. All n rises must fall in the same session.
    """
    step = np.sign(d.groupby(np.asarray(session)).diff())
    run = step.groupby(np.asarray(session)).rolling(n).sum().droplevel(0)  # +n or -n when all n agree
    near = d.abs() < k * atr
    bullish = near & (d < 0) & (run == n)
    bearish = near & (d > 0) & (run == -n)
    return bullish.astype(int) - bearish.astype(int)


def add_signals_b(df: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Add `cross` (every actual cross) and `signal` (anticipated crosses inside the entry window)."""
    rule = cfg["entry"]["anticipated"]
    out = df.copy()
    d = df["ema"] - df["vwap"]
    out["cross"] = confirmed_cross(d, df["session"])
    out["signal"] = anticipated_cross(d, df["atr"], df["session"], rule["k"], rule["n"]).where(entry_allowed(df, cfg), 0)
    return out
