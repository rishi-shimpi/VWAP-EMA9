"""MODELLED options test of variant A on SPY and QQQ: premium stop, target and trailing stop, by expiry.

No real option prices are used. Development period only. Choices written before the first run:
  Signal      variant A, 3-minute bars, unchanged. Bullish buys a call, bearish buys a put, at the next bar's open.
  Contract    at the money ($1 strikes), expiring 0, 1, 5, 10 or 21 sessions later (about 0, 1, 7, 14 and 30 days),
              as if every expiry had always been listed. In fact, daily expiries only became complete in late 2022.
  Exits       stop 20% below the price paid, target 50% above it. "Trailing" lifts the stop to 20% below the best
              bid so far. Each is run with and without the original EMA stop. All trades close by 15:57.
  Fills       checked on 1-minute bars, against the bid. The bad side of each minute is checked before the good side,
              and a new high lifts the stop from the next minute on.
  Price       Black-Scholes, no interest or dividends. Volatility is 0.9 x the previous day's VIX9D (up to 9 days) or
              VIX (30 days), joined in a straight line between, and held still during the trade. The 0.9 allows for VIX
              sitting above at-the-money volatility. QQQ uses VXN, scaled by VIX9D/VIX for short expiries.
              A quarter of each day's variance falls overnight, the rest evenly through the session.
  Costs       spread of 1% of the premium, at least 2 cents. $0.045 per contract per side. 1 cent extra on stops.
  Random      40 runs: same time of day, direction and rules, on a random day within 60 sessions. With an EMA stop,
              the random trade lasts at most as long as the real one, as in milestone 4.
  Result      average return on the premium paid. The account figures put 1% of $25,000 in each trade, in part
              contracts and without compounding. The share too expensive for one whole contract is reported.
  Marks       the five in config/default.yaml, unchanged.
"""

from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from scipy.special import ndtr

from run_in_sample import DERIVED, RESULTS, ROOT, frame, log_trials, table, trial_row
from vwap_ema9.config import load_config
from vwap_ema9.data import load_bars, sessions
from vwap_ema9.robustness import block_indices, interval, random_days

SOURCE = "MODELLED option prices (Black-Scholes, Cboe VIX/VIX9D/VXN) on Alpaca SIP 1-minute shares"
EXPIRIES = {0: 0, 1: 1, 5: 7, 10: 14, 21: 30}  # sessions left: calendar days
RULES = {  # stop, target, trailing, EMA stop
    "EMA stop only": (None, None, False, True),
    "EMA stop, -20% / +50%": (0.2, 0.5, False, True),
    "EMA stop, trailing 20%, +50%": (0.2, 0.5, True, True),
    "EMA stop, trailing 20%, no target": (0.2, None, True, True),
    "-20% / +50%": (0.2, 0.5, False, False),
    "Trailing 20%, +50%": (0.2, 0.5, True, False),
    "Trailing 20%, no target": (0.2, None, True, False),
}
RUNS, SEED, STAKE = 40, 20261225, 0.01
FEE, STOP_SLIP = 0.045 / 100, 0.01


def volatility(symbol, days):
    """At-the-money volatility by expiry for each day, from the previous day's close."""
    read = lambda n: pd.read_csv(ROOT / "data" / "raw" / "cboe" / f"{n}.csv", index_col="DATE", parse_dates=True)["CLOSE"]
    vix, short = read("VIX"), read("VIX9D")
    long = vix if symbol == "SPY" else read("VXN")
    table_ = pd.DataFrame({"long": long, "short": long * short / vix}).loc[:days[-1]].dropna()
    known = table_.shift().reindex(days, method="ffill") * 0.9 / 100
    out = {}
    for left, calendar in EXPIRIES.items():
        w = np.clip((calendar - 9) / 21, 0, 1)
        out[left] = ((1 - w) * known["short"] + w * known["long"]).to_numpy()
    return out


def value(spot, strike, side, sd):
    """Black-Scholes value with no interest. `sd` is volatility x root of the time left."""
    sd = np.maximum(sd, 1e-6)
    d1 = np.log(spot / strike) / sd + sd / 2
    return np.maximum(side * (spot * ndtr(side * d1) - strike * ndtr(side * (d1 - sd))), 0)


