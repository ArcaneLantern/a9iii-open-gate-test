# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
"""Write the headers the A7 IV helper (helper/readcheck.c) needs to carry the A9 III 4.00 designs (A9 III port, 2026-11-30).

  work\\venv\\Scripts\\python.exe -I -B gen_a9m3_write.py

Made from helper_a7r5/gen_a7r5_write.py (the A7R V kit's: the sensor design writes two stored drive-parameter records in two timing
variants, readcheck.c's MULTI_REC switch; the XAVC S-I step, levels 19/20 again). The A9 III's designs (modding/A9M3_PORT.md section 7 and
its part notes):
  expected_sites_ogsq_a9m3_v1.h              levels 5/6 (L5/L6): 10 table/record sites and the two stored records (0x820, 0x8c0)
  expected_sites_ogh2560_a9m3_v1.h           levels 5/6 (R5/R6): the real-rows alternative, the same sites with other picture-record bytes
  expected_sites_fhband_a9m3_v1.h            levels 5/6 (B5/B6, test0): the column map (9 -> 7) and the read-out rows only, 2 stored records
  expected_sites_fhtab_a9m3_v1.h             levels 5/6 (F5/F6, test3, kit 0.3): L5's tables and stored records (column map, read-out, stream-0
                                             vertical, stream-1 678 phase-detect rows, LC, geometry band; 6 sites) with STOCK picture records and
                                             phase-detect layouts, and the stored records' sampling ratio kept at 1/1
  expected_sites_ogsqt_a9m3_v1.h             levels 5/6 (Q5/Q6, test4, kit 0.3): all of L5 plus the timing rows' second pair in 0x5002's form
                                             (the 60 Hz and 50 Hz timing tables, 12 sites; stored record +0x34 / +0x38 change too)
  expected_sites_ogsqspd_a9m3_v1.h           levels 5/6 (P5/P6, test5, kit 0.4): all of L5 but the two phase-detect layouts, which stay stock
                                             (8 sites; the stored records are L5's)
  expected_sites_fhpd_a9m3_v1.h              levels 5/6 (D5/D6, test6, kit 0.4): test3 with 0x5002's phase-detect set-up (stream-1 [9] / [10] /
                                             [13] = 3 / 4 / 224 and both layouts byte for byte; 8 sites; stored +0x84 / +0x86 / +0x8d change too)
  expected_words_outsz2560_a9m3_v1.h         levels 16/17 (L16/L17): the output-size word and its guards
  expected_words_lcdfill_a9m3_v1.h           levels 16/17 (S16/S17): the 3:2 rear screen filled (fit word) and the three frame rectangles
  expected_words_keeplog_a9m3_v1.h           levels 16/17 (K16/K17, kit 0.4 keep-log option): debug byte 0x1b03136 0x00 -> 0x40, which skips
                                             the camera core's two forced exceptions (build/build_keeplog_a9m3.py); its guards are the code
                                             that tests the bit and the debug block's next 16 bytes. Kit 0.13: only its put back (K17) is
                                             sent, for a camera that kept the byte: the camera saves it (item 0x30072)
  expected_words_keeplog_a9m3_v2.h           levels 16/17 (N16/N17, kit 0.13 keep-log option): the same effect without the saved byte: the two
                                             branches that test it are always taken (build/build_saved_area_free.py)
  expected_sites_fhpd35_a9m3_v1.h            levels 5/6 (H5/H6, test7, kit 0.5): test6 plus register-matrix row 20, column 7 (sensor register
                                             0x35) 0x80 -> 0x00: the 4K DFE list's form (work/a9m3_trace/COLOUR_TRACE.md)
  expected_sites_ogstage_a9m3_v1.h           levels 5/6 (T5/T6, test9, kit 0.5): the tall stage: a design's sensor tables with picture records
                                             for a 4,020-row stage from DFE-output row 56 (work/a9m3_trace/TEST5_TRACE.md section 6)
  expected_words_dfelist_a9m3_v2.h           levels 16/17 (E16/E17, test8 and test9, kit 0.5): the 4K DFE register list at full-height values in
                                             the IMAGE's copy only (build/build_dfelist_img_a9m3.py): the DFE's own memory is behind a window the
                                             camera core never turns to that list after start-up (work/a9m3_trace/DFE_WINDOW.md); the copy acts
                                             only if the start-up copy runs again (a power-switch cycle)
  expected_words_dfecore_a9m3_v1.h           levels 16/17 (G16/G17, test9, kit 0.5): DFECore table D rows 18 / 19 (the DFE-output frame: skip 56,
                                             pass 4,020) in the image and in their RAM copies (build/build_dfecore_a9m3.py)
  expected_words_recset4k_a9m3_v1.h          level 16 (C16, test15, kit 0.11): the Movie closing record set (mode code 0x6f, set [1]) grown
                                             from 19 to 44 records: 25 extra records before the 19 stock ones, in the dead start-up image
                                             copy of DFE list 0x0f8266e0, switched on by struct 0xfcc0c0 word 1 (the LAST site); the extra
                                             records carry the 4K list's own values: the control (build/build_recset_a9m3.py,
                                             work/a9m3_recset/RECSET_DESIGN.md). WORDS_UNDO_REVERSE: an undo takes the switch back first.
                                             No level 17: a level-17 run would clear the buffer before the switch; put back = switch off
  expected_words_recsettall_a9m3_v1.h        level 16 (X16, test16 with D5, kit 0.11): the same with dfelist_a9m3_v1's 83 full-height values
                                             (both withdrawn in kit 0.12: set [1] is the RELEASE at the end of Movie, so its values never reach
                                             a frame; work/a9m3_startset/START_SETS.md section 2)
  expected_sites_fhaf_a9m3_v1.h              levels 5/6 (Y5/Y6, test19, kit 0.12): test3's six tables with stream-1 [9] / [10] / [13] = 3 / 6 / 678,
                                             the autofocus rows 14 of the firmware's own full-height modes use
  expected_words_startset4k_a9m3_v1.h        level 16 (A16, test17, kit 0.12): Movie's two START record sets ([2] and [3], sent with every frame)
                                             grown by 11 + 16 records with the 4K list's own values: the control. The two switch words (struct
                                             0xfcc0c0 words 3 and 2) are the LAST two sites (build/build_startset_a9m3.py)
  expected_words_startsetfull_a9m3_v1.h      level 16 (Z16, test18 after D5, kit 0.12): the front end's values for 114 blocks in the two start sets, and
                                             the two picture records counting in rows of 114 blocks
  expected_words_startsetaf_a9m3_v1.h        level 16 (O16, test19 after Y5, kit 0.12): the same and the two 114-row autofocus layouts
                                             Each of the three refuses unless the Movie object says that Movie last ran full-frame 4K 23.98p
                                             (0x8c0) and is not running; Z16 / O16 also check their sensor step's bytes in place
  expected_words_startsettall_a9m3_v1.h      level 16 (T16, tests 20 and 22 after D5, kit 0.14): startsetfull's start sets with picture records for the WHOLE
                                             picture (a stage of 3,996 rows), DFECore table D's rows, the fit's ratio and window and the
                                             DFE-output frame (work/a9m3_tallstage/TALL_STAGE.md). Ten sites are RAM copies that the camera core
                                             fills at start-up (their "old" bytes and the guards marked "start-up code" come from its own copy code)
  expected_words_startsettallaf_a9m3_v1.h    level 16 (Y16, tests 21 and 23 after Y5, kit 0.14): the same and the two 114-row autofocus layouts for that window
  expected_words_startset57_a9m3_v1.h        level 16 (F16, open_gate_5.7k with --manual-focus after D5, kit 0.14): the same with a first scaler that makes 5824x3840
  expected_words_startset57af_a9m3_v1.h      level 16 (J16, open_gate_5.7k after Y5, kit 0.14): the same and the two autofocus layouts
  expected_words_og57cp_a9m3_v1.h            level 16 (P16, tests 24 and 25, kit 0.14): two memory limits, the split rule's instruction (four units), the
                                             planes' memory id 0x43f and, last, the output size 5760x3840 (build/build_og57cp_a9m3.py)
  expected_mp_ogfile2560_hs_s_a9m3_v2.h      levels 19/20 (L19): encoder side with the two MP4 header heights (`mov w5` on this body)
  expected_mp_ogfile2560_hs_s_a9m3_v1.h      levels 19/20 (N19): the same without the heights (--no-meta)
  expected_mp_ogfile2560_hs_s_a9m3_v3.h      levels 19/20 (M19/M20): v2 plus 29.97p (--rate30). v1's sites are v2's, v2's are v3's, with the same
                                             bytes (asserted here), so M20 puts back any of the three
  expected_mp_ogfilesi2560_a9m3_v1.h         levels 19/20 (I19): XAVC S-I 4K at 3840x2560
  expected_mp_ogfilesi2560_a9m3_v2.h         levels 19/20 (J19/J20): the same plus 29.97p (--rate30); v1's sites are v2's (asserted), so J20 puts back either
  expected_mp_ogfile57r300m1_a9m3_v4.h       levels 19/20 (K19/K20, tests 24 and 25, kit 0.14): the A7 IV's 5.7K encoder step (both cores, 300 Mbps on the 100M
                                             settings, no B pictures, the MP4 headers saying 5760x3840); L19's place
No bottom-band design on this body (no ogbb / T5), no raw-write-buffer step (the stock unit holds the 4,020-row stage:
evidence/a9m3/dmm/raw_write_buffer_a9m3.json), no C-key routine and no playback step (A9M3_PORT_ENCODER.md). Every stock byte is compared
with the 4.00 files here.

THE STORED RECORDS' TIMING VARIANT, AND EACH SENSOR STEP AGAINST THE OTHERS. readcheck.c (MULTI_REC) accepts a camera only if exactly one
timing variant (NTSC 60 Hz or PAL 50 Hz table) fits every stored record at the listed offsets. On the A9 III NONE of the record bytes any
sensor design changes differs between the two variants (the window, read-out and phase-detect fields are the same in the 60 Hz and the
50 Hz table), so every header lists VARIANT_GUARDS as well: +0xd0, +0xd1, +0x13c, +0x13d, the low half of the frame-period word in both
halves of the record (0x820: 4,270,934 at 29.97p NTSC, 5,120,000 at 25p PAL; 0x8c0: 5,338,667 at 23.976p NTSC, 5,333,334 at 24.00p
PAL), which no design changes. And the band diagnostic's seven changed bytes are a subset of the full designs' twenty, with the same new
values, so a step listing only its own bytes would take the other's records for its own (B6 would then put back two of L5's ten sites
and leave the rest). So every sensor step lists the SAME offsets: every byte any sensor design of this kit changes, plus the variant
guards (24 in kit 0.1 / 0.2 with three sensor steps; 28 in kit 0.3 with five: test4 also changes +0x34 / +0x35 / +0x38 / +0x39, the
timing rows' second pair; 31 in kit 0.4 with seven: test6 also changes +0x84 / +0x86 / +0x8d). A step checks the bytes it does not
change and writes them back unchanged; they make it refuse a camera whose records hold another sensor step's bytes. (The A7R V kit
added variant guards to its band step only: there the full design changed them.)

GUARDS (kit 0.4). test5's sites are a subset of L5's and its stored records are L5's, so the records alone cannot tell them apart: L6
would accept test5's state and P6 L5's (leaving the layouts behind). So every sensor step also lists, as guards, every OTHER sensor
step's table site (address, length) it does not write itself: rows {addr, len, guardN, guardN} whose stock and new pointers are the same
array, which readcheck.c levels 5/6 (with SITE_GUARDS defined here) check to hold their stock bytes before anything is written, and never
write. refusal_checks() asserts that 41 of the 42 ordered pairs of the seven refuse; the one that completes is L5 / L6 on test5's state
(COMPLETES): L5 finishes its own state, L6 puts all of it back.
"""
import hashlib
import json
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "helper"
ROOT = HERE.parents[2]
EX = ROOT / "work/extracted/a9m3_400/0700_part_image/dev"
DES = ROOT / "modding/designs"
BASE = 0x108000
IMAGE = (EX / "nflasha8/cpapp-b.bin").read_bytes()
IMAGE_END = BASE + len(IMAGE)
CP_DATA_LO = 0xD00000                                 # every cpapp-b.bin site of the sensor designs lies in its tables (records 0xdfbde0 on, column map 0x13aecd4)
SIZE_TABLE = (0x1B02E24, 0x1B02E24 + 0x80)             # the movie size table (build/emu_size_table.py a9m3_400: base 0x1b02da0 + 0x84)
DESC, DSIZE, UNIT, CLIP, COMB = 0x39268C, 0x90, 0x3925EC, 0x390510, 0x2CE3D8     # build_ogfile (a9m3_400: the A7 IV block + 0xed50; A9M3_PORT_ENCODER.md)
PROFILE_END = 0x3D5C1C                                # the second profile table's end
LM_SEG0 = 0x2E4DD4                                    # libmpr.so's first loadable segment (file size)
REC = 0x170
MODES = (0x820, 0x8C0)
CP_HI_WORDS = 0x10000000                              # readcheck.c levels 16/17: CP_HI; anything above must be in the header's one window
SENSOR = ("ogsq_a9m3_v1", "ogh2560_a9m3_v1", "fhband_a9m3_v1", "fhtab_a9m3_v1", "ogsqt_a9m3_v1", "ogsqspd_a9m3_v1", "fhpd_a9m3_v1",
          "fhpd35_a9m3_v1", "ogstage_a9m3_v1",                                         # kit 0.5: test7 (H5), test9 (T5)
          "fhaf_a9m3_v1")                                                              # kit 0.12: test19 (Y5)
