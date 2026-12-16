#!/usr/bin/env python3
import json
import struct
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def control_name(code):
    names = {
        0x00: "NUL / Clay Null",
        0x08: "BS / Backspace",
        0x09: "TAB / Tabulation",
        0x0A: "LF / Line Feed",
        0x0D: "CR / Carriage Return",
        0x1B: "ESC / Escape",
        0x04: "EOT / End of Transmission",
    }
    return names.get(code, f"CTRL-{code:02X}")


def unicode_fallback(code):
    if code < 0x20:
        return chr(0x2400 + code)
    if code < 0x30:
        return chr(0x12400 + (code - 0x20))
    if code < 0x3A:
        return chr(0x12448 + (code - 0x30))
    if code < 0x40:
        return chr(0x12460 + (code - 0x3A))
    if code <= 0xEF:
        return chr(0x12000 + (code - 0x40))
    return chr(0x12500 + (code - 0xF0))


def os_role(code):
    if code < 0x20:
        return "control"
    if code < 0x30:
        return "punctuation_or_operator"
    if code < 0x3A:
        return "numeral"
    if code < 0x40:
        return "reserved_numeric_or_punctuation"
    if code <= 0xEF:
        return "sumerian_syllabogram_or_logogram"
    return "system_or_box_drawing"


def glyph_name(code):
    if code < 0x20:
        return control_name(code)
    if code < 0x30:
        return f"SUMSCII-Punct-{code - 0x20:02X}"
    if code < 0x3A:
        return f"SUMSCII-Numeral-{code - 0x30}"
    if code < 0x40:
        return f"SUMSCII-Reserved-{code - 0x3A:02X}"
    if code <= 0xEF:
        return f"SUMSCII-Syllabogram-{code - 0x40:03X}"
    return f"SUMSCII-System-{code - 0xF0:02X}"


def transliteration(code):
    if code < 0x20:
        return control_name(code).split(" / ")[0]
    if code < 0x30:
        return f"PUNCT{code - 0x20:02X}"
    if code < 0x3A:
        return str(code - 0x30)
    if code < 0x40:
        return f"RESERVED{code:02X}"
    if code <= 0xEF:
        return f"CU{code - 0x40:03X}"
    return f"SYS{code - 0xF0:02X}"


def build_table():
    entries = []
    for code in range(256):
        entries.append({
            "hex_code": f"0x{code:02X}",
            "unicode_fallback": unicode_fallback(code),
            "sumerian_transliteration": transliteration(code),
            "glyph_name": glyph_name(code),
            "os_role": os_role(code),
        })
    spec = ROOT / "spec"
    spec.mkdir(parents=True, exist_ok=True)
    (spec / "sumscii_table.json").write_text(
        json.dumps({"encoding": "SUMSCII-8", "code_points": entries}, indent=2) + "\n",
        encoding="utf-8",
    )


def build_header():
    lines = [
        "#ifndef SUMSCII_H",
        "#define SUMSCII_H",
        "",
        "#include <stdint.h>",
        "",
        "#define SUMSCII_NUL ((uint8_t)0x00)",
        "#define SUMSCII_LF  ((uint8_t)0x0A)",
        "#define SUMSCII_CR  ((uint8_t)0x0D)",
        "#define SUMSCII_ESC ((uint8_t)0x1B)",
        "#define SUMSCII_SPACE ((uint8_t)0x20)",
        "#define SUMSCII_ZERO ((uint8_t)0x30)",
        "#define SUMSCII_NINE ((uint8_t)0x39)",
        "",
        "#define SUMSCII_CONTROL(c) ((uint8_t)(c) < 0x20)",
        "#define SUMSCII_STRUCTURAL(c) ((uint8_t)(c) >= 0x20 && (uint8_t)(c) <= 0x2F)",
        "#define SUMSCII_NUMERAL(c) ((uint8_t)(c) >= 0x30 && (uint8_t)(c) <= 0x39)",
        "#define SUMSCII_CORE(c) ((uint8_t)(c) >= 0x40 && (uint8_t)(c) <= 0xEF)",
        "#define SUMSCII_SYSTEM(c) ((uint8_t)(c) >= 0xF0)",
        "#define SUMSCII_ISSPACE(c) ((uint8_t)(c) == 0x20 || (uint8_t)(c) == 0x09)",
        "#define SUMSCII_ISDIGIT(c) SUMSCII_NUMERAL(c)",
        "#define SUMSCII_ISALPHA(c) SUMSCII_CORE(c)",
        "#define SUMSCII_ISPUNCT(c) SUMSCII_STRUCTURAL(c)",
        "",
        "/* Core EnkiOS syllabogram/logogram byte assignments. */",
        "#define SUMSCII_KI     ((uint8_t)0x40)",
        "#define SUMSCII_E2     ((uint8_t)0x41)",
        "#define SUMSCII_ME     ((uint8_t)0x42)",
        "#define SUMSCII_IM     ((uint8_t)0x43)",
        "#define SUMSCII_DINGIR ((uint8_t)0x44)",
        "#define SUMSCII_IGI    ((uint8_t)0x45)",
        "#define SUMSCII_DU     ((uint8_t)0x46)",
        "#define SUMSCII_SID    ((uint8_t)0x47)",
        "#define SUMSCII_SAR    ((uint8_t)0x48)",
        "#define SUMSCII_TIL    ((uint8_t)0x49)",
        "#define SUMSCII_NAM    ((uint8_t)0x4A)",
        "#define SUMSCII_HAL    ((uint8_t)0x4B)",
        "#define SUMSCII_URUK   ((uint8_t)0x4C)",
        "#define SUMSCII_LUGAL  ((uint8_t)0x4D)",
        "",
        "#endif",
        "",
    ]
    include = ROOT / "include"
    include.mkdir(parents=True, exist_ok=True)
    (include / "sumscii.h").write_text("\n".join(lines), encoding="utf-8")


