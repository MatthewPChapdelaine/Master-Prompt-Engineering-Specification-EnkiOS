#!/usr/bin/env python3
from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"


def main():
    image_dir = BUILD / "enkios"
    image_dir.mkdir(parents=True, exist_ok=True)
    for source in (ROOT / "kernel" / "limine.conf",
                   ROOT / "fonts" / "sumscii-8x16.psf",
                   ROOT / "keymaps" / "sumscii.map"):
        if source.exists():
            shutil.copy2(source, image_dir / source.name)
    manifest = image_dir / "manifest.txt"
    manifest.write_text(
        "EnkiOS build manifest\n"
        "kernel=vmlinuz-enkiOS (build target not available in this workspace)\n"
        "initramfs=initramfs-enkiOS.img (build target not available in this workspace)\n"
        "encoding=SUMSCII-8\n",
        encoding="utf-8",
    )
    print(f"Phase 5 staging directory prepared: {image_dir}")


if __name__ == "__main__":
    main()
