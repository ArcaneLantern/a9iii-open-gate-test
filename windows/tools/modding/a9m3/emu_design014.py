# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
"""A9 III 4.00, kit 0.14: the four start-set designs with the taller picture stage, checked from the BYTES IN THEIR FILES (modding/designs/*.json), not from the
builder's variables, with the camera core's own code:

  emu_design014.py fill DESIGN     the whole start-up fill 0x3321d4 run for 0x820 and 0x8c0 (NTSC and PAL) on the stock tables and on the design's: every RAM byte
                                   that comes out different must be a byte the design writes with the same value (only index 18's timing row is left out, on purpose)
  emu_design014.py fit DESIGN      resize set-up 0x5291a4, then the resize calculation 0x13fdf0 with the rows, columns and ratio read from the design's RAM words:
                                   which part of the picture goes into the 3840 x 2160, 3840 x 2560 and 5760 x 3840 files
  emu_design014.py rows DESIGN     the four sides' block counts (raster_lint) and the interface writers with the design's records and layouts
  emu_design014.py                 all of it for the four designs, side by side
Nothing here talks to a camera."""
import json
import struct
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAP = HERE.parents[1]
sys.path[:0] = [str(MAP / "build"), str(HERE.parent / "a9m3_trace"), str(HERE.parent / "a9m3_startset")]
DESIGNS = ("startsettall_a9m3_v1", "startsettallaf_a9m3_v1", "startset57_a9m3_v1", "startset57af_a9m3_v1")
PARTS = ("fill", "fit", "rows")
B = 0x108000
n = [0, 0]


def ok(name, cond, note=""):
    n[0 if cond else 1] += 1
    print("  %-4s %s%s" % ("ok" if cond else "BAD", name, "  (" + str(note) + ")" if note != "" else ""))


def load(name):
    d = json.loads((MAP / "modding/designs" / (name + ".json")).read_text(encoding="utf8"))
    return d, {int(s["ram_address"], 16): (bytes.fromhex(s["old"]), bytes.fromhex(s["new"])) for s in d["sites"]}


def patched(img, sites, end):
    out = bytearray(img)
    for a, (o, nw) in sites.items():
        if a < end:
            assert out[a - B:a - B + 4] == o, hex(a)
            out[a - B:a - B + 4] = nw
    return bytes(out)


def fill_run(img, index, system):
    """0x3321d4 as the start-up loop calls it (object, mode id, pointer row, size); {address: byte} of what it writes outside the stack"""
    import build_dfecore_a9m3 as DC
    from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_HOOK_MEM_UNMAPPED
    from unicorn import arm_const as A
    f = DC.E.CONSTS["a9m3_400"]["fields"]
    base = [] if system == "ntsc" else [(f[0x2C], DC.X[f[0x30] - B:f[0x30] - B + 24 * 50])]
    mid = struct.unpack_from("<50I", DC.X, DC.IDS - B)[index]
    rec = DC.E.records("a9m3_400", base)[0][mid][1]
    uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
    try:
        uc.ctl_set_cpu_model(A.UC_CPU_ARM_CORTEX_A15)
    except Exception:
        pass
    uc.mem_map(0x100000, 0x2F01000 - 0x100000)
    uc.mem_write(B, img)
    uc.reg_write(A.UC_ARM_REG_C1_C0_2, uc.reg_read(A.UC_ARM_REG_C1_C0_2) | (0xF << 20))
    uc.reg_write(A.UC_ARM_REG_FPEXC, 0x40000000)
    recat, stack, stop, row = 0x2D00000, 0x2E00000, 0x2F00000, 0x26F3EFC + 0x30 * index
    uc.mem_write(recat, bytes(rec))
    uc.mem_write(0x19031A4, struct.pack("<2I", DC.IDS, 50))                        # the mode list and its length, set at start-up
    out, calls = {}, []

    def code(u, at, size, _):
        if at == stop:
            u.emu_stop()
        elif at == 0xA0F0BA:                                                       # the stored-record getter (object, which, &mode)
            calls.append((u.reg_read(A.UC_ARM_REG_R1), struct.unpack("<I", u.mem_read(u.reg_read(A.UC_ARM_REG_R2), 4))[0]))
            u.reg_write(A.UC_ARM_REG_R0, recat)
            u.reg_write(A.UC_ARM_REG_PC, u.reg_read(A.UC_ARM_REG_LR))

    def wr(u, acc, at, size, value, _):
        if not stack - 0x2000 <= at < stack:
            for k in range(size):
                out[at + k] = value >> 8 * k & 255
    uc.hook_add(UC_HOOK_CODE, code)
    uc.hook_add(UC_HOOK_MEM_WRITE, wr)
    bad = []
    uc.hook_add(UC_HOOK_MEM_UNMAPPED, lambda u, ac, ad, sz, v, _: bad.append(hex(ad)) or False)
    for r, v in ((A.UC_ARM_REG_R0, 0x13A6F88), (A.UC_ARM_REG_R1, mid), (A.UC_ARM_REG_R2, row), (A.UC_ARM_REG_R3, 0), (A.UC_ARM_REG_SP, stack - 0x100), (A.UC_ARM_REG_LR, stop | 1)):
        uc.reg_write(r, v)
    uc.emu_start(0x3321D4 | 1, stop, count=2_000_000)
    assert not bad and uc.reg_read(A.UC_ARM_REG_PC) == stop, (bad, hex(uc.reg_read(A.UC_ARM_REG_PC)))
    assert calls and all(m == mid for _, m in calls), calls
    return out


