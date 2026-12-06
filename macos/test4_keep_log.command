#!/bin/bash
# A9 III (firmware 4.00): TEST 4 WITH KEEP-LOG (test4 restarted the camera on 2026-12-05; after test5 and test6, cold boot first, SteadyShot OFF): the read-only check, then K16 (one byte of the camera core's memory: its two forced restarts off, so that its text log survives), then test4's Q5. If the camera core refuses the mode the camera does NOT restart: expect a frozen, glitching or black view in Movie. Leave it as it is, replug for the closing dump (it reads the log), then TAKE THE BATTERY OUT for 10 seconds: the camera does not recover by itself.
# UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). Every power-on returns it to stock: the power switch, a battery pull or a restart of the camera core (kit 0.5: each restores the camera from its warm-boot image).
VERSION="0.6"
printf '\033]0;%s\007' "A9 III open gate test4 keep log - kit $VERSION"
echo "==== A9 III open gate test4 keep log, kit $VERSION: a9m3_apply.py test4 --keep-log --movie-check (1925064ecbcc); check 105a68bb Q5 af1a162d ===="
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply test4 --keep-log --movie-check "$@"
rc=$?
echo "(A9 III open gate test4 keep log, kit $VERSION, finished)"
exit $rc
