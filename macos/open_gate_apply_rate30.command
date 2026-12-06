#!/bin/bash
# A9 III (firmware 4.00): the open gate with 29.97p as well as 23.98p and 25p: the read-only check, then L5, L16, M19, J19, S16, all in ONE USB session. Only after the 23.98p / 25p result is known.
# UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). Every power-on returns it to stock: the power switch, a battery pull or a restart of the camera core (kit 0.5: each restores the camera from its warm-boot image).
VERSION="0.6"
printf '\033]0;%s\007' "A9 III open gate apply rate30 - kit $VERSION"
echo "==== A9 III open gate apply rate30, kit $VERSION: a9m3_apply.py apply --rate30 (1925064ecbcc); check 105a68bb L5 511d7718 L16 569fe019 M19 86cf3a67 J19 193d495d S16 d0a94843 ===="
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply apply --rate30 "$@"
rc=$?
echo "(A9 III open gate apply rate30, kit $VERSION, finished)"
exit $rc
