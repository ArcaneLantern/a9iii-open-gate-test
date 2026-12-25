# A9 III 4.00 open gate: port notes

Status 2026-12-24 (kit 0.15: kit 0.14's steps, with reports that say whether the camera restarted by itself and a closing session that waits for a real unplug, last section; **kit 0.14: the picture stage opened to the whole 3:2 read-out (T16, Y16), the 3840 x 2560 file on it, and a 5760 x 3840 file (F16 / J16, P16, K19), section Kit 0.14, built and emulated, NOT run**; kit 0.13: keep-log without the byte that the camera saves, section Kit 0.13, built and emulated, NOT run; kit 0.12: Movie's two start record sets, which go out with every frame, grown in unused camera-core RAM and switched on by two words written last; 97 full-height front-end registers, the picture records and, in test19, the autofocus layouts in the same rows (A16 the control, D5 + Z16, Y5 + O16), section Kit 0.12: test17 and test18 RAN 2026-12-24, stock picture and a clean full-height picture, test19 not run; kit 0.11: one Movie record set grown to 44 records, RAN 2026-12-21: the core sent it without a restart, but it is the set sent when Movie ends, so test16 showed test6's picture, section Kit 0.11, withdrawn; kit 0.10: a read-only probe of the DFE memory's power state, the core's window locks and the window, section Kit 0.10, built and emulated, RAN 2026-12-16: the DFE memory asleep and both locks free in stills and Movie standby; kit 0.9: kit 0.8's tests and every step that writes the bank register 0xe3000470 withdrawn after test12 restarted the camera, section Kit 0.9; kit 0.8, the 4K list as a copy in unused DFE memory, switched on by its table entry: section Kit 0.8; kit 0.7's read-only register probe ran 2026-12-08. Earlier: kit 0.7, read-only register probe; kit 0.6 ran 2026-12-06: W16 refused, nothing written, section Kit 0.7; kit 0.5: test7 no picture, test8 / test9 back to stock after the power switch, section Kit 0.6): built from the firmware 4.00 files and emulated. Kit 0.1's read-only check said NOT READY on a first tester's camera (identity page 0x13ac000 holds run-time variables; kit 0.2 uses 0x13ad000). With kit 0.2 (2026-12-04) one tester ran test0 and test1: **test0 survived Movie and a recording (magenta cast); test1 (L5) restarted the camera on Movie.** With kit 0.3 (2026-12-05): **test3 (F5) held, the picture purple all over without banding; test4 (Q5) restarted like test1.** With kit 0.4 (2026-12-06): **test5 (P5) held in standby and restarted at REC; test6 (D5) held and recorded at full height, purple, with horizontal breaks;** K16 ran once with test5. No other write step has run on a camera. The cause is the DFE (kit 0.5 below).

## Kit 0.14 (2026-12-24)

**Kit 0.12 ran on 2026-12-24** (test17, test18): both steps DONE, no restart. test17: the stock picture, last second-stage transfer 0x0f800b60
/ 69 records. test18: "top 16:9 part from open gate 3:2", normal colours, no banding, 0x0f800b80 / 69 records. So sets that go out with every
frame reach the front end, 114 blocks arrive whole, and the purple came from the front end being set up for 96 blocks (until then inferred).
Tables written after a visit to Movie are used at the next entry. The dumps also read rear panel type 3 and viewfinder type 2, and the resize
flags that would limit the output size at 1 / 1 (not limited).

**What was missing for 3:2 is only the cut**, in three places that have to agree. Everything else of test18 stays as it is.

| Place | Stock, test18 | Kit 0.14 |
|---|---|---|
| picture records 0xdfbde0 / 0xdfc998: the window in front-end rows (counted after the 4 dummy rows) | 3,396 rows from row 44, crop 12, 12, 6018 x 3372 | 3,996 rows from row 56, crop 12, 12, 6018 x 3972 |
| the first scaler in them | 6018 x 3372 -> 4384 x 2466 | 6018 x 3972 -> 4384 x 2466 (T16, Y16) or 5824 x 3840 (F16, J16) |
| the front end's output frame, table D rows 18 / 19 (0x11647a8, 0x11647ce), fields [10..15] | 26, 18, 12, 3372, 12, 12 | 26, 30, 12, 3972, 12, 48 |
| the fit ratio, table A rows 18 / 19 (0xfce204, 0xfce228), bytes [2] / [3] | 1, 1 | 32, 27 (T16, Y16), 51, 43 (F16, J16) |

The core copies tables A and D into RAM only at start-up (0x3321d4), so the steps write those copies too (0x26f4ae8, 0x26f4b0c, 0x26f5b04..,
0x26f5b90.., 0x26f73a4..); 0x331f88 swaps the two ratio bytes on the way. The window ends at front-end row 4055, because row 4056 is partly
overwritten in every second frame: 24 of the 3,996 active rows are left out at the bottom.

**27/32** is the A7 IV's ratio: the resize calculation then believes that the squeezed first-scaler picture is a 3:2 one and takes all of it, so a
3840 x 2160 output is the whole picture squeezed, and a 3840 x 2560 output is the whole picture in its right shape (5,958.6 of the 6,018 columns).
**43/51** does the same for a first scaler that already makes 3:2 (5824 x 3840 -> 5760 x 3840).

**The steps.** Each start-set step has the values of Z16 / O16, and the picture stage on top; the two switch words of struct 0xfcc0c0 are the last
two sites, as before.

| Run | Steps | New design | Words | Guards |
|---|---|---|---|---|
| test20 | D5, T16 | `startsettall_a9m3_v1` | 701 | 128 |
| test21 | Y5, Y16 | `startsettallaf_a9m3_v1`: T16's words and the 58 layout fields (their window start follows: +0xca = 174 / 172) | 759 | 122 |
| 4k | Y5, Y16, L16, L19, I19, S16 | none: `outsz2560`, `ogfile2560_hs_s` v2, `ogfilesi2560` v1 and `lcdfill` of kit 0.1, now on a sensor and picture stage that agree | | |
| 5.7k | Y5, J16, P16, K19, S16 | `startset57af_a9m3_v1` (J16), `og57cp_a9m3_v1` (P16), `ogfile57r300m1_a9m3_v4` (K19) | 840, 5, 310 | 122, 21 |
| 4k / 5.7k `--manual-focus` | D5 for Y5, T16 for Y16, F16 for J16 | `startset57_a9m3_v1` (F16) | 782 | 128 |

**5760 x 3840** follows the A7 IV's working state (`og57cp`, `ogfile57r300m1`), in the form this body needs:

- P16, five words in camera-core RAM, the size last. The six output planes take memory id 0x43f (units of 53,084,160 bytes), which this body has and
  Sony's own 8192 x 4320 and 7680 x 4320 rows of the same size table name; the A7 IV had to add it. Two layout limits change so that six planes
  open beside the live view's buffers in any order (0x24bf6b0: 2 -> 1, 0x24bf7a0: 1 -> 2). One instruction of the split rule 0x51319c (0x5131ee
  `cmp r4, #3` -> `cmp r4, r4`) gives a movie of size class 3 four scaler units. The movie size table's 4K row (0x1b02e6c): 3840 x 2160, id 0x2d9
  -> 5760 x 3840, id 0x43f. The unit-count byte that the first A7 IV steps used (0x1b03058) is in a block the camera saves, so it is **not**
  written. P16's guards want F16's or J16's picture records and the two switch words in place: on any other state it writes nothing.
- K19: 296 av-cam sites and 14 libmpr sites (the A7 IV's design at this body's addresses): both encoder cores, unit-type row 3 in an order that
  holds the picture ({0x477, 0x486, 0x474, 0x47a}), raster and level in the descriptors and profiles of XAVC HS 4K and XAVC S 4K at 23.98p and
  25p, the 100M (and higher) profiles at 300 / 340 Mbps with the figures of Sony's own dormant 5760 x 3240 profiles, I and P pictures only (M = 1)
  with the HEVC edit list at 0, and the MP4 headers at 5760 x 3840. K20 puts it back (for the record; no run sends it).

