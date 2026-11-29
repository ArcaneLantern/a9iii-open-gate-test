#!/bin/bash
# A9 III (firmware 4.00): THE OPEN GATE (after test0; cold boot, SteadyShot OFF): the read-only check, then L5, L16, L19, I19, S16, all in ONE USB session. True 3840x2560 XAVC HS / S / S-I 4K at 23.98p (25p PAL), the rear screen at 3:2. 29.97p is NOT set up (see open_gate_apply_rate30).
# UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock; so does a restart of the camera core. The power switch is expected to do the same, but that is not confirmed on an A9 III.
VERSION="0.1"
printf '\033]0;%s\007' "A9 III open gate apply - kit $VERSION"
echo "==== A9 III open gate apply, kit $VERSION: a9m3_apply.py apply (c569dfa376d6); check a9a0db81 L5 cd35e37e L16 569fe019 L19 51106a70 I19 cef8a746 S16 d0a94843 ===="
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply apply "$@"
rc=$?
echo "(A9 III open gate apply, kit $VERSION, finished)"
exit $rc
