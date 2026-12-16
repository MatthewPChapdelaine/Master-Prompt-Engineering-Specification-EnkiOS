#!/usr/bin/env python3
import gzip
from pathlib import Path
import struct
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "tools"))
import build_image_phase5


def parse_newc(data):
    entries = {}
    offset = 0
    while True:
        assert data[offset:offset + 6] == b"070701"
        fields = [
            int(data[offset + 6 + index * 8:offset + 14 + index * 8], 16)
            for index in range(13)
        ]
        offset += 110
        name_size = fields[11]
        name = data[offset:offset + name_size - 1].decode("ascii")
        offset = (offset + name_size + 3) & ~3
        size = fields[6]
        content = data[offset:offset + size]
        offset = (offset + size + 3) & ~3
        if name == "TRAILER!!!":
            break
        entries[name] = (fields[1], content)
    return entries


def verify_static_elf(binary):
    assert binary[:4] == b"\x7fELF"
    assert binary[4] == 2 and binary[5] == 1
    program_header_offset = struct.unpack_from("<Q", binary, 32)[0]
    entry_size, count = struct.unpack_from("<HH", binary, 54)
    for index in range(count):
        header = program_header_offset + index * entry_size
        program_type = struct.unpack_from("<I", binary, header)[0]
        assert program_type != 3, "initramfs executable has a dynamic interpreter"


def main():
    with tempfile.TemporaryDirectory(prefix="enkios-image-test-") as temp:
        root = Path(temp) / "root"
        root.mkdir()
        build_image_phase5.populate_rootfs(root)

        archive = build_image_phase5.make_newc(root)
        entries = parse_newc(archive)
        for path in ("init", "bin/uruk-sh", "bin/sumutils"):
            mode, binary = entries[path]
            assert mode & 0o777 == 0o755
            verify_static_elf(binary)
        assert "usr/share/enkios/sumscii-8x16.psf" in entries
        assert "usr/share/enkios/sumscii.map" in entries

        initramfs = Path(temp) / "initramfs.img"
        build_image_phase5.make_initramfs(root, initramfs)
        assert gzip.decompress(initramfs.read_bytes()) == archive
    print("Image verification passed: newc initramfs contains static init and userspace.")


if __name__ == "__main__":
    main()