def part_fill(name):
    import build_dfecore_a9m3 as DC
    d, sites = load(name)
    end = B + len(DC.X)
    new = patched(DC.X, sites, end)
    ram = {a + k: nw[k] for a, (_, nw) in sites.items() if a >= end for k in range(4)}
    left = set()
    for index, mode in ((18, 0x820), (19, 0x8C0)):
        for sy in ("ntsc", "pal"):
            s, t = fill_run(DC.X, index, sy), fill_run(new, index, sy)
            diff = {a: t[a] for a in t if s.get(a) != t[a]}
            miss = {a for a, v in diff.items() if ram.get(a) != v}
            timing = set(range(0x26F724C + 18 * 18, 0x26F724C + 18 * 19))
            left |= miss
            ok("%#x %s: the fill writes %d bytes; %d of them change with the design's tables" % (mode, sy, len(t), len(diff)), set(s) == set(t) and diff)
            ok("%#x %s: each of those is what the design writes to RAM%s" % (mode, sy, ", but for index 18's timing row" if index == 18 else ""),
               not miss if index == 19 else miss and miss <= timing, sorted(map(hex, miss))[:4])
            mine = {a for a in ram if a in t}
            ok("%#x %s: every RAM byte the design writes there is what the fill makes of the design's tables" % (mode, sy), all(t[a] == ram[a] for a in mine), "%d bytes" % len(mine))
            if sy == "ntsc":
                g = [(int(x["ram_address"], 16), bytes.fromhex(x["bytes"])) for x in d["guards"] if x.get("source") == "start-up code"]
                own = [(a, b) for a, b in g if a in s]
            ok("%#x %s: the guards around them hold after a stock start-up" % (mode, sy), own and all(all(s.get(a + k) == b[k] for k in range(len(b))) for a, b in own), "%d guards" % len(own))
    wrote = {a for a in ram}
    ok("the design writes no other RAM", all(a in s or a in t or any(a in fill_run(DC.X, i, "ntsc") for i in (18, 19)) for a in wrote), "%d bytes" % len(wrote))


def part_fit(name):
    import emu_rcinput_a9m3 as RI
    import emu_rc_fit_a9m3 as R
    d, sites = load(name)
    R.code_facts()
    u16 = lambda a: struct.unpack_from("<H", b"".join(sites[w][1] for w in (a & ~3,)), a & 3)[0]
    for i, mode in ((18, 0x820), (19, 0x8C0)):
        pa = sites[0x26F485C + 36 * i + 4][1]                                      # +4..+7: columns num, den, rows num, den
        rows = u16(0x26F50F0 + 0x8C * i + 0x42)
        for extra, out in (((), (3840, 2160)), ((RI.OUTSZ,), (3840, 2560)), (("og57",), (5760, 3840))):
            if extra == ("og57",):
                w = RI.design_writes
                RI.design_writes = lambda q: [(0x1B02E6C, bytes.fromhex("000f7008"), struct.pack("<HH", *out))] if q == "og57" else w(q)
            v = RI.run((name, *extra), 0, mode)
            if extra == ("og57",):
                RI.design_writes = w
            stage, front, halves = v["first_stage_block_0x14"], tuple(v["first_scaler_in_view"]), (v["view_0x40"][0], v["view_0x44"][0])
            assert v["output"] == list(out) and v["sizes_agree"] and not v["log_prints"], v
            e = R.run(rows, tuple(pa), stage[8], None, front, out, halves)
            (x, y), (w_, h_) = e["start"], e["size"]
            col, row = stage[8] / front[0], stage[9] / front[1]
            sq = (w_ * col / out[0]) / (h_ * row / out[1])                          # sensor pixels per file pixel, columns / rows: 1 = true shape
            print("  %#x -> %4d x %4d: stage %d x %d, first scaler %d x %d, takes %.1f x %.1f from %.1f, %.1f = sensor %.0f x %.0f; columns / rows scale %.4f; %s"
                  % (mode, *out, stage[8], stage[9], *front, w_, h_, x, y, w_ * col, h_ * row, sq, e["error"] or "no error"))
            whole = abs(h_ - front[1]) < 1.5 and abs(y) < 1
            ok("    every row is in the file", whole and not e["error"] and not e["unmapped"], "%.1f of %d rows" % (h_ * row, stage[9]))
            if out[1] * 3 == out[0] * 2:
                ok("    the 3:2 file shows the scene in its true shape", abs(sq - 1) < 0.0015, "%.4f" % sq)
            else:
                ok("    the 16:9 file holds it squeezed by 1.185 in height", abs(1 / sq - 32 / 27) < 0.004, "%.4f" % (1 / sq))
            assert rows == stage[9] and u16(0x26F50F0 + 0x8C * i + 0x42) == 3972


