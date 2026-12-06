@echo off
set "VERSION=0.5"
title A9 III open gate check readonly - kit %VERSION%
rem A9 III (firmware 4.00): read-only check of the open-gate sites and the panel types. Verdict READY / NOT READY.
rem READ-ONLY: nothing in the camera's memory or settings is changed. Extra options are passed on, e.g.  --dry-run  --selftest
cd /d "%~dp0"
echo ==== A9 III open gate check readonly, kit %VERSION%: a9m3_run.py check; check 105a68bb ====
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
set /p FWV=Firmware version shown in the camera's menu (Setup, Version), e.g. 4.00:
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\a9m3_run.py" check --go --firmware-shown %FWV% %*
echo.
echo The results are in windows\camera_private (newest folder). Zip that folder and send it back.
echo (A9 III open gate check readonly, kit %VERSION%, finished)
pause
