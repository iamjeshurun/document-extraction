.PHONY: m1
m1:
	python3 -m unittest test_rules
.PHONY: m2
m2: m1
	OMP_THREAD_LIMIT=1 python3 -m unittest test_ocr

.PHONY: m3
m3: m2
	OMP_NUM_THREADS=1 OMP_THREAD_LIMIT=1 python3 -m unittest test_m3
	OMP_NUM_THREADS=1 OMP_THREAD_LIMIT=1 python3 -m m3

# Functional check of the real-document evaluation on synthetic CORD-format receipts (no download).
.PHONY: m3-real
m3-real: m3
	OMP_NUM_THREADS=1 OMP_THREAD_LIMIT=1 python3 -m unittest test_cord test_amounts test_receipt_ocr

# Real receipts: fetch the pinned CORD v2 test split (needs pyarrow), then score both extractors.
.PHONY: cord-data cord
cord-data:
	python3 download_cord.py
cord:
	OMP_NUM_THREADS=1 OMP_THREAD_LIMIT=1 python3 cord_eval.py
