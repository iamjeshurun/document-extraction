## Localized amount parsing

The CORD comparison uses the same pinned test set and cached Tesseract output for the original PR #6 extractors and the locale-aware versions. Ground-truth parsing, receipt IDs, model training labels, and coverage denominators stay fixed. The comparison reports exact total-field matches for both OCR text and annotated words. Fractional amounts use integer hundredths without currency conversion.
