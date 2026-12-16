#!/bin/sh
set -eu

board_dir=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
rootfs_uuid=$(dumpe2fs "$BINARIES_DIR/rootfs.ext2" 2>/dev/null |
    sed -n 's/^Filesystem UUID: *\(.*\)/\1/p')
if [ -z "$rootfs_uuid" ]; then
    echo "Could not determine ext4 root filesystem UUID" >&2
    exit 1
fi

sed "s/ROOTFS_UUID/$rootfs_uuid/g" "$board_dir/grub.cfg.in" \
    > "$BINARIES_DIR/efi-part/EFI/BOOT/grub.cfg"
test -s "$BINARIES_DIR/efi-part/EFI/BOOT/bootx64.efi"
sed "s/ROOTFS_UUID/$rootfs_uuid/g" "$board_dir/genimage-efi.cfg" \
    > "$BINARIES_DIR/genimage-efi.cfg"

rm -rf "$BUILD_DIR/genimage.tmp"
mkdir -p "$BUILD_DIR/genimage.tmp"
"$HOST_DIR/bin/genimage" \
    --rootpath "$TARGET_DIR" \
    --tmppath "$BUILD_DIR/genimage.tmp" \
    --inputpath "$BINARIES_DIR" \
    --outputpath "$BINARIES_DIR" \
    --config "$BINARIES_DIR/genimage-efi.cfg"

test -s "$BINARIES_DIR/enkios-disk.img"
