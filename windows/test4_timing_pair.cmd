@echo off
set "VERSION=0.5"
title A9 III open gate test4 timing pair - kit %VERSION%
rem A9 III (firmware 4.00): TEST 4 (kit 0.3, run on 2026-12-05: it restarted like test1; cold boot, SteadyShot OFF): all of L5 plus the timing rows' second pair in 0x5002's form (the 60 Hz and 50 Hz timing tables). EXPECTED in Movie if the camera core takes it: the whole 3:2 sensor squeezed into the 16:9 view. Record 2 s; the closing dump reads the FW: lines. A restart: send the dump.
rem UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock; so does a restart of the camera core. The power switch is expected to do the same, but that is not confirmed on an A9 III.
cd /d "%~dp0"
echo ==== A9 III open gate test4 timing pair, kit %VERSION%: a9m3_apply.py test4 --movie-check (3c2b59219a24); check 105a68bb Q5 af1a162d ====
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\a9m3_apply.py" test4 --movie-check %*
echo.
echo (A9 III open gate test4 timing pair, kit %VERSION%, finished)
pause
