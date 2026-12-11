# Verified document extraction

The baseline accepts a text file or invoice image and emits verified JSON fields. Run `python3 extract.py input.png` with English Tesseract installed. Exit 0 means accepted, 2 means review and 1 means OCR failed. A balanced total is a consistency check. It cannot establish that every OCR value is correct.

```sh
docker build -t codex-document-extraction-functional .
docker run --rm -v "$PWD:/work" codex-document-extraction-functional make m2
```

## Real-document evaluation (CORD v2)

`make cord-data` downloads the 100-receipt test split of [CORD v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2) (real Indonesian receipts) from a pinned revision, checks its SHA-256 and unpacks it into `data/` (git-ignored; needs `python3 -m pip install pyarrow`). `make cord` then scores the frozen rules and the M3 trained extractor per field and writes `reports/cord.json` and `reports/cord.md`. The standard functional CI job runs `make m3-real` on synthetic receipts. The separate paired CORD workflow compares total accuracy against the pinned PR #6 code on the same receipts and OCR output. See [STATUS.md](STATUS.md) for the measured comparison.

Dataset choice: CORD is CC BY 4.0 and labels subtotal, tax and total. FUNSD was not used because its terms limit it to non-commercial research and education and it has no invoice-total labels. SROIE was not used because it publishes no license.

CORD is © its authors and used under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): Park et al., "CORD: A Consolidated Receipt Dataset for Post-OCR Parsing", Document Intelligence Workshop at NeurIPS 2019, https://github.com/clovaai/cord. No CORD files are redistributed in this repository; `reports/cord.json` contains only per-receipt scores and the annotated amounts used for scoring.