def glyph_bytes(code):
    # Deterministic cuneiform-inspired wedge pattern. It contains no ASCII
    # Latin/decimal glyph rendering; each code point gets a unique 8x16 bitmap.
    rows = []
    seed = (code * 73 + 29) & 0xFF
    for y in range(16):
        row = 0
        phase = ((seed + y * 17) ^ (code * 11)) & 0xFF
        for x in range(8):
            if (phase >> x) & 1:
                row |= 1 << (7 - x)
        # Wedge rails and a code-specific central wedge.
        if y < 2:
            row |= 0x81
        if y >= 14:
            row |= 0x81
        if y % 4 == 0:
            row |= 0x3C
        center = 3 + (code % 5)
        if abs(y - 8) <= 2:
            row |= 1 << (7 - center)
        rows.append(row)
    return bytes(rows)


def build_font():
    # PSF2 header: magic, version, header size, flags, glyph count,
    # bytes per glyph, height, width.
    header = struct.pack("<I I I I I I I I",
                         0x864AB572, 0, 32, 0, 256, 16, 16, 8)
    glyphs = bytearray(header)
    for code in range(256):
        glyphs.extend(glyph_bytes(code))
    fonts = ROOT / "fonts"
    fonts.mkdir(parents=True, exist_ok=True)
    (fonts / "sumscii-8x16.psf").write_bytes(glyphs)


def build_keymap():
    keymap = [
        "# EnkiOS SUMSCII console keymap",
        "charset \"iso-8859-1\"",
        "keymaps 0-127",
    ]
    # QWERTY row 1 uses 0x40-0x4A, row 2 uses 0x50-0x5A.
    mappings = [
        (2, 0x30), (3, 0x31), (4, 0x32), (5, 0x33), (6, 0x34),
        (7, 0x35), (8, 0x36), (9, 0x37), (10, 0x38), (11, 0x39),
        (16, 0x40), (17, 0x41), (18, 0x42), (19, 0x43), (20, 0x44),
        (21, 0x45), (22, 0x46), (23, 0x47), (24, 0x48), (25, 0x49),
        (30, 0x50), (31, 0x51), (32, 0x52), (33, 0x53), (34, 0x54),
        (35, 0x55), (36, 0x56), (37, 0x57), (38, 0x58), (39, 0x59),
        (44, 0x60), (45, 0x61), (46, 0x62), (47, 0x63), (48, 0x64),
        (49, 0x65), (50, 0x66), (51, 0x67), (52, 0x68),
        (57, 0x20),
        (28, 0x0A),
        (14, 0x08),
    ]
    for scancode, byte in mappings:
        keymap.append(f"keycode {scancode} =  U+{byte:04X}")
    keymaps = ROOT / "keymaps"
    keymaps.mkdir(parents=True, exist_ok=True)
    (keymaps / "sumscii.map").write_text("\n".join(keymap) + "\n", encoding="utf-8")


if __name__ == "__main__":
    build_table()
    build_header()
    build_font()
    build_keymap()
