#!/bin/bash
# A9 III (firmware 4.00): TEST 4 (kit 0.3, run on 2026-12-05: it restarted like test1; cold boot, SteadyShot OFF): all of L5 plus the timing rows' second pair in 0x5002's form (the 60 Hz and 50 Hz timing tables). EXPECTED in Movie if the camera core takes it: the whole 3:2 sensor squeezed into the 16:9 view. Record 2 s; the closing dump reads the FW: lines. A restart: send the dump.
# UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). Every power-on returns it to stock: the power switch, a battery pull or a restart of the camera core (kit 0.5: each restores the camera from its warm-boot image).
VERSION="0.6"
printf '\033]0;%s\007' "A9 III open gate test4 timing pair - kit $VERSION"
echo "==== A9 III open gate test4 timing pair, kit $VERSION: a9m3_apply.py test4 --movie-check (1925064ecbcc); check 105a68bb Q5 af1a162d ===="
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply test4 --movie-check "$@"
rc=$?
echo "(A9 III open gate test4 timing pair, kit $VERSION, finished)"
exit $rc
