#!/bin/bash
# A9 III (firmware 4.00): put every step back to stock: S17, J20, M20, L17, L6 (steps that find stock say NOTHING TO DO; J20 and M20 put back whichever encoder steps were applied).
# UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). Every power-on returns it to stock: the power switch, a battery pull or a restart of the camera core (kit 0.5: each restores the camera from its warm-boot image).
VERSION="0.6"
printf '\033]0;%s\007' "A9 III open gate putback - kit $VERSION"
echo "==== A9 III open gate putback, kit $VERSION: a9m3_apply.py putback (1925064ecbcc); S17 e43a0906 J20 8cac467a M20 688c2183 L17 847fcd76 L6 07dabda8 ===="
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply putback "$@"
rc=$?
echo "(A9 III open gate putback, kit $VERSION, finished)"
exit $rc
