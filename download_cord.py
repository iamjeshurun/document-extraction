"""Download the CORD v2 test split (real Indonesian receipts, CC BY 4.0) for evaluation.

Source: https://huggingface.co/datasets/naver-clova-ix/cord-v2 (Park et al., 2019, CC BY 4.0).
The file is pinned to one dataset revision and checked against its published SHA-256.
Only the 100-receipt test split is fetched. Nothing from CORD is used for training.

Needs `pyarrow` to unpack the parquet file: `python3 -m pip install pyarrow`.
Output: data/cord-v2/test/<id>.png, <id>.json (CORD ground truth) and MANIFEST.json.
"""
import argparse
import hashlib
import json
import shutil
import urllib.request
from pathlib import Path

REPO = "naver-clova-ix/cord-v2"
REVISION = "7f0115a4b758a71d6473b8d085751692da2fef98"
FILE = "data/test-00000-of-00001-9c204eb3f4e11791.parquet"
SHA256 = "51c65f1788faff392abe2a0b55b023eb23e9be551c509138eaa3a832514224e7"
URL = f"https://huggingface.co/datasets/{REPO}/resolve/{REVISION}/{FILE}"
LICENSE = "CC BY 4.0"
ATTRIBUTION = ("CORD: A Consolidated Receipt Dataset for Post-OCR Parsing. Park, Shin, Lee, Lee, Surh, Seo "
               "and Lee. Document Intelligence Workshop at NeurIPS 2019. https://github.com/clovaai/cord")


def fetch(target):
    digest = hashlib.sha256()
    partial = target.with_suffix(".part")
    with urllib.request.urlopen(URL, timeout=60) as response, partial.open("wb") as out:
        while chunk := response.read(1 << 20):
            digest.update(chunk)
            out.write(chunk)
    if digest.hexdigest() != SHA256:
        partial.unlink()
        raise SystemExit(f"checksum mismatch for {URL}")
    partial.rename(target)


def unpack(parquet, out_dir):
    import pyarrow.parquet as pq

    table = pq.read_table(parquet)
    ids = []
    for row in table.to_pylist():
        truth = json.loads(row["ground_truth"])
        if truth["meta"]["split"] != "test":
            raise SystemExit("expected only the CORD test split")
        doc_id = f"cord-test-{truth['meta']['image_id']:03d}"
        suffix = Path(row["image"].get("path") or "x.png").suffix or ".png"
        (out_dir / f"{doc_id}{suffix}").write_bytes(row["image"]["bytes"])
        (out_dir / f"{doc_id}.json").write_text(json.dumps(truth, ensure_ascii=False))
        ids.append(doc_id)
    return ids


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=Path("data/cord-v2/test"))
    args = parser.parse_args()
    if (args.out / "MANIFEST.json").exists():
        print(f"{args.out} already present")
        return
    args.out.mkdir(parents=True, exist_ok=True)
    parquet = args.out.parent / "test.parquet"
    if not parquet.exists():
        fetch(parquet)
    staging = args.out.with_name(args.out.name + ".staging")
    shutil.rmtree(staging, ignore_errors=True)
    staging.mkdir()
    ids = unpack(parquet, staging)
    manifest = {"dataset": REPO, "revision": REVISION, "file": FILE, "sha256": SHA256, "split": "test",
                "license": LICENSE, "attribution": ATTRIBUTION, "documents": sorted(ids)}
    (staging / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n")
    shutil.rmtree(args.out)
    staging.rename(args.out)
    print(f"wrote {len(ids)} receipts to {args.out}")


if __name__ == "__main__":
    main()
