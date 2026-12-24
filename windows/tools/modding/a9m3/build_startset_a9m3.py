# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
"""A9 III 4.00 (a9m3_400), kit 0.12: the front end's values placed by the camera core itself with EVERY frame, in Movie's two start record sets
(2026-12-23); kit 0.14: the same with the taller picture stage and with the 5.7K picture stage (2026-12-24).

  work\\venv\\Scripts\\python.exe -I -B build\\build_startset_a9m3.py            (checks, prints, compares with the files on disk)
  work\\venv\\Scripts\\python.exe -I -B build\\build_startset_a9m3.py --write    (writes the seven designs)

Three RAM-word designs of kit 0.12 in the camera core's RAM (inside the loaded image cpapp-b.bin), the kind of write every kit step makes:
  startset4k_a9m3_v1    test17, control: the 4K list's OWN values (nothing the front end holds changes; shows that the core places them)
  startsetfull_a9m3_v1  test18: the front end at 114 blocks and the two picture records counting in rows of 114 blocks. Goes on fhpd_a9m3_v1 (D5).
  startsetaf_a9m3_v1    test19: the same plus the two 114-row autofocus layouts. Goes on fhaf_a9m3_v1 (Y5).
Four of kit 0.14, each used INSTEAD of startsetfull / startsetaf (work\\a9m3_tallstage\\TALL_STAGE.md):
  startsettall_a9m3_v1    the front end at 114 blocks and the picture stage on ALL rows: window of 3,996 rows from record row 56, crop 6018 x 3972, first
                          scaler 4384 x 2466 as stock, front-end output frame (table D) and fit ratio to match: the whole 3:2 picture in the 16:9 file.
                          Goes on fhpd_a9m3_v1 (D5).
  startsettallaf_a9m3_v1  the same plus the two 114-row autofocus layouts for that window. Goes on fhaf_a9m3_v1 (Y5).
  startset57_a9m3_v1      as startsettall, with a first scaler of 5824 x 3840 (5.7K file; needs og57cp_a9m3_v1 and the 5760 x 3840 encoder step). On D5.
  startset57af_a9m3_v1    the same plus the autofocus layouts. On Y5.

Facts used, each asserted below (work\\a9m3_startset\\START_SETS.md; the register values and the records come from startset.py and raster114.py there):
 1. Set mode 0x3236dc copies the mode code's 16-byte struct (0x8ea250: table 0xd7e720[code - 0x6e]) to the Movie object 0x13a6694 +0x34..+0x40. Code
    0x6f (Movie) -> struct 0xfcc0c0 = {0xfcc764, 0xfcc770, 0xfcc77c, 0xfcc788}: descriptors {buffer, bytes, records} of its four record sets.
 2. The frame code 0x8da1e4 (every frame) stages set [2] ("sgc pre process", object +0x3c) as the last records of the input half and set [3] ("sgc
    post process", object +0x40) as the last records of the output half, after the driver's own per-frame records. So values placed in front of the two
    sets' own start records are in the front end before its blocks start, in every frame.
 3. Set [1] (object +0x38) is the RELEASE at the end of Movie: it stays stock (kit 0.11 used it by mistake).
 4. The buffer: the image's copy of list 0x0f8266e0 (drive modes 0xb21 / 0xbc1 only; image 0xff2780..), dead after start-up (build_recset_a9m3.checks).
 5. The switch is TWO words, written last: 0xfcc0cc (set [3]) and then 0xfcc0c8 (set [2]). Set mode reads both at the next Movie entry. Both or none: an
    undo takes them back first, in the reverse order (WORDS_UNDO_REVERSE).
 6. A full-height front end needs the sensor side, the picture stage and the autofocus stage to agree on the row count (raster_lint.py, run below on
    exactly the bytes of the design and of the sensor step it goes on). So each full-height design checks that sensor step's bytes in place first.
 7. The values fit full-frame 4K 23.98p (drive mode 0x8c0). The Movie object keeps the mode it last ran in +0x10 and in +0x1c (the first word of its
    parameter block); +0x0c is the running mode, 0 after the release (SetParam 0x3239c4, release 0x8d9d3a; the three dumps taken after Movie on a
    tester's camera). So the step goes in only when the last Movie format was full-frame 4K 23.98p and Movie is not running.
 8. (kit 0.14) Three descriptions of the picture outside the records must follow the taller window. All three are tables of the camera core that its
    start-up code 0x3321d4 copies into RAM for every mode, so both the table and the copy are written, each to what that code itself makes of the new table:
      table D (0x11644e8, rows 18 / 19: the front end's output frame) -> param B 0x26f50f0 + 0x8c i, +0x28, and the timing row 0x26f724c + 18 i
      table A (0xfcdf7c, bytes [2] / [3]: the ratio the resize calculation uses) -> param A 0x26f485c + 36 i, +7 / +6 (0x331f88 swaps the pair)
    The RAM pages of param A and param B were never dumped: their 'old' values are that code's own result in emulation, and the guards (mode id, the fields
    around) make the step refuse if the RAM is not what the code makes. The timing row of index 19 is in every dump. Index 18's timing row is left alone:
    its first word also holds the frame period, which differs between NTSC and PAL, and mode 0x820 is not what the tests run.
"""
import functools
import hashlib
import json
import struct
import sys
from pathlib import Path