**Order inside a run:** sensor step, start sets, output size, encoder, screen. If a later step stops the run, the picture side and the file do not
match: the script asks for a battery pull and for no visit to Movie. av-cam and libmpr live on the main processor, whose memory may outlast the
power switch: so a start-set run now also refuses a camera whose read-only check finds av-cam sites at a design's value, and the way back is a
battery pull. The gates of kit 0.12 stay (last Movie mode 0x8c0, Movie not running). 4k and 5.7k also want the NTSC timing in the stored record
(the encoder descriptors cover 23.98p and 25p; PAL's 24.00p has none).

| Step | Library | Bytes | SHA-256 |
|---|---|---|---|
| T16 | `libJit_a9m3_T16.so` | 27,880 | `2a5ae75ad98e3e40d8fb6b290d31cd0a814581d3661d2ced1098500af179655a` |
| Y16 | `libJit_a9m3_Y16.so` | 28,440 | `f62867ebde2df296b42929e24ae243b2eb8c434eaddcd48572f7b7aed7d211e1` |
| F16 | `libJit_a9m3_F16.so` | 28,856 | `2963530b2eb5b33545df93fafbb507fca420f427ccb418be58ee5b7467579bba` |
| J16 | `libJit_a9m3_J16.so` | 29,416 | `8e18cf567d40290fb4a6946889698049022404847a22352de5df885e2d7f295a` |
| P16 | `libJit_a9m3_P16.so` | 16,952 | `92a0d2d8c72ec3e6048915d8b5547149d7ac763a9deb93f0bd9ef53da60f4cb4` |
| K19 | `libJit_a9m3_K19.so` | 35,256 | `3f8aaccfb447209a820d4762b620538d14fe2151e1ae15d17f1e36db7a48e36a` |
| K20 | `libJit_a9m3_K20.so` | 35,272 | `24f87388110bf5f0f4e9361ba3cb02e08af03a337143445387be46a90116e7ea` |

**Withdrawn:** `apply`, `putback`, `screen`, `screen-putback`, `test1`, `test2`, `--real-rows`, `--rate30`: built on L5 / R5, whose 114-row layouts are
wrong (section Kit 0.12) and whose picture stage waits for rows a 96-block front end never sends. The libraries stay for the record.

**Checked offline:**

- the four start-set designs from the bytes in their files (`emu_design014.py`): the core's own start-up fill run on the design's tables gives
  exactly the RAM bytes the design writes, in NTSC and PAL; the resize calculation takes every row for 3840 x 2160, 3840 x 2560 and 5760 x 3840;
  sensor, front end, picture stage and autofocus count 114 blocks up to raster row 4217 (`agree.py`: the firmware's own writers of the shared input
  interface take the new records and layouts);
- the kit's libraries on a model of the camera's memory (`emu_a9m3_tall.py`, `emu_a9m3_startset.py`): each run in order, every guard, a write lost at
  every place, repeats, wrong states refused; then the core's own code on what each run leaves (`emu_kit014.py`, 79 checks in NTSC and 79 in PAL):
  every run sends the front end exactly what test18 sent it, in the same order, and the same release when Movie ends;
- `og57cp`: the firmware's own memory allocator opens the six planes and the two large record buffers in every order tried beside what an A7 IV holds
  open in Movie (`emu_dmm_og57_a9m3.py`); the split rule over all 2,400 inputs (56 answers change, all 3 -> 4, no new fatal);
- the encoder side: the stock functions of av-cam.bin and libmpr.so on the changed tables (`run_og57_emu_a9m3.py`, 18 checks) and the MP4 headers for
  every request;
- the whole apply script as a tester runs it, every library really run on the model (`emu_live014.py`, 21 cases): all the runs with their PROOF line,
  sets that the core did not send, and the runs that must stop: PAL for 4k, no Movie visit, 25p / 30p, a run on top of another, a recording part
  left over, a lost write in Y16, P16, K19 and S16;
- the read-only check and dump know every new state (106 cases); all self-tests and dry runs on Windows and Linux; the 57 write libraries rebuilt
  from the published source, byte for byte the same; the phone app's own self-test and dry run on an Android emulator (no camera).

**Not known:** what the hardware does. In particular: the timing (at 23.98p the read-out runs 3.58 ms into the next sensor frame; Sony's own 29.97p
runs 4.26 ms; the smallest lead before a row is overwritten is 18 ms); autofocus at full height; whether the core fetches P16's changed instruction
at once; the memory an A9 III really holds open in Movie (an HDMI cable adds buffers: leave it out with 5.7k); four scaler units at this size on this
body; heat and card speed at 300 Mbps. Lens distortion compensation would sit about 330 rows off centre with the full-height window, so it has to be
off. The display delay (0x4f0d80) reads a row that is 0.69 ms early at full height, in test18 as well.

## Kit 0.13 (2026-12-24)

**Keep-log without a saved byte (N16 / N17, `keeplog_a9m3_v2`).** K16 set bit 6 of the debug byte 0x1b03136 = block 0x1b03048 + 0xee. That
block is one of the 16 RAM areas the image lists for saving (item 0x30072: 15 addresses, one more, then the item ids; found in every
build of this processor family). At a normal switch-off the camera copies the areas into its own storage, at start-up it loads them
(shown on an A7 IV and an FX30 with other bytes of the same block; on the A9 III read from the image only). So a byte written there can
survive a battery pull. Section Kit 0.4 calls the block plain BSS that a battery pull clears: that is only true if the camera was not
switched off in between. The tester's dumps after both keep-log days (2026-12-06, 2026-12-09) read 0x00.

N16 leaves the byte alone and changes the two branches that test it, one bit pattern each, to the same targets:

| Address | Word | Stock | N16 |
|---|---|---|---|
| S-Ele Refresh 0x51116e | 0x51116c | `b1 15 0d d4` (bmi 0x51118c) | `b1 15 0d e0` (b 0x51118c) |
| WatchDogTimer 0x4f68f8 | 0x4f68f8 | `09 d4 13 a0` (bmi 0x4f690e) | `09 e0 13 a0` (b 0x4f690e) |

Guards: the code before and after both branches, the forced exceptions and both targets (eight ranges, compared with the 4.00 file). Bit 1
of the byte (skip the refresh altogether) works as before. Checked with Sony's two functions run whole (240 cases: the refresh count, the
switches they read, the answer of their first calls): the same calls, arguments and writes as with K16's byte, no forced exception in any
case; stock forces one in 105 of them. These are code words: the emulation cannot show whether the core fetches them fresh or still holds
the old line in its instruction cache. If it does, the camera restarts as it does without the option.

`keeplog-putback` is N17, then K17 (K17's guards are Sony's two branches, so it has to come second). K17 now also serves a camera that kept
K16's byte; the script then prints how to make the camera save the 0. K16 is withdrawn: the runner refuses `--go` for it. Design:
`modding/a9m3/build_saved_area_free.py`. The dump's line about the debug byte says what 0x40 means now.

## Kit 0.12 (2026-12-23)

**Kit 0.11 ran on 2026-12-21** (test15, test16): both steps DONE, no restart, the release count at 0x1900aac was 44 after each. test15's
picture was stock, test16's was test6's: the full height, purple, five breaks at the same rows. The route (a longer record set in
camera-core RAM, switched on by a descriptor word) works. The set was the wrong one: set [1] of the struct at 0xfcc0c0 is the **release**
set, queued only when Movie ends (0xba1b72 -> 0xba18a6 -> 0x8d8b52 -> 0x8d8b2a -> 0x8d9d3a). The next entry loads the stock 4K list over
its values.

**How the core drives the front end in Movie** (code read and emulated, nothing run). Struct 0xfcc0c0 = four set descriptors for mode code
0x6f, copied to the Movie object 0x13a6694 (+0x34..+0x40) by "set mode" 0x3236dc:

| Set | Records | Role | Sent |
|---|---|---|---|
| [0] 0xfcc764 | 18 | stops every block | at set mode |
| [1] 0xfcc770 | 19 | release | when Movie ends |
| [2] 0xfcc77c -> 0xfccc34 | 6 | "sgc pre process": starts the input side | **every frame** (0x8da1e4) |
| [3] 0xfcc788 -> 0xfcccf4 | 6 | "sgc post process": starts the output side | **every frame** (0x8da1e4) |

Values placed in front of the start records of sets [2] and [3] are written after the driver's own per-frame values and before the blocks
of that frame start. A kick holds at most 255 records and 0x2000 bytes; the largest one with the new sets has 161 records.

