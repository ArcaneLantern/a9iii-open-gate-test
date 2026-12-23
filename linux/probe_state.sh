#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Copyright (C) 2026 gsaintmartin (contributor; see NOTICE)
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit the authors above, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
# A9 III (firmware 4.00): READ-ONLY (kit 0.10). It reads, 12 times over about four seconds, whether the front end's memory is awake or asleep, whether the camera core holds its locks on the window, the window register and the window; since kit 0.12 its report also names which Movie mode ran last, Movie's two start record sets, and the last transfer the camera core sent from them (the PROOF line of test17 to test19, which run it by themselves). Nothing is written.
# READ-ONLY: nothing in the camera's memory or settings is changed. Extra options are passed on, e.g.  --dry-run  --selftest
VERSION="0.12"
printf '\033]0;%s\007' "A9 III open gate probe state - kit $VERSION"
echo "==== A9 III open gate probe state, kit $VERSION: a9m3_run.py state; state cee81840 ===="
echo "A9 III open gate test kit $VERSION (build 524ba4ccc379b2f59d399da57d8410af) - Copyright (C) 2026 Arcane Lantern, https://github.com/ArcaneLantern"
echo "GPL-3.0-only with additional terms (see NOTICE). No warranty: patching a camera is at your own risk."
cd "$(dirname "$0")" || exit 1
case " $* " in
  *" --dry-run "*|*" --selftest "*) "$PWD/run.sh" run state "$@"; rc=$?; echo "(A9 III open gate probe state, kit $VERSION, finished)"; exit $rc ;;
esac
read -r -p "Firmware version shown in the camera's menu (Setup, Version), e.g. 4.00: " FWV
echo "The results go to windows/camera_private (newest folder). Zip that folder and send it back."
"$PWD/run.sh" run state --go --firmware-shown "$FWV" "$@"
rc=$?
echo "(A9 III open gate probe state, kit $VERSION, finished)"
exit $rc
