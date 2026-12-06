@echo off
set "VERSION=0.6"
title A9 III open gate test10 keep log - kit %VERSION%
rem A9 III (firmware 4.00): TEST 10 WITH KEEP-LOG (only if test10 restarted the camera; cold boot first, SteadyShot OFF): the read-only check, then K16 (one byte of the camera core's memory: its two forced restarts off, so that its text log survives), then test10's D5 and W16. If the camera core refuses the mode the camera does NOT restart: expect a frozen, glitching or black view in Movie. Leave it as it is, replug for the closing dump (it reads the log), then TAKE THE BATTERY OUT for 10 seconds: the camera does not recover by itself.
rem UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). Every power-on returns it to stock: the power switch, a battery pull or a restart of the camera core (kit 0.5: each restores the camera from its warm-boot image).
cd /d "%~dp0"
echo ==== A9 III open gate test10 keep log, kit %VERSION%: a9m3_apply.py test10 --keep-log --movie-check (1925064ecbcc); check 105a68bb D5 ea46d614 W16 200e530b ====
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\a9m3_apply.py" test10 --keep-log --movie-check %*
echo.
echo (A9 III open gate test10 keep log, kit %VERSION%, finished)
pause
