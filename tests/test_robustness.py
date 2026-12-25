import numpy as np
import pandas as pd
import pytest

from vwap_ema9.data import load_bars, resample_bars, sessions
from vwap_ema9.engine import run
from vwap_ema9.indicators import add_indicators
from vwap_ema9.robustness import (add_bps, block_indices, buy_and_hold, cross_follow_through, deflated_sharpe,
                                  per_trade_interval, percentile_of, random_days,
                                  random_entries, sharpe_interval, without_best)
from vwap_ema9.signals import add_signals_a, add_signals_b


@pytest.fixture(scope="module")
def frame(minutes_2024h2, cfg):
    return add_indicators(resample_bars(minutes_2024h2, 3).df, cfg)


@pytest.fixture(scope="module")
def trades(frame, cfg):
    return add_bps(run(add_signals_a(frame, cfg), cfg, "SPY"))


def benchmark(trades, frame, cfg, runs=200):
    rng = np.random.default_rng(0)
    days = pd.DatetimeIndex(frame["session"].unique())
    return random_entries(trades, frame, True, cfg["costs"], 3, days, random_days(len(days), runs, 60, rng), rng)


def test_random_days_are_near_but_never_the_same_day():
    table = random_days(100, 500, 10, np.random.default_rng(0))
    away = np.abs(table - np.arange(100))
    assert table.min() == 0 and table.max() == 99
    assert away.min() == 1 and away.max() == 10


def test_trades_on_the_same_day_move_together(frame, trades, cfg):
    # Two identical stocks must vary as much as one, not have their luck averaged away.
    one = trades.drop_duplicates("session")
    rng = lambda: np.random.default_rng(5)
    days = pd.DatetimeIndex(frame["session"].unique())
    table = random_days(len(days), 200, 60, rng())
    a, b = (random_entries(one, frame, True, cfg["costs"], 3, days, table, rng()) for _ in range(2))
    pair = (a["gross"] + b["gross"]) / (a["n"] + b["n"])
    assert pair.std() == pytest.approx((a["gross"] / a["n"]).std())


def test_random_entries_match_a_market_with_one_price_path(frame, trades, cfg):
    # If every day is identical, moving a trade to another day changes nothing.
    day = frame[frame["session"] == frame["session"].iloc[0]]
    copies = []
    for date, s in sessions("2024-07-01", "2024-07-31").iterrows():
        shift = s["session_open"] - day["session_open"].iloc[0]
        if s["session_close"] - s["session_open"] == pd.Timedelta(hours=6.5):
            copies.append(day.assign(session=date, session_open=s["session_open"], session_close=s["session_close"],
                                     close_time=day["close_time"] + shift).set_axis(day.index + shift))
    same = pd.concat(copies).assign(signal=0)
    same.loc[same["bar"] == 30, "signal"] = 1
    t = add_bps(run(same, cfg, "SPY"))
    t = t[t["exit_reason"] != "take_profit"]  # those fill inside a bar, not at an open
    assert len(t) > 10
    r = benchmark(t, same, cfg, runs=20)
    assert (r["n"] == len(t)).all()
    np.testing.assert_allclose(r["gross"], t["gross_bps"].sum())
    np.testing.assert_allclose(r["net"], t["net_bps"].sum())


def test_random_entries_are_repeatable_and_centred_on_zero(frame, trades, cfg):
    a, b = benchmark(trades, frame, cfg), benchmark(trades, frame, cfg)
    np.testing.assert_array_equal(a["net"], b["net"])
    mean = a["gross"] / a["n"]
    assert (a["n"] == len(trades)).all()
    assert abs(mean.mean()) < 3 * trades["gross_bps"].std() / np.sqrt(len(trades))
    assert (a["net"] < a["gross"]).all()


def test_random_benchmark_spots_a_trader_who_knows_the_future(frame, trades, cfg):
    cheat = trades.assign(direction=np.where(trades["exit_price"] > trades["entry_price"], 1, -1))
    r = benchmark(cheat, frame, cfg)
    known = 1e4 * (cheat["exit_price"] / cheat["entry_price"] - 1).abs().mean()
    assert percentile_of(known, r["gross"] / r["n"]) == 100


def test_blocks_are_consecutive_days():
    idx = block_indices(23, 5, 50, np.random.default_rng(0))
    assert idx.shape == (50, 23) and idx.min() >= 0 and idx.max() <= 22
    assert (np.diff(idx[:, :5], axis=1) % 23 == 1).all()


def test_bootstrap_intervals_find_an_edge_only_when_there_is_one():
    rng = np.random.default_rng(1)
    days = pd.date_range("2020-01-01", periods=1000)
    idx = block_indices(1000, 10, 1000, rng)
    noise = pd.Series(rng.normal(0, 0.01, 1000), days)
    noise -= noise.mean()
    low, high = sharpe_interval(noise, idx)
    assert low < 0 < high
    assert sharpe_interval(noise + 0.002, idx)[0] > 0
    t = pd.DataFrame({"session": days.repeat(2), "net": np.repeat(noise.to_numpy(), 2) + 0.002})
    low, high = per_trade_interval(t, "net", days, idx)
    assert 0 < low < 0.002 < high


def test_deflated_sharpe_falls_as_more_variants_are_tried():
    rng = np.random.default_rng(2)
    r = pd.Series(rng.normal(0.0006, 0.01, 1500))
    few, many = rng.normal(0, 0.5, 5), rng.normal(0, 0.5, 200)
    luck_few, p_few = deflated_sharpe(r, few)
    luck_many, p_many = deflated_sharpe(r, many)
    assert luck_many > luck_few > 0
    assert p_many < p_few


def test_without_best():
    t = pd.DataFrame({"net": [10.0, 5.0, -4.0, 1.0]})
    out = without_best(t, 1)
    assert (out["net"], out["expectancy"], out["profit_factor"]) == (2.0, pytest.approx(2 / 3), 1.5)


def test_buy_and_hold_uses_the_first_open_and_ignores_splits(frame):
    days = pd.DatetimeIndex(frame["session"].unique())
    plain = (1 + buy_and_hold(frame, days)).prod()
    assert plain == pytest.approx(frame["close"].iloc[-1] / frame["open"].iloc[0])
    late = frame["session"] >= days[60]
    split = frame.assign(split_factor=np.where(late, 4.0, 1.0))
    split.loc[late, ["open", "close"]] /= 4
    assert (1 + buy_and_hold(split, days)).prod() == pytest.approx(plain)


def test_follow_through_agrees_with_the_engine(frame, cfg):
    f = add_signals_b(frame, cfg)
    t = run(f, cfg, "SPY", anticipated=True)
    follow = cross_follow_through(f, t["signal_time"], 5)
    gave_up = (t["exit_reason"] == "no_cross").to_numpy()
    assert gave_up.any() and not follow["in_time"][gave_up].any()
    assert follow["in_time"][(t["exit_reason"] == "ema_stop").to_numpy()].all()
    assert (follow["same_day"] | ~follow["in_time"]).all()
