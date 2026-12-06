@echo off
set "VERSION=0.5"
title A9 III open gate test5 stock layouts - kit %VERSION%
rem A9 III (firmware 4.00): TEST 5 (kit 0.4, run on 2026-12-06: it held in standby and restarted at REC; cold boot, SteadyShot OFF): all of test1 (L5) except the phase-detect layouts, which stay the 4K's own (stock): the column map, the tables, the picture records and the stored records. EXPECTED in Movie if the camera core takes it: the whole 3:2 sensor squeezed into the 16:9 view. Record 2 s, then the closing read-only dump reads the camera core's text log. HOLDS: L5's layouts were what the camera refused. RESTARTS: the picture records or the ratio were.
rem UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock; so does a restart of the camera core. The power switch is expected to do the same, but that is not confirmed on an A9 III.
cd /d "%~dp0"
echo ==== A9 III open gate test5 stock layouts, kit %VERSION%: a9m3_apply.py test5 --movie-check (3c2b59219a24); check 105a68bb P5 cfcfec77 ====
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\a9m3_apply.py" test5 --movie-check %*
echo.
echo (A9 III open gate test5 stock layouts, kit %VERSION%, finished)
pause