MAP = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(MAP / "build"), str(MAP / "work/a9m3_trace"), str(MAP / "work/a9m3_startset")]
import build_dfecore_a9m3 as DC  # noqa: E402  (kit 0.5's emulation of the start-up code that copies tables D and A)
import build_recset_a9m3 as R11  # noqa: E402  (kit 0.11's builder: the image, the borrowed list and its checks)
import pd_layout_114  # noqa: E402
import raster114  # noqa: E402
import raster_lint  # noqa: E402
import startset as SS  # noqa: E402

DES, BASE, X, SHA, u32, img = R11.DES, R11.BASE, R11.X, R11.SHA, R11.u32, R11.img
le = R11.le
AREA, RESERVE = SS.AREA, R11.RESERVE
STRUCT, SW2, SW3, TABLE = SS.STRUCT, SS.SW2, SS.SW3, R11.TABLE
DESC = {1: (0xFCC770, 0xFCC9D4, 0x260, 19), 2: (0xFCC77C, 0xFCCC34, 0xC0, 6), 3: (0xFCC788, 0xFCCCF4, 0xC0, 6)}
REC, LAY = raster114.REC, raster114.LAY
COLMAP, CELL35 = 0x13AECD4, 0x13AD05C                  # the two modes' register-matrix columns; the word with test7's matrix byte
MOVIE_OBJ, LAST_MODE = 0x13A6694, 0x8C0
OBJECT = [(MOVIE_OBJ + 0x0C, 0, "Movie object +0x0c, the running mode: 0 = Movie is not running"),
          (MOVIE_OBJ + 0x10, LAST_MODE, "Movie object +0x10, the mode Movie last ran: full-frame 4K 23.98p"),
          (MOVIE_OBJ + 0x1C, LAST_MODE, "Movie object +0x1c, the last parameter block's mode: full-frame 4K 23.98p")]
# each design's build id: gen_a9m3_write.py puts it in the words header, the library prints it after its first line ('build <id>') and
# a9m3_run.py checks it (STEP_BUILD)
DESIGNS = {
    "startset4k_a9m3_v1": {"variant": "control", "on": None, "layouts": False, "build": "90ee0077e9f8ed5da5fea15ddeaf15b1"},
    "startsetfull_a9m3_v1": {"variant": "both", "on": "fhpd_a9m3_v1", "layouts": False, "build": "6364d6e9595c387c34049a9c5d935ff1"},
    "startsetaf_a9m3_v1": {"variant": "both", "on": "fhaf_a9m3_v1", "layouts": True, "build": "8ee1654abe19388491d5ab0832aab084"},
    "startsettall_a9m3_v1": {"variant": "both", "on": "fhpd_a9m3_v1", "layouts": False, "picture": "tall", "build": "448435afcee766baa249e09a07d2ed59"},
    "startsettallaf_a9m3_v1": {"variant": "both", "on": "fhaf_a9m3_v1", "layouts": True, "picture": "tall", "build": "b7c0ff1c36b9ea04ef470a24964ecc50"},
    "startset57_a9m3_v1": {"variant": "both", "on": "fhpd_a9m3_v1", "layouts": False, "picture": "57", "build": "8b1751310fccb6570889b3fe58181c9e"},
    "startset57af_a9m3_v1": {"variant": "both", "on": "fhaf_a9m3_v1", "layouts": True, "picture": "57", "build": "9db56467622264a440cc546d87131c93"}}
