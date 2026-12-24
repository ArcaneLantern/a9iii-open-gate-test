# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
"""A9 III (ILCE-9M3) firmware 4.00: apply, or put back, the open-gate state in the camera's MEMORY.

  python a9m3_apply.py test17 | test18 | test19  [--dry-run]                     (kit 0.12: Movie's start sets; put back = switch off)
  test10 | test11 (kit 0.6) and test12 | test13 | test14 | putback-test12 (kit 0.8) are WITHDRAWN (kit 0.9): each writes the DFE bank
  register 0xe3000470, and after kit 0.8's test12 (2026-12-09) Movie restarted the camera. test15 | test16 (kit 0.11) are WITHDRAWN
  (kit 0.12): they changed the wrong record set. All are refused: see WITHDRAWN below.
  python a9m3_apply.py test7 | test8 | test9  [--dry-run]                        (kit 0.5: run 2026-12-06; the probe, a9m3_run.py probe)
  python a9m3_apply.py putback-test7 | putback-test8 | putback-test9  [--dry-run]  (H6 / E17 + D6 / G17 + E17 + T6)
  python a9m3_apply.py test5 | test6  [--dry-run]                                (kit 0.4: run 2026-12-06)
  python a9m3_apply.py putback-test5 | putback-test6  [--dry-run]                 (P6 / D6: put back that test only)
  python a9m3_apply.py test3 | test4  [--dry-run]                                (kit 0.3: run 2026-12-05)
  python a9m3_apply.py putback-test3 | putback-test4  [--dry-run]                 (F6 / Q6: put back that test only)
  python a9m3_apply.py test0 | test1 | test2  [--dry-run]                         (the first diagnostics, run 2026-12-04)
  python a9m3_apply.py putback-test0  [--dry-run]                                 (B6: put back test0 only)
  python a9m3_apply.py apply    [--no-screen] [--no-meta] [--no-si] [--real-rows] [--rate30] [--dry-run]
  python a9m3_apply.py putback  [--no-screen] [--no-si] [--real-rows] [--dry-run]
  python a9m3_apply.py screen | screen-putback  [--dry-run]
  python a9m3_apply.py keeplog-putback  [--dry-run]                              (N17: the keep-log step put back; K17: the one of kits before 0.13)
  every one also takes --selftest (each step's self-test, nothing sent), --replug and --movie-check (below); test17 to test19 take neither
  --replug nor --keep-log: their Movie-mode check is part of the one session
  a test or apply also takes --keep-log (N16 first); a put back takes --keep-log too (N17, K17 last). See KEEP THE LOG below.

WHAT HAS RUN ON AN A9 III: test0, test1, test3 to test8, test12, test15, test16 and the read-only probes; what each showed is told below. The
open gate itself (apply) and kit 0.12's test17 to test19 have NOT: built from the 4.00 firmware files and checked in emulation only.

ONE USB SESSION: every step of a run goes to the camera in ONE service session (one_session.py): one wait for the camera as a USB drive,
no unplugging between steps. A run that writes (apply, screen, the tests) starts that session with the kit's READ-ONLY check
(check_readonly's library): nothing is written unless it says VERDICT READY, so no separate check_readonly run is needed first. Each step
is still the pinned library, run by a9m3_run.py's own per-library code; the session stops at the first step that does not end in DONE or
NOTHING TO DO. Before the camera, the whole plan runs on the simulated camera.
  --replug       the old way: each step in its own USB session, with an unplug and replug in between (and the newest saved
                 check_readonly must say READY first)
  --movie-check  after apply, screen or a test: the closing read-only dump in Movie (a second connection; see below). Off by default;
                 the test launchers pass it: a camera-core restart can be quick and easy to miss, and that dump reads the logs that show one.
  --dry-run / --selftest also run the whole plan as ONE simulated session (not with --replug).

The A9 III port (2026-11-30; the A7R V kit's scripts on the A9 III's own designs) of the open-gate state that works on the A7 IV, A7S III
and FX3: a true 3840x2560 file of the whole 3:2 sensor, shown at 3:2 on the rear screen. How it is built (modding/A9M3_PORT.md section 7
and its part notes):
  - The A9 III reads its full-frame 4K picture (modes 0x820 and 0x8c0) unbinned at full width from a 16:9 window of the 6000x4000 sensor
    (6018x3372, register-matrix column 9). One stock mode (0x5002) reads the full height in the SAME sensor mode (column 7). L5 switches
    the two 4K modes to column 7 in the column map (as the A7 IV's working design switched its 4K mode to a full-height column), takes
    0x5002's read-out and vertical window rows, the full-height phase-detect layouts, and squeezes the 6042x4020 first stage into the
    stock 4384x2466 first-scaler picture (the A7 IV's ogsq_v3 method). 0x2820 / 0x28c0 keep column 9.
    --real-rows uses R5 instead: the same read-out, and the first scaler makes a 4384x2560 picture (the A7 IV's ogh2560_v1 shape).
  - L16 makes the 4K output 3840x2560; L19 sets up the XAVC HS 4K and XAVC S 4K encoders and the MP4 headers for it at 23.98p and 25p; I19
    does the same for XAVC S-I 4K (--no-si leaves it out). --rate30 uses M19 and J19 in their places: the same with 29.97p as well.
  - S16 fills the 3:2 rear screen with the picture and moves the focus frames with it (the A7 IV's lcdfill_v2 on this body's display
    code). It is sent only if the read-only check reads rear panel type 3 (3:2), which is what this camera is expected to have. The
    viewfinder is left as it is.
  - No raw-write-buffer step (the stock buffer holds the taller first stage, with a margin of 38 rows), no C-key preview routine, no
    De-Squeeze menu on this kit.

  WHAT THE FIRST RUN SHOWED (2026-12-04, kit 0.2). test0 survived Movie and a recording (with a magenta cast): the camera core accepts
  0x5002's full-height set-up (column 7) under a 4K movie mode. test1 (L5) restarted the camera on Movie at pc 0x51118a, 'S-Ele Refresh
  ng force exception': that is NOT rows that never came. The function counts frames on which a camera-core set-up stage (one of
  CAM_ParamSetL0/L1/L2, CLV_ParamSet, Sync_SetCAM_IIFPre, Sync_SetCLV_IIFPre, CLV_Start, CAM_StartL1, CAM_startL0, ...) refused its
  parameters, and forces the restart on the 11th. Each stage first logs `FW: <stage> Error 0x..`; kit 0.2's dump did not capture it.
  KIT 0.3: the dump searches the camera core's whole log memory for those lines, and two tests split L5 in two:
    test3  F5 only (fhtab_a9m3_v1): L5's tables and stored records (column map, read-out, stream-0 vertical, stream-1 678 phase-detect
           rows, LC, geometry band) with the STOCK picture records and phase-detect layouts. EXPECTED: a 16:9 picture moved up about 9%,
           as test0. A restart: the tables are what a camera-core stage refuses.
    test4  Q5 only (ogsqt_a9m3_v1): all of L5 plus the timing rows' second pair in 0x5002's form (the 60 Hz and 50 Hz timing tables;
           stored record +0x34 / +0x38 follow). A restart: send the dump, its FW: line names the stage.
  WHAT KIT 0.3 SHOWED (2026-12-05): test3 HELD (no restart): the camera core runs 0x5002's full-height sensor set-up under a 4K movie
  mode with L5's tables and stored records; the picture was purple all over, no banding. test4 restarted exactly as test1 (pc
  0x51118a): the refusal is in what L5 adds over test3: the picture records, the phase-detect layouts or the stored ratio 27/32. And
  the phase-detect set-up of every design so far is not column 7's own (stream-1 0 / 6 / 678 against 0x5002's 3 / 4 / 224; L5's
  layouts differ from 0x5002's in 66 and 44 fields). KIT 0.4:
    test5  P5 only (ogsqspd_a9m3_v1): L5 with the 4K's own (stock) phase-detect layouts: the picture records, 27/32 and test3's tables.
           Holds: L5's layouts were the refusal. Restarts: the picture records or the ratio. EXPECTED if it holds: the whole 3:2
           sensor picture squeezed into the 16:9 view.
    test6  D5 only (fhpd_a9m3_v1): test3 with 0x5002's own phase-detect set-up (stream-1 [9] / [10] / [13] = 3 / 4 / 224 and both
           layouts byte for byte from 0xe17cb0 / 0xe17f60). EXPECTED: test3's picture (16:9 moved up about 9%); watch the colour
           (test3 was purple), whether autofocus works, and any restart.
  WHAT KIT 0.4 SHOWED (2026-12-06): test6 HELD and RECORDED at full sensor height (purple); test5 held in standby (so L5's layouts were
  the refusal) and restarted at REC. The clip had five horizontal breaks: six slices of 576 sensor rows, about 108 rows missing between
  them. The cause (work/a9m3_trace/COLOUR_TRACE.md, TEST5_TRACE.md): the DFE between the sensor and the picture records keeps its own
  set-up per drive mode, which no design had changed: a register list per mode id (the 4K list: 95 window blocks, 3,456 rows out),
  copied at start-up into the DFE's own memory, and DFECore tables per mode index (table D: skip 44, pass 3,396). KIT 0.5:
    probe  (a9m3_run.py probe, READ-ONLY, first) the check, then four pages of the DFE's memory, compared with the file's copy.
    test7  H5 only (fhpd35_a9m3_v1): test6 plus one byte, register-matrix row 20 column 7 (sensor register 0x35) 0x80 -> 0x00: the form
           the 4K DFE list is set for. EXPECTED: test6's picture, breaks included; the colour lead (not proven).
    test8  D5 + E16 (dfelist_a9m3_v2): test6, then the 4K DFE list at full-height values (114 blocks, 4,104 rows, and the register paired
           with sensor register 0x35 in 0x80's form) in the IMAGE's copy, then a POWER-SWITCH CYCLE. The camera core copies its lists into
           the DFE only when it starts (Init_DFE); the DFE's own memory is behind a window it never turns to that list again
           (work/a9m3_trace/DFE_WINDOW.md), so nothing writes there. Whether the power switch restarts the camera core from memory that
           keeps the patch is not known on the A9 III: the closing dump shows it. EXPECTED if it does: no breaks, the 16:9 picture
           moved up about 10 %. If the patch is gone after the switch: test8 cannot work this way (report it).
    test9  T5 + E16 + G16 (ogstage_a9m3_v1, dfecore_a9m3_v1), then the same power-switch cycle: the tall stage: picture records for
           4,020 rows from DFE-output row 56, the DFE list as test8, and DFECore table D rows 18 / 19 at skip 56, pass 4,020 (the table
           and its RAM copies). Only after test8 showed no breaks. EXPECTED: the stock 16:9 framing over the whole frame, REC works.
           24p / 25p only (0x820 at 29.97p has a 3,640-line DFE raster).
  WHAT KIT 0.5 SHOWED (2026-12-06): test7 gave no picture at all (0x35 is a read-out format setting: the colour lead is refuted).
  test8 / test9 came back stock after the power switch: the kernel log shows that EVERY A9 III power-on (power switch, battery, restart)
  restores the camera core from its warm-boot image, so a change in memory never survives a switch-off and the camera core only ever
  copies the stock lists into the DFE. The probe showed that the DFE window holds none of the start-up banks in standby. KIT 0.6 writes
  the 4K list where the DFE reads it, through its window, in the USB session (W16, a9m3win_v1; modding/A9M3_PORT.md section 17):
    W16    reads the guards (the 4K modes' table entry; the image's copy of the 4K list is stock 4.00; an 8-byte read and write of the same
           bytes on ordinary RAM first; the window register read six times, 100 ms apart, the same plausible value), turns the window to
           the 4K list's bank (one 8-byte write, read back), compares the WHOLE bank with the firmware's copy (it must be stock outside the
           list's lines and each line stock or already new), writes the 83 words in 11 runs of 64-byte lines, each run with a check of the
           register before and after and a read back, and turns the window back where it was. Any failure puts back every run and the
           register (NOT DONE); a window that moves by itself stops it at once (UNDO INCOMPLETE: switch the camera off).
           It lasts until the camera is switched off: there is no put back step, the next power-on copies the stock lists again.
    test10 D5 + W16: test6 (0x5002's full-height read-out with its phase-detect set-up), then the 4K DFE list at full height. EXPECTED: NO
           horizontal breaks; a normal 16:9 picture moved UP by about 10 % of its height. Watch the colour and autofocus.
    test11 T5 + W16 + G16: the tall stage (test9's design) with the list written through the window. Only after test10 showed no breaks.
           EXPECTED: the stock 16:9 framing over the whole frame, REC works. 24p / 25p only.
  While test10 or test11 is applied use only full-frame 4K at 24p / 25p: the DFE list is shared by 0x820 / 0x8c0 / 0x2820 / 0x28c0.
  WHAT KIT 0.6 SHOWED (2026-12-07): W16 refused in its read-only part, nothing was written. The window register 0xe3000470 read
  0x8000100001080000 (the same six times); W16 wanted a 64-bit bank address. Neither half is a value any list in the firmware writes.
  KIT 0.7 writes nothing: probe_register (a9m3_run.py regs, a9m3regs_v1, READ-ONLY) reads the register as 8 and as 4 + 4 bytes, the
  window, and the DFE driver's copy lists in coprocessor RAM, and says which list's bank the window shows next to what the register
  reads. Run it in stills, then in Movie standby. test10 / test11 stay here (not on the launchers): W16 would refuse again.
  WHAT KIT 0.7 SHOWED (2026-12-08): the register reads 0 (it does not read back the bank), the window rests on a bank no list names,
  and the DFE copies the 4K list from its OWN memory at every Movie start, from the address in the 4K modes' table entry 0xfd3fcc
  (work/a9m3_trace/LIST_FETCH.md). KIT 0.8 (a9m3copy_v1, modding/A9M3_PORT.md sections 22-23) never changes a list the DFE uses:
    W18 / V18  read the guards (the table entry {0x0f8149a0, 132}; the image's copy of the 4K list stock 4.00; 8- and 4-byte reads and
           writes of the same bytes on ordinary RAM), turn the window to bank 0x0f828000 and CONFIRM it by its contents (its first
           10,752 bytes must be the start-up copy, byte for byte; the register cannot be read back), check that the unused area
           0x0f82b000 is empty, write a whole 4K list there (4,224 bytes, two writes, each after a check of the window and with a read
           back), check the whole bank and the copy again, turn the window to 0x0f800000, and only THEN point the table entry's first
           word at the copy (one 4-byte write in coprocessor RAM). Any doubt before that last write: the entry stays stock, so the DFE
           keeps the stock list. W18 copies the STOCK list (the plumbing check), V18 the TALL list (dfelist_a9m3_v1's 83 words).
    U18    the table entry back to the stock list (coprocessor RAM only). It all lasts until the camera is switched off.
    test12 W18 alone. EXPECTED: Movie looks EXACTLY stock. Then probe_register in Movie standby, without switching off: its line
           "the DFE's last list fetch" must name the kit 0.8 COPY at 0x0f82b000: the proof that the DFE takes a list from there.
           A broken picture or a restart: the DFE cannot use the copy (switch off; nothing persists). Put back: test12_putback (U18).
    test13 D5 + V18 (test10 in the new form): test6's full-height read-out and the 4K list at full height. EXPECTED: NO horizontal
           breaks; a normal 16:9 picture moved UP by about 10 % of its height. Only after test12 worked. Put back: switch off.
    test14 T5 + V18 + G16 (test11 in the new form). Only after test13 showed no breaks. EXPECTED: the stock 16:9 framing over the whole
           frame, REC works. 24p / 25p only. Put back: switch off.
  While test12, test13 or test14 is applied use only full-frame 4K at 24p / 25p: the list is shared by 0x820 / 0x8c0 / 0x2820 / 0x28c0.
  WHAT KIT 0.8 SHOWED (2026-12-09; modding/A9M3_PORT.md section 24): test12's W18 read the register (0x8000000000000000), turned it to
  bank 0x0f828000, found that the window did NOT show that bank's start-up data and wrote nothing to the DFE; it turned the register to
  0x0f800000 and stopped (the table entry stayed stock). Movie then RESTARTED the camera. The two register writes were the only change,
  and the read-only kits 0.6 / 0.7 were each followed by a working Movie: the register write is the likely cause.
  WITHDRAWN (kit 0.9): every step that writes 0xe3000470 (W16, W18, V18) and the tests built on them (test10, test11, test12, test13,
  test14; putback-test12 goes with test12). This script refuses them, even as a dry run; a9m3_run.py refuses to send W16 / W18 / V18 /
  U18 (their --selftest and --dry-run stay, for the records). test4 --keep-log is refused too: it froze the camera in Movie and the PC
  no longer saw it (2026-12-09), so the closing dump cannot read the log.
  WHAT KIT 0.10 SHOWED (2026-12-16; modding/A9M3_PORT.md section 30): probe_state found the front end's memory ASLEEP (self-refresh) in
  stills and in Movie standby, and the window's locks free: the camera core wakes that memory only while it sends its own lists, so no
  read or write of the window from the USB session can be trusted. The Movie-entry trace (section 31) found that at every Movie entry
  the camera core sends small register record sets of its own into the front end, from its own memory; the last one (mode code 0x6f's
  closing set, 19 records) goes after the 4K list. KIT 0.11 (work/a9m3_recset/RECSET_DESIGN.md, section 32) writes nothing near the
  front end:
    C16 / X16  (the level 16 code) write a longer closing set of 44 records (25 extra, then the 19 stock ones) into camera-core memory
           that is unused after start-up (the firmware image's start-up copy of the Super 35 list 0x0f8266e0, 0xff2780..0xff2d20), then,
           LAST, one switch word (struct 0xfcc0c0 word 1: 0xfcc770 -> 0xff2780). Until that last 4-byte write the camera is exactly
           stock. At the next Movie entry the camera core sends the longer set itself, with its own locks and timing. C16 = the control
           (the 4K list's own values), X16 = dfelist_a9m3_v1's 83 full-height values. No put back step: switch the camera off.
    test15 C16 alone. EXPECTED: Movie looks EXACTLY stock. Then probe_state in Movie standby, without switching off: its line "the
           closing record set queued last" must say 44 records (stock: 19): the proof that the camera core sent the longer set.
    test16 D5 + X16: test6's full-height read-out, and the 4K list's 83 values at full height sent by the camera core. EXPECTED: NO
           horizontal breaks; a normal 16:9 picture moved UP by about 10 % of its height. Only after test15 worked. Put back: switch off.
  WHAT KIT 0.11 SHOWED (2026-12-21; modding/A9M3_PORT.md sections 33-34, work/a9m3_startset/START_SETS.md): the route works (the camera core sent
  44 records, no restart, stock picture), but the set it grew is the one sent when Movie ENDS, so test16 looked as test6: the full-height
  picture, purple, with breaks. Movie has two more sets, which go out with EVERY frame ("sgc pre process" and "sgc post process"). And
  four sides count the rows of a frame and must say the same: the sensor, the front end (97 registers), the picture records and the
  autofocus layouts. KIT 0.12:
    A16 / Z16 / O16  (the level 16 code) build a longer pair of those two sets (the front end's values, then the six stock records of each)
           in the same unused memory, 0xff2780, and switch both words of struct 0xfcc0c0 LAST. Until then the camera is exactly stock.
           A16 = the control (the front end's own 4K values). Z16 = the full-height values (114 blocks, 4,218 rows), and the two picture
           records counted in rows of 114 blocks, on test6's sensor step D5. O16 = Z16's, and the two autofocus layouts for 114 rows, on its
           own sensor step Y5 (test3's tables with the autofocus rows of Sony's own full-height modes, 3 / 6 / 678).
    MOVIE FIRST: the values fit one Movie mode, so the camera must have shown full-frame 4K at 24p (23.98p), SteadyShot Off, in this power-on
           before the test is applied. After the read-only check the session reads which mode Movie last ran (the state probe, also
           read-only) and stops before any write if it was another. The write steps check the same words again.
    test17 A16 alone. EXPECTED: Movie looks EXACTLY stock. The closing session's PROOF line must say the camera core SENT the sets.
    test18 D5 + Z16. EXPECTED: NO breaks and normal colours (that the purple goes with the breaks is inferred, not proven); a normal 16:9
           picture that shows about 9 % MORE of the scene above and less below. AUTOFOCUS IS KNOWINGLY WRONG in this test. If the front end
           does not follow: a band at the bottom as in test5. NO REC unless the picture is right.
    test19 Y5 + O16. The same with working autofocus. Only after test18 looked right: if the front end does not follow, it restarts.
  The closing session of these tests reads the state probe and the dump in ONE connection. Put back: switch the camera off (no put back step).
  While one is applied change NO setting: no other format, frame rate, crop (APS-C S35), S&Q or SteadyShot mode. The sets serve every Movie format.
  test15 / test16 (kit 0.11) are WITHDRAWN: their steps C16 / X16 grew the release set. test17 and test18 take their places.
  Kit 0.5's tests, kept (not on the launchers any more):
  Kit 0.4's tests, kept:
  Kit 0.3's tests, kept:
  The first tests (kit 0.1 / 0.2), kept: A restart is harmless (the patch is memory only; the camera comes back stock).
    test0  B5 only (fhband_a9m3_v1): only the column map (9 -> 7) and 0x5002's read-out rows; the picture records and every other table
           stay stock, so the image stage asks only for its stock 3,396 rows and takes them from the top. EXPECTED if the sensor reads
           its full height: the stock 3840x2160 picture moves UP by about 9% of its height (more visible above, less below). Exactly the
           stock framing: the camera did not take the full-height set-up. A restart: stop, and send the dump.
    test1  L5 only (the squeezed full-height sensor step, nothing else)
    test2  R5 only (the same read-out, the first scaler makes 4384x2560)
  each followed by the closing read-only dump (the launchers pass --movie-check). This body has no bottom-band step (the T5 of other
  kits): test5 and test6 here are the kit 0.4 diagnostics above.
  Every sensor step refuses a camera that holds another sensor step's state: put a test back (or cold boot) before the next.

  apply    L5 sensor side (ogsq_a9m3_v1), L16 output size (outsz2560_a9m3_v1), L19 encoder side (ogfile2560_hs_s_a9m3_v2), I19 XAVC S-I 4K
           (ogfilesi2560_a9m3_v1), S16 screen at 3:2 (lcdfill_a9m3_v1), after the read-only check in the same session. --no-screen leaves
           out S16; --no-meta uses N19 (the MP4 headers keep 3840x2160); --no-si leaves out I19; --real-rows uses R5 for L5; --rate30 uses
           M19 and J19 (29.97p as well). A step that finds its bytes already applied says NOTHING TO DO and counts as passed.
  putback  the reverse: S17, J20, M20, L17, L6 (R6 with --real-rows; steps that find stock say NOTHING TO DO). J20 and M20 put back
           whichever encoder steps were applied (I19 or J19; L19, N19 or M19). A cold boot (battery out for 10 seconds) also undoes everything.
  screen / screen-putback   only the screen step or its put back.

KEEP THE LOG (--keep-log, kit 0.4 option; since kit 0.13 keeplog_a9m3_v2). When the camera core refuses a mode it
forces a restart (S-Ele Refresh at pc 0x51118a; also its watchdog), and a restart wipes the camera core's text log, the lines that say
which set-up stage refused and why. N16 changes TWO BRANCHES of the camera core's code, in its memory only, so that it always takes the way
past its forced exceptions; it is sent right after the read-only check, before the test's own step. Then a refused mode
does NOT restart the camera: the camera core keeps retrying (expect a frozen, glitching or black view in Movie), and the closing dump in
the same power-on reads the log. THE CAMERA DOES NOT RECOVER BY ITSELF while it is on: after the closing session take the battery out for
10 seconds (the power switch is not enough). Run a test without it first; if that test restarts the camera, run it again after a cold
boot with --keep-log (the launchers test1_keep_log, test5_keep_log, test6_keep_log; not test4: see WITHDRAWN). keeplog-putback (N17) puts the
branches back; a battery pull does the same.
Kits 0.4 to 0.12 did it another way (K16, keeplog_a9m3_v1): they set the debug byte 0x1b03136 to 0x40, and that byte lies in a block that the
camera saves at a normal switch-off and loads at each start (item 0x30072). So keeplog-putback also ends with K17, which writes that byte back
to 0x00 if it is 0x40. K16 is no longer sent. (On the one A9 III that ran it, on 2026-12-06 and 2026-12-09, every later dump read 0x00.)

The closing session (--movie-check: apply, screen and the tests): the script asks for Movie and an unplug and replug and runs the read-only
dump itself, which reads whether the camera restarted (kernel log, coprocessor log), what the two stored records program (the window),
the register matrices' column map, the resize view, the panel types and the screen state. Nothing is written in that session.

Rules it keeps:
- It writes only after the read-only check of this kit says VERDICT READY: in the same session (the default), or, with --replug, the
  newest saved check_readonly.
- The screen step S16 is sent only if that check reads rear panel type 3 (3:2). Any other value stops the run before anything is written,
  with the line to use --no-screen.
- It stops at the first step that does not end in DONE or NOTHING TO DO, and says what state that leaves.
- Each step is one pinned library; the runner (a9m3_run.py) refuses any other bytes (in one session: each write must be that step's
  pinned library, in the planned order). Every sensor step refuses a camera holding another sensor step's state.
Nothing is written to a firmware file or to the camera's settings. What is written lives in the running camera's memory (and, with W16,
W18 and V18, in the DFE's own memory). Every power-on removes it: the power switch, a battery pull and a restart of the camera core all restore the
camera from its warm-boot image (seen in kit 0.5's kernel logs). Keep the camera switched on from the first step to the last.
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "CT1_usb_first_contact"))
sys.path.insert(0, str(HERE))
import ct1_common as c  # noqa: E402
import a9m3_run  # noqa: E402

FIRMWARE = a9m3_run.FIRMWARE
KIT_VERSION = "0.13"                         # shown by every launcher and by this script's first line (publish/publish_a9iii.py checks it is its own)
STEPS = {"apply": ("L5", "L16", "L19", "I19"), "putback": ("J20", "M20", "L17", "L6"), "screen": ("S16",), "screen-putback": ("S17",),
         # the diagnostics (README.md): the column map and read-out alone, the squeezed sensor step alone, the real-rows sensor step alone
         "test0": ("B5",), "putback-test0": ("B6",), "test1": ("L5",), "test2": ("R5",),
         # kit 0.3: L5 split in two (fhtab_a9m3_v1: its tables and stored records only; ogsqt_a9m3_v1: L5 with 0x5002's timing pair)
         "test3": ("F5",), "putback-test3": ("F6",), "test4": ("Q5",), "putback-test4": ("Q6",),
         # kit 0.4: L5 with the 4K's own layouts (ogsqspd_a9m3_v1); test3 with 0x5002's own phase-detect set-up (fhpd_a9m3_v1)
         "test5": ("P5",), "putback-test5": ("P6",), "test6": ("D5",), "putback-test6": ("D6",),
         # kit 0.4 option: keep the camera core's log (the two forced exceptions skipped); --keep-log puts N16 first (kit 0.13: keeplog_a9m3_v2,
         # no saved byte). The put back also ends with K17, for a camera that kept the byte of kits 0.4 to 0.12 (K16, keeplog_a9m3_v1)
         "keeplog-putback": ("N17", "K17"),
         # kit 0.5: test7 = test6 plus sensor register 0x35's form (fhpd35_a9m3_v1); test8 = test6 then the 4K DFE list at full height
         # (dfelist_a9m3_v1); test9 = the tall stage (ogstage_a9m3_v1), the DFE list and DFECore table D (dfecore_a9m3_v1)
         "test7": ("H5",), "putback-test7": ("H6",), "test8": ("D5", "E16"), "putback-test8": ("E17", "D6"),
         "test9": ("T5", "E16", "G16"), "putback-test9": ("G17", "E17", "T6"),
         # kit 0.6: the 4K DFE list written THROUGH THE DFE WINDOW (W16, a9m3win_v1) after test6's sensor step (test10) or test9's tall
         # stage (test11, with DFECore table D). No put back: every power-on restores the camera (W16 cannot be put back by a step, and D6
         # or T6 alone would leave the full-height list with a stock sensor set-up): switch the camera off.
         "test10": ("D5", "W16"), "test11": ("T5", "W16", "G16"),
         # kit 0.8: the 4K DFE list as a COPY in unused DFE memory 0x0f82b000, switched on by the 4K table entry (a9m3copy_v1): test12 =
         # the stock list alone (plumbing), test13 = test6 + the tall list, test14 = the tall stage + the tall list + DFECore table D.
         # U18 puts the entry back (test12's put back); after test13 / test14 switch the camera off (U18 would leave the sensor step).
         "test12": ("W18",), "test13": ("D5", "V18"), "test14": ("T5", "V18", "G16"), "putback-test12": ("U18",),
         # kit 0.11: the Movie closing record set grown to 44 records (recset4k_a9m3_v1 / recsettall_a9m3_v1): test15 = the control
         # alone, test16 = test6's sensor step + the full-height values. No put back: switch the camera off.
         "test15": ("C16",), "test16": ("D5", "X16"),
         # kit 0.12: Movie's two start sets, sent with every frame (startset4k / startsetfull / startsetaf_a9m3_v1): test17 = the control,
         # test18 = test6's sensor step, the full-height values and the picture records, test19 = its own sensor step (fhaf_a9m3_v1) and the
         # autofocus layouts as well. No put back: switch the camera off.
         "test17": ("A16",), "test18": ("D5", "Z16"), "test19": ("Y5", "O16")}
PUTBACKS = ("putback", "putback-test0", "putback-test3", "putback-test4", "putback-test5", "putback-test6", "putback-test7", "putback-test8",
            "putback-test9", "putback-test12")
WHOLE = ("apply", "putback")
APPLYING = ("apply", "screen", "test0", "test1", "test2", "test3", "test4", "test5", "test6", "test7", "test8", "test9", "test10", "test11",
            "test12", "test13", "test14", "test15", "test16", "test17", "test18", "test19")
STARTSETS = {"test17": a9m3_run.CONTROL_SETS, "test18": a9m3_run.FULL_SETS, "test19": a9m3_run.FULL_SETS}      # kit 0.12: the state probe goes before the writes
WINDOW = ("test10", "test11")                   # kit 0.6: W16 in the plan; put back = switch the camera off
COPY = ("test12", "test13", "test14")            # kit 0.8: W18 / V18 in the plan; test12_putback (U18) or switch off
RECSET = ("test15", "test16")                    # kit 0.11: C16 / X16 in the plan; put back = switch the camera off
# kit 0.9: WITHDRAWN after kit 0.8's run (2026-12-09, modding/A9M3_PORT.md section 24): W16 / W18 / V18 write the DFE bank register
# 0xe3000470, and Movie restarted the camera after W18 wrote only that register. kit 0.12: test15 / test16 grew Movie's release set (section
# 34 there). Refused here, even as a dry run.
_REGISTER = "the front end's bank register 0xe3000470, and after kit 0.8's test12 (2026-12-09) Movie restarted the camera"
WITHDRAWN = {**{k: "kit 0.9: it writes " + _REGISTER for k in WINDOW + COPY}, "putback-test12": "kit 0.9: it goes with test12, which writes " + _REGISTER,
             **{k: "kit 0.12: it changes the record set the camera core sends when Movie ENDS, so its values never reach a running picture (kit 0.11, "
                   "2026-12-21); %s takes its place" % new for k, new in (("test15", "test17"), ("test16", "test18"))}}
KEEP_LOG_SAVE_LINES = [                          # kit 0.13: after K17, for a byte that the camera had kept
    "The saved keep-log byte of kits 0.4 to 0.12 (K17): if that step said NOTHING TO DO, it was at the camera's own value and you are finished.",
    "If it said DONE, the camera still has to save the new value:",
    "  1. Unplug USB. Set Movie and leave the live view running for about 20 seconds.",
    "  2. Open the MENU, change any one setting and change it back. Then take one still photo.",
    "  3. Switch the camera off with the POWER SWITCH and wait 10 seconds.",
    "  4. To check: take the battery out for 10 seconds, put it back, switch on, and run keep_log_putback. K17 must say NOTHING TO DO.",
    "     If it says DONE again, the old value had come back: repeat 1 to 4.",
    "  (On an A7 IV this made another byte of the same block stay cleared; switching off and on alone did not.)"]
NO_KEEP_LOG = ("test4",)                         # kit 0.9: test4 --keep-log froze the camera and lost USB (2026-12-09): no dump possible
MOVIE_24P = ("Movie (the Still/Movie/S&Q dial on Movie; File Format XAVC HS 4K or XAVC S 4K at 24p; full frame: APS-C S35 Shooting Off; SteadyShot Off; "
             "Proxy Recording off)")             # kit 0.12: the one setting test17 to test19 are made for
RUNNER = HERE / "a9m3_run.py"
LISTER = HERE.parent / "CT1_usb_first_contact" / "ct1_stage2_service.py"
STILL = "still images (the Still/Movie/S&Q dial under the mode dial on Still; the mode dial on P, A, S or M)"
MOVIE = ("Movie (the Still/Movie/S&Q dial on Movie; File Format XAVC HS 4K, XAVC S 4K or XAVC S-I 4K at 24p (23.98p), or 25p on a PAL camera; "
         "full frame: APS-C S35 Shooting Off; Proxy Recording off)")


def say(text=""):
    print(text, flush=True)


def sessions():
    """Saved sessions of this kit, newest first: (folder, manifest)."""
    root = c.PRIVATE_ROOT
    out = []
    if root.is_dir():
        for folder in sorted((p for p in root.iterdir() if p.is_dir() and p.name.startswith("CT6_")), reverse=True):
            try:
                out.append((folder, json.loads((folder / "manifest.json").read_text(encoding="utf8"))))
            except (OSError, ValueError):
                continue
    return out


def last_check():
    """The newest saved read-only check of this kit that fetched a result: (folder name, ready?, panel) or None. A check that stopped before
    the camera answered says nothing and is skipped. A check made with another kit does not count: its header is not this helper's."""
    for folder, man in sessions():
        res = man.get("results", {})
        f = (res.get("ct6", {}).get("result") or {}).get("s3")
        if res.get("which") in ("check", "dump") and f:       # a dump makes every check the check makes, and gives the same verdict
            current = HELPER_LABEL in f.get("header", "") and "ILCE-9M3 4.00" in f.get("header", "")      # this kit's helper only
            return folder.name, current and bool(f.get("ready")) and not f.get("identity_differs"), f.get("panel")
    return None


