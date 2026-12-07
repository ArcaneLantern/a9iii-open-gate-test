#!/bin/bash
# A9 III (firmware 4.00): TEST 0 (run on 2026-12-04; cold boot, SteadyShot OFF): only the column map (the 4K modes on 0x5002's full-height sensor set-up) and the read-out rows, everything else stock. EXPECTED in Movie: the stock 3840x2160 picture moved UP by about 9% of its height (more above, less below). The same framing as stock: the camera did not take the full-height set-up. A restart: stop and send the dump. Then one read-only session.
# UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). Every power-on returns it to stock: the power switch, a battery pull or a restart of the camera core (kit 0.5: each restores the camera from its warm-boot image).
VERSION="0.7"
printf '\033]0;%s\007' "A9 III open gate test0 sensor band - kit $VERSION"
echo "==== A9 III open gate test0 sensor band, kit $VERSION: a9m3_apply.py test0 --movie-check (71e73995842a); check 105a68bb B5 019827e8 ===="
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply test0 --movie-check "$@"
rc=$?
echo "(A9 III open gate test0 sensor band, kit $VERSION, finished)"
exit $rc