# kit 0.14's two picture stages (work/a9m3_tallstage: save_pair.py, save_pair57.py): the record pair, its window and first scaler, table D's vertical fields
# [10..15] and the ratio as rows of a 16:9-shaped picture per real row (27/32 = the A7 IV's; 43/51 fits a 5824 x 3840 first scaler to 5760 x 3840)
D_TALL = [26, 30, 12, 3972, 12, 48]
PICTURES = {
    "tall": {"files": ("rec_L.bin", "rec_R.bin"), "sha256": ("997919b8", "bca8af0d"), "scaler": (4384, 2466), "ratio": (27, 32)},
    "57": {"files": ("rec57_L.bin", "rec57_R.bin"), "sha256": ("68369dd4", "5ad0e202"), "scaler": (5824, 3840), "ratio": (43, 51)}}
WINDOW = (56, 3996)                                     # first record row and rows of both
TA, TD, PA, PB, R1 = DC.TA, DC.TD, 0x26F485C, DC.PB, DC.R1
# code the designs rely on (guards; also asserted here)
CODE = [(0x323800, "set mode: bl 0x8ea250; ldm r0,{r2,r3,r5,r6}; add r1,r4,#0x34; ..; stm r1!,{r2,r3,r5,r6} (the mode code's four descriptors)", 22,
         "c6f126f590e86c0004f1340149f6c020c0f24b106cc1"),
        (0x8DA2CC, "frame code: ldr r1,[r4,#0x3c]; ldr r2,[r4,#0x5c]; movs r3,#1; ldrd r0,r1,[r1]; bl 0x8d99a6 (stage set [2])", 14, "e16be26d0123d1e90001fff766fb"),
        (0x8DA2E6, "frame code: ldr r1,[r4,#0x3c]; ldr r1,[r1,#8] (records of set [2] for the queue entry)", 4, "e16b8968"),
        (0x8DA310, "frame code: ldr r1,[r4,#0x40]; orr; ldr r0,[r1,#8]; cbz (set [3], skipped only when it has no records)", 10, "216c40ea0506886878b3"),
        (0x8DA31A, "frame code: ldr r2,[r4,#0x5c]; ldrd r0,r1,[r1]; movs r3,#2; movs r5,#2; bl 0x8d99a6 (stage set [3])", 14, "e26dd1e9000102230225fff73ffb"),
        (0x8DA332, "frame code: ldr r1,[r4,#0x40]; ldr r1,[r1,#8] (records of set [3] for the queue entry)", 4, "216c8968"),
        (0x322B56, "staging: the half's staged total + bytes must stay below the staging size [+0x25a8]", 16, None)]


def words(at, old, new):
    """the aligned four-byte words of old -> new that differ"""
    assert at % 4 == 0 and len(old) == len(new) and len(old) % 4 == 0
    return [(at + o, old[o:o + 4], new[o:o + 4]) for o in range(0, len(old), 4) if old[o:o + 4] != new[o:o + 4]]


def sensor_sites(name):
    """{address: new bytes} of the sensor step a design goes on; its stock bytes are the file's"""
    out = {}
    for a, (o, n) in raster114.design_patches(name).items():
        assert img(a, len(o)) == o
        out[a] = n
    return out


def checks():
    R11.checks()                                            # table, struct, set [1], the borrowed list
    assert [u32(STRUCT + 4 * i) for i in range(4)] == [0xFCC764, DESC[1][0], DESC[2][0], DESC[3][0]]
    for i, (d, buf, n, recs) in DESC.items():
        assert (u32(d), u32(d + 4), u32(d + 8)) == (buf, n, recs) and n == 32 * recs
    assert (SS.STOCK2, SS.STOCK3) == ((DESC[2][1], 6), (DESC[3][1], 6)) and AREA == R11.BORROW
    for a, text, n, want in CODE:
        if want:
            assert img(a, n).hex() == want, (hex(a), text, img(a, n).hex())
    for a, _, _ in OBJECT:                                  # zero in the file: the core fills them
        assert img(a, 4) == bytes(4)


def pair(which):
    """{address: record} of a kit 0.14 picture stage, from work/a9m3_tallstage"""
    p, out = PICTURES[which], {}
    for a, f, h in zip(REC, p["files"], p["sha256"]):
        r = (MAP / "work/a9m3_tallstage" / f).read_bytes()
        assert len(r) == 3000 and hashlib.sha256(r).hexdigest().startswith(h), f
        assert struct.unpack_from("<H", r, 0xA)[0] == WINDOW[0] and struct.unpack_from("<H", r, 0xE)[0] == WINDOW[1], (f, "window")
        out[a] = r
    return out


@functools.lru_cache(None)
def fill(index, system, new=False):
    return DC.fill(index, system, D_TALL if new else None)


