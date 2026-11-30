# A9 III 4.00 open gate: port notes

Status 2026-11-30 (kit 0.2): built from the firmware 4.00 files and emulated. A first tester ran kit 0.1's read-only check only: NOT READY because identity page 0x13ac000 holds run-time variables (kit 0.2 uses 0x13ad000). **No write step has run on a camera.**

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
band diagnostic's seven bytes are a subset of the full design's twenty, so every sensor step lists the same 24 offsets (the 20 any sensor
design changes and the 4 guards): each checks the bytes it does not change, which makes each sensor step refuse every other's state.

## Checked offline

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

1. **Whether the camera core runs column 7 (0x5002's full-height set-up) under a movie drive mode.** test0 answers it: the stock picture
   should move up by about 9 %. On the A1 and A1 II (another sensor) a full-height change left the image stage waiting for rows that never
   came, and the camera core forced a restart ('S-Ele Refresh ng', here at pc 0x51118a).
2. The second timing pair: 0x5002 has 660 x 1820, the 4K modes 330 x 3640 (the same product). The kit keeps the 4K modes'; if test0
   fails, a variant with 0x5002's pair is next.
3. Whether matrix row 20 (0 in the 6018-wide columns, 128 in column 7) blanks the outer columns (then a few dark columns at the edges).
4. Autofocus at full height: the phase-detect layout fields that follow no block rule were kept at their 4K values. Heat.
5. The output height of the squeeze design: the resize set-up takes its output limit only when the 4K movie request's word +0x20 is not 0;
   if a camera takes that path, the file is 3840 x 2466 (the dump's resize view says OUTPUT LIMITED): the real-rows design is the answer.
6. The raw write buffer's margin is 38 rows.
7. The panel type bytes (rear 0x1be9a94, viewfinder 0x1be9bc4; expected 3 = 3:2 and 2 = 4:3). Both read-only programs print them.
8. Whether the power switch alone clears the patch (expected, as on the other bodies); whether a restart restores the stock state as on
   the A1 (expected: the command line has the same warm-boot settings).
9. The form of this body's kernel log and coprocessor log after a restart (the restart check knows the A1's form); the camera core's log
   areas (their addresses are inferred; on the A1 the same inference read zeros). Best effort.
10. In-camera playback of 3840x2560 clips; 29.97p; what drive modes 0x2820 / 0x28c0 (their picture records hold a 4672 x 2628 frame) are
    used for; that the open-gate live view is a 16:9 frame holding the whole 3:2 area, as on the A7 IV.

Pinned library hashes are in `windows/tools/camera_tests/CT6_memory_read_check/a9m3_run.py`.
