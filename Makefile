PYTHON ?= python3
CC ?= gcc
BUILD_DIR ?= build

.PHONY: spec test kernel userspace image live-image image-stage clean test-userspace

spec:
	$(PYTHON) tools/generate_phase1.py

test: spec
	$(PYTHON) tests/verify_phase1.py
	$(PYTHON) tools/build_kernel_phase2.py
	$(MAKE) userspace
	$(PYTHON) tests/verify_userspace.py
	$(PYTHON) tests/verify_image_phase5.py
	$(PYTHON) tests/verify_installer.py

kernel:
	$(PYTHON) tools/build_kernel_phase2.py

userspace:
	mkdir -p $(BUILD_DIR)/userspace
	$(PYTHON) tools/sumcc --static --c-literal-map spec/sumscii_table.json \
		-o $(BUILD_DIR)/userspace/uruk-sh userspace/uruk-sh.c libsumc/sumc.c
	$(PYTHON) tools/sumcc --static --c-literal-map spec/sumscii_table.json \
		-o $(BUILD_DIR)/userspace/sumutils userspace/sumutils.c libsumc/sumc.c
	$(CC) -std=c11 -Wall -Wextra -static -o $(BUILD_DIR)/userspace/init \
		userspace/init.c

test-userspace: userspace
	$(PYTHON) tests/verify_userspace.py

image: spec userspace
	$(PYTHON) tools/buildroot_disk_image.py

live-image: spec userspace
	$(PYTHON) tools/build_image_phase5.py

image-stage: spec userspace
	$(PYTHON) tools/build_image_phase5.py --stage-only

clean:
	rm -rf $(BUILD_DIR)/*
