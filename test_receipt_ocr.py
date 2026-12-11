import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageDraw

from receipt_ocr import preprocess, repair_amount, word_rows


class ReceiptOcrTests(unittest.TestCase):
    def test_preprocess_upscales_and_binarizes_faded_input(self):
        page = Image.new("L", (150, 100), 238)
        draw = ImageDraw.Draw(page)
        draw.text((10, 25), "Total        45,500", fill=145)
        draw.text((10, 50), "Tax             500", fill=145)
        prepared = preprocess(page.rotate(4, fillcolor=238))
        self.assertGreater(prepared.width, page.width)
        self.assertEqual(set(prepared.getdata()), {0, 255})

    def test_tsv_joins_label_and_amount_across_blocks_on_same_row(self):
        tsv = ("level\tleft\ttop\twidth\theight\ttext\n"
               "5\t220\t21\t36\t13\t45,500\n"
               "5\t15\t20\t28\t12\tTotal\n"
               "5\t15\t60\t20\t12\tTax\n")
        self.assertEqual([[word[4] for word in row] for row in word_rows(tsv)],
                         [["Total", "45,500"], ["Tax"]])

    def test_whitelist_is_used_only_on_a_malformed_amount_crop(self):
        page = Image.new("L", (250, 80), 255)
        with tempfile.TemporaryDirectory() as directory:
            crop = Path(directory) / "amount.png"
            with patch("receipt_ocr.recognize", return_value="45,500\n") as recognize:
                words = [(10, 10, 45, 20, "Total"), (125, 10, 60, 20, "45,5OO")]
                self.assertEqual(repair_amount(words, page, crop), "Total 45,500")
                recognize.assert_called_once_with(crop, 7, "-c", "tessedit_char_whitelist=0123456789.,")
                with Image.open(crop) as image:
                    self.assertEqual(image.size, (80, 40))
                self.assertEqual(repair_amount([(10, 10, 45, 20, "Total"),
                                               (125, 10, 60, 20, "45,500")], page, crop), "Total 45,500")
                recognize.assert_called_once()
