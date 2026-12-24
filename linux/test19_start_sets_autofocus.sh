#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Copyright (C) 2026 gsaintmartin (contributor; see NOTICE)
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit the authors above, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
# A9 III (firmware 4.00): TEST 19 (kit 0.12; ONLY after test18 gave a clean picture; SteadyShot OFF): test18 with the autofocus to match: its own sensor step (Y5) and the start sets with the picture records and both autofocus layouts for the full height (O16). MOVIE FIRST, before you connect USB: battery out for 10 seconds, switch on, set Movie to full-frame 4K at 24p (XAVC HS 4K or XAVC S 4K), wait for the picture and take a photo of it, dial back to Still, wait 10 seconds. The script checks this and writes nothing otherwise. EXPECTED in Movie: test18's picture, and autofocus works. If the front end does not follow, this test restarts the camera. Do NOT press REC unless the picture is right. The closing read-only session follows by itself. Put back: switch the camera off.
# UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). Every power-on returns it to stock: the power switch, a battery pull or a restart of the camera core (kit 0.5: each restores the camera from its warm-boot image).
VERSION="0.13"
printf '\033]0;%s\007' "A9 III open gate test19 start sets autofocus - kit $VERSION"
echo "==== A9 III open gate test19 start sets autofocus, kit $VERSION: a9m3_apply.py test19 --movie-check (9eb9e147b91b); check 105a68bb state cee81840 Y5 a11e463c O16 12797c78 ===="
echo "A9 III open gate test kit $VERSION (build 524ba4ccc379b2f59d399da57d8410af) - Copyright (C) 2026 Arcane Lantern, https://github.com/ArcaneLantern"
echo "GPL-3.0-only with additional terms (see NOTICE). No warranty: patching a camera is at your own risk."
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply test19 --movie-check "$@"
rc=$?
echo "(A9 III open gate test19 start sets autofocus, kit $VERSION, finished)"
exit $rc
