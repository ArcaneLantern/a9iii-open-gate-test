#!/bin/bash
# A9 III (firmware 4.00): put every step back to stock after open_gate_apply_real_rows or test2 (R6 for L6).
# UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). Every power-on returns it to stock: the power switch, a battery pull or a restart of the camera core (kit 0.5: each restores the camera from its warm-boot image).
VERSION="0.7"
printf '\033]0;%s\007' "A9 III open gate putback real rows - kit $VERSION"
echo "==== A9 III open gate putback real rows, kit $VERSION: a9m3_apply.py putback --real-rows (71e73995842a); S17 e43a0906 J20 8cac467a M20 688c2183 L17 847fcd76 R6 5590f99d ===="
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply putback --real-rows "$@"
rc=$?
echo "(A9 III open gate putback real rows, kit $VERSION, finished)"
exit $rc