**Four sides have to count the same rows.** A block is 42 sensor lines = 36 picture rows + 6 focus-pixel rows. Stock 4K: 96 blocks, the
front end sends rows 0..3551 (96 rows of the autofocus plane, then the picture). Column 7 (0x5002's full-height read-out, D5 / test6):
114 blocks, rows 0..4217. The 114-block values come from rules in blocks, timer and line width that hold on all 29 stock register lists:

1. sensor: D5's tables (test6), unchanged;
2. front end: 97 registers, 91 static ones and 6 that the driver sends itself with every frame (raw-memory addresses of the autofocus
   plane, the focus-row pattern). `dfelist_a9m3_v1` / `_v2` and `recsettall_a9m3_v1` (kits 0.5 to 0.11) held 83: 78 right, 5 two rows off
   (the optical-black windows a5.0:83, 85, 89, 8b, 8d), 14 missing. **Do not reuse those value sets**;
3. picture records 0xdfbde0 / 0xdfc998: 20 halfword fields in each count rows of what the front end sends (e.g. +0x2a0 the last row, 3551 ->
   4217; +0x1de the blocks, 96 -> 114; the window start +0x318, 144 -> 162);
4. autofocus layouts 0xe15710 / 0xe159c0: 29 halfword fields in each (e.g. +0xb4, 3551 -> 4217). The 114-row layouts of `ogsq`, `ogsqt` and
   `ogh2560` are wrong in eleven fields that belong to the line width (768 = 8 x 96 looked like a row count). **Do not reuse them.** The
   sensor-side autofocus rows of stream 1 ([9] / [10] / [13]) are 3 / 6 / 678 for 114 blocks, as in 14 of Sony's own full-height modes.

This one rule explains every earlier result: a stage that waits for a row the front end never sends (4217 in test1, test4 and test5)
blocks; the core counts the stages that still wait (flag 0x1bd4754) and forces the exception at 0x51118a after 11 in a row (read in the
code; its link to the tests is inferred). Picture stage and autofocus stage also write one shared input interface, so stock layouts do
not go with 114-block picture records (test5).

**The write** (`windows/tools/modding/a9m3/build_startset_a9m3.py`, designs `startset4k`, `startsetfull`, `startsetaf`). The area is the one
kit 0.11 used and verified: 0x600 bytes at 0xff2780, the start-up copy of list 0x0f8266e0, dead after start-up, every byte checked first.
Two descriptors at 0xff2780 ([2]) and 0xff2790 ([3]), the records from 0xff27a0. The two switch words are the last two sites: 0xfcc0cc ->
0xff2790, then 0xfcc0c8 -> 0xff2780. Both or none: a step that does not finish puts its words back in reverse order. Set [1] stays stock.

| Test | Steps | Design | Words | Guards |
|---|---|---|---|---|
| test17 | A16 | `startset4k_a9m3_v1`: 17 + 22 records with the stock 4K values (0x500 bytes) | 244 | 82 |
| test18 | D5, Z16 | `startsetfull_a9m3_v1`: 18 + 22 records with the 114-block values (0x520 bytes), and the 40 picture-record fields | 289 | 105 |
| test19 | Y5, O16 | `fhaf_a9m3_v1`: test3's six tables with stream-1 autofocus rows 3 / 6 / 678; `startsetaf_a9m3_v1`: Z16's words and the 58 layout fields | 347 | 99 |

**Guard: Movie first.** The sets serve every Movie format (mode code 0x6f), the values only drive mode 0x8c0 (full-frame 4K 23.98p; 0x28c0
is SteadyShot Active). The Movie object keeps the last mode: 0x13a66a4 and 0x13a66b0 must be 0x8c0 and 0x13a66a0 (running) 0. The apply script
reads them with the state probe before any write, and A16, Z16 and O16 have the same three words as their first guards.

| Step | Library | Bytes | SHA-256 |
|---|---|---|---|
| A16 | `libJit_a9m3_A16.so` | 21,288 | `2e8c85a1763826c04c98323c0cc3c8317fc5de3f6a20d04a26ef4630878d517c` |
| Z16 | `libJit_a9m3_Z16.so` | 22,392 | `d51576c2b2bbb06282805c01277cbf1ae3998794fb2c97dbaedd5709a8d6fe2b` |
| O16 | `libJit_a9m3_O16.so` | 22,936 | `12797c7805d6c7b015750d079f3dff323e718257f17af9908d217d56fac2e7a8` |
| Y5 | `libJit_a9m3_Y5.so` | 30,432 | `a11e463c0ba22abe50803bff9601fc25298200a67485cdc978ac0483785de161` |
| Y6 (put back of Y5) | `libJit_a9m3_Y6.so` | 30,480 | `79cc02aaeade6c5cf1aa449da81f9392c3eaa46a6e8dee564b29bc03f101a638` |
| probe_state v2 | `libJit_a9m3_state.so` | 19,520 | `cee81840adf90203ec578e662e79f9b6de6d5e43ed0d6a50c8cc30700a530b71` |

A16, Z16 and O16 are `readcheck.c` level 16, Y5 / Y6 levels 5 / 6, from the published copy, which did not change. Each prints its build
line and the runner refuses a result whose build is not the step's. C16 and X16 stay in the kit for the record; the runner refuses to
send them. `probe_state` (now `a9m3state_v2`, still read-only) also reads the queue and the waiting flag in every sample, and 13 more whole
pages at the end: the area, the sets, the picture records, the autofocus layouts, the front end's output record, and the black level data for
the study of the purple among them. Its report names the last Movie mode, the four set descriptors, what the area, the records and the
layouts hold, and the core's last stage-2 transfer.

**The proof in a dump.** The queue entry for the second stage keeps its last source and count (0x1900b10, 0x1900b1c low half): stock
0x0f800a00 / 53 (54 in stills), test17 0x0f800b60 / 69, test18 and test19 0x0f800b80 / 69. The closing session of the three tests is the
state probe and the dump in one connection, and prints this as its PROOF line.

**Checked offline:**

- the camera core's own code (set mode, sync generator, set parameter, start, kick), emulated over three frames with the control sets and
  the full-height sets: 17 of 17 checks in each of the four 4K modes. Control: no register differs from stock after any frame. Full height:
  exactly the wanted registers differ, and no other (`emu_startset.py`);
- the libraries themselves, run on a model of the camera's memory: 718 checks for the write libraries (`emu_a9m3_write.py`) and 147 more
  for the new ones (`emu_a9m3_startset.py`: wrong or missing Movie mode, Movie running, another test's state, foreign bytes, a write lost at
  every place, repeats). Then the core's own code on what they leave: 23 of 23 checks in NTSC and in PAL (`emu_kit012.py`);
- the firmware's own writers of the shared input interface give the same 31 registers from the derived picture records and from the derived
  layouts (`raster114.py`, 13 of 13). Its row table for every test, seen results included, is `raster_lint.py`;
- the whole apply script as a tester runs it, with every library really run on the model: the three tests with their PROOF line; sets that
  the core did not send, reported as not sent; and five runs that must stop (no Movie visit, 30p, Movie still running, the test already
  applied, a lost write);
- 86 cases for the read-only check and the dump, 75 for the state probe; every runner and apply self-test.
- all 48 write libraries rebuild byte for byte from the published source and headers; every launcher's dry run and self-test, the Linux ones on
  Linux. The macOS launchers were checked for syntax only.

The builders and these emulations are in the kit for review. They need the firmware image and shared helper scripts, which are not in the kit.

**Not known:** what the front end's hardware does with the values, the sensor link and real timing. That the purple goes with the breaks is a
conclusion by elimination (test0 changed only the column map and one geometry row, and was purple already).

**After test18:** the picture stage over the whole height (front-end table D and its RAM copies, the window ending at front-end row 4055 at
most), then the fit ratio 27/32: the full 3:2 picture. (Kit 0.14, above.)

## Kit 0.11 (2026-12-17)

**Correction (kit 0.12):** this section takes set [1] for the closing set of a Movie entry. It is the release set, sent when Movie ends.
The set and its count of 44 were sent as described; the values never met a frame. test15 / test16 and C16 / X16 are withdrawn.

**Movie entry, traced offline** (`work/a9m3_trace/MOVIE_ENTRY.md` in the map; nothing run). At Movie entry the camera core sends the
mode's DFE list (the 4K list 0x0f8149a0, 132 records) and, from its own RAM, a queue of small register record sets of its own. For mode
code 0x6f the closing set is set [1] of struct 0xfcc0c0: descriptor 0xfcc770 = {0xfcc9d4, 0x260, 19}, 19 records of 32 bytes. It is
queued last, after the 4K list (unit 1 queue slot 1 index 0 at 0x1900a98: +0x10 type, +0x14 count, +0x1c valid). The core sends it
under its own lock, with the DFE awake. Kit 0.7's stills page holds 17 there; a Movie entry 19.

**The write (designs `recset4k_a9m3_v1` and `recsettall_a9m3_v1`, `windows/tools/modding/a9m3/build_recset_a9m3.py`).** A closing set
of 44 records (0x580 bytes: 25 extra, then the 19 stock records) at 0xff27a0..0xff2d20, its descriptor {0xff27a0, 0x580, 44} at
0xff2780, both inside the firmware image's start-up copy of the Super 35 list 0x0f8266e0 (modes 0xb21 / 0xbc1, dead after start-up;
every byte checked against the image as a guard first). The last site is the switch: struct 0xfcc0c0 word 1 (0xfcc0c4) 0xfcc770 ->
0xff2780. The 25 extra records hold the 83 registers that `dfelist_a9m3_v1` changes in the 4K list, in the lists' own record form
(six registers of one page and bank per record, in the list's order; each of the 83 is written once by the 4K list):

- `recset4k_a9m3_v1` (C16, test15, the control): their 4K values. 266 words, 92 guards.
- `recsettall_a9m3_v1` (X16, test16, with D5): `dfelist_a9m3_v1`'s 83 full-height values. 265 words, 93 guards.

**C16 / X16** are `readcheck.c` level 16 with a words header from `helper_a9m3/gen_a9m3_write.py` that defines
`WORDS_UNDO_REVERSE` (a step that does not finish puts back its words in reverse order, so the switch goes back first). The published
`helper/readcheck.c` gets that block (compiled only when a header defines it: every other library byte for byte as before; all 43
write libraries rebuild from the published copy byte for byte). No level 17: put back = switch off.

| Step | Library | Bytes | SHA-256 |
|---|---|---|---|
| C16 | `libJit_a9m3_C16.so` | 21,800 | `aaab344475f466c9db49436a276b5413d660345d068da10dae2ae9d0b534a59f` |
| X16 | `libJit_a9m3_X16.so` | 21,816 | `d6eb5f4f9800517c1070af914d412a5a61e0515c4afbb3792f761f463651b594` |

Each prints its build line after its first, and the runner refuses a result whose build is not the step's. `probe_state` now names
the closing set's count from page 0x1900000 (44 = the longer set was sent; 19 = stock; 17 = stills).

**Checked offline:** the builder asserts every address and record against the 4.00 image. The camera core's own code, emulated
(Unicorn, `emu_recset.py`): with the switch the core queues the 44-record set from the new descriptor, and the stock path otherwise
(30 of 30). The libraries, emulated (`emu_a9m3_write.py`, 629 checks in all, 34 new): DONE with every site in design order and the
switch last; NOTHING TO DO when applied; refused (nothing written) on any wrong guard, foreign bytes in the descriptor, the buffer or
the switch, or the other record-set step's state; a lost write anywhere puts back every word in reverse; with every other level-16
step before it, its own words only. Every runner self-test passes.

**Not known:** whether the DFE takes 25 records more in the closing set (test15), and whether the full-height values, sent by the core
at the right moment, remove test6's breaks (test16). If test15 says 19 after a DONE apply: the closing set is not the last one sent,
or the core's data cache held the old word; both are safe (stock picture).

## Kit 0.10 (2026-12-16)

**Correction (kit 0.12):** in every USB session the Movie object says that Movie is not running (0x13a66a0 = 0), also with the dial on Movie. So
"Movie standby" below means after Movie was released, and the DFE memory being asleep there says nothing about frames that run.

**Offline study after kit 0.8** (read-only, nothing run): every camera-core access to the DFE window 0xe3008000 is made under its
TOPPERS semaphore 0x12 (the EDIF context at 0x182e298 holds the lock ids: +0x1c = 0x12 window, +0x28 = 0x0e DMA channel); the DFE's
memory is powered by `changeDramPowerState` (0x32520c): state word 0x13a68e4 (1 self-refresh, 2 on, 3 on at 1600), ticket rows
0x19009d4 (state 2) and 0x19009e4 (state 3), hold byte 0x14b99c3, last change 0x19009d0 (old << 17 | new << 21). Kit 0.7's pages:
stills last change 2 -> 1, Movie 3 -> 1, every ticket 0: asleep in both. The edif debug shell reads only the core's UART and starts
only when the updater-written console flag says so: not reachable by the kit.

**probe_state (a9m3state_v1, `libJit_a9m3_state.so`, 19,232 bytes, SHA-256 `709d4fbf33182f543ee39612d0fc33ae658d2a2a10b75d6fc6f18cac71c2c19d`),
read-only** (direction-0 transfers only, the buffer mapped read-only, one result file created new):

- S0 guards (the 4K entry 0xfd3fcc, the bank table 0xfd408c) and S1 the 8- / 4-byte transfer test on RAM (kit 0.7's R1);
- S2 8 samples 250 ms apart, S4 4 more after the window: the words 0x19009d0 (0xb0 bytes), 0x13a68d0 (0x20), 0x13a65b0, 0x14b99c0,
  the EDIF context 0x182e280 (0xa0), the S-Ele Refresh counter 0x1b19aa0, the keep-log byte page 0x1b03130; semaphores 0x12 and 0x0e
  through the core's control-block table 0x1be3098 (16-byte block: queue, init block, count; FREE / HELD / waiting; a pointer outside
  0xc0000..0x2800000 is not followed); the register 0xe3000470 (8 bytes). The first sample also prints the touched pages whole;
- S3 the window's 8 pages (SHA-256 against the start-up's last bank, the bytes), then 8-byte reads at offset 0, 0x800 and the first
  non-zero word of each page (only if 8-byte transfers are EXACT), each compared with the page read; S4 ends with the window's hashes
  again.

The runner (`a9m3_run.py state`) reports the memory state per sample (asleep / awake / changed, tickets, last change, hold byte), the
two locks, the lock ids, the last list fetch, the S-Ele counter, the register values, the 8-byte reads against the page reads, and
refuses a result whose build line is not this library's.

**Checked offline:** the generator asserts every address against the 4.00 image (the table's MOVW/MOVT at 0x638cd8, the id limit 0x81,
the count load at 0x638dc0, the image's state words). Emulation (Unicorn, kit 0.7's real pages from the tester's camera, a model
control-block table): 68 of 68 checks in 11 cases (stock, memory awake, lock held with a waiter, state changing mid-run, pointers
outside, 8-byte transfers wide, window moving, a failed page transfer, failed register reads, an empty table, a result already
present). Every runner self-test passes (46 modes).

