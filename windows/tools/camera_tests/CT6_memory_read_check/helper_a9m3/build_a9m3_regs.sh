#!/bin/bash
# Build the A9 III kit 0.7 read-only register probe (a9m3regs.c). usage: build_a9m3_regs.sh [<out file>]
# Same pinned flags as build_a9m3.sh; linked against the A9 III 4.00 libsencore.so for its three imports.
set -e
H="$(cd "$(dirname "$0")" && pwd)"
SEN="$H/../../../work/extracted/a9m3_400/0700_part_image/dev/nflasha15/lib/libsencore.so"
OUT="${1:-$H/libJit_a9m3_regs.so}"
cd "$H"
../../../work/venv_zig/Scripts/python.exe -m ziglang cc -target aarch64-linux-gnu -std=gnu11 -O1 -Wall -Wextra -Werror -fPIC -shared -nostdlib -ffreestanding \
  -fno-stack-protector -fno-builtin -fno-asynchronous-unwind-tables -Wl,-soname,libJit.so -Wl,--no-undefined -Wl,-z,now -g0 -s -Wl,-z,max-page-size=4096 \
  a9m3regs.c "$SEN" -o "$OUT"
echo "$(sha256sum "$OUT" | cut -d' ' -f1) $(stat -c %s "$OUT") regs"