# the band diagnostic (B5): the column map + the read-out rows; test3 (F5): L5's six table sites; test4 (Q5): L5's ten and the two timing rows;
# test5 (P5, kit 0.4): L5 without the two layouts; test6 (D5, kit 0.4): test3's six (stream-1 = 0x5002's row) and 0x5002's two layouts
N_SITES = {"fhband_a9m3_v1": 2, "fhtab_a9m3_v1": 6, "ogsqt_a9m3_v1": 12, "ogsqspd_a9m3_v1": 8, "fhpd_a9m3_v1": 8, "fhpd35_a9m3_v1": 9, "ogstage_a9m3_v1": 8,
           "fhaf_a9m3_v1": 6}
# the stored records keep the sampling ratio 1/1: stock picture records, and (kit 0.5) test9, whose 27/32 would not reach the fit
NO_SQUEEZE = ("fhband_a9m3_v1", "fhtab_a9m3_v1", "fhpd_a9m3_v1", "fhpd35_a9m3_v1", "ogstage_a9m3_v1", "fhaf_a9m3_v1")
# Kit 0.4: test5's sites are L5's with the same bytes and the same stored records, so by sites and records alone test5's put back (P6) would
# accept L5's state and leave L5's two layouts behind. So every sensor step also lists, as GUARDS, every other sensor step's table sites it
# does not write (readcheck.c SITE_GUARDS: a site whose stock and new arrays are the same must hold its stock bytes; never written).
# One ordered pair is still accepted, on purpose: L5 / L6 on test5's state (L5's sites include test5's with the same bytes): L5 then
# finishes L5's own state (it writes the two layouts) and L6 puts everything back. Both end in a whole state of a design or stock.
COMPLETES = {("ogsqspd_a9m3_v1", "ogsq_a9m3_v1"),
             # kit 0.5: test7's sites are test6's plus one (the same bytes, the same stored records): H5 on test6's state finishes test7's,
             # H6 puts all of it back; test9's sites are test3's plus the picture records (the same stored records): likewise T5 / T6
             ("fhpd_a9m3_v1", "fhpd35_a9m3_v1"), ("fhtab_a9m3_v1", "ogstage_a9m3_v1")}
