@echo off
set "VERSION=0.3"
title A9 III open gate test0 sensor band - kit %VERSION%
rem A9 III (firmware 4.00): TEST 0 (run on 2026-12-04; cold boot, SteadyShot OFF): only the column map (the 4K modes on 0x5002's full-height sensor set-up) and the read-out rows, everything else stock. EXPECTED in Movie: the stock 3840x2160 picture moved UP by about 9% of its height (more above, less below). The same framing as stock: the camera did not take the full-height set-up. A restart: stop and send the dump. Then one read-only session.
rem UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock; so does a restart of the camera core. The power switch is expected to do the same, but that is not confirmed on an A9 III.
cd /d "%~dp0"
echo ==== A9 III open gate test0 sensor band, kit %VERSION%: a9m3_apply.py test0 --movie-check (175330b627c1); check 105a68bb B5 b69e0354 ====
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\a9m3_apply.py" test0 --movie-check %*
echo.
echo (A9 III open gate test0 sensor band, kit %VERSION%, finished)
pause
