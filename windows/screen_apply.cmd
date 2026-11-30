@echo off
set "VERSION=0.2"
title A9 III open gate screen apply - kit %VERSION%
rem A9 III (firmware 4.00): only the screen step S16 (the 3:2 rear screen filled, the focus frames moved), on top of an applied open gate. Sent only if the read-only check reads rear panel type 3.
rem UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock; so does a restart of the camera core. The power switch is expected to do the same, but that is not confirmed on an A9 III.
cd /d "%~dp0"
echo ==== A9 III open gate screen apply, kit %VERSION%: a9m3_apply.py screen (78e430d82f7a); check 105a68bb S16 d0a94843 ====
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\a9m3_apply.py" screen %*
echo.
echo (A9 III open gate screen apply, kit %VERSION%, finished)
pause