VARIANT_GUARDS = (0xD0, 0xD1, 0x13C, 0x13D)             # see the docstring
# kit 0.11: the record-set designs (build/build_recset_a9m3.py): level 16 only, undo in reverse order (the switch word is the last site),
# and the design's build id in the header (the library prints it on the line after its first; a9m3_run.py STEP_BUILD checks it)
RECSET = ("recset4k_a9m3_v1", "recsettall_a9m3_v1")
# kit 0.12: the start-set designs (build/build_startset_a9m3.py): level 16 only, undo in reverse order (TWO switch words, the last two sites), a
# build id, and guards that are not the file's bytes: the Movie object's mode words and the bytes of the sensor step the design goes on
# kit 0.14: the same sets with picture records for the whole 3:2 picture; ten of their sites are RAM copies filled by the start-up code (note "RAM copy: ...")
TALLSET = ("startsettall_a9m3_v1", "startsettallaf_a9m3_v1", "startset57_a9m3_v1", "startset57af_a9m3_v1")
STARTSET = ("startset4k_a9m3_v1", "startsetfull_a9m3_v1", "startsetaf_a9m3_v1") + TALLSET
PLANES57 = "og57cp_a9m3_v1"                              # kit 0.14: the 5760x3840 output planes (build/build_og57cp_a9m3.py): the size word is the last site
SWITCH2 = (0xFCC0CC, 0xFCC0C8)                          # struct 0xfcc0c0 (mode code 0x6f) word 3 = set [3], then word 2 = set [2]
MOVIE_OBJECT = {0x13A66A0: 0, 0x13A66A4: 0x8C0, 0x13A66B0: 0x8C0}       # running mode, last mode, the last parameter block's mode
ENCODER = ("ogfile2560_hs_s_a9m3_v2", "ogfile2560_hs_s_a9m3_v1", "ogfile2560_hs_s_a9m3_v3", "ogfilesi2560_a9m3_v1", "ogfilesi2560_a9m3_v2")
ENCODER57 = "ogfile57r300m1_a9m3_v4"                      # kit 0.14 (K19/K20), in the place of the 3840x2560 ones; its build id is in MP_BUILD_IDS
MP_BUILD_IDS = {ENCODER57: "848c08de214eb00402899a1668eb01c2"}
hx = lambda b: ", ".join("0x%02x" % x for x in b)
HEAD = "/* Generated by helper_a9m3/gen_a9m3_write.py from modding/designs/%s.json (A9 III 4.00). Do not edit. */"


def design(name):
    d = json.loads((DES / f"{name}.json").read_text(encoding="utf8"))
    assert d.get("build") == "a9m3_400", name
    return d


def record_offsets():
    """The stored-record offsets every sensor step lists: each byte any sensor design of this kit changes, and the variant guards."""
    every = set()
    for n in SENSOR:
        for sr in design(n)["stored_records"].values():
            every |= {int(x, 16) for x in sr["offsets_that_differ"]}
    assert not every & set(VARIANT_GUARDS), "a variant guard is a design's byte"
    return sorted(every | set(VARIANT_GUARDS))


