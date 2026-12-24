@echo off
rem SPDX-License-Identifier: GPL-3.0-only
rem Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
rem Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
rem For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
rem never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
set "VERSION=0.13"
title A9 III open gate test17 start sets control - kit %VERSION%
rem A9 III (firmware 4.00): TEST 17 (kit 0.12; SteadyShot OFF): the control for the new route. The camera core sends two small register sets into the front end with EVERY frame of Movie. A16 makes them longer, in camera-core memory, with the front end's OWN 4K values, and switches them on with two words written last. MOVIE FIRST, before you connect USB: battery out for 10 seconds, switch on, set Movie to full-frame 4K at 24p (XAVC HS 4K or XAVC S 4K), wait for the picture and take a photo of it, dial back to Still, wait 10 seconds. The script checks this and writes nothing otherwise. EXPECTED in Movie: EXACTLY the stock picture. Record 2 s. The closing read-only session follows by itself (unplug, Movie, replug): its PROOF line must say the camera core SENT the kit's sets. Put back: switch the camera off.
rem UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). Every power-on returns it to stock: the power switch, a battery pull or a restart of the camera core (kit 0.5: each restores the camera from its warm-boot image).
cd /d "%~dp0"
echo ==== A9 III open gate test17 start sets control, kit %VERSION%: a9m3_apply.py test17 --movie-check (9eb9e147b91b); check 105a68bb state cee81840 A16 2e8c85a1 ====
echo A9 III open gate test kit %VERSION% (build 524ba4ccc379b2f59d399da57d8410af) - Copyright (C) 2026 Arcane Lantern, https://github.com/ArcaneLantern
echo GPL-3.0-only with additional terms (see NOTICE). No warranty: patching a camera is at your own risk.
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\a9m3_apply.py" test17 --movie-check %*
echo.
echo (A9 III open gate test17 start sets control, kit %VERSION%, finished)
pause
