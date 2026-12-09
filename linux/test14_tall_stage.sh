#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Copyright (C) 2026 gsaintmartin (contributor; see NOTICE)
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit the authors above, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
# A9 III (firmware 4.00): TEST 14 (kit 0.8, only after test13 showed no breaks; cold boot, SteadyShot OFF): the tall stage (T5), V18 (the tall list as a copy) and DFECore table D (G16). EXPECTED in Movie: the STOCK 16:9 framing over the whole frame, no breaks, REC works (24p / 25p). Record 2 s; the closing dump, then probe_register in Movie standby. Put back: switch the camera off.
# UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). Every power-on returns it to stock: the power switch, a battery pull or a restart of the camera core (kit 0.5: each restores the camera from its warm-boot image).
VERSION="0.8"
printf '\033]0;%s\007' "A9 III open gate test14 tall stage - kit $VERSION"
echo "==== A9 III open gate test14 tall stage, kit $VERSION: a9m3_apply.py test14 --movie-check (cfef72404867); check 105a68bb T5 5515805e V18 302a0fb3 G16 f277a8d5 ===="
echo "A9 III open gate test kit $VERSION (build 524ba4ccc379b2f59d399da57d8410af) - Copyright (C) 2026 Arcane Lantern, https://github.com/ArcaneLantern"
echo "GPL-3.0-only with additional terms (see NOTICE). No warranty: patching a camera is at your own risk."
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply test14 --movie-check "$@"
rc=$?
echo "(A9 III open gate test14 tall stage, kit $VERSION, finished)"
exit $rc
