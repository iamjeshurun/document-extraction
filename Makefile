.PHONY: m1
m1:
	python3 -m unittest test_rules
.PHONY: m2
m2: m1
	OMP_THREAD_LIMIT=1 python3 -m unittest test_ocr
