#!/bin/bash
# A9 III (firmware 4.00): put back keep-log (K17): the camera core's forced restarts on again. A battery pull does the same, and is what a keep-log run asks for anyway.
# UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). Every power-on returns it to stock: the power switch, a battery pull or a restart of the camera core (kit 0.5: each restores the camera from its warm-boot image).
VERSION="0.6"
printf '\033]0;%s\007' "A9 III open gate keep log putback - kit $VERSION"
echo "==== A9 III open gate keep log putback, kit $VERSION: a9m3_apply.py keeplog-putback (1925064ecbcc); K17 a4c3ea5e ===="
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply keeplog-putback "$@"
rc=$?
echo "(A9 III open gate keep log putback, kit $VERSION, finished)"
exit $rc
