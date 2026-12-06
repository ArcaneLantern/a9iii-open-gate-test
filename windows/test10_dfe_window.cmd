@echo off
set "VERSION=0.6"
title A9 III open gate test10 dfe window - kit %VERSION%
rem A9 III (firmware 4.00): TEST 10 (kit 0.6, run it first; cold boot, SteadyShot OFF): test6's sensor step (D5), then W16: the front end's 4K list set for the full sensor height, written where the front end reads it, through its window, in the same USB session, with guards (the whole 32 KB compared with the firmware's copy first, the window checked around every write, every write read back, everything put back on any doubt). It lasts until the camera is switched off: there is NO put back launcher, switching off puts it back. EXPECTED in Movie: NO horizontal breaks, the 16:9 picture moved up about 10 %. Say the colour and whether autofocus works. Record 2 s; the closing dump follows. Use only full-frame 4K 24p / 25p while it is applied.
rem UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). Every power-on returns it to stock: the power switch, a battery pull or a restart of the camera core (kit 0.5: each restores the camera from its warm-boot image).
cd /d "%~dp0"
echo ==== A9 III open gate test10 dfe window, kit %VERSION%: a9m3_apply.py test10 --movie-check (1925064ecbcc); check 105a68bb D5 ea46d614 W16 200e530b ====
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\a9m3_apply.py" test10 --movie-check %*
echo.
echo (A9 III open gate test10 dfe window, kit %VERSION%, finished)
pause
