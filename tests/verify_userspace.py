#!/usr/bin/env python3
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main():
    shell = ROOT / "build" / "userspace" / "uruk-sh"
    result = subprocess.run([str(shell)],
                            input=b"\x49\x47\x49\n\x48\x41\x4C\n",
                            stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE,
                            check=True)
    assert b"\x49\x47\x49" in result.stdout
    assert b"\n" in result.stdout
    print("Userspace verification passed: shell binary executed and emitted SUMSCII bytes.")


if __name__ == "__main__":
    main()
