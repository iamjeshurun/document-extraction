# Milestone verification

- `make m1` — 3 functional tests passed.

Held-out-layout evaluation needs independent layouts.

- `docker run --rm -v "$PWD:/work" codex-document-extraction-functional make m2` — 3 rules tests and 2 OCR tests passed. Tesseract extracted all expected fields from two synthetic development layouts and sent an inconsistent-total image to review.
- Held-out-layout evaluation needs independent layouts. The development variants exercise the same field vocabulary and were authored for this baseline. Trained extraction is deferred.

## Functional CI

GitHub Actions runs `make m2` in the repository's Docker test image for pull requests and pushes to main. Local verification in this session passed using `docker build --tag codex-document-extraction-functional .` followed by `docker run --rm --volume "$PWD:/work" codex-document-extraction-functional make m2`. Three rules tests and two OCR tests passed.
