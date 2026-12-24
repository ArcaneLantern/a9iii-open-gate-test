# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
"""A9 III 4.00: does the taller picture stage (rec_L.bin / rec_R.bin, save_pair.py) agree with the sensor and the front end of kit 0.12's test18, and do the
firmware's own routines take it?   agree.py sides | writers | view  [57]     (three independent parts, read-only, emulation; 57 = the 5.7K pair rec57_*.bin)
    sides    blocks and last raster rows of the four sides (../a9m3_startset/raster_lint.py), beside test18's
    writers  writeIifPreSgcTable 0x274248 and writeIifCamSgcTable 0x7e401c on the new pair, beside the stock pair and test18's
    view     the resize set-up 0x5291a4 (../../build/emu_rcinput_a9m3.py): what stage and what first-scaler size it hands on"""
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAP = HERE.parents[1]
sys.path[:0] = [str(MAP / "build"), str(HERE.parent / "a9m3_trace"), str(HERE.parent / "a9m3_startset")]
REC = (0xDFBDE0, 0xDFC998)
PAIR = "rec57_%s.bin" if "57" in sys.argv[2:] else "rec_%s.bin"          # agree.py PART 57: the 5.7K pair (save_pair57.py)
TALL = {a: (HERE / (PAIR % h)).read_bytes() for h, a in zip("LR", REC)}


def design(name):
    import raster114 as R
    return {a: n for a, (_, n) in R.design_patches(name).items()}


def test18():
    """D5 and the records of kit 0.12 (raster fields for 114 blocks, stock window)"""
    import raster114 as R
    t = {a: n for a, (_, n) in R.tables().items()}
    return {**design("fhpd_a9m3_v1"), **{a: t[a] for a in REC}}


def sides():
    import raster_lint as L
    d5 = design("fhpd_a9m3_v1")
    L.line("test18 (ran, normal)", L.facts(test18(), 114), "normal picture")
    L.line("taller stage", L.facts({**d5, **TALL}, 114), "")
    L.line("  same, sets not followed", L.facts({**d5, **TALL}, 96), "")
    L.line("  taller stage on stock", L.facts(dict(TALL), 96), "")


def writers():
    import raster114 as R
    d5, t18 = design("fhpd_a9m3_v1"), test18()
    new = {**d5, **TALL}
    for h, a in zip("LR", REC):
        for nm, func, bases in (("IifPre", 0x274248, (0x03800000, 0x03840000)), ("IifCam", 0x7E401C, (0x03800000, 0))):
            s, o, n = (R.run(func, 0, a, p, bases) for p in ({}, t18, new))
            print("%s %s: %d registers, log lines %d, same registers as stock %s; test18 changes %s; taller changes %s"
                  % (nm, h, len(n[0]), len(n[1]), set(s[0]) == set(n[0]), {hex(k): (hex(s[0][k]), hex(v)) for k, v in sorted(o[0].items()) if s[0].get(k) != v},
                     {hex(k): (hex(s[0][k]), hex(v)) for k, v in sorted(n[0].items()) if s[0].get(k) != v}))
    l, r = (R.iif_pre(0, a, new)[0] for a in REC)
    print("both halves set the shared interface alike:", l == r)


def view():
    import emu_rcinput_a9m3 as RI
    stock = RI.IMG
    b = bytearray(stock)
    for a, d in TALL.items():
        b[a - RI.B:a - RI.B + len(d)] = d
    for nm, img, des in (("stock", stock, ()), ("taller", bytes(b), ()), ("taller + 3840 x 2560 output", bytes(b), (RI.OUTSZ,))):
        RI.IMG = img
        for mode in RI.MODES:
            r = RI.run(des, 0, mode)
            print("%-28s %s: stage block %s; first scaler %s (records %s); halves %s %s; output %s; flags %s; log prints %d"
                  % (nm, r["mode"], r["first_stage_block_0x14"], r["first_scaler_in_view"], r["first_scaler_by_records"], r["view_0x40"], r["view_0x44"], r["output"], r["flags_0_2_4_5"], r["log_prints"]))


if __name__ == "__main__":
    {"sides": sides, "writers": writers, "view": view}[sys.argv[1]]()
