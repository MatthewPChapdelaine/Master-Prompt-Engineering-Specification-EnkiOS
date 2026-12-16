#!/usr/bin/env python3
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import urllib.request
import uuid
import zlib


ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
BUILDROOT_VERSION = "2025.02.20"
BUILDROOT_URL = (
    "https://buildroot.org/downloads/"
    f"buildroot-{BUILDROOT_VERSION}.tar.xz"
)
BUILDROOT_SHA256 = "fa79fa606387b3d485a6cfd30eb2302b2cc30775ffb668f2a1269ff4c9674b6b"
SECTOR_SIZE = 512
EFI_SYSTEM_PARTITION = uuid.UUID("c12a7328-f81f-11d2-ba4b-00a0c93ec93b")
LINUX_ROOT_X86_64_PARTITION = uuid.UUID(
    "44479540-f297-41b2-9af7-d131d5f0458a"
)
HOST_TOOLS = (
    "bc",
    "bison",
    "cpio",
    "file",
    "flex",
    "g++",
    "gcc",
    "make",
    "patch",
    "perl",
    "python3",
    "rsync",
    "tar",
    "unzip",
    "wget",
    "xz",
)


def require_host_tools():
    missing = [tool for tool in HOST_TOOLS if shutil.which(tool) is None]
    if missing:
        raise SystemExit(
            "Missing Buildroot host prerequisites: "
            + ", ".join(missing)
            + ". See the installation instructions in README.md."
        )


def verified_download(url, destination, expected_sha256):
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        digest = hashlib.sha256()
        with destination.open("rb") as source:
            for chunk in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(chunk)
        if digest.hexdigest() == expected_sha256:
            return destination
        destination.unlink()

    temporary = destination.with_suffix(destination.suffix + ".part")
    digest = hashlib.sha256()
    try:
        with urllib.request.urlopen(url, timeout=60) as response:
            with temporary.open("wb") as target:
                while chunk := response.read(1024 * 1024):
                    digest.update(chunk)
                    target.write(chunk)
        if digest.hexdigest() != expected_sha256:
            raise RuntimeError(f"SHA-256 verification failed for {url}")
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
    return destination


def extract_buildroot(archive):
    source = BUILD / f"buildroot-{BUILDROOT_VERSION}"
    if (source / "Makefile").is_file():
        return source
    if source.exists():
        shutil.rmtree(source)
    source.mkdir(parents=True)
    subprocess.run(
        ["tar", "-xJf", str(archive), "--strip-components=1", "-C", str(source)],
        check=True,
    )
    if not (source / "Makefile").is_file():
        raise RuntimeError("The verified Buildroot archive did not contain its Makefile")
    return source


def run_buildroot(source, output, jobs):
    external = ROOT / "buildroot"
    environment = os.environ.copy()
    environment["BR2_DL_DIR"] = str(BUILD / "buildroot-dl")
    environment["ENKIOS_USERSPACE_DIR"] = str(BUILD / "userspace")
    command = [
        "make",
        "-C",
        str(source),
        f"O={output}",
        f"BR2_EXTERNAL={external}",
    ]
    subprocess.run(command + ["enkios_x86_64_defconfig"], env=environment, check=True)
    subprocess.run(command + [f"-j{jobs}"], env=environment, check=True)