def sites_header(name):
    """Levels 5/6: the table/record sites and the two stored records (MULTI_REC, NTSC and PAL variants)."""
    d = design(name)
    assert d["artifact_sha256"] == hashlib.sha256(IMAGE).hexdigest() and d["record_size"] == REC
    assert [int(m, 16) for m in d["modes"]] == list(MODES)
    sites = sorted((int(p["addr"], 16), bytes.fromhex(p["old"]), bytes.fromhex(p["new"])) for p in d["patches"])
    guards = guard_sites(name)
    out = [HEAD % name, "/* %d sites, %d bytes, and %d guards (other sensor steps' sites, which must be stock). Stock bytes were compared with "
           "cpapp-b.bin %s. */" % (len(sites), sum(len(o) for _, o, _ in sites), len(guards), d["artifact_sha256"][:16])]
    rows = []
    for k, (a, old, new) in enumerate(sites):
        assert len(old) == len(new) and old != new and IMAGE[a - BASE:a - BASE + len(old)] == old
        lo, hi = a & ~63, (a + len(old) + 63) & ~63
        assert hi - lo <= 4096 and CP_DATA_LO <= lo and hi <= IMAGE_END, "span outside the image's tables"
        for tag, data in (("old", old), ("new", new)):
            out.append("static const u8 site%d_%s[%d] = { %s };" % (k, tag, len(data), hx(data)))
        rows.append((a, "    { 0x%x, %d, site%d_old, site%d_new, 0, 0 }," % (a, len(old), k, k)))
    for k, (a, n) in enumerate(guards):
        g = IMAGE[a - BASE:a - BASE + n]
        lo, hi = a & ~63, (a + n + 63) & ~63
        assert hi - lo <= 4096 and CP_DATA_LO <= lo and hi <= IMAGE_END, "guard span outside the image's tables"
        out.append("static const u8 guard%d[%d] = { %s };" % (k, n, hx(g)))
        rows.append((a, "    { 0x%x, %d, guard%d, guard%d, 0, 0 },   /* guard */" % (a, n, k, k)))
    spans = sorted([(a, len(o)) for a, o, _ in sites] + list(guards))
    assert all(a + n <= b for (a, n), (b, _) in zip(spans, spans[1:])), "sites or guards overlap"
    rows = [r for _, r in sorted(rows)]
    assert len(sites) == N_SITES.get(name, 10)
    srs = d["stored_records"]
    # +6/+7: the vertical sampling ratio 27/32 (L5, R5 and test4; not test0, and not test3, whose JSON lists the extra but whose stored
    # records keep 1/1: it keeps the stock picture records, so the stage is not squeezed)
    squeeze = 6 in [int(x, 16) for x in srs[hex(MODES[0])]["offsets_that_differ"]]
    assert squeeze == (name not in NO_SQUEEZE), name
    changed = None
    for m in MODES:                                         # the offsets the design changes: the same in both modes and both variants
        sr = srs[hex(m)]
        o = [int(x, 16) for x in sr["offsets_that_differ"]]
        assert changed is None or o == changed, "the modes' record sites differ"
        changed = o
        for v in ("ntsc", "pal"):
            s, n = bytes.fromhex(sr[v]["stock"]), bytes.fromhex(sr[v]["design"])
            assert len(s) == len(n) == REC and s[4:8] == b"\x01\x01\x01\x01"        # unbinned: H 1/1, V 1/1
            assert n[4:8] == (b"\x01\x01\x1b\x20" if squeeze else b"\x01\x01\x01\x01"), n[4:8].hex()
            assert [k for k in range(REC) if s[k] != n[k]] == o, "the changed bytes are not the design's list"
    told = lambda offs: all(len({bytes(bytes.fromhex(srs[hex(m)][v][w])[k] for k in offs) for v in ("ntsc", "pal") for w in ("stock", "design")}) == 4 for m in MODES)
    # test4's timing pair (+0x34 / +0x38) differs between the 60 Hz and the 50 Hz table, so its own bytes tell the variant; every other
    # design's do not, and needs the guards. Every step lists them all the same (the one list of offsets).
    assert told(changed) == (name == "ogsqt_a9m3_v1"), "the changed record bytes tell the variant by themselves: not expected for " + name
    offs = record_offsets()
    kept = [k for k in offs if k not in changed]            # checked and written back unchanged
    guards, others = [k for k in kept if k in VARIANT_GUARDS], [k for k in kept if k not in VARIANT_GUARDS]
    for m in MODES:
        st = {v: bytes.fromhex(srs[hex(m)][v]["stock"]) for v in ("ntsc", "pal")}
        for v in ("ntsc", "pal"):
            assert all(st[v][k] == bytes.fromhex(srs[hex(m)][v]["design"])[k] for k in kept)
        assert all(st["ntsc"][k] != st["pal"][k] for k in VARIANT_GUARDS), "a variant guard is the same in both variants"
    assert told(offs), "a variant's bytes equal another's: the variant could not be told"
    assert offs[:2] == [6, 7] and 2 < len(offs) <= 128
    stock, new = [], []
    for m in MODES:
        sr = srs[hex(m)]
        stock.append([bytes(bytes.fromhex(sr[v]["stock"])[k] for k in offs) for v in ("ntsc", "pal")])
        new.append([bytes(bytes.fromhex(sr[v]["design"])[k] for k in offs) for v in ("ntsc", "pal")])
    arr = lambda t: "{ " + ", ".join("{ " + ", ".join("{ %s }" % hx(v) for v in m) + " }" for m in t) + " }"
    out.append("/* The stored records: %d bytes change (%s); %d more are checked and written back unchanged: %d variant guards that tell the timing "
               "variant (%s)%s. */" % (len(changed), ", ".join("+0x%x" % k for k in changed), len(kept), len(guards), ", ".join("+0x%x" % k for k in guards),
                                       ", and %d bytes another sensor step of this kit changes (%s), so that this step refuses that step's records"
                                       % (len(others), ", ".join("+0x%x" % k for k in others)) if others else ""))
    out += ["#define SITE_GUARDS 1                     /* readcheck.c: a site whose stock and new arrays are the same is a guard */"] if guards else []
    out += ["#define MULTI_REC 1",
            "#define N_RECS %d" % len(MODES), "#define REC_VARIANTS 2",
            '#define REC_VARIANTS_TEXT "NTSC 60 Hz or PAL 50 Hz"',
            "#define REC_BYTES %d" % len(offs),
            "static const u32 rec_modes[N_RECS] = { %s };" % ", ".join("0x%x" % m for m in MODES),
            "static const char *const rec_mode_text[N_RECS] = { %s };" % ", ".join('"%#x"' % m for m in MODES),
            'static const char *const rec_variant_name[REC_VARIANTS] = { "NTSC (60 Hz)", "PAL (50 Hz)" };',
            "static const unsigned short rec_offs[REC_BYTES] = { %s };" % ", ".join("0x%x" % k for k in offs),
            "/* per mode (rec_modes order), per variant (NTSC, PAL): the bytes at rec_offs before and after */",
            "static const u8 rec_stock[N_RECS][REC_VARIANTS][REC_BYTES] = %s;" % arr(stock),
            "static const u8 rec_new[N_RECS][REC_VARIANTS][REC_BYTES] = %s;" % arr(new),
            '#define SITES_TEXT "%d"' % len(sites), '#define ALL_TEXT "%d"' % (len(sites) + len(MODES)),
            "/* offs: null for a site whose `length` bytes all change; else the offsets, inside `length` bytes, of the noffs bytes that change. */",
            "struct cp_site { u64 address; u32 length; const u8 *stock; const u8 *changed; const unsigned short *offs; u32 noffs; };",
            "static const struct cp_site cp_sites[] = {"] + rows + ["};"]
    (OUT / f"expected_sites_{name}.h").write_text("\n".join(out) + "\n", encoding="utf8", newline="\n")
    return len(sites), len(changed), len(guards), len(others), [hex(m) for m in MODES], hashlib.sha256((DES / f"{name}.json").read_bytes()).hexdigest()[:16]


