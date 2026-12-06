@echo off
set "VERSION=0.5"
title A9 III open gate test8 dfe list - kit %VERSION%
rem A9 III (firmware 4.00): TEST 8 (kit 0.5, after test7 and a cold boot, SteadyShot OFF): test6, then E16: the front end's 4K list set for the full sensor height, in the firmware image's copy, which the camera copies into the front end when it starts. So the closing session asks for a POWER-SWITCH cycle (off, 10 s, on; NOT the battery) before Movie. EXPECTED if the camera takes the list: NO horizontal breaks, the 16:9 picture moved up about 10 %. Breaks as before: it did not (the dump says whether the patch survived the switch). Record 2 s. Use only full-frame 4K 24p / 25p while it is applied.
rem UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock; so does a restart of the camera core. The power switch is expected to do the same, but that is not confirmed on an A9 III.
cd /d "%~dp0"
echo ==== A9 III open gate test8 dfe list, kit %VERSION%: a9m3_apply.py test8 --movie-check (3c2b59219a24); check 105a68bb D5 ea46d614 E16 8eb93378 ====
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\a9m3_apply.py" test8 --movie-check %*
echo.
echo (A9 III open gate test8 dfe list, kit %VERSION%, finished)
pause
