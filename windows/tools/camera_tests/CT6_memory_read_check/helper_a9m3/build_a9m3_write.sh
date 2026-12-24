#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
# Build the A9 III 4.00 write libraries from the A7 IV helper's source (helper/readcheck.c), with this build's tables and constants
# (A9 III port, 2026-11-30; made from helper_a7r5/build_a7r5_write.sh). Run gen_a9m3_write.py first.
# usage: build_a9m3_write.sh        (writes libJit_a9m3_<step>.so into this folder and prints SHA-256, size, step)
# Flags are those of helper/rebuild.sh. Differences from an A7 IV build: the headers of gen_a9m3_write.py, the A9 III 4.00 libsencore.so to
# link against, and these constants (evidence/a9m3/helper_constants.json, modding/A9M3_PORT_DMM_SIZE.md):
#   level 5/6   IMAGER 0x19555cc (the getter 0xa0f008 returns it; the A1 II's 0xa0b200 / 0x1790350), drive-parameter pointer at control
#            +0x6bc (the constructor caller 0xa1195c builds the object in place at +0x6c4 and stores its pointer at 0xa11b84), stored record
#            0x170 bytes (0xa134e6, the A1 II's). The headers set MULTI_REC: two stored records (0x820, 0x8c0), each in an NTSC and a PAL
#            variant; every sensor step lists the same record offsets (gen_a9m3_write.py; 24 before kit 0.3, 28 in kit 0.3) and (kit 0.4)
#            every other sensor step's table sites as guards (-DSITE_GUARDS from the header: they must be stock, never written).
#   level 19/20  av-cam.bin at physical 0x401000000 (kemco.txt: memrsv=0x01000000@0x401000000:ex)
# Steps: L = open gate (5/6 sensor side ogsq_a9m3_v1, 16/17 output size, 19/20 encoder side with the MP4 header heights), R5/R6 = the
# real-rows sensor step, B5/B6 = the band diagnostic (test0), F5/F6 = test3 (fhtab_a9m3_v1: L5's tables and stored records with the stock
# picture records and phase-detect layouts, kit 0.3), Q5/Q6 = test4 (ogsqt_a9m3_v1: L5 plus the timing rows' second pair, kit 0.3),
# P5/P6 = test5 (ogsqspd_a9m3_v1: L5 with the 4K's own phase-detect layouts, kit 0.4), D5/D6 = test6 (fhpd_a9m3_v1: test3 with 0x5002's
# own phase-detect set-up, kit 0.4), N19 = the encoder side without the header heights, I = XAVC S-I 4K (19/20),
# M = the encoder side with 29.97p as well (19/20, in L19's place), J = XAVC S-I 4K with 29.97p as well (19/20, in I19's place), S = the
# screen words for the 3:2 rear panel (16/17, lcdfill_a9m3_v1), K16/K17 = keep the log (16/17, keeplog_a9m3_v1: debug byte 0x1b03136
# 0x00 -> 0x40, the camera core's two forced exceptions skipped, kit 0.4 option). Kit 0.5: H5/H6 = test7 (fhpd35_a9m3_v1: test6 plus
# register-matrix row 20, column 7 0x80 -> 0x00), T5/T6 = test9's sensor step (ogstage_a9m3_v1: the tall stage), E16/E17 = the 4K DFE
# register list at full-height values in the image's copy (dfelist_a9m3_v2), G16/G17 = DFECore table D rows 18 / 19 and their RAM copies (dfecore_a9m3_v1). M20 puts back L19's and N19's state too, J20 I19's (their sites are M19's /
# J19's with the same bytes). No bottom-band design (no T5) on this body, no raw-write-buffer step (the stock buffer holds the 4,020-row
# stage), no resize-override step (this body has no override) and no C-key routine.
# Kit 0.11: C16 / X16 = the Movie closing record set (mode code 0x6f) grown to 44 records, switched on by one word written last
# (recset4k_a9m3_v1 = the control with the 4K list's own values, recsettall_a9m3_v1 = the full-height values for test16 with D5).
# Level 16 only: their headers define WORDS_UNDO_REVERSE and carry the design's build id; put back = switch the camera off.
# Kit 0.12: Y5/Y6 = test19's sensor step (fhaf_a9m3_v1: test3's tables with stream-1 3 / 6 / 678); A16 / Z16 / O16 = Movie's two START record
# sets, which the camera core sends with every frame (startset4k_a9m3_v1 = the control with the 4K list's own values, startsetfull_a9m3_v1 = the
# values for 114 blocks and the two picture records, after D5; startsetaf_a9m3_v1 = the same and the two autofocus layouts, after Y5). Level 16
# only, as C16 / X16, which kit 0.12 withdraws (their record set is the RELEASE at the end of Movie).
# Kit 0.14: T16 / Y16 = Z16 / O16 with the picture records, table D rows, fit ratio and window for the WHOLE 3:2 picture (startsettall_a9m3_v1 after
# D5, startsettallaf_a9m3_v1 after Y5); F16 / J16 = the same with a 5824x3840 first scaler (startset57_a9m3_v1, startset57af_a9m3_v1); P16 = the
# 5760x3840 output planes (og57cp_a9m3_v1); K19 / K20 = the 5.7K encoder side (ogfile57r300m1_a9m3_v4).
set -e
H="$(cd "$(dirname "$0")" && pwd)"
SEN="$H/../../../work/extracted/a9m3_400/0700_part_image/dev/nflasha15/lib/libsencore.so"
cd "$H/../helper"
CC=(../../../work/venv_zig/Scripts/python.exe -m ziglang cc -target aarch64-linux-gnu -std=gnu11 -O1 -Wall -Wextra -Werror -fPIC -shared -nostdlib -ffreestanding
    -fno-stack-protector -fno-builtin -fno-asynchronous-unwind-tables -Wl,-soname,libJit.so -Wl,--no-undefined -Wl,-z,now -g0 -s -Wl,-z,max-page-size=4096)
