"""Functional test of the CORD evaluation on two synthetic receipts in CORD's annotation format.

CI never downloads CORD; this checks the loader, both text sources, scoring and the
label diagnostic end to end, including Tesseract on rendered images.
"""
import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from cord_eval import run

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
RECEIPTS = {
    "cord-test-900": [("sub_total.subtotal_price", "Subtotal", "10.00"),
                      ("sub_total.tax_price", "Tax", "1.00"),
                      ("total.total_price", "Total", "11.00")],
    "cord-test-901": [("sub_total.subtotal_price", "SUBTOTAL", "45,500"),
                      ("sub_total.tax_price", "PB1 (10%)", "4,550"),
                      ("total.total_price", "TOTAL", "50,050")],
}


def write_receipt(directory, doc_id, rows):
    image = Image.new("L", (900, 80 + 70 * len(rows)), 255)
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(FONT, 36)
    lines, parse = [], {}
    for index, (category, key, value) in enumerate(rows):
        y = 30 + index * 70
        draw.text((40, y), key, 0, font)
        draw.text((560, y), value, 0, font)
        words = [{"text": key, "is_key": 1, "row_id": index, "quad": {"x1": 40, "y1": y}},
                 {"text": value, "is_key": 0, "row_id": index, "quad": {"x1": 560, "y1": y}}]
        lines.append({"category": category, "group_id": index, "words": words})
        group, field = category.split(".")
        parse.setdefault(group, {})[field] = value
    image.save(directory / f"{doc_id}.png")
    truth = {"gt_parse": parse, "valid_line": lines, "meta": {"split": "test"}}
    (directory / f"{doc_id}.json").write_text(json.dumps(truth))


class CordEvaluationTest(unittest.TestCase):
    def test_scores_both_text_sources_and_never_accepts_without_reference(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            for doc_id, rows in RECEIPTS.items():
                write_receipt(directory, doc_id, rows)
            (directory / "MANIFEST.json").write_text(json.dumps({
                "dataset": "fixture", "revision": "none", "split": "test", "license": "n/a",
                "attribution": "synthetic", "documents": sorted(RECEIPTS)}))
            report = run(directory)

        self.assertEqual(report["documents"], 2)
        for name, total in report["totals"].items():
            with self.subTest(name=name):
                self.assertEqual(total["accepted"], 0)
                self.assertEqual(total["incorrectly_accepted"], 0)
                for field, stats in total["fields"].items():
                    self.assertEqual(stats["applicable"], 2, field)
        for method in ("rules", "trained"):
            fields = report["totals"][f"gt_words/{method}"]["fields"]
            self.assertEqual({f: s["correct"] for f, s in fields.items()},
                             {"subtotal_cents": 1, "tax_cents": 1, "total_cents": 1})
        labels = report["label_classification"]
        self.assertEqual(labels["rules"]["tax_cents"]["correct"], 1)
        self.assertEqual(labels["trained"]["total_cents"]["correct"], 2)


if __name__ == "__main__":
    unittest.main()
