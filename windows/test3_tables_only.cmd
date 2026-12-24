@echo off
rem SPDX-License-Identifier: GPL-3.0-only
rem Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
rem Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
rem For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
rem never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
set "VERSION=0.14"
title A9 III open gate test3 tables only - kit %VERSION%
rem A9 III (firmware 4.00): TEST 3 (kit 0.3, run on 2026-12-05: it held, purple picture; cold boot, SteadyShot OFF): L5's tables and stored records (column map, read-out, stream-0 vertical, 678 phase-detect rows, LC, geometry band) with the STOCK picture records and phase-detect layouts. EXPECTED in Movie: a 16:9 picture moved UP by about 9%, as test0. Record 2 s; the closing read-only dump then reads the camera core's FW: lines. A restart: the tables are what the camera core refuses.
rem RAN ON AN A9 III (the date above). WRITES into the camera's memory (not firmware, not settings). Every power-on returns it to stock: the power switch, a battery pull or a restart of the camera core (kit 0.5: each restores the camera from its warm-boot image).
cd /d "%~dp0"
echo ==== A9 III open gate test3 tables only, kit %VERSION%: a9m3_apply.py test3 --movie-check (ba6d836e8b4d); check 105a68bb F5 655606a0 ====
echo A9 III open gate test kit %VERSION% (build 524ba4ccc379b2f59d399da57d8410af) - Copyright (C) 2026 Arcane Lantern, https://github.com/ArcaneLantern
echo GPL-3.0-only with additional terms (see NOTICE). No warranty: patching a camera is at your own risk.
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\a9m3_apply.py" test3 --movie-check %*
echo.
echo (A9 III open gate test3 tables only, kit %VERSION%, finished)
pause
