"""Offline, single-asset simulation. Monetary inputs use integer minor units."""

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation


def classify_value(value, present=True):
    """Classify a nonnegative market field without treating missing data as zero."""
    if not present:
        return "missing"
    if value is None:
        return "null"
    try:
        number = Decimal(str(value))
    except InvalidOperation:
        return "invalid"
    if not number.is_finite() or number < 0:
        return "invalid"
    return "explicit_zero" if number == 0 else "positive"


@dataclass(frozen=True)
class PaperAccount:
    cash: int
    units: int = 0

    def __post_init__(self):
        if any(type(n) is not int or n < 0 for n in (self.cash, self.units)):
            raise ValueError("Insufficient funds, short position or invalid balance")

    def step(self, price, order=0, fee=0):
        """Fill a signed order at the supplied quote and return account and equity."""
        if type(price) is not int or price <= 0:
            raise ValueError("Expected a positive integer price")
        if type(order) is not int or type(fee) is not int or fee < 0:
            raise ValueError("Expected integer quantity and nonnegative integer fee")
        cash = self.cash - order * price - (fee if order else 0)
        account = PaperAccount(cash, self.units + order)
        return account, cash + account.units * price


def backtest(events, cash, fee=0):
    """Replay (price, order) pairs. An order fills at the next event's price."""
    account = PaperAccount(cash)
    pending = 0
    equity = []
    for price, order in events:
        if type(order) is not int:
            raise ValueError("Expected integer quantity")
        account, value = account.step(price, pending, fee)
        equity.append(value)
        pending = order
    return equity
