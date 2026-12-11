import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"


class OcrBaselineTest(unittest.TestCase):
    def run_layout(self, lines, x, spacing):
        with tempfile.TemporaryDirectory() as temp:
            image = Image.new("L", (1000, 440), 255)
            draw = ImageDraw.Draw(image)
            font = ImageFont.truetype(FONT, 38)
            for index, line in enumerate(lines):
                draw.text((x, 35 + index * spacing), line, fill=0, font=font)
            path = Path(temp) / "invoice.png"
            image.save(path)
            result = subprocess.run([sys.executable, "extract.py", str(path)], capture_output=True, text=True)
            self.assertIn(result.returncode, (0, 2), result.stderr)
            return result.returncode, json.loads(result.stdout)

    def test_two_synthetic_development_layouts(self):
        layouts = [
            (["Invoice: A-301", "Subtotal: $120.00", "Tax: $9.00", "Total: $129.00"], 45, 65,
             {"reference": "A-301", "subtotal_cents": 12000, "tax_cents": 900, "total_cents": 12900}),
            (["Reference: B-812", "Total: $86.35", "Tax: $6.35", "Subtotal: $80.00"], 160, 78,
             {"reference": "B-812", "subtotal_cents": 8000, "tax_cents": 635, "total_cents": 8635}),
        ]
        for lines, x, spacing, expected in layouts:
            with self.subTest(reference=expected["reference"]):
                code, result = self.run_layout(lines, x, spacing)
                self.assertEqual(code, 0)
                self.assertEqual(result["fields"], expected)

    def test_unbalanced_image_routes_to_review(self):
        code, result = self.run_layout(["Invoice: C-500", "Subtotal: $10.00", "Tax: $1.00", "Total: $12.00"], 45, 65)
        self.assertEqual(code, 2)
        self.assertEqual(result["errors"], ["subtotal and tax do not add to total"])
