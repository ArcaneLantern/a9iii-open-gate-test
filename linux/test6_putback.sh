#!/bin/bash
# A9 III (firmware 4.00): put back test6 (D6). A cold boot does the same.
# UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). Every power-on returns it to stock: the power switch, a battery pull or a restart of the camera core (kit 0.5: each restores the camera from its warm-boot image).
VERSION="0.6"
printf '\033]0;%s\007' "A9 III open gate test6 putback - kit $VERSION"
echo "==== A9 III open gate test6 putback, kit $VERSION: a9m3_apply.py putback-test6 (1925064ecbcc); D6 bb98735a ===="
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply putback-test6 "$@"
rc=$?
echo "(A9 III open gate test6 putback, kit $VERSION, finished)"
exit $rc
