from pathlib import Path

import pandas as pd
import yaml

DEFAULT_PATH = Path(__file__).resolve().parents[2] / "config" / "default.yaml"
MAX_LARGE_CAPS = 20


def load_config(path=DEFAULT_PATH) -> dict:
    cfg = yaml.safe_load(Path(path).read_text())
    names = symbols(cfg)
    if len(cfg["universe"]["large_caps"]) > MAX_LARGE_CAPS:
        raise ValueError(f"more than {MAX_LARGE_CAPS} large caps")
    if len(set(names)) != len(names):
        raise ValueError("a symbol is listed twice")
    judged = [s for members in verdict_groups(cfg).values() for s in members]
    if sorted(judged) != sorted(names):
        raise ValueError("every symbol must belong to exactly one verdict group")
    return cfg


def symbols(cfg: dict) -> list[str]:
    return cfg["universe"]["etfs"] + cfg["universe"]["large_caps"]


def listed_from(cfg: dict, symbol: str) -> pd.Timestamp:
    """First session to use for a symbol."""
    return pd.Timestamp(cfg["universe"]["listed_from"].get(symbol, cfg["period"]["start"]))


def verdict_groups(cfg: dict) -> dict[str, list[str]]:
    """Symbols judged together. A group may name a universe list instead of symbols."""
    return {
        name: cfg["universe"][members] if isinstance(members, str) else members
        for name, members in cfg["verdict_groups"].items()
    }