def last_result_sha():
    """The SHA-256 of the result the newest session fetched: the runner deletes a result left on the RAM disk only if it has this hash."""
    for _, man in sessions():
        try:
            return man["results"]["ct6"]["result"]["sha256"]
        except (KeyError, TypeError):
            continue
    return None


def usb_state():
    r = subprocess.run([sys.executable, "-I", "-B", str(LISTER), "--list"], capture_output=True, text=True, encoding="utf8", errors="replace", cwd=str(LISTER.parent))
    import re
    m = re.search(r"libusb sees: (\d+) Sony mass-storage device\(s\).*?, (\d+) Sony service device\(s\)", r.stdout)
    if not m:
        return "other"
    return "drive" if int(m.group(1)) == 1 and int(m.group(2)) == 0 else "service" if int(m.group(2)) else "other"


def wait_for_drive(first, timeout=600):
    asked, end = False, time.time() + timeout
    while usb_state() != "drive":
        if not asked:
            say()
            if first:
                say("The camera is not showing as a USB drive. Turn it on, set %s, connect USB (USB Connection Mode: Mass Storage (MSC))." % STILL)
            else:
                say(">>> Unplug the USB cable from the camera and plug it in again.")
                say(">>> Do NOT power the camera off or pull the battery: that would leave the steps half done.")
            say("Waiting for the camera (Ctrl+C to stop) ...")
            asked = True
        if time.time() > end:
            return False
        time.sleep(2)
    return True


