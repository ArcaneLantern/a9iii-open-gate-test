#!/bin/bash
# A9 III (firmware 4.00): THE OPEN GATE (after test0; cold boot, SteadyShot OFF): the read-only check, then L5, L16, L19, I19, S16, all in ONE USB session. True 3840x2560 XAVC HS / S / S-I 4K at 23.98p (25p PAL), the rear screen at 3:2. 29.97p is NOT set up (see open_gate_apply_rate30).
# UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). Every power-on returns it to stock: the power switch, a battery pull or a restart of the camera core (kit 0.5: each restores the camera from its warm-boot image).
VERSION="0.6"
printf '\033]0;%s\007' "A9 III open gate apply - kit $VERSION"
echo "==== A9 III open gate apply, kit $VERSION: a9m3_apply.py apply (1925064ecbcc); check 105a68bb L5 511d7718 L16 569fe019 L19 51106a70 I19 cef8a746 S16 d0a94843 ===="
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply apply "$@"
rc=$?
echo "(A9 III open gate apply, kit $VERSION, finished)"
exit $rc
