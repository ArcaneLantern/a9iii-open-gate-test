#!/bin/bash
# A9 III (firmware 4.00): TEST 1 (optional; cold boot, SteadyShot OFF): only the sensor step L5 (full-height read-out, squeezed). In Movie: the whole sensor squeezed into the 16:9 view, no purple/black band, no restart? Then one read-only session. Put back with open_gate_putback.
# UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock; so does a restart of the camera core. The power switch is expected to do the same, but that is not confirmed on an A9 III.
VERSION="0.3"
printf '\033]0;%s\007' "A9 III open gate test1 sensor only - kit $VERSION"
echo "==== A9 III open gate test1 sensor only, kit $VERSION: a9m3_apply.py test1 --movie-check (175330b627c1); check 105a68bb L5 ebe25d2c ===="
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply test1 --movie-check "$@"
rc=$?
echo "(A9 III open gate test1 sensor only, kit $VERSION, finished)"
exit $rc
