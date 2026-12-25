import numpy as np


def slippage_per_share(price, is_etf: bool, costs: dict):
    """Adverse price move assumed on each side of a trade, in dollars per share."""
    flat = costs["slippage_per_share_per_side"]
    if is_etf:
        return flat
    return np.maximum(flat, price * costs["stock_slippage_floor_bps"] / 10_000)


def trade_costs(direction, shares, entry, exit_, is_etf: bool, costs: dict, multiple: float = 1.0):
    """Total (slippage, fees) in dollars for a round trip, scaled by `multiple`.

    Works on single trades and on arrays, so the random-entry benchmark pays
    exactly the same costs as the strategy.
    """
    slippage = shares * (slippage_per_share(entry, is_etf, costs) + slippage_per_share(exit_, is_etf, costs))
    sale_price = np.where(np.asarray(direction) > 0, exit_, entry)
    fees = 2 * shares * costs["commission_per_share"] + shares * sale_price * costs["sell_fee_bps"] / 10_000
    return slippage * multiple, fees * multiple
