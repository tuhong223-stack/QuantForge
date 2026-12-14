from dataclasses import dataclass

from .market import number


@dataclass(frozen=True)
class Position:
    """Signed linear contract units with weighted average entry."""

    units: float = 0
    basis: float = 0

    def __post_init__(self):
        if not (
            number(self.units)
            and number(self.basis)
            and self.basis >= 0
            and bool(self.units) == bool(self.basis)
        ):
            raise ValueError("Invalid position")

    def pnl(self, price):
        return self.units * (price - self.basis)

    def add(self, units, price):
        if not number(units) or not units or units * self.units < 0:
            raise ValueError("Expected same-side addition")
        if not number(price) or price <= 0:
            raise ValueError("Invalid fill price")
        total = self.units + units
        return Position(total, (self.units * self.basis + units * price) / total)

    def liquidation(self, balance, maintenance):
        if not self.units:
            return None
        return (self.units * self.basis - balance) / (
            self.units - abs(self.units) * maintenance
        )
