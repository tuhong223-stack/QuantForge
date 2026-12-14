from dataclasses import dataclass

from .market import number


@dataclass(frozen=True)
class Limits:
    leverage: float = 1
    maintenance: float = 0
    floor: float = 0
    max_loss: float | None = None

    def __post_init__(self):
        if not (
            all(map(number, (self.leverage, self.maintenance, self.floor)))
            and self.leverage > 0
            and 0 <= self.maintenance < 1
            and self.floor >= 0
        ):
            raise ValueError("Invalid risk limits")
        if self.max_loss is not None and not (
            number(self.max_loss) and self.max_loss > 0
        ):
            raise ValueError("Invalid loss budget")

    def check(self, position, mark, balance, stop_equity, initial):
        equity = balance + position.pnl(mark)
        exposure = abs(position.units) * mark
        if (
            equity <= max(self.floor, exposure * self.maintenance)
            or exposure > equity * self.leverage
        ):
            raise ValueError("Insufficient margin or leverage exceeded")
        if self.max_loss is not None and (
            stop_equity is None or initial - stop_equity > self.max_loss
        ):
            raise ValueError("Stop missing or loss budget exceeded")
