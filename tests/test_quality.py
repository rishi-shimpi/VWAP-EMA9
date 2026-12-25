import json

import pandas as pd
import pytest

from conftest import as_bars, make_minutes
from vwap_ema9 import alpaca, freeze
from vwap_ema9.config import load_config
from vwap_ema9.data import check_not_locked, load_bars, resample_bars, split_factor
from vwap_ema9.indicators import add_indicators
from vwap_ema9.quality import check_symbol, failures


def flat_day(date, price=100.0, n=390):
    df = make_minutes([(price, price, price, price, 10)] * n, f"{date} 09:30")
    return df.assign(split_factor=1.0)


def check(*frames, end="2024-07-09"):
    return check_symbol(as_bars(*frames), "2024-07-08", end)


def test_clean_data_passes():
    summary, events = check(flat_day("2024-07-08"), flat_day("2024-07-09"))
    assert summary["usable"] and events.empty
    assert summary["expected_minutes"] == 780


def test_missing_minutes_and_sessions_are_counted():
    day = flat_day("2024-07-08")
    summary, events = check(day.drop(day.index[10:13]))
    assert summary["missing_sessions"] == 1
    assert summary["missing_minutes"] == 390 + 3
    assert events["detail"].tolist() == ["3 of 390", "390 of 390"]
    assert not summary["usable"]


def test_each_defect_is_caught():
    a, b = flat_day("2024-07-08"), flat_day("2024-07-09")
    late = make_minutes([(100, 100, 100, 100, 1)], "2024-07-09 16:00").assign(split_factor=1.0)
    cases = {
        "duplicates": (a, b, b.iloc[-1:]),
        "out_of_order": (b, a),
        "outside_hours": (a, b, late),
        "zero_volume": (a.assign(volume=0), b),
        "bad_ohlc": (a.assign(high=99.0), b),
        "missing_values": (a.assign(close=float("nan")), b),
    }
    for defect, frames in cases.items():
        summary, _ = check(*frames)
        assert summary[defect] > 0, defect
        assert failures(summary), defect


def test_unusual_prices_are_listed_but_do_not_fail():
    a, b = flat_day("2024-07-08"), flat_day("2024-07-09", price=150.0)
    a.loc[a.index[50], "high"] = 110.0
    a.loc[a.index[100:], ["open", "high", "low", "close"]] = 107.0
    summary, events = check(a, b)
    assert (summary["spikes"], summary["jumps"], summary["overnight_moves"]) == (1, 1, 1)
    assert set(events["kind"]) == {"spike", "one-minute jump", "overnight move"}
    assert summary["usable"]


def test_locked_period_cannot_be_read_or_downloaded(cfg, monkeypatch, tmp_path):
    monkeypatch.setattr(freeze, "FREEZE_FILE", tmp_path / "freeze.json")
    locked = cfg["period"]["out_of_sample_start"]
    with pytest.raises(PermissionError, match="locked"):
        load_bars("SPY", "2023-09-01", locked, provider="alpaca")
    with pytest.raises(PermissionError, match="locked"):
        alpaca.download(cfg, end=locked)


def test_the_lock_opens_only_while_nothing_has_changed_since_the_freeze(cfg, monkeypatch, tmp_path):
    path = tmp_path / "freeze.json"
    monkeypatch.setattr(freeze, "FREEZE_FILE", path)
    locked = cfg["period"]["out_of_sample_start"]
    files = freeze.fingerprints()
    assert {"config/default.yaml", "src/vwap_ema9/engine.py", "scripts/run_milestone4.py"} <= set(files)
    path.write_text(json.dumps({"files": files}))
    check_not_locked(locked, cfg)
    path.write_text(json.dumps({"files": {**files, "config/default.yaml": "something else"}}))
    with pytest.raises(PermissionError, match="changed since the freeze: config/default.yaml"):
        check_not_locked(locked, cfg)


def test_raw_files_are_never_overwritten(tmp_path):
    df = pd.DataFrame({"open": [1.0]})
    path = tmp_path / "SPY" / "x.parquet"
    alpaca._write_new(df, path)
    with pytest.raises(FileExistsError):
        alpaca._write_new(df, path)


def test_split_factor_counts_only_splits_so_far():
    idx = pd.DatetimeIndex(["2024-07-08 09:30", "2024-07-09 09:30", "2024-07-10 09:30"], tz="America/New_York")
    splits = pd.Series({pd.Timestamp("2024-07-01"): 7.0, pd.Timestamp("2024-07-09"): 4.0, pd.Timestamp("2024-07-10"): 2.0})
    assert split_factor(idx, splits).tolist() == [1, 4, 8]


def test_indicators_are_unaffected_by_a_split(minutes_2024h2):
    cfg = load_config()
    whole = minutes_2024h2.with_df(minutes_2024h2.df.loc["2024-07-08":"2024-07-12"])
    after = whole.df.index >= pd.Timestamp("2024-07-10", tz="America/New_York")
    split = whole.df.copy()
    split.loc[after, ["open", "high", "low", "close"]] /= 4
    split.loc[after, "split_factor"] = 4.0

    a = add_indicators(resample_bars(whole, 3).df, cfg)
    b = add_indicators(resample_bars(whole.with_df(split), 3).df, cfg)
    for column in ("ema", "atr", "vwap"):
        pd.testing.assert_series_equal(a[column], b[column] * b["split_factor"], check_names=False)
