#!/bin/bash
# A9 III (firmware 4.00): put back test0 (B6). After any other test use its own put back, open_gate_putback or a cold boot.
# UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). Every power-on returns it to stock: the power switch, a battery pull or a restart of the camera core (kit 0.5: each restores the camera from its warm-boot image).
VERSION="0.6"
printf '\033]0;%s\007' "A9 III open gate test0 putback - kit $VERSION"
echo "==== A9 III open gate test0 putback, kit $VERSION: a9m3_apply.py putback-test0 (1925064ecbcc); B6 6a4ab9c8 ===="
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply putback-test0 "$@"
rc=$?
echo "(A9 III open gate test0 putback, kit $VERSION, finished)"
exit $rc
