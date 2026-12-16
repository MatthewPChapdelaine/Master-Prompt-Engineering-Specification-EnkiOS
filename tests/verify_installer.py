#!/usr/bin/env python3
import struct
import sys
import tempfile
from pathlib import Path
import uuid
import zlib


ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "tools"))
import buildroot_disk_image
import install_disk_image


def gpt_entry(partition_type, first_lba, last_lba, name):
    entry = bytearray(128)
    entry[:16] = uuid.UUID(partition_type).bytes_le
    entry[16:32] = uuid.uuid4().bytes_le
    struct.pack_into("<QQQ", entry, 32, first_lba, last_lba, 0)
    encoded_name = name.encode("utf-16le")
    entry[56:56 + len(encoded_name)] = encoded_name
    return entry


def make_test_disk(path):
    sectors = 10000
    entries = bytearray(128 * 128)
    entries[0:128] = gpt_entry(
        str(buildroot_disk_image.EFI_SYSTEM_PARTITION), 2048, 3071, "EFI"
    )
    entries[128:256] = gpt_entry(
        str(buildroot_disk_image.LINUX_ROOT_X86_64_PARTITION), 4096, 8999, "root"
    )
    entries_crc = zlib.crc32(entries) & 0xffffffff
    backup_entries_lba = sectors - 33

    mbr = bytearray(512)
    mbr[450] = 0xee
    struct.pack_into("<II", mbr, 454, 1, sectors - 1)
    mbr[510:512] = b"\x55\xaa"

    header = bytearray(512)
    header[:8] = b"EFI PART"
    struct.pack_into("<II", header, 8, 0x00010000, 92)
    struct.pack_into(
        "<QQQQ", header, 24, 1, sectors - 1, 34, backup_entries_lba - 1
    )
    header[56:72] = uuid.uuid4().bytes_le
    struct.pack_into("<QIII", header, 72, 2, 128, 128, entries_crc)
    struct.pack_into("<I", header, 16, zlib.crc32(header[:92]) & 0xffffffff)
    backup = bytearray(header)
    struct.pack_into("<QQ", backup, 24, sectors - 1, 1)
    struct.pack_into("<Q", backup, 72, backup_entries_lba)
    struct.pack_into("<I", backup, 16, 0)
    struct.pack_into("<I", backup, 16, zlib.crc32(backup[:92]) & 0xffffffff)

    with path.open("wb") as disk:
        disk.truncate(sectors * 512)
        disk.seek(0)
        disk.write(mbr)
        disk.write(header)
        disk.seek(2 * 512)
        disk.write(entries)
        disk.seek(backup_entries_lba * 512)
        disk.write(entries)
        disk.seek((sectors - 1) * 512)
        disk.write(backup)
        disk.seek(2048 * 512 + 510)
        disk.write(b"\x55\xaa")
        disk.seek(4096 * 512 + 1024 + 56)
        disk.write(b"\x53\xef")


def main():
    with tempfile.TemporaryDirectory(prefix="enkios-installer-test-") as temp:
        image = Path(temp) / "disk.img"
        make_test_disk(image)
        partitions = buildroot_disk_image.verify_disk_image(image)
        assert len(partitions) == 2

        expanded = Path(temp) / "expanded.img"
        expanded.write_bytes(image.read_bytes())
        expanded_capacity = 20000 * 512
        with expanded.open("r+b") as disk:
            disk.truncate(expanded_capacity)
        buildroot_disk_image.relocate_backup_gpt(expanded, expanded_capacity)
        assert len(buildroot_disk_image.verify_disk_image(expanded)) == 2

        with image.open("r+b") as disk:
            disk.seek(512 + 16)
            checksum = disk.read(1)
            disk.seek(512 + 16)
            disk.write(bytes([checksum[0] ^ 0xff]))
        try:
            buildroot_disk_image.verify_disk_image(image)
        except RuntimeError as error:
            assert "checksum" in str(error)
        else:
            raise AssertionError("Corrupt GPT header was accepted")

    try:
        install_disk_image.validate_target(Path("/dev/null"))
    except ValueError as error:
        assert "block device" in str(error)
    else:
        raise AssertionError("Character devices must not be accepted as install targets")

    print("Installer verification passed: GPT/ext4 validation and target safety checks.")


if __name__ == "__main__":
    main()
