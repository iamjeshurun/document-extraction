# Verified document extraction

The baseline accepts a text file or invoice image and emits verified JSON fields. Run `python3 extract.py input.png` with English Tesseract installed. Exit 0 means accepted, 2 means review and 1 means OCR failed. A balanced total is a consistency check. It cannot establish that every OCR value is correct.

```sh
docker build -t codex-document-extraction-functional .
docker run --rm -v "$PWD:/work" codex-document-extraction-functional make m2
```
