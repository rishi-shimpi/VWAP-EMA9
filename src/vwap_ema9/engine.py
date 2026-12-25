"""Event loop for one symbol: one position at a time, flat by the end of each day.

Order of events within a bar:
  1. At the open: act on the exit or entry decided at the previous close, and
     close any position once the end-of-day cutoff is reached.
  2. During the bar: fill the take-profit limit if price trades beyond it.
  3. At the close: check the EMA stop and new signals, for the next bar's open.

Variant B enters before the cross. Its EMA stop starts on the bar after the
cross, as in variant A, and it exits if the cross does not come in time.

Trades are recorded at traded prices, with slippage and fees kept separate.
"""

import math

import numpy as np
import pandas as pd

from .costs import trade_costs
from .data import MINUTE


def run(df: pd.DataFrame, cfg: dict, symbol: str, cost_multiple: float = 1.0,
        anticipated: bool = False) -> pd.DataFrame:
    """Trade the `signal` column and return one row per trade.

    Set `anticipated` for variant B, where a signal comes before the cross.
    """
    account, costs = cfg["account"], cfg["costs"]
    is_etf = symbol in cfg["universe"]["etfs"]
    target_r = cfg["exit"]["take_profit_r"]
    equity = float(account["starting_capital"])

    # Times are plain integers inside the loop, for speed, and converted back at the end.
    unit, tz = df.index.unit, df.index.tz
    as_int = lambda times: pd.DatetimeIndex(times).as_unit(unit).asi8
    cutoff = as_int(df["session_close"] - cfg["exit"]["flat_minutes_before_close"] * MINUTE).tolist()
    opened, closed = as_int(df.index).tolist(), as_int(df["close_time"]).tolist()
    session = as_int(df["session"]).tolist()
    o, h, l, c = (df[k].tolist() for k in ("open", "high", "low", "close"))
    ema, atr, signal = df["ema"].tolist(), df["atr"].tolist(), df["signal"].tolist()
    ahead = ((df["ema"] - df["vwap"]).tolist()) if anticipated else None  # above zero once a bullish cross is in
    max_wait = cfg["entry"]["anticipated"]["max_bars_to_cross"]

    n = len(df)
    signal_bars = np.append(np.flatnonzero(df["signal"].to_numpy()), n)
    next_signal = signal_bars[np.searchsorted(signal_bars, np.arange(n))].tolist()

    trades = []
    position = None    # the open trade, as a dict
    entry_from = None  # index of the bar whose signal is waiting to be filled
    stop_from = None   # index of the bar whose close called for an exit
    stop_reason = None
    signalled = None   # index of the open trade's signal bar
    crossed = True     # whether the open trade's cross has happened

    def close_position(price, when, reason, decided_at):
        nonlocal position, stop_from, equity
        p = position
        gross = p["direction"] * p["shares"] * (price - p["entry_price"])
        slippage, fees = trade_costs(p["direction"], p["shares"], p["entry_price"], price, is_etf, costs,
                                     cost_multiple)
        equity += gross - slippage - fees
        trades.append({**p, "exit_time": when, "exit_price": price, "exit_reason": reason,
                       "exit_decided": decided_at, "gross": gross, "slippage": slippage, "fees": fees,
                       "net": gross - slippage - fees, "equity": equity})
        position = stop_from = None

    i = -1
    while (i := i + 1) < n:
        if position is None and entry_from is None:
            i = next_signal[i]  # nothing can happen before the next signal
            if i == n:
                break
        last_of_day = i + 1 == n or session[i + 1] != session[i]

        if position and stop_from is not None:
            close_position(o[i], opened[i], stop_reason, closed[stop_from])
        if position and closed[i] > cutoff[i]:  # the last open at or before the cutoff
            close_position(o[i], opened[i], "end_of_day", opened[i])

        # A signal is dropped if its next bar is missing, for example in a trading halt.
        if entry_from is not None and opened[i] == closed[entry_from] and not position:
            s = entry_from
            shares = position_size(equity, c[s], atr[s], account)
            if shares > 0:
                risk = account["risk_atr_multiple"] * atr[s]
                target = o[i] + signal[s] * target_r * risk if target_r else None
                position = {"symbol": symbol, "session": session[i], "direction": signal[s], "shares": shares,
                            "signal_time": closed[s], "entry_time": opened[i], "entry_price": o[i],
                            "risk_per_share": risk, "target": target}
                signalled, crossed = s, not anticipated
        entry_from = None

        if position and position["target"] is not None:
            target, side = position["target"], position["direction"]
            beyond = h[i] > target if side > 0 else l[i] < target
            if beyond:
                # A bar that opens past the target fills at its open.
                price = max(target, o[i]) if side > 0 else min(target, o[i])
                close_position(price, closed[i], "take_profit", position["entry_time"])

        if position and crossed:
            if (c[i] - ema[i]) * position["direction"] < 0:
                stop_from, stop_reason = i, "ema_stop"
        elif position:
            crossed = ahead[i] * position["direction"] > 0
            if not crossed and i - signalled >= max_wait:
                stop_from, stop_reason = i, "no_cross"
        if signal[i] and not last_of_day:
            entry_from = i
        if position and last_of_day:
            close_position(c[i], closed[i], "last_bar", closed[i])

    out = pd.DataFrame(trades)
    if len(out):
        out["session"] = pd.DatetimeIndex(out["session"].to_numpy().astype(f"datetime64[{unit}]"))
        for k in ("signal_time", "entry_time", "exit_time", "exit_decided"):
            out[k] = pd.DatetimeIndex(out[k].to_numpy().astype(f"datetime64[{unit}]"), tz="UTC").tz_convert(tz)
    return out


def position_size(equity: float, price: float, atr: float, account: dict) -> int:
    """Whole shares risking a fixed share of equity, capped by position value."""
    if math.isnan(atr) or atr <= 0 or equity <= 0:
        return 0
    by_risk = equity * account["risk_fraction"] / (account["risk_atr_multiple"] * atr)
    by_value = equity * account["max_notional_multiple"] / price
    return math.floor(min(by_risk, by_value))