SENSOR=(-DIMAGER=0x19555ccUL -DCTRL_DRVPARAM=0x6bcU -DREC=0x170U)
for L in 5 6; do
  for PAIR in L:ogsq_a9m3_v1 R:ogh2560_a9m3_v1 B:fhband_a9m3_v1 F:fhtab_a9m3_v1 Q:ogsqt_a9m3_v1 P:ogsqspd_a9m3_v1 D:fhpd_a9m3_v1 H:fhpd35_a9m3_v1 T:ogstage_a9m3_v1; do
    S="${PAIR%%:*}"; D="${PAIR##*:}"
    "${CC[@]}" -DLEVEL=$L "-DSITES_H=\"expected_sites_$D.h\"" "-DDESIGN_LABEL=\"$D\"" "${SENSOR[@]}" readcheck.c "$SEN" -o "$H/libJit_a9m3_$S$L.so"
  done
  # kit 0.12: the label carries the design's build id (emu_a9m3_write.py compares the printed line with the design file)
  "${CC[@]}" -DLEVEL=$L '-DSITES_H="expected_sites_fhaf_a9m3_v1.h"' '-DDESIGN_LABEL="fhaf_a9m3_v1 (build cf47281d15efa9b7d67a6a05292d8fb5)"' "${SENSOR[@]}" readcheck.c "$SEN" -o "$H/libJit_a9m3_Y$L.so"
