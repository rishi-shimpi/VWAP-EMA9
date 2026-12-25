# Final report: does a 9 EMA / VWAP cross have an edge?

**Verdict: no demonstrated edge.** On SPY, QQQ and a group of 16 large stocks, the strategy lost money after costs in a
test period that was kept locked until the rules were frozen. It failed four of the five pass marks on all three.

Before costs, the average trade made roughly nothing. Costs turned that into a steady loss.

Research and education only, not investment advice.

## What was tested

The idea came from an Instagram reel showing large profits from trading the point where the 9-period EMA crosses VWAP on
3-minute bars. The rules visible on screen were turned into this test:

- **Entry:** when the 9 EMA crosses VWAP, trade in that direction at the next bar's open.
- **Exit:** when a bar closes back through the EMA, at a target of four times the initial risk, or by 15:57 ET.
- **Costs:** slippage of 1 cent per share each way, or 0.01% of the price for stocks if larger, plus a small regulatory fee. No commission.
- **Bearish trades** are short sales. They test the signal, and are included in every result unless stated.

The data is Alpaca's SIP feed (all US exchanges), 1-minute bars, from 4 January 2016 to 24 December 2026. The rules were
developed on data up to 6 September 2023. The rest was locked, then run once.

**The stocks were chosen with 2026 information, so every result for them carries hindsight bias.** They still lost.

## Result on the locked period

Source: Alpaca SIP. 7 September 2023 to 24 December 2026, shares, after costs.

| | SPY | QQQ | 16 stocks | Needed to pass |
|---|---:|---:|---:|---:|
| Net return | -10.1% | -13.2% | -38.8% | |
| Average net per trade, 95% interval | -$2.64 to $0.43 | -$3.30 to $0.49 | -$5.63 to -$3.45 | above zero |
| Profit factor | 0.91 | 0.92 | 0.84 | above 1.2 |
| Random entries beaten | 66% | 51% | 80% | above 95% |
| Net return at double costs | -22.0% | -25.2% | -63.1% | above zero |
| Trades | 2,248 | 2,232 | 34,056 | at least 100 |
| Average per trade before costs | +0.07 bps | -0.04 bps | +0.22 bps | |
| Average per trade after costs | -0.57 bps | -0.72 bps | -2.54 bps | |

1 bp is 0.01%. "Random entries" repeat the same trades, at the same time of day, on randomly chosen days.

The development period agrees: SPY lost 44.9%, QQQ 46.3% and the stocks (17 then) 79.0%.

![Value of $100 in the locked period](m5_equity.png)

Entering just before the cross, shown for information only, made 1.2% on SPY but lost 10.9% on QQQ and 17.5% on the stocks.
Full detail: [m5_out_of_sample.md](m5_out_of_sample.md).

## Could different settings rescue it?

These tests used the development period. All but the first were chosen after the verdict, so they are exploratory: a good
result here would be a lead, not proof.

| Test | Result | Detail |
|---|---|---|
| 64 mixes of EMA length and bar size | All lost money, on all three groups | [m4_robustness.md](m4_robustness.md) |
| Does price follow the cross? | By at most 0.6 bps in the first hour, less than the cost of a trade | [event_study.md](event_study.md) |
| Are moves after a cross unusually large? | No | [event_study.md](event_study.md) |
| Bars from 1 minute to 1 week | None of 27 combinations passed more than 3 of 5 marks | [timeframes.md](timeframes.md) |
| Options, **modelled prices** | All 70 combinations lost, by 1.1% to 8.4% of the premium per trade | [options_modelled.md](options_modelled.md) |

- **Bar size:** SPY on 15-minute bars made 12.5% and beat 98% of random entries. Its average trade cannot be told apart from
  zero, it loses at double costs, and the same bars lost money on QQQ and the stocks. One or two such results
  are expected by luck among 27. Bars of 4 hours or more needed adapted rules, with trades held overnight.
- **Holding until 15:57** instead of using the EMA stop beat nearly all random entries before costs. After costs, the gain on
  SPY (+0.22 bps) and QQQ (+0.41 bps) cannot be told apart from zero, and the stocks lost.
- **Options:** the tests used a 20% stop, a 50% target and a trailing stop, with 0 to 30 days to expiry. The prices came from
  Black-Scholes and Cboe volatility indexes, not real quotes, so this is weak evidence, above all for the shortest expiries.
  Shorter expiries lost more per trade. The signal's advantage over random entries never covered half the costs.

## A $50,000 account

Source: Alpaca SIP, shares, after costs. Both periods together, using the trades already recorded.

![A $50,000 account per ticker, against buying and holding SPY](account_50k.png)

**No ticker made money.** Risking 1% per trade without borrowing, $50,000 became:

| Ticker | End balance | Ticker | End balance | Ticker | End balance |
|---|---:|---|---:|---|---:|
| SPY | $23,920 | CRM | $9,580 | QCOM | $2,720 |
| QQQ | $22,270 | AAPL | $7,210 | INTC | $2,520 |
| META | $18,980 | MSFT | $6,960 | ORCL | $1,700 |
| NVDA | $16,850 | TSM | $5,700 | PLTR (from October 2020) | $860 |
| TSLA | $12,140 | PG | $5,540 | MRVL | $230 |
| AMZN | $9,780 | MU | $2,730 | AMD | $180 |

- Risking 2% gave almost the same result, because $50,000 cannot buy enough shares to reach that risk without borrowing.
- With 4x margin, SPY and QQQ each lost about 94% to 96%.
- No stock beat 95% of random entries in both periods.
- Slippage of 1 cent weighs heavily on shares that were once only a few dollars, such as AMD and MRVL.

## Next to the reel

The reel's figures are unverified claims, on an instrument it did not show. The strategy column is SPY in the locked period.

| | Reel | This test, SPY |
|---|---:|---:|
| Trades per session | about 0.5 | 2.7 |
| Win rate | 56.6% | 33.1% |
| Profit factor | 1.92 | 0.91 |
| Sharpe ratio | 1.60 to 1.66 | -0.73 |

The rules shown on screen trade about five times as often as the reel's backtest. It probably used extra filters or
different exits, so this report tests the visible rules and not necessarily the reel's exact system.

## Can the result be trusted?

- **No look-ahead:** signals use closed bars only, and fills happen at the next open or later. Automated tests enforce this.
- **Rebuilt separately:** a second version, written from scratch, matched all 93,006 development trades. That code is not in this repository.
- **Able to find an edge:** when given future prices on purpose, the engine showed a clear profit before costs.
- **Everything is logged:** all 310 results, including failures, are in [trials.csv](trials.csv).

## Limits

- Slippage is an assumption, not measured from real quotes. The verdict does not depend on it much, as there was
  almost no profit before costs.
- Prices come from one provider and were not compared with a second.
- GOOGL, AVGO and NOW were left out for missing data, and NFLX was left out of the locked period.
- A very small edge on SPY or QQQ cannot be ruled out, but it would have to be too small to matter after costs.
- The locked period has now been used. Any new version needs data from after 24 December 2026 for a fair test.
- The optional prop challenge simulation in the brief was not run.

## Conclusion

Stop here. Changing the exit, bar size, expiry or position size did not help, because the entry itself carries almost no
information. A different entry idea would be a better use of time than more tuning of this one.
