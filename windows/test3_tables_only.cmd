@echo off
set "VERSION=0.4"
title A9 III open gate test3 tables only - kit %VERSION%
rem A9 III (firmware 4.00): TEST 3 (kit 0.3, run on 2026-12-05: it held, purple picture; cold boot, SteadyShot OFF): L5's tables and stored records (column map, read-out, stream-0 vertical, 678 phase-detect rows, LC, geometry band) with the STOCK picture records and phase-detect layouts. EXPECTED in Movie: a 16:9 picture moved UP by about 9%, as test0. Record 2 s; the closing read-only dump then reads the camera core's FW: lines. A restart: the tables are what the camera core refuses.
rem UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock; so does a restart of the camera core. The power switch is expected to do the same, but that is not confirmed on an A9 III.
cd /d "%~dp0"
echo ==== A9 III open gate test3 tables only, kit %VERSION%: a9m3_apply.py test3 --movie-check (0e3fddb17120); check 105a68bb F5 c68eb4be ====
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\a9m3_apply.py" test3 --movie-check %*
echo.
echo (A9 III open gate test3 tables only, kit %VERSION%, finished)
pause