def read_gpt_partitions(image):
    size = image.stat().st_size
    if size % SECTOR_SIZE != 0 or size < 4 * SECTOR_SIZE:
        raise RuntimeError("Disk image has an invalid size")

    with image.open("rb") as stream:
        mbr = stream.read(SECTOR_SIZE)
        if mbr[510:512] != b"\x55\xaa" or mbr[450] != 0xee:
            raise RuntimeError("Disk image is missing its protective GPT MBR")

        stream.seek(SECTOR_SIZE)
        header = stream.read(SECTOR_SIZE)
        if header[:8] != b"EFI PART":
            raise RuntimeError("Disk image is missing a GPT header")

        header_size = struct.unpack_from("<I", header, 12)[0]
        stored_header_crc = struct.unpack_from("<I", header, 16)[0]
        if header_size < 92 or header_size > SECTOR_SIZE:
            raise RuntimeError("Disk image has an invalid GPT header size")
        crc_header = bytearray(header[:header_size])
        crc_header[16:20] = b"\0" * 4
        if zlib.crc32(crc_header) & 0xffffffff != stored_header_crc:
            raise RuntimeError("Disk image GPT header checksum is invalid")

        current_lba, backup_lba = struct.unpack_from("<QQ", header, 24)
        first_usable_lba, last_usable_lba = struct.unpack_from("<QQ", header, 40)
        entry_lba = struct.unpack_from("<Q", header, 72)[0]
        entry_count, entry_size, entries_crc = struct.unpack_from("<III", header, 80)
        if entry_count == 0 or entry_count > 4096 or entry_size < 128:
            raise RuntimeError("Disk image has invalid GPT partition entries")
        sectors = size // SECTOR_SIZE
        if current_lba != 1 or backup_lba != sectors - 1:
            raise RuntimeError("Disk image GPT headers are not at the expected sectors")
        stream.seek(entry_lba * SECTOR_SIZE)
        raw_entries = stream.read(entry_count * entry_size)
        if len(raw_entries) != entry_count * entry_size:
            raise RuntimeError("Disk image GPT partition table is truncated")
        if zlib.crc32(raw_entries) & 0xffffffff != entries_crc:
            raise RuntimeError("Disk image GPT partition table checksum is invalid")

        stream.seek(backup_lba * SECTOR_SIZE)
        backup = stream.read(SECTOR_SIZE)
        if backup[:8] != b"EFI PART":
            raise RuntimeError("Disk image is missing its backup GPT header")
        backup_size = struct.unpack_from("<I", backup, 12)[0]
        backup_crc = struct.unpack_from("<I", backup, 16)[0]
        if backup_size < 92 or backup_size > SECTOR_SIZE:
            raise RuntimeError("Disk image has an invalid backup GPT header size")
        crc_backup = bytearray(backup[:backup_size])
        crc_backup[16:20] = b"\0" * 4
        if zlib.crc32(crc_backup) & 0xffffffff != backup_crc:
            raise RuntimeError("Disk image backup GPT header checksum is invalid")
        backup_current, backup_primary = struct.unpack_from("<QQ", backup, 24)
        backup_entry_lba = struct.unpack_from("<Q", backup, 72)[0]
        backup_count, backup_entry_size, backup_entries_crc = struct.unpack_from(
            "<III", backup, 80
        )
        if (
            backup_current != backup_lba
            or backup_primary != 1
            or backup_entry_lba <= last_usable_lba
            or backup_count != entry_count
            or backup_entry_size != entry_size
            or backup_entries_crc != entries_crc
        ):
            raise RuntimeError("Disk image backup GPT does not match the primary table")
        stream.seek(backup_entry_lba * SECTOR_SIZE)
        if stream.read(entry_count * entry_size) != raw_entries:
            raise RuntimeError("Disk image backup partition table is invalid")

    partitions = []
    for index in range(entry_count):
        entry = raw_entries[index * entry_size:(index + 1) * entry_size]
        if entry[:16] == b"\0" * 16:
            continue
        first_lba, last_lba = struct.unpack_from("<QQ", entry, 32)
        if (
            first_lba > last_lba
            or first_lba < first_usable_lba
            or last_lba > last_usable_lba
        ):
            raise RuntimeError("Disk image contains an out-of-range partition")
        partitions.append({
            "type": uuid.UUID(bytes_le=entry[:16]),
            "first_lba": first_lba,
            "last_lba": last_lba,
        })
    return partitions