**Run 2026-12-16 (19:25 stills, 19:26 Movie 4K 24p standby, UTC; one A9 III; live view in both):** DFE memory state 1 in all 12
samples of both runs, tickets 0, hold byte 0xff; before 2 (stills, 0x00250300) and 3 (Movie, 0x00270001); last fetch {0x0f80db20,
112} / {0x0f8149a0, 132}; semaphores 0x12 (control block 0x1bdff14) and 0x0e (0x1bdfed4) FREE, count 1, no waiters, in all 24
samples; register 0x8000000000000000 throughout; 8 and 4 bytes EXACT; the window the same in both runs and in 8-byte and 4 KB reads,
no bank. Every sample equal to the first. The window differs from kit 0.5's and kit 0.7's (each a different power-up): mostly zero
with scattered single bits, some recurring: inferred to be memory nothing wrote since power-on, at address part 0. A copy through the
window during a USB session cannot work at idle. **Runner fix** (from the tester): `state` kept its samples as bytes, which
`manifest.json` cannot hold; now hex text, and the self-test stores every mode's results as a live run does.

## Kit 0.9 (2026-12-09)

**Kit 0.8's run (2026-12-09 02:29-02:33 UTC, three one-session runs, no dump):**

- test12: check READY; W18 part A passed (entry `{0x0f8149a0, 132}`, the image's list 4.00, the 8- / 4-byte RAM self-test); the
  register read `0x8000000000000000`; the window had 48 non-zero bytes. Part B wrote `{0x0f828000, 0}`. Part C: **the window did not
  show bank 0x0f828000's start-up data**, so nothing was written to DFE memory and the entry stayed stock. Part F wrote `{0x0f800000,
  0}`. Outcome NOTHING WRITTEN. By the tester's report, **Movie then restarted the camera**; the next check was READY (stock).
- The camera's only changes were those two 8-byte writes to 0xe3000470. Kit 0.6 (W16 refused in part A, before any write) and kit
  0.7 (read-only) were each followed by a working Movie, so the register write is the likely cause (no dump: not proven).
- The register read `0x8000100001080000` (0.6, D5 applied), `0` (0.7) and `0x8000000000000000` (0.8). The window has never matched a
  named bank, and the write did not bring up the expected one. Through the service path the register / window pair does not behave
  as the camera core's lists see it, yet writing it disturbs Movie start. W18 did not print the window after the switch, so "write
  ignored" and "bank not as expected" cannot be told apart.
- test4 (Q5) restarted at Movie again; test4 with K16 froze in Movie and the PC lost the camera (the closing dump cannot run).

**Withdrawn:** test10, test11 (W16), test12, test13, test14 (W18 / V18) and putback-test12 (U18): a9m3_apply.py refuses them, even
as a dry run; a9m3_run.py refuses `--go` for W16 / W18 / V18 / U18 (their `--selftest` and `--dry-run` stay). test4 `--keep-log` is
refused. Launchers and app buttons removed. No library changed. The copy route itself is untested: no copy was made.

## Kit 0.8 (2026-12-09)

**Kit 0.7's run (2026-12-08, stills then Movie standby, both complete):** 0xe3000470 reads **0** as 8 bytes and as 4 + 4 bytes in
both states (no read-back; kit 0.6's `0x8000100001080000` came with D5 applied). The window held a sparse bit map (148 non-zero
bytes), did not move, and matched none of the 105 list groups. The DFE fetch queue's context 0x1900a4c held, at +0x24 / +0x2c,
`{0x0f80db20, 0x70}` in stills and `{0x0f8149a0, 0x84}` in Movie; its descriptor 0x1900bb8 was `{0x0f8149a0, 0x0e8a0000, 0,
0x01010084}`.

**The list fetch (traced in the 4.00 image):** 0x332b74 maps (type 0x6e, mode) to an entry of the 81-entry table 0xfd3e04; the 4K
modes 0x820 / 0x8c0 / 0x2820 / 0x28c0 all get entry 57 at **0xfd3fcc** = `{0x0f8149a0, 132}`. 0x323bac / 0x323bc0 read `{list,
count}` through it, 0x8dbd4e queues it in the context above, 0x8dbe7e builds the descriptor, 0x3271ec programs a DFE DMA channel
(0xe3002000 + 0x80 x ch), and **the DFE copies the list from its own memory** at the address given. 0xfd3fcc is named by one
instruction only (0x332e16). No code reads a list's contents on the camera core's side. So a changed list must be in DFE memory, but
the table entry that names it is ordinary coprocessor RAM.

**W18 / V18 / U18 (a9m3copy.c, a9m3copy_v1; one source, `-DSTEP_STOCK` / `-DSTEP_TALL` / `-DSTEP_PUTBACK`):**

- Target **0x0f82b000** (window offset 0x3000 in bank 0x0f828000). The start-up copy fills bank 0x0f828000 only to 0x0f82aa00 (the
  highest end of any list); no start-up or run-time list and no pointer in the image reaches 0x0f82aa00..0x0f830000. The list is
  4,224 bytes (132 words of 32 bytes), so it ends at 0x0f82c080.
- **The bank is confirmed by contents:** window[0..0x2a00] must equal image 0xff40a0 (the start-up source of that bank: 4,724
  non-zero bytes, unique among the banks; kit 0.7's resting windows match it only at their zero bytes, 6,006 / 5,972 of 10,752).
- A: the entry is `{0x0f8149a0, 132}` (or `{0x0f82b000, 132}`: verify only), the image's list = 4.00 (kit 0.5's E16 refused),
  8- and 4-byte read / same-bytes write on RAM with the 64-byte line checked (put back whole if a transfer is wide). B: `{0x0f828000,
  0}` to 0xe3000470. C: the fingerprint, then the target all zero (or this list, or the other kit list left by a put back). D: two
  writes (4,096 + 128), each after the fingerprint's first page is checked again, each read back. E: the whole fingerprint and the
  whole copy again. F: `{0x0f800000, 0}` (the bank `DFE:read` 0x321f44 assumes). G: only then the entry's first word 0x0f8149a0 ->
  0x0f82b000, one 4-byte write, its 64-byte line re-read before and after. Outcomes: DONE; NOTHING TO DO; nothing is written (A or C
  failed: the register is set to 0x0f800000 if B ran); NOT DONE (the copy incomplete or the entry write did not take: entry stock);
  UNDO INCOMPLETE (the window moved during D / E, or the entry's line changed elsewhere: switch off).
- U18: the entry back to 0x0f8149a0 (RAM only, no DFE access at all).
- W18 = the stock list (sha256 fe0ca260...), V18 = stock + dfelist_a9m3_v1's 83 words in 48 records (443a3330...).
- test12 = W18; test13 = D5 + V18; test14 = T5 + V18 + G16; putback-test12 = U18. probe_register now prints the context's list
  (`the DFE's last list fetch`): after test12 in Movie it must be 0x0f82b000.

**Checked offline:** emu_a9m3_copy.py, 48 / 48 (the cases are listed in its source; the pass rule: every write is one the step may make,
and the entry changes only after the final verify), then 0x332b74 itself run over the patched RAM: the four 4K modes get `{0x0f82b000,
132}`, every other mode the same entry as stock. Runner self-test and dry run for W18 / V18 / U18; a9m3_apply.py --selftest for test12,
test13, test14, putback-test12; the closing session's texts (25 cases); every library rebuilt from the published sources, 41 of 41
byte for byte. Libraries: W18 38,936 bytes, V18 38,904, U18 14,312 (one packet each).

**Not known until an A9 III runs it:** whether the DFE accepts a list from 0x0f82b000 (test12); whether the bank register write
lands as {bank, 0} the way the camera's own lists write it (kit 0.6 wrote nothing; the fingerprint catches it if not).

## Kit 0.7 (2026-12-07)

**Kit 0.6's run (2026-12-06 17:27 UTC):** check READY, D5 DONE, **W16 refused in part A, nothing written**: the window register
0xe3000470 read `0x8000100001080000` (6 reads over half a second, all the same); `!! the window register does not hold a bank address`.
The 8-byte RAM self-test passed and the 8-byte PCIe read of the register answered without error or hang. The camera ran test6 (D5):
purple, horizontal breaks; **autofocus works** with 0x5002's phase-detect set-up.

**Why W16 refused (a design error, caught by its guard):** W16 took 0xe3000470 as one 64-bit bank address (< 4 GB, 32 KB aligned).
The start-up link list 0x13a70d0 copies 8 bytes from sources only 4 bytes apart (0xfd408c, 0xfd4090, ...), so it writes the bank to
0xe3000470 and the NEXT table word to 0xe3000474: (0x0f808000, 0x0f810000) ... (0x0f828000, 0x05040302). The run-time lists (the
defect-list builder 0x32489c, the MARIO DC builder 0x324e5a, the image's table 0xe25468) write **8 bytes** too (field 4 = 4 x 2 bytes)
from 64-bit bank words whose high word is 0. So a register that reads back as written would show {bank, 0} or the start-up's
{bank, next word}. Neither **0x01080000** (low) nor **0x80001000** (high) is any value a list in the image writes. Two readings fit:
the register reads back something other than what is written (a status or read-side value), or the DMA's view differs (halves
swapped: 0x80001000 under the driver's mask 0xffff8000 is 0x80000000, the first defect-position bank of 0x32489c, which fits the
sparse bitmap kit 0.5 read through the window; a fit only).

**Kit 0.7: `regs` (helper_a9m3/a9m3regs.c, a9m3regs_v1), READ-ONLY.** Every transfer is direction 0; the buffer is mapped read-only.
`libJit_a9m3_regs.so` a7cc27a36887a6c640b95f60379ea0b57ed883d89db369984eb3ba3f5fabb7d4 (18,648 bytes; `build_a9m3_regs.sh`, the same pinned flags as the other read-only builds):

- R0 guards: the 4K modes' table entry 0xfd3fcc and the start-up bank table 0xfd408c (24 bytes), against the 4.00 image.
- R1 transfer sizes on RAM: the test page 0xfe0000 (kit 0.6 read it) whole, then 8 and 4 bytes from further into the page over the
  buffer's start; the buffer's first 64 bytes say EXACT / WIDE / SHORT / NOTHING MOVED / OTHER BYTES / FAILED.
- R2 the register: 8 bytes at 0xe3000470 six times, 100 ms apart; 4 bytes at 0xe3000470 and 0xe3000474 three times each, only if R1
  found 4-byte transfers exact. The rest of 0xe3000440..0xe300047f is not read. Before each read the buffer is filled with the test
  page, so a read that moves nothing, or more than asked, shows.
