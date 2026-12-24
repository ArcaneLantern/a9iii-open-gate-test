#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Copyright (C) 2026 gsaintmartin (contributor; see NOTICE)
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit the authors above, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
# A9 III (firmware 4.00): TEST 18 (kit 0.12, run on 2026-12-24: a clean picture; optional now, test20 shows more): the sensor's full height (D5), the front end's values for it with every frame, and picture records for a 16:9 picture (Z16). MOVIE FIRST, before you connect USB: battery out for 10 seconds, switch on, set Movie to full-frame 4K at 24p (XAVC HS 4K or XAVC S 4K), SteadyShot Off, Distortion Comp. Off, wait for the picture and take a photo of it, dial back to Still, wait 10 seconds. The script checks this and writes nothing otherwise. EXPECTED in Movie: no breaks, normal colours, a normal 16:9 picture that shows about 9 percent MORE of the scene above and less below. AUTOFOCUS IS KNOWINGLY WRONG in this test: focus by hand. REC only if the picture is right. The closing read-only session follows by itself (unplug, Movie, replug). Put back: battery out for 10 seconds.
# RAN ON AN A9 III (the date above). WRITES into the camera's memory (not firmware, not settings). The battery out for 10 seconds returns it to stock (kit 0.14: the power switch alone may keep the recording part).
VERSION="0.14"
printf '\033]0;%s\007' "A9 III open gate test18 start sets full height - kit $VERSION"
echo "==== A9 III open gate test18 start sets full height, kit $VERSION: a9m3_apply.py test18 --movie-check (ba6d836e8b4d); check 105a68bb state cee81840 D5 ea46d614 Z16 d51576c2 ===="
echo "A9 III open gate test kit $VERSION (build 524ba4ccc379b2f59d399da57d8410af) - Copyright (C) 2026 Arcane Lantern, https://github.com/ArcaneLantern"
echo "GPL-3.0-only with additional terms (see NOTICE). No warranty: patching a camera is at your own risk."
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply test18 --movie-check "$@"
rc=$?
echo "(A9 III open gate test18 start sets full height, kit $VERSION, finished)"
exit $rc