def part_rows(name):
    import build_startset_a9m3 as BS
    import raster114 as R
    import raster_lint as L
    d, sites = load(name)
    sensor = BS.sensor_sites(d["goes_on"])
    img = patched(BS.X, sites, B + len(BS.X))
    tab = {a: img[a - B:a - B + ln] for a, ln in [(x, 3000) for x in R.REC] + ([(x, 0x2B0) for x in R.LAY] if "af" in name else [])}
    p = {**sensor, **tab}
    f = L.facts(p, 114)
    ok("sensor, front end, picture and autofocus agree on the rows", not L.faults(f), "blocks %d / %d, last rows %d, %d, %d" % tuple(f[k] for k in ("sensor", "front", "last", "pic", "af")))
    area = lambda q: b"".join(x[1] if a in (0,) else x[1] for a, x in sorted(load(q)[1].items()) if 0xFF2780 <= a < 0xFF2CA0)
    base = "startsetaf_a9m3_v1" if "af" in name else "startsetfull_a9m3_v1"
    ok("the start sets are kit 0.12's, byte for byte", area(name) == area(base) and all(load(base)[1][a] == sites[a] for a in (0xFCC0CC, 0xFCC0C8)), base)
    w = [R.iif_pre(0, a, p) for a in R.REC] + [R.iif_pre(3, R.LAY[0], p)]
    s = [R.iif_pre(0, a, {}) for a in R.REC]
    ok("the stage writer sets the same registers as with the stock records, both halves alike, no log line", w[0][0] == w[1][0] and set(w[0][0]) == set(s[0][0]) and not any(x[1] for x in w), "%d registers" % len(w[0][0]))
    own = f["if"][0] != f["if"][1]
    ok("the picture and the autofocus stage %s" % ("have an interface each (D5's layouts)" if own else "set the shared interface alike"), own == ("af" not in name) and (own or w[0][0] == w[2][0]))
    for t, func, kind, at in (("picture cut-out L", 0x7E401C, 0, R.REC[0]), ("picture cut-out R", 0x7E401C, 0, R.REC[1])) + ((("autofocus cut-out .0", 0x2743B4, 3, R.LAY[0]), ("autofocus cut-out .1", 0x2743B4, 3, R.LAY[1])) if not own else ()):
        a, b = R.run(func, kind, at, {}, (0x03800000, 0)), R.run(func, kind, at, p, (0x03800000, 0))
        ok("%s: runs without a log line, same registers as stock" % t, set(a[0]) == set(b[0]) and not b[1], "%d registers, %d change" % (len(a[0]), sum(a[0][k] != b[0][k] for k in a[0])))


def main(argv):
    if argv:
        print("== %s: %s" % (argv[1], argv[0]))
        {"fill": part_fill, "fit": part_fit, "rows": part_rows}[argv[0]](argv[1])
        print("%s %d ok, %d bad" % ("PASS" if not n[1] else "FAIL", *n))
        return 1 if n[1] else 0
    jobs = [(p, d, subprocess.Popen([sys.executable, "-I", "-B", str(Path(__file__).resolve()), p, d], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf8"))
            for d in DESIGNS for p in PARTS]
    bad = 0
    for p, d, j in jobs:
        text = j.communicate()[0]
        bad += bool(j.returncode)
        print(text, end="")
    print("ALL PASS" if not bad else "%d PARTS FAIL" % bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
