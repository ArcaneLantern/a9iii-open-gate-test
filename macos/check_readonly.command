#!/bin/bash
# A9 III (firmware 4.00): read-only check of the open-gate sites and the panel types. Verdict READY / NOT READY.
# READ-ONLY: nothing in the camera's memory or settings is changed. Extra options are passed on, e.g.  --dry-run  --selftest
VERSION="0.5"
printf '\033]0;%s\007' "A9 III open gate check readonly - kit $VERSION"
echo "==== A9 III open gate check readonly, kit $VERSION: a9m3_run.py check; check 105a68bb ===="
cd "$(dirname "$0")" || exit 1
case " $* " in
  *" --dry-run "*|*" --selftest "*) "$PWD/run.sh" run check "$@"; rc=$?; echo "(A9 III open gate check readonly, kit $VERSION, finished)"; exit $rc ;;
esac
read -r -p "Firmware version shown in the camera's menu (Setup, Version), e.g. 4.00: " FWV
echo "The results go to windows/camera_private (newest folder). Zip that folder and send it back."
"$PWD/run.sh" run check --go --firmware-shown "$FWV" "$@"
rc=$?
echo "(A9 III open gate check readonly, kit $VERSION, finished)"
exit $rc
