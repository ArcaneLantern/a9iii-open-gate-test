#!/bin/bash
# A9 III (firmware 4.00): TEST 2 (optional; cold boot, SteadyShot OFF): only the real-rows sensor step R5. In Movie: a 16:9 picture, no purple/black band, no restart? Then one read-only session. Put back with open_gate_putback_real_rows.
# UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). Every power-on returns it to stock: the power switch, a battery pull or a restart of the camera core (kit 0.5: each restores the camera from its warm-boot image).
VERSION="0.7"
printf '\033]0;%s\007' "A9 III open gate test2 real rows only - kit $VERSION"
echo "==== A9 III open gate test2 real rows only, kit $VERSION: a9m3_apply.py test2 --movie-check (71e73995842a); check 105a68bb R5 a9aad878 ===="
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply test2 --movie-check "$@"
rc=$?
echo "(A9 III open gate test2 real rows only, kit $VERSION, finished)"
exit $rc
