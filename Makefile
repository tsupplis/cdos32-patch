# Concurrent DOS 3.2 selective kernel rebuild.
PYTHON = python3

.PHONY: all check check-unit check-pce dist clean
all check check-unit check-pce:
	$(MAKE) -C kernel $@

dist: check
	$(PYTHON) -m zipfile -c ccpm.zip kernel/ccpm.sys

clean:
	$(MAKE) -C kernel clean
	rm -f ccpm.zip
