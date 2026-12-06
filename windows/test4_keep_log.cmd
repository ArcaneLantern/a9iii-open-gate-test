@echo off
set "VERSION=0.4"
title A9 III open gate test4 keep log - kit %VERSION%
rem A9 III (firmware 4.00): TEST 4 WITH KEEP-LOG (test4 restarted the camera on 2026-12-05; after test5 and test6, cold boot first, SteadyShot OFF): the read-only check, then K16 (one byte of the camera core's memory: its two forced restarts off, so that its text log survives), then test4's Q5. If the camera core refuses the mode the camera does NOT restart: expect a frozen, glitching or black view in Movie. Leave it as it is, replug for the closing dump (it reads the log), then TAKE THE BATTERY OUT for 10 seconds: the camera does not recover by itself.
rem UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock; so does a restart of the camera core. The power switch is expected to do the same, but that is not confirmed on an A9 III.
cd /d "%~dp0"
echo ==== A9 III open gate test4 keep log, kit %VERSION%: a9m3_apply.py test4 --keep-log --movie-check (0e3fddb17120); check 105a68bb Q5 5ea9426f ====
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\a9m3_apply.py" test4 --keep-log --movie-check %*
echo.
echo (A9 III open gate test4 keep log, kit %VERSION%, finished)
pause
