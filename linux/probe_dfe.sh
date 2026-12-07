#!/bin/bash
# A9 III (firmware 4.00): kit 0.5, optional, read-only: the check, then the camera core's window onto the front end's (DFE's) own memory, read twice and compared with the firmware file. Never read by a kit before: if the camera stops, take the battery out.
# READ-ONLY: nothing in the camera's memory or settings is changed. Extra options are passed on, e.g.  --dry-run  --selftest
VERSION="0.7"
printf '\033]0;%s\007' "A9 III open gate probe dfe - kit $VERSION"
echo "==== A9 III open gate probe dfe, kit $VERSION: a9m3_run.py probe; probe 1bc29ff9 ===="
cd "$(dirname "$0")" || exit 1
case " $* " in
  *" --dry-run "*|*" --selftest "*) "$PWD/run.sh" run probe "$@"; rc=$?; echo "(A9 III open gate probe dfe, kit $VERSION, finished)"; exit $rc ;;
esac
read -r -p "Firmware version shown in the camera's menu (Setup, Version), e.g. 4.00: " FWV
echo "The results go to windows/camera_private (newest folder). Zip that folder and send it back."
"$PWD/run.sh" run probe --go --firmware-shown "$FWV" "$@"
rc=$?
echo "(A9 III open gate probe dfe, kit $VERSION, finished)"
exit $rc
