#!/bin/bash
# A9 III (firmware 4.00): TEST 1 (optional; cold boot, SteadyShot OFF): only the sensor step L5 (full-height read-out, squeezed). In Movie: the whole sensor squeezed into the 16:9 view, no purple/black band, no restart? Then one read-only session. Put back with open_gate_putback.
# UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). Every power-on returns it to stock: the power switch, a battery pull or a restart of the camera core (kit 0.5: each restores the camera from its warm-boot image).
VERSION="0.7"
printf '\033]0;%s\007' "A9 III open gate test1 sensor only - kit $VERSION"
echo "==== A9 III open gate test1 sensor only, kit $VERSION: a9m3_apply.py test1 --movie-check (71e73995842a); check 105a68bb L5 511d7718 ===="
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply test1 --movie-check "$@"
rc=$?
echo "(A9 III open gate test1 sensor only, kit $VERSION, finished)"
exit $rc