- R3 the window's 8 pages (kit 0.5's `probe` / `dfepage` lines), the register read before and after.
- R4 coprocessor RAM pages printed whole: 0x16ae000 (the defect banks' words), 0x182e000 (the accessor's constants), 0x18ff000..
  0x1901fff (the defect and MARIO lists), 0xe25000..0xe26fff (the image's table).
- R5 groups: every entry {source, 0xe3000470, 4} in 0x18ff000..0x1901fff and 0xe25000..0xe26fff with its source in RAM, the 8-byte
  bank word at that source, and the entries after it that copy into the window; each chunk's source bytes are compared with the
  window (only sources the camera's own lists name, below 0x10000000). A group whose chunks are all the same is the bank the window
  shows (`MATCH`).
- R6 the window's hashes again (moved?), the register once more.

`a9m3_run.py regs` reads it: the 8- and 4-byte values, the sizes, the groups, the bank named by the start-up's chunks (probe_facts) and
by the lists, and one verdict: whether the register's low word, its high word (halves swapped), or neither is the bank the window
shows. Run in stills and in Movie standby.

**Checked offline (kit 0.7):** `emu_a9m3_regs.py`, the real library in Unicorn on the image's RAM, 63 / 63: stock (the start-up
register value, 6 + 6 reads, the window = the start-up's last bank, the image table's 54 groups none matching); kit 0.6's value with
the window on the first defect bank (27 synthetic groups in list RAM as 0x32489c builds them, only bank 0x80000000 matching) and on an
image-table bank; 4-byte transfers failing, both sizes moving 64 bytes, 8 bytes moving 4; register reads failing; a register that
changes; a window that moves during the scan; a page transfer failing part way (no read after it); chunk sources past 0x10000000
(printed OUTSIDE, not read); a result already there (nothing read). `a9m3_run.py regs --selftest` passes on the emulated probe and on
the canned text (the published kit has no firmware image).

**Next (after the two results):** W16 v2 in the form the result shows (the bank written as the lists write it, 8 bytes {bank, 0} or
4 bytes, and the guard comparing what the register reads with the form seen here), emulated against the read values first.

## Kit 0.6 (2026-12-06)

**What kit 0.5's run says.** test7 (0x35 = 0x00 with column 7): no picture, about six vertical strips of purple noise: 0x35 is a
read-out format setting; the colour lead is refuted. test8 / test9 came back stock after the power switch. The kernel log shows
`suspend start: liro` at the switch-off, then `WARMBOOT`, `liro resume (WBI)` and the coprocessor's backup image restored
(cp_backup 2,017,986 bytes): the same start as after a battery pull. **Every A9 III power-on restores the system and the camera core
from the warm-boot image**, so no memory-only change survives a switch-off and Init_DFE only ever copies the stock banks: the
image-copy route (E16) is closed. The probe: in standby the window shows none of the five start-up banks (334 non-zero bytes, nearly all
single bits: a sparse bitmap, inferred defect data) and did not move between its two passes. No other movie list reads the full height
(every 113-block list is a stills or sub-sampled one), so re-pointing the mode table cannot help.

**W16 (`a9m3win.c`, label `a9m3win_v1`, design `dfelist_a9m3_v1`'s 83 window words).** Its own source, not `readcheck.c`; header
`a9m3win_expected.h` from `gen_a9m3_win.py`, which walks the start-up link list 0x13a70d0 and asserts that bank 0x0f810000 is one
contiguous 32 KB image copy at 0xfdc0a0 (every chunk at its bank offset). All transfers are `sen_dma_transfer` through one DMM buffer
(the read-only libraries' method); the step's `cp_read` / `cp_write` refuse anything but: coprocessor RAM, the window in 64-byte lines,
the register as one 8-byte transfer holding 0x0f810000 or the value it found, the self-test word and its line, and the 11 exact runs.

| Part | What it does | On failure |
|---|---|---|
| A, read only | table entry 0xfd3fcc = {0x0f8149a0, 132}; the image's 4K list = 4.00 (an E16 still applied refuses); 8-byte self-test on RAM (64-byte read, 8-byte read must match, 8-byte write of the same bytes, line re-read); the register read 6 times 100 ms apart, the same, plausible (non-zero, < 4 GB, 32 KB aligned) | nothing written |
| B | register := 0x0f810000 (8 bytes), read back (skipped if it already holds it) | moved: register left alone, UNDO INCOMPLETE |
| C | the whole window against 0xfdc0a0 outside the runs, in 2 KB pieces; each run stock / new / other | other or a difference: register put back, nothing written; all new: NOTHING TO DO |
| D | per run: register check, state still stock, write the run, register check, read back | a run fails: undo every written run, register back, NOT DONE; register moved: stop, UNDO INCOMPLETE |
| E | register := the value it found, read back | DONE with a line that it is not back |

The 11 runs (window offset, bytes): c9c0 256, cb00 128, cbc0 256, cd00 64, ce00 512, d040 64, d0c0 256, d200 384, d3c0 192, d800 128,
d900 64; 2,304 bytes, 36 lines, each run inside one 4 KB page. Bytes of a line outside the list are the bank's own image bytes. The one
race the checks cannot close (the window moves between a run's state read and its write) can put one run (at most 512 bytes) into
another bank; the read back and the register check catch it at once and the step ends UNDO INCOMPLETE, cleared by any power-on.

**Tests.** test10 = D5 + W16 (test6 with the list). test11 = T5 + W16 + G16 (test9 with the list written through the window), only
after test10 shows no breaks. No put back steps: W16 cannot be undone by a step once the session ends, D6 / T6 alone would leave the
full-height list under a stock sensor set-up, and the power switch restores everything. kit 0.5's launchers are retired (the script
keeps test7 to test9). The list is shared by 0x820 / 0x8c0 / 0x2820 / 0x28c0.

**Checked offline (kit 0.6):** the W16 emulation, 42 / 42 (`emu_a9m3_win.py`: the real library in Unicorn on the image's RAM and the
five banks, the run-time bank = the probe's window bytes): DONE from three register values (0x0f850000, 0x0f828000, already 0x0f810000);
a rerun NOTHING TO DO; the register moving at reads 2 / 4 / 6, right after the switch, after runs 1 / 5 / 11, between a run's check and
its write, before a state read; implausible values; 8-byte transfers that fail, read junk or write 64 bytes (the self-test repairs the
line, or ends UNDO INCOMPLETE if it cannot); a wrong table entry; E16 still in the image; a bank byte that differs (its place named); a
register that does not take the value; a mixed run; one run already new; run writes that fail or are lost at runs 1 / 7 / 11 (NOT DONE,
all put back); a lost undo write (UNDO INCOMPLETE); a register restore that fails. Every write in every case was one the step allows.
A clean run makes 129 transfers, 11 run writes and 2 register writes. 38 / 38 write libraries rebuilt byte for byte from the published
sources.

**Not known until an A9 III runs it:** whether an 8-byte PCIe DMA reaches the register (the self-test shows the transfer size works on
RAM only); whether the DFE re-reads the list from its memory at the next Movie start (the start-up copy is the only writer in the
firmware that was found; the driver's run-time copy lists turn the window to other banks); the colour; AF.

## Kit 0.5 (2026-12-06)

**What 2026-12-06 says.** test6 (D5) holds and records: column 7 runs under a 4K movie mode with 0x5002's own phase-detect set-up, and
the picture is as purple as test3's, so the phase-detect set-up is not the colour. test5 (P5) holds in standby where test1 / test4
restarted: L5's scaled phase-detect layouts were the refusal. Its picture is not taller, real rows end at 90.7 % of the height, then a
band, and REC restarts the camera (no register dump kept). Keep-log K16 turned that restart into a freeze, but the frozen camera never
switched to service mode, so nothing could be read. The test6 clip (XAVC HS 4K, S-Log3) has breaks every 576 stage rows (16 blocks of
36), about 107 sensor rows missing at each, the stock scale inside each slice, and black at code 370 (S-Log3 black 95).

**The cause: the DFE.** Between the sensor and the picture records the camera core has a front end (DFE) with its own per-mode set-up:

- a register list per drive mode id (switch 0x332b74 -> table 0xfd3f4c; 0x820 / 0x8c0 / 0x2820 / 0x28c0 -> {0x0f8149a0, 132 records of
  32 bytes}; image copy 0xfe0a40..). The 4K list: 95 window blocks, 4,032 lines, 3,456 x 6,144 out. Column 7 sends 113 blocks, 4,788
  lines. This explains the breaks (16 of every 19 blocks kept, inferred from the numbers) and test5's band;
- DFECore tables per mode index (A 0xfcdf7c, B 0xfce810, C 0xfcebe0, D 0x11644e8, E 0x1164df6; filled into RAM at start-up by 0x3321d4).
  Table D for 0x820 / 0x8c0 says skip 44, pass 3,396. The resize fit reads its ratio from the DFE-output record, not from the sensor-side
  +6 / +7 where L5 wrote 27/32;
- a colour lead: matrix row 20 is sensor register 0x35 (0x80 in column 7, 0x00 in the full-width movie columns 8 to 11), and exactly one
  DFE list register follows it in 46 of 47 modes: a2.0:ad, 00020800 with 0x80, 00010400 with 0x00. Every column-7 design ran 0x80
  against 00010400. That this pair sets the black level is not proven.

**Where the list lives.** The DFE's memory is seen by the camera core only through a 32 KB window (0xe3008000..0xe3010000) onto one of
five banks, chosen by register 0xe3000470. The start-up link list (0x13a70d0, run once by Init_DFE in the start task) copies all five
banks from the image and leaves the window on 0x0f828000; the 4K list is in bank 0x0f810000, which nothing selects again. At run time
the driver's own copy lists move the window to other banks (defect and DC data), with no lock. So a step cannot write the DFE's copy of
the list safely, and does not. What it can write is the image's copy (ordinary coprocessor RAM). That copy reaches the DFE only if the
camera core's start-up runs again over memory that keeps it; whether the power switch does that on the A9 III is not known. test8 asks
for a power-switch cycle and its closing dump shows whether the changes survived it.

**The steps:**

| Step | Design | What it changes |
|---|---|---|
| H5 / H6 (test7) | `fhpd35_a9m3_v1` | test6 plus matrix row 20, column 7 (0x13ad05f) 0x80 -> 0x00: sensor register 0x35 in the 4K list's form. Stored records = test6's (emulated with and without the cell). 0x5002 runs with 0x00 too while it is applied |
| E16 / E17 (test8, test9) | `dfelist_a9m3_v2` | 83 words of the 4K DFE list in the image's copy (0xfe0a9c..0xfe19d4): the height fields for 113 blocks, 4,104 rows (rules from 0x8c0 against 0x821, 0xae0, 0x7e0 and checked on the stills lists; 100 halves kept, reasons in `dfelist_a9m3_v1_derivation.txt`) and a2.0:ad 00020800. 49 guards (record headers, the table entry). `dfelist_a9m3_v1` lists the same words at the window too; it is kept for the record and is not sent |
| T5 / T6 (test9) | `ogstage_a9m3_v1` | test5's tables (678 phase-detect rows, stock 4K layouts) with L5's picture records moved to stage row 56 (the stream prefix is 26 + stream-0 [11] + 30 - 12, not a constant 32), stage 6042 x 4020; stored ratio 1/1 (records = test3's) |
| G16 / G17 (test9) | `dfecore_a9m3_v1` | table D rows 18 / 19 (26, 18, 12, 3372, 12, 12 -> 26, 30, 12, 3996, 12, 24: skip 56, pass 4,020) in the image and in its three RAM copies (param B + 0x28, and a derived row at 0x26f724c + 18 i), one word masked (its other half is the frame period) |
| probe (read-only) | `a9m3read.c -DPROBE=1` | the check, then the window's 8 pages read twice; the PC names the bank by every chunk the start-up copies (SHA-256 of the image bytes) and says whether the window moved between the passes |

test9 is 23.98p / 24p / 25p only: the second timing pair reads as the DFE-output raster, and 0x820 at 29.97p has 3,640 lines, fewer
than the stage's 4,076.

**Guards and pairs.** Nine sensor steps, 72 ordered pairs: 69 refuse; three complete by design (L5 / L6 on test5's state, H5 / H6 on
test6's, T5 / T6 on test3's: the second step's sites include the first's with the same bytes and the same stored records). Every sensor
library was rebuilt (the new sites are guards of the others); the words, encoder and read-only check / dump libraries are byte for byte
kit 0.4's.

**readcheck.c.** G16 / G17 use the WORDS_MASK form of levels 16 / 17 (a word of which only some bytes are written). The review copy is
kit 0.4's (f84c47ab...) with the two WORDS_MASK blocks added, 29e85b54...; every other library of this kit and of the other kits builds
byte for byte as before from it.

**Checked offline (kit 0.5):** the write emulation 593 / 593 (every sensor pair, NTSC and PAL; E16 never touches the DFE window, whatever
bank it shows; G16 keeps the masked word's other half); the read emulation 78 cases of the three libraries and 11 other kits' checks
(the probe: stock, the 4K list's bank, a window that moves between passes, zeros, a failed transfer; check and dump never read the
window); every runner self-test; 18 closing-session cases (test8 / test9 ask for the power-switch cycle); 37 of 37 write libraries
rebuilt byte for byte from the published review copy.

**Not known until an A9 III runs it:** whether the power switch restarts the camera core over memory that keeps the patch (test8);
whether sensor register 0x35 is the colour (test7); whether the DFE list's kept fields (output-stage hi halves, 80.0 timing words,
shading-like centres) cut or misplace the bottom rows; whether AF works with the tall stage.

## Kit 0.4 (2026-12-06)

**What 2026-12-05 says.** test3 holds: the camera core runs column 7 under a 4K movie mode with L5's six table sites and its stored
records. test4 (all of L5 plus the timing pair) restarts at the same pc 0x51118a. So the refusal is in what L5 adds over test3: the two
picture records, the two phase-detect layouts, or the stored ratio 27/32 (the timing pair is not needed for it). Neither dump held an
`FW:` line (below).

**Column 7 against L5, field by field.** A lint in the design builder lists every field where a design's 4K mode differs from 0x5002's
own row, and traces each into the stored record. Besides the intended ones (the stream-0 horizontal fields, LC [3], the timing pair),
two groups differ in every design up to 0.3:

- the phase-detect set-up: stream-1 [9] / [10] / [13] = 0 / 6 / 678 (L5) against 0x5002's 3 / 4 / 224, stored at +0x84 / +0x86 / +0x8c;
  and the two layouts, whose L5 form differs from 0x5002's own in 80 and 58 u16 fields;
- the crop row (0x1080884): [0] / [2] / [3] = 0 / 0 / 4 against 0x5002's 66 / 14 / 6 (stored at +0x104 / +0x108 / +0x10a), and the
  record's +0x0 (0 against 2), which no table field explains.

**Two new diagnostics:**

| Step | Design | What it changes |
|---|---|---|
| P5 / P6 (test5) | `ogsqspd_a9m3_v1` | all of L5 except the two phase-detect layouts, which stay the 4K's own (8 sites; its stored records are L5's, byte for byte). Holds: L5's layouts were the refusal. Restarts: the picture records or the ratio |
| D5 / D6 (test6) | `fhpd_a9m3_v1` | test3 with 0x5002's phase-detect set-up: stream-1 [9] / [10] / [13] = 3 / 4 / 224 and both layouts copied from 0xe17cb0 / 0xe17f60 byte for byte (8 sites; its stored records are test3's plus +0x84 / +0x86 / +0x8d, 21 bytes). Expected: test3's picture; whether the purple cast and autofocus change |

The crop row is left for a later test, after these two.

**Guards.** test5's sites are a subset of L5's with the same stored records, so the stored-record check alone could not tell them apart
(L6 would have accepted test5's state and P6 L5's, leaving the layouts behind). From kit 0.4 every sensor step also lists the OTHER sensor
steps' table sites it does not write, as guards: each must hold its stock bytes or nothing is written. That needs one block in
`helper/readcheck.c` levels 5 and 6, compiled only when the site header defines `SITE_GUARDS` (no other kit's library changes). The
stored-record offsets are now 31 (+0x84, +0x86, +0x8d added). Of the 42 ordered pairs of the seven sensor steps, 41 refuse; the one
that does not is L5 / L6 on test5's state, by design: L5 completes it to L5's own state, L6 puts all of it back.

**The camera core's text log, traced.** 0xbdf3e2 sends each line twice (channels 1 and 3) to the camera core's log service, which keeps
them as records in subsystem 3's areas 1 and 3 of the 0x405000000 window (/setting/ulogio.bin `SUBS 3`). Their RBUF headers are the 28th
and 30th of the 283 in the 12-05 dumps (0x405150594 and 0x40517263c). Each header's +4 is its data's offset in the window and +8 the data
size (the next header follows at data + size; kit 0.3 copied from the header's end, 0xc bytes early). Area 1 is an 8 KB ring of the latest
lines; area 3 (0xa044 bytes) never wraps and keeps the first lines since power-on. A record is u32 text length, u16 subsystem, u16 area
(bit 15 a flag), u64 time, then the text (no NUL, no padding): read from the code, not yet seen decoded on a camera. Kit 0.3's dump never
copied them: the binary area 0 used the whole 512 KB budget. After test3 both areas held 4 records (0x9e bytes) and no `FW:` among them;
after test4's restart, 1 record (0x27 bytes): the restart starts the log over. No filter is involved (the text log is on in retail; the
byte 0x1bd4bcf is a "log stopped" flag set only on debug-stop paths).

**Kit 0.4's dump** copies both areas whole, first (as cam1 / cam3), then the others from the offset their headers give; the runner
decodes the records and prints them at the top of the report (area 3 first). It also reads three more pages for the text-log state (the
stop flags 0x1bd4bce / 0x1bd4bcf, the pause byte 0x1b2eb24, area 3's budget word 0x1b1d600) and reports them with the debug byte
0x1b03136, which stays 0 (stock: the firmware's forced restarts on) unless the keep-log step below ran. The dump library is 49,712
bytes; the read-only check library is unchanged.

**Keep the log (K16 / K17, `keeplog_a9m3_v1`, optional: `--keep-log`; since kit 0.13 N16 / N17, see Kit 0.13: the camera saves this byte).** A restart wipes the text log, so a test that restarts the
camera leaves no `FW:` line to read. The image has exactly two forced exceptions (`str r0,[r0]`), and both test bit 6 of the debug byte
0x1b03136 (block 0x1b03048 + 0xee) first:
- S-Ele Refresh 0x511104: `ldrb.w r0,[r0,#0xee]` at 0x511134, `lsls r0,r0,#0x19; bmi 0x51118c` at 0x511168. With the bit set, the
  `>= 11 refreshes` test, the line `FW: S-Ele Refresh ng force exception` and the exception at 0x51118a are skipped; the refresh itself
  still runs, as stock does for the first ten.
- WatchDogTimer 0x4f68e4: the same load and test at 0x4f68f2 / 0x4f68f6. With the bit set, it logs `FW: WatchDogTimer TimeOut` and
  calls 0xbd1592 (the binary event logger) instead of the exception at 0x4f6908.

K16 writes that byte 0x00 -> 0x40 (the aligned word 0x1b03134 = 00 00 40 00); K17 writes it back. The block is BSS (above the image's
end, 0x14efc78) and all zero in both 12-05 dumps. Its only other reader is 0x4dabce, which copies the u16 into a message field. The
sweep finds no store to the byte's 64-byte line, which the helper reads, changes and writes back whole. Bit 1 (0x42: skip the refresh
altogether) and DebugSW 0x1b0310a bit 2 (keep the log from stopping after a debug stop) are not used: one byte, and the camera does what
stock does less the restart. The step's guards are the code that tests the bit (four ranges: 0x51112c, 0x511164, 0x511182, 0x4f68ea),
read from the coprocessor's memory and compared with the 4.00 file, and the block's next 16 bytes (zero). None of the other 18 firmware
images on file holds any of the four code ranges. Effects while it is on, read from the code and never seen: a refused mode refreshes
the sensor again and again instead of restarting (a frozen, glitching or black view), a watchdog time-out is logged instead of
restarting, and the camera does not recover by itself. It is cleared by a battery pull or any restart; the power switch may only
suspend the camera and keep it, or save the byte for every later start (Kit 0.13).

**Checked offline for 0.4:** the generator asserts the 31 offsets and that 41 of the 42 ordered pairs refuse (the one that completes
is asserted too); 426 emulated write cases (kit 0.3: 283; 13 of them the keep-log step's), among them every sensor step on every other's state in NTSC and PAL and a
guard case per step (another step's layout, picture record or timing row in place: nothing written); 70 read cases of the check and
dump libraries (test5, test6, an implausible text-area header; the dump's log part byte for byte against the same rules in Python, with
a wrapped ring whose record is split by the wrap and an area whose data offset lies outside the window) and 11 other kits' check
libraries refused; the runner's report and closing-session texts (40 + 15 cases); the 29 write libraries rebuild from the published
`helper/readcheck.c` byte for byte; every launcher's dry run, also as one simulated session, from the published tree; the app's Python
side (63 checks). Nothing of 0.4 has run on a camera.

## Kit 0.3 (2026-12-06)

**What test1's restart is.** pc 0x51118a is the store through address 0 in `S-Ele Refresh` (0x511104), the firmware's own 'S-Ele Refresh ng
force exception'. That function does not wait for rows. When the flag 0x1bd4754 is set it re-initialises the imager and counts; on the
11th refresh in a row it forces the exception. The flag is set only by 0xbc261c, whose ten callers are camera-core set-up / start stages:
CLV_ParamSet, Sync_SetCAM_IIFPre, Sync_SetCLV_IIFPre, CLV_Start, CAM_ParamSetL0, CAM_ParamSetL1, CAM_ParamSetL2, CAM_StartL1, CAM_startL0
and one more (0x539c18). Each first logs `FW: <name> Error 0x%x` through 0xbdf3e2. **So under L5 a camera-core stage refused its
parameters on 11 frames in a row.** Kit 0.1 / 0.2 described this pc as "rows that never came" (inherited from another body's analysis):
wrong for this body, corrected in 0.3.

**Where the `FW:` line goes.** 0xbdf3e2 sends each line as a message to the main processor (0xbdd956, queue 0x8f013a, channels 1 and 3).
There `osal_ulogio.ko` keeps it in the main memory the kernel command line reserves: memrsv=0x01000000@0x405000000, of which
wbimem=0x00780000@0x405000000 (/setting/ulogio.bin: LOGB 0x5000000, 0x778000 bytes). Kit 0.2's dump read three addresses in it inferred
from other bodies (0x40510ffc4, 0x405150054, 0x40517209c) and got zeros (as on the A1 and A1 II). The line that names the stage was not
captured.

**Kit 0.3's dump** maps the whole window 0x405000000..0x405780000 once, read-only, with aligned 8-byte loads only, and:
(a) lists every 4-byte-aligned `RBUF` area header (its address and the 0x24 header bytes);
(b) prints the last 200 printable lines holding `FW:` anywhere in the window, with their physical addresses (needs no layout);
(c) copies each RBUF area's data, at most 512 KB in all (an area that does not fit is cut to the part ending at its write position).
If nothing is found it says so. The runner prints the `FW:` lines first, those naming Error, S_Ele / S-Ele, ParamSet, IIFPre or Start at
the top. The dump library is 48,688 bytes; the read-only check library is unchanged.

**Two new diagnostics** split L5:

| Step | Design | What it changes |
|---|---|---|
| F5 / F6 (test3) | `fhtab_a9m3_v1` | L5's tables and stored records: the column map 9 -> 7, the read-out rows, the stream-0 vertical fields, stream-1 678 phase-detect rows, LC, the geometry band row (6 sites, 276 bytes), and the stored records' window fields (18 bytes; the sampling ratio stays 1/1). The picture records and the phase-detect layouts stay STOCK. Expected: a 16:9 picture moved up about 9 %, as test0. A restart: the tables are what a camera-core stage refuses |
| Q5 / Q6 (test4) | `ogsqt_a9m3_v1` | all of L5 plus the timing rows' second pair in 0x5002's form: the rows of 0x820 / 0x8c0 in the 60 Hz (0x10816d0) and 50 Hz (0x1081c88) timing tables, 330 x V2 -> 660 x V2 / 2 (frame period, HMAX and VMAX unchanged). The stored records' +0x34 / +0x38 follow (12 sites, 7,748 bytes; 24 record bytes) |

The stored records' offsets every sensor step lists are now 28: every byte any of the five sensor designs (L5, R5, B5, F5, Q5) changes
(now including +0x34, +0x35, +0x38, +0x39) and the 4 variant guards. All 20 ordered pairs of the five refuse each other. Every sensor
library was rebuilt; the encoder, output-size and screen libraries are byte for byte kit 0.2's.

**Checked offline for 0.3:** the generator asserts the 28 offsets and that all 20 ordered pairs of the five sensor steps refuse each
other; 283 emulated write cases (kit 0.2: 193), among them every sensor step, apply and put back, on each of the other four's states in
NTSC and PAL (80 cases, nothing written); 64 read cases of the check and dump libraries (test3 / test4 states; the dump's log part checked
byte for byte against the same rules in Python, with RBUF areas, an area cut by the 512 KB budget, FW: lines outside any area, an empty
window, 250 lines of which the last 200 are kept) and 11 other kits' check libraries refused; the runner's report and closing-session
texts (30 + 9 cases); the 23 write libraries rebuild from the published `helper/readcheck.c` byte for byte; every launcher's dry run and
self-test from the published tree on Windows, the window, macOS's takeover tests and Linux (38 launcher runs); the app's Python side (44
checks) and the app on an Android emulator (no camera).


## The camera's software, in one paragraph

The A9 III (ILCE-9M3, firmware 4.00) has the A7 IV's picture pipeline (the A7 IV's split planner and packers rebuild every A9 III
picture-record pair byte for byte), the A7 IV's encoder tables (av-cam's unit table, 689 descriptors and both profile tables, moved as
one block by +0xed50), the A6700's compile of the MP4 writer (libmpr: the header heights are `mov w5` sites), the A7C II's display (VDF)
code with the A1 II's frame checks, and the A7 IV's / A1 II's USB service route. The sensor is 6000 x 4000 with a global shutter. The
full-frame 4K modes 0x820 (29.97p, 25p on PAL) and 0x8c0 (23.98p) read it at full width, unbinned, in sensor mode 1, with a 16:9 window
of 6018 x 3372 (register-matrix column 9). The stock mode 0x5002 reads 6000 x 3996 in the same sensor mode (column 7). Columns 7 and 9
differ in the window rows and a few rows that follow the height.

## Steps

| Step | Design | What it changes |
|---|---|---|
| L5 / L6 | `ogsq_a9m3_v1` | the register-matrix column map: 0x820 / 0x8c0 column 9 -> 7 (0x5002's full-height set-up; the matrices themselves are not changed, and 0x2820 / 0x28c0 keep column 9); the read-out rows = 0x5002's; the stream-0 window's vertical fields = 0x5002's (3372 -> 3996 rows); phase detect 570 -> 678 rows; LC; the geometry band row 334 -> 16; the two phase-detect layouts at 114 / 112 blocks; the two picture records (first stage 6042 x 4020, squeezed by the first scaler into the stock 4384 x 2466 front end); the two stored drive-parameter records with the vertical sampling ratio 27/32, in the NTSC or the PAL variant the camera holds (10 sites, 7,652 bytes) |
| R5 / R6 | `ogh2560_a9m3_v1` | the same; the first scaler makes a 4384 x 2560 picture (only the two picture records differ). L5 and R5 are WITHDRAWN (kit 0.14) |
| B5 / B6 | `fhband_a9m3_v1` | diagnostic (test0): only the column map and the read-out rows (2 sites, 72 bytes); seven stored-record bytes |
| F5 / F6 | `fhtab_a9m3_v1` | diagnostic (test3, kit 0.3): L5's six table sites and its stored records, stock picture records and layouts |
| Q5 / Q6 | `ogsqt_a9m3_v1` | diagnostic (test4, kit 0.3): L5 plus the timing rows' second pair in 0x5002's form (12 sites) |
| P5 / P6 | `ogsqspd_a9m3_v1` | diagnostic (test5, kit 0.4): L5 with the 4K's own (stock) phase-detect layouts (8 sites) |
| D5 / D6 | `fhpd_a9m3_v1` | diagnostic (test6, kit 0.4): test3 with 0x5002's phase-detect rows and both layouts (8 sites) |
| L16 / L17 | `outsz2560_a9m3_v1` | one word of the movie size table (0x1b02e6c): 3840x2160 -> 3840x2560 |
| N16 / N17 | `keeplog_a9m3_v2` | optional, for the tests (`--keep-log`, kit 0.13): the same effect as K16 with two branches of the camera core's code, no saved byte |
| K16 / K17 | `keeplog_a9m3_v1` | K16 withdrawn in kit 0.13, K17 kept for a camera that saved the byte; the option of kits 0.4 to 0.12: debug byte 0x1b03136 0x00 -> 0x40, the camera core's two forced exceptions skipped so that a refused mode does not restart the camera and its text log survives for the dump (battery out afterwards) |
| L19, N19 | `ogfile2560_hs_s_a9m3_v2` / `_v1` | 101 av-cam sites + 4 libmpr rows (XAVC HS 4K and XAVC S 4K encode at 2560 rows, 23.98p and 25p), v2 also the two MP4 header heights |
| M19 / M20 | `ogfile2560_hs_s_a9m3_v3` | v2 plus 29.97p (149 av-cam sites); `--rate30`, WITHDRAWN (kit 0.14). M20 is the put back of v1, v2 and v3 (their sites are v3's, with the same bytes) |
| I19 | `ogfilesi2560_a9m3_v1` | XAVC S-I 4K: 16 av-cam sites + 1 libmpr row |
| J19 / J20 | `ogfilesi2560_a9m3_v2` | the same plus 29.97p (24 sites); `--rate30`, WITHDRAWN (kit 0.14). J20 is the put back of either |
| Y5 / Y6 | `fhaf_a9m3_v1` | the sensor step of test19, test21, 4k and 5.7k (kit 0.12): test3 with the stream-1 autofocus rows of 114 blocks (3 / 6 / 678) |
| A16 | `startset4k_a9m3_v1` | test17 (kit 0.12): Movie's two start sets longer, with the stock 4K values. No put back step: switch the camera off |
| Z16 | `startsetfull_a9m3_v1` | test18, on D5: the start sets with the 97 full-height values, and 20 fields in each picture record |
| O16 | `startsetaf_a9m3_v1` | test19, on Y5: as Z16, and 29 fields in each autofocus layout |
| T16 / Y16 | `startsettall_a9m3_v1` / `startsettallaf_a9m3_v1` | test20 on D5 / test21 and 4k on Y5 (kit 0.14): Z16's / O16's words, and the picture stage at the whole 3:2 picture, squeezed into 4384 x 2466 |
| F16 / J16 | `startset57_a9m3_v1` / `startset57af_a9m3_v1` | 5.7k on D5 / on Y5 (kit 0.14): the same with a 5824 x 3840 first scaler |
| P16 | `og57cp_a9m3_v1` | 5.7k, after F16 / J16: two memory limits, one instruction of the split rule, the output size 5760 x 3840 (5 words) |
| K19 / K20 | `ogfile57r300m1_a9m3_v4` | 5.7k: the encoder side at 5760 x 3840 and 300 Mbps, 23.98p and 25p (296 av-cam and 14 libmpr sites) |
| S16 / S17 | `lcdfill_a9m3_v1` | the 3:2 rear panel: fit word of a 16:9 picture 3 -> 0 (fill) and the three focus-frame rectangles (7 words; the A7 IV's `lcdfill_v2`). Sent only to rear panel type 3 |

No raw-write-buffer step (the stock unit, 24,676,096 bytes, holds 4,058 rows of the 6,080-byte line; the open-gate stage needs 4,020), no
resize-override step (this body has none), no bottom-band test (there is no stage-from-the-bottom design for this body; test5 here is
the kit 0.4 diagnostic), no C-key
preview routine, no De-Squeeze menu (appFw 4.00 has none, and its tail cave is 640 bytes), no playback step (the playback path is the A7
IV's, which plays 3840x2560 clips).

The stored records' timing variant: the write code accepts a camera only if exactly one variant (NTSC or PAL table) fits both records. On
the A9 III no record byte any sensor design changes differs between the variants, so every sensor step also lists four bytes that do
(+0xd0, +0xd1, +0x13c, +0x13d: the low half of the frame-period word in both halves of the record) and writes them back unchanged. And the
band diagnostic's seven bytes are a subset of the full design's twenty, so every sensor step lists the same offsets (kit 0.2: 24, the 20
any sensor design changes and the 4 guards; kit 0.3: 28, with test4's timing pair; kit 0.4: 31, with test6's phase-detect bytes): each
checks the bytes it does not change, which, with the guards of kit 0.4, makes each sensor step refuse every other's state (but L5 /
L6 on test5's, see "Kit 0.4").

## Checked offline (kit 0.2; kit 0.3's and 0.4's checks are in their sections above)

- Sensor: the A7 IV's split planner rebuilds every A9 III picture-record pair byte for byte; the A9 III row model (four stock pairs, 143
  rules per half) agrees with the A7 IV's rule in every field the A7 IV's model moves, and all four cross-rebuilds are exact; the stored
  records come from the A9 III's own calculator run in emulation, stock and with the design's cells, NTSC and PAL.
- Encoder: every site ported 1:1 from the A7 IV / A7R V designs; 31 emulation checks (21 more for 29.97p); the MP4 writer gives 3840x2560
  for all accepted 3840x2160 requests.
- Resize set-up emulated (11 checks): first scaler 4384x2466 (the records'), output 3840x2560 with the size word.
- Screen: 36 emulated cases of the A9 III's own display code.
- Helper libraries: 193 emulated write cases (apply, repeat, put back, wrong guard, lost write, each sensor step against every other's
  state in NTSC and PAL, other cameras' kits refused, the A7R V kit's among them), 50 read cases (9 other bodies refused), 11 other kits'
  check libraries refused; runner self-tests and every launcher's dry run from the published tree.
- The published `helper/readcheck.c` is the source of all 19 write libraries: they rebuild from it byte for byte.

## Not known until an A9 III runs it

(Written for kits 0.2 to 0.4. Kit 0.12's study answers items 1, 2 and 4 offline, and its run on 2026-12-24 item 1 on a camera: see those
sections. Item 7 is answered: the dumps read 3 and 2. Item 5 belongs to the withdrawn design. Item 8 was answered by kit 0.5: every power-on, the
power switch too, restores the camera core's stock state; the main processor's side, which only 4k and 5.7k change, needs a battery pull to be sure.)

1. **Answered in part (2026-12-04):** the camera core runs column 7 under a 4K movie mode with the stock tables (test0 survived Movie).
   Whether the picture moved up was not reported. With L5 a camera-core stage refused its parameters (pc 0x51118a, see "Kit 0.3").
   2026-12-05: test3 (the tables) held, purple; test4 (all of L5) restarted. Which of the picture records, the layouts and the ratio it
   refuses is what test5 answers; whether 0x5002's own phase-detect set-up changes the colour or autofocus, test6; the stage, the
   text log kit 0.4's dump reads (after a restart only what follows it).
2. The second timing pair: 0x5002 has 660 x 1820, the 4K modes 330 x 3640 (the same product). It sits in the per-mode timing rows
   (fields [3] / [4], stored record +0x34 / +0x38), not in the register matrix. test4 tried 0x5002's form with all of L5: it restarted,
   as L5 alone did, so the pair is not what makes L5 work or fail.
3. Whether matrix row 20 (0 in the 6018-wide columns, 128 in column 7) blanks the outer columns (then a few dark columns at the edges).
4. Autofocus at full height: the phase-detect layout fields that follow no block rule were kept at their 4K values (test6 tries 0x5002's
   own layouts instead). Why test3 was purple. The crop row (0x1080884) and stored-record +0x0, which differ from 0x5002's. Heat.
5. The output height of the squeeze design: the resize set-up takes its output limit only when the 4K movie request's word +0x20 is not 0;
   if a camera takes that path, the file is 3840 x 2466 (the dump's resize view says OUTPUT LIMITED): the real-rows design is the answer.
6. The raw write buffer's margin is 38 rows.
7. The panel type bytes (rear 0x1be9a94, viewfinder 0x1be9bc4; expected 3 = 3:2 and 2 = 4:3). Both read-only programs print them.
8. Whether the power switch alone clears the patch (expected, as on the other bodies); whether a restart restores the stock state as on
   the A1 (expected: the command line has the same warm-boot settings).
9. The form of this body's kernel log and coprocessor log after a restart (the restart check knows the A1's form). Answered for the
   camera core's text log (2026-12-05): a restart starts it over. The record layout kit 0.4's runner decodes has not been seen yet.
10. In-camera playback of 3840x2560 clips; 29.97p; what drive modes 0x2820 / 0x28c0 (their picture records hold a 4672 x 2628 frame) are
    used for; that the open-gate live view is a 16:9 frame holding the whole 3:2 area, as on the A7 IV.

Pinned library hashes are in `windows/tools/camera_tests/CT6_memory_read_check/a9m3_run.py`.

## The crash record in a dump (kit 0.15, 2026-12-24)

A check and a dump end with WHAT THIS SAYS (`what_it_says.py`, the same file in every kit; this body's facts are `SAYS` in
`a9m3_run.py`): the steps in place, everything at stock after a run that ended in DONE, or a mixed state (the camera core at stock, the
encoder side not). A dump also reads the crash record. Texts and report only: no step, library, design or address of the kit changed.
Checked on the emulated results of the kit's own check and dump libraries (53 states of a model camera), on made-up logs, and on the 13
saved dumps of testers' A9 IIIs (29 November to 24 December 2026; private, not in the repo): 5 with this kit's values in place, 8 at
stock, 2 of those with a crash record. The new report has not run on a camera.

- **The log.** The camera core keeps its log at `0xe0000` (128 KB, `GOLK` header; the `cp_kprint_*.bin` files of a dump). It survives a
  restart, and a crash writes a record into it first: registers, stack, task, cause. Taking the battery out clears it. The power switch
  clears it as well on this body: in testers' dumps the main processor's own log goes on over a switch-off, while this one starts
  afresh.
- **The camera's own stop.** Task `CAM_VD_SEQUENCE`, data abort, pc `0x51118a`, lr `0x51117d`. The function is at `0x511104`
  (`cpapp-b.bin`, load base `0x108000`). It counts frames that did not finish, and at 11 it writes to address 0 on purpose, right after
  the call that writes "FW: S-Ele Refresh ng force exception". Two crash records in testers' dumps hold these addresses. jeromykovatana
  worked out the same stop on the ZV-E10 II (zve10ii-open-gate-test issues 3, 4 and 6); donisioloswijk122-oss (issue 3 there) and
  preston-inter (issue 9 there) confirmed it from their own cameras' dumps.
- **The time in the text.** On the way from the function that runs at every frame, `r9` is the last frame's time stamp (2 MHz from the
  camera core's start; 32 bits, so it wraps after 35.8 minutes) and `fp` the number of frames counted since that start. The report
  gives a time only if the stack holds that way's return address (`0x511447` at sp + `0x14`) and the rate comes out between 20 and 130
  frames a second.
- **What the block looks at.** The sensor side (the picture records, the autofocus layouts, the geometry, window and read-out rows, the
  column map), the output size, the encoder side and the screen words, each with the values of the first 3840 x 2560 design (L5, L16,
  L19, S16). The start-set steps and the 5760 x 3840 file hold other values in some of these places: the block then names the state if
  it can (from the output size word, or from the newest saved run) and does not call it a fault. test17's start sets, keep-log and the
  XAVC S-I step change places that neither library reads: the block says so, and a saved run of only those does not count as the newest
  apply. After a step on the start sets the closing session's **PROOF** line stays the proof that they went out.
- **Two logs.** The report's first lines still count restarts in the main processor's log, which the power switch does not clear. When
  this kit's values are in place, they now say that the restart came before the steps: a restart would have undone them. Otherwise they
  say that it can have been in an earlier run. The closing session says "after the steps" only when the steps are gone and the camera
  core's own log has a crash record before each of its starts. The power switch clears that log, so an old restart is not taken for a
  new one.
- **A fault repaired: the closing session of a test.** The closing read-only session that some tests run by themselves (`--movie-check`)
  stopped with `TypeError: not enough arguments for format string` as soon as the camera's log held an `FW:` line: the facts come back
  from the saved session, where the pairs have become lists. The dump was saved before that point; only the report was cut short.
  `fw_report_lines` in `a9m3_run.py` now takes both, and a self-test line covers it.
- **A second fault repaired: the closing session could start too early** (25 December). When a service session ends, the camera leaves USB
  by itself and comes back as a drive. The kernel logs in testers' dumps show how long that takes: 0.8 to 3.1 seconds on this body (14
  session ends), up to 3.0 on the A1 and A1 II (52). Kits up to 0.14 took any moment without the camera for the unplug, so the closing
  session could read the camera while it was still in Still. That happened on an A1 II (a1ii-open-gate-test issue 2); in the saved A9 III
  runs the closing sessions began 35 seconds or more after the write. `wait_for_replug` in `a9m3_apply.py` now wants a cable that was out
  for 8 seconds in a row (`GONE`), as in the A1 and A1 II kits. The start-set runs still read the state probe and the dump in one
  connection, after that wait. Every self-test and dry run with a closing session plays the wait against a made-up USB bus
  (`replug_selftest`): a gap of 3 seconds does not count, a longer one does. Not run on a camera.