def wait_for_replug(timeout=900):
    """Wait until the camera has been unplugged and shows up as a USB drive again. False on timeout."""
    end = time.time() + timeout
    while usb_state() != "other":                    # still plugged in, as a drive or in service mode
        if time.time() > end:
            return False
        time.sleep(1)
    while usb_state() != "drive":
        if time.time() > end:
            return False
        time.sleep(2)
    return True


POWER_CYCLE = ("test8", "test9")                # kit 0.5: the DFE list in the image's copy acts only if the camera core's start-up copy runs again


def closing_adapter(osn, name):
    """Kit 0.12: the closing session of test17 to test19: the state probe and the dump, both read-only, in one connection."""
    class Closing(osn.KitAdapter):
        def what(self, step):
            return {"state": "the read-only state probe: did the camera core send the sets", "dump": "the read-only dump: did the camera restart, what does it hold"}[step]

        def judge(self, step, facts):
            ok = bool(facts.get("header_ok") and facts.get("complete"))
            return ok, "read" if ok else "the result is not complete", False
    return Closing(a9m3_run.R, a9m3_run.c, a9m3_run, name=name)


def closing_session(what):
    """The state probe, then the dump, in one USB session. Returns (state facts, dump facts); None for one that was not read."""
    import one_session as osn
    import platform
    order = ("state", "dump")
    ad = closing_adapter(osn, "a9m3_closing_%s" % what)
    try:
        res = osn.run_live(order, osn.libraries(order, ad), ad, FIRMWARE, first_clear=last_result_sha(),
                           record={"which": "one_session", "model": a9m3_run.MODEL, "what": "closing %s" % what, "kit_version": KIT_VERSION,
                                   "pc": {"platform": platform.platform(), "python": sys.version.split()[0]}})
    except (Exception, SystemExit) as exc:
        say("(the closing session stopped: %s)" % exc)
        res = sessions()[0][1].get("results", {}) if sessions() else {}
    out = {}
    for e in (res.get("one_session") or {}).get("steps", []):
        out[e.get("step")] = ((e.get("ct6") or {}).get("result") or {}).get("s3")
    return out.get("state"), out.get("dump")


