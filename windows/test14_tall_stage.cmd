@echo off
rem SPDX-License-Identifier: GPL-3.0-only
rem Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
rem Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
rem For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
rem never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
set "VERSION=0.8"
title A9 III open gate test14 tall stage - kit %VERSION%
rem A9 III (firmware 4.00): TEST 14 (kit 0.8, only after test13 showed no breaks; cold boot, SteadyShot OFF): the tall stage (T5), V18 (the tall list as a copy) and DFECore table D (G16). EXPECTED in Movie: the STOCK 16:9 framing over the whole frame, no breaks, REC works (24p / 25p). Record 2 s; the closing dump, then probe_register in Movie standby. Put back: switch the camera off.
rem UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). Every power-on returns it to stock: the power switch, a battery pull or a restart of the camera core (kit 0.5: each restores the camera from its warm-boot image).
cd /d "%~dp0"
echo ==== A9 III open gate test14 tall stage, kit %VERSION%: a9m3_apply.py test14 --movie-check (cfef72404867); check 105a68bb T5 5515805e V18 302a0fb3 G16 f277a8d5 ====
echo A9 III open gate test kit %VERSION% (build 524ba4ccc379b2f59d399da57d8410af) - Copyright (C) 2026 Arcane Lantern, https://github.com/ArcaneLantern
echo GPL-3.0-only with additional terms (see NOTICE). No warranty: patching a camera is at your own risk.
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\a9m3_apply.py" test14 --movie-check %*
echo.
echo (A9 III open gate test14 tall stage, kit %VERSION%, finished)
pause
