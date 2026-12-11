# Milestone verification

- `make m1` — 3 functional tests passed.

Held-out-layout evaluation needs independent layouts.

- `docker run --rm -v "$PWD:/work" codex-document-extraction-functional make m2` — 3 rules tests and 2 OCR tests passed. Tesseract extracted all expected fields from two synthetic development layouts and sent an inconsistent-total image to review.
- Held-out-layout evaluation needs independent layouts. The development variants exercise the same field vocabulary and were authored for this baseline. Trained extraction is deferred.
