#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Copyright (C) 2026 gsaintmartin (contributor; see NOTICE)
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit the authors above, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
# A9 III (firmware 4.00): TEST 16 (kit 0.11; only after test15 worked; cold boot, SteadyShot OFF): test6's sensor step (D5), then the Movie record set with the 4K list's 83 values at full height (X16), sent by the camera core itself. EXPECTED in Movie: NO horizontal breaks, a normal 16:9 picture moved UP by about 10%. Say whether the colour is purple and whether autofocus works. Record 2 s; the closing dump follows; then, still in Movie, run probe_state (44 records). Put back: switch the camera off.
# UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). Every power-on returns it to stock: the power switch, a battery pull or a restart of the camera core (kit 0.5: each restores the camera from its warm-boot image).
VERSION="0.11"
printf '\033]0;%s\007' "A9 III open gate test16 record set tall - kit $VERSION"
echo "==== A9 III open gate test16 record set tall, kit $VERSION: a9m3_apply.py test16 --movie-check (b2ba73a1d229); check 105a68bb D5 ea46d614 X16 d6eb5f4f ===="
echo "A9 III open gate test kit $VERSION (build 524ba4ccc379b2f59d399da57d8410af) - Copyright (C) 2026 Arcane Lantern, https://github.com/ArcaneLantern"
echo "GPL-3.0-only with additional terms (see NOTICE). No warranty: patching a camera is at your own risk."
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply test16 --movie-check "$@"
rc=$?
echo "(A9 III open gate test16 record set tall, kit $VERSION, finished)"
exit $rc
