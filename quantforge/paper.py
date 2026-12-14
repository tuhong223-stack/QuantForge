"""Single-instrument linear contracts, settled in quote currency."""

from dataclasses import dataclass
from math import copysign

from .market import Bar, number
from .position import Position
from .risk import Limits


@dataclass(frozen=True)
class Order:
    """Signed addition. Zero closes the whole position at the next open."""

    units: float
    stop: float | None = None
    target: float | None = None

    def __post_init__(self):
        if not number(self.units):
            raise ValueError("Invalid quantity")
        for level in (self.stop, self.target):
            if level is not None and not (self.units and number(level) and level > 0):
                raise ValueError("Invalid exit level")


@dataclass(frozen=True)
class Trade:
    entry_time: int
    exit_time: int
    position: Position
    exit_price: float
    net: float
    reason: str


class PaperBroker:
    def __init__(self, cash, *, fee=0, slip=0, limits=None):
        limits = Limits() if limits is None else limits
        if not number(cash) or cash <= limits.floor:
            raise ValueError("Starting cash must exceed equity floor")
        if not all(number(x) and 0 <= x < 1 for x in (fee, slip)):
            raise ValueError("Invalid fee or slippage")
        self.initial = self.balance = self._before = cash
        self.fee, self.slip, self.limits = fee, slip, limits
        self.position = Position()
        self.stop = self.target = None
        self.fees = self.funding = 0
        self.halted = False
        self.trades = []
        self.curve = []
        self.rejections = []

    def _fill(self, mark, units):
        price = mark * (1 + copysign(self.slip, units))
        return price, abs(units) * price * self.fee

    def _enter(self, bar, order):
        price, fee = self._fill(bar.open, order.units)
        pos = self.position.add(order.units, price)
        stop = self.stop if order.stop is None else order.stop
        target = self.target if order.target is None else order.target
        before = self._before if self.position.units else self.balance
        stop_equity = None
        if stop is not None:
            if (bar.open - stop) * pos.units <= 0:
                raise ValueError("Stop on wrong side of open")
            exit_price, exit_fee = self._fill(stop, -pos.units)
            stop_equity = self.balance - fee + pos.pnl(exit_price) - exit_fee
        if target is not None and (target - bar.open) * pos.units <= 0:
            raise ValueError("Target on wrong side of open")
        self.limits.check(pos, bar.open, self.balance - fee, stop_equity, before)
        if not self.position.units:
            self._entry, self._before = bar.time, before
        self.position, self.stop, self.target = pos, stop, target
        self.balance -= fee
        self.fees += fee

    def _close(self, bar, mark, reason):
        pos = self.position
        price, fee = self._fill(mark, -pos.units)
        self.fees += fee
        self.balance = max(0, self.balance + pos.pnl(price) - fee)
        self.trades.append(
            Trade(
                self._entry, bar.time, pos, price, self.balance - self._before, reason
            )
        )
        self.position = Position()
        self.stop = self.target = None
        self.halted = (
            reason in ("liquidation", "floor") or self.balance <= self.limits.floor
        )

    def _protect(self, bar, gap):
        pos = self.position
        if not pos.units:
            return
        long = pos.units > 0
        adverse, favorable = (bar.low, bar.high) if long else (bar.high, bar.low)
        if gap:
            adverse = favorable = bar.open
        liq = pos.liquidation(self.balance, self.limits.maintenance)
        hit = self.stop is not None and (adverse - self.stop) * pos.units <= 0
        # For a continuous adverse move the nearer barrier triggers first.
        if (adverse - liq) * pos.units <= 0 and (
            gap or not hit or (liq - self.stop) * pos.units >= 0
        ):
            self._close(bar, bar.open if gap else liq, "liquidation")
        elif hit:
            self._close(bar, bar.open if gap else self.stop, "stop")
        elif self.target is not None and (favorable - self.target) * pos.units >= 0:
            self._close(bar, self.target, "target")

    def step(self, bar: Bar, order: Order | None = None, *, funding=0, final=False):
        """Apply a pre-bar order. Funding is a signed cost rate on carried notional."""
        if not isinstance(bar, Bar) or (
            order is not None and not isinstance(order, Order)
        ):
            raise TypeError("Expected Bar and optional Order")
        if not number(funding) or (self.curve and bar.time <= self.curve[-1][0]):
            raise ValueError("Invalid funding or out-of-order bar")
        carried = bool(self.position.units)
        cost = abs(self.position.units) * bar.open * funding
        self.balance -= cost
        self.funding += cost
        self._protect(bar, gap=True)
        if order is not None:
            if self.halted or (carried and not self.position.units):
                self.rejections.append((bar.time, "Halted or gap exit"))
            elif order.units:
                try:
                    self._enter(bar, order)
                except ValueError as exc:
                    self.rejections.append((bar.time, str(exc)))
            elif self.position.units:
                self._close(bar, bar.open, "order")
        self._protect(bar, gap=False)
        equity = self.balance + self.position.pnl(bar.close)
        if self.position.units and (equity <= self.limits.floor or final):
            self._close(
                bar, bar.close, "floor" if equity <= self.limits.floor else "end"
            )
            equity = self.balance
        self.curve.append((bar.time, equity))
        return equity