@functools.lru_cache(None)
def param_a(index, system, ratio=None):
    """the 36 bytes the start-up code 0x331f88 makes of table A's row (param A); ratio = table A's bytes [2], [3] replaced"""
    from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB
    from unicorn import arm_const as A
    f = DC.E.CONSTS["a9m3_400"]["fields"]
    base = [] if system == "ntsc" else [(f[0x2C], X[f[0x30] - BASE:f[0x30] - BASE + 24 * 50])]
    mid = struct.unpack_from("<50I", X, DC.IDS - BASE)[index]
    rec = DC.E.records("a9m3_400", base)[0][mid][1]
    uc, at, stop = Uc(UC_ARCH_ARM, UC_MODE_THUMB), 0x2D00000, 0x2F00000
    uc.mem_map(0x100000, 0x2F01000 - 0x100000)
    uc.mem_write(BASE, X)
    uc.mem_write(at, bytes(rec))
    if ratio:
        uc.mem_write(TA + 36 * index + 2, bytes(ratio))
    for r, v in ((A.UC_ARM_REG_R0, PA + 36 * index), (A.UC_ARM_REG_R1, at), (A.UC_ARM_REG_R2, TA + 36 * index), (A.UC_ARM_REG_R3, DC.TB + 16 * index),
                 (A.UC_ARM_REG_SP, 0x2E00000 - 0x100), (A.UC_ARM_REG_LR, stop | 1)):
        uc.reg_write(r, v)
    uc.emu_start(0x331F88 | 1, stop, count=2000)
    return bytes(uc.mem_read(PA + 36 * index, 36))


