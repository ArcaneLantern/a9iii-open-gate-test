@echo off
set "VERSION=0.5"
title A9 III open gate keep log putback - kit %VERSION%
rem A9 III (firmware 4.00): put back keep-log (K17): the camera core's forced restarts on again. A battery pull does the same, and is what a keep-log run asks for anyway.
rem UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock; so does a restart of the camera core. The power switch is expected to do the same, but that is not confirmed on an A9 III.
cd /d "%~dp0"
echo ==== A9 III open gate keep log putback, kit %VERSION%: a9m3_apply.py keeplog-putback (3c2b59219a24); K17 a4c3ea5e ====
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\a9m3_apply.py" keeplog-putback %*
echo.
echo (A9 III open gate keep log putback, kit %VERSION%, finished)
pause
