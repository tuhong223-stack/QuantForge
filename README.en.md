# QuantForge

[中文](README.md) · [MIT](LICENSE) · [Tests](../../actions/workflows/tests.yml)

Replay historical bars and simulate paper orders using one execution model. Each account handles a single linear instrument with long or short exposure, scale-ins and full exits. Runs offline on Python 3.10+ with the standard library.

## Quick start

Run from the repository root.

```sh
python -m unittest discover -v
python -m examples.demo
```

The [demo](examples/demo.py) verifies matching equity curves. A synthetic order submitted after the first close buys two units at the next open of 51. Closing at 54 takes equity from 1000 to 1006 with zero costs.

```python
from quantforge import Bar, Limits, Order, replay, summarize

bars = [Bar(i, p, p, p, p) for i, p in enumerate([50, 51, 54])]
orders = {0: Order(2, stop=48, target=60)}
result = replay(bars, lambda bar, pos: orders.get(bar.time), 1000,
                limits=Limits(leverage=1, max_loss=10))
print(result.trades, result.rejections, summarize(result))
```

## Execution model

| Module | Contract |
| --- | --- |
| [Market](quantforge/market.py) | Bar takes Unix opening seconds and OHLCV. candles(rows, start, end, interval) normalizes OKX arrays using milliseconds, OHLC and column seven for volume. It skips unconfirmed rows and rejects gaps, duplicates or misalignment in [start, end) specified in seconds. |
| [Replay](quantforge/engine.py) | replay calls decide(bar, position) after each nonfinal close for next-open execution. The last close settles exposure. Callbacks should only use information available at decision time. |
| [Paper execution](quantforge/paper.py) | PaperBroker.step(bar, order) takes a pre-open instruction and returns closing equity. Set final=True to settle. fee and slip are per-side fractions. funding is a signed cost rate on carried opening notional, positive for debits. Pass a timestamp-to-rate mapping to replay. |
| [Positions](quantforge/position.py) | Positive Order units buy long, negative sell short, zero flattens, None waits. Scale-ins use weighted cost and retain omitted exit levels. Opposite additions are rejected. |
| [Risk](quantforge/risk.py) | Limits checks leverage and optional max_loss in currency including estimated stop costs on entry and additions. maintenance sets the maintenance margin fraction and floor sets minimum closing equity. Inspect rejections for skipped orders. |
| [Performance](quantforge/performance.py) | summarize measures return and peak drawdown from initial and closing equity. Win rate counts all closed trades in its denominator. Net results include fees and funding. Rates use fractions, so 0.01 means 1%. |

Funding precedes opening gap checks and orders. Liquidation takes priority on gaps. Gap stops use the open and targets use their specified level. Intrabar, the nearer adverse liquidation or stop barrier applies first. Stops precede targets on ambiguous bars. Liquidation or a floor breach halts trading. Gaps can exceed the planned stop budget.

The model uses floating point, full fills and a zero minimum settled balance. It omits order books, partial fills and tiered margin. Separate replays do not share collateral. Legacy PaperAccount, backtest and classify_value imports remain available with integer monetary amounts and flat fees for legacy fills.

## Privacy

Keep signals, instrument selection, credentials and account records outside the repository. Import the framework into a local program and supply a callback. Examples use synthetic orders. No live trading or private configuration loading is included. Inspect staged files before publishing since ignore rules cannot protect tracked files.
