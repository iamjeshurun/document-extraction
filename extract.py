"""Verify settlement invoice fields recognized by OCR."""
import argparse
import json
import re
import subprocess
from pathlib import Path

PATTERNS = {
    "reference": r"^[ \t]*(?:invoice|reference)[ \t]*[:#]?[ \t]+([A-Z][A-Z0-9-]{2,})[ \t]*$",
    "subtotal_cents": r"^[ \t]*subtotal[ \t]*:?[ \t]+\$?([0-9]+\.[0-9]{2})[ \t]*$",
    "tax_cents": r"^[ \t]*tax[ \t]*:?[ \t]+\$?([0-9]+\.[0-9]{2})[ \t]*$",
    "total_cents": r"^[ \t]*total[ \t]*:?[ \t]+\$?([0-9]+\.[0-9]{2})[ \t]*$",
}


def verify(text):
    fields = {}
    errors = []
    for field, pattern in PATTERNS.items():
        matches = [re.fullmatch(pattern, line, re.IGNORECASE | re.ASCII) for line in text.splitlines()]
        values = [match.group(1) for match in matches if match]
        if len(values) != 1:
            errors.append(f"{field}: expected one value, found {len(values)}")
            continue
        raw = values[0]
        fields[field] = int(raw.replace(".", "")) if field.endswith("_cents") else raw.upper()

    required = {"subtotal_cents", "tax_cents", "total_cents"}
    if required <= fields.keys() and fields["subtotal_cents"] + fields["tax_cents"] != fields["total_cents"]:
        errors.append("subtotal and tax do not add to total")
    return {"status": "review" if errors else "accepted", "fields": fields, "errors": errors}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("document", type=Path)
    args = parser.parse_args()
    if args.document.suffix.lower() == ".txt":
        text = args.document.read_text(encoding="utf-8")
    else:
        ocr = subprocess.run(
            ["tesseract", str(args.document.resolve()), "stdout", "-l", "eng", "--psm", "6"],
            capture_output=True, text=True, timeout=30, check=False,
        )
        if ocr.returncode:
            parser.exit(1, "OCR failed: " + ocr.stderr)
        text = ocr.stdout
    result = verify(text)
    print(json.dumps(result, sort_keys=True))
    return 0 if result["status"] == "accepted" else 2


if __name__ == "__main__":
    raise SystemExit(main())
