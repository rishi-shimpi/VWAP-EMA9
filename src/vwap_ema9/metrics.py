import numpy as np
import pandas as pd

DAYS = 252


def daily_returns(trades: pd.DataFrame, accounts: dict[str, pd.DatetimeIndex], capital: float) -> pd.Series:
    """Daily return of a group of separate accounts, including days without trades.

    `accounts` maps each symbol to the sessions it was open for. Each day's
    return is total P&L over the accounts' total equity at the previous close.
    """
    pnl, start_equity = {}, {}
    for symbol, days in accounts.items():
        mine = trades[trades["symbol"] == symbol] if len(trades) else trades
        daily = mine.groupby("session")["net"].sum() if len(mine) else pd.Series(dtype=float)
        pnl[symbol] = daily.reindex(days, fill_value=0.0)
        start_equity[symbol] = capital + pnl[symbol].cumsum() - pnl[symbol]
    return (pd.DataFrame(pnl).sum(axis=1) / pd.DataFrame(start_equity).sum(axis=1)).sort_index()


def summarise(trades: pd.DataFrame, returns: pd.Series, open_minutes: float) -> dict:
    """Headline figures. `open_minutes` is total market minutes across the accounts."""
    curve = (1 + returns).cumprod()
    peak = curve.cummax().clip(lower=1.0)
    under = curve < peak
    spell = under.groupby((~under).cumsum()).cumsum()
    sd, downside = returns.std(), np.sqrt((returns.clip(upper=0) ** 2).mean())
    net = trades["net"]
    wins, losses = net[net > 0], net[net <= 0]
    held = (trades["exit_time"] - trades["entry_time"]).dt.total_seconds() / 60
    traded_value = (trades["shares"] * (trades["entry_price"] + trades["exit_price"])).sum()
    ordered = trades.sort_values("exit_time")["net"] <= 0
    return {
        "net_return": curve.iloc[-1] - 1,
        "cagr": curve.iloc[-1] ** (DAYS / len(returns)) - 1,
        "volatility": sd * np.sqrt(DAYS),
        "sharpe": returns.mean() / sd * np.sqrt(DAYS) if sd > 0 else np.nan,
        "sortino": returns.mean() / downside * np.sqrt(DAYS) if downside > 0 else np.nan,
        "max_drawdown": (curve / peak - 1).min(),
        "drawdown_days": int(spell.max()),
        "trades": len(trades),
        "win_rate": len(wins) / len(trades),
        "avg_win": wins.mean(),
        "avg_loss": losses.mean(),
        "profit_factor": wins.sum() / -losses.sum() if losses.sum() < 0 else np.nan,
        "expectancy": net.mean(),
        "gross_per_trade": trades["gross"].mean(),
        "cost_per_trade": (trades["slippage"] + trades["fees"]).mean(),
        "longest_losing_streak": int(ordered.groupby((~ordered).cumsum()).sum().max()),
        "avg_minutes_held": held.mean(),
        "exposure": held.sum() / open_minutes,
        # Slippage per side, as a share of price, at which the group just breaks even.
        "breakeven_slippage_bps": 10_000 * (trades["gross"] - trades["fees"]).sum() / traded_value,
    }
