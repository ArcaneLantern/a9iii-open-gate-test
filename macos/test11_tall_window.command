#!/bin/bash
# A9 III (firmware 4.00): TEST 11 (kit 0.6, only if test10 showed NO breaks; switch off, cold boot, SteadyShot OFF): the tall stage: T5 (picture records for 4,020 rows), W16 (test10's front-end list through the window) and G16 (the front end passes 4,020 rows). EXPECTED: the stock 16:9 framing over the whole frame, no band, and REC WORKS. 24p / 25p only. Record 2 s; the closing dump follows. Switching the camera off puts it back.
# UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). Every power-on returns it to stock: the power switch, a battery pull or a restart of the camera core (kit 0.5: each restores the camera from its warm-boot image).
VERSION="0.6"
printf '\033]0;%s\007' "A9 III open gate test11 tall window - kit $VERSION"
echo "==== A9 III open gate test11 tall window, kit $VERSION: a9m3_apply.py test11 --movie-check (1925064ecbcc); check 105a68bb T5 5515805e W16 200e530b G16 f277a8d5 ===="
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply test11 --movie-check "$@"
rc=$?
echo "(A9 III open gate test11 tall window, kit $VERSION, finished)"
exit $rc
