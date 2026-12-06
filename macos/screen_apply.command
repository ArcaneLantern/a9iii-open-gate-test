#!/bin/bash
# A9 III (firmware 4.00): only the screen step S16 (the 3:2 rear screen filled, the focus frames moved), on top of an applied open gate. Sent only if the read-only check reads rear panel type 3.
# UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock; so does a restart of the camera core. The power switch is expected to do the same, but that is not confirmed on an A9 III.
VERSION="0.5"
printf '\033]0;%s\007' "A9 III open gate screen apply - kit $VERSION"
echo "==== A9 III open gate screen apply, kit $VERSION: a9m3_apply.py screen (3c2b59219a24); check 105a68bb S16 d0a94843 ===="
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply screen "$@"
rc=$?
echo "(A9 III open gate screen apply, kit $VERSION, finished)"
exit $rc
