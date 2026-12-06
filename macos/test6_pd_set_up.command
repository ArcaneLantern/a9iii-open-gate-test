#!/bin/bash
# A9 III (firmware 4.00): TEST 6 (kit 0.4, run on 2026-12-06: it held and recorded, purple, with breaks; cold boot, SteadyShot OFF): test3 (the tables, stock picture records) with 0x5002's own phase-detect set-up: its stream-1 rows (3 / 4 / 224) and both phase-detect layouts byte for byte. EXPECTED in Movie: test3's picture (16:9 moved up about 9%). Say whether the colour is still purple and whether autofocus works. Record 2 s; the closing dump then reads the text log. A restart: send the dump.
# UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock; so does a restart of the camera core. The power switch is expected to do the same, but that is not confirmed on an A9 III.
VERSION="0.5"
printf '\033]0;%s\007' "A9 III open gate test6 pd set up - kit $VERSION"
echo "==== A9 III open gate test6 pd set up, kit $VERSION: a9m3_apply.py test6 --movie-check (3c2b59219a24); check 105a68bb D5 ea46d614 ===="
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply test6 --movie-check "$@"
rc=$?
echo "(A9 III open gate test6 pd set up, kit $VERSION, finished)"
exit $rc
