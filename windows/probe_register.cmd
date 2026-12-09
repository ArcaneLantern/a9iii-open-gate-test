@echo off
rem SPDX-License-Identifier: GPL-3.0-only
rem Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
rem Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
rem For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
rem never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
set "VERSION=0.8"
title A9 III open gate probe register - kit %VERSION%
rem A9 III (firmware 4.00): READ-ONLY (kit 0.7; kit 0.8: run it after test12, test13 or test14, in Movie standby, without switching off: its line 'the DFE's last list fetch' must name the kit 0.8 COPY at 0x0f82b000). It reads the front end's window register, the window, the camera's own copy lists and the list the front end fetched last. Nothing is written.
rem READ-ONLY: nothing in the camera's memory or settings is changed. Extra options are passed on, e.g.  --dry-run  --selftest
cd /d "%~dp0"
echo ==== A9 III open gate probe register, kit %VERSION%: a9m3_run.py regs; regs a7cc27a3 ====
echo A9 III open gate test kit %VERSION% (build 524ba4ccc379b2f59d399da57d8410af) - Copyright (C) 2026 Arcane Lantern, https://github.com/ArcaneLantern
echo GPL-3.0-only with additional terms (see NOTICE). No warranty: patching a camera is at your own risk.
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
set /p FWV=Firmware version shown in the camera's menu (Setup, Version), e.g. 4.00:
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\a9m3_run.py" regs --go --firmware-shown %FWV% %*
echo.
echo The results are in windows\camera_private (newest folder). Zip that folder and send it back.
echo (A9 III open gate probe register, kit %VERSION%, finished)
pause
