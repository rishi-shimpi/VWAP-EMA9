"""Milestone 1 check: cross counts and one session drawn for checking by eye."""

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt

from vwap_ema9.config import load_config, symbols
from vwap_ema9.data import TZ, load_bars, resample_bars
from vwap_ema9.indicators import add_indicators
from vwap_ema9.signals import add_signals_a

RESULTS = Path(__file__).resolve().parents[1] / "results"
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
PRICE, EMA, VWAP = "#9c9c9c", "#257de0", "#f47230"


def main():
    cfg = load_config()
    names = symbols(cfg)
    print(f"{'symbol':8}{'sessions':>9}{'crosses/day':>13}{'signals/day':>13}  source")
    with ProcessPoolExecutor(max_workers=4) as pool:
        for row in pool.map(check_symbol, names):
            print(row)
    print(f"chart: {RESULTS / 'm1_synthetic_session.png'}")


def check_symbol(symbol):
    cfg = load_config()
    bars = load_bars(symbol, "2021-01-04", "2022-12-30", "synthetic", cfg["data"]["seed"])
    df = resample_bars(bars, cfg["bars"]["minutes"]).df
    df = add_signals_a(add_indicators(df, cfg), cfg)
    days = df["session"].nunique()
    crosses, signals = (df["cross"] != 0).sum() / days, (df["signal"] != 0).sum() / days
    if symbol == symbols(cfg)[0]:
        plot_session(df, symbol, bars.source)
    return f"{symbol:8}{days:>9}{crosses:>13.2f}{signals:>13.2f}  {bars.source}"


def plot_session(df, symbol, source):
    """Draw the first session that has a typical number of signals."""
    per_day = (df["signal"] != 0).groupby(df["session"]).sum()
    typical = per_day[per_day == int(per_day.median())].index[0]
    day = df[df["session"] == typical]
    t = day["close_time"].dt.tz_localize(None)

    fig, ax = plt.subplots(figsize=(12, 6), dpi=130)
    ax.plot(t, day["close"], color=PRICE, lw=1.2, label="3-minute close")
    ax.plot(t, day["ema"], color=EMA, lw=2, label="EMA 9")
    ax.plot(t, day["vwap"], color=VWAP, lw=2, label="VWAP")
    pad = (day["high"].max() - day["low"].min()) * 0.06
    for sign, marker, name in [(1, "^", "Bullish cross"), (-1, "v", "Bearish cross")]:
        for traded, face in [(True, INK), (False, "white")]:
            hit = (day["cross"] == sign) & ((day["signal"] != 0) == traded)
            if hit.any():
                label = name if traded else f"{name}, outside entry window"
                ax.scatter(t[hit], day["ema"][hit] - sign * pad, marker=marker, s=70,
                           facecolor=face, edgecolor=INK, zorder=5, label=label)
    ax.set_title(f"{symbol} {typical:%Y-%m-%d}: EMA 9 and VWAP crosses", loc="left", color=INK, fontsize=13)
    ax.text(0, -0.13, f"Data: {source}. Not real market prices. Markers sit at the signal bar's close.",
            transform=ax.transAxes, color=MUTED, fontsize=9)
    ax.set_xlabel(f"Time ({TZ})", color=MUTED)
    ax.set_ylabel("Price ($)", color=MUTED)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
    ax.grid(color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(GRID)
    ax.tick_params(colors=MUTED)
    ax.legend(frameon=False, labelcolor=INK, fontsize=9)
    RESULTS.mkdir(exist_ok=True)
    fig.savefig(RESULTS / "m1_synthetic_session.png", bbox_inches="tight")


if __name__ == "__main__":
    main()
