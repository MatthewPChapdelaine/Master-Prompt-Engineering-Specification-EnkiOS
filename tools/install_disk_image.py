#!/usr/bin/env python3
import argparse
import fcntl
import json
import os
from pathlib import Path
import shutil
import stat
import struct
import subprocess
import sys

from buildroot_disk_image import relocate_backup_gpt, verify_disk_image


BLKGETSIZE64 = 0x80081272
BLOCK_DEVICE_ROOT = Path("/dev")
IMAGE_DEFAULT = Path(__file__).resolve().parents[1] / "build" / "enkios-disk.img"


def lsblk_tree(device, inverse=False):
    command = [
        "lsblk",
        "--json",
        "--paths",
        "--output",
        "PATH,TYPE,MOUNTPOINTS",
    ]
    if inverse:
        command.append("--inverse")
    command.append(str(device))
    result = subprocess.run(command, check=True, capture_output=True, text=True)
    return json.loads(result.stdout)["blockdevices"]


def walk_nodes(nodes):
    for node in nodes:
        yield node
        yield from walk_nodes(node.get("children") or [])


def validate_target(target):
    if not target.is_absolute() or target.parent != BLOCK_DEVICE_ROOT:
        raise ValueError("Target must be a direct /dev disk path such as /dev/sda")
    if target.is_symlink():
        raise ValueError("Target must not be a symlink; use its direct /dev path")

    canonical = target.resolve(strict=True)
    if not stat.S_ISBLK(canonical.stat().st_mode):
        raise ValueError(f"Target is not a block device: {target}")

    target_nodes = lsblk_tree(canonical)
    if len(target_nodes) != 1 or target_nodes[0].get("type") != "disk":
        raise ValueError("Target must be a whole disk, not a partition or device mapper")
    mounted = [
        node.get("path", node.get("name", "unknown"))
        for node in walk_nodes(target_nodes)
        if any(node.get("mountpoints") or [])
    ]
    if mounted:
        raise ValueError(
            "Target or one of its partitions is mounted: " + ", ".join(mounted)
        )

    if shutil.which("findmnt") is None:
        raise RuntimeError("findmnt is required to protect the running system disk")
    root_source = subprocess.run(
        ["findmnt", "--noheadings", "--output", "SOURCE", "--target", "/"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip().split("[", 1)[0]
    if root_source.startswith("/dev/"):
        root_nodes = lsblk_tree(Path(root_source), inverse=True)
        root_devices = {
            Path(node["path"]).resolve()
            for node in walk_nodes(root_nodes)
            if node.get("path")
        }
        if canonical in root_devices:
            raise ValueError("Refusing to overwrite the disk containing the running system")
    return canonical


def device_capacity(device):
    with device.open("rb", buffering=0) as target:
        capacity = bytearray(8)
        fcntl.ioctl(target.fileno(), BLKGETSIZE64, capacity, True)
    return struct.unpack("<Q", capacity)[0]


def write_image(image, target, capacity):
    image_size = image.stat().st_size
    if image_size > capacity:
        raise ValueError(
            f"Image ({image_size} bytes) is larger than target ({capacity} bytes)"
        )
    with image.open("rb") as source, target.open("r+b", buffering=0) as destination:
        while chunk := source.read(4 * 1024 * 1024):
            remaining = memoryview(chunk)
            while remaining:
                written = destination.write(remaining)
                if written is None or written == 0:
                    raise OSError("Short write while installing the disk image")
                remaining = remaining[written:]
        os.fsync(destination.fileno())
    relocate_backup_gpt(target, capacity)
    with target.open("r+b", buffering=0) as destination:
        fcntl.ioctl(destination.fileno(), 0x1261)


def main():
    parser = argparse.ArgumentParser(
        description="Install EnkiOS by writing its persistent disk image to a drive"
    )
    parser.add_argument("--target", required=True, help="whole disk to erase, e.g. /dev/sda")
    parser.add_argument("--image", type=Path, default=IMAGE_DEFAULT)
    args = parser.parse_args()

    if os.geteuid() != 0:
        raise SystemExit("Run this installer as root so it can write the target device.")
    if not sys.stdin.isatty():
        raise SystemExit("A terminal is required for the destructive confirmation prompt.")

    image = args.image.resolve(strict=True)
    verify_disk_image(image)
    target = validate_target(Path(args.target))
    capacity = device_capacity(target)
    if image.stat().st_size > capacity:
        raise SystemExit(
            f"Image ({image.stat().st_size} bytes) is larger than target "
            f"({capacity} bytes)."
        )

    print(f"WARNING: every byte on {target} will be overwritten.")
    print("Back up the drive and unmount all of its partitions before continuing.")
    confirmation = input(f"Type ERASE {target} to continue: ")
    if confirmation != f"ERASE {target}":
        raise SystemExit("Installation cancelled; the target was not written.")

    write_image(image, target, capacity)
    print(f"EnkiOS disk image written to {target}. Boot it using UEFI.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as error:
        print(f"EnkiOS installation failed: {error}", file=sys.stderr)
        raise SystemExit(1)
