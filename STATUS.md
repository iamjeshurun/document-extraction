# Milestone verification

- `make m1` — 3 functional tests passed.

Held-out-layout evaluation needs independent layouts.

- `docker run --rm -v "$PWD:/work" codex-document-extraction-functional make m2` — 3 rules tests and 2 OCR tests passed. Tesseract extracted all expected fields from two synthetic development layouts and sent an inconsistent-total image to review.
- Held-out-layout evaluation needs independent layouts. The development variants exercise the same field vocabulary and were authored for this baseline. Trained extraction is deferred.

## Functional CI

GitHub Actions runs `make m2` in the repository's Docker test image for pull requests and pushes to main. Local verification in this session passed using `docker build --tag codex-document-extraction-functional .` followed by `docker run --rm --volume "$PWD:/work" codex-document-extraction-functional make m2`. Three rules tests and two OCR tests passed.

## M3 functional comparison

`make m3` compares two field extraction paths on the same Tesseract output and writes `reports/m3.json`. Training uses label strings only. The committed held-out fixture has two synthetic layouts with different typefaces, ordering and positioning, reserved from training. This exercises layout separation and scoring. Evaluation on independently sourced forms remains outstanding.

[PR #5 functional CI](https://github.com/iamjeshurun/document-extraction/actions/runs/48722876168) passed `make m3`. On four synthetic holdout documents, the trained extractor got 16/16 fields and all four routes correct. Frozen rules got 0/16 fields. Independently sourced layouts remain an evaluation gap.

## Real-document evaluation (PR #6 baseline)

`make cord` scores both extractors on the CORD v2 test split: 100 real receipts, CC BY 4.0, pinned revision `7f0115a`. CORD is never used for training, so every receipt is a held-out layout. CORD has no invoice reference, so the reference field is not scored and neither extractor can accept a receipt.

| text source / method | subtotal | tax | total | wrongly accepted |
|---|---|---|---|---|
| Tesseract / rules | 0/64 | 0/40 | 0/95 | 0 |
| Tesseract / trained | 0/64 | 0/40 | 0/95 | 0 |
| annotated words / rules | 1/64 | 0/40 | 1/95 | 0 |
| annotated words / trained | 1/64 | 0/40 | 0/95 | 0 |

Both extractors fail end to end, even on perfect text, because both only read amounts written as `123.45`. Only 7 of the 201 annotated CORD amounts end in two decimals; the rest look like `45,500`, `60.000` or `11000`. Tesseract also garbles many photographed receipts.

Label recognition on CORD's printed key text, where the trained classifier does generalize better than the rules:

| method | subtotal | tax | total |
|---|---|---|---|
| rules | 33/61 | 6/45 | 71/95 |
| trained | 43/61 | 13/45 | 92/95 |

The trained classifier also mislabels more: 17 subtotal keys go to the wrong field, against 2 for the rules. Tax keys such as `PB1 (10%)` and `Pajak` are mostly missed by both. Nothing was wrongly accepted, so review routing stayed safe on real data.

## Locale-aware amount parsing

Paired [cloud CORD evaluation](https://github.com/iamjeshurun/document-extraction/actions/runs/48802472225) used all 100 pinned test receipts, the same ground truth and Tesseract cache, and the PR #6 revision `15c56ad` as the before case. Ninety-five receipts had a scorable total.

| Text source / extractor | Total before | Total after |
| --- | ---: | ---: |
| Tesseract / rules | 0/95 | 9/95 |
| Tesseract / trained | 0/95 | 14/95 |
| Annotated words / rules | 1/95 | 58/95 |
| Annotated words / trained | 0/95 | 52/95 |

The functional workflow passed `make m3-real`, including locale parser tests and synthetic CORD scoring. Normalized amounts use integer hundredths. The paired evaluation does not change label recognition or the annotated ground truth. CORD lacks a required reference field, so these are total-field accuracy results.