def bid(mid, costs):
    return np.maximum(mid - costs * np.maximum(0.01, 0.005 * mid), 0)


def simulate(px, length, vol, day, start, side, latest, left, rule, costs=1.0):
    """Return on premium, exit minute and price paid for each trade. `px` holds open, high, low, close by day and minute."""
    stop_at, target_at, trailing, _ = rule
    o, h, l, c = px
    n = len(day)
    result, exit_minute = np.full(n, np.nan), np.full(n, -1)
    sd = lambda i, minute: vol[day[i]] * np.sqrt((left + 0.75 * (length[day[i]] - minute) / length[day[i]]) / 252)
    spot = o[day, start]
    live = np.flatnonzero(np.isfinite(spot) & np.isfinite(vol[day]) & (start < latest))
    strike = np.round(spot)
    mid = np.full(n, np.nan)
    mid[live] = value(spot[live], strike[live], side[live], sd(live, start[live]))
    paid = mid + costs * (np.maximum(0.01, 0.005 * mid) + FEE)
    stop = paid * (1 - stop_at) if stop_at else np.full(n, -1.0)
    target = paid * (1 + target_at) if target_at else np.full(n, np.inf)
    last = spot.copy()

    def close(i, price, minute):
        result[i] = (price - costs * FEE) / paid[i] - 1
        exit_minute[i] = minute[i]

    minute = start.copy()
    while len(live):
        i, m = live, minute[live]
        d = day[i]
        seen = np.isfinite(o[d, m])
        now = np.where(seen, o[d, m], last[i])
        at_open = bid(value(now, strike[i], side[i], sd(i, m)), costs)
        due = m >= latest[i]
        gap_stop, gap_target = seen & (at_open <= stop[i]) & (m > start[i]), seen & (at_open >= target[i])
        out = due | gap_stop | gap_target
        price = np.where(gap_stop & ~due, np.maximum(at_open - costs * STOP_SLIP, 0), at_open)
        close(i[out], price[out], minute)

        i, m, d, seen = i[~out], m[~out], d[~out], seen[~out]
        up, down = np.where(side[i] > 0, h[d, m], l[d, m]), np.where(side[i] > 0, l[d, m], h[d, m])
        worst, best = (bid(value(x, strike[i], side[i], sd(i, m)), costs) for x in (down, up))
        hit = seen & (worst <= stop[i])
        won = seen & ~hit & (best >= target[i])
        close(i[hit], np.maximum(stop[i[hit]] - costs * STOP_SLIP, 0), minute)
        close(i[won], target[i[won]], minute)
        stay = ~(hit | won)
        if trailing:
            lift = stay & seen
            stop[i[lift]] = np.maximum(stop[i[lift]], best[lift] * (1 - stop_at))
        last[i] = np.where(seen, c[d, m], last[i])
        live = i[stay]
        minute[live] += 1
    return result, exit_minute, paid


def crosses(df, calendar):
    """Day, entry minute, direction, and the minute the EMA stop would close the trade."""
    close, ema_, signal = (df[k].to_numpy() for k in ("close", "ema", "signal"))
    session, bar = calendar.get_indexer(df["session"]), df["bar"].to_numpy()
    rows = []
    for s in np.flatnonzero(signal):
        if s + 1 == len(df) or session[s + 1] != session[s] or bar[s + 1] != bar[s] + 1:
            continue
        k = s + 1
        while k < len(df) and session[k] == session[s] and (close[k] - ema_[k]) * signal[s] >= 0:
            k += 1
        ended = k < len(df) and session[k] == session[s]
        rows.append((session[s], bar[s + 1] * 3, signal[s], (bar[k] + 1) * 3 if ended else 999))
    return np.array(rows).T


def one_at_a_time(day, start, exit_minute):
    keep, busy = np.zeros(len(day), bool), (-1, -1)
    for i in range(len(day)):
        if exit_minute[i] >= 0 and (day[i], start[i]) >= busy:
            keep[i], busy = True, (day[i], exit_minute[i])
    return keep


