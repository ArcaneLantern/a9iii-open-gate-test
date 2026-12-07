@echo off
set "VERSION=0.7"
title A9 III open gate probe dfe - kit %VERSION%
rem A9 III (firmware 4.00): kit 0.5, optional, read-only: the check, then the camera core's window onto the front end's (DFE's) own memory, read twice and compared with the firmware file. Never read by a kit before: if the camera stops, take the battery out.
rem READ-ONLY: nothing in the camera's memory or settings is changed. Extra options are passed on, e.g.  --dry-run  --selftest
cd /d "%~dp0"
echo ==== A9 III open gate probe dfe, kit %VERSION%: a9m3_run.py probe; probe 1bc29ff9 ====
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
set /p FWV=Firmware version shown in the camera's menu (Setup, Version), e.g. 4.00:
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\a9m3_run.py" probe --go --firmware-shown %FWV% %*
echo.
echo The results are in windows\camera_private (newest folder). Zip that folder and send it back.
echo (A9 III open gate probe dfe, kit %VERSION%, finished)
pause
