# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
"""A9 III 4.00: the camera-core side of a 114-block raster.  When the front end sends 114 blocks (4,218 rows) instead of 96 (3,552), three stock
tables that count in raster rows must follow, even if the picture window stays the stock one:
    picture records  0xdfbde0 / 0xdfc998     20 fields each   (rules: ../a9m3_trace/raster_fields.py, 8 stock movie pairs)
    autofocus layouts 0xe15710 / 0xe159c0    29 fields each   (rules: ../a9m3_trace/pd_layout_114.py, 7 stock movie pairs; first line offset 0)
This builds them in memory, checks them against the front-end values of startset.py and against the design they would be added to, and runs the
firmware's own table writers (writeIifPreSgcTable 0x274248, writeIifCamSgcTable 0x7e401c, writeIifZpdSgcTable 0x2743b4) on them.
  raster114.py [--sites] [DESIGN of the sensor side, default fhtab_a9m3_v1]      (read-only, emulation; no kit design)"""
import json
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "a9m3_trace"))
from a9dis import X, B  # noqa: E402
import raster_fields as RF  # noqa: E402
import pd_layout_114 as PL  # noqa: E402
import startset as SS  # noqa: E402

REC, LAY = (0xDFBDE0, 0xDFC998), (0xE15710, 0xE159C0)
BLOCKS, ROWS, DUMMY = 114, 114 * 37, 4


def u16(b, o):
    return struct.unpack_from("<H", b, o)[0]


def tables():
    """{address: (stock bytes, new bytes)} of the four tables"""
    out = {}
    for a in REC:
        s = X[a - B:a - B + RF.SIZE]
        n = bytearray(s)
        for o, v in RF.wanted(s, BLOCKS, ROWS, DUMMY).items():
            struct.pack_into("<H", n, o, v)
        out[a] = (s, bytes(n))
    first = u16(X[REC[0] - B:REC[0] - B + RF.SIZE], 0xA) + BLOCKS + DUMMY
    new, _, _ = PL.design(BLOCKS, ROWS - 1, first)
    for a, n in zip(LAY, new):
        out[a] = (X[a - B:a - B + PL.SIZE], n)
    return out


def sites():
    """[(address, old, new)] as 16-bit writes"""
    return [(a + o, s[o:o + 2], n[o:o + 2]) for a, (s, n) in tables().items() for o in range(0, len(s), 2) if s[o:o + 2] != n[o:o + 2]]


# ------------------------------------------------------------------------------------------------ the firmware's own writers

def run(func, kind, table_at, patches, bases):
    from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_MEM_WRITE, UC_HOOK_CODE
    from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC
    mu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
    mu.mem_map(0, 0x04000000)
    mu.mem_write(B, X)
    for a, d in patches.items():
        mu.mem_write(a, d)
    obj, stop = 0x03E00000, 0x03D00000
    mu.mem_write(obj, struct.pack("<3I", kind, table_at, table_at))
    out, logs = {}, []

    def w(uc, access, at, size, value, user):
        if 0x03800000 <= at < 0x03900000:
            out[at - 0x03800000] = value

    def c(uc, at, size, user):
        if at == 0xBDF3E2:                                  # the text log: note it and return
            logs.append(at)
            uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))
    mu.hook_add(UC_HOOK_MEM_WRITE, w)
    mu.hook_add(UC_HOOK_CODE, c)
    for r, v in zip((UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2), (obj, *bases)):
        mu.reg_write(r, v)
    mu.reg_write(UC_ARM_REG_SP, 0x03F00000)
    mu.reg_write(UC_ARM_REG_LR, stop | 1)
    mu.emu_start(func | 1, stop, count=20000)
    assert mu.reg_read(UC_ARM_REG_PC) & ~1 == stop, hex(mu.reg_read(UC_ARM_REG_PC))
    return out, logs


def iif_pre(kind, at, patches):
    return run(0x274248, kind, at, patches, (0x03800000, 0x03840000))


