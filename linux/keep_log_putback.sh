#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Copyright (C) 2026 gsaintmartin (contributor; see NOTICE)
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit the authors above, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
# A9 III (firmware 4.00): put back keep-log (N17): the camera core's forced restarts on again. Then K17, for a camera that ran a keep-log test of kits 0.4 to 0.12: those set a byte that the camera SAVES at a normal switch-off, so a battery pull may not undo it. If K17 says DONE, follow the saving steps it prints. Emulated only.
# UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). Every power-on returns it to stock: the power switch, a battery pull or a restart of the camera core (kit 0.5: each restores the camera from its warm-boot image).
VERSION="0.13"
printf '\033]0;%s\007' "A9 III open gate keep log putback - kit $VERSION"
echo "==== A9 III open gate keep log putback, kit $VERSION: a9m3_apply.py keeplog-putback (9eb9e147b91b); N17 85cc3eab K17 a4c3ea5e ===="
echo "A9 III open gate test kit $VERSION (build 524ba4ccc379b2f59d399da57d8410af) - Copyright (C) 2026 Arcane Lantern, https://github.com/ArcaneLantern"
echo "GPL-3.0-only with additional terms (see NOTICE). No warranty: patching a camera is at your own risk."
cd "$(dirname "$0")" || exit 1
"$PWD/run.sh" apply keeplog-putback "$@"
rc=$?
echo "(A9 III open gate keep log putback, kit $VERSION, finished)"
exit $rc
