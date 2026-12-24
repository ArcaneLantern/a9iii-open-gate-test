#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Copyright (C) 2026 gsaintmartin (contributor; see NOTICE)
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit the authors above, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
# A9 III (firmware 4.00): TEST 6 WITH KEEP-LOG (only if test6 restarted the camera; cold boot first, SteadyShot OFF): the read-only check, then N16 (two branches of the camera core's code, in its memory only: its two forced restarts off, so that its text log survives), then test6's D5. If the camera core refuses the mode the camera does NOT restart: expect a frozen, glitching or black view in Movie. Leave it as it is, replug for the closing dump (it reads the log), then TAKE THE BATTERY OUT for 10 seconds: the camera does not recover by itself.
# NOT YET RUN ON AN A9 III: checked in emulation only. WRITES into the camera's memory (not firmware, not settings). Every power-on returns it to stock: the power switch, a battery pull or a restart of the camera core (kit 0.5: each restores the camera from its warm-boot image).
VERSION="0.14"
printf '\033]0;%s\007' "A9 III open gate test6 keep log - kit $VERSION"
echo "==== A9 III open gate test6 keep log, kit $VERSION: a9m3_apply.py test6 --keep-log --movie-check (ba6d836e8b4d); check 105a68bb N16 65a5796a D5 ea46d614 ===="
echo "A9 III open gate test kit $VERSION (build 524ba4ccc379b2f59d399da57d8410af) - Copyright (C) 2026 Arcane Lantern, https://github.com/ArcaneLantern"
echo "GPL-3.0-only with additional terms (see NOTICE). No warranty: patching a camera is at your own risk."
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply test6 --keep-log --movie-check "$@"
rc=$?
echo "(A9 III open gate test6 keep log, kit $VERSION, finished)"
exit $rc
