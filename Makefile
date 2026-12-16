PYTHON ?= python3
CC ?= gcc
BUILD_DIR ?= build

.PHONY: spec test kernel userspace image clean test-userspace

spec:
	$(PYTHON) tools/generate_phase1.py

test: spec
	$(PYTHON) tests/verify_phase1.py
	$(PYTHON) tools/build_kernel_phase2.py
	$(MAKE) userspace
	$(PYTHON) tests/verify_userspace.py

kernel:
	$(PYTHON) tools/build_kernel_phase2.py

userspace:
	mkdir -p $(BUILD_DIR)/userspace
	$(PYTHON) tools/sumcc --c-literal-map spec/sumscii_table.json \
		-o $(BUILD_DIR)/userspace/uruk-sh userspace/uruk-sh.c libsumc/sumc.c
	$(PYTHON) tools/sumcc --c-literal-map spec/sumscii_table.json \
		-o $(BUILD_DIR)/userspace/sumutils userspace/sumutils.c libsumc/sumc.c

test-userspace: userspace
	$(PYTHON) tests/verify_userspace.py

image:
	$(PYTHON) tools/build_image_phase5.py

clean:
	rm -rf $(BUILD_DIR)/*
