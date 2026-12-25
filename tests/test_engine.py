import copy

import numpy as np
import pandas as pd
import pytest

from vwap_ema9.costs import trade_costs
from vwap_ema9.data import MINUTE, TZ, load_bars, resample_bars, sessions
from vwap_ema9.engine import position_size, run
from vwap_ema9.indicators import add_indicators
from vwap_ema9.metrics import daily_returns, summarise
from vwap_ema9.signals import add_signals_a, add_signals_b


def signals(bars, cfg):
    return add_signals_a(add_indicators(resample_bars(bars, 3).df, cfg), cfg)


@pytest.fixture(scope="module")
def frame(minutes_2024h2, cfg):
    return signals(minutes_2024h2, cfg)


@pytest.fixture(scope="module")
def trades(frame, cfg):
    return run(frame, cfg, "SPY")


def hand_frame(rows, start="2024-07-08 10:00", ema=100.0, atr=1.0):
    """3-minute bars from (open, high, low, close, signal)."""
    idx = pd.date_range(pd.Timestamp(start, tz=TZ), periods=len(rows), freq="3min")
    df = pd.DataFrame(rows, columns=["open", "high", "low", "close", "signal"], index=idx, dtype=float)
    day = pd.Timestamp(start).normalize()
    bounds = sessions(day, day).iloc[0]
    return df.assign(signal=df["signal"].astype(int), ema=ema, atr=atr, session=day, close_time=idx + 3 * MINUTE,
                     session_open=bounds["session_open"], session_close=bounds["session_close"])


def only_trade(rows, cfg, **kwargs):
    out = run(hand_frame(rows, **kwargs), cfg, "SPY")
    assert len(out) == 1
    return out.iloc[0]


def test_ema_stop_exits_at_the_next_open(cfg):
    t = only_trade([(101, 101, 101, 101, 1), (102, 103, 98, 101, 0), (101, 101, 99, 99.5, 0), (99, 99, 99, 99, 0)], cfg)
    assert (t.entry_price, t.exit_price, t.exit_reason) == (102, 99, "ema_stop")
    assert (t.entry_time.strftime("%H:%M"), t.exit_time.strftime("%H:%M")) == ("10:03", "10:09")
    # risk: 0.5% of 25,000 / (1.5 x 1.0) = 83 shares
    assert t.shares == 83
    assert t.gross == pytest.approx(-3 * 83)
    assert t.slippage == pytest.approx(83 * 0.02)
    assert t.fees == pytest.approx(83 * 99 * 0.3 / 10_000)


def test_take_profit_fills_at_the_limit(cfg):
    # 4R = 4 x 1.5 x 1.0 above the 102 entry
    t = only_trade([(101, 101, 101, 101, 1), (102, 103, 101, 102, 0), (102, 109, 102, 108, 0)], cfg)
    assert (t.exit_price, t.exit_reason) == (108, "take_profit")


def test_touching_the_target_exactly_does_not_fill(cfg):
    t = only_trade([(101, 101, 101, 101, 1), (102, 108, 101, 102, 0), (102, 102, 102, 102, 0)], cfg)
    assert t.exit_reason == "last_bar"


def test_bearish_trade_mirrors(cfg):
    t = only_trade([(99, 99, 99, 99, -1), (98, 99, 97, 98, 0), (98, 98, 91, 92, 0)], cfg)
    assert (t.direction, t.exit_price, t.exit_reason) == (-1, 92, "take_profit")
    assert t.gross == pytest.approx(6 * t.shares)


def test_reversal_closes_before_opening(cfg):
    rows = [(101, 101, 101, 101, 1), (102, 102, 99, 99, -1), (98, 98, 98, 98, 0), (98, 101, 98, 101, 0), (102, 102, 102, 102, 0)]
    out = run(hand_frame(rows), cfg, "SPY")
    assert out["direction"].tolist() == [1, -1]
    assert out["exit_time"].iloc[0] == out["entry_time"].iloc[1]


def test_signal_is_dropped_when_the_next_bar_is_missing(cfg):
    df = hand_frame([(101, 101, 101, 101, 1), (102, 102, 102, 102, 0), (103, 103, 103, 103, 0)])
    assert len(run(df, cfg, "SPY")) == 1
    assert run(df.drop(df.index[1]), cfg, "SPY").empty


def test_position_size_is_capped_by_value(cfg):
    assert position_size(25_000, 100, 1.0, cfg["account"]) == 83
    assert position_size(25_000, 100, 0.01, cfg["account"]) == 250
    assert position_size(25_000, 100, float("nan"), cfg["account"]) == 0


def test_stock_slippage_scales_with_price(cfg):
    c = cfg["costs"]
    assert trade_costs(1, 10, 50, 50, False, c)[0] == pytest.approx(10 * 0.02)
    assert trade_costs(1, 10, 3000, 3000, False, c)[0] == pytest.approx(10 * 0.60)
    assert trade_costs(1, 10, 3000, 3000, True, c, multiple=2)[0] == pytest.approx(10 * 0.04)


