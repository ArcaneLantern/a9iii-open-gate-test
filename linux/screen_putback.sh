#!/bin/bash
# A9 III (firmware 4.00): put back only the screen step (S17).
# UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock; so does a restart of the camera core. The power switch is expected to do the same, but that is not confirmed on an A9 III.
VERSION="0.4"
printf '\033]0;%s\007' "A9 III open gate screen putback - kit $VERSION"
echo "==== A9 III open gate screen putback, kit $VERSION: a9m3_apply.py screen-putback (0e3fddb17120); S17 e43a0906 ===="
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply screen-putback "$@"
rc=$?
echo "(A9 III open gate screen putback, kit $VERSION, finished)"
exit $rc
