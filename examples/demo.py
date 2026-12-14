"""Run with python -m examples.demo from the repository root."""

from quantforge import Bar, Order, PaperBroker, replay, summarize

bars = [Bar(i, p, p, p, p) for i, p in enumerate([50, 51, 54])]
# Synthetic one-off instruction after the first close.
orders = {0: Order(2, stop=48, target=60)}
result = replay(bars, lambda bar, pos: orders.get(bar.time), 1000)
stream = PaperBroker(1000)
stream.step(bars[0])
stream.step(bars[1], orders[0])
stream.step(bars[2], final=True)
assert result.curve == stream.curve == [(0, 1000), (1, 1000), (2, 1006)]
print(result.trades)
print(summarize(result))
