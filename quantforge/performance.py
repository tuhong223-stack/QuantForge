from dataclasses import dataclass


@dataclass(frozen=True)
class Stats:
    total_return: float
    max_drawdown: float
    trades: int
    wins: int
    losses: int
    win_rate: float
    fees: float
    funding: float


def summarize(broker):
    peak = last = broker.initial
    drawdown = 0
    for _, last in broker.curve:
        peak = max(peak, last)
        drawdown = max(drawdown, 1 - last / peak)
    n = len(broker.trades)
    wins = sum(t.net > 0 for t in broker.trades)
    losses = sum(t.net < 0 for t in broker.trades)
    return Stats(
        last / broker.initial - 1,
        drawdown,
        n,
        wins,
        losses,
        wins / n if n else 0,
        broker.fees,
        broker.funding,
    )
