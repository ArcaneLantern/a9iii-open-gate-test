#!/bin/bash
# A9 III (firmware 4.00): KIT 0.7, READ-ONLY, run it TWICE: first in stills, then in Movie standby (full-frame 4K 24p; unplug and replug in between). It reads the front end's window register (8 bytes, and 4 + 4 bytes), the window, and the camera's own copy lists, and says which bank the window shows next to what the register reads. Nothing is written.
# READ-ONLY: nothing in the camera's memory or settings is changed. Extra options are passed on, e.g.  --dry-run  --selftest
VERSION="0.7"
printf '\033]0;%s\007' "A9 III open gate probe register - kit $VERSION"
echo "==== A9 III open gate probe register, kit $VERSION: a9m3_run.py regs; regs a7cc27a3 ===="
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
