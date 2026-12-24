@echo off
rem SPDX-License-Identifier: GPL-3.0-only
rem Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
rem Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
rem For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
rem never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
set "VERSION=0.14"
title A9 III open gate test5 stock layouts - kit %VERSION%
rem A9 III (firmware 4.00): TEST 5 (kit 0.4, run on 2026-12-06: it held in standby and restarted at REC; cold boot, SteadyShot OFF): all of test1 (L5) except the phase-detect layouts, which stay the 4K's own (stock): the column map, the tables, the picture records and the stored records. EXPECTED in Movie if the camera core takes it: the whole 3:2 sensor squeezed into the 16:9 view. Record 2 s, then the closing read-only dump reads the camera core's text log. HOLDS: L5's layouts were what the camera refused. RESTARTS: the picture records or the ratio were.
rem RAN ON AN A9 III (the date above). WRITES into the camera's memory (not firmware, not settings). Every power-on returns it to stock: the power switch, a battery pull or a restart of the camera core (kit 0.5: each restores the camera from its warm-boot image).
cd /d "%~dp0"
echo ==== A9 III open gate test5 stock layouts, kit %VERSION%: a9m3_apply.py test5 --movie-check (ba6d836e8b4d); check 105a68bb P5 cfcfec77 ====
echo A9 III open gate test kit %VERSION% (build 524ba4ccc379b2f59d399da57d8410af) - Copyright (C) 2026 Arcane Lantern, https://github.com/ArcaneLantern
echo GPL-3.0-only with additional terms (see NOTICE). No warranty: patching a camera is at your own risk.
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\a9m3_apply.py" test5 --movie-check %*
echo.
echo (A9 III open gate test5 stock layouts, kit %VERSION%, finished)
pause
