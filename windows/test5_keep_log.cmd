@echo off
rem SPDX-License-Identifier: GPL-3.0-only
rem Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
rem Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
rem For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
rem never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
set "VERSION=0.15"
title A9 III open gate test5 keep log - kit %VERSION%
rem A9 III (firmware 4.00): TEST 5 WITH KEEP-LOG (only if test5 restarted the camera; cold boot first, SteadyShot OFF): the read-only check, then N16 (two branches of the camera core's code, in its memory only: its two forced restarts off, so that its text log survives), then test5's P5. If the camera core refuses the mode the camera does NOT restart: expect a frozen, glitching or black view in Movie. Leave it as it is, replug for the closing dump (it reads the log), then TAKE THE BATTERY OUT for 10 seconds: the camera does not recover by itself.
rem NOT YET RUN ON AN A9 III: checked in emulation only. WRITES into the camera's memory (not firmware, not settings). Every power-on returns it to stock: the power switch, a battery pull or a restart of the camera core (kit 0.5: each restores the camera from its warm-boot image).
cd /d "%~dp0"
echo ==== A9 III open gate test5 keep log, kit %VERSION%: a9m3_apply.py test5 --keep-log --movie-check (c3733fcf151e); check 105a68bb N16 65a5796a P5 cfcfec77 ====
echo A9 III open gate test kit %VERSION% (build 524ba4ccc379b2f59d399da57d8410af) - Copyright (C) 2026 Arcane Lantern, https://github.com/ArcaneLantern
echo GPL-3.0-only with additional terms (see NOTICE). No warranty: patching a camera is at your own risk.
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\a9m3_apply.py" test5 --keep-log --movie-check %*
echo.
echo (A9 III open gate test5 keep log, kit %VERSION%, finished)
pause
