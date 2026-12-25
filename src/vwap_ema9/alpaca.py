"""Download 1-minute bars from Alpaca into an append-only Parquet cache.

Fetches price data only. Files are named by the dates they cover and are never
overwritten, so an interrupted download resumes where it stopped.
"""

import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import requests

from .config import listed_from, symbols
from .data import MINUTE, TZ, check_not_locked, sessions

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "data" / "raw" / "alpaca_sip"
SOURCE = "Alpaca SIP (all US exchanges), 1-minute, unadjusted prices"
BASE_URL = "https://data.alpaca.markets"
REQUESTS_PER_MINUTE = 185  # the free plan allows 200
FIELDS = {"t": "open_time", "o": "open", "h": "high", "l": "low", "c": "close", "v": "volume"}


def _keys() -> dict:
    lines = (ROOT / ".env").read_text().splitlines()
    env = dict(line.split("=", 1) for line in lines if "=" in line and not line.startswith("#"))
    return {
        "APCA-API-KEY-ID": env["ALPACA_API_KEY"].strip(),
        "APCA-API-SECRET-KEY": env["ALPACA_SECRET_KEY"].strip(),
    }


class Client:
    def __init__(self):
        self._http = requests.Session()
        self._http.headers.update(_keys())
        self._lock = threading.Lock()
        self._next = 0.0

    def get(self, path: str, params: dict) -> dict:
        for attempt in range(6):
            with self._lock:
                wait = self._next - time.monotonic()
                self._next = max(self._next, time.monotonic()) + 60 / REQUESTS_PER_MINUTE
            if wait > 0:
                time.sleep(wait)
            try:
                r = self._http.get(BASE_URL + path, params=params, timeout=60)
            except (requests.ConnectionError, requests.Timeout):
                time.sleep(2**attempt)
                continue
            if r.status_code == 200:
                return r.json()
            if r.status_code != 429 and r.status_code < 500:
                raise RuntimeError(f"Alpaca returned {r.status_code}: {r.text[:200]}")
            time.sleep(2**attempt)
        raise RuntimeError(f"gave up on {path} after repeated failures")

    def session_bars(self, names: list[str], session_open, session_close) -> dict[str, list]:
        """Regular-hours bars for one session. The bar at the close itself is left out."""
        params = {
            "symbols": ",".join(names),
            "timeframe": "1Min",
            "start": session_open.isoformat(),
            "end": (session_close - MINUTE).isoformat(),
            "adjustment": "raw",
            "feed": "sip",
            "limit": 10000,
        }
        got: dict[str, list] = {name: [] for name in names}
        while True:
            page = self.get("/v2/stocks/bars", params)
            for name, bars in (page.get("bars") or {}).items():
                got[name].extend(bars)
            if not page.get("next_page_token"):
                return got
            params["page_token"] = page["next_page_token"]


def download(cfg: dict, start=None, end=None, names: list[str] | None = None) -> None:
    """Fetch every missing month between start and end, for `names` or the whole universe."""
    names = names or symbols(cfg)
    start = start or cfg["period"]["start"]
    end = end or cfg["period"]["in_sample_end"]
    check_not_locked(end, cfg)
    client = Client()
    days = sessions(start, end)
    for _, month in days.groupby(days.index.strftime("%Y-%m")):
        span = f"{month.index[0]:%Y-%m-%d}_{month.index[-1]:%Y-%m-%d}.parquet"
        paths = {s: CACHE / s / span for s in names if month.index[-1] >= listed_from(cfg, s)}
        missing = [s for s, path in paths.items() if not path.exists()]
        if not missing:
            continue

        def fetch(row):
            wanted = [s for s in missing if row.Index >= listed_from(cfg, s)]
            return client.session_bars(wanted, row.session_open, row.session_close)

        with ThreadPoolExecutor(8) as pool:
            results = list(pool.map(fetch, month.itertuples()))
        for name in missing:
            rows = [bar for day in results for bar in day.get(name, [])]
            if not rows:
                raise RuntimeError(f"no bars for {name} in {span}")
            df = pd.DataFrame(rows)[list(FIELDS)].rename(columns=FIELDS)
            df["open_time"] = pd.to_datetime(df["open_time"], utc=True)
            _write_new(df, paths[name])
        print(f"{span[:-8]}  {len(missing)} symbols", flush=True)
    _download_splits(client, names, start, end)


def _write_new(df: pd.DataFrame, path: Path) -> None:
    if path.exists():
        raise FileExistsError(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(".partial")
    df.to_parquet(partial, index=False)
    partial.rename(path)


def _download_splits(client: Client, names: list[str], start, end) -> None:
    path = CACHE / f"splits_{start}_{end}.json"
    if path.exists():
        return
    params = {
        "symbols": ",".join(names),
        "types": "forward_split,reverse_split",
        "start": start,
        "end": end,
        "limit": 1000,
    }
    found = client.get("/v1/corporate-actions", params)["corporate_actions"]
    splits = [
        {"symbol": s["symbol"], "ex_date": s["ex_date"], "ratio": s["new_rate"] / s["old_rate"]}
        for kind in ("forward_splits", "reverse_splits")
        for s in found.get(kind, [])
    ]
    path.write_text(json.dumps(sorted(splits, key=lambda s: s["ex_date"]), indent=1))


def read_cached(symbol: str, start, end) -> pd.DataFrame:
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    frames = []
    for path in sorted((CACHE / symbol).glob("*.parquet")):
        first, last = (pd.Timestamp(d) for d in path.stem.split("_"))
        if first <= end and last >= start:
            frames.append(pd.read_parquet(path))
    if not frames:
        raise FileNotFoundError(f"no cached bars for {symbol}; run scripts/download_data.py")
    df = pd.concat(frames)
    df.index = pd.DatetimeIndex(df.pop("open_time")).tz_convert(TZ)
    day = df.index.tz_localize(None).normalize()
    return df[(day >= start) & (day <= end)]


def read_splits(symbol: str) -> pd.Series:
    """Split ratios by ex-date, e.g. 4.0 for a 4-for-1."""
    found = {}
    for path in CACHE.glob("splits_*.json"):
        for s in json.loads(path.read_text()):
            if s["symbol"] == symbol:
                found[pd.Timestamp(s["ex_date"])] = s["ratio"]
    return pd.Series(found, dtype=float).sort_index()