def study(job):
    symbol, left = job
    cfg = load_config()
    calendar = sessions(cfg["period"]["start"], cfg["period"]["in_sample_end"])
    days = calendar.index
    length = ((calendar["session_close"] - calendar["session_open"]).dt.total_seconds() / 60).astype(int).to_numpy()
    bars = load_bars(symbol, days[0], days[-1], "alpaca").df
    row = days.get_indexer(bars.index.tz_localize(None).normalize())
    col = (bars.index.hour * 60 + bars.index.minute - 570).to_numpy()
    px = np.full((4, len(days), 391), np.nan)
    for k, name in enumerate(("open", "high", "low", "close")):
        px[k, row, col] = bars[name]
    vol = volatility(symbol, days)[left]
    day, start, side, ema_exit = crosses(frame(symbol, cfg), days)
    moved = random_days(len(days), RUNS, 60, np.random.default_rng(SEED))
    out = []
    for name, rule in RULES.items():
        flat = length[day] - 3
        latest = np.minimum(ema_exit, flat) if rule[3] else flat
        for costs in (1.0, 0.0, 2.0):
            r, end, paid = simulate(px, length, vol, day, start, side, latest, left, rule, costs)
            keep = one_at_a_time(day, start, end)
            t = pd.DataFrame({"symbol": symbol, "left": left, "rule": name, "costs": costs, "day": days[day[keep]], "start": start[keep],
                              "side": side[keep], "latest": latest[keep], "exit": end[keep], "paid": paid[keep], "ret": r[keep]})
            chance = []
            for table_ in moved if costs == 1 else moved[:10] if costs == 0 else []:
                d = table_[day[keep]]
                limit = np.minimum(latest[keep], length[d] - 3)
                chance.append(np.nanmean(simulate(px, length, vol, d, start[keep], side[keep], limit, left, rule, costs)[0]))
            out.append((t, chance))
    return out


def expiry_guide():
    """What the same small moves do to each expiry. An example, not market data: share price $500, volatility 16%, 10:30."""
    rows, spot, iv = [], 500.0, 0.16
    for left, calendar in EXPIRIES.items():
        sd = lambda minutes, extra=0: iv * np.sqrt((left + extra + 0.75 * (330 - minutes) / 390) / 252)
        call = lambda s, minutes=0: float(value(np.array(s), 500.0, 1, sd(minutes)))
        p = call(spot)
        moves = np.linspace(-0.1, 0.1, 200001)
        pct = value(500 * (1 + moves), 500.0, 1, sd(0)) / p - 1
        rows.append([f"{calendar} days", f"${p:.2f}", f"{100 * (call(501.5) / p - 1):+.0f}%", f"{100 * (call(498.5) / p - 1):+.0f}%",
                     f"{100 * (call(spot, 21) / p - 1):+.1f}%", f"{100 * (call(spot, 327) / p - 1):+.0f}%",
                     f"{100 * moves[np.searchsorted(pct, -0.2)]:+.2f}%", f"{100 * moves[np.searchsorted(pct, 0.5)]:+.2f}%"])
    return rows


