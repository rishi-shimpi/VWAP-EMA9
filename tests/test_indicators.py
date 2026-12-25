import pandas as pd
import pytest

from conftest import as_bars, make_minutes
from vwap_ema9.data import resample_bars
from vwap_ema9.indicators import atr, ema

DAY1 = make_minutes(
    # typical prices: 10, 12, 11, 14
    [(10, 11, 9, 10, 100), (10, 14, 10, 12, 200), (12, 13, 8, 12, 300), (12, 15, 12, 15, 400)],
    "2024-07-08 09:30",
)
DAY2 = make_minutes([(20, 21, 19, 20, 50)] * 3, "2024-07-09 09:30")


def test_vwap_matches_hand_calculation_and_resets_daily():
    out = resample_bars(as_bars(DAY1, DAY2), 3).df
    # (10*100 + 12*200 + 11*300) / 600, then adding 14*400 over 1000 shares
    assert out["vwap"].tolist() == pytest.approx([6700 / 600, 12300 / 1000, 20.0])


def test_vwap_uses_one_minute_bars_not_three_minute_bars():
    out = resample_bars(as_bars(DAY1.iloc[:3]), 3).df.iloc[0]
    coarse = (out["high"] + out["low"] + out["close"]) / 3
    assert out["vwap"] != pytest.approx(coarse)


def test_ema_matches_hand_calculation():
    # length 9 gives alpha = 0.2
    got = ema(pd.Series([10.0, 20.0, 15.0]), 9)
    assert got.tolist() == pytest.approx([10.0, 12.0, 12.6])


def test_ema_daily_reset():
    close = pd.Series([10.0, 20.0, 30.0, 40.0])
    session = [1, 1, 2, 2]
    assert ema(close, 9).tolist() == pytest.approx([10, 12, 15.6, 20.48])
    assert ema(close, 9, session).tolist() == pytest.approx([10, 12, 30, 32])


def test_atr_matches_hand_calculation_and_ignores_overnight_gap():
    df = pd.DataFrame(
        {
            "session": [1, 1, 2],
            "high": [11.0, 13.0, 51.0],
            "low": [9.0, 12.0, 50.0],
            "close": [10.0, 12.5, 50.5],
        }
    )
    # true ranges: 2; max(1, 3, 2) = 3; then 1 because the gap is ignored. alpha = 0.5
    got = atr(df, 2)
    assert pd.isna(got.iloc[0])
    assert got.iloc[1:].tolist() == pytest.approx([2.5, 1.75])
