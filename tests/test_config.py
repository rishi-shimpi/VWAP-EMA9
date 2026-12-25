import pytest
import yaml

from vwap_ema9.config import load_config, symbols, verdict_groups
from vwap_ema9.data import sessions


def test_universe_and_verdict_groups(cfg):
    assert len(cfg["universe"]["large_caps"]) == 20
    assert symbols(cfg)[:2] == ["SPY", "QQQ"]
    assert {"NVDA", "TSLA", "AMD", "PG"} <= set(symbols(cfg))
    assert "PLTR" in symbols(cfg)
    assert not {"WFC", "KO", "DIS", "BABA"} & set(symbols(cfg))
    assert set(cfg["universe"]["listed_from"]) <= set(symbols(cfg))
    groups = verdict_groups(cfg)
    assert list(groups) == ["SPY", "QQQ", "LARGE_CAPS"]
    assert groups["LARGE_CAPS"] == cfg["universe"]["large_caps"]


@pytest.mark.parametrize(
    "large_caps, message",
    [([f"X{i}" for i in range(21)], "more than 20"), (["AAPL", "SPY"], "listed twice")],
)
def test_bad_universe_is_rejected(cfg, tmp_path, large_caps, message):
    path = tmp_path / "bad.yaml"
    path.write_text(yaml.safe_dump({**cfg, "universe": {**cfg["universe"], "large_caps": large_caps}}))
    with pytest.raises(ValueError, match=message):
        load_config(path)


def test_split_is_the_first_70_percent_of_sessions(cfg):
    p = cfg["period"]
    days = sessions(p["start"], p["end"]).index.strftime("%Y-%m-%d").tolist()
    cut = int(len(days) * 0.7)
    assert [days[0], days[cut - 1], days[cut], days[-1]] == [
        p["start"], p["in_sample_end"], p["out_of_sample_start"], p["end"]
    ]
