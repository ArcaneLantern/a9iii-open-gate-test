@echo off
rem SPDX-License-Identifier: GPL-3.0-only
rem Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
rem Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
rem For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
rem never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
set "VERSION=0.12"
title A9 III open gate test18 start sets full height - kit %VERSION%
rem A9 III (firmware 4.00): TEST 18 (kit 0.12; only after test17 looked stock and its PROOF line said SENT; SteadyShot OFF): test6's sensor step (D5), then the front end's full-height values with every frame and the picture records counted in the same rows (Z16). MOVIE FIRST, before you connect USB: battery out for 10 seconds, switch on, set Movie to full-frame 4K at 24p (XAVC HS 4K or XAVC S 4K), wait for the picture and take a photo of it, dial back to Still, wait 10 seconds. The script checks this and writes nothing otherwise. EXPECTED in Movie: NO horizontal breaks, normal colours, a normal 16:9 picture that shows about 9 percent MORE of the scene above and less below. AUTOFOCUS IS KNOWINGLY WRONG in this test: focus by hand. Do NOT press REC unless the picture is right. The closing read-only session follows by itself. Put back: switch the camera off.
rem UNTESTED ON AN A9 III. WRITES into the camera's memory (not firmware, not settings). Every power-on returns it to stock: the power switch, a battery pull or a restart of the camera core (kit 0.5: each restores the camera from its warm-boot image).
cd /d "%~dp0"
echo ==== A9 III open gate test18 start sets full height, kit %VERSION%: a9m3_apply.py test18 --movie-check (7a7aafc6c96c); check 105a68bb state cee81840 D5 ea46d614 Z16 d51576c2 ====
echo A9 III open gate test kit %VERSION% (build 524ba4ccc379b2f59d399da57d8410af) - Copyright (C) 2026 Arcane Lantern, https://github.com/ArcaneLantern
echo GPL-3.0-only with additional terms (see NOTICE). No warranty: patching a camera is at your own risk.
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\a9m3_apply.py" test18 --movie-check %*
echo.
echo (A9 III open gate test18 start sets full height, kit %VERSION%, finished)
pause
