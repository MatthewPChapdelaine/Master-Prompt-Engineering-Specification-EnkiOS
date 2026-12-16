#!/usr/bin/env python3
import json
import struct
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def verify_table():
    path = ROOT / "spec" / "sumscii_table.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    entries = data["code_points"]
    assert len(entries) == 256
    codes = [entry["hex_code"] for entry in entries]
    assert len(set(codes)) == 256
    assert codes == [f"0x{i:02X}" for i in range(256)]
    required = {"hex_code", "unicode_fallback", "sumerian_transliteration",
                "glyph_name", "os_role"}
    assert all(set(entry) == required for entry in entries)
    assert len({entry["unicode_fallback"] for entry in entries}) == 256
    return entries


def verify_header():
    text = (ROOT / "include" / "sumscii.h").read_text(encoding="utf-8")
    for macro in ("SUMSCII_CONTROL", "SUMSCII_STRUCTURAL",
                  "SUMSCII_NUMERAL", "SUMSCII_CORE", "SUMSCII_SYSTEM"):
        assert macro in text


def verify_font():
    path = ROOT / "fonts" / "sumscii-8x16.psf"
    data = path.read_bytes()
    magic, version, header_size, flags, count, bpg, height, width = struct.unpack(
        "<IIIIIIII", data[:32])
    assert magic == 0x864AB572
    assert version == 0
    assert header_size == 32
    assert count == 256
    assert bpg == 16
    assert height == 16
    assert width == 8
    assert len(data) == header_size + count * bpg
    glyphs = [data[header_size + i * bpg:header_size + (i + 1) * bpg]
              for i in range(count)]
    assert len(set(glyphs)) == 256
    for glyph in glyphs:
        assert len(glyph) == 16


def verify_keymap():
    text = (ROOT / "keymaps" / "sumscii.map").read_text(encoding="utf-8")
    assert "keymaps" in text
    assert "keycode" in text
    assert "U+" in text


def main():
    verify_table()
    verify_header()
    verify_font()
    verify_keymap()
    print("Phase 1 verification passed: 256 SUMSCII code points, PSF2 font, keymap, and header.")


if __name__ == "__main__":
    main()
