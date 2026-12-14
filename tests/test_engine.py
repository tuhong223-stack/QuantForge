import unittest

from quantforge import (
    Bar,
    Limits,
    Order,
    PaperBroker,
    Position,
    candles,
    replay,
    summarize,
)


def quote(t, p=100):
    return Bar(t, p, p, p, p)


class MarketTests(unittest.TestCase):
    def test_adapter(self):
        a = ["0", "99", "101", "98", "100", "1", "2", "3", "1"]
        b = ["60000", *a[1:]]
        live = [*b[:-1], "0"]
        self.assertEqual(
            candles([live, b, a], 0, 120, 60),
            [Bar(t, 99, 101, 98, 100, 2) for t in (0, 60)],
        )
        for rows in ([a, live], [a, a, b], [a, ["60001", *b[1:]]]):
            with self.assertRaises(ValueError):
                candles(rows, 0, 120, 60)

    def test_bad_data(self):
        for p in (float("inf"), float("nan"), 0, -1, True):
            with self.assertRaises(ValueError):
                quote(1, p)
        broker = PaperBroker(1000)
        broker.step(quote(1))
        with self.assertRaises(ValueError):
            broker.step(quote(1))


class ExecutionTests(unittest.TestCase):
    def test_causal_replay_and_stream(self):
        bars = [quote(i, p) for i, p in enumerate([80, 100, 120, 110])]
        seen = []

        def decide(bar, pos):
            seen.append((bar.time, pos.units))
            return Order(2) if bar.time == 0 else None

        result = replay(iter(bars), decide, 1000, funding={2: 0.01})
        self.assertEqual(seen, [(0, 0), (1, 2), (2, 2)])
        live = PaperBroker(1000)
        for bar in bars:
            live.step(
                bar,
                Order(2) if bar.time == 1 else None,
                funding=0.01 if bar.time == 2 else 0,
                final=bar.time == 3,
            )
        self.assertEqual(result.curve, live.curve)
        self.assertEqual(result.trades, live.trades)
        self.assertAlmostEqual(result.trades[0].net, 17.6)
        self.assertEqual(result.position, Position())

    def test_costs(self):
        b = PaperBroker(1000, fee=0.01, slip=0.01)
        b.step(quote(0), Order(-1))
        b.step(quote(1), Order(0), funding=0.01)
        self.assertAlmostEqual(b.trades[0].net, -5)
        self.assertAlmostEqual(b.fees, 2)
        self.assertEqual(b.funding, 1)
        self.assertEqual(summarize(b).losses, 1)

    def test_scale_and_reverse_rejection(self):
        b = PaperBroker(1000)
        b.step(quote(0), Order(-1))
        b.step(quote(1, 115), Order(-2))
        b.step(quote(2), Order(1))
        self.assertEqual(b.position, Position(-3, 110))
        self.assertEqual(len(b.rejections), 1)
        self.assertEqual(b.step(quote(3), Order(0)), 1030)

    def test_stop_before_target(self):
        for side in (1, -1):
            b = PaperBroker(1000)
            b.step(
                Bar(0, 100, 120, 80, 100), Order(side, 100 - side * 10, 100 + side * 10)
            )
            self.assertEqual(b.trades[0].reason, "stop")
            self.assertEqual(b.balance, 990)

    def test_gap(self):
        b = PaperBroker(1000)
        b.step(quote(0), Order(1, 90))
        b.step(quote(1, 70), Order(2))
        self.assertEqual(b.trades[0].exit_price, 70)
        self.assertEqual(b.position, Position())
        self.assertEqual(len(b.rejections), 1)

    def test_short_target(self):
        b = PaperBroker(1000)
        b.step(quote(0), Order(-2, 110, 90))
        self.assertEqual(b.step(quote(1, 80)), 1020)

    def test_liquidation_and_halt(self):
        for side in (1, -1):
            b = PaperBroker(100, limits=Limits(leverage=6, maintenance=0.05))
            b.step(quote(0), Order(side * 5))
            b.step(Bar(1, 100, 150, 50, 100))
            self.assertEqual(b.trades[0].reason, "liquidation")
            self.assertAlmostEqual(b.balance, b.trades[0].exit_price * 5 * 0.05)
            b.step(quote(2), Order(1))
            self.assertTrue(b.halted)
            self.assertFalse(b.position.units)

    def test_budget_includes_fees(self):
        b = PaperBroker(1000, fee=0.01, limits=Limits(max_loss=10))
        for i, order in enumerate(
            [Order(1), Order(1, 90), Order(11, 99), Order(1, 105)]
        ):
            b.step(quote(i), order)
        self.assertEqual(len(b.rejections), 4)
        self.assertEqual(b.fees, 0)
        b.step(quote(4), Order(1, 95))
        self.assertEqual(b.position.units, 1)

    def test_floor(self):
        b = PaperBroker(1000, limits=Limits(floor=990))
        b.step(quote(0), Order(2))
        b.step(quote(1, 90))
        self.assertTrue(b.halted)
        self.assertEqual(b.trades[0].reason, "floor")

    def test_stats(self):
        b = PaperBroker(1000)
        self.assertEqual(summarize(b).trades, 0)
        b.step(quote(0), Order(5))
        b.step(quote(1, 120))
        b.step(quote(2, 98))
        b.step(quote(3, 110), Order(0))
        s = summarize(b)
        self.assertAlmostEqual(s.max_drawdown, 0.1)
        self.assertAlmostEqual(s.total_return, 0.05)
        self.assertEqual(s.win_rate, 1)
