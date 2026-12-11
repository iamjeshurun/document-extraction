"""Evaluate the frozen rules and the M3 trained extractor on real receipts from CORD v2.

Every CORD receipt is a held-out layout: the trained extractor is fit only on the synthetic
label strings in m3.TRAIN and never sees CORD. Run `python3 download_cord.py` first.

Two text sources are scored for each receipt:
  tesseract  the frozen OCR path (extract.read_document) on the real image
  gt_words   CORD's human-annotated words laid out line by line, which isolates extraction from OCR
CORD has no invoice reference, so only subtotal, tax and total are scored, and only where the
receipt's annotation has a single numeric value for the field.
"""
import argparse
import json
import re
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

from extract import PATTERNS, read_document, verify
from m3 import CONFIDENCE, FIELDS, extract_fields, train

DATA = Path("data/cord-v2/test")
SCORED = ("subtotal_cents", "tax_cents", "total_cents")
CORD_FIELDS = {
    "subtotal_cents": ("sub_total", "subtotal_price", "sub_total.subtotal_price"),
    "tax_cents": ("sub_total", "tax_price", "sub_total.tax_price"),
    "total_cents": ("total", "total_price", "total.total_price"),
}
METHODS = ("rules", "trained")
SOURCES = ("tesseract", "gt_words")


def parse_amount(text):
    """Read a CORD amount such as '45,500', 'Rp 60.000' or '99999.99' as a Decimal in currency units."""
    value = re.sub(r"^\s*Rp\.?\s*", "", text, flags=re.IGNORECASE).strip()
    if re.fullmatch(r"\d+", value) or re.fullmatch(r"\d{1,3}(?:([.,])\d{3})(?:\1\d{3})*", value):
        return Decimal(re.sub(r"\D", "", value))
    if re.fullmatch(r"(?:\d{1,3}(?:,\d{3})+|\d+)\.\d{2}", value):
        return Decimal(value.replace(",", ""))
    if re.fullmatch(r"(?:\d{1,3}(?:\.\d{3})+|\d+),\d{2}", value):
        return Decimal(value.replace(".", "").replace(",", "."))
    return None


def expected_fields(truth):
    parse = truth["gt_parse"]
    expected = {}
    for field, (group, key, _) in CORD_FIELDS.items():
        raw = parse.get(group, {}).get(key) if isinstance(parse.get(group), dict) else None
        amount = parse_amount(raw) if isinstance(raw, str) else None
        if amount is not None:
            expected[field] = amount
    return expected


def gt_text(truth):
    rows = defaultdict(list)
    for line in truth["valid_line"]:
        for word in line["words"]:
            rows[word["row_id"]].append(word)
    ordered = sorted(rows.values(), key=lambda words: min(w["quad"]["y1"] for w in words))
    return "\n".join(" ".join(w["text"] for w in sorted(words, key=lambda w: w["quad"]["x1"])) for words in ordered)


def key_labels(truth):
    """The printed key text (e.g. 'Sub Total', 'PB1 (10%)') next to each annotated target value."""
    categories = {category: field for field, (_, _, category) in CORD_FIELDS.items()}
    labels = []
    for line in truth["valid_line"]:
        field = categories.get(line["category"])
        key_words = [w for w in line["words"] if w["is_key"]]
        if field and key_words:
            text = " ".join(w["text"] for w in sorted(key_words, key=lambda w: w["quad"]["x1"]))
            labels.append((field, text.strip().rstrip(":.,").strip()))
    return labels


def rules_label(label):
    hits = [field for field in SCORED if re.fullmatch(PATTERNS[field], f"{label}: 1.00", re.IGNORECASE | re.ASCII)]
    return hits[0] if len(hits) == 1 else None


def score(result, expected):
    fields = {}
    for field in SCORED:
        if field not in expected:
            continue
        got = result["fields"].get(field)
        got = None if got is None else Decimal(got) / 100
        fields[field] = "correct" if got == expected[field] else "missing" if got is None else "wrong"
    accepted = result["status"] == "accepted"
    return {"fields": fields, "accepted": accepted,
            "incorrectly_accepted": accepted and any(v != "correct" for v in fields.values())}


def load(data_dir):
    manifest = json.loads((data_dir / "MANIFEST.json").read_text())
    for doc_id in manifest["documents"]:
        image = next(p for p in data_dir.glob(f"{doc_id}.*") if p.suffix != ".json")
        yield doc_id, image, json.loads((data_dir / f"{doc_id}.json").read_text())