def relocate_backup_gpt(device, capacity):
    if capacity % SECTOR_SIZE != 0:
        raise ValueError("Target capacity must be a whole number of sectors")
    sectors = capacity // SECTOR_SIZE
    with device.open("r+b", buffering=0) as disk:
        disk.seek(SECTOR_SIZE)
        primary = bytearray(disk.read(SECTOR_SIZE))
        if primary[:8] != b"EFI PART":
            raise RuntimeError("Written image is missing its primary GPT header")
        header_size = struct.unpack_from("<I", primary, 12)[0]
        entry_lba = struct.unpack_from("<Q", primary, 72)[0]
        entry_count, entry_size, entries_crc = struct.unpack_from("<III", primary, 80)
        entries_length = entry_count * entry_size
        disk.seek(entry_lba * SECTOR_SIZE)
        entries = disk.read(entries_length)
        if len(entries) != entries_length or zlib.crc32(entries) & 0xffffffff != entries_crc:
            raise RuntimeError("Written image has an invalid GPT partition table")

        backup_lba = sectors - 1
        entry_sectors = (entries_length + SECTOR_SIZE - 1) // SECTOR_SIZE
        backup_entry_lba = backup_lba - entry_sectors
        last_usable_lba = backup_entry_lba - 1

        primary_backup_lba = struct.unpack_from("<Q", primary, 32)[0]
        if backup_lba < primary_backup_lba:
            raise ValueError("Target is smaller than the disk image")

        backup = bytearray(primary)
        struct.pack_into("<QQ", primary, 24, 1, backup_lba)
        struct.pack_into("<Q", primary, 48, last_usable_lba)
        primary[16:20] = b"\0" * 4
        struct.pack_into(
            "<I", primary, 16, zlib.crc32(primary[:header_size]) & 0xffffffff
        )

        struct.pack_into(
            "<QQ", backup, 24, backup_lba, 1
        )
        struct.pack_into("<Q", backup, 48, last_usable_lba)
        struct.pack_into("<Q", backup, 72, backup_entry_lba)
        backup[16:20] = b"\0" * 4
        struct.pack_into(
            "<I", backup, 16, zlib.crc32(backup[:header_size]) & 0xffffffff
        )

        padded_entries = entries + b"\0" * (-entries_length % SECTOR_SIZE)
        disk.seek(backup_entry_lba * SECTOR_SIZE)
        disk.write(padded_entries)
        disk.seek(backup_lba * SECTOR_SIZE)
        disk.write(backup)
        disk.seek(SECTOR_SIZE)
        disk.write(primary)
        disk.seek(0)
        mbr = bytearray(disk.read(SECTOR_SIZE))
        struct.pack_into("<I", mbr, 458, min(sectors - 1, 0xffffffff))
        disk.seek(0)
        disk.write(mbr)
        disk.flush()
        os.fsync(disk.fileno())


def verify_disk_image(image):
    partitions = read_gpt_partitions(image)
    efi = next((p for p in partitions if p["type"] == EFI_SYSTEM_PARTITION), None)
    root = next(
        (p for p in partitions if p["type"] == LINUX_ROOT_X86_64_PARTITION),
        None,
    )
    if efi is None or root is None:
        raise RuntimeError("Disk image must contain EFI and Linux root partitions")
    if efi["last_lba"] >= root["first_lba"]:
        raise RuntimeError("EFI and root partitions overlap or are out of order")

    with image.open("rb") as stream:
        stream.seek(efi["first_lba"] * SECTOR_SIZE + 510)
        if stream.read(2) != b"\x55\xaa":
            raise RuntimeError("EFI partition does not contain a valid FAT boot sector")
        stream.seek(root["first_lba"] * SECTOR_SIZE + 1024 + 56)
        if stream.read(2) != b"\x53\xef":
            raise RuntimeError("Root partition does not contain an ext filesystem")
    return partitions


def build_image(jobs):
    require_host_tools()
    archive = verified_download(
        BUILDROOT_URL,
        BUILD / "downloads" / f"buildroot-{BUILDROOT_VERSION}.tar.xz",
        BUILDROOT_SHA256,
    )
    source = extract_buildroot(archive)
    output = BUILD / "buildroot-output"
    run_buildroot(source, output, jobs)

    image = output / "images" / "enkios-disk.img"
    if not image.is_file():
        raise RuntimeError(f"Buildroot did not produce the expected image: {image}")
    verify_disk_image(image)

    destination = BUILD / "enkios-disk.img"
    temporary = destination.with_suffix(destination.suffix + ".tmp")
    shutil.copyfile(image, temporary)
    temporary.replace(destination)
    print(f"Persistent EnkiOS disk image created: {destination} ({destination.stat().st_size} bytes)")


def main():
    parser = argparse.ArgumentParser(description="Build a persistent EnkiOS disk image")
    parser.add_argument(
        "--jobs",
        type=int,
        default=min(4, os.cpu_count() or 1),
        help="maximum parallel Buildroot jobs (default: at most 4)",
    )
    options = parser.parse_args()
    if options.jobs < 1:
        parser.error("--jobs must be positive")
    BUILD.mkdir(parents=True, exist_ok=True)
    build_image(options.jobs)


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"EnkiOS disk-image build failed: {error}", file=sys.stderr)
        raise SystemExit(1)
