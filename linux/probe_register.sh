#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Copyright (C) 2026 gsaintmartin (contributor; see NOTICE)
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit the authors above, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
# A9 III (firmware 4.00): READ-ONLY (kit 0.7; kit 0.8: run it after test12, test13 or test14, in Movie standby, without switching off: its line 'the DFE's last list fetch' must name the kit 0.8 COPY at 0x0f82b000). It reads the front end's window register, the window, the camera's own copy lists and the list the front end fetched last. Nothing is written.
# READ-ONLY: nothing in the camera's memory or settings is changed. Extra options are passed on, e.g.  --dry-run  --selftest
VERSION="0.8"
printf '\033]0;%s\007' "A9 III open gate probe register - kit $VERSION"
echo "==== A9 III open gate probe register, kit $VERSION: a9m3_run.py regs; regs a7cc27a3 ===="
echo "A9 III open gate test kit $VERSION (build 524ba4ccc379b2f59d399da57d8410af) - Copyright (C) 2026 Arcane Lantern, https://github.com/ArcaneLantern"
echo "GPL-3.0-only with additional terms (see NOTICE). No warranty: patching a camera is at your own risk."
cd "$(dirname "$0")" || exit 1
case " $* " in
  *" --dry-run "*|*" --selftest "*) "$PWD/run.sh" run regs "$@"; rc=$?; echo "(A9 III open gate probe register, kit $VERSION, finished)"; exit $rc ;;
esac
read -r -p "Firmware version shown in the camera's menu (Setup, Version), e.g. 4.00: " FWV
echo "The results go to windows/camera_private (newest folder). Zip that folder and send it back."
"$PWD/run.sh" run regs --go --firmware-shown "$FWV" "$@"
rc=$?
echo "(A9 III open gate probe register, kit $VERSION, finished)"
exit $rc
