import unittest
from extract import verify


class RulesTest(unittest.TestCase):
    sample = "Invoice: A-301\nSubtotal: $120.00\nTax: $9.00\nTotal: $129.00\n"

    def test_extract_known_layout(self):
        self.assertEqual(verify(self.sample), {
            "status": "accepted",
            "fields": {"reference": "A-301", "subtotal_cents": 12000, "tax_cents": 900, "total_cents": 12900},
            "errors": [],
        })

    def test_wrong_total_goes_to_review(self):
        self.assertEqual(verify(self.sample.replace("129.00", "128.00"))["status"], "review")

    def test_missing_or_repeated_field_goes_to_review(self):
        self.assertEqual(verify(self.sample.replace("Tax: $9.00", ""))["status"], "review")
        self.assertEqual(verify(self.sample + "Total: $129.00\n")["status"], "review")
