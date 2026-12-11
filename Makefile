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
