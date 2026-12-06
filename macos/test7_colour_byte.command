#!/bin/bash
# A9 III (firmware 4.00): TEST 7 (kit 0.5, run it first; cold boot, SteadyShot OFF): test6 plus ONE byte of the sensor setting, sensor register 0x35 in its 4K form (the form the 4K front-end list is set for): the colour lead. EXPECTED in Movie: test6's picture, horizontal breaks included. Say whether the COLOUR is now normal. Record 2 s; the closing dump follows.
# UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock; so does a restart of the camera core. The power switch is expected to do the same, but that is not confirmed on an A9 III.
VERSION="0.5"
printf '\033]0;%s\007' "A9 III open gate test7 colour byte - kit $VERSION"
echo "==== A9 III open gate test7 colour byte, kit $VERSION: a9m3_apply.py test7 --movie-check (3c2b59219a24); check 105a68bb H5 099737e0 ===="
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply test7 --movie-check "$@"
rc=$?
echo "(A9 III open gate test7 colour byte, kit $VERSION, finished)"
exit $rc