def test_no_fill_at_or_before_the_signal_bar_closes(frame, trades):
    signal_bar = frame.index.get_indexer(trades["signal_time"] - 3 * MINUTE)
    entry_bar = frame.index.get_indexer(trades["entry_time"])
    assert (signal_bar >= 0).all() and (entry_bar == signal_bar + 1).all()
    assert (frame["signal"].to_numpy()[signal_bar] == trades["direction"]).all()
    assert (trades["entry_price"].to_numpy() == frame["open"].to_numpy()[entry_bar]).all()
    stops = trades[trades["exit_reason"] == "ema_stop"]
    assert (stops["exit_time"] >= stops["exit_decided"]).all()
    assert (stops["exit_price"].to_numpy() == frame["open"].reindex(stops["exit_time"]).to_numpy()).all()


def test_flat_by_the_end_of_every_day_and_never_overlapping(frame, trades):
    cutoff = trades["session"].map(frame.groupby("session")["session_close"].first()) - 3 * MINUTE
    assert (trades["exit_time"] <= cutoff).all()
    assert (trades["exit_time"].dt.tz_localize(None).dt.normalize() == trades["session"]).all()
    assert (trades["entry_time"].iloc[1:].to_numpy() >= trades["exit_time"].iloc[:-1].to_numpy()).all()
    assert set(trades["exit_reason"]) <= {"ema_stop", "take_profit", "end_of_day"}


def test_pnl_reconciles_with_equity(trades, cfg):
    start = cfg["account"]["starting_capital"]
    gross = trades["direction"] * trades["shares"] * (trades["exit_price"] - trades["entry_price"])
    sold = trades["exit_price"].where(trades["direction"] > 0, trades["entry_price"])
    cost = trades["shares"] * 0.02 + trades["shares"] * sold * 0.3 / 10_000
    np.testing.assert_allclose(start + (gross - cost).cumsum(), trades["equity"])
    returns = daily_returns(trades, {"SPY": sessions("2024-07-01", "2024-12-31").index}, start)
    assert len(returns) == 128
    assert start * (1 + returns).prod() == pytest.approx(trades["equity"].iloc[-1])
    assert summarise(trades, returns, 1.0)["trades"] == len(trades)


def test_trades_do_not_change_when_later_data_is_removed(minutes_2024h2, trades, cfg):
    cut = pd.Timestamp("2024-09-17 12:00", tz=TZ)
    short = minutes_2024h2.with_df(minutes_2024h2.df[minutes_2024h2.df.index < cut])
    part = run(signals(short, cfg), cfg, "SPY")
    before = trades[trades["exit_time"] < cut]
    pd.testing.assert_frame_equal(part.iloc[: len(before)], before)


def test_five_minute_bars_are_also_flat_by_1557(minutes_2024h2, cfg):
    f = add_signals_a(add_indicators(resample_bars(minutes_2024h2, 5).df, cfg), cfg)
    t = run(f, cfg, "SPY")
    to_close = t["session"].map(f.groupby("session")["session_close"].first()) - t["exit_time"]
    assert to_close.min() == 5 * MINUTE  # 15:55 is the last 5-minute open before 15:57
    assert "last_bar" not in set(t["exit_reason"])


def anticipated(ahead, cfg, close=101.0):
    """A bullish variant B signal on bar 0, with EMA - VWAP given for each bar."""
    df = hand_frame([(101, 101, 101, close if i == len(ahead) - 2 else 101, int(i == 0)) for i in range(len(ahead))])
    return run(df.assign(vwap=df["ema"] - ahead), cfg, "SPY", anticipated=True).iloc[0]


def test_variant_b_gives_up_after_five_bars_without_a_cross(cfg):
    t = anticipated([-1.0] * 9, cfg)
    assert (t.exit_reason, t.exit_time.strftime("%H:%M")) == ("no_cross", "10:18")  # bar 5 closes, bar 6 opens


def test_variant_b_keeps_the_trade_when_the_cross_comes_on_the_fifth_bar(cfg):
    assert anticipated([-1.0] * 5 + [1.0] * 4, cfg).exit_reason == "last_bar"


def test_variant_b_ignores_the_ema_stop_until_the_cross(cfg):
    assert anticipated([-1.0, -1.0, -1.0, -1.0], cfg, close=99.0).exit_reason == "last_bar"
    assert anticipated([-1.0, 1.0, 1.0, 1.0], cfg, close=99.0).exit_reason == "ema_stop"


@pytest.fixture(scope="module")
def random_walks(cfg):
    """Three years of driftless 3-minute bars for three made-up symbols."""
    names = ("AAA", "BBB", "CCC")
    return {s: add_indicators(resample_bars(load_bars(s, "2016-01-04", "2018-12-31", seed=7), 3).df, cfg) for s in names}


@pytest.mark.parametrize("target_r", [4.0, None])
@pytest.mark.parametrize("variant", ["A", "B"])
def test_no_edge_on_a_driftless_random_walk(cfg, random_walks, target_r, variant):
    cfg = copy.deepcopy(cfg)
    cfg["exit"]["take_profit_r"] = target_r
    per_trade = []
    for symbol, bars in random_walks.items():
        add_signals = add_signals_a if variant == "A" else add_signals_b
        f = add_signals(bars, cfg)
        t = run(f, cfg, symbol, cost_multiple=0, anticipated=variant == "B")
        assert (t["slippage"] + t["fees"] == 0).all()
        per_trade.append(t["gross"] / (t["shares"] * t["entry_price"]))
    r = pd.concat(per_trade)
    assert len(r) > (5000 if variant == "A" else 2000)
    assert abs(r.mean() / (r.std() / np.sqrt(len(r)))) < 3