done
for L in 16 17; do
  "${CC[@]}" -DLEVEL=$L '-DWORDS_H="expected_words_outsz2560_a9m3_v1.h"' readcheck.c "$SEN" -o "$H/libJit_a9m3_L$L.so"
  "${CC[@]}" -DLEVEL=$L '-DWORDS_H="expected_words_lcdfill_a9m3_v1.h"' readcheck.c "$SEN" -o "$H/libJit_a9m3_S$L.so"
  "${CC[@]}" -DLEVEL=$L '-DWORDS_H="expected_words_keeplog_a9m3_v1.h"' readcheck.c "$SEN" -o "$H/libJit_a9m3_K$L.so"
  # kit 0.13: keep-log without the saved byte (K16 is no longer sent; K17 clears a byte that a camera kept)
  "${CC[@]}" -DLEVEL=$L '-DWORDS_H="expected_words_keeplog_a9m3_v2.h"' readcheck.c "$SEN" -o "$H/libJit_a9m3_N$L.so"
  "${CC[@]}" -DLEVEL=$L '-DWORDS_H="expected_words_dfelist_a9m3_v2.h"' readcheck.c "$SEN" -o "$H/libJit_a9m3_E$L.so"
  "${CC[@]}" -DLEVEL=$L '-DWORDS_H="expected_words_dfecore_a9m3_v1.h"' readcheck.c "$SEN" -o "$H/libJit_a9m3_G$L.so"
done
for L in 19 20; do
  "${CC[@]}" -DLEVEL=$L '-DMP_H="expected_mp_ogfile2560_hs_s_a9m3_v2.h"' -DAVCAM_PHYS=0x401000000UL readcheck.c -o "$H/libJit_a9m3_L$L.so"
  "${CC[@]}" -DLEVEL=$L '-DMP_H="expected_mp_ogfilesi2560_a9m3_v1.h"' -DAVCAM_PHYS=0x401000000UL readcheck.c -o "$H/libJit_a9m3_I$L.so"
  "${CC[@]}" -DLEVEL=$L '-DMP_H="expected_mp_ogfile2560_hs_s_a9m3_v3.h"' -DAVCAM_PHYS=0x401000000UL readcheck.c -o "$H/libJit_a9m3_M$L.so"
  "${CC[@]}" -DLEVEL=$L '-DMP_H="expected_mp_ogfilesi2560_a9m3_v2.h"' -DAVCAM_PHYS=0x401000000UL readcheck.c -o "$H/libJit_a9m3_J$L.so"