def movie_session(what, keep_log=False):
    """The closing read-only session, taken in movie mode (test8 / test9: after a power-switch cycle)."""
    say()
    say("=" * 78)
    say("One more session, and it only READS: it records what the camera holds after the steps, for the report.")
    say(">>> 1. Unplug the USB cable.")
    if what in POWER_CYCLE:
        say(">>> 1b. %s NEEDS A POWER-SWITCH CYCLE: switch the camera OFF with its power switch, wait 10 seconds, switch it ON again." % what.upper())
        say("        Do NOT take the battery out (that would certainly remove everything). The camera copies its front-end lists when it")
        say("        starts; whether the power switch does that AND keeps the patch is what this test finds out.")
    say(">>> 2. Set %s." % (MOVIE_24P if what in STARTSETS else MOVIE))
    if what in STARTSETS:
        say("       These are the settings the camera already has: turn the dial only, change NOTHING else while the test is applied.")
    say("       Look at the rear screen for ten seconds and remember it: a normal picture, or anything odd (a band, lines, colours, a")
    say("       black screen for a moment)? Compare the framing with what the test's text above says to expect.")
    if what in STARTSETS:
        say("       Take a PHOTO of the screen. %s" % ("Then record 2 seconds." if what == "test17" else "REC only if the picture is right (no band, no breaks, normal colours): then"))
        if what != "test17":
            say("       2 seconds. Otherwise do NOT press REC.")
    say(">>> 3. Plug the USB cable in again, still in Movie (if the camera asks which USB mode, choose Mass Storage / MSC).")
    if what in WINDOW + COPY + RECSET + tuple(STARTSETS):
        say(">>> Do NOT switch the camera off: every power-on removes the patch (%s included), and it would hide whether the camera"
            % ("W16" if what in WINDOW else "the DFE list copy" if what in COPY else "the record set" if what in RECSET else "the start sets"))
        say("    restarted by itself.")
    elif what not in POWER_CYCLE:
        say(">>> Do NOT switch the camera off: that removes the patch, and it would hide whether the camera restarted by itself.")
    if keep_log:
        say(">>> KEEP-LOG IS ON: if the picture freezes, glitches or goes black, leave the camera exactly as it is and replug anyway: that")
        say("    is what this run is for (the camera core is refusing the mode and keeps retrying instead of restarting). If the camera does")
        say("    not come back as a USB drive within a few minutes, take the battery out and report what the screen did.")
    say("Waiting for the unplug and the replug (Ctrl+C to stop; the patch stays applied either way) ...")
    if not wait_for_replug():
        say("The camera did not come back as a USB drive. The steps are applied all the same.")
        if keep_log:
            say(">>> Keep-log is on: take the battery out for 10 seconds now (the camera does not recover by itself).")
        return
    if what in STARTSETS:                            # kit 0.12: the state probe (the proof) and the dump, in one connection
        st, f = closing_session(what)
        say()
        ss = ((st or {}).get("state") or {}).get("startsets")
        if ss:
            say("!" * 78)
            say(ss["proof"][0].upper() + ss["proof"][1:] + ".")
            for ln in a9m3_run.startset_lines(ss)[1:]:
                say(ln)
            say("!" * 78)
        else:
            say("The state probe was not read. Still in Movie and WITHOUT switching the camera off: unplug USB, plug it in again, run probe_state.")
        if not f:
            say("The dump was not read. WITHOUT switching the camera off: unplug USB, plug it in again, and run dump_info.")
            return
    else:
        cmd = [sys.executable, "-I", "-B", str(RUNNER), "dump", "--go", "--firmware-shown", FIRMWARE]
        clear = last_result_sha()
        if clear:
            cmd += ["--clear-result", clear]
        rc = subprocess.run(cmd).returncode
        which, f = step_outcome()
        say()
        if rc or which != "dump" or not f:
            say("The read-only session did not finish. The steps are applied all the same.")
            return
    rs = f.get("restart") or {}
    if rs.get("state") == "restarted":
        say("!" * 78)
        say("THE CAMERA RESTARTED BY ITSELF after the steps (a restart can take only a few seconds and is easy to miss). A restart of the")
        say("camera core returns the camera to stock, so the camera is now STOCK and what you saw after it was the stock picture.")
        for ln in a9m3_run.restart_lines(rs)[2:]:
            say(ln)
        for ln in a9m3_run.fw_report_lines(f.get("fw"), limit=15):     # kit 0.3: the FW: line names the stage that refused
            say(ln)
        say("This is a result, not a fault of the run: please send the newest folders in camera_private and say what the screen did")
        say("right after you set Movie (a few seconds of an odd picture, then black, then a normal picture is what a restart looks like).")
        if keep_log:
            say("Keep-log was on, so this restart did NOT come from the two forced exceptions it skips: the lines above say where it came")
            say("from. The restart also removed the keep-log step.")
        say("!" * 78)
        say(">>> Unplug USB now. Nothing needs putting back: the restart already did that (the dump above shows what the camera holds).")
        return "restarted"
    if rs.get("state") == "no restart":
        say("No restart since the cold boot (kernel log and coprocessor log agree).")
    else:
        say("Whether the camera restarted is not known from this dump (%s)." % rs.get("state", "no log read"))
    if f.get("sensor_state"):
        say("The sensor sites now hold: %s." % f["sensor_state"])
    decoded = f.get("decoded") or {}
    w = (decoded.get("design_mode_windows") or {}).get("0x8c0")
    if w:
        say("The 4K 24p mode's stored record programs a %d-row window, %d phase-detect rows (%s; stock 3372 and 570, open gate 3996 and 678)."
            % (w["height"], w["pdaf_rows"], w["state"]))
    cm = decoded.get("column_map")
    if cm:
        say("The column map gives the 4K modes 0x820 / 0x8c0 the register-matrix columns %s (%s; stock 9 = the 16:9 window, open gate 7 = 0x5002's full height)."
            % (cm["columns"], cm["state"]))
    sw = decoded.get("sensor_window_registers_now")
    if sw:
        say("The sensor's window registers now: " + ", ".join("%s %d" % (k, v["shadow"]) for k, v in sw.items())
            + " (what the sensor was last programmed with; column 9 gives 17, 9, 95, column 7 gives 16, 0, 0).")
    for ln in a9m3_run.panel_lines(f.get("panel")):
        say(ln)
    state = f.get("sensor_state") or ""
    fw = f.get("fw")
    if fw is not None:
        for ln in a9m3_run.fw_report_lines(fw, limit=15):
            say(ln)
    if what == "test2" or state.endswith("(R5)"):
        say("(After test2 or --real-rows the read-only check counts the two picture records as OTHER and says NOT READY: that is")
        say(" expected, they hold that step's bytes; the report names the design.)")
    if what in ("test18", "test19") or state.startswith(("test18", "test19")):
        say("(After %s the read-only check counts the phase-detect row, the two phase-detect layouts and the two picture records as OTHER and" % what)
        say(" says NOT READY: that is expected, they hold this test's bytes; the report names them.)")
    elif what in ("test6", "test7", "test8", "test10", "test13", "test16") or state.startswith(("test6", "test7")):
        say("(After %s the read-only check counts the phase-detect row and the two phase-detect layouts as OTHER and says NOT READY:" % what)
        if what in ("test10", "test13", "test16"):
            say(" that is expected, they hold 0x5002's bytes; the report names them test6 (D5), %s's sensor step. To put it back:" % what)
            say(" switch the camera off (it puts back the sensor step and the DFE list together).)")
        else:
            say(" that is expected, they hold 0x5002's bytes; the report names them. Put it back with %s_putback, or cold boot.)" % what)
    if what in ("test9", "test11", "test14") or state.startswith("test9"):
        say("(After %s the read-only check counts the tall-stage picture records as OTHER and says NOT READY: that is expected, the" % what)
        if what in ("test11", "test14"):
            say(" report names them test9 (T5), %s's sensor step. To put it back: switch the camera off.)" % what)
        else:
            say(" report names them. Put it back with test9_putback, or cold boot.)")
    if what in WINDOW:
        say("(This read-only session does not read the DFE window: W16's own result, above, read back every line it wrote.)")
    if what in COPY:
        say("(This read-only session does not read which list the DFE fetched: probe_register does, below.)")
    if what in RECSET:
        say("(This read-only session does not read the closing record set: probe_state does, below.)")
    for ln in a9m3_run.log_state_lines(decoded.get("log_state")):
        say(ln)
    if keep_log:
        say("!" * 78)
        say("KEEP-LOG IS ON: the camera does not recover by itself while it stays on. Please report what the screen did in Movie.")
        say(">>> Unplug USB, then TAKE THE BATTERY OUT for 10 seconds (the power switch is not enough). Send the newest folders in camera_private.")
        say("!" * 78)
        return
    if what in COPY:
        say("!" * 78)
        say("ONE MORE READ-ONLY RUN, the proof for kit 0.8: still in MOVIE standby and WITHOUT switching the camera off, unplug USB, plug it")
        say("  in again and run probe_register (the same launcher as kit 0.7). Its line 'the DFE's last list fetch' must name the kit 0.8")
        say("  COPY at 0x0f82b000. If it names the stock 4K list instead, the DFE did not take the copy: report it.")
        say("  Then " + ("test12_putback, or switch the camera off." if what == "test12" else "switch the camera off: that puts %s back." % what))
        say("!" * 78)
        return
    if what in RECSET:
        say("!" * 78)
        say("ONE MORE READ-ONLY RUN, the proof for kit 0.11: still in MOVIE standby and WITHOUT switching the camera off, unplug USB, plug it")
        say("  in again and run probe_state (the same launcher as kit 0.10). Its line 'the closing record set queued last' must say 44")
        say("  records: the camera core sent the longer set. 19 records: it sent its stock set (report it; the step itself said DONE).")
        say("  Then switch the camera off: that puts %s back." % what)
        say("!" * 78)
        return
    say(">>> Unplug USB now." + (" When you have finished, switch the camera off: that puts %s back." % what if what in WINDOW + tuple(STARTSETS) else ""))


def step_outcome():
    for _, man in sessions():
        f = man.get("results", {}).get("ct6", {}).get("result", {}).get("s3")
        return (man.get("results", {}).get("which"), f) if f else (None, None)
    return None, None


