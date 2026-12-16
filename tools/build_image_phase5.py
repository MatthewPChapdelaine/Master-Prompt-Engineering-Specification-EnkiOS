#!/usr/bin/env python3
import argparse
import gzip
import hashlib
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import urllib.request


ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
KERNEL_PACKAGE = (
    "https://deb.debian.org/debian/pool/main/l/linux-signed-amd64/"
    "linux-image-6.12.117+deb13-amd64_6.12.117-1_amd64.deb"
)
KERNEL_SHA256 = "ca712d36790184f6ac125ce2b20ea4e2202ae6bb7817b7de268f1f0115ccda73"


def require_tool(name):
    if shutil.which(name) is None:
        raise SystemExit(
            f"Missing required tool: {name}. Install the ISO build dependencies "
            "(grub-pc-bin, grub-efi-amd64-bin, grub-common, mtools, xorriso) "
            "and retry."
        )


def cached_kernel_package():
    cache = BUILD / "downloads"
    cache.mkdir(parents=True, exist_ok=True)
    package = cache / Path(KERNEL_PACKAGE).name
    if package.exists():
        digest = hashlib.sha256()
        with package.open("rb") as cached:
            for chunk in iter(lambda: cached.read(1024 * 1024), b""):
                digest.update(chunk)
        if digest.hexdigest() == KERNEL_SHA256:
            return package
        package.unlink()

    temporary = package.with_suffix(package.suffix + ".part")
    digest = hashlib.sha256()
    try:
        with urllib.request.urlopen(KERNEL_PACKAGE, timeout=60) as response:
            with temporary.open("wb") as target:
                while chunk := response.read(1024 * 1024):
                    digest.update(chunk)
                    target.write(chunk)
        if digest.hexdigest() != KERNEL_SHA256:
            raise RuntimeError("Downloaded Debian kernel package failed SHA-256 verification")
        temporary.replace(package)
    finally:
        temporary.unlink(missing_ok=True)
    return package


def extract_kernel(package):
    extracted = BUILD / "kernel-package"
    if extracted.exists():
        shutil.rmtree(extracted)
    extracted.mkdir(parents=True)
    subprocess.run(
        ["dpkg-deb", "-x", str(package), str(extracted)],
        check=True,
    )
    kernels = sorted(
        path for path in (extracted / "boot").glob("vmlinuz-*")
        if path.is_file() and not path.is_symlink()
    )
    if len(kernels) != 1:
        raise RuntimeError(f"Expected one Debian kernel image, found {len(kernels)}")
    return kernels[0]


def cpio_entry(name, mode, data, inode, links):
    encoded_name = os.fsencode(name) + b"\0"
    fields = (
        inode, mode, 0, 0, links, 0, len(data),
        0, 0, 0, 0, len(encoded_name), 0,
    )
    header = b"070701" + b"".join(f"{field:08X}".encode("ascii") for field in fields)
    entry = header + encoded_name
    entry += b"\0" * (-len(entry) % 4)
    entry += data
    entry += b"\0" * (-len(data) % 4)
    return entry


def make_newc(root):
    archive = bytearray()
    inode = 1
    paths = [root]
    paths.extend(sorted(root.rglob("*"), key=lambda path: path.relative_to(root).as_posix()))
    for path in paths:
        relative = "." if path == root else path.relative_to(root).as_posix()
        metadata = path.lstat()
        mode = metadata.st_mode
        if stat.S_ISDIR(mode):
            payload = b""
            links = 2
        elif stat.S_ISREG(mode):
            payload = path.read_bytes()
            links = 1
        else:
            raise RuntimeError(f"Unsupported initramfs entry type: {path}")
        archive.extend(cpio_entry(relative, mode, payload, inode, links))
        inode += 1
    archive.extend(cpio_entry("TRAILER!!!", 0, b"", inode, 1))
    return bytes(archive)


def make_initramfs(root, output):
    output.write_bytes(gzip.compress(make_newc(root), compresslevel=9, mtime=0))


