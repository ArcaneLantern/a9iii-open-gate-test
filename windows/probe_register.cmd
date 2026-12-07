@echo off
set "VERSION=0.7"
title A9 III open gate probe register - kit %VERSION%
rem A9 III (firmware 4.00): KIT 0.7, READ-ONLY, run it TWICE: first in stills, then in Movie standby (full-frame 4K 24p; unplug and replug in between). It reads the front end's window register (8 bytes, and 4 + 4 bytes), the window, and the camera's own copy lists, and says which bank the window shows next to what the register reads. Nothing is written.
rem READ-ONLY: nothing in the camera's memory or settings is changed. Extra options are passed on, e.g.  --dry-run  --selftest
cd /d "%~dp0"
echo ==== A9 III open gate probe register, kit %VERSION%: a9m3_run.py regs; regs a7cc27a3 ====
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
set /p FWV=Firmware version shown in the camera's menu (Setup, Version), e.g. 4.00:
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\a9m3_run.py" regs --go --firmware-shown %FWV% %*
echo.
echo The results are in windows\camera_private (newest folder). Zip that folder and send it back.
echo (A9 III open gate probe register, kit %VERSION%, finished)
pause
