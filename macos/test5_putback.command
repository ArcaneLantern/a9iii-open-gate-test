#!/bin/bash
# A9 III (firmware 4.00): put back test5 (P6). A cold boot does the same, and is needed before test6.
# UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock; so does a restart of the camera core. The power switch is expected to do the same, but that is not confirmed on an A9 III.
VERSION="0.5"
printf '\033]0;%s\007' "A9 III open gate test5 putback - kit $VERSION"
echo "==== A9 III open gate test5 putback, kit $VERSION: a9m3_apply.py putback-test5 (3c2b59219a24); P6 921861ca ===="
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply putback-test5 "$@"
rc=$?
echo "(A9 III open gate test5 putback, kit $VERSION, finished)"
exit $rc