def populate_rootfs(root):
    for directory in ("bin", "dev", "proc", "sys", "tmp", "usr/share/enkios"):
        (root / directory).mkdir(parents=True, exist_ok=True)

    binaries = ROOT / "build" / "userspace"
    for source_name, target_name in (
        ("init", "init"),
        ("uruk-sh", "bin/uruk-sh"),
        ("sumutils", "bin/sumutils"),
    ):
        source = binaries / source_name
        if not source.is_file():
            raise FileNotFoundError(f"Missing built userspace binary: {source}")
        shutil.copyfile(source, root / target_name)
        (root / target_name).chmod(0o755)

    shutil.copy2(ROOT / "fonts" / "sumscii-8x16.psf",
                 root / "usr/share/enkios/sumscii-8x16.psf")
    shutil.copy2(ROOT / "keymaps" / "sumscii.map",
                 root / "usr/share/enkios/sumscii.map")


def build_stage(kernel):
    stage = BUILD / "iso"
    if stage.exists():
        shutil.rmtree(stage)
    (stage / "boot" / "grub").mkdir(parents=True)
    licenses = stage / "licenses"
    licenses.mkdir()
    shutil.copyfile(kernel, stage / "boot" / "vmlinuz-enkiOS")
    copyright_files = list(
        (BUILD / "kernel-package" / "usr" / "share" / "doc").glob(
            "linux-image-*/copyright"
        )
    )
    if len(copyright_files) != 1:
        raise RuntimeError(
            f"Expected one Debian kernel copyright notice, found {len(copyright_files)}"
        )
    shutil.copy2(copyright_files[0], licenses / "linux-kernel-copyright")

    with tempfile.TemporaryDirectory(prefix="enkios-rootfs-", dir=BUILD) as temp:
        root = Path(temp)
        populate_rootfs(root)
        make_initramfs(root, stage / "boot" / "initramfs-enkiOS.img")

    grub_config = """\
set default=0
set timeout=3

menuentry 'EnkiOS SUMSCII Live' {
    linux /boot/vmlinuz-enkiOS console=tty0 console=ttyS0,115200n8 loglevel=3 rdinit=/init
    initrd /boot/initramfs-enkiOS.img
}
"""
    (stage / "boot" / "grub" / "grub.cfg").write_text(grub_config, encoding="ascii")
    return stage


def verify_bootable_iso(image):
    report = subprocess.run(
        ["xorriso", "-indev", str(image), "-report_el_torito", "plain"],
        check=True,
        capture_output=True,
        text=True,
    )
    boot_entries = [
        line for line in (report.stdout + report.stderr).splitlines()
        if "El Torito boot img" in line
    ]
    if not any("BIOS" in line for line in boot_entries):
        raise RuntimeError("GRUB produced an ISO without a BIOS boot entry")
    if not any("UEFI" in line or "EFI" in line for line in boot_entries):
        raise RuntimeError("GRUB produced an ISO without a UEFI boot entry")


def main():
    parser = argparse.ArgumentParser(description="Build the EnkiOS bootable live ISO")
    parser.add_argument(
        "--stage-only",
        action="store_true",
        help="prepare the kernel and initramfs tree without invoking GRUB",
    )
    options = parser.parse_args()

    if not options.stage_only:
        require_tool("grub-mkrescue")
        require_tool("xorriso")
        require_tool("mformat")
    require_tool("dpkg-deb")

    BUILD.mkdir(parents=True, exist_ok=True)
    package = cached_kernel_package()
    kernel = extract_kernel(package)
    stage = build_stage(kernel)

    if options.stage_only:
        print(f"Boot files staged in {stage}")
        return

    image = BUILD / "enkios.iso"
    candidate = BUILD / "enkios.iso.tmp"
    candidate.unlink(missing_ok=True)
    try:
        subprocess.run(
            ["grub-mkrescue", "-o", str(candidate), str(stage)],
            check=True,
        )
        verify_bootable_iso(candidate)
    except (OSError, RuntimeError, subprocess.CalledProcessError):
        candidate.unlink(missing_ok=True)
        raise
    candidate.replace(image)
    print(f"Bootable EnkiOS live ISO created: {image}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"EnkiOS image build failed: {error}", file=sys.stderr)
        raise SystemExit(1)
