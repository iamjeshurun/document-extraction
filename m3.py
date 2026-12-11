"""M3: train a field-label classifier and compare it with the frozen OCR rules."""
import argparse
import json
import re
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont
import torch
from torch import nn

from amounts import AMOUNT_TOKEN, parse_amount_cents
from extract import verify, read_document

FIELDS = ("reference", "subtotal_cents", "tax_cents", "total_cents")
TRAIN = {
    "reference": ("Invoice number", "Reference number", "Invoice reference"),
    "subtotal_cents": ("Subtotal", "Net subtotal", "Subtotal amount"),
    "tax_cents": ("Tax", "Sales tax", "Tax amount"),
    "total_cents": ("Total", "Grand total", "Amount due"),
}
TRAIN_SOURCE = "synthetic-training-labels-v1"
CONFIDENCE = 0.65
HOLDOUT = Path(__file__).with_name("m3_holdout.json")
REFERENCE = r"[A-Za-z][A-Za-z0-9-]{2,}"
LINE = re.compile(rf"^[ \t]*([A-Za-z][A-Za-z ]*?)(?:[ \t]*[:#][ \t]*|[ \t]+)({AMOUNT_TOKEN}|{REFERENCE})[ \t]*$", re.IGNORECASE)


def grams(label):
    text = "^" + " ".join(label.lower().split()) + "$"
    return {text[i:i+n] for n in (2, 3, 4) for i in range(len(text)-n+1)}


def train():
    torch.manual_seed(17)
    samples = [(label, i) for i, field in enumerate(FIELDS) for label in TRAIN[field]]
    vocabulary = sorted(set().union(*(grams(label) for label, _ in samples)))
    positions = {gram: i for i, gram in enumerate(vocabulary)}

    def encode(labels):
        result = torch.zeros((len(labels), len(positions)))
        for row, label in enumerate(labels):
            for gram in grams(label) & positions.keys():
                result[row, positions[gram]] = 1
        return result

    model = nn.Linear(len(positions), len(FIELDS))
    features = encode([label for label, _ in samples])
    truth = torch.tensor([i for _, i in samples])
    optimizer = torch.optim.Adam(model.parameters(), lr=0.08)
    for _ in range(60):
        optimizer.zero_grad()
        loss = nn.functional.cross_entropy(model(features), truth)
        loss.backward()
        optimizer.step()

    def predict(labels):
        with torch.inference_mode():
            confidence, indices = model(encode(labels)).softmax(dim=1).max(dim=1)
            return [(FIELDS[index], prob) for index, prob in zip(indices.tolist(), confidence.tolist())]

    return predict


def extract_fields(text, predict):
    matches = [m.groups() for line in text.splitlines() if (m := LINE.fullmatch(line))]
    if not matches:
        return {"fields": {}, "status": "review"}
    candidates = defaultdict(list)
    for (label, raw), (field, confidence) in zip(matches, predict([label for label, _ in matches])):
        if confidence < CONFIDENCE:
            continue
        if field == "reference":
            if re.fullmatch(REFERENCE, raw):
                candidates[field].append(raw.upper())
        elif (cents := parse_amount_cents(raw)) is not None:
            candidates[field].append(cents)
    values = {field: items[0] for field, items in candidates.items() if len(items) == 1}
    accepted = set(values) == set(FIELDS) and values["subtotal_cents"] + values["tax_cents"] == values["total_cents"]
    return {"fields": values, "status": "accepted" if accepted else "review"}


def score(result, case):
    expected = case["expected"]
    return {
        "correct_fields": sum(result["fields"].get(field) == expected[field] for field in FIELDS),
        "exact_and_correct_route": result["fields"] == expected and result["status"] == case["status"],
        "incorrectly_accepted": result["status"] == "accepted" and (
            result["fields"] != expected or case["status"] != "accepted"),
    }


def run(manifest=HOLDOUT):
    cases = json.loads(manifest.read_text())
    layouts = {c["source_layout"] for c in cases}
    if len(layouts) < 2 or TRAIN_SOURCE in layouts or len({c["id"] for c in cases}) != len(cases):
        raise ValueError("expected unique cases from at least two held-out sources")
    predict = train()
    details = []
    with TemporaryDirectory() as temp:
        for case in cases:
            image = Image.new("L", (1100, 520), 255)
            draw = ImageDraw.Draw(image)
            font = ImageFont.truetype(case["font"], 34)
            for x, y, text in case["lines"]:
                draw.text((x, y), text, 0, font)
            path = Path(temp) / "fixture.png"
            image.save(path)
            text = read_document(path)
            details.append({"id": case["id"], "layout": case["source_layout"],
                            "rules": score(verify(text), case),
                            "trained": score(extract_fields(text, predict), case)})
    return {"data": "synthetic held-out layouts", "documents": len(cases),
            "fields": len(cases) * len(FIELDS), "cases": details,
            "totals": {name: {metric: sum(row[name][metric] for row in details) for metric in details[0][name]}
                       for name in ("rules", "trained")}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("reports/m3.json"))
    args = parser.parse_args()
    report = json.dumps(run(), indent=2, sort_keys=True) + "\n"
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(report)
    print(report, end="")
