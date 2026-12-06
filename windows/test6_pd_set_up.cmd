@echo off
set "VERSION=0.5"
title A9 III open gate test6 pd set up - kit %VERSION%
rem A9 III (firmware 4.00): TEST 6 (kit 0.4, run on 2026-12-06: it held and recorded, purple, with breaks; cold boot, SteadyShot OFF): test3 (the tables, stock picture records) with 0x5002's own phase-detect set-up: its stream-1 rows (3 / 4 / 224) and both phase-detect layouts byte for byte. EXPECTED in Movie: test3's picture (16:9 moved up about 9%). Say whether the colour is still purple and whether autofocus works. Record 2 s; the closing dump then reads the text log. A restart: send the dump.
rem UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock; so does a restart of the camera core. The power switch is expected to do the same, but that is not confirmed on an A9 III.
cd /d "%~dp0"
echo ==== A9 III open gate test6 pd set up, kit %VERSION%: a9m3_apply.py test6 --movie-check (3c2b59219a24); check 105a68bb D5 ea46d614 ====
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\a9m3_apply.py" test6 --movie-check %*
echo.
echo (A9 III open gate test6 pd set up, kit %VERSION%, finished)
pause