def main():
    cfg = load_config()
    period, rule = cfg["period"], cfg["decision_rule"]
    days = sessions(period["start"], period["in_sample_end"]).index
    jobs = [(s, left) for left in EXPIRIES for s in ("SPY", "QQQ")]
    with ProcessPoolExecutor(5) as pool:
        parts = [x for done in pool.map(study, jobs) for x in done]
    idx = block_indices(len(days), 10, 5000, np.random.default_rng(SEED))
    everything = pd.concat([t for t, _ in parts], ignore_index=True)
    everything.to_parquet(DERIVED / "options_modelled_trades.parquet")
    pick = {(t["symbol"].iloc[0], t["left"].iloc[0], t["rule"].iloc[0], t["costs"].iloc[0]): (t, c) for t, c in parts}
    rows, log = [], []
    for (symbol, left, name, costs), (t, chance) in pick.items():
        if costs != 1:
            continue
        free, free_chance = pick[symbol, left, name, 0.0]
        twice = pick[symbol, left, name, 2.0][0]
        by_day = t.groupby("day")["ret"].agg(["sum", "size"]).reindex(days, fill_value=0).to_numpy(float)
        low, high = interval(by_day[idx, 0].sum(axis=1) / by_day[idx, 1].sum(axis=1))
        r, daily = t["ret"], by_day[:, 0] * STAKE
        pf = r[r > 0].sum() / -r[r <= 0].sum()
        beaten = 100 * np.mean(np.array(chance) < r.mean())
        marks = [low > 0, pf > rule["min_profit_factor"], beaten > rule["min_random_entry_percentile"], twice["ret"].sum() > 0, len(t) >= rule["min_trades"]]
        s = {"trades": len(t), "net_return": daily.sum(), "sharpe": daily.mean() / daily.std(ddof=1) * np.sqrt(252),
             "profit_factor": pf, "expectancy": r.mean() * STAKE * cfg["account"]["starting_capital"]}
        rows.append({"symbol": symbol, "days": EXPIRIES[left], "rule": name, **s, "win_rate": (r > 0).mean(), "ret": r.mean(), "ci_low": low,
                     "ci_high": high, "random": np.mean(chance), "beaten": beaten, "ret_free": free["ret"].mean(),
                     "random_free": np.mean(free_chance), "ret_2x": twice["ret"].mean(), "minutes": (t["exit"] - t["start"]).mean(),
                     "premium": t["paid"].median(), "too_expensive": (t["paid"] * 100 > 250).mean(), "marks_passed": sum(marks),
                     "marks": "".join("PF"[not m] for m in marks)})
        log.append(trial_row(f"OPT_{EXPIRIES[left]}d_{name.replace(',', ';')}", symbol, s, period) | {"source": SOURCE})
    out = pd.DataFrame(rows)
    out.round(5).to_csv(RESULTS / "options_modelled.csv", index=False)
    log_trials(log)

    def block(symbol):
        x = out[out["symbol"] == symbol]
        return table(["Exit rule", "Expiry (days)", "Trades", "Minutes held", "Win rate", "Average return on premium", "95% interval", "Random entries", "Random runs beaten",
                      "Before costs", "Random before costs", "At 2x costs", "Profit factor", "Marks passed"],
                     [[r.rule, r.days, f"{r.trades:,}", f"{r.minutes:.0f}", f"{r.win_rate:.0%}", f"{r.ret:+.2%}", f"{r.ci_low:+.2%} to {r.ci_high:+.2%}", f"{r.random:+.2%}",
                       f"{r.beaten:.0f}%", f"{r.ret_free:+.2%}", f"{r.random_free:+.2%}", f"{r.ret_2x:+.2%}", f"{r.profit_factor:.2f}", f"{r.marks_passed} of 5"] for r in x.itertuples()])

    size = out[out["rule"] == "-20% / +50%"]
    text = f"""# MODELLED options test: premium stop, target and expiry. Development period

**Source: {SOURCE}. {period['start']} to {period['in_sample_end']}.**
These are not real option prices, so this is weak evidence, above all for 0 and 1 day options. It is in-sample and not a verdict.
All choices were fixed before the first run and are listed at the top of `scripts/options_modelled.py`.

{chr(10).join(f"## {s}{chr(10)}{chr(10)}{block(s)}{chr(10)}" for s in ("SPY", "QQQ"))}
## Cost of one contract

The brief allows 1% of the account, $250, per trade.

{table(["Symbol, expiry", "Median premium for one contract", "Trades where one contract costs more than $250"], [[f"{r.symbol}, {r.days} days", f"${100 * r.premium:,.0f}", f"{r.too_expensive:.0%}"] for r in size.itertuples()])}

## How expiry changes an option: an example

At-the-money call, share price $500, volatility 16%, bought at 10:30. Calculated, not market data, and before costs.

{table(["Expiry", "Premium per share", "Shares +0.3%", "Shares -0.3%", "No move for 21 minutes", "No move until 15:57", "Move to lose 20%", "Move to gain 50%"], expiry_guide())}
"""
    (RESULTS / "options_modelled.md").write_text(text)
    print(text)
    print(out["marks"].value_counts().to_dict())


if __name__ == "__main__":
    main()
