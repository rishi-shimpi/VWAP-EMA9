"""Data quality checks. Problems are reported and never repaired."""

import numpy as np
import pandas as pd

from .data import MINUTE, OHLCV, Bars, sessions

MAX_MISSING_SHARE = 0.005  # of expected minutes, per symbol
JUMP = 0.05                # one-minute move worth listing
SPIKE = 0.03               # wick beyond both the bar's own body and its neighbours
OVERNIGHT = 0.20           # split-adjusted overnight move worth listing


def check_symbol(bars: Bars, start, end) -> tuple[dict, pd.DataFrame]:
    """Return one summary row, and the individual events behind it."""
    df = bars.df
    sched = sessions(start, end)
    day = df.index.tz_localize(None).normalize()
    row_sched = sched.reindex(day)
    opens, closes = (pd.DatetimeIndex(row_sched[c]) for c in ("session_open", "session_close"))
    outside = ~((df.index >= opens) & (df.index < closes))  # also true on non-trading days

    expected = ((sched["session_close"] - sched["session_open"]) / MINUTE).astype(int)
    present = pd.Series(1, index=day[~outside]).groupby(level=0).size().reindex(sched.index, fill_value=0)
    short = (expected - present).clip(lower=0)

    o, h, l, c = (df[k] * df["split_factor"] for k in ("open", "high", "low", "close"))
    same_day = np.r_[False, day[1:] == day[:-1]]
    move = c.pct_change()
    jump = same_day & (move.abs() > JUMP)
    gap = o / c.shift() - 1
    overnight = ~same_day & (gap.abs() > OVERNIGHT)
    around = pd.concat([o, c, c.shift(), o.shift(-1)], axis=1)
    spike = (h > around.max(axis=1) * (1 + SPIKE)) | (l < around.min(axis=1) * (1 - SPIKE))

    bad_ohlc = (
        (df["high"] < df[["open", "close", "low"]].max(axis=1))
        | (df["low"] > df[["open", "close"]].min(axis=1))
        | (df["low"] <= 0)
    )
    summary = {
        "symbol": bars.symbol,
        "sessions": len(sched),
        "missing_sessions": int((present == 0).sum()),
        "expected_minutes": int(expected.sum()),
        "missing_minutes": int(short.sum()),
        "missing_pct": 100 * short.sum() / expected.sum(),
        "worst_session_missing": int(short.max()),
        "duplicates": int(df.index.duplicated().sum()),
        "out_of_order": int((np.diff(df.index.asi8) < 0).sum()),
        "outside_hours": int(outside.sum()),
        "zero_volume": int((df["volume"] <= 0).sum()),
        "bad_ohlc": int(bad_ohlc.sum()),
        "missing_values": int(df[OHLCV].isna().any(axis=1).sum()),
        "jumps": int(jump.sum()),
        "spikes": int(spike.sum()),
        "overnight_moves": int(overnight.sum()),
    }
    summary["usable"] = not failures(summary)

    events = [
        (bars.symbol, "missing minutes", d, f"{n} of {expected[d]}") for d, n in short[short > 0].items()
    ]
    for name, mask, size in (("one-minute jump", jump, move), ("overnight move", overnight, gap)):
        events += [(bars.symbol, name, t, f"{100 * size[t]:+.1f}%") for t in df.index[mask]]
    events += [
        (bars.symbol, "spike", t, f"low {df['low'][t]:g}, high {df['high'][t]:g}, close {df['close'][t]:g}")
        for t in df.index[spike]
    ]
    return summary, pd.DataFrame(events, columns=["symbol", "kind", "when", "detail"])


def failures(summary: dict) -> list[str]:
    """Reasons this symbol must not be used until someone has looked at it."""
    never = ["missing_sessions", "duplicates", "out_of_order", "outside_hours", "zero_volume",
             "bad_ohlc", "missing_values"]
    found = [f"{summary[k]} {k.replace('_', ' ')}" for k in never if summary[k]]
    if summary["missing_pct"] > 100 * MAX_MISSING_SHARE:
        found.append(f"{summary['missing_pct']:.2f}% of minutes missing")
    return found
