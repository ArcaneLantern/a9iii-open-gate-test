# A9 III 4.00 open gate: port notes

Status 2026-12-06 (kit 0.3): built from the firmware 4.00 files and emulated. Kit 0.1's read-only check said NOT READY on a first tester's camera (identity page 0x13ac000 holds run-time variables; kit 0.2 uses 0x13ad000). With kit 0.2 (2026-12-04) one tester ran test0 and test1: **test0 survived Movie and a recording (magenta cast); test1 (L5) restarted the camera on Movie.** No other write step has run on a camera.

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
| R5 / R6 | `ogh2560_a9m3_v1` | the same; the first scaler makes a 4384 x 2560 picture (only the two picture records differ) |
| B5 / B6 | `fhband_a9m3_v1` | diagnostic (test0): only the column map and the read-out rows (2 sites, 72 bytes); seven stored-record bytes |
| F5 / F6 | `fhtab_a9m3_v1` | diagnostic (test3, kit 0.3): L5's six table sites and its stored records, stock picture records and layouts |
| Q5 / Q6 | `ogsqt_a9m3_v1` | diagnostic (test4, kit 0.3): L5 plus the timing rows' second pair in 0x5002's form (12 sites) |
| L16 / L17 | `outsz2560_a9m3_v1` | one word of the movie size table (0x1b02e6c): 3840x2160 -> 3840x2560 |
| L19, N19 | `ogfile2560_hs_s_a9m3_v2` / `_v1` | 101 av-cam sites + 4 libmpr rows (XAVC HS 4K and XAVC S 4K encode at 2560 rows, 23.98p and 25p), v2 also the two MP4 header heights |
| M19 / M20 | `ogfile2560_hs_s_a9m3_v3` | v2 plus 29.97p (149 av-cam sites); `--rate30`. M20 is the put back of v1, v2 and v3 (their sites are v3's, with the same bytes) |
| I19 | `ogfilesi2560_a9m3_v1` | XAVC S-I 4K: 16 av-cam sites + 1 libmpr row |
| J19 / J20 | `ogfilesi2560_a9m3_v2` | the same plus 29.97p (24 sites); `--rate30`. J20 is the put back of either |
| S16 / S17 | `lcdfill_a9m3_v1` | the 3:2 rear panel: fit word of a 16:9 picture 3 -> 0 (fill) and the three focus-frame rectangles (7 words; the A7 IV's `lcdfill_v2`). Sent only to rear panel type 3 |

No raw-write-buffer step (the stock unit, 24,676,096 bytes, holds 4,058 rows of the 6,080-byte line; the open-gate stage needs 4,020), no
resize-override step (this body has none), no bottom-band test (test5: there is no stage-from-the-bottom design for this body), no C-key
preview routine, no De-Squeeze menu (appFw 4.00 has none, and its tail cave is 640 bytes), no playback step (the playback path is the A7
IV's, which plays 3840x2560 clips).

The stored records' timing variant: the write code accepts a camera only if exactly one variant (NTSC or PAL table) fits both records. On
the A9 III no record byte any sensor design changes differs between the variants, so every sensor step also lists four bytes that do
(+0xd0, +0xd1, +0x13c, +0x13d: the low half of the frame-period word in both halves of the record) and writes them back unchanged. And the
band diagnostic's seven bytes are a subset of the full design's twenty, so every sensor step lists the same offsets (kit 0.2: 24, the 20
any sensor design changes and the 4 guards; kit 0.3: 28, with test4's timing pair): each checks the bytes it does not change, which makes
each sensor step refuse every other's state.

## Checked offline (kit 0.2; kit 0.3's checks are in its section above)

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

1. **Answered in part (2026-12-04):** the camera core runs column 7 under a 4K movie mode with the stock tables (test0 survived Movie).
   Whether the picture moved up was not reported. With L5 a camera-core stage refused its parameters (pc 0x51118a, see "Kit 0.3"): which
   stage, and which of L5's parts it refuses, is what test3, test4 and the new dump answer.
2. The second timing pair: 0x5002 has 660 x 1820, the 4K modes 330 x 3640 (the same product). It sits in the per-mode timing rows
   (fields [3] / [4], stored record +0x34 / +0x38), not in the register matrix. test4 tries 0x5002's form.
3. Whether matrix row 20 (0 in the 6018-wide columns, 128 in column 7) blanks the outer columns (then a few dark columns at the edges).
4. Autofocus at full height: the phase-detect layout fields that follow no block rule were kept at their 4K values. Heat.
5. The output height of the squeeze design: the resize set-up takes its output limit only when the 4K movie request's word +0x20 is not 0;
   if a camera takes that path, the file is 3840 x 2466 (the dump's resize view says OUTPUT LIMITED): the real-rows design is the answer.
6. The raw write buffer's margin is 38 rows.
7. The panel type bytes (rear 0x1be9a94, viewfinder 0x1be9bc4; expected 3 = 3:2 and 2 = 4:3). Both read-only programs print them.
8. Whether the power switch alone clears the patch (expected, as on the other bodies); whether a restart restores the stock state as on
   the A1 (expected: the command line has the same warm-boot settings).
9. The form of this body's kernel log and coprocessor log after a restart (the restart check knows the A1's form); whether the camera
   core's log memory keeps its `FW:` lines across the restart (kit 0.3's dump searches all of it and says so if it finds nothing).
10. In-camera playback of 3840x2560 clips; 29.97p; what drive modes 0x2820 / 0x28c0 (their picture records hold a 4672 x 2628 frame) are
    used for; that the open-gate live view is a 16:9 frame holding the whole 3:2 area, as on the A7 IV.

Pinned library hashes are in `windows/tools/camera_tests/CT6_memory_read_check/a9m3_run.py`.