def guard_sites(name):
    """(address, length) of every other sensor design's table site that this design does not write (kit 0.4). Sites at the same address
    have the same length in every design (asserted), so a guard is a whole site of another step."""
    every = {}
    for n in SENSOR:
        for p in design(n)["patches"]:
            a, ln = int(p["addr"], 16), len(p["old"]) // 2
            assert every.setdefault(a, ln) == ln, ("two designs list sites of different lengths at", hex(a))
    own = {int(p["addr"], 16) for p in design(name)["patches"]}
    return sorted((a, ln) for a, ln in every.items() if a not in own)


def refusal_checks():
    """Each sensor step refuses every other's state, apply and put back alike, by one of three things: the stored records (a's new records
    are neither b's stock nor b's new, in either variant), a table site of b's holding a's new bytes that are neither b's stock nor b's
    new, or (kit 0.4) a guard of b's on a site a changed. The only exception is COMPLETES (see there), checked to be exactly what it says:
    b's sites include a's with the same bytes and the records are the same, so b on a's state ends in b's whole state or stock."""
    offs = record_offsets()
    recs = {n: {(m, v, w): bytes(bytes.fromhex(design(n)["stored_records"][hex(m)][v][w])[k] for k in offs)
                for m in MODES for v in ("ntsc", "pal") for w in ("stock", "design")} for n in SENSOR}
    sites = {n: {int(p["addr"], 16): (p["old"], p["new"]) for p in design(n)["patches"]} for n in SENSOR}
    out, completes = {}, set()
    for a in SENSOR:
        for b in SENSOR:
            if a == b:
                continue
            why = []
            if all(recs[a][(m, v, "design")] not in (recs[b][(m, v2, "stock")], recs[b][(m, v2, "design")])
                   for m in MODES for v in ("ntsc", "pal") for v2 in ("ntsc", "pal")):
                why.append("the stored records")
            hit = [hex(s) for s, (o, n) in sites[b].items() if s in sites[a] and sites[a][s][1] not in (o, n)]
            if hit:
                why.append("a site (%s)" % ", ".join(hit))
            ghit = [hex(g) for g, _ in guard_sites(b) if g in sites[a]]
            if ghit:
                why.append("a guard (%s)" % ", ".join(ghit))
            if why:
                out[(a, b)] = "; ".join(why)
                continue
            same_recs = all(recs[a][(m, v, "design")] == recs[b][(m, v, "design")] for m in MODES for v in ("ntsc", "pal"))
            assert same_recs and all(s in sites[b] and sites[b][s] == sites[a][s] for s in sites[a]), ("not refused", a, b)
            completes.add((a, b))
    assert completes == COMPLETES, completes
    return len(out), sorted(completes)


def regions(name):
    if name == "outsz2560_a9m3_v1":
        return (SIZE_TABLE,), ()
    r = design(name)["word_regions"]                   # lcdfill_a9m3_v1 (build/build_lcd_a9m3.py): sites only in FIT and FRAMES
    to = lambda p: (int(p[0], 16), int(p[1], 16))
    if "SITES" in r:                                   # keeplog_a9m3_v1 (build/build_keeplog_a9m3.py): the debug block; guards in its two readers
        many = isinstance(r["SITES"][0], list)          # kit 0.5 (dfelist, dfecore): one range per address space
        extra = (to(r["SWITCH"]),) if "SWITCH" in r else ()   # kit 0.11 (recset): the switch word, apart from the buffer
        return (tuple(to(p) for p in r["SITES"]) if many else (to(r["SITES"]),)) + extra, tuple(to(p) for p in r["guard_only"])
    return (to(r["FIT"]),) + tuple(to(p) for p in r["FRAMES"]), tuple(to(p) for p in r["guard_only"])


