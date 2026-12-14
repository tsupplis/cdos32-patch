# ASM86 emits absolute fragments addressed from the system data segment.
ASM86 = cpm86_asm86
PYTHON = python3
REF = ../base/ccpm.sys
PARTS = components/header.bin components/core.bin components/sysdat.bin \
        components/xios.bin components/tail.bin

.PHONY: all check check-unit check-pce clean
.DELETE_ON_ERROR:
all: ccpm.sys ccpmorg.sys

components/manifest.json: $(REF) build.py
	$(PYTHON) -B build.py split

$(PARTS): components/manifest.json
	@test -f $@ || $(PYTHON) -B build.py split

%.h86: %.a86 Makefile
	$(ASM86) $<

ccpm.sys: $(PARTS) xiosorg.h86 xioscur.h86 xioskeys.h86 build.py Makefile
	$(PYTHON) -B build.py rebuild

ccpmorg.sys: ccpm.sys
	@test -f $@ || $(PYTHON) -B build.py rebuild

check: all
	$(PYTHON) -B build.py check
	cmp ccpmorg.sys $(REF)

check-unit: check
	$(PYTHON) -B tests/cursor.py
	$(PYTHON) -B tests/keys.py

check-pce: check
	$(PYTHON) -B tests/live.py --config "$(CONFIG)" --disk "$(DISK)" $(if $(WMENU),--wmenu "$(WMENU)")

clean:
	rm -f ccpm.sys ccpmorg.sys *.h86 *.lst *.sym *.obj *.log
	rm -f components/*.bin components/manifest.json
