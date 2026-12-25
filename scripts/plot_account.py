"""Chart of results/account_50k_chart.csv, for the final report."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from run_in_sample import AQUA, BLUE, INK, MUTED, ORANGE, RESULTS, SOURCE, style

d = pd.read_csv(RESULTS / "account_50k_chart.csv", index_col="date", parse_dates=True)
d.loc[pd.Timestamp("2016-01-04")] = 50_000.0
d = d.sort_index() / 1000
fig, ax = plt.subplots(figsize=(11, 5.8), dpi=130)
hold = d["Buy and hold SPY"]
ax.plot(d.index, hold, color=MUTED, lw=1.5, ls=(0, (6, 4)), label=f"Buy and hold SPY: ${hold.iloc[-1]:.1f}K at the end")
for name, color in (("SPY", BLUE), ("QQQ", ORANGE), ("Average of 16 stocks", AQUA)):
    ax.plot(d.index, d[name], color=color, lw=2, solid_capstyle="round", label=f"Strategy, {name if name != 'Average of 16 stocks' else 'average of 16 stocks'}: ${d[name].iloc[-1]:.1f}K at the end")
split = pd.Timestamp("2023-09-07")
ax.axvline(split, color=MUTED, lw=1)
ax.text(split, 196, " Locked period starts", color=MUTED, fontsize=8.5, va="top")
ax.set_ylim(0, 200)
ax.yaxis.set_major_formatter(lambda v, _: f"${v:.0f}K" if v else "$0")
ax.set_title("$50,000 per ticker, 1% risk per trade, after costs", loc="left", color=INK, fontsize=12)
ax.legend(frameon=False, labelcolor=INK, fontsize=9, loc="upper left")
style(ax)
fig.text(0.07, 0.0, f"Data: {SOURCE}. Quarter-end values, 4 January 2016 to 24 December 2026.\n"
         "Shares, no borrowing. Buy and hold leaves out dividends. The stocks were chosen with 2026 information, so that group "
         "carries hindsight bias. PLTR joins in October 2020.", color=MUTED, fontsize=7.5, va="top")
fig.savefig(RESULTS / "account_50k.png", bbox_inches="tight")
