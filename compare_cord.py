"""Report paired CORD total-value accuracy on identical input and ground truth."""
import json
import sys
from pathlib import Path

before, after = [json.loads(Path(p).read_text()) for p in sys.argv[1:]]
if (before["data"] != after["data"] or before["documents"] != after["documents"]
        or [(x["id"], x["expected"]) for x in before["cases"]]
        != [(x["id"], x["expected"]) for x in after["cases"]]):
    raise SystemExit("comparison must use the same receipts and ground truth")

print(f"CORD v2 total-value accuracy ({after['documents']} receipts)")
print()
print("| Text source / extractor | Before | After |")
print("|---|---:|---:|")
for name, old in before["totals"].items():
    a = old["fields"]["total_cents"]
    b = after["totals"][name]["fields"]["total_cents"]
    if not a["applicable"] or a["applicable"] != b["applicable"]:
        raise SystemExit(f"invalid or changed denominator: {name}")
    print(f"| {name} | {a['correct']}/{a['applicable']} | {b['correct']}/{b['applicable']} |")