def ocr_text(image, cache_dir, *, receipt_ocr=False):
    if cache_dir is None:
        return read_document(image, receipt_ocr=receipt_ocr)
    cached = cache_dir / ("receipt-v1" if receipt_ocr else ".") / f"{image.stem}.txt"
    if not cached.exists():
        cached.parent.mkdir(parents=True, exist_ok=True)
        cached.write_text(read_document(image, receipt_ocr=receipt_ocr))
    return cached.read_text()


def summarize(details):
    totals = {}
    for source in SOURCES:
        for method in METHODS:
            rows = [d[source][method] for d in details]
            per_field = {}
            for field in SCORED:
                outcomes = [r["fields"][field] for r in rows if field in r["fields"]]
                per_field[field] = {"applicable": len(outcomes),
                                    **{k: outcomes.count(k) for k in ("correct", "wrong", "missing")}}
            totals[f"{source}/{method}"] = {
                "fields": per_field,
                "accepted": sum(r["accepted"] for r in rows),
                "incorrectly_accepted": sum(r["incorrectly_accepted"] for r in rows),
            }
    return totals


def run(data_dir=DATA, limit=None, ocr_cache=None, *, receipt_ocr=False):
    manifest = json.loads((data_dir / "MANIFEST.json").read_text())
    predict = train()
    details, labels = [], {m: defaultdict(lambda: {"labels": 0, "correct": 0, "wrong": 0, "unassigned": 0})
                           for m in METHODS}
    for index, (doc_id, image, truth) in enumerate(load(data_dir)):
        if limit is not None and index >= limit:
            break
        expected = expected_fields(truth)
        row = {"id": doc_id, "expected": {k: str(v) for k, v in expected.items()}}
        for source, text in (("tesseract", ocr_text(image, ocr_cache, receipt_ocr=receipt_ocr)), ("gt_words", gt_text(truth))):
            row[source] = {"rules": score(verify(text), expected),
                           "trained": score(extract_fields(text, predict), expected)}
        details.append(row)

        key_rows = key_labels(truth)
        guesses = {"rules": [rules_label(label) for _, label in key_rows],
                   "trained": [f if p >= CONFIDENCE else None for f, p in predict([l for _, l in key_rows])]
                   if key_rows else []}
        for method in METHODS:
            for (field, _), guess in zip(key_rows, guesses[method]):
                stats = labels[method][field]
                stats["labels"] += 1
                stats["correct" if guess == field else "unassigned" if guess is None else "wrong"] += 1

    return {
        "data": {key: manifest[key] for key in ("dataset", "revision", "split", "license", "attribution")},
        "held_out": "CORD is not used for training; the trained extractor is fit on synthetic label strings only",
        "not_scored": {"reference": "CORD receipts carry no invoice reference annotation"},
        "documents": len(details),
        "totals": summarize(details),
        "label_classification": {m: dict(labels[m]) for m in METHODS},
        "cases": details,
    }


def markdown(report):
    lines = [f"CORD v2 test split, {report['documents']} real receipts, all layouts unseen in training.", "",
             "| text source / method | " + " | ".join(f.replace("_cents", "") for f in SCORED) + " | accepted | wrongly accepted |",
             "|---|" + "---|" * (len(SCORED) + 2)]
    for name, total in report["totals"].items():
        cells = [f"{s['correct']}/{s['applicable']}" for s in (total["fields"][f] for f in SCORED)]
        lines.append(f"| {name} | " + " | ".join(cells) + f" | {total['accepted']} | {total['incorrectly_accepted']} |")
    lines += ["", "Label classification on CORD's printed key text (correct / labels):", ""]
    for method, stats in report["label_classification"].items():
        lines.append(f"- {method}: " + ", ".join(
            f"{f.replace('_cents', '')} {stats[f]['correct']}/{stats[f]['labels']}" for f in SCORED if f in stats))
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--output", type=Path, default=Path("reports/cord.json"))
    parser.add_argument("--ocr-cache", type=Path, default=Path("data/cord-v2/tesseract"))
    parser.add_argument("--limit", type=int)
    parser.add_argument("--receipt-ocr", action="store_true")
    args = parser.parse_args()
    report = run(args.data, args.limit, args.ocr_cache, receipt_ocr=args.receipt_ocr)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    args.output.with_suffix(".md").write_text(markdown(report))
    print(markdown(report), end="")