@functools.lru_cache(None)
def frame_and_ratio(which):
    """What the taller window needs outside the records: ([(address, old, new, note)] words, [(address, bytes, note, source)] guards, facts)"""
    DC.check_code()
    num, den = PICTURES[which]["ratio"]
    rom, ram, ram_guard, facts = {}, {}, [], {}
    for i, mode in zip(DC.INDICES, DC.MODES):
        s, n = {sy: fill(i, sy) for sy in ("ntsc", "pal")}, {sy: fill(i, sy, True) for sy in ("ntsc", "pal")}
        a = {sy: (param_a(i, sy), param_a(i, sy, (den, num))) for sy in ("ntsc", "pal")}
        for sy in ("ntsc", "pal"):                          # the copies change where they must, the same way in both timing variants
            assert [o for o in range(0, DC.PB_SIZE, 2) if s[sy]["pb"][o:o + 2] != n[sy]["pb"][o:o + 2]] == [0x3E, 0x42, 0x46]
            assert struct.unpack_from("<6H", s[sy]["pb"], 0x3C) == tuple(DC.D_STOCK_V) and struct.unpack_from("<6H", n[sy]["pb"], 0x3C) == tuple(D_TALL)
            assert struct.unpack_from("<I", s[sy]["pb"], 0)[0] == mode and s[sy]["r2"] == n[sy]["r2"]
            assert struct.unpack("<9H", s[sy]["r1"])[1:5] == (1402, 3956) * 2 and struct.unpack("<9H", n[sy]["r1"])[1:5] == (1416, 4660) * 2
            assert s[sy]["r1"][:2] + s[sy]["r1"][10:] == n[sy]["r1"][:2] + n[sy]["r1"][10:]
            assert a[sy][0][4:8] == b"\1\1\1\1" and a[sy][1] == a[sy][0][:6] + bytes([num, den]) + a[sy][0][8:]
        row = TD + 0x26 * i
        new = bytearray(img(row, 0x26))
        assert list(struct.unpack_from("<6H", new, 20)) == DC.D_STOCK_V and img(TA + 36 * i, 4) == b"\1\1\1\1"
        struct.pack_into("<6H", new, 20, *D_TALL)
        rom.update({row + o: new[o] for o in range(0x26)})
        rom.update({TA + 36 * i + 2: den, TA + 36 * i + 3: num})
        for at, o, nw, what in ((PB + DC.PB_SIZE * i, s["ntsc"]["pb"], n["ntsc"]["pb"], "param B of index %d, table D's copy" % i),
                                (PA + 36 * i, a["ntsc"][0], a["ntsc"][1], "param A of index %d, the fit ratio" % i)) \
                + (((R1 + 18 * i, s["ntsc"]["r1"], n["ntsc"]["r1"], "timing row of index 19 (0x130248)"),) if i == 19 else ()):
            for k in range(len(o)):
                if o[k] != nw[k]:
                    w = at + k & ~3
                    ram[w] = (bytes(o[w - at + j] for j in range(4)), bytes(nw[w - at + j] for j in range(4)), what)
        same = lambda t: all(t["ntsc"][k] == t["pal"][k] for k in range(len(t["ntsc"])))
        p0, a0 = PB + DC.PB_SIZE * i, PA + 36 * i
        for off, ln, what in ((0x00, 4, "param B of index %d: the mode id" % i), (0x28, 20, "param B of index %d: table D's copy, H fields [0..9]" % i),
                              (0x48, 8, "param B of index %d: table D's copy [16..18] and the next row's start" % i)):
            b = {sy: s[sy]["pb"][off:off + ln] for sy in ("ntsc", "pal")}
            assert same(b), (i, hex(off))
            ram_guard.append((p0 + off, b["ntsc"], what))
        for off, ln in ((0x10, 3), (0x18, 4)):
            b = {sy: a[sy][0][off:off + ln] for sy in ("ntsc", "pal")}
            assert same(b), (i, hex(off))
            ram_guard.append((a0 + off, b["ntsc"], "param A of index %d: fields beside the ratio" % i))
        if i == 19:
            ram_guard.append((R1 + 18 * i + 10, s["ntsc"]["r1"][10:], "timing row of index 19: [5..8]"))
        facts["%#x" % mode] = {"table_d": D_TALL, "ratio": "%d/%d" % (num, den), "param_a_bytes_4_7": a["ntsc"][1][4:8].hex()}
    out, guards = [], []
    for w in sorted({x & ~3 for x, v in rom.items() if img(x, 1)[0] != v}):
        n4 = bytes(rom.get(w + k, img(w + k, 1)[0]) for k in range(4))
        what = "table D row %d (the front end's output frame)" % ((w - TD) // 0x26) if w >= TD else "table A row %d (the fit ratio)" % ((w - TA) // 36)
        out.append((w, img(w, 4), n4, what))
    out += [(w, o, n4, "RAM copy: " + what) for w, (o, n4, what) in sorted(ram.items())]
    at = {w + k for w, _, _, _ in out for k in range(4)}
    for i in DC.INDICES:                                    # the image rows around the sites
        for a0, ln, what in ((TD + 0x26 * i, 0x26, "table D row %d" % i), (TA + 36 * i, 36, "table A row %d" % i)):
            run = []
            for x in list(range(a0, a0 + ln)) + [None]:
                if x is not None and x not in at and len(run) < 16:
                    run.append(x)
                    continue
                if run:
                    guards.append((run[0], img(run[0], len(run)), "%s beside the sites" % what, "image"))
                run = [x] if x is not None and x not in at else []
    guards += [(x, b, what, "start-up code") for x, b, what in ram_guard]
    return out, guards, facts


def register_check(name, area):
    """read the area back the way the core does: descriptors -> records -> registers"""
    v = SS.values(DESIGNS[name]["variant"])
    d2, d3 = struct.unpack_from("<4I", area, 0), struct.unpack_from("<4I", area, 16)
    got, info = {}, []
    for d, stock, side in ((d2, SS.STOCK2, SS.INPUT), (d3, SS.STOCK3, SS.OUTPUT)):
        buf, n, recs, zero = d
        assert n == 32 * recs and n % 2 == 0 and n < 0x2000 and zero == 0 and AREA + 0x20 <= buf and buf + n <= AREA + len(area)
        raw = area[buf - AREA:buf - AREA + n]
        assert raw[-192:] == img(stock[0], 192), "the set's own six start records are not last"
        for k in range(recs - 6):
            r = raw[32 * k:32 * k + 32]
            vals = struct.unpack_from("<6I", r, 8)
            for j in range(6):
                if r[6] >> j & 1:
                    key = (r[7], r[6] >> 6, r[j])
                    assert key not in got and key[:2] in side and key not in SS.SYNC_GEN, key
                    got[key] = vals[j]
        info.append((recs - 6, 6, hex(buf), n))
    assert got == v, "the records do not carry the wanted values"
    return v, info


def build(name):
    d = DESIGNS[name]
    patch, size = SS.ram(d["variant"])
    area = bytearray(size)
    for a, b in patch.items():
        if AREA <= a < AREA + size:
            area[a - AREA:a - AREA + len(b)] = b
    area = bytes(area)
    assert patch[SW3] == le(AREA + 0x10) and patch[SW2] == le(AREA) and size % 32 == 0 and size + 32 <= RESERVE
    values, info = register_check(name, area)
    sites, same = [], []
    old = img(AREA, size)
    for o in range(0, size, 4):
        if old[o:o + 4] != area[o:o + 4]:
            note = "descriptor of set [%d]'" % (2 if o < 16 else 3) if o < 32 else "records"
            sites.append((AREA + o, old[o:o + 4], area[o:o + 4], note))
        else:
            same.append(AREA + o)
    tables, sensor, lint_patches = {}, {}, {}
    if d["on"]:
        sensor = sensor_sites(d["on"])
        for a, (s, n) in raster114.tables().items():
            if a in REC or d["layouts"]:
                tables[a] = (s, n)
        if d.get("picture"):                                # kit 0.14: another picture window, so its own records, and layouts that start where it starts
            for a, r in pair(d["picture"]).items():
                tables[a] = (tables[a][0], r)
            if d["layouts"]:
                new, _, _ = pd_layout_114.design(raster114.BLOCKS, raster114.ROWS - 1, WINDOW[0] + raster114.BLOCKS + raster114.DUMMY)
                for a, n in zip(LAY, new):
                    tables[a] = (tables[a][0], n)
        for a, (s, n) in sorted(tables.items()):
            kind = "picture record" if a in REC else "autofocus layout"
            for at, o4, n4 in words(a, s, n):
                sites.append((at, o4, n4, "%s %#x: %s" % (kind, a, "rows of 114 blocks, window of 3,996 rows" if d.get("picture") else "rows of 114 blocks")))
        lint_patches = {**sensor, **{a: n for a, (_, n) in tables.items()}}
        assert not set(tables) & set(sensor), "the design and its sensor step write the same table"
    front = 114 if d["on"] else 96
    facts = raster_lint.facts(lint_patches, front)
    assert not raster_lint.faults(facts), (name, facts, raster_lint.faults(facts))
    if d["on"]:                                             # and the sensor step without this design: what a refusal here would leave behind
        alone = raster_lint.faults(raster_lint.facts(sensor, 96))
        assert alone == ["the sensor sends more blocks than the front end takes"], alone
    frame_guards, extra = [], {}
    if d.get("picture"):
        more, frame_guards, extra = frame_and_ratio(d["picture"])
        sites += more
    ram_old = {a: o for a, o, _, t in sites if t.startswith("RAM copy")}
    sites.append((SW3, le(DESC[3][0]), le(AREA + 0x10), "SWITCH, last but one: struct 0xfcc0c0 word 3 (code 0x6f set [3]) 0xfcc788 -> 0x%x" % (AREA + 0x10)))
    sites.append((SW2, le(DESC[2][0]), le(AREA), "SWITCH, written last: struct 0xfcc0c0 word 2 (code 0x6f set [2]) 0xfcc77c -> 0x%x" % AREA))
    # guards: <= 16 bytes each, none overlapping a site
    guards = []

    def g(a, data, note, src="image"):
        for o in range(0, len(data), 16):
            guards.append((a + o, data[o:o + 16], note, src))

    for a, v, note in OBJECT:                               # first, so that a wrong Movie format is what the step names
        g(a, le(v), note, "movie object")
    g(TABLE, img(TABLE, 8), "mode-code struct table: codes 0x6e, 0x6f")
    g(STRUCT, img(STRUCT, 8), "code 0x6f struct words 0, 1 (sets [0], [1]; [1] is the release and stays stock)")
    g(DESC[2][0], img(DESC[2][0], 24), "code 0x6f stock descriptors of sets [2] and [3]")
    g(DESC[2][1], img(DESC[2][1], 0x180), "code 0x6f stock records of sets [2] and [3] (copied behind the values)")
    for a, text, ln, _ in CODE:
        g(a, img(a, ln), text)
    if d["on"]:
        for a, n in sorted(sensor.items()):
            if a in LAY:                                    # 0x2b0 bytes: its header and its raster fields are enough to know it
                for o, ln in ((0x00, 16), (0xA0, 24)):
                    g(a + o, n[o:o + ln], "sensor step %s in place: layout %#x +%#x" % (d["on"], a, o), "design " + d["on"])
            else:
                g(a, n, "sensor step %s in place" % d["on"], "design " + d["on"])
        g(CELL35, img(CELL35, 4), "register matrix row 20, column 7: 0x80 (test7's cell is stock)")
    else:
        g(COLMAP, img(COLMAP, 8), "register-matrix columns of 0x820 / 0x8c0: stock, no sensor step in place")
    g(AREA - 32, img(AREA - 32, 32), "the 32 bytes before the borrowed list image")
    i = 0
    while i < len(same):                                    # words of the area that already hold the new bytes
        j = i
        while j + 1 < len(same) and same[j + 1] == same[j] + 4 and same[j + 1] - same[i] < 16:
            j += 1
        g(same[i], img(same[i], same[j] + 4 - same[i]), "a word of the area that already holds the new bytes")
        i = j + 1
    g(AREA + size, img(AREA + size, 32), "the borrowed list image after the area (untouched)")
    for a, data, note, src in frame_guards:
        g(a, data, note, src)
    at = [s[0] for s in sites]
    assert len(at) == len(set(at)) and at[-2:] == [SW3, SW2] and all(o != n and len(o) == len(n) == 4 and (ram_old[a] if a in ram_old else img(a, 4)) == o for a, o, n, _ in sites)
    assert all(a >= BASE + len(X) for a in ram_old) and all(a % 4 == 0 for a in at)
    for ga, gb, _, src in guards:
        assert 0 < len(gb) <= 16 and not any(ga < sa + 4 and sa < ga + len(gb) for sa in at), hex(ga)
        assert (src != "image") or gb == img(ga, len(gb)), hex(ga)
        assert (src != "start-up code") or ga >= BASE + len(X), hex(ga)
    return {"values": values, "info": info, "size": size, "sites": sites, "guards": guards, "facts": facts, "tables": tables, "extra": extra}


def design(name):
    d, b = DESIGNS[name], build(name)
    stock, _ = SS.dfe_lists.regmap(LAST_MODE)
    about = ("A9 III 4.00, Movie (mode code 0x6f): the camera core places %d + %d extra front-end records itself with EVERY frame, in Movie's two start "
             "sets ([2] 'sgc pre process', [3] 'sgc post process'), in front of the six stock start records of each. Area = the dead start-up image copy of "
             "list 0x0f8266e0 (drive modes 0xb21 / 0xbc1): two descriptors at %#x / %#x and the records, %#x bytes; switch = struct 0xfcc0c0 words 3 and 2, "
             "written last. Set [1] (the release) stays stock. Nothing in the front end's memory, window or bank register is written by the kit. RAM only: the "
             "power switch undoes it. Full-frame 4K 23.98p only: the step refuses unless that is what Movie last ran. "
             % (b["info"][0][0], b["info"][1][0], AREA, AREA + 0x10, b["size"]))
    about += {"startset4k_a9m3_v1": "Control: the extra records carry the 4K list's own values for the 91 registers a full-height frame changes.",
              "startsetfull_a9m3_v1": "The extra records carry the front end's values for 114 blocks (91 static, 6 the driver sends with every frame), and the two picture "
                                      "records count in rows of 114 blocks with the stock window. Goes on test6's sensor step fhpd_a9m3_v1, checked in place.",
              "startsetaf_a9m3_v1": "As startsetfull_a9m3_v1, plus the two autofocus layouts for 114 rows. Goes on the sensor step fhaf_a9m3_v1, checked in place.",
              **{n + "_a9m3_v1": "The extra records carry the front end's values for 114 blocks, as in startsetfull_a9m3_v1, but the picture stage takes ALL rows: a window of 3,996 rows "
                 "from record row 56, crop 6018 x 3972, first scaler %s; the front end's output frame (table D) and the fit ratio (table A) of 0x820 / 0x8c0 follow, in the image "
                 "and in the RAM copies the start-up code makes of them. %sGoes on the sensor step %s, checked in place. Lens distortion compensation must be off."
                 % (sc, af, on) for n, sc, af, on in
                 (("startsettall", "4384 x 2466 (stock size), so the whole 3:2 picture is squeezed into the 16:9 file", "", "fhpd_a9m3_v1"),
                  ("startsettallaf", "4384 x 2466 (stock size), so the whole 3:2 picture is squeezed into the 16:9 file", "The two autofocus layouts follow the window. ", "fhaf_a9m3_v1"),
                  ("startset57", "5824 x 3840 (for the 5760 x 3840 file; og57cp_a9m3_v1 and the 5760 x 3840 encoder step belong to it)", "", "fhpd_a9m3_v1"),
                  ("startset57af", "5824 x 3840 (for the 5760 x 3840 file; og57cp_a9m3_v1 and the 5760 x 3840 encoder step belong to it)", "The two autofocus layouts follow the window. ",
                   "fhaf_a9m3_v1"))}}[name]
    lo, hi = min(s[0] for s in b["sites"] if AREA <= s[0] < AREA + b["size"]), max(s[0] for s in b["sites"] if AREA <= s[0] < AREA + b["size"]) + 4
    ranges = [(lo, hi)] + [(a, a + len(s)) for a, (s, _) in sorted(b["tables"].items())]
    if d.get("picture"):                                    # tables A and D in the image, param A, param B and the timing row in RAM
        ranges += [(TA + 36 * 18, TA + 36 * 20), (TD + 0x26 * 18 & ~3, TD + 0x26 * 20 + 3 & ~3), (PA + 36 * 18, PA + 36 * 20),
                   (PB + DC.PB_SIZE * 18, PB + DC.PB_SIZE * 20), (R1 + 18 * 19 & ~3, R1 + 18 * 20 + 3 & ~3)]
    inside = lambda a, n: any(p <= a and a + n <= q for p, q in ranges + [(SW2, SW3 + 4)])
    assert all(inside(s[0], 4) for s in b["sites"])
    gonly = sorted({(a, a + len(x)) for a, x, _, _ in b["guards"] if not inside(a, len(x))})
    out = {"build": "a9m3_400", "kind": "ram_words", "design": name, "build_id": d["build"], "artifact_sha256": SHA, "about": about,
           "generated_by": "build/build_startset_a9m3.py", "goes_on": d["on"],
           "status": "built from the firmware file and emulated; never run on a camera",
           "order": "sites in this order: the area, the tables, then the two switch words LAST (readcheck.c pass 2 writes in list order); an undo takes "
                    "the switch words first (WORDS_UNDO_REVERSE)",
           "records": {"set2": {"extra": b["info"][0][0], "stock": 6, "buffer": b["info"][0][2], "bytes": b["info"][0][3], "descriptor": hex(AREA)},
                       "set3": {"extra": b["info"][1][0], "stock": 6, "buffer": b["info"][1][2], "bytes": b["info"][1][3], "descriptor": hex(AREA + 0x10)},
                       "area": [hex(AREA), hex(AREA + b["size"])],
                       "registers": [{"reg": "%02x.%d:%02x" % k, "stock_4k": "%08x" % stock[k] if k in stock else "per frame", "value": "%08x" % v}
                                     for k, v in sorted(b["values"].items())]},
           "row_count_check": {k: v for k, v in b["facts"].items()},
           **({"frame_and_ratio": b["extra"]} if b["extra"] else {}),
           "sites": [{"ram_address": hex(a), "old": o.hex(), "new": n.hex(), "note": t} for a, o, n, t in b["sites"]],
           "guards": [{"ram_address": hex(a), "bytes": x.hex(), "note": t, **({"source": s} if s != "image" else {})} for a, x, t, s in b["guards"]],
           "word_regions": {"SITES": [[hex(p), hex(q)] for p, q in ranges], "SWITCH": [hex(SW2), hex(SW3 + 4)],
                            "guard_only": [[hex(p), hex(q)] for p, q in gonly]},
           "not_shown": ["what the front end's hardware does with the values, the sensor link and real timing", "anything on a camera"]}
    return out, b


def main():
    checks()
    print("checks: struct 0xfcc0c0 -> sets [0]..[3]; frame code stages sets [2] and [3]; the area %#x.. is dead start-up data (%#x bytes reserved)" % (AREA, RESERVE))
    for name in DESIGNS:
        d, b = design(name)
        text = json.dumps(d, indent=1) + "\n"
        out = DES / (name + ".json")
        by = {}
        for s in d["sites"]:
            k = s["note"].split(":")[0].split(" of ")[0]
            by[k] = by.get(k, 0) + 1
        print("%s: %d registers in %d + %d records, area %#x bytes, %d sites %s, %d guards (%d bytes); rows %s; SHA-256 %s"
              % (name, len(b["values"]), b["info"][0][0], b["info"][1][0], b["size"], len(d["sites"]), by, len(d["guards"]),
                 sum(len(g["bytes"]) // 2 for g in d["guards"]), {k: b["facts"][k] for k in ("sensor", "front", "last", "pic", "af")},
                 hashlib.sha256(text.encode()).hexdigest()))
        if "--write" in sys.argv:
            out.write_text(text, encoding="utf8", newline="\n")
            print("  written", out)
        else:
            print("  IDENTICAL" if out.is_file() and out.read_text(encoding="utf8") == text else "  differs from the file on disk (use --write)")


if __name__ == "__main__":
    main()
