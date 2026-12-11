import unittest

from m3 import run


class M3FunctionalTest(unittest.TestCase):
    def test_compares_same_held_out_images_and_preserves_review(self):
        report = run()
        self.assertEqual(report["documents"], 4)
        self.assertEqual(report["fields"], 16)
        for method in ("rules", "trained"):
            self.assertEqual(report["totals"][method]["incorrectly_accepted"], 0)
        self.assertGreaterEqual(report["totals"]["trained"]["exact_and_correct_route"], 1)