def words_header(name):
    d = design(name)
    assert d["kind"] == "ram_words"
    sites = [(int(x["ram_address"], 16), bytes.fromhex(x["old"]), bytes.fromhex(x["new"])) for x in d["sites"]]
    guards = [(int(g["ram_address"], 16), bytes.fromhex(g["bytes"])) for g in d["guards"]]
    site_regions, guard_only = regions(name)
    within = lambda a, n, rs: any(lo <= a and a + n <= hi for lo, hi in rs)
    assert sites and all(len(o) == len(n) == 4 and o != n and a % 4 == 0 and within(a, 4, site_regions) for a, o, n in sites), name
    assert guards and all(0 < len(b) <= 16 and within(a, len(b), site_regions + guard_only) for a, b in guards), name
    in_image = 0
    for a, o, _ in sites:                                  # words inside the loaded image: the file's bytes
        if BASE <= a < IMAGE_END:
            assert IMAGE[a - BASE:a - BASE + 4] == o
            in_image += 1
    sources = [g.get("source") for g in d["guards"]]       # kit 0.12: a guard that is not the file's bytes says where its bytes come from
    assert not any(sources) or name in STARTSET + (PLANES57,), name
    for (a, b), src in zip(guards, sources):
        if src == "movie object":                          # RAM the camera core fills (zero in the file)
            assert a in MOVIE_OBJECT and b == struct.pack("<I", MOVIE_OBJECT[a]) and IMAGE[a - BASE:a - BASE + 4] == bytes(4)
        elif src == "start-up code":                       # kit 0.14: RAM above the image that the camera core's start-up fills
            assert name in TALLSET + (PLANES57,) and a >= IMAGE_END, hex(a)
        elif src:                                          # the sensor step the design goes on: that design's new bytes
            on = src.removeprefix("design ")
            if name == PLANES57:                           # kit 0.14: bytes that both 5.7K start-set steps write (words)
                for step in ("startset57_a9m3_v1", "startset57af_a9m3_v1"):
                    after = {int(x["ram_address"], 16) + k: v for x in design(step)["sites"] for k, v in enumerate(bytes.fromhex(x["new"]))}
                    assert on == "startset57_a9m3_v1" and step in d["goes_on"]
                    assert bytes(after.get(a + k, IMAGE[a - BASE + k]) for k in range(len(b))) == b != IMAGE[a - BASE:a - BASE + len(b)], (step, hex(a))
                continue
            assert on == d["goes_on"] and on in SENSOR
            assert any(int(p["addr"], 16) <= a and bytes.fromhex(p["new"])[a - int(p["addr"], 16):][:len(b)] == b for p in design(on)["patches"]), hex(a)
        elif BASE <= a < IMAGE_END:
            assert IMAGE[a - BASE:a - BASE + len(b)] == b
    # the screen words are all bytes of the file; the size table is RAM above the image's end (filled by the set-up 0x508f4c); kit 0.5:
    # the DFE list is half in the image (its copy) and half in the DFE's memory, DFECore table D half in the image and half in RAM
    by_note = sum(1 for x in d["sites"] if "(image)" in x.get("note", "") or x.get("note", "").startswith("image "))
    copies = [a for (a, _, _), x in zip(sites, d["sites"]) if x.get("note", "").startswith("RAM copy: ")]      # kit 0.14
    assert all(a >= IMAGE_END for a in copies) and len(copies) == (10 if name in TALLSET else 0), (name, len(copies))
    want = {"dfelist_a9m3_v2": len(sites), "dfecore_a9m3_v1": 6, "keeplog_a9m3_v2": 2, PLANES57: 1}.get(
        name, len(sites) - len(copies) if name.startswith("lcd") or name in RECSET + STARTSET else 0)
    assert name not in ("dfelist_a9m3_v2", "dfecore_a9m3_v1") or by_note == want, (name, by_note, want)
    assert in_image == want, (name, in_image, want)
    assert not any(a < sa + 4 and sa < a + len(b) for a, b in guards for sa, _, _ in sites), "a guard overlaps a site"
    win = [(int(lo, 16), int(hi, 16)) for lo, hi in d.get("windows", [])]
    assert len(win) <= 1 and all(lo >= CP_HI_WORDS and lo % 4096 == 0 and hi % 4096 == 0 and hi > lo for lo, hi in win), "one page-aligned window above CP_HI"
    outside = [a for a, _, _ in sites if a >= CP_HI_WORDS] + [a for a, _ in guards if a >= CP_HI_WORDS]
    assert all(win and win[0][0] <= a < win[0][1] for a in outside), "a word outside 0x108000..0x10000000 and outside the design's window"
    assert bool(outside) == bool(win), "a window with nothing in it, or words outside without one"
    build = d.get("build_id")
    if name in RECSET:                                     # kit 0.11: the switch is the last site and the only one in its range; a build id
        sw = tuple(int(x, 16) for x in d["word_regions"]["SWITCH"])
        assert sites[-1][0] == sw[0] and sw[1] == sw[0] + 4 and all(not sw[0] <= a < sw[1] for a, _, _ in sites[:-1]), "the switch is not the last site"
        assert build and len(build) == 32 and int(build, 16) >= 0, "a record-set design without its build id"
    if name in STARTSET:                                   # kit 0.12: two switch words, the last two sites, and nothing else in their range
        assert [int(x, 16) for x in d["word_regions"]["SWITCH"]] == [SWITCH2[1], SWITCH2[0] + 4]
        assert tuple(a for a, _, _ in sites[-2:]) == SWITCH2 and not any(SWITCH2[1] <= a < SWITCH2[0] + 4 for a, _, _ in sites[:-2]), "the switches are not last"
        assert build and len(build) == 32 and int(build, 16) >= 0, "a start-set design without its build id"
        assert [a for a, _ in guards[:3]] == sorted(MOVIE_OBJECT), "the Movie object's words are not the first three guards"
    if name == PLANES57:                                   # kit 0.14: the output size is the last site, the Movie object's words come first, a build id
        assert sites[-1] == (0x1B02E6C, struct.pack("<HH", 3840, 2160), struct.pack("<HH", 5760, 3840)) and SIZE_TABLE[0] <= sites[-1][0] < SIZE_TABLE[1]
        assert build and len(build) == 32 and int(build, 16) >= 0 and [a for a, _ in guards[:3]] == sorted(MOVIE_OBJECT)
    out = [HEAD % name, "/* Words of the coprocessor's tables (cpapp-b.bin 4.00): %d site(s), %d guard(s). */" % (len(sites), len(guards))]
    if build:                                              # printed as "build <id>" on the line after the library's first line
        out += ['#define WORDS_DESIGN "%s\\nbuild %s"' % (name, build)]
    else:
        out += ['#define WORDS_DESIGN "%s"' % name]
    if name in RECSET:
        out += ["/* An undo takes the sites in REVERSE order: the switch word (the last site) goes back before the records it points at. */",
                "#define WORDS_UNDO_REVERSE 1"]
    if name in STARTSET:
        out += ["/* An undo takes the sites in REVERSE order: the two switch words (the last two sites) go back before the records they point at. */",
                "#define WORDS_UNDO_REVERSE 1"]
    if name == PLANES57:
        out += ["/* An undo takes the sites in REVERSE order: the output size (the last site) goes back first. */", "#define WORDS_UNDO_REVERSE 1"]
    if win:
        out += ["/* readcheck.c levels 16/17 read and write coprocessor addresses in 0x108000..0x10000000 and, because this header names it, in this",
                "   one window as well: the DFE's own memory, where the camera core's start-up copies the DFE register lists (kit 0.5). */",
                "#define WORDS_WIN_LO 0x%xUL" % win[0][0], "#define WORDS_WIN_HI 0x%xUL" % win[0][1]]
    has_mask = any("mask" in x for x in d["sites"])
    if has_mask:                                           # kit 0.5 (dfecore): gen_expected.py's convention, readcheck.c WORDS_MASK
        masks = [bytes.fromhex(x["mask"]) for x in d["sites"]]
        assert all("mask" in x for x in d["sites"]) and all(len(m) == 4 and set(m) <= {0, 0xFF} and any(m) for m in masks)
        assert all(all(o[k] == n[k] == 0 for k in range(4) if not m[k]) for (_, o, n), m in zip(sites, masks)), "unmasked bytes in old/new must be zero"
        assert all(any(o[k] != n[k] and m[k] for k in range(4)) for (_, o, n), m in zip(sites, masks)), "a masked site must change a masked byte"
        out += ["#define WORDS_MASK 1", "struct ram_word { u32 address; u8 stock[4]; u8 changed[4]; u8 mask[4]; };", "static const struct ram_word ram_words[] = {"]
        out += ["    { 0x%x, { %s }, { %s }, { %s } }," % (a, hx(o), hx(n), hx(m)) for (a, o, n), m in zip(sites, masks)]
    else:
        out += ["struct ram_word { u32 address; u8 stock[4]; u8 changed[4]; };", "static const struct ram_word ram_words[] = {"]
        out += ["    { 0x%x, { %s }, { %s } }," % (a, hx(o), hx(n)) for a, o, n in sites]
    out += ["};", "/* bytes beside the sites that must be as listed before anything is written */",
            "struct ram_guard { u32 address; u32 len; u8 bytes[16]; };", "static const struct ram_guard ram_guards[] = {"]
    out += ["    { 0x%x, %d, { %s } }," % (a, len(b), hx(b.ljust(16, b"\0"))) for a, b in guards]
    out += ["};"]
    (OUT / f"expected_words_{name}.h").write_text("\n".join(out) + "\n", encoding="utf8", newline="\n")
    return len(sites), len(guards)


