#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Copyright (C) 2026 gsaintmartin (contributor; see NOTICE)
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit the authors above, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
# A9 III (firmware 4.00): TEST 15 (kit 0.11; cold boot, SteadyShot OFF): the Movie record set, the control (C16). At every Movie entry the camera core itself sends its last register set (19 records) into the front end, after the 4K list; C16 makes that set 44 records in camera-core memory, the 25 extra carrying the 4K list's OWN values, and switches it on with one word written last. EXPECTED in Movie: EXACTLY the stock picture. Record 2 s; the closing dump reads whether the camera restarted. Then, still in Movie and WITHOUT switching off, run probe_state: it must say 44 records. Put back: switch the camera off.
# UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). Every power-on returns it to stock: the power switch, a battery pull or a restart of the camera core (kit 0.5: each restores the camera from its warm-boot image).
VERSION="0.11"
printf '\033]0;%s\007' "A9 III open gate test15 record set - kit $VERSION"
echo "==== A9 III open gate test15 record set, kit $VERSION: a9m3_apply.py test15 --movie-check (b2ba73a1d229); check 105a68bb C16 aaab3444 ===="
echo "A9 III open gate test kit $VERSION (build 524ba4ccc379b2f59d399da57d8410af) - Copyright (C) 2026 Arcane Lantern, https://github.com/ArcaneLantern"
echo "GPL-3.0-only with additional terms (see NOTICE). No warranty: patching a camera is at your own risk."
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply test15 --movie-check "$@"
rc=$?
echo "(A9 III open gate test15 record set, kit $VERSION, finished)"
exit $rc