def design_patches(name):
    d = json.loads((HERE.parents[1] / "modding/designs" / (name + ".json")).read_text(encoding="utf8"))
    return {int(p["addr"], 0): (bytes.fromhex(p["old"]), bytes.fromhex(p["new"])) for p in d["patches"] if "addr" in p}


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    base = args[0] if args else "fhtab_a9m3_v1"
    ok = bad = 0

    def check(name, cond, more=""):
        global ok, bad
        ok, bad = ok + bool(cond), bad + (not cond)
        print("%s  %s%s" % ("ok " if cond else "BAD", name, " " + str(more) if more else ""))

    T, S = tables(), sites()
    print("%d writes of 2 bytes: %s" % (len(S), {hex(a): sum(a <= x < a + len(T[a][0]) for x, _, _ in S) for a in T}))
    if "--sites" in sys.argv:
        for a, o, n in S:
            t = max(x for x in T if x <= a)
            print("   %#x (+%#05x) %5d -> %5d" % (a, a - t, struct.unpack("<H", o)[0], struct.unpack("<H", n)[0]))
    fe = SS.values("both")
    a3 = lambda i: fe.get((0xA3, 0, i))
    for a in REC:
        r = T[a][1]
        check("record %#x: plane rows and last raster row as the front end sends them (a3.0:8c, :88)" % a, u16(r, 0x290) == a3(0x8C) & 0xFFFF and u16(r, 0x2A0) == a3(0x88) & 0xFFFF, (u16(r, 0x290), u16(r, 0x2A0)))
        check("record %#x: stock picture window" % a, (u16(r, 0xA), u16(r, 0xE)) == (44, 3396))
    check("layout .0: same rows", (u16(T[LAY[0]][1], 0xA4), u16(T[LAY[0]][1], 0xB4)) == (a3(0x8C) & 0xFFFF, a3(0x88) & 0xFFFF))
    check("layout .1: two rows less, as stock", (u16(T[LAY[1]][1], 0xA4), u16(T[LAY[1]][1], 0xB4)) == ((a3(0x8C) & 0xFFFF) - 2, (a3(0x88) & 0xFFFF) - 2))
    new = {a: n for a, (_, n) in T.items()}
    for title, p in (("stock tables", {}), ("tables for 114 blocks", new)):
        w = [iif_pre(0, REC[0], p), iif_pre(0, REC[1], p), iif_pre(3, LAY[0], p)]
        check("%s: the picture stage (both halves) and the autofocus stage write the same shared interface" % title, w[0][0] == w[1][0] == w[2][0] and not any(x[1] for x in w), "%d registers" % len(w[0][0]))
        if p:
            stock = iif_pre(0, REC[0], {})[0]
            print("     interface registers that change: %s" % {hex(k): (hex(stock[k]), hex(v)) for k, v in sorted(w[0][0].items()) if stock[k] != v})
    for d, test in (("fhband_a9m3_v1", "test0, ran"), ("ogsq_a9m3_v1", "test1, restarted"), ("fhtab_a9m3_v1", "test3, ran"), ("ogsqt_a9m3_v1", "test4, restarted"),
                    ("ogsqspd_a9m3_v1", "test5, band, died at REC"), ("fhpd_a9m3_v1", "test6 and test16, ran")):
        p = {a: n for a, (_, n) in design_patches(d).items()}
        rec, lay = iif_pre(0, REC[0], p)[0], iif_pre(3, LAY[0], p)[0]
        idx = (struct.unpack_from("<H", p.get(REC[0], X[REC[0] - B:]) if REC[0] in p and len(p[REC[0]]) > 0x252 else X[REC[0] - B:], 0x250)[0], None)
        n = sum(rec.get(k) != lay.get(k) for k in set(rec) | set(lay))
        print("     %-16s (%s): %s" % (d[:-8], test, "same interface set-up from both stages" if not n else "%d of %d registers differ or are written by one stage only" % (n, len(set(rec) | set(lay)))))
    for title, func, kind, at in (("IifCam (picture cut-out), record L", 0x7E401C, 0, REC[0]), ("IifCam, record R", 0x7E401C, 0, REC[1]), ("IifZpd (autofocus cut-out), layout .0", 0x2743B4, 3, LAY[0]), ("IifZpd, layout .1", 0x2743B4, 3, LAY[1])):
        s, n = run(func, kind, at, {}, (0x03800000, 0))[0], run(func, kind, at, new, (0x03800000, 0))[0]
        check("%s: runs without a log line, same registers" % title, set(s) == set(n), "%d registers, %d change" % (len(s), sum(s[k] != n[k] for k in s)))
    p = design_patches(base)
    hit = [hex(a) for a, _, _ in S for b, (o, n) in p.items() if b <= a < b + len(n)]
    check("no overlap with the sensor side (%s)" % base, not hit, hit[:4])
    print("%d ok, %d bad" % (ok, bad))
