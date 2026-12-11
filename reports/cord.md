CORD v2 test split, 100 real receipts, all layouts unseen in training.

| text source / method | subtotal | tax | total | accepted | wrongly accepted |
|---|---|---|---|---|---|
| tesseract/rules | 0/64 | 0/40 | 0/95 | 0 | 0 |
| tesseract/trained | 0/64 | 0/40 | 0/95 | 0 | 0 |
| gt_words/rules | 1/64 | 0/40 | 1/95 | 0 | 0 |
| gt_words/trained | 1/64 | 0/40 | 0/95 | 0 | 0 |

Label classification on CORD's printed key text (correct / labels):

- rules: subtotal 33/61, tax 6/45, total 71/95
- trained: subtotal 43/61, tax 13/45, total 92/95
