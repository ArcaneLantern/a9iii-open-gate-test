#!/bin/bash
# A9 III (firmware 4.00): the open gate without the screen step: the read-only check, then L5, L16, L19, I19, all in ONE USB session (use this if the check says the rear panel is not type 3).
# UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock; so does a restart of the camera core. The power switch is expected to do the same, but that is not confirmed on an A9 III.
VERSION="0.5"
printf '\033]0;%s\007' "A9 III open gate apply no screen - kit $VERSION"
echo "==== A9 III open gate apply no screen, kit $VERSION: a9m3_apply.py apply --no-screen (3c2b59219a24); check 105a68bb L5 511d7718 L16 569fe019 L19 51106a70 I19 cef8a746 ===="
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply apply --no-screen "$@"
rc=$?
echo "(A9 III open gate apply no screen, kit $VERSION, finished)"
exit $rc
