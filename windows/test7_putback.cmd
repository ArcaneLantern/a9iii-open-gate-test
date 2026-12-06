@echo off
set "VERSION=0.5"
title A9 III open gate test7 putback - kit %VERSION%
rem A9 III (firmware 4.00): put back test7 (H6). A cold boot does the same, and is needed before test8.
rem UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock; so does a restart of the camera core. The power switch is expected to do the same, but that is not confirmed on an A9 III.
cd /d "%~dp0"
echo ==== A9 III open gate test7 putback, kit %VERSION%: a9m3_apply.py putback-test7 (3c2b59219a24); H6 530268d8 ====
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\a9m3_apply.py" putback-test7 %*
echo.
echo (A9 III open gate test7 putback, kit %VERSION%, finished)
pause
