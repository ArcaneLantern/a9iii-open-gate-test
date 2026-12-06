@echo off
set "VERSION=0.5"
title A9 III open gate test7 colour byte - kit %VERSION%
rem A9 III (firmware 4.00): TEST 7 (kit 0.5, run it first; cold boot, SteadyShot OFF): test6 plus ONE byte of the sensor setting, sensor register 0x35 in its 4K form (the form the 4K front-end list is set for): the colour lead. EXPECTED in Movie: test6's picture, horizontal breaks included. Say whether the COLOUR is now normal. Record 2 s; the closing dump follows.
rem UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock; so does a restart of the camera core. The power switch is expected to do the same, but that is not confirmed on an A9 III.
cd /d "%~dp0"
echo ==== A9 III open gate test7 colour byte, kit %VERSION%: a9m3_apply.py test7 --movie-check (3c2b59219a24); check 105a68bb H5 099737e0 ====
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\a9m3_apply.py" test7 --movie-check %*
echo.
echo (A9 III open gate test7 colour byte, kit %VERSION%, finished)
pause
