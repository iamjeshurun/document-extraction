# Verified document extraction

## Pitch

Read bounded document layouts, verify extracted fields, and send uncertain documents to review.

## Fixed stack

Python, Tesseract and deterministic rules for the baseline. PyTorch and FastAPI are later planned stages.

## Data model

Each fixture has a source layout ID, input image and independently stated expected fields. Extraction returns a reference, subtotal, tax and total in integer cents, plus status and validation errors. All fields require exactly one recognized occurrence. Totals must balance.

## M1

Scaffold the CLI and parse approved development layout text with verification. Done when `make m1` passes.

## M2

Run Tesseract end-to-end on available development layouts and verify field values and rejection paths. Done when `make m2` passes.

## M3

Reserve independent layouts before training an extractor. Compare the trained model with the frozen OCR baseline. Done when `make m3` passes. Deferred pending independent layouts.

## M4

Compare verified and unverified extraction under layout/scan changes and the same review capacity. Done when `make m4` passes. Deferred.

## Out of scope

Production intake, real private records and trained extraction in this iteration.

## Interview story

Use deterministic arithmetic and required-field checks as a baseline. Explain where those checks catch bad OCR and where a balanced but incorrect extraction could still pass.
