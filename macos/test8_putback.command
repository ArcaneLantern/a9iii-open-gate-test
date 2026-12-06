#!/bin/bash
# A9 III (firmware 4.00): put back test8 (E17, then D6). A cold boot does the same.
# UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock; so does a restart of the camera core. The power switch is expected to do the same, but that is not confirmed on an A9 III.
VERSION="0.5"
printf '\033]0;%s\007' "A9 III open gate test8 putback - kit $VERSION"
echo "==== A9 III open gate test8 putback, kit $VERSION: a9m3_apply.py putback-test8 (3c2b59219a24); E17 f87819bd D6 bb98735a ===="
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply putback-test8 "$@"
rc=$?
echo "(A9 III open gate test8 putback, kit $VERSION, finished)"
exit $rc
