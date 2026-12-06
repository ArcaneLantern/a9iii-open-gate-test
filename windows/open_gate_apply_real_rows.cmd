@echo off
set "VERSION=0.5"
title A9 III open gate apply real rows - kit %VERSION%
rem A9 III (firmware 4.00): the open gate with the real-rows sensor step (the first scaler makes 4384x2560): the read-only check, then R5, L16, L19, I19, S16, all in ONE USB session. Only after the default apply has worked, or if its file comes out 3840x2466.
rem UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock; so does a restart of the camera core. The power switch is expected to do the same, but that is not confirmed on an A9 III.
cd /d "%~dp0"
echo ==== A9 III open gate apply real rows, kit %VERSION%: a9m3_apply.py apply --real-rows (3c2b59219a24); check 105a68bb R5 a9aad878 L16 569fe019 L19 51106a70 I19 cef8a746 S16 d0a94843 ====
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\a9m3_apply.py" apply --real-rows %*
echo.
echo (A9 III open gate apply real rows, kit %VERSION%, finished)
pause
