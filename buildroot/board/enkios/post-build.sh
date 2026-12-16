#!/bin/sh
set -eu

target_dir=${1:?Buildroot target directory is required}
userspace_dir=${ENKIOS_USERSPACE_DIR:?ENKIOS_USERSPACE_DIR is required}
repo_root=$(CDPATH= cd -- "$(dirname "$0")/../../.." && pwd)

install -D -m 0755 "$userspace_dir/uruk-sh" "$target_dir/usr/bin/uruk-sh"
install -D -m 0755 "$userspace_dir/sumutils" "$target_dir/usr/bin/sumutils"
install -D -m 0644 "$repo_root/fonts/sumscii-8x16.psf" \
    "$target_dir/usr/share/enkios/sumscii-8x16.psf"
install -D -m 0644 "$repo_root/keymaps/sumscii.map" \
    "$target_dir/usr/share/enkios/sumscii.map"

if ! grep -q '^ttyS0::respawn:' "$target_dir/etc/inittab"; then
    printf '\nttyS0::respawn:/sbin/getty -L ttyS0 115200 vt100\n' \
        >> "$target_dir/etc/inittab"
fi
