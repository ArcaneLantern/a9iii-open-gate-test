@echo off
set "VERSION=0.2"
title A9 III open gate test0 putback - kit %VERSION%
rem A9 III (firmware 4.00): put back test0 (B6). After any other test use its own put back, open_gate_putback or a cold boot.
rem UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). A cold boot (battery out for 10 seconds) returns it to stock; so does a restart of the camera core. The power switch is expected to do the same, but that is not confirmed on an A9 III.
cd /d "%~dp0"
echo ==== A9 III open gate test0 putback, kit %VERSION%: a9m3_apply.py putback-test0 (78e430d82f7a); B6 887ba447 ====
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\a9m3_apply.py" putback-test0 %*
echo.
echo (A9 III open gate test0 putback, kit %VERSION%, finished)
pause