def mp_header(name):
    """helper_a7r5/gen_a7r5_write.mp_header with this build's tables (the encoder side, and the S-I step)."""
    d = design(name)
    av, lm = (EX / "nflasha3/av-cam.bin").read_bytes(), (EX / "nflasha15/lib/libmpr.so").read_bytes()
    assert d["artifact_sha256"] == {"libmpr.so": hashlib.sha256(lm).hexdigest(), "av-cam.bin": hashlib.sha256(av).hexdigest()}
    code_ok = {int(g["site"], 16): g["guards"] for g in d.get("libmpr_code_guards", [])}
    assert all(not p["code"] or (p["binary"] == "libmpr.so" and int(p["file_off"], 16) in code_ok) for p in d["patches"]), \
        "not a data-only encoder-side design (a code site must be in libmpr.so and named in libmpr_code_guards)"
    tabs = {"av-cam.bin": [], "libmpr.so": []}
    for p in d["patches"]:
        off, old, new = int(p["file_off"], 16), bytes.fromhex(p["old"]), bytes.fromhex(p["new"])
        data = av if p["binary"] == "av-cam.bin" else lm
        assert len(old) == len(new) <= 16 and old != new and data[off:off + len(old)] == old
        tabs[p["binary"]].append((off, 1, old, new))
    # the two standard guards, as THIS build's file holds them (read, then asserted): unit-type row 2 = the 4K class's ids (CD 0x486,
    # LD 0x474, multi 0x477, ES 0x47a), which the design copies into row 3 (stock: 0, 0x473, 0x476, 0x479, the 8K class, which has no
    # memory on the A9 III); clip-format row 5 = 3840x2160 code 23 (this build numbers the codes as the A1 / A7R V: 3 / 23), which the
    # design's row 1 site becomes
    g_av = [(UNIT + 0x20, av[UNIT + 0x20:UNIT + 0x30]), (CLIP + 0x50, av[CLIP + 0x50:CLIP + 0x60])]
    assert struct.unpack("<4I", g_av[0][1]) == (0x486, 0x474, 0x477, 0x47A) and struct.unpack("<4I", g_av[1][1]) == (1, 3840, 2160, 23)
    assert struct.unpack_from("<4I", av, UNIT + 0x30) == (0, 0x473, 0x476, 0x479) and struct.unpack_from("<4I", av, CLIP + 0x10) == (1, 8192, 4320, 3)
    for x in d["descriptors"]:
        o = DESC + x["descriptor"] * DSIZE + 0x28
        assert struct.unpack_from("<I", av, o)[0] == x["profile_key"]
        g_av.append((o, av[o:o + 4]))
    g_lm = [(0, lm[:16])]
    for off, _, old, new in tabs["libmpr.so"]:
        if off in code_ok:
            for g in code_ok[off]:
                a, b = int(g["file_off"], 16), bytes.fromhex(g["bytes"])
                assert lm[a:a + len(b)] == b and len(b) <= 16
                g_lm.append((a, b))
            continue
        if name == ENCODER57:                                    # kit 0.14: the row's whole raster (width and height); the guard is the codec word before it
            assert (off - 4 - COMB) % 0x18 == 0 and (old, new) == (struct.pack("<HH", 3840, 2160), struct.pack("<HH", 5760, 3840))
            g_lm.append((off - 4, lm[off - 4:off]))
            continue
        assert (off - 6 - COMB) % 0x18 == 0 and struct.unpack_from("<H", lm, off - 2)[0] == 3840 and (old, new) == (struct.pack("<H", 2160), struct.pack("<H", 2560))
        g_lm.append((off - 6, lm[off - 6:off]))
    for binary, guards in (("av-cam.bin", g_av), ("libmpr.so", g_lm)):
        sites = tabs[binary]
        assert not any(a < s + len(o) and s < a + len(b) for a, b in guards for s, _, o, _ in sites), "a guard overlaps a site"
        tabs[binary] = sorted(sites + [(a, 0, b, b"") for a, b in guards])
        assert all(tabs[binary][k][0] + len(tabs[binary][k][2]) <= tabs[binary][k + 1][0] for k in range(len(tabs[binary]) - 1)), "entries overlap"
    first = tabs["av-cam.bin"][0][0] & ~0xFFF
    last = max(a + len(o) for a, _, o, _ in tabs["av-cam.bin"])
    span = ((last - first) + 0xFFF) & ~0xFFF
    assert (CLIP & ~0xFFF) <= first and first + span <= ((PROFILE_END + 0xFFF) & ~0xFFF), "an av-cam.bin site lies outside the pages of its tables"
    phoff, phentsize, phnum = struct.unpack_from("<Q", lm, 0x20)[0], *struct.unpack_from("<HH", lm, 0x36)
    load0 = next(struct.unpack_from("<IIQQQQQQ", lm, phoff + k * phentsize) for k in range(phnum) if struct.unpack_from("<I", lm, phoff + k * phentsize)[0] == 1)
    assert load0[2] == 0 and load0[3] == 0 and load0[5] == LM_SEG0 and max(a + len(o) for a, _, o, _ in tabs["libmpr.so"]) <= load0[5], \
        "a libmpr.so site lies outside the first segment"
    h16 = lambda b: hx(b.ljust(16, b"\0"))
    out = [HEAD % name,
           "/* av-cam.bin %s..., libmpr.so %s... (4.00). kind 1: a site of the design; kind 0: a guard, bytes that must be as in the file. */"
           % (d["artifact_sha256"]["av-cam.bin"][:16], d["artifact_sha256"]["libmpr.so"][:16]),
           '#define MP_DESIGN "%s"' % (name + (" (build %s)" % MP_BUILD_IDS[name] if name in MP_BUILD_IDS else "")),
           "#define MP_AV_FIRST 0x%xUL                 /* file offset of the first page read of av-cam.bin */" % first,
           "#define MP_AV_BYTES 0x%xUL                  /* whole pages: every entry of mp_av lies inside */" % span,
           "struct mp_site { u32 off; u8 len; u8 kind; u8 stock[16]; u8 changed[16]; };"]
    longest = max(len(tabs["av-cam.bin"]), len(tabs["libmpr.so"]))
    if longest > 96:
        out.insert(-1, "#define MP_MAX %d                          /* room for the entries of the longer table (levels 19 and 20) */" % ((longest + 31) & ~31))
    for binary, var in (("av-cam.bin", "mp_av"), ("libmpr.so", "mp_lm")):
        out.append("static const struct mp_site %s[] = {      /* %s: file offsets */" % (var, binary))
        out += ["    { 0x%x, %d, %d, { %s }, { %s } }," % (a, len(o), kind, h16(o), h16(n)) for a, kind, o, n in tabs[binary]]
        out.append("};")
    (OUT / f"expected_mp_{name}.h").write_text("\n".join(out) + "\n", encoding="utf8", newline="\n")
    return {b: (sum(1 for e in t if e[1] == 1), sum(1 for e in t if e[1] == 0)) for b, t in tabs.items()}, hex(first), hex(span)


