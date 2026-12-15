import unittest

from invoice.calc import subtotal, total


class CalcTest(unittest.TestCase):
    def test_subtotal_adds_each_line(self):
        self.assertEqual(subtotal([(2, 5.0), (1, 3.0)]), 13.0)

    def test_total_adds_tax_and_rounds_to_cents(self):
        self.assertEqual(total([(1, 10.07)]), 11.08)


if __name__ == "__main__":
    unittest.main()
