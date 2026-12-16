# Master-Prompt-Engineering-Specification-EnkiOS

This repository contains the source specification and implementation work for
the EnkiOS SUMSCII autonomous Linux distribution project.

- Source specification: [enkios_agentic_prompt_engineering_specification.md](enkios_agentic_prompt_engineering_specification.md)
- Encoding table: [spec/sumscii_table.json](spec/sumscii_table.json)
- C constants and macros: [include/sumscii.h](include/sumscii.h)
- PSF2 console font: [fonts/sumscii-8x16.psf](fonts/sumscii-8x16.psf)
- Console keymap: [keymaps/sumscii.map](keymaps/sumscii.map)

## Phase 1

Generate the SUMSCII-8 specification artifacts:

```sh
make spec
```

Verify all 256 code points and binary assets:

```sh
make test
```

## Bootable live image

On an x86_64 Linux build host, install GCC with static libc support, `dpkg-deb`,
GRUB's BIOS and UEFI tools, `mtools`, and `xorriso` (Debian packages: `gcc`,
`libc6-dev`, `grub-pc-bin`, `grub-efi-amd64-bin`, `grub-common`, `mtools`, and
`xorriso`). Then build:

```sh
make image
```

The first build downloads Debian's signed Linux 6.12.117 kernel package from
`deb.debian.org` and verifies its pinned SHA-256 before use. The resulting
`build/enkios.iso` boots a small initramfs containing static EnkiOS userspace
and starts `uruk-sh` as the interactive process. The ISO supports BIOS and
UEFI boot. It can be tried in QEMU with:

```sh
qemu-system-x86_64 -m 512 -cdrom build/enkios.iso -boot d -display none -serial stdio -monitor none
```

On the serial console, send `E` (`0x45`, `IGI`) to list and `K` (`0x4B`,
`HAL`) to power off. This is a bootable live image, not a persistent
hard-drive installer; the Linux kernel and GRUB boot environment are standard
upstream components. The ISO includes the kernel's copyright notice, but this
does not implement the specification's planned kernel-level SUMSCII translation
or guarantee zero ASCII kernel output.
`make image-stage` prepares the kernel and initramfs tree without requiring
GRUB or `xorriso`.
