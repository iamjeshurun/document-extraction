import unittest

from amounts import parse_amount_cents
from extract import verify
from m3 import extract_fields, train


class AmountTest(unittest.TestCase):
    def test_grouping_decimal_and_currency_formats(self):
        for text, expected in (
            ("45,500", 4550000), ("60.000", 6000000), ("Rp 60.000", 6000000),
            ("$1,234.56", 123456), ("1.234,56 €", 123456),
            ("EUR 1\u202f234,56", 123456), ("CHF", None), ("1’234.50", 123450),
            ("45,50", 4550), ("50,5", 5050), ("1200", 120000), ("0,00", 0),
        ):
            with self.subTest(text=text):
                self.assertEqual(parse_amount_cents(text), expected)

    def test_rejects_inconsistent_groups_and_ambiguous_junk(self):
        for text in ("1,23,4", "12.34.567", "45,500,25", "$5 EUR", "-12,00",
                     "12x00", "1,234 567", "12.34,56", "1.2345", "1e5"):
            with self.subTest(text=text):
                self.assertIsNone(parse_amount_cents(text))

    def test_extractors_keep_integer_hundredths_and_validate_arithmetic(self):
        text = "Reference number: A-123\nSubtotal: Rp 45.500\nTax: 4,550\nTotal: 50.050"
        predict = train()
        expected = {"reference": "A-123", "subtotal_cents": 4550000,
                    "tax_cents": 455000, "total_cents": 5005000}
        self.assertEqual(verify(text.replace("Reference number", "Reference"))["fields"], expected)
        for raw in (text, text.replace("Reference number", "Reference")):
            self.assertEqual(extract_fields(raw, predict)["fields"]["total_cents"], 5005000)
        self.assertEqual(extract_fields(text, predict)["status"], "accepted")
        self.assertEqual(extract_fields(text.replace("50.050", "50.051"), predict)["status"], "review")
