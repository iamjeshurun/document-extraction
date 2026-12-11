"""OCR for compressed or skewed receipts, with a separate amount recognition pass."""
import csv
import io
import re
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageOps

from amounts import parse_amount_cents

MONEY_ROW = re.compile(
    r"^(?P<label>(?:grand\s+)?total|sub\s*total|tax|vat)\s*:?\s+(?P<amount>.+)$", re.I
)
AMOUNT_GLYPHS = "0123456789.,"
ANGLES = (-8, -6, -4, -2, 0, 2, 4, 6, 8)


def projection_score(image):
    """Horizontal text produces separated bands of ink."""
    width, height = image.size
    ink = image.tobytes()
    rows = [width - ink[start:start + width].count(255) for start in range(0, height * width, width)]
    return sum((a - b) ** 2 for a, b in zip(rows, rows[1:]))


def preprocess(image):
    gray = ImageOps.autocontrast(ImageOps.exif_transpose(image).convert("L"))
    width, height = gray.size
    scale = min(max(1, 1000 / width), 3, 2400 / max(gray.size))
    if scale != 1:
        gray = gray.resize((max(1, round(width * scale)), max(1, round(height * scale))),
                           Image.Resampling.LANCZOS)
    histogram = gray.histogram()
    pixels = gray.width * gray.height
    dark = 0
    for cutoff, frequency in enumerate(histogram):
        dark += frequency
        if dark >= pixels * 0.2:
            break
    threshold = max(105, min(185, cutoff + 30))
    binary = gray.point(lambda value: 0 if value < threshold else 255)
    probe = binary.copy()
    probe.thumbnail((360, 540), Image.Resampling.NEAREST)
    scores = {angle: projection_score(probe.rotate(angle, expand=True, fillcolor=255))
              for angle in ANGLES}
    angle = max(ANGLES, key=lambda value: (scores[value], -abs(value)))
    if angle and scores[angle] > 1.12 * scores[0]:
        binary = binary.rotate(angle, expand=True, fillcolor=255)
    return ImageOps.expand(binary, border=16, fill=255)


def recognize(path, psm, *options):
    return subprocess.run(
        ["tesseract", str(path), "stdout", "-l", "eng", "--psm", str(psm), *options],
        capture_output=True, text=True, timeout=30, check=True,
    ).stdout


def word_rows(tsv):
    """Join words across OCR blocks when their vertical centers are on the same line."""
    words = []
    for word in csv.DictReader(io.StringIO(tsv), delimiter="\t"):
        token = (word.get("text") or "").strip()
        if word["level"] == "5" and token:
            x, y, width, height = (int(word[k]) for k in ("left", "top", "width", "height"))
            words.append((x, y, width, height, token))
    rows = []
    for word in sorted(words, key=lambda w: (w[1] + w[3] / 2, w[0])):
        x, y, width, height, token = word
        center = y + height / 2
        if rows and abs(center - rows[-1][0]) <= 0.45 * min(height, rows[-1][1]):
            rows[-1][2].append(word)
        else:
            rows.append((center, height, [word]))
    return [sorted(words) for _, _, words in rows]


def repair_amount(words, image, crop_path):
    line = " ".join(word[4] for word in words)
    match = MONEY_ROW.fullmatch(line)
    if not match:
        return line
    amount = match["amount"]
    if parse_amount_cents(amount) is not None or not re.search(r"\d", amount):
        return line
    first = len(line[:match.start("amount")].split())
    tail = words[first:]
    if not tail:
        return line
    left = min(x for x, _, _, _, _ in tail)
    top = min(y for _, y, _, _, _ in tail)
    right = max(x + width for x, _, width, _, _ in tail)
    bottom = max(y + height for _, y, _, height, _ in tail)
    crop = image.crop((left, top, right, bottom))
    ImageOps.expand(crop, border=10, fill=255).save(crop_path)
    value = recognize(crop_path, 7, "-c", f"tessedit_char_whitelist={AMOUNT_GLYPHS}").strip()
    if parse_amount_cents(value) is not None:
        return f"{match['label']} {value}"
    return line


def valid_money_rows(text):
    return {match["label"].lower().replace(" ", "") for line in text.splitlines()
            if (match := MONEY_ROW.fullmatch(line.strip()))
            and parse_amount_cents(match["amount"]) is not None}


def read_receipt(path, baseline):
    with Image.open(path) as source:
        prepared = preprocess(source)
    with tempfile.TemporaryDirectory() as directory:
        page = Path(directory) / "receipt.png"
        crop = Path(directory) / "amount.png"
        prepared.save(page)
        rows = word_rows(recognize(page, 4, "tsv"))
        candidate = "\n".join(repair_amount(row, prepared, crop) for row in rows)
    candidate_fields = valid_money_rows(candidate)
    baseline_fields = valid_money_rows(baseline)
    if candidate_fields > baseline_fields:
        return candidate
    return baseline
