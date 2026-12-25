import numpy as np
import pandas as pd
import pytest

from conftest import as_bars, make_minutes
from vwap_ema9.data import check_structure, load_bars, resample_bars, sessions


def test_resample_matches_hand_calculation():
    bars = as_bars(
        make_minutes(
            [(10, 11, 9, 10, 100), (10, 14, 10, 13, 200), (13, 13, 8, 12, 300), (12, 15, 12, 15, 50)],
            "2024-07-08 09:30",
        )
    )
    out = resample_bars(bars, 3).df
    assert out[["open", "high", "low", "close", "volume"]].values.tolist() == [
        [10, 14, 8, 12, 600],
        [12, 15, 12, 15, 50],
    ]
    assert [t.strftime("%H:%M") for t in out.index] == ["09:30", "09:33"]
    assert [t.strftime("%H:%M") for t in out["close_time"]] == ["09:33", "09:36"]
    assert out["n_minutes"].tolist() == [3, 1]


def test_missing_minutes_do_not_shift_later_bars():
    full = make_minutes([(10, 10, 10, 10, 1)] * 9, "2024-07-08 09:30")
    out = resample_bars(as_bars(full.drop(full.index[[1, 2, 4]])), 3).df
    assert [t.strftime("%H:%M") for t in out.index] == ["09:30", "09:33", "09:36"]
    assert out["n_minutes"].tolist() == [1, 2, 3]


@pytest.mark.parametrize("minutes", [1, 2, 3, 5])
def test_sessions_align_to_the_open_through_clock_changes_and_half_days(minutes_2024h2, minutes):
    out = resample_bars(minutes_2024h2, minutes).df
    first = out.groupby("session").head(1)
    assert set(first.index.strftime("%H:%M")) == {"09:30"}
    # Clocks went back on 2024-11-03, so the UTC time of the open moves.
    assert set(first.index.tz_convert("UTC").strftime("%H:%M")) == {"13:30", "14:30"}

    last = out.groupby("session")["close_time"].max()
    half = {str(d.date()) for d in last.index[last.dt.strftime("%H:%M") == "13:00"]}
    assert half == {"2024-07-03", "2024-11-29", "2024-12-24"}
    assert set(last.dt.strftime("%H:%M")) == {"13:00", "16:00"}
    assert (out["n_minutes"] == minutes).all()


def test_holidays_are_absent(minutes_2024h2):
    days = set(minutes_2024h2.df.index.strftime("%Y-%m-%d"))
    assert not days & {"2024-07-04", "2024-09-02", "2024-11-28", "2024-12-25", "2024-07-06"}


def test_bars_outside_regular_hours_are_rejected():
    with pytest.raises(ValueError, match="outside regular"):
        resample_bars(as_bars(make_minutes([(10, 10, 10, 10, 1)], "2024-07-08 09:29")), 3)
    with pytest.raises(ValueError, match="outside regular"):
        resample_bars(as_bars(make_minutes([(10, 10, 10, 10, 1)], "2024-11-29 13:00")), 3)
    with pytest.raises(ValueError, match="non-trading"):
        resample_bars(as_bars(make_minutes([(10, 10, 10, 10, 1)], "2024-12-25 10:00")), 3)


def test_malformed_bars_are_rejected():
    good = make_minutes([(10, 11, 9, 10, 1)] * 3, "2024-07-08 09:30")
    check_structure(good)
    with pytest.raises(ValueError, match="duplicate"):
        check_structure(pd.concat([good, good.iloc[-1:]]))
    with pytest.raises(ValueError, match="out of order"):
        check_structure(good.iloc[::-1])
    with pytest.raises(ValueError, match="impossible"):
        check_structure(good.assign(high=9.5))
    with pytest.raises(ValueError, match="missing"):
        check_structure(good.assign(close=np.nan))
    with pytest.raises(ValueError, match="index must be in"):
        check_structure(good.tz_convert("UTC"))


def test_synthetic_is_reproducible_and_ranges_agree():
    a = load_bars("SPY", "2024-07-01", "2024-07-31", seed=1).df
    b = load_bars("SPY", "2024-07-15", "2024-08-15", seed=1).df
    pd.testing.assert_frame_equal(a.loc["2024-07-15":"2024-07-31"], b.loc["2024-07-15":"2024-07-31"])
    assert not a["close"].equals(load_bars("SPY", "2024-07-01", "2024-07-31", seed=2).df["close"])
    assert not a["close"].equals(load_bars("QQQ", "2024-07-01", "2024-07-31", seed=1).df["close"])


def test_synthetic_is_driftless_and_labelled():
    bars = load_bars("SPY", "2016-01-04", "2024-12-31", seed=1)
    assert "SYNTHETIC" in bars.source
    daily = bars.df["close"].groupby(bars.df.index.date).last().pct_change().dropna()
    z = daily.mean() / (daily.std() / np.sqrt(len(daily)))
    assert abs(z) < 3
    assert 0.14 < daily.std() * np.sqrt(252) < 0.18


def test_sessions_exclude_weekends_and_holidays():
    got = [str(d.date()) for d in sessions("2024-11-27", "2024-12-02").index]
    assert got == ["2024-11-27", "2024-11-29", "2024-12-02"]