done
"${CC[@]}" -DLEVEL=19 '-DMP_H="expected_mp_ogfile2560_hs_s_a9m3_v1.h"' -DAVCAM_PHYS=0x401000000UL readcheck.c -o "$H/libJit_a9m3_N19.so"
# Kit 0.6: W16 = the 4K DFE list written THROUGH THE WINDOW (a9m3win.c, a9m3win_v1, from gen_a9m3_win.py: register 0xe3000470 set to
# 0x0f810000 with guards, 11 runs of 64-byte lines, register put back). Its own source, not readcheck.c; emulated by emu_a9m3_win.py.
"${CC[@]}" -I"$H" "$H/a9m3win.c" "$SEN" -o "$H/libJit_a9m3_W16.so"
# Kit 0.8: the 4K list as a COPY in free DFE memory 0x0f82b000, switched on by the table entry 0xfd3fcc (a9m3copy.c, a9m3copy_v1,
# from gen_a9m3_copy.py; work/a9m3_w16v2/W16V2_DESIGN.md): W18 = the stock list, V18 = the tall list, U18 = the entry put back.
# Emulated by emu_a9m3_copy.py.
"${CC[@]}" -DSTEP_STOCK -I"$H" "$H/a9m3copy.c" "$SEN" -o "$H/libJit_a9m3_W18.so"
"${CC[@]}" -DSTEP_TALL -I"$H" "$H/a9m3copy.c" "$SEN" -o "$H/libJit_a9m3_V18.so"
"${CC[@]}" -DSTEP_PUTBACK -I"$H" "$H/a9m3copy.c" "$SEN" -o "$H/libJit_a9m3_U18.so"
# Kit 0.11: the record-set steps (gen_a9m3_write.py RECSET; build/build_recset_a9m3.py, work/a9m3_recset/RECSET_DESIGN.md). Emulated by
# emu_a9m3_write.py (the library) and work/a9m3_recset/emu_recset.py (the camera core's own closing code with the design applied).
"${CC[@]}" -DLEVEL=16 '-DWORDS_H="expected_words_recset4k_a9m3_v1.h"' readcheck.c "$SEN" -o "$H/libJit_a9m3_C16.so"
"${CC[@]}" -DLEVEL=16 '-DWORDS_H="expected_words_recsettall_a9m3_v1.h"' readcheck.c "$SEN" -o "$H/libJit_a9m3_X16.so"
# Kit 0.12: the start-set steps (gen_a9m3_write.py STARTSET; build/build_startset_a9m3.py, work/a9m3_startset/START_SETS.md). Emulated by
# emu_a9m3_write.py (the libraries) and work/a9m3_startset/emu_kit012.py (the libraries' result run by the camera core's own frame code).
"${CC[@]}" -DLEVEL=16 '-DWORDS_H="expected_words_startset4k_a9m3_v1.h"' readcheck.c "$SEN" -o "$H/libJit_a9m3_A16.so"
"${CC[@]}" -DLEVEL=16 '-DWORDS_H="expected_words_startsetfull_a9m3_v1.h"' readcheck.c "$SEN" -o "$H/libJit_a9m3_Z16.so"
"${CC[@]}" -DLEVEL=16 '-DWORDS_H="expected_words_startsetaf_a9m3_v1.h"' readcheck.c "$SEN" -o "$H/libJit_a9m3_O16.so"
# Kit 0.14: the whole 3:2 picture and the 5.7K state (build/build_startset_a9m3.py, build/build_og57cp_a9m3.py, build/build_og57.py). Emulated by
# emu_a9m3_write.py, emu_a9m3_startset.py (the libraries) and work/a9m3_tallstage/emu_kit014.py (their result run by the camera core's own code).
"${CC[@]}" -DLEVEL=16 '-DWORDS_H="expected_words_startsettall_a9m3_v1.h"' readcheck.c "$SEN" -o "$H/libJit_a9m3_T16.so"
"${CC[@]}" -DLEVEL=16 '-DWORDS_H="expected_words_startsettallaf_a9m3_v1.h"' readcheck.c "$SEN" -o "$H/libJit_a9m3_Y16.so"
"${CC[@]}" -DLEVEL=16 '-DWORDS_H="expected_words_startset57_a9m3_v1.h"' readcheck.c "$SEN" -o "$H/libJit_a9m3_F16.so"
"${CC[@]}" -DLEVEL=16 '-DWORDS_H="expected_words_startset57af_a9m3_v1.h"' readcheck.c "$SEN" -o "$H/libJit_a9m3_J16.so"
"${CC[@]}" -DLEVEL=16 '-DWORDS_H="expected_words_og57cp_a9m3_v1.h"' readcheck.c "$SEN" -o "$H/libJit_a9m3_P16.so"
for L in 19 20; do
  "${CC[@]}" -DLEVEL=$L '-DMP_H="expected_mp_ogfile57r300m1_a9m3_v4.h"' -DAVCAM_PHYS=0x401000000UL readcheck.c -o "$H/libJit_a9m3_K$L.so"
done
cd "$H"
for N in L5 L6 R5 R6 B5 B6 F5 F6 Q5 Q6 P5 P6 D5 D6 H5 H6 T5 T6 L16 L17 S16 S17 K16 K17 N16 N17 E16 E17 G16 G17 L19 L20 N19 I19 I20 M19 M20 J19 J20 W16 W18 V18 U18 C16 X16 Y5 Y6 A16 Z16 O16 T16 Y16 F16 J16 P16 K19 K20; do echo "$(sha256sum libJit_a9m3_$N.so | cut -d' ' -f1) $(stat -c %s libJit_a9m3_$N.so) $N"; done
