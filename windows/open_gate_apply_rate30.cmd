@echo off
rem SPDX-License-Identifier: GPL-3.0-only
rem Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
rem Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
rem For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
rem never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
set "VERSION=0.11"
title A9 III open gate apply rate30 - kit %VERSION%
rem A9 III (firmware 4.00): the open gate with 29.97p as well as 23.98p and 25p: the read-only check, then L5, L16, M19, J19, S16, all in ONE USB session. Only after the 23.98p / 25p result is known.
rem UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). Every power-on returns it to stock: the power switch, a battery pull or a restart of the camera core (kit 0.5: each restores the camera from its warm-boot image).
cd /d "%~dp0"
echo ==== A9 III open gate apply rate30, kit %VERSION%: a9m3_apply.py apply --rate30 (b2ba73a1d229); check 105a68bb L5 511d7718 L16 569fe019 M19 86cf3a67 J19 193d495d S16 d0a94843 ====
echo A9 III open gate test kit %VERSION% (build 524ba4ccc379b2f59d399da57d8410af) - Copyright (C) 2026 Arcane Lantern, https://github.com/ArcaneLantern
echo GPL-3.0-only with additional terms (see NOTICE). No warranty: patching a camera is at your own risk.
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\a9m3_apply.py" apply --rate30 %*
echo.
echo (A9 III open gate apply rate30, kit %VERSION%, finished)
pause