def subset_checks():
    """v1's sites are v2's and v2's are v3's, S-I v1's are S-I v2's (the same bytes), and no S-I site is an HS/S site: so the put back of
    the largest (M20, J20) puts back any of them, and the S-I steps and the HS/S steps never write the same byte."""
    st = {n: {(p["binary"], p["file_off"]): (p["old"], p["new"]) for p in design(n)["patches"]} for n in ENCODER}
    v2, v1, v3, s1, s2 = (st[n] for n in ENCODER)
    assert all(k in v2 and v2[k] == v for k, v in v1.items()) and all(k in v3 and v3[k] == v for k, v in v2.items())
    assert all(k in s2 and s2[k] == v for k, v in s1.items()) and not (set(s2) & set(v3))
    # kit 0.14: the 5.7K step takes the 3840x2560 one's place: on a camera that holds one of them, sites of the other are neither stock nor its own new
    # bytes, so each refuses the other's state (readcheck.c writes nothing unless every site is stock, or every site is as it writes it)
    files = {"av-cam.bin": (EX / "nflasha3/av-cam.bin").read_bytes(), "libmpr.so": (EX / "nflasha15/lib/libmpr.so").read_bytes()}

    def foreign(on, step):
        state = {b: bytearray(f) for b, f in files.items()}
        for p in design(on)["patches"]:
            state[p["binary"]][int(p["file_off"], 16):int(p["file_off"], 16) + len(p["new"]) // 2] = bytes.fromhex(p["new"])
        now = lambda p: bytes(state[p["binary"]][int(p["file_off"], 16):int(p["file_off"], 16) + len(p["new"]) // 2]).hex()
        return sum(now(p) not in (p["old"], p["new"]) for p in design(step)["patches"])
    for n in ENCODER[:3]:
        assert foreign(n, ENCODER57) > 20 and foreign(ENCODER57, n) > 20, n
    return {n: len(v) for n, v in st.items()}


if __name__ == "__main__":
    print("stored-record offsets every sensor step lists (%d):" % len(record_offsets()), ", ".join("+0x%x" % k for k in record_offsets()))
    for n in SENSOR:
        print("sites header %s: (sites, record bytes changed, variant guards, other steps' bytes, modes, design)" % n, sites_header(n))
    print("each sensor step refuses every other's state (ordered pairs refused, pairs that complete the other design):", refusal_checks())
    for n in ("outsz2560_a9m3_v1", "lcdfill_a9m3_v1", "keeplog_a9m3_v1", "keeplog_a9m3_v2", "dfelist_a9m3_v2", "dfecore_a9m3_v1") + RECSET + STARTSET + (PLANES57,):
        print("words header %s:" % n, words_header(n))
    for n in ENCODER + (ENCODER57,):
        print("mp header", n, mp_header(n))
    print("encoder designs, sites each (v1 in v2 in v3; S-I v1 in v2; S-I and HS/S disjoint):", subset_checks())
