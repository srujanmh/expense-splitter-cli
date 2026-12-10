import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

import expense_splitter as es


class SplitTests(unittest.TestCase):
    def test_even_split(self):
        shares = es.split_shares(Decimal("90.00"), ["A", "B", "C"])
        self.assertEqual(set(shares.values()), {Decimal("30.00")})

    def test_leftover_cents_are_distributed(self):
        shares = es.split_shares(Decimal("100.00"), ["A", "B", "C"])
        self.assertEqual(shares["A"], Decimal("33.34"))
        self.assertEqual(shares["B"], Decimal("33.33"))
        self.assertEqual(sum(shares.values()), Decimal("100.00"))

    def test_invalid_amounts(self):
        for bad in ["0", "-5", "abc"]:
            with self.assertRaises(ValueError):
                es.to_money(bad)

    def test_empty_group_rejected(self):
        with self.assertRaises(ValueError):
            es.split_shares(Decimal("10"), [])


class SettleTests(unittest.TestCase):
    def setUp(self):
        self.expenses = [
            {"description": "Hotel", "amount": "3000", "payer": "Asha", "between": ["Asha", "Ravi", "Meera"]},
            {"description": "Dinner", "amount": "900", "payer": "Ravi", "between": ["Asha", "Ravi", "Meera"]},
            {"description": "Cab", "amount": "300", "payer": "Meera", "between": ["Ravi", "Meera"]},
        ]

    def test_balances_sum_to_zero(self):
        balances = es.compute_balances(self.expenses)
        self.assertEqual(sum(balances.values()), Decimal(0))
        self.assertEqual(balances["Asha"], Decimal("1700.00"))

    def test_settlement_clears_all_balances(self):
        balances = es.compute_balances(self.expenses)
        payments = es.settle(balances)
        for debtor, creditor, amount in payments:
            balances[debtor] += amount
            balances[creditor] -= amount
        self.assertTrue(all(b == 0 for b in balances.values()))
        self.assertLessEqual(len(payments), len(balances) - 1)

    def test_nothing_to_settle(self):
        self.assertEqual(es.settle({"A": Decimal(0)}), [])


class CliTests(unittest.TestCase):
    def test_add_list_settle_remove_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = str(Path(tmp) / "trip.json")
            self.assertEqual(es.main(["-f", f, "add", "Lunch", "60", "-p", "A", "-b", "A,B,C"]), 0)
            self.assertEqual(len(es.load(Path(f))), 1)
            self.assertEqual(es.main(["-f", f, "settle"]), 0)
            self.assertEqual(es.main(["-f", f, "remove", "1"]), 0)
            self.assertEqual(es.load(Path(f)), [])

    def test_bad_amount_returns_error_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = str(Path(tmp) / "trip.json")
            self.assertEqual(es.main(["-f", f, "add", "Bad", "-1", "-p", "A", "-b", "A"]), 2)


if __name__ == "__main__":
    unittest.main()
