# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
"""A9 III 4.00: do the four sides agree?  One line per test: how many blocks the sensor sends, how many the front end is set up for, the last raster
row the picture stage and the autofocus stage wait for, and whether the two stages set their input interface alike.  The first group are the designs
the testers ran, with what they saw; the second group are the steps planned with the start sets.
    sensor side        column map 0x13aecd4 (9 = the 4K window, 96 blocks; 7 = full height, 114 blocks)
    front end          96 blocks / last raster row 3551 (stock list), 114 / 4217 (start sets, startset.py variant "both")
    picture stage      records 0xdfbde0 / 0xdfc998, +0x2a0; autofocus stage: layouts 0xe15710 / 0xe159c0, +0xb4 (the interface part, +0x64 its index)
What the runs show: more blocks than the front end takes = breaks and purple; a waiting picture stage = band, dies at REC; a waiting autofocus stage
(with a differently set interface) = restart.  A front end that waits itself has never been tried and must not be.
  raster_lint.py      (read-only)"""
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "a9m3_trace"))
from a9dis import X, B  # noqa: E402
import raster114 as R  # noqa: E402
import startset as SS  # noqa: E402

REC, LAY, MAP = R.REC, R.LAY, 0x13AECD4
RAN = [("test0", "fhband_a9m3_v1", "ran, recorded; magenta cast"), ("test1", "ogsq_a9m3_v1", "RESTARTED on entering Movie"), ("test3", "fhtab_a9m3_v1", "ran, recorded; purple, breaks"),
       ("test4", "ogsqt_a9m3_v1", "RESTARTED on entering Movie"), ("test5", "ogsqspd_a9m3_v1", "ran in standby with a band at the bottom; DIED at REC"),
       ("test6", "fhpd_a9m3_v1", "ran, recorded; purple, breaks"), ("test16", "fhpd_a9m3_v1", "ran; purple, breaks (= test6)")]


def image(patches):
    """read function over the image with the patches laid over it"""
    def rd(a, n):
        b = bytearray(X[a - B:a - B + n])
        for p, d in patches.items():
            for i, x in enumerate(d):
                if a <= p + i < a + n:
                    b[p + i - a] = x
        return bytes(b)
    return rd


def u16(rd, a):
    return struct.unpack("<H", rd(a, 2))[0]


def facts(patches, front):
    rd = image(patches)
    col = rd(MAP, 1)[0]
    sensor = {9: 96, 7: 114}[col]
    v = SS.values("both") if front == 114 else None
    last = (v[(0xA3, 0, 0x88)] & 0xFFFF) if v else 3551
    pic, af = [u16(rd, a + 0x2A0) for a in REC], [u16(rd, a + 0xB4) for a in LAY]
    pidx, aidx = u16(rd, REC[0] + 0x250), u16(rd, LAY[0] + 0x64)
    p = {REC[0]: rd(REC[0], 3000), LAY[0]: rd(LAY[0], 0x2B0)}
    same = None if pidx != aidx else R.iif_pre(0, REC[0], p)[0] == R.iif_pre(3, LAY[0], p)[0]
    return {"sensor": sensor, "front": front, "last": last, "pic": max(pic), "af": max(af), "if": (pidx, aidx), "same": same}


def faults(f):
    out = []
    if f["sensor"] > f["front"]:
        out.append("the sensor sends more blocks than the front end takes")
    if f["sensor"] < f["front"]:
        out.append("the front end waits for blocks the sensor does not send")
    if f["pic"] > f["last"]:
        out.append("picture stage waits for rows %d..%d" % (f["last"] + 1, f["pic"]))
    if f["af"] > f["last"]:
        out.append("autofocus stage waits for rows %d..%d" % (f["last"] + 1, f["af"]))
    if f["same"] is False:
        out.append("the two stages set the shared interface differently")
    return out


def line(name, f, seen):
    print("%-26s sensor %3d  front end %3d (last row %d)  picture %d  autofocus %d  interface %s  -> %s%s"
          % (name, f["sensor"], f["front"], f["last"], f["pic"], f["af"], "shared" if f["same"] is not None else "own", "; ".join(faults(f)) or "all four agree", "   | seen: " + seen if seen else ""))


if __name__ == "__main__":
    line("stock 4K", facts({}, 96), "")
    for t, d, seen in RAN:
        line("%s %s" % (t, d[:-8]), facts({a: n for a, (_, n) in R.design_patches(d).items()}, 96), seen)
    print("planned:")
    new = {a: n for a, (_, n) in R.tables().items()}
    d5 = {a: n for a, (_, n) in R.design_patches("fhpd_a9m3_v1").items()}
    f5 = {a: n for a, (_, n) in R.design_patches("fhtab_a9m3_v1").items()}
    rec = {a: new[a] for a in REC}
    for name, p, fr in (("control", {}, 96), ("D5 + records + sets", {**d5, **rec}, 114), ("  same, sets not followed", {**d5, **rec}, 96), ("F5 + all tables + sets", {**f5, **new}, 114),
                        ("  same, sets not followed", {**f5, **new}, 96), ("F5 + records, stock AF", {**f5, **rec}, 114), ("sets without sensor side", {}, 114)):
        line(name, facts(p, fr), "")
