#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
# Build the A9 III read-only state probe (a9m3state.c; v2 since kit 0.12). usage: build_a9m3_state.sh [<out file>]
# Same pinned flags as build_a9m3.sh; linked against the A9 III 4.00 libsencore.so for its three imports.
set -e
H="$(cd "$(dirname "$0")" && pwd)"
SEN="$H/../../../work/extracted/a9m3_400/0700_part_image/dev/nflasha15/lib/libsencore.so"
OUT="${1:-$H/libJit_a9m3_state.so}"
cd "$H"
../../../work/venv_zig/Scripts/python.exe -m ziglang cc -target aarch64-linux-gnu -std=gnu11 -O1 -Wall -Wextra -Werror -fPIC -shared -nostdlib -ffreestanding \
  -fno-stack-protector -fno-builtin -fno-asynchronous-unwind-tables -Wl,-soname,libJit.so -Wl,--no-undefined -Wl,-z,now -g0 -s -Wl,-z,max-page-size=4096 \
  a9m3state.c "$SEN" -o "$OUT"
echo "$(sha256sum "$OUT" | cut -d' ' -f1) $(stat -c %s "$OUT") state"