def plan(a):
    """The steps of one run, in order."""
    steps = STEPS[a.what]
    if a.rate30:
        steps = tuple({"L19": "M19", "I19": "J19"}.get(k, k) for k in steps)
    if a.no_meta:
        steps = tuple("N19" if k == "L19" else k for k in steps)
    if a.no_si:
        steps = tuple(k for k in steps if k not in ("I19", "J19", "J20"))
    if a.real_rows:
        steps = tuple({"L5": "R5", "L6": "R6"}.get(k, k) for k in steps)
    if a.what in WHOLE and not a.no_screen:
        steps = steps + STEPS["screen"] if a.what == "apply" else STEPS["screen-putback"] + steps
    if getattr(a, "keep_log", False):                 # N16 before the test's own step (right after the read-only check); N17 and K17 after a put back
        steps = ("N16",) + steps if a.what in APPLYING else steps + STEPS["keeplog-putback"]
    return steps


# ------------------------------------------------------------ one USB session (one_session.py)

HELPER_LABEL = 'a9m3read_v1 '                  # the read-only helper last_check() accepts

NOT_READY_TEXT = b"a9m3read a9m3read_v1 check for ILCE-9M3 4.00; read-only\n== summary\nVERDICT NOT READY (simulated)\n== done\n"
PANEL_4X3_TEXT = (a9m3_run.CANNED_CHECK % "check").replace("panel rear 3 viewfinder 2", "panel rear 2 viewfinder 2").encode()


def panel_ok(panel):
    """The screen step is for a 3:2 rear panel: (ok, text) from the panel-type line of a read-only check."""
    if not panel:
        return False, "the read-only check has no panel-type line: the screen step S16 is not sent. Run again with --no-screen"
    if panel.get("rear") != 3:
        return False, ("the rear panel reads type %s (%s), not 3 (3:2): the screen step S16 does not fit it and is not sent. Run again with "
                       "--no-screen, and please report this" % (panel.get("rear"), a9m3_run.PANEL_NAMES.get(panel.get("rear"), "unknown")))
    return True, "rear panel type 3 (3:2)"


def check_ready(facts, screen=False):
    """The read-only check as last_check() reads a saved one: this kit's helper, this camera's software, VERDICT READY; and, for a plan with
    the screen step, rear panel type 3. (ok, text)"""
    f = facts.get("s3") or {}
    head = f.get("header", "")
    current = HELPER_LABEL in head and "ILCE-9M3 4.00" in head
    ok = bool(facts.get("header_ok")) and current and bool(f.get("ready")) and not f.get("identity_differs")
    if not ok:
        return False, "%s: nothing is written unless the read-only check says READY" % f.get("verdict", "no verdict line")
    if screen:
        pok, ptext = panel_ok(f.get("panel"))
        if not pok:
            return False, "%s, but %s. Nothing is written" % (f.get("verdict"), ptext)
        return True, "%s; %s" % (f.get("verdict"), ptext)
    return True, f.get("verdict", "VERDICT READY")


def one_session_plan(steps, applying):
    """The read-only check first for a run that writes (nothing is written unless it says READY), then (kit 0.12, a start-set test) the
    read-only state probe (nothing is written unless Movie last ran full-frame 4K at 24p), then the steps."""
    first = ("check", "state") if any(k in ("A16", "Z16", "O16") for k in steps) else ("check",)
    return (first if applying else ()) + tuple(steps)


def kit_adapter(plan):
    import one_session as osn
    screen = "S16" in plan
    sets = a9m3_run.CONTROL_SETS if "A16" in plan else a9m3_run.FULL_SETS

    class Adapter(osn.KitAdapter):
        """The kit's adapter, plus kit 0.12's second read-only step: which Movie mode ran last."""
        def what(self, step):
            return ("the read-only state probe: Movie must last have run full-frame 4K at 24p; nothing written" if step == "state" else super().what(step))

        def judge(self, step, facts):
            if step == "state":
                ok, text = a9m3_run.movie_ready(facts, sets)
                return ok, text, False
            return super().judge(step, facts)
    return osn, Adapter(a9m3_run.R, a9m3_run.c, a9m3_run, check_ok=lambda facts: check_ready(facts, screen), name="a9m3_one_session_%dsteps" % len(plan))


def one_session_selftest(plan):
    """The whole plan as ONE session on the simulated camera (one_session.selftest). Nothing is sent to any device."""
    osn, ad = kit_adapter(plan)
    libs = osn.libraries(plan, ad)
    good, bad = osn.selftest(plan, libs, ad)
    if plan[0] == "check":                                         # this kit's gates: a check that does not allow the run stops before any write
        cases = [(NOT_READY_TEXT, "the read-only check says NOT READY: the session stops after it, no write step is sent")]
        if "S16" in plan:
            cases.append((PANEL_4X3_TEXT, "the read-only check says READY but reads rear panel type 2 (4:3): the session stops after it, no write step is sent (the screen step is for a 3:2 panel)"))
        for canned, text in cases:
            keep = a9m3_run.run_helper
            a9m3_run.run_helper = lambda data, canned=canned, keep=keep: (canned, "canned") if a9m3_run.WHICH == "check" else keep(data)   # use() puts it in the runner
            try:
                s, sim, stopped = osn.simulate(plan, libs, ad)
            finally:
                a9m3_run.run_helper = keep
            writes = [e["name"] for e in s.events if e["kind"] == "service_out"].count("SET_FILE2")
            (good if stopped and writes == 1 else bad).append(text)
    if "state" in plan:                                            # kit 0.12: the Movie-mode gate, and the closing session
        new = a9m3_run.reference()["startsets"]["struct_new"]
        for kw, text in (({"last": 0}, "Movie has not run since power-on"), ({"last": 0x820}, "Movie last ran 25p or 30p"), ({"last": 0x28C0}, "SteadyShot was Active"),
                         ({"running": 0x8C0}, "Movie is running"), ({"sets": new}, "another test's sets (or sets the probe cannot name) are in place")):
            canned, keep = a9m3_run.canned_state(**kw).encode(), a9m3_run.run_helper
            a9m3_run.run_helper = lambda data, canned=canned, keep=keep: (canned, "canned") if a9m3_run.WHICH == "state" else keep(data)
            try:
                s, sim, stopped = osn.simulate(plan, libs, ad)
            finally:
                a9m3_run.run_helper = keep
            writes = [e["name"] for e in s.events if e["kind"] == "service_out"].count("SET_FILE2")
            (good if stopped and writes == 2 and "nothing is written" in stopped else bad).append("%s: the session stops after the two read-only steps, no write step is sent" % text)
        order = ("state", "dump")
        cad = closing_adapter(osn, "a9m3_closing")
        g2, b2 = osn.selftest(order, osn.libraries(order, cad), cad)
        good += ["closing session (state, dump): " + x for x in g2]
        bad += ["closing session (state, dump): " + x for x in b2]
    for line in good:
        say("PASS  one session: " + line)
    for line in bad:
        say("FAIL  one session: " + line)
    if bad:
        raise SystemExit("STOP: the one-session self-test failed. Nothing was sent to any device.")
    say("The %d steps in ONE session on the simulated camera: every check passed. Nothing was sent to any device." % len(plan))


def one_session_apply(what, plan, shown, applying):
    """Every step in ONE USB session: one wait for the camera, the read-only check first (a run that writes), no replug. Stops at the first
    step that is not done; a step whose undo did not complete always stops."""
    try:
        ready = wait_for_drive(True)
    except KeyboardInterrupt:
        ready = False
    if not ready:
        say()
        say("STOPPED: the camera did not show up as a USB drive. Nothing was sent.")
        raise SystemExit(1)
    osn, ad = kit_adapter(plan)
    libs = osn.libraries(plan, ad)
    say()
    say("All %d steps in ONE USB connection (no replug)%s. Each library is the pinned one; the session stops at the first step that is not"
        % (len(plan), ", the read-only check first" if plan[0] == "check" else ""))
    say("done. Before it, the whole plan runs on the simulated camera, and each library passes its own refusals and self-test.")
    import platform
    res = osn.run_live(plan, libs, ad, shown, first_clear=last_result_sha(),
                       record={"which": "one_session", "model": a9m3_run.MODEL, "what": what, "kit_version": KIT_VERSION,
                               "pc": {"platform": platform.platform(), "python": sys.version.split()[0]}})
    rec = res.get("one_session") or {}
    for n, e in enumerate(rec.get("steps", []), 1):
        say("Step %d (%s): %s." % (n, e.get("step"), e.get("text")))
    if rec.get("done") == len(plan):
        return
    n = rec.get("stopped_at")
    say()
    say("STOPPED %s: %s." % ("at step %d (%s)" % (n, plan[n - 1]) if n else "before the first step", res.get("one_session_stop") or "see the lines above"))
    if n and plan[n - 1] == "W16":                                # kit 0.6: the window step's own lines say what it left; the way back is the same
        say("W16 (the DFE list through the window) did not finish: its lines above say why and what it left (NOT DONE: every run and the")
        say("  window register put back; UNDO INCOMPLETE: something in the DFE's memory is not as it was). Either way: do NOT set Movie.")
        say(">>> Unplug USB and SWITCH THE CAMERA OFF (the power switch is enough: every power-on copies the stock lists again).")
    if n and plan[n - 1] in ("W18", "V18"):                       # kit 0.8: the copy step's own lines say what it left
        say("%s (the DFE list copy) did not finish: its lines above say why. NOTHING WRITTEN or NOT DONE: the table entry was not switched," % plan[n - 1])
        say("  so the DFE keeps the stock list (an unused copy may stay in unused DFE memory until power-off). UNDO INCOMPLETE: something")
        say("  in the DFE's memory may not be as it was. Either way: do NOT set Movie.")
        say(">>> Unplug USB and SWITCH THE CAMERA OFF (the power switch is enough: every power-on copies the stock lists again).")
    if n and plan[n - 1] in ("A16", "Z16", "O16"):                # kit 0.12: the start-set step's own lines say what it left
        say("%s (Movie's start sets) did not finish: its lines above say why. NOTHING WRITTEN, or NOT DONE (every word it wrote put back, the" % plan[n - 1])
        say("  two switch words first): the camera core keeps its stock sets. UNDO INCOMPLETE: some words may not be as they were.")
        if plan[n - 1] != "A16":
            say("  The sensor step before it (%s) IS applied: alone it gives %s." % (plan[n - 2], "test6's picture (breaks, purple)" if plan[n - 2] == "D5" else "a picture like test3's"))
        say("  Either way: do NOT set Movie.")
        say(">>> Unplug USB and SWITCH THE CAMERA OFF (the power switch is enough: every power-on reloads the camera core).")
    if n and plan[n - 1] in ("C16", "X16"):                       # kit 0.11: the record-set step's own lines say what it left
        say("%s (the Movie record set) did not finish: its lines above say why. NOTHING WRITTEN, or NOT DONE (every word it wrote put back," % plan[n - 1])
        say("  the switch word first): the camera core keeps its stock set. UNDO INCOMPLETE: some words may not be as they were. Either way:")
        say("  do NOT set Movie.")
        say(">>> Unplug USB and SWITCH THE CAMERA OFF (the power switch is enough: every power-on reloads the camera core).")
    if n and plan[n - 1] == "U18":
        say("U18 (the table entry back) did not finish: its lines above say why. Do NOT set Movie.")
        say(">>> Unplug USB and SWITCH THE CAMERA OFF (the power switch is enough).")
    checked = plan[0] == "check" and rec.get("done", 0) >= 1
    written = rec.get("done", 0) - sum(k in ("check", "state") for k in plan[:rec.get("done", 0)])          # write steps that passed
    if n and plan[n - 1] == "state":                              # kit 0.12: the Movie-mode gate
        say("The Movie-mode check did not allow the run: NOTHING WAS WRITTEN, the camera is as it was. Do what the line above says, then run this again:")
        say("  the camera must show %s" % MOVIE_24P)
        say("  in this power-on BEFORE the test is applied; then the dial back on Still, 10 seconds, and USB.")
    elif plan[0] == "check" and not checked:
        say("The read-only check did not allow the run (or did not finish): NOTHING WAS WRITTEN. Its lines are above.")
        say("If it says NOT READY: start from a cold boot (battery out for 10 seconds)%s, and run this again."
            % (", then Movie first and back to Still as listed above" if what in STARTSETS else " in %s" % STILL))
        say("(If a state or test of this kit is applied in this power-on, the check says NOT READY: put it back, or pull the battery, first.)")
        say("If it says the rear panel is not type 3: run the same launcher's no-screen form (--no-screen), and report the panel line.")
    elif written == 0:
        say("No step of this run was %s. To be sure of the camera's state: cold boot it (battery out for 10 seconds)." % ("applied" if applying else "put back"))
    else:
        say("Steps before it are %s, the rest are not. To be sure of the camera's state: cold boot it (battery out for 10 seconds)."
            % ("applied" if applying else "put back"))
        if what not in STARTSETS:
            say("If the camera does not take a second library in one session, run this again after a cold boot with --replug.")
    ct6 = (rec.get("steps") or [{}])[-1].get("ct6") or {}
    if ct6.get("library_sent") and ct6.get("library_on_camera_after") is not False:
        say("This step's library may still be on the camera's service partition (a cold boot does not remove it). It is not loaded again")
        say("  by itself, and the next run of any launcher of this kit deletes it before doing anything else.")
    say("Please send the newest folders in camera_private.")
    raise SystemExit(1)


