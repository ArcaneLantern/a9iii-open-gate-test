@echo off
set "VERSION=0.5"
title A9 III open gate apply - kit %VERSION%
rem A9 III (firmware 4.00): THE OPEN GATE (after test0; cold boot, SteadyShot OFF): the read-only check, then L5, L16, L19, I19, S16, all in ONE USB session. True 3840x2560 XAVC HS / S / S-I 4K at 23.98p (25p PAL), the rear screen at 3:2. 29.97p is NOT set up (see open_gate_apply_rate30).
rem UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock; so does a restart of the camera core. The power switch is expected to do the same, but that is not confirmed on an A9 III.
cd /d "%~dp0"
echo ==== A9 III open gate apply, kit %VERSION%: a9m3_apply.py apply (3c2b59219a24); check 105a68bb L5 511d7718 L16 569fe019 L19 51106a70 I19 cef8a746 S16 d0a94843 ====
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\a9m3_apply.py" apply %*
echo.
echo (A9 III open gate apply, kit %VERSION%, finished)
pause
