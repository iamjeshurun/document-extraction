"""Verify settlement invoice fields recognized by OCR."""
import argparse
import json
import re
import subprocess
from pathlib import Path

from amounts import AMOUNT_TOKEN, parse_amount_cents

PATTERNS = {
    "reference": r"^[ \t]*(?:invoice|reference)[ \t]*[:#]?[ \t]+([A-Z][A-Z0-9-]{2,})[ \t]*$",
    "subtotal_cents": rf"^[ \t]*subtotal(?:[ \t]*:[ \t]*|[ \t]+)({AMOUNT_TOKEN})[ \t]*$",
    "tax_cents": rf"^[ \t]*tax(?:[ \t]*:[ \t]*|[ \t]+)({AMOUNT_TOKEN})[ \t]*$",
    "total_cents": rf"^[ \t]*total(?:[ \t]*:[ \t]*|[ \t]+)({AMOUNT_TOKEN})[ \t]*$",
}


def verify(text):
    fields = {}
    errors = []
    for field, pattern in PATTERNS.items():
        matches = [re.fullmatch(pattern, line, re.IGNORECASE | re.ASCII) for line in text.splitlines()]
        values = [match.group(1) for match in matches if match]
        if field.endswith("_cents"):
            values = [cents for value in values if (cents := parse_amount_cents(value)) is not None]
        else:
            values = [value.upper() for value in values]
        if len(values) != 1:
            errors.append(f"{field}: expected one value, found {len(values)}")
            continue
        fields[field] = values[0]

    required = {"subtotal_cents", "tax_cents", "total_cents"}
    if required <= fields.keys() and fields["subtotal_cents"] + fields["tax_cents"] != fields["total_cents"]:
        errors.append("subtotal and tax do not add to total")
    return {"status": "review" if errors else "accepted", "fields": fields, "errors": errors}


def read_document(path, *, receipt_ocr=False):
    if path.suffix.lower() == ".txt":
        return path.read_text(encoding="utf-8")
    ocr = subprocess.run(
        ["tesseract", str(path.resolve()), "stdout", "-l", "eng", "--psm", "6"],
        capture_output=True, text=True, timeout=30, check=False,
    )
    if ocr.returncode:
        raise RuntimeError("OCR failed: " + ocr.stderr)
    if receipt_ocr:
        from receipt_ocr import read_receipt

        try:
            return read_receipt(path, ocr.stdout)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
            raise RuntimeError("receipt OCR failed") from error
    return ocr.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("document", type=Path)
    parser.add_argument("--receipt-ocr", action="store_true")
    args = parser.parse_args()
    try:
        result = verify(read_document(args.document, receipt_ocr=args.receipt_ocr))
    except RuntimeError as error:
        parser.exit(1, str(error))
    print(json.dumps(result, sort_keys=True))
    return 0 if result["status"] == "accepted" else 2


if __name__ == "__main__":
    raise SystemExit(main())