CREDIT = ["%s %s (build %s) - Copyright (C) 2026 Arcane Lantern, https://github.com/ArcaneLantern" % (c.KIT_NAME, c.KIT_VERSION, c.KIT_BUILD),
          "GPL-3.0-only with additional terms (see NOTICE). No warranty: patching a camera is at your own risk."]


def main():
    for line in CREDIT:                                                     # Appropriate Legal Notices (GPL-3.0 section 0; NOTICE term 1b)
        say(line)
    say()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=sorted(STEPS))
    ap.add_argument("--dry-run", action="store_true", help="show the steps and what each would send; nothing is sent")
    ap.add_argument("--no-screen", action="store_true", help="with apply or putback: without the screen step (S16 / S17)")
    ap.add_argument("--selftest", action="store_true", help="each step's self-test on the simulated camera, and the whole run as ONE simulated session; nothing is sent")
    ap.add_argument("--replug", action="store_true", help="the old way: each step in its own USB session, with an unplug and replug in between "
                                                          "(and the newest saved check_readonly must say READY first)")
    ap.add_argument("--movie-check", action="store_true", help="after apply, screen or a test: end with the read-only dump in movie mode (a second connection)")
    ap.add_argument("--no-movie-session", action="store_true", help="without the closing read-only session: the default (kept for old launchers)")
    ap.add_argument("--no-meta", action="store_true", help="with apply: the encoder step without the MP4 header heights (N19); the headers keep saying 3840x2160")
    ap.add_argument("--no-si", action="store_true", help="with apply or putback: without the XAVC S-I 4K step (I19 or J19 / J20)")
    ap.add_argument("--real-rows", action="store_true", help="with apply or putback: the real-rows sensor step (R5 / R6) instead of L5 / L6")
    ap.add_argument("--rate30", action="store_true", help="with apply: the encoder steps with 29.97p as well (M19 for L19, J19 for I19); the put back is the same either way")
    ap.add_argument("--keep-log", action="store_true", help="with a test or apply: first N16, which stops the camera core's two forced restarts so that its "
                                                            "log survives for the closing dump (battery out afterwards); with a put back: N17 and K17 last")
    a = ap.parse_args()
    say("A9 III open gate kit %s (firmware %s): a9m3_apply.py %s" % (KIT_VERSION, FIRMWARE, " ".join(sys.argv[1:])))
    if a.what in WITHDRAWN:
        raise SystemExit("%s is WITHDRAWN (%s). Nothing was sent." % (a.what, WITHDRAWN[a.what]))
    if a.what in STARTSETS and (a.keep_log or a.replug):
        raise SystemExit("%s takes neither --keep-log nor --replug: its Movie-mode check and its steps go in one USB session. Nothing was sent." % a.what)
    if a.keep_log and a.what in NO_KEEP_LOG:
        raise SystemExit("%s with --keep-log is WITHDRAWN (kit 0.9): on 2026-12-09 it froze the camera in Movie and the PC no longer saw it, "
                         "so the closing dump cannot read the log. Run %s without --keep-log. Nothing was sent." % (a.what, a.what))
    if a.movie_check and a.no_movie_session:
        raise SystemExit("--movie-check and --no-movie-session say opposite things. Nothing was sent.")
    whole = a.what in WHOLE
    if (a.no_screen or a.no_si) and not whole:
        raise SystemExit("--no-screen and --no-si go with apply or putback. Nothing was sent.")
    if a.real_rows and not whole:
        raise SystemExit("--real-rows goes with apply or putback (test2 is the real-rows test). Nothing was sent.")
    if (a.no_meta or a.rate30) and a.what != "apply":
        raise SystemExit("--no-meta and --rate30 go with apply (the put back puts back every encoder version). Nothing was sent.")
    if a.no_meta and a.rate30:
        raise SystemExit("--no-meta and --rate30 do not go together (the 29.97p encoder step has the MP4 header heights). Nothing was sent.")
    if a.keep_log and a.what not in APPLYING + PUTBACKS or a.keep_log and a.what == "screen":
        raise SystemExit("--keep-log goes with a test, apply or a put back (keeplog-putback is N17 and K17 alone). Nothing was sent.")
    steps = plan(a)
    applying = a.what in APPLYING
    for k in steps:                                  # every library must be the pinned one before anything starts
        name, sha, _ = a9m3_run.WRITE_STEPS[k]
        p = a9m3_run.S3 / name
        if not p.is_file() or c.sha256(p.read_bytes()) != sha:
            raise SystemExit("%s is missing or is not the pinned build. Nothing was sent." % name)
    movie = applying and a.movie_check
    oplan = one_session_plan(steps, applying)          # (plan() is this script's step list)
    say("A9 III 4.00, %s: %d steps, %s" % (a.what, len(steps), "one USB session per step, with a replug in between" if a.replug else
                                         "all in ONE USB session" + (", after the read-only check in the same session" if applying else "")))
    if not a.replug and applying:
        say("  0. check  %s  (library %s...)" % ("the read-only check: nothing is written unless it says VERDICT READY"
                                                 + (" and reads rear panel type 3 (3:2: the screen step)" if "S16" in steps else ""), a9m3_run.PINS["check"][1][:16]))
        if "state" in oplan:
            say("  0. state  the read-only state probe: nothing is written unless Movie last ran full-frame 4K at 24p in this power-on  (library %s...)" % a9m3_run.PINS["state"][1][:16])
    for n, k in enumerate(steps, 1):
        say("  %d. %s  %s  (library %s...)" % (n, k, a9m3_run.WRITE_STEPS[k][2], a9m3_run.WRITE_STEPS[k][1][:16]))
    if movie:
        say("  then one read-only session (%s) in Movie: it records the state for the report. Nothing is written in it." % ("state and dump" if a.what in STARTSETS else "dump"))
    elif a.movie_check:
        say("  (--movie-check goes with apply, screen or a test: there is no closing session after %s)" % a.what)
    if a.dry_run or a.selftest:
        mode = "--selftest" if a.selftest else "--dry-run"
        for k in (oplan if not a.replug else steps):
            say()
            say("--- %s, %s:" % (k, "its self-test on the simulated camera" if a.selftest else "what the session would send"))
            r = subprocess.run([sys.executable, "-I", "-B", str(RUNNER), k, mode], capture_output=True, text=True, encoding="utf8", errors="replace")
            out = (r.stdout.rstrip() or r.stderr.rstrip()).splitlines()
            say("\n".join(out[-4:] if a.selftest else out))
            if r.returncode or (a.selftest and not any("all checks passed" in x for x in out)):
                raise SystemExit("STOP: %s's %s failed:\n%s" % (k, mode, (r.stderr or r.stdout)[-1200:]))
        if not a.replug:
            say()
            one_session_selftest(oplan)
        say()
        say("Self-test only: nothing was sent to any device." if a.selftest else "Dry run only: nothing was sent to any device.")
        return
    chk = last_check()
    if a.replug and applying:                        # in one session the check runs first in the same connection instead
        if chk is None or not chk[1]:
            raise SystemExit("The newest saved read-only check of this kit %s. Run check_readonly first and get VERDICT READY. Nothing was sent."
                             % ("does not exist" if chk is None else "(%s) does not say READY" % chk[0]))
        if "S16" in steps:
            pok, ptext = panel_ok(chk[2])
            if not pok:
                raise SystemExit("The newest saved read-only check (%s): %s. Nothing was sent." % (chk[0], ptext))
    say()
    say("This WRITES into the running camera's memory (not its firmware, not its settings).")
    if applying:
        if a.what in STARTSETS:
            say("%s HAS NOT RUN ON ANY A9 III YET. It was checked in emulation only: the kit's own libraries on a model of the camera's memory, and" % a.what.upper())
            say("  then the A9 III's own firmware code on what they leave. What the front end's hardware does with the values is what the test shows.")
        else:
            say("The open gate works on the A7 IV, A7S III and FX3. ON THE A9 III IT DOES NOT WORK YET: only tests have run (README.md says which, and")
            say("  what each showed); every step was checked against the A9 III's own firmware code and tables in emulation.")
        if a.what in STARTSETS:
            say("  Kit 0.11 (2026-12-21) showed that the camera core sends record sets built by this kit. But the set it changed goes out when Movie")
            say("  ENDS. %s changes the two sets that go out with EVERY frame: it builds a longer pair in camera-core memory that is unused" % " + ".join(steps))
            say("  after start-up, and points two words at the pair LAST. Until then the camera is exactly stock. The camera core sends the values")
            say("  itself, with its own locks and timing. It lasts until the camera is switched off.")
            if a.what == "test17":
                say("  test17 sends the front end's OWN 4K values: Movie must look exactly stock. It proves the route before the full-height values.")
            elif a.what == "test18":
                say("  test18: the sensor's full height, the front end set for it with every frame, and the picture records to match. AUTOFOCUS IS")
                say("  KNOWINGLY WRONG in this test. Run it only after test17 worked (stock picture, no restart, the PROOF line said SENT).")
            else:
                say("  test19: as test18, with the autofocus rows and layouts to match. Run it ONLY after test18 gave a clean picture: if the front end")
                say("  does not follow the values, test19 restarts the camera (test18 would show a band at the bottom instead).")
        if a.what in WINDOW:
            say("  Kit 0.5 (2026-12-06) showed that every power-on restores the camera from its warm-boot image, so the DFE list cannot")
            say("  be changed in the firmware's copy. W16 writes it where the DFE reads it, through the DFE's window, in this session, with")
            say("  guards: it turns the window to the 4K list, checks the whole 32 KB against the firmware's copy before writing, checks the")
            say("  window around every write, reads each write back, and turns the window back. Any doubt: it puts everything back and stops.")
            say("  This is the first kit that writes the DFE's own memory. It lasts until the camera is switched off; a restart or any")
            say("  power-on removes it. The list is shared with the other 4K modes: use only full-frame 4K at 24p / 25p while it is applied.")
            if a.what == "test11":
                say("  Run test11 only after test10 showed NO horizontal breaks.")
            say("  KIT 0.6 RAN (2026-12-07): W16 refused, the window register held a value no list writes. Until probe_register (kit 0.7)")
            say("  has been run and reported, W16 will refuse in the same way: run probe_register instead.")
        if a.what in COPY:
            say("  Kit 0.7 (2026-12-08) showed that the DFE copies the 4K list from its OWN memory at every Movie start, from the address in")
            say("  one table entry. Kit 0.8 writes a whole list into UNUSED DFE memory (0x0f82b000), checks it, and only then points that")
            say("  entry at it: until that last 4-byte write the camera is exactly stock, and the DFE never sees a half-written list. The bank")
            say("  is confirmed by its contents (10,752 bytes of the start-up copy), not by the register. It lasts until the camera is")
            say("  switched off. The list is shared with the other 4K modes: use only full-frame 4K at 24p / 25p while it is applied.")
            if a.what == "test12":
                say("  test12 copies the STOCK list: Movie must look exactly stock. It proves the route before the tall list goes in.")
            if a.what == "test13":
                say("  Run test13 only after test12 worked (picture stock, probe_register named the copy).")
            if a.what == "test14":
                say("  Run test14 only after test13 showed NO horizontal breaks.")
        if a.what in RECSET:
            say("  Kit 0.10 (2026-12-16) showed the front end's memory asleep in stills and in Movie standby: no write through its window can be")
            say("  trusted. Kit 0.11 writes nothing near the front end. At every Movie entry the camera core itself sends small register record")
            say("  sets into the front end; the last one (19 records) goes after the 4K list. %s gives that last set 25 more records, BEFORE its"
                % ("C16" if a.what == "test15" else "X16"))
            say("  own 19, in camera-core memory that is unused after start-up, and then, LAST, points one word at the longer set. Until that last")
            say("  4-byte write the camera is exactly stock. The camera core then sends the records itself, with its own locks and timing. It")
            say("  lasts until the camera is switched off. The set belongs to the 4K Movie mode code: use only full-frame 4K at 24p / 25p while")
            say("  it is applied.")
            if a.what == "test15":
                say("  test15 sends the 4K list's OWN values: Movie must look exactly stock. probe_state afterwards shows whether the camera core")
                say("  sent the longer set.")
            if a.what == "test16":
                say("  Run test16 only after test15 worked (picture stock, no restart, probe_state said 44 records).")
        if a.what in ("apply", "test1", "test2", "test3", "test4", "test5", "test6", "test7", "test8", "test9"):
            say("  On 2026-12-06 test6 held and recorded at the full sensor height (purple, with horizontal breaks) and test5 restarted at REC:")
            say("  the DFE, between the sensor and the picture records, kept the 4K mode's own set-up. test7 (one sensor byte: the colour lead),")
            say("  test8 (the DFE's 4K list at full height) and test9 (the tall stage) go at that; the closing dump records what happened.")
            if a.what in ("test8", "test9"):
                say("  E16 writes the 4K front-end list in the firmware image's copy (ordinary memory, like every step). The camera copies that")
                say("  list into the front end only when it starts, so the closing session asks for a POWER-SWITCH cycle (not a battery pull).")
                say("  Whether the patch survives the switch on an A9 III is not known: the dump shows it. The list is shared with the other")
                say("  4K modes: use only full-frame 4K at 24p / 25p while it is applied.")
            if a.what in ("apply", "test1", "test2", "test3", "test4"):
                say("  Run probe_register (kit 0.7, read-only) first, and report it, before this.")
            say("  A restart is harmless (memory only: the camera comes back stock).")
        if a.real_rows:
            say("  --real-rows: the first scaler makes a 4384x2560 picture. Try it only after the default (squeezed) apply has worked on your camera,")
            say("  or if the default's file comes out 3840x2466 (the dump's resize view says OUTPUT LIMITED).")
        if a.rate30:
            say("  --rate30: the encoder steps cover 29.97p as well as 23.98p and 25p. Untested like everything else here.")
    elif a.what == "keeplog-putback":
        say("It puts back the keep-log step (N17): the camera core's forced restarts are on again. A battery pull does the same.")
    else:
        say("It has to follow an apply or a test of this kit (with the same --real-rows choice; the encoder and screen steps put back whatever was applied).")
    if a.keep_log and applying:
        say()
        say("!" * 78)
        say("KEEP-LOG (N16): two branches of the camera core's code, in its memory only, switch off its two forced restarts, so that a")
        say("  refused mode leaves the camera core's log in place for the closing dump. While it is on, a refused mode does NOT restart")
        say("  the camera: expect a frozen, glitching or black view in Movie, perhaps for as long as you stay in Movie. That is expected.")
        say("  THE CAMERA DOES NOT RECOVER BY ITSELF: after the closing session take the battery out for 10 seconds (the power switch is not")
        say("  enough). Never seen on an A9 III: if the camera stops answering, take the battery out, and report what the screen did.")
        say("!" * 78)
    if "K17" in steps:
        say("K17, the last step, is for a camera that ran a keep-log test of kits 0.4 to 0.12: those set one byte that the camera SAVES at a normal")
        say("  switch-off. Taking the battery out may then not undo it. K17 writes the camera's own 0 back, and only if the byte is still set. Emulated only.")
    if a.what not in STARTSETS:
        say("Every power-on (the power switch, a battery pull, a restart) returns the camera to stock (kit 0.5's kernel logs): so KEEP THE")
        say("CAMERA SWITCHED ON from now until the script says it is finished.")
    if a.what in STARTSETS:
        say("BEFORE YOU GO ON, MOVIE FIRST (the script checks it and writes nothing otherwise):")
        say("  1. Battery out for 10 seconds, back in, switch the camera on. A charged battery.")
        say("  2. Set %s." % MOVIE_24P)
        say("     Wait for the picture. Take a photo of the screen now: the STOCK framing, to compare with (a tripod helps).")
        say("  3. Set the dial to Still. Wait 10 seconds. Then connect USB (USB Connection Mode: Mass Storage (MSC)).")
        say("  Change no setting from here on. 25p, 30p, 50p, 60p, S&Q, APS-C S35 or SteadyShot Active: the script refuses.")
        say("  From step 2 on KEEP THE CAMERA SWITCHED ON until the script says it is finished: every power-on returns it to stock.")
    elif a.what in ("apply", "test0", "test1", "test2", "test3", "test4", "test5", "test6", "test7", "test8", "test9", "test10", "test11",
                    "test12", "test13", "test14", "test15", "test16"):
        say("SteadyShot: set it to OFF for every test (and say so in your report if you also try Active).")
        say("Before you go on: %s, a charged battery," % STILL)
        say("and a camera that was cold booted and has not been in Movie or S&Q since. (If it starts in Movie: set the dial to Still,")
        say("pull the battery for 10 seconds, put it back and switch on: it starts in stills.)")
        say("(If the open-gate state is already applied in this power-on, its steps will say NOTHING TO DO: that is fine.)")
    else:
        say("Before you go on: a charged battery, and %s." % STILL)
    if input("Firmware version in the camera's menu: ").strip() != FIRMWARE:
        raise SystemExit("Not %s. Nothing was sent." % FIRMWARE)
    if input("Type YES to write to the camera's memory: ").strip() != "YES":
        raise SystemExit("Not confirmed. Nothing was sent.")
    if not a.replug:
        one_session_apply(a.what, oplan, FIRMWARE, applying)
    for n, k in enumerate(steps if a.replug else (), 1):
        if not wait_for_drive(n == 1):
            raise SystemExit("The camera did not show up as a USB drive. Stopped before step %d (%s)." % (n, k))
        say()
        say("=" * 78)
        say("Step %d of %d: %s, %s" % (n, len(steps), k, a9m3_run.WRITE_STEPS[k][2]))
        cmd = [sys.executable, "-I", "-B", str(RUNNER), k, "--go", "--writes-memory", "--firmware-shown", FIRMWARE]
        clear = last_result_sha()
        if clear:
            cmd += ["--clear-result", clear]
        rc = subprocess.run(cmd).returncode
        which, f = step_outcome()
        if rc or which != k or not f or not f.get("ok"):
            say()
            say("STOPPED at step %d (%s): %s" % (n, k, "the session did not finish" if rc or which != k or not f else "outcome " + f["outcome"]))
            say("Steps before it are %s. To be sure of the camera's state: cold boot it (battery out for 10 seconds)." % ("applied" if applying else "put back"))
            say("Please send the newest folders in camera_private.")
            raise SystemExit(1)
    say()
    say("All %d steps passed (%s)." % (len(steps), a.what))
    if a.what == "test0":
        say("test0: only the column map (the 4K modes on 0x5002's full-height sensor set-up) and the read-out rows are changed; the picture")
        say("  records and every other table are stock. Set MOVIE (XAVC HS 4K or XAVC S 4K, 24p or 25p, full frame, SteadyShot OFF) and compare")
        say("  the framing with the stock view of the same scene (tripod):")
        say("  MOVED UP (expected): a normal 16:9 picture that shows about 9% of its height MORE above and less below")
        say("     -> the sensor reads its full height in this mode, and the camera keeps its stock window from the top. Go on to the open gate.")
        say("  SAME: exactly the stock framing -> the camera did not take the full-height set-up in this mode.")
        say("  A RESTART (an odd or black picture for a few seconds, then a normal one): stop here, and send the dump (the closing session")
        say("  reads why). Also report a dark band, lines or a colour cast. To put test0 back: test0_putback, or a cold boot.")
    if a.what in WINDOW:
        say("%s: %s applied. Set MOVIE (XAVC HS 4K or XAVC S 4K, 24p or 25p, full frame, SteadyShot OFF; note which format and frame" % (a.what, " + ".join(steps)))
        say("  rate you use), look at the rear screen and compare the framing with the stock view of the same scene (tripod):")
        if a.what == "test10":
            say("  EXPECTED if the DFE takes the list: NO horizontal breaks; a normal 16:9 picture moved UP by about 10 % of its height, at the")
            say("  stock scale (test6's picture without the breaks). Breaks as in test6: the DFE did not use the list written (report it).")
            say("  Say whether the colour is normal or purple, and whether AUTOFOCUS works (half-press, near and far).")
        else:
            say("  EXPECTED: the STOCK 16:9 framing over the whole frame, no breaks, no band at the bottom, and REC WORKS (record 2 seconds).")
            say("  Say whether the colour is as in test10. A restart in standby or at REC: say which.")
        say("  A restart, or a frozen or black view: the front end refused the list (the closing dump reads why; the restart put it back).")
        say("  Then record 2 seconds. The closing session (dump) follows: it reads whether the camera restarted.")
        say("  Please report: the framing, the breaks, the colour, autofocus, the format and frame rate, a photo, the clip, and any restart.")
        say("  To put it back: SWITCH THE CAMERA OFF (there is no put back launcher for %s; a battery pull does the same)." % a.what)
    if a.what in COPY:
        say("%s: %s applied. Set MOVIE (XAVC HS 4K or XAVC S 4K, 24p or 25p, full frame, SteadyShot OFF; note which format and frame" % (a.what, " + ".join(steps)))
        say("  rate you use), look at the rear screen and compare the framing with the stock view of the same scene (tripod):")
        if a.what == "test12":
            say("  EXPECTED: EXACTLY the stock picture (the copy is the stock list). Anything else (breaks, a band, colour, a restart, a black")
            say("  or frozen view) means the DFE cannot use a list from 0x0f82b000: report it, and switch the camera off.")
        elif a.what == "test13":
            say("  EXPECTED if the DFE takes the tall list: NO horizontal breaks; a normal 16:9 picture moved UP by about 10 % of its height,")
            say("  at the stock scale (test6's picture without the breaks). Breaks as in test6: report it (probe_register says which list).")
            say("  Say whether the colour is normal or purple, and whether AUTOFOCUS works (half-press, near and far).")
        else:
            say("  EXPECTED: the STOCK 16:9 framing over the whole frame, no breaks, no band at the bottom, and REC WORKS (record 2 seconds).")
            say("  Say whether the colour is as in test13. A restart in standby or at REC: say which.")
        say("  A restart, or a frozen or black view: the front end refused the list (the closing dump reads why; the restart put it back).")
        say("  Then record 2 seconds. The closing session (dump) follows, then probe_register (it asks for it).")
        say("  Please report: the framing, the breaks, the colour, autofocus, the format and frame rate, a photo, the clip, and any restart.")
        say("  To put it back: %s." % ("test12_putback, or switch the camera off" if a.what == "test12" else "SWITCH THE CAMERA OFF (a battery pull does the same)"))
    if a.what in STARTSETS:
        say("%s: %s applied. Turn the dial to MOVIE and change nothing else. Look at the rear screen and compare it with your photo of the stock" % (a.what, " + ".join(steps)))
        say("  picture (tripod):")
        if a.what == "test17":
            say("  EXPECTED: EXACTLY the stock picture. Record 2 seconds. Anything else (breaks, a band, colour, a restart, a black or frozen view):")
            say("  report it and switch the camera off; do not run test18.")
        else:
            say("  EXPECTED if the front end follows: NO horizontal breaks, normal colours, a normal 16:9 picture that shows about 9 % MORE of the scene")
            say("  above and less below, at the stock scale. (The whole 3:2 picture is a later step.)")
            if a.what == "test18":
                say("  Autofocus is knowingly wrong in this test: focus by hand. test19 has the autofocus that belongs to it.")
            else:
                say("  Say whether AUTOFOCUS works (half-press, near and far, centre and edges).")
            say("  A band at the bottom, breaks, or purple: the front end did not follow, or not everything did. Do NOT press REC. Take a photo.")
            say("  If the picture is right: record 2 seconds, and say whether the clip plays and looks right on a computer.")
        say("  A restart (an odd or black picture for a few seconds, then a normal one) puts the camera back to stock: the closing session says so.")
        say("  Please report: the framing, the breaks, the colour, autofocus, both photos, the clip if you made one, and any restart.")
        say("  To put it back: SWITCH THE CAMERA OFF (there is no put back launcher for %s; a battery pull does the same)." % a.what)
    if a.what in RECSET:
        say("%s: %s applied. Set MOVIE (XAVC HS 4K or XAVC S 4K, 24p or 25p, full frame, SteadyShot OFF; note which format and frame" % (a.what, " + ".join(steps)))
        say("  rate you use), look at the rear screen and compare the framing with the stock view of the same scene (tripod):")
        if a.what == "test15":
            say("  EXPECTED: EXACTLY the stock picture (the extra records carry the 4K list's own values). Anything else (breaks, a band, colour,")
            say("  a restart, a black or frozen view) means the camera core or the front end cannot take the longer set: report it, switch off.")
        else:
            say("  EXPECTED if the front end takes the values: NO horizontal breaks; a normal 16:9 picture moved UP by about 10 % of its height,")
            say("  at the stock scale (test6's picture without the breaks). Breaks as in test6: report it (probe_state says whether the set was sent).")
            say("  Say whether the colour is normal or purple, and whether AUTOFOCUS works (half-press, near and far).")
        say("  A restart, or a frozen or black view: the set was refused (the closing dump reads why; a restart puts the camera back to stock).")
        say("  Then record 2 seconds. The closing session (dump) follows, then probe_state (it asks for it).")
        say("  Please report: the framing, the breaks, the colour, autofocus, the format and frame rate, a photo, the clip, and any restart.")
        say("  To put it back: SWITCH THE CAMERA OFF (there is no put back launcher for %s; a battery pull does the same)." % a.what)
    if a.what == "putback-test12":
        say("putback-test12: the 4K table entry points at the stock list again (from the next Movie start). The unused copy stays in unused")
        say("  DFE memory until the camera is switched off; nothing reads it.")
    if a.what in ("test7", "test8", "test9"):
        say("%s: %s applied. Set MOVIE (XAVC HS 4K or XAVC S 4K, 24p or 25p, full frame, SteadyShot OFF; note which format and frame" % (a.what, " + ".join(steps)))
        say("  rate you use), look at the rear screen and compare the framing with the stock view of the same scene (tripod):")
        if a.what == "test7":
            say("  EXPECTED: test6's picture (the 16:9 view moved up, with the horizontal breaks). Say whether the COLOUR is now normal, still")
            say("  purple, or something else. A restart: this sensor byte is refused with the 4K DFE set-up.")
        elif a.what == "test8":
            say("  FIRST the power-switch cycle the closing session asks for (off, 10 s, on), THEN Movie.")
            say("  EXPECTED if the camera took the list: NO horizontal breaks; a normal 16:9 picture moved UP by about 10 % of its height, at")
            say("  the stock scale. Breaks as in test6: the camera did not copy the list again (the dump says whether the patch survived).")
            say("  Say whether the colour is normal. A restart, or a frozen or black view: the front end refused the list.")
        else:
            say("  FIRST the power-switch cycle the closing session asks for (off, 10 s, on), THEN Movie.")
            say("  EXPECTED: the STOCK 16:9 framing over the whole frame, no band at the bottom, and REC WORKS (record 2 seconds). Say whether")
            say("  the breaks and the colour are as in test8. A restart in standby or at REC: say which.")
        say("  Then record 2 seconds. The closing session (dump) follows: it reads whether the camera restarted.")
        say("  Please report: the framing, the breaks, the colour, autofocus, the format and frame rate, a photo, the clip, and any restart.")
        say("  To put it back: %s_putback, or a cold boot (needed anyway before the next test)." % a.what)
    if a.what in ("test3", "test4", "test5", "test6"):
        say("%s: only the sensor step %s is applied. Set MOVIE (XAVC HS 4K or XAVC S 4K, 24p or 25p, full frame, SteadyShot OFF; note which" % (a.what, steps[0]))
        say("  format and frame rate you use), look at the rear screen and compare the framing with the stock view of the same scene (tripod):")
        if a.what == "test3":
            say("  EXPECTED: a normal 16:9 picture moved UP by about 9% of its height, as test0 (the picture records are stock).")
        elif a.what == "test6":
            say("  EXPECTED: test3's picture: a normal 16:9 picture moved UP by about 9% of its height (the picture records are stock).")
            say("  test3 was PURPLE all over: say whether the colour is now normal, still purple, or something else. Also say whether")
            say("  AUTOFOCUS works (half-press on something with contrast, near and far). A restart: 0x5002's phase-detect set-up is refused here.")
        else:
            say("  EXPECTED if the camera core takes it: the WHOLE 3:2 sensor picture squeezed into the 16:9 view (things look about 16% shorter).")
            if a.what == "test5":
                say("  test5 is L5 with the 4K's own phase-detect layouts. If it HOLDS, L5's layouts were what the camera refused. If it")
                say("  RESTARTS like test1 / test4, the picture records or the ratio 27/32 were. Note the colour as well (test3 was purple).")
        say("  Then record 2 seconds. The closing session (dump) follows: it reads whether the camera restarted and the camera core's FW: lines.")
        say("  Please report: did the picture move up / what framing, the format and frame rate, a photo of the screen, and whether it restarted.")
        if a.what in ("test5", "test6"):
            say("  Kit 0.4 also asks for: the 2-second clip, the colour, whether autofocus works, and a STOCK photo of the same scene from the")
            say("  same tripod position (after the cold boot), so the framing can be compared.")
        say("  To put it back: %s_putback, or a cold boot (needed anyway before the next test)." % a.what)
    if a.what in ("test1", "test2"):
        say("%s: only the sensor step is applied. In Movie (XAVC HS 4K or XAVC S 4K, 24p or 25p, full frame), with SteadyShot OFF, look at the rear screen:" % a.what)
        if a.what == "test1":
            say("  EXPECTED if the sensor delivers the full height: the WHOLE 3:2 sensor picture squeezed into the 16:9 view (things look about")
            say("  16% shorter), no purple or black band at the bottom, no restart; a recording is a 3840x2160 file squeezed the same way.")
            say("  A few dark columns at the left and right edges are possible (0x5002's set-up was made for the 6000-wide stills read-out).")
        else:
            say("  EXPECTED if the sensor delivers the full height: a 16:9 picture from the taller first-scaler picture (what exactly the")
            say("  second scaler takes without the output-size step is not known), no purple or black band at the bottom, no restart.")
        say("  A purple/black band at the bottom or a restart: report it (and whether it happened before or at recording).")
        say("  To put it back: open_gate_putback%s, or a cold boot." % (" with --real-rows (open_gate_putback_real_rows)" if a.what == "test2" else ""))
    if a.what == "apply":
        if a.no_meta:
            say("The files' MP4 headers say 3840x2160 (--no-meta): editors may open them squeezed; a remux to 3840x2560 fixes that.")
        else:
            say("The files' MP4 headers (tkhd, stsd, Sony's PROF) now say 3840x2560: editors should open them at 3:2 without a remux.")
            say("  Sony's XML (in the file and the sidecar) still says 3840x2160, 16:9.")
        say("While it is applied the changed formats' OTHER frame rates (50p, 59.94p, 100p/120p, S&Q%s) find no encoder set-up: their"
            % ("" if a.rate30 else "; 29.97p as well"))
        say("  recordings are refused when they start. Other formats are not touched.")
        say("In-camera playback of the 3840x2560 clips is EXPECTED to work (the A9 III's playback code is the A7 IV's, which plays them), but")
        say("  it was never shown on an A9 III: try ONE clip, and if the camera says it cannot display it, do not retry; check clips on a computer.")
    if a.what in ("apply", "screen") and "S16" in steps:
        say("The screen step: in Movie the rear screen should now show the whole picture over the 3:2 panel, with the focus frames in the")
        say("  right places. A circle should look round. The viewfinder is NOT changed: it shows the picture squeezed into 16:9.")
        say("  While it is applied every 16:9 picture on the rear screen is stretched to 3:2 (other movie formats, 16:9 playback).")
        say("  Please report: the rear screen (a photo of something round helps) and whether the focus frames and touch focus sit right.")
    if applying:
        if a.keep_log:
            say("KEEP-LOG IS ON: if the camera core refuses the mode it does NOT restart; expect a frozen, glitching or black view in Movie")
            say("  instead. Note what the screen does. The closing session (--movie-check, or dump_info) reads the camera core's log.")
        else:
            say("Watch the screen when you set Movie: a restart of the camera core (an odd or black picture for a few seconds, then the normal")
            say("  one) returns the camera to stock. The closing session (--movie-check, or dump_info) reads the logs and says whether one happened.")
        if not movie:
            say(">>> BEFORE you unplug: set %s. Then unplug USB." % (MOVIE_24P if a.what in STARTSETS else MOVIE))
            say("  To find out afterwards whether the camera restarted: run dump_info before you switch it off.")
            if a.keep_log:
                say("  Keep-log is on: run dump_info in this power-on, then take the battery out for 10 seconds.")
        elif movie_session(a.what, a.keep_log) == "restarted":
            return
        elif a.keep_log:                              # its closing lines said: unplug, battery out (the lines below would contradict them)
            say("(A9 III open gate kit %s, a9m3_apply.py %s: finished)" % (KIT_VERSION, a.what))
            return
        say()
        if a.what == "apply":
            if a.rate30:
                say("Use only XAVC HS 4K, XAVC S 4K or XAVC S-I 4K, full frame, at 24p (23.98p) or 30p (29.97p), or 25p on a PAL camera, while it is applied.")
            else:
                say("Use only XAVC HS 4K, XAVC S 4K or XAVC S-I 4K, full frame, at 24p (23.98p) on an NTSC camera or 25p on a PAL camera, while it is")
                say("  applied. 29.97p (30p) WILL NOT RECORD CORRECTLY: it shares the sensor's tall window and its picture records, but its encoder")
                say("  is not set up (open_gate_apply_rate30 sets it up as well).")
            say("  Do not use 50p/60p, 100p/120p, S&Q, APS-C S35 Shooting or Proxy Recording. The 4K modes' other variants (0x2820 / 0x28c0)")
            say("  stay stock, and De-Squeeze Display stays off.")
        elif a.what in STARTSETS:
            say("While %s is applied use ONLY full-frame 4K at 24p, and change no setting: no other format or frame rate, no S&Q, no APS-C S35, no" % a.what)
            say("  SteadyShot mode. Switch the camera off before anything else, and before the next test.")
        else:
            say("While a test is applied use only full-frame 4K at 24p (23.98p), or 25p on a PAL camera; %s before anything else."
                % ("switch the camera off" if a.what in WINDOW + RECSET + ("test13", "test14") else "run test12_putback (or switch the camera off)"
                   if a.what == "test12" else "put it back (or cold boot)"))
        say("If the camera stops or restarts later: do NOT pull the battery or switch it off. Replug USB and run dump_info (it reads the logs")
        say("  that say why), then send camera_private.")
        say("To return to stock: %s." % ("switch the camera off and on (a battery pull does the same)" if a.what in STARTSETS else
                                          "battery out for 10 seconds%s" % (" (REQUIRED: keep-log is on, the camera does not recover by itself)" if a.keep_log else "")))
    if a.what == "keeplog-putback" or (a.keep_log and not applying):
        say("Keep-log is put back: the camera core's forced restarts are on again.")
        for line in KEEP_LOG_SAVE_LINES:
            say(line)
    say("(A9 III open gate kit %s, a9m3_apply.py %s: finished)" % (KIT_VERSION, a.what))


if __name__ == "__main__":
    main()
