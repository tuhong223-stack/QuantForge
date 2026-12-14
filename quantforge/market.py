"""Validate closed candles before replay."""

from dataclasses import dataclass
from math import isfinite


def number(x):
    return type(x) in (float, int) and isfinite(x)


@dataclass(frozen=True)
class Bar:
    time: int  # Unix seconds at open
    open: float
    high: float
    low: float
    close: float
    volume: float = 0

    def __post_init__(self):
        if type(self.time) is not int or self.time < 0:
            raise ValueError("Expected nonnegative integer seconds")
        if not all(
            map(number, (self.open, self.high, self.low, self.close, self.volume))
        ):
            raise ValueError("Expected finite OHLCV")
        if not (
            0
            < self.low
            <= min(self.open, self.close)
            <= max(self.open, self.close)
            <= self.high
            and self.volume >= 0
        ):
            raise ValueError("Invalid candle range or volume")


def candles(rows, start, end, interval):
    """Normalize newest-first or unordered OKX rows over [start, end)."""
    if (
        any(type(x) is not int for x in (start, end, interval))
        or interval <= 0
        or not 0 <= start < end
        or (end - start) % interval
    ):
        raise ValueError("Invalid window")
    bars = {}
    for row in rows:
        if len(row) < 9:
            raise ValueError("Incomplete row")
        if str(row[8]) != "1":
            continue
        ms = int(str(row[0]))
        t = ms // 1000
        if start <= t < end:
            if ms % 1000 or (t - start) % interval or t in bars:
                raise ValueError("Duplicate or misaligned candle")
            bars[t] = Bar(t, *(float(str(row[i])) for i in (1, 2, 3, 4, 6)))
    if len(bars) != (end - start) // interval:
        raise ValueError("Missing confirmed candle")
    return [bars[t] for t in range(start, end, interval)]
