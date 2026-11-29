#!/bin/bash
# A9 III (firmware 4.00): put back test0 (B6). After any other test use its own put back, open_gate_putback or a cold boot.
# UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock; so does a restart of the camera core. The power switch is expected to do the same, but that is not confirmed on an A9 III.
VERSION="0.1"
printf '\033]0;%s\007' "A9 III open gate test0 putback - kit $VERSION"
echo "==== A9 III open gate test0 putback, kit $VERSION: a9m3_apply.py putback-test0 (c569dfa376d6); B6 887ba447 ===="
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply putback-test0 "$@"
rc=$?
echo "(A9 III open gate test0 putback, kit $VERSION, finished)"
exit $rc
