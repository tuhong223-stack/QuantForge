import unittest

from quantforge import PaperAccount, backtest, classify_value


class SimulationTests(unittest.TestCase):
    def test_market_fields(self):
        self.assertEqual(classify_value(None, False), "missing")
        self.assertEqual(classify_value(None), "null")
        self.assertEqual(classify_value("0"), "explicit_zero")
        self.assertEqual(classify_value("0.1"), "positive")
        for value in (-1, True, "NaN", "inf", ""):
            self.assertEqual(classify_value(value), "invalid")

    def test_next_quote_and_fees(self):
        events = [(10, 2), (12, 0), (15, -2), (16, 5)]
        self.assertEqual(backtest(events, 100, 1), [100, 99, 105, 106])

    def test_paper_fill(self):
        account, equity = PaperAccount(100).step(12, 2, 1)
        self.assertEqual((account.cash, account.units, equity), (75, 2, 99))

    def test_rejections(self):
        for args in [(10, -1), (10, 10, 1), (0, 0), (10, True), (10, 1, -1)]:
            with self.assertRaises(ValueError):
                PaperAccount(100).step(*args)
