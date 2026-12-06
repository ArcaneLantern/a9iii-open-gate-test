#!/bin/bash
# A9 III (firmware 4.00): TEST 9 (kit 0.5, only if test8 showed no breaks; cold boot, SteadyShot OFF): the tall stage: T5 (picture records for 4,020 rows), E16 (test8's front-end list) and G16 (the front end passes 4,020 rows), then the same power-switch cycle before Movie. EXPECTED: the stock 16:9 framing over the whole frame, no band, and REC WORKS. 24p / 25p only. Record 2 s; the closing dump follows.
# UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock; so does a restart of the camera core. The power switch is expected to do the same, but that is not confirmed on an A9 III.
VERSION="0.5"
printf '\033]0;%s\007' "A9 III open gate test9 tall stage - kit $VERSION"
echo "==== A9 III open gate test9 tall stage, kit $VERSION: a9m3_apply.py test9 --movie-check (3c2b59219a24); check 105a68bb T5 5515805e E16 8eb93378 G16 f277a8d5 ===="
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply test9 --movie-check "$@"
rc=$?
echo "(A9 III open gate test9 tall stage, kit $VERSION, finished)"
exit $rc
