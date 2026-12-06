#!/bin/bash
# A9 III (firmware 4.00): TEST 2 (optional; cold boot, SteadyShot OFF): only the real-rows sensor step R5. In Movie: a 16:9 picture, no purple/black band, no restart? Then one read-only session. Put back with open_gate_putback_real_rows.
# UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock; so does a restart of the camera core. The power switch is expected to do the same, but that is not confirmed on an A9 III.
VERSION="0.4"
printf '\033]0;%s\007' "A9 III open gate test2 real rows only - kit $VERSION"
echo "==== A9 III open gate test2 real rows only, kit $VERSION: a9m3_apply.py test2 --movie-check (0e3fddb17120); check 105a68bb R5 c2541590 ===="
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply test2 --movie-check "$@"
rc=$?
echo "(A9 III open gate test2 real rows only, kit $VERSION, finished)"
exit $rc
