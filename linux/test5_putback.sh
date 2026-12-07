#!/bin/bash
# A9 III (firmware 4.00): put back test5 (P6). A cold boot does the same, and is needed before test6.
# UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). Every power-on returns it to stock: the power switch, a battery pull or a restart of the camera core (kit 0.5: each restores the camera from its warm-boot image).
VERSION="0.7"
printf '\033]0;%s\007' "A9 III open gate test5 putback - kit $VERSION"
echo "==== A9 III open gate test5 putback, kit $VERSION: a9m3_apply.py putback-test5 (71e73995842a); P6 921861ca ===="
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply putback-test5 "$@"
rc=$?
echo "(A9 III open gate test5 putback, kit $VERSION, finished)"
exit $rc
