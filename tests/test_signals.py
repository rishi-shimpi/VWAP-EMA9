import numpy as np
import pandas as pd
import pytest

from vwap_ema9.data import MINUTE, resample_bars
from vwap_ema9.indicators import add_indicators
from vwap_ema9.signals import add_signals_a, add_signals_b, anticipated_cross, confirmed_cross


def pipeline(bars, cfg, add_signals=add_signals_a):
    return add_signals(add_indicators(resample_bars(bars, cfg["bars"]["minutes"]).df, cfg), cfg)


def test_cross_matches_hand_example():
    d = pd.Series([-1.0, 0.0, 2.0, 1.0, -1.0, -2.0, 3.0])
    assert confirmed_cross(d, [1] * 7).tolist() == [0, 0, 1, 0, -1, 0, 1]


def test_no_cross_across_the_session_boundary():
    d = pd.Series([-1.0, -1.0, 2.0, 2.0])
    assert confirmed_cross(d, [1, 1, 1, 1]).tolist() == [0, 0, 1, 0]
    assert confirmed_cross(d, [1, 1, 2, 2]).tolist() == [0, 0, 0, 0]


def test_first_bar_of_a_session_never_signals(minutes_2024h2, cfg):
    out = pipeline(minutes_2024h2, cfg)
    assert (out.groupby("session").head(1)["cross"] == 0).all()
    # The guard matters: without it, this data does produce overnight crosses.
    unguarded = confirmed_cross(out["ema"] - out["vwap"], np.zeros(len(out)))
    assert (unguarded[out["bar"] == 0] != 0).any()


def test_entry_window(minutes_2024h2, cfg):
    out = pipeline(minutes_2024h2, cfg)
    assert (out["cross"] != 0).sum() > (out["signal"] != 0).sum() > 0
    fills = out.loc[out["signal"] != 0]
    since_open = (fills["close_time"] - fills["session_open"]) / MINUTE
    to_close = (fills["session_close"] - fills["close_time"]) / MINUTE
    assert since_open.min() == 15  # 09:45
    assert to_close.min() == 30  # 15:30, or 12:30 on a half day


def assert_no_lookahead(build, bars, cuts):
    full = build(bars)
    for cut in cuts:
        close_time = full["close_time"].iloc[cut]
        part = build(bars.with_df(bars.df[bars.df.index < close_time]))
        pd.testing.assert_frame_equal(part, full.iloc[: cut + 1])


def test_anticipated_cross_matches_hand_example():
    d = pd.Series([-0.9, -0.5, -0.3, -0.05, -0.04, -0.06, 0.05, 0.04, 0.03, 0.02])
    atr = pd.Series(1.0, index=d.index)
    assert anticipated_cross(d, atr, [1] * 10, k=0.10, n=3).tolist() == [0, 0, 0, 1, 1, 0, 0, 0, 0, -1]
    # Rises that began the day before do not count.
    assert anticipated_cross(d, atr, [1, 1, 2, 2, 2, 2, 2, 2, 2, 2], k=0.10, n=3).tolist() == [0] * 9 + [-1]


@pytest.mark.parametrize("add_signals", [add_signals_a, add_signals_b])
@pytest.mark.parametrize("reset", [False, True])
def test_truncating_the_data_changes_nothing_earlier(minutes_2024h2, cfg, reset, add_signals):
    cfg = {**cfg, "indicators": {**cfg["indicators"], "ema_reset_daily": reset}}
    bars = minutes_2024h2.with_df(minutes_2024h2.df.loc["2024-11-20":"2024-12-06"])
    full = pipeline(bars, cfg, add_signals)
    signals = np.flatnonzero(full["signal"])
    rng = np.random.default_rng(0)
    cuts = {0, 129, 130, len(full) - 1, *signals[:15], *rng.integers(0, len(full), 25)}
    assert_no_lookahead(lambda b: pipeline(b, cfg, add_signals), bars, sorted(int(c) for c in cuts))


def test_truncation_check_catches_a_deliberate_leak(minutes_2024h2, cfg):
    bars = minutes_2024h2.with_df(minutes_2024h2.df.loc["2024-11-20":"2024-11-22"])

    def leaky(b):
        out = pipeline(b, cfg)
        out["signal"] = out["signal"].shift(-1, fill_value=0)
        return out

    signal_at = int(np.flatnonzero(pipeline(bars, cfg)["signal"])[0])
    with pytest.raises(AssertionError):
        assert_no_lookahead(leaky, bars, [signal_at - 1])
