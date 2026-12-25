import pandas as pd
import pytest

from vwap_ema9.config import load_config
from vwap_ema9.data import TZ, Bars, load_bars


@pytest.fixture(scope="session")
def cfg():
    return load_config()


@pytest.fixture(scope="session")
def minutes_2024h2():
    """Six months of synthetic bars, spanning a clock change and half days."""
    return load_bars("SPY", "2024-07-01", "2024-12-31", seed=1)


def make_minutes(rows, start):
    """1-minute bars from (open, high, low, close, volume) tuples."""
    idx = pd.date_range(pd.Timestamp(start, tz=TZ), periods=len(rows), freq="min", name="open_time")
    return pd.DataFrame(rows, columns=["open", "high", "low", "close", "volume"], index=idx)


def as_bars(*frames):
    return Bars(pd.concat(frames), "TEST", "HAND-MADE")
