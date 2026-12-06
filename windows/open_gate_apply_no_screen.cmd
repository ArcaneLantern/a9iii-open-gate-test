@echo off
set "VERSION=0.4"
title A9 III open gate apply no screen - kit %VERSION%
rem A9 III (firmware 4.00): the open gate without the screen step: the read-only check, then L5, L16, L19, I19, all in ONE USB session (use this if the check says the rear panel is not type 3).
rem UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock; so does a restart of the camera core. The power switch is expected to do the same, but that is not confirmed on an A9 III.
cd /d "%~dp0"
echo ==== A9 III open gate apply no screen, kit %VERSION%: a9m3_apply.py apply --no-screen (0e3fddb17120); check 105a68bb L5 16261c7e L16 569fe019 L19 51106a70 I19 cef8a746 ====
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\a9m3_apply.py" apply --no-screen %*
echo.
echo (A9 III open gate apply no screen, kit %VERSION%, finished)
pause
