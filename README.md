# EnkiOS

EnkiOS is a minimal x86_64 Linux system with a persistent ext4 root, BusyBox
init and shell, and the SUMSCII utilities and font assets. Its installable disk
image is built with Buildroot.

- Specification: [enkios_agentic_prompt_engineering_specification.md](enkios_agentic_prompt_engineering_specification.md)
- Encoding table: [spec/sumscii_table.json](spec/sumscii_table.json)
- C constants: [include/sumscii.h](include/sumscii.h)

## Build and test

Run on an x86_64 Linux host. Buildroot's host tools require GCC/G++, Make,
`bc`, `bison`, `flex`, `cpio`, `file`, `rsync`, `unzip`, `wget`, `xz`, Perl,
Python 3, and standard build tools. On Debian/Ubuntu, install the host
prerequisites with:

```sh
sudo apt install build-essential bc bison flex cpio file rsync unzip wget xz-utils perl python3
```

Build and verify the host-side code:

```sh
make test
```

Build the persistent disk image:

```sh
make image
```

The first build fetches Buildroot 2025.02.20 and Linux 6.12.117, verifying the
pinned Buildroot release checksum and Buildroot's package hashes. The output is
`build/enkios-disk.img`: a GPT disk image with a 64 MiB EFI System Partition
and a 128 MiB ext4 root filesystem. The root filesystem is writable and
persistent across reboots. The image is x86_64 UEFI-only; Secure Boot must be
disabled.

The installation image uses BusyBox init, shell, and core utilities. The
SUMSCII `uruk-sh` and `sumutils` programs and font/keymap assets are included.
This is a minimal Buildroot system, not a package-managed general-purpose
distribution. It has no network services enabled. The initial local root
account has no password; run `passwd` after the first boot before exposing the
machine to any network.

## Install to a drive

The writer requires Linux root access, `lsblk`, and `findmnt`. Choose a
dedicated drive; all its existing contents will be overwritten:

```sh
sudo python3 tools/install_disk_image.py --target /dev/sdX
```

Replace `/dev/sdX` with the whole target disk (not a partition). The installer
rejects non-disk targets, mounted disks, and the disk containing the running
system. It then requires you to type the exact `ERASE /dev/...` confirmation;
there is no non-interactive confirmation option. Back up important data first.
The installed root filesystem is currently a fixed 128 MiB partition.
When installing to a larger drive, the installer moves the backup GPT header
to the drive's final sector; the remaining space is left unused.

To keep using the previous live initramfs ISO builder, use `make live-image`.
That image is not the persistent installation artifact.

## QEMU

With QEMU and OVMF installed, boot the raw disk image with a UEFI firmware file
provided by your distribution, for example:

```sh
qemu-system-x86_64 -machine q35 -m 512 \
  -bios /usr/share/OVMF/OVMF_CODE.fd \
  -drive file=build/enkios-disk.img,format=raw,if=virtio \
  -serial stdio
```
