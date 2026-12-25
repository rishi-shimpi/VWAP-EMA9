"""Variant A resized to a $50,000 account per ticker, risking 1% or 2% per trade. Resizes saved trades; runs no backtest.

Fixed before the first run. "Risk" is the distance used by the project, 1.5 x ATR. Shares are capped at 1x the account
(cash) or 4x (day-trading margin). Costs per share are the ones already recorded. The development and locked periods run
on as one account. Locked trades are those of the single milestone 5 run. Options use the MODELLED development trades,
with 1% or 2% of the account spent on premium, in whole contracts.
"""

import pickle

import numpy as np
import pandas as pd

from run_in_sample import DERIVED, RESULTS, log_trials, trial_row
from vwap_ema9.config import load_config

CAPITAL = 50_000


def resize(t, capital, risk, cap):
    """Account value after each trade, and each trade's profit."""
    cost = ((t["slippage"] + t["fees"]) / t["shares"]).to_numpy()
    move = (t["direction"] * (t["exit_price"] - t["entry_price"])).to_numpy()
    price, unit = t["entry_price"].to_numpy(), t["risk_per_share"].to_numpy()
    equity, value, net = capital, [], []
    for i in range(len(t)):
        shares = int(max(min(equity * risk / unit[i], equity * cap / price[i]), 0))
        net.append(shares * (move[i] - cost[i]))
        equity += net[-1]
        value.append(equity)
    return np.array(value), np.array(net)


def summary(value, net, sessions_, days, capital):
    daily = pd.Series(net).groupby(sessions_.to_numpy()).sum().reindex(days, fill_value=0)
    curve = capital + daily.cumsum()
    r = daily / (curve - daily)
    peak = curve.cummax().clip(lower=capital)
    return {"trades": len(net), "net_return": value[-1] / capital - 1, "sharpe": r.mean() / r.std() * np.sqrt(252),
            "profit_factor": net[net > 0].sum() / -net[net <= 0].sum(), "expectancy": net.mean(),
            "drawdown": (curve / peak - 1).min(), "end": value[-1]}, curve


def main():
    cfg = load_config()
    dev = pd.read_parquet(DERIVED / "m3_trades.parquet")
    old, new = (pickle.loads((DERIVED / f).read_bytes()) for f in ("m4_checks.pkl", "m5_calculations.pkl"))
    old, new = {r[0]: r for r in old}, {r[0]: r for r in new}
    worst = 0
    for s, t in dev.groupby("symbol"):  # the project's own sizing must come back
        worst = max(worst, abs(resize(t, 25000, 0.005, 1)[0][-1] / t["equity"].iloc[-1] - 1))
    print(f"check: project's own $25,000 results reproduced to within {100 * worst:.3f}%")

    rows, curves = [], {}
    beaten = lambda r, x: 100 * np.mean(r[2]["A"]["net"] / r[2]["A"]["n"] < x["net_bps"].mean())
    for s in dev["symbol"].unique():
        a, b = old[s][1]["A", 1], new[s][1]["A", 1] if s in new else None
        hold = old[s][4] if b is None else pd.concat([old[s][4], new[s][4]])
        periods = {"development": (a, old[s][4].index), "locked": (b, new[s][4].index if s in new else None),
                   "whole": (a if b is None else pd.concat([a, b]), hold.index)}
        for period, (t, days) in periods.items():
            if t is None:
                continue
            for risk in (0.01, 0.02):
                for cap in (1, 4):
                    value, net = resize(t, CAPITAL, risk, cap)
                    out, curve = summary(value, net, t["session"], days, CAPITAL)
                    rows.append({"symbol": s, "period": period, "risk": risk, "cap": cap, **out})
                    if period == "whole":
                        curves[s, risk, cap] = curve
            rows[-4]["beaten"] = beaten((old if period == "development" else new)[s], t) if period != "whole" else np.nan
        curves[s, "hold"] = CAPITAL * (1 + hold).cumprod()
    out = pd.DataFrame(rows)
    out.round(5).to_csv(RESULTS / "account_50k.csv", index=False)

    log = []
    for r in out[(out["period"] != "whole") & out["symbol"].isin(["SPY", "QQQ"])].to_dict("records"):
        p = cfg["period"]
        span = {"start": p["start"], "in_sample_end": p["in_sample_end"]} if r["period"] == "development" else \
            {"start": p["out_of_sample_start"], "in_sample_end": p["end"]}
        log.append(trial_row(f"A_target_4R_50k_risk{r['risk']:.0%}_cap{r['cap']}x", r["symbol"], r, span))
    log_trials(log)

    stocks = [s for s in new if s not in ("SPY", "QQQ")]
    chart = pd.DataFrame({"SPY": curves["SPY", .01, 1], "QQQ": curves["QQQ", .01, 1],
                          "Average of 16 stocks": pd.DataFrame({s: curves[s, .01, 1] for s in stocks}).mean(axis=1),
                          "Buy and hold SPY": curves["SPY", "hold"]}).resample("QE").last().round(0)
    chart.index = chart.index.strftime("%Y-%m-%d")
    chart.to_csv(RESULTS / "account_50k_chart.csv", index_label="date")

    show = lambda x: x.to_string(float_format=lambda v: f"{v:,.3f}")
    piv = out[out["cap"] == 1].pivot(index="symbol", columns=["period", "risk"], values="net_return")
    piv["dev beaten"] = out[out.period == "development"].dropna(subset="beaten").set_index("symbol")["beaten"]
    piv["locked beaten"] = out[out.period == "locked"].dropna(subset="beaten").set_index("symbol")["beaten"]
    print(show(piv.sort_values(("whole", .01), ascending=False)))
    print("rank correlation, development v locked:", piv["development"][.01].corr(piv["locked"][.01], method="spearman"))
    print(show(out[out["period"].eq("whole") & out["symbol"].isin(["SPY", "QQQ"])]))
    print("4x cap, whole period, return range", out[(out.cap == 4) & (out.period == "whole")].groupby("risk")["net_return"].agg(["min", "max"]))
    print("rows with a profit:", (out["net_return"] > 0).sum(), "of", len(out))

    o = pd.read_parquet(DERIVED / "options_modelled_trades.parquet")
    o = o[o["costs"].eq(1) & o["rule"].isin(["-20% / +50%", "Trailing 20%, +50%"])]
    print("\nMODELLED options, development period, $50,000, whole contracts")
    for (s, left, rule), t in o.groupby(["symbol", "left", "rule"]):
        line = []
        for stake in (.01, .02):
            equity, taken = CAPITAL, 0
            for paid, r in zip(t["paid"] * 100, t["ret"]):
                n = int(max(equity, 0) * stake / paid)
                equity += n * paid * r
                taken += n > 0
            line.append(f"{stake:.0%}: {equity / CAPITAL - 1:+.1%} ({taken}/{len(t)} trades)")
        print(s, left, rule, *line)
    same = pd.read_parquet(DERIVED / "options_modelled_trades.parquet").query("costs == 1 and rule == 'EMA stop only' and left == 5")
    for s, t in same.groupby("symbol"):
        px = dev[dev.symbol == s].entry_price.mean()
        print(s, "7-day option, EMA stop only: loss per trade in bps of share exposure (delta 0.5):",
              round(1e4 * (t.ret * t.paid).mean() / (0.5 * px), 2), "| shares:", round(old[s][1]["A", 1].net_bps.mean(), 2))


if __name__ == "__main__":
    main()
