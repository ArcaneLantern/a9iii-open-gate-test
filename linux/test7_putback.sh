#!/bin/bash
# A9 III (firmware 4.00): put back test7 (H6). A cold boot does the same, and is needed before test8.
# UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock; so does a restart of the camera core. The power switch is expected to do the same, but that is not confirmed on an A9 III.
VERSION="0.5"
printf '\033]0;%s\007' "A9 III open gate test7 putback - kit $VERSION"
echo "==== A9 III open gate test7 putback, kit $VERSION: a9m3_apply.py putback-test7 (3c2b59219a24); H6 530268d8 ===="
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply putback-test7 "$@"
rc=$?
echo "(A9 III open gate test7 putback, kit $VERSION, finished)"
exit $rc
