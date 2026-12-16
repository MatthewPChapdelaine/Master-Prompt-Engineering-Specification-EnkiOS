#!/usr/bin/env python3
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main():
    shell = ROOT / "build" / "userspace" / "uruk-sh"
    result = subprocess.run([str(shell)],
                            input=bytes([0x45]) + b"\n" + bytes([0x4B]) + b"\n",
                            stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE,
                            check=True)
    assert bytes([0x45]) in result.stdout
    assert b"\n" in result.stdout
    assert result.stdout.count(bytes([0x4D, 0x20, 0x41, 0x20])) == 2
    for ascii_text in (b"IGI", b"igi", b"HAL", b"hal", b"URUK", b"uruk"):
        assert ascii_text not in result.stdout
    print("Userspace verification passed: shell binary executed and emitted SUMSCII bytes.")


if __name__ == "__main__":
    main()
