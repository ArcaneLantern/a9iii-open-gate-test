@echo off
set "VERSION=0.4"
title A9 III open gate test1 sensor only - kit %VERSION%
rem A9 III (firmware 4.00): TEST 1 (optional; cold boot, SteadyShot OFF): only the sensor step L5 (full-height read-out, squeezed). In Movie: the whole sensor squeezed into the 16:9 view, no purple/black band, no restart? Then one read-only session. Put back with open_gate_putback.
rem UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock; so does a restart of the camera core. The power switch is expected to do the same, but that is not confirmed on an A9 III.
cd /d "%~dp0"
echo ==== A9 III open gate test1 sensor only, kit %VERSION%: a9m3_apply.py test1 --movie-check (0e3fddb17120); check 105a68bb L5 16261c7e ====
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\a9m3_apply.py" test1 --movie-check %*
echo.
echo (A9 III open gate test1 sensor only, kit %VERSION%, finished)
pause
