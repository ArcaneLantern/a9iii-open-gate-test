@echo off
rem SPDX-License-Identifier: GPL-3.0-only
rem Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
rem Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
rem For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
rem never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
set "VERSION=0.15"
title A9 III open gate 5.7k manual focus - kit %VERSION%
rem A9 III (firmware 4.00): open_gate_5.7k WITHOUT AUTOFOCUS (kit 0.14; only if test21 did not work while test20 did, and after open_gate_4k_manual_focus made a good file): D5, F16, P16, K19, S16. AUTOFOCUS IS KNOWINGLY WRONG: focus by hand. NTSC/PAL Selector: NTSC. No HDMI cable. Not XAVC S-I 4K. A fast card, V60 or CFexpress Type A. MOVIE FIRST, before you connect USB: battery out for 10 seconds, switch on, set Movie to full-frame 4K at 24p (XAVC HS 4K or XAVC S 4K), SteadyShot Off, Distortion Comp. Off, wait for the picture and take a photo of it, dial back to Still, wait 10 seconds. The script checks this and writes nothing otherwise. EXPECTED in Movie: no breaks, normal colours, more of the scene above AND below than in your photo, filling the rear screen. REC only if the picture is right. The closing read-only session follows by itself (unplug, Movie, replug). Put back: battery out for 10 seconds.
rem NOT YET RUN ON AN A9 III: checked in emulation only. WRITES into the camera's memory (not firmware, not settings). The battery out for 10 seconds returns it to stock (kit 0.14: the power switch alone may keep the recording part).
cd /d "%~dp0"
echo ==== A9 III open gate 5.7k manual focus, kit %VERSION%: a9m3_apply.py 5.7k --manual-focus --movie-check (c3733fcf151e); check 105a68bb state cee81840 D5 ea46d614 F16 2963530b P16 92a0d2d8 K19 3f8aaccf S16 d0a94843 ====
echo A9 III open gate test kit %VERSION% (build 524ba4ccc379b2f59d399da57d8410af) - Copyright (C) 2026 Arcane Lantern, https://github.com/ArcaneLantern
echo GPL-3.0-only with additional terms (see NOTICE). No warranty: patching a camera is at your own risk.
if not exist ".venv\Scripts\python.exe" (
  echo Python environment missing: run setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B "tools\camera_tests\CT6_memory_read_check\a9m3_apply.py" 5.7k --manual-focus --movie-check %*
echo.
echo (A9 III open gate 5.7k manual focus, kit %VERSION%, finished)
pause
