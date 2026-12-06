@echo off
set "VERSION=0.5"
title A9 III open gate test2 real rows only - kit %VERSION%
rem A9 III (firmware 4.00): TEST 2 (optional; cold boot, SteadyShot OFF): only the real-rows sensor step R5. In Movie: a 16:9 picture, no purple/black band, no restart? Then one read-only session. Put back with open_gate_putback_real_rows.
rem UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock; so does a restart of the camera core. The power switch is expected to do the same, but that is not confirmed on an A9 III.
cd /d "%~dp0"
echo ==== A9 III open gate test2 real rows only, kit %VERSION%: a9m3_apply.py test2 --movie-check (3c2b59219a24); check 105a68bb R5 a9aad878 ====
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\a9m3_apply.py" test2 --movie-check %*
echo.
echo (A9 III open gate test2 real rows only, kit %VERSION%, finished)
pause
