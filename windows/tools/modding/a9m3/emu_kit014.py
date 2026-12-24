# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
"""Kit 0.14's tests end to end, offline: the kit's own built libraries write into a model camera (helper_a9m3/emu_a9m3_tall.py), and the memory they leave is
then run by the A9 III 4.00 camera core's own code: the front-end driver (set mode, frames, release: work/a9m3_startset/emu_startset.py, as for kit 0.12),
the resize set-up 0x5291a4 with its calculation 0x13fdf0 (the sizes and the cut), and the split rule 0x51319c (the scaler units).

  emu_kit014.py [NTSC|PAL]                     all cases at the same time, then the checks
  emu_kit014.py run CASE [NTSC|PAL] --save F   one case

  test18, test19    kit 0.12's full-height tests, for comparison (test18 ran on a camera: normal picture)
  test20 / test21   the whole 3:2 picture squeezed into the 16:9 file, on D5 / on Y5 (autofocus layouts)
  4k-manual / 4k    open_gate_4k with --manual-focus and without: the same with the 3840 x 2560 output size
  5.7k-manual / 5.7k   open_gate_5.7k the same way: the 5760 x 3840 picture and output planes
Checks: every test sends the front end exactly what test18 sent it, in the same order, and the same release at the end of Movie; the queue words a state dump
shows; sensor, front end, picture and autofocus agree on the rows; the picture stage takes all 3,972 rows of the picture; the file's shape; the scaler units.
Nothing here talks to a camera."""
import contextlib
import io
import json
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAP = HERE.parents[1]
HELPER = MAP / "camera_tests/CT6_memory_read_check/helper_a9m3"
sys.path[:0] = [str(HERE), str(MAP / "work/a9m3_startset"), str(MAP / "work/a9m3_trace"), str(MAP / "build")]
CASES = {"stock": (), "test17": ("A16",), "test18": ("D", "Z16"), "test19": ("Y", "O16"), "test20": ("D", "T16"), "test21": ("Y", "Y16"),
         "4k-manual": ("D", "T16", "L16", "S16"), "4k": ("Y", "Y16", "L16", "S16"), "5.7k-manual": ("D", "F16", "P16", "S16"), "5.7k": ("Y", "J16", "P16", "S16")}
TALL = {"test20": (3840, 2160), "test21": (3840, 2160), "4k-manual": (3840, 2560), "4k": (3840, 2560), "5.7k-manual": (5760, 3840), "5.7k": (5760, 3840)}
PROOF = (0x0F800B80, 69)                                      # as test18 / test19: the same start sets
B = 0x108000


def libraries(case, system):
    """run the case's libraries on the model; {address: bytes} of everything they changed"""
    sys.path.insert(0, str(HELPER))
    import emu_a9m3_startset as SS
    import emu_a9m3_tall as L
    mem = L.camera(system)
    before = mem.snapshot()
    for s in CASES[case]:
        al = SS.allowed_sensor(s, system) if len(s) == 1 else L.words_of(s) if s in L.SD else SS.ALLOW[s]
        r, t = L.run(s + "5" if len(s) == 1 else s, mem, al)
        assert not r.bad and "DONE" in t, (s, r.bad, t[-300:])
    out = {}
    for a in sorted(SS.changed(before, mem)):
        last = max(out) if out else None
        if last is not None and last + len(out[last]) == a:
            out[last] += mem.read(a, 1)
        else:
            out[a] = mem.read(a, 1)
    ram = {a: b for a, b in L.start_up(system).items()}
    return out, ram


def sizes(patch, ram, mode=0x8C0):
    """what the resize set-up and its calculation make of the memory, and the split rule's answer"""
    import emu_rcinput_a9m3 as RI
    import emu_rc_fit_a9m3 as R
    after = {}
    for a, b in list(ram.items()) + sorted(patch.items()):
        after.update({a + k: v for k, v in enumerate(b)})
    rd = lambda a, n: bytes(after.get(a + k, RI.IMG[a - B + k] if a - B + k < len(RI.IMG) else 0) for k in range(n))
    RI.design_writes = lambda q: [(a, b"", b) for a, b in sorted(patch.items()) if a < 0x2700000]
    v = RI.run(("the libraries' result",), 0, mode)
    i = 19 if mode == 0x8C0 else 18
    pa = tuple(rd(0x26F485C + 36 * i + 4, 4))
    rows = struct.unpack("<H", rd(0x26F50F0 + 0x8C * i + 0x42, 2))[0]
    stage, front, out = v["first_stage_block_0x14"], tuple(v["first_scaler_in_view"]), tuple(v["output"])
    e = R.run(rows, pa, stage[8], None, front, out, (v["view_0x40"][0], v["view_0x44"][0]))
    from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE, arm_const as A
    uc, fn, stop, stack = Uc(UC_ARCH_ARM, UC_MODE_THUMB), 0x51319C, 0x2F00000, 0x2E00000
    uc.mem_map(0x100000, 0x2F00000)
    uc.mem_write(B, RI.IMG)
    for a, b in patch.items():
        uc.mem_write(a, b)
    import check_split_rule as CS
    first = CS.bl_target(RI.IMG, next(a for a in range(fn, fn + 0xC8, 2) if RI.IMG[a - B + 1] & 0xF8 == 0xF0 and RI.IMG[a - B + 3] & 0xD0 == 0xD0))

    def on(u, a, n, _):
        if a == first:                                        # "is this a split record": yes, as the two full-frame 4K records are
            u.reg_write(A.UC_ARM_REG_R0, 1)
            u.reg_write(A.UC_ARM_REG_PC, u.reg_read(A.UC_ARM_REG_LR))
        elif a != stop and not fn <= a < fn + 0x100:
            u.emu_stop()
    uc.hook_add(UC_HOOK_CODE, on)
    for r, x in ((A.UC_ARM_REG_R0, mode), (A.UC_ARM_REG_R1, 3), (A.UC_ARM_REG_R2, 3), (A.UC_ARM_REG_R3, 0), (A.UC_ARM_REG_SP, stack), (A.UC_ARM_REG_LR, stop | 1)):
        uc.reg_write(r, x)
    uc.emu_start(fn | 1, stop, count=400)
    units = uc.reg_read(A.UC_ARM_REG_R0) if uc.reg_read(A.UC_ARM_REG_PC) == stop else "log line"
    (x, y), (w, h) = e["start"], e["size"]
    col, row = stage[8] / front[0], stage[9] / front[1]
    return {"stage": stage[8:10], "first_scaler": front, "output": out, "plane_id": struct.unpack("<I", rd(0x1B02E70, 4))[0], "rows": rows, "ratio": pa,
            "sizes_agree": v["sizes_agree"], "log": v["log_prints"], "error": e["error"], "unmapped": e["unmapped"], "units": units,
            "takes": [round(w * col, 1), round(h * row, 1)], "from": [round(x * col, 1), round(y * row, 1)], "scale": round((w * col / out[0]) / (h * row / out[1]), 4)}


def one(case, system):
    import emu_kit012 as K12
    K12.TESTS = {k: () if k == "stock" else v for k, v in CASES.items()}
    K12.VARIANT = {k: {"stock": "stock", "test17": "control"}.get(k, "both") for k in CASES}
    patch, ram = libraries(case, system)
    K12.libraries = lambda t, s: patch
    r = K12.run(case, 0x8C0, system)
    r["sizes"] = {hex(m): sizes(patch, ram, m) for m in (0x8C0, 0x820)}
    return r


def compare(c):
    import emu_startset as E
    n = [0, 0]

    def ok(name, cond, note=""):
        n[0 if cond else 1] += 1
        print("  %-4s %s%s" % ("ok" if cond else "BAD", name, "  (" + str(note) + ")" if note != "" else ""))
    ran = c["test18"]
    for t in TALL:
        x, af = c[t], t in ("test21", "4k", "5.7k")
        ref = c["test19" if af else "test18"]
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            E.checks(c["stock"], c["test17"], x)
        lines = buf.getvalue().splitlines()
        for ln in lines:
            if ln.startswith(("  BAD", "FAIL")):
                print("   ", ln.strip())
        ok("%s: every check of emu_startset (kit 0.12's front-end checks)" % t, lines[-1].startswith("PASS"), "%d checks" % sum(ln.startswith("  ok ") for ln in lines))
        ok("%s: the front end gets the same records in the same order as in test18, and holds the same values after every frame" % t, x["order"] == ran["order"] and x["states"] == ran["states"])
        ok("%s: set mode and every kick are as in test18 (records, bytes, descriptors, events)" % t, x["kicks"] == ran["kicks"] and x["object_sets"] == ran["object_sets"])
        ok("%s: the release at the end of Movie is the stock one" % t, x["release"] == c["stock"]["release"] and x["ret"] == ran["ret"])
        ok("%s: the queue words a state dump shows are %#x, %d" % (t, *PROOF), tuple(x["queue"]) == PROOF)
        f = x["facts"]
        ok("%s: sensor, front end, picture and autofocus agree on the rows" % t, not x["faults"] and (f["sensor"], f["front"]) == (114, 114) and f["last"] == f["pic"],
           "blocks %d / %d, last rows %d, %d, %d" % tuple(f[k] for k in ("sensor", "front", "last", "pic", "af")))
        i = x["interface"]
        ok("%s: the picture and the autofocus stage %s" % (t, "set the shared interface alike" if af else "have an interface each, as in test18"),
           i["left = right record"] and (i["record = layout"] if af else i["index"] == ran["interface"]["index"]) and i["index"] == ref["interface"]["index"])
        for m, s in x["sizes"].items():
            out = TALL[t]
            ok("%s, mode %s: the picture stage (cut) is %d x %d, the first scaler makes %d x %d, the output is %d x %d" % (t, m, *s["stage"], *s["first_scaler"], *out),
               s["stage"] == [6018, 3972] and s["output"] == out and s["sizes_agree"] and not s["log"]
               and s["first_scaler"] == ((5824, 3840) if out == (5760, 3840) else (4384, 2466)))
            whole = abs(s["takes"][1] - 3972) < 3 and abs(s["from"][1]) < 2
            shape = abs(s["scale"] - 1) < 0.0015 if out[0] * 2 == out[1] * 3 else abs(1 / s["scale"] - 32 / 27) < 0.004
            ok("%s, mode %s: the file holds sensor %.0f x %.0f from %.0f, %.0f: %s" % (t, m, *s["takes"], *s["from"], "true shape" if out[0] * 2 == out[1] * 3 else "squeezed by 1.185"),
               whole and shape and not s["error"] and not s["unmapped"], "columns / rows scale %.4f" % s["scale"])
            ok("%s, mode %s: %d scaler units, planes from memory id %#x" % (t, m, s["units"], s["plane_id"]), (s["units"], s["plane_id"]) == ((4, 0x43F) if out == (5760, 3840) else (3, 0x2D9)))
    s = {k: v["sizes"]["0x8c0"] for k, v in c.items()}
    ok("test18 (ran on a camera: the upper 16:9 part, normal picture): the same code says the file takes %.0f x %.0f from %.0f, %.0f of a stage of %d x %d"
       % (*s["test18"]["takes"], *s["test18"]["from"], *s["test18"]["stage"]), s["test18"]["stage"] == s["stock"]["stage"] and s["test18"]["takes"] == s["stock"]["takes"])
    print("%s %d ok, %d bad; bytes changed by the libraries: %s" % ("PASS" if not n[1] else "FAIL", *n, {t: x["patched_bytes"] for t, x in c.items() if t != "stock"}))
    return 1 if n[1] else 0


def main(argv):
    system = next((x.lower() for x in argv if x.lower() in ("ntsc", "pal")), "ntsc")
    if argv and argv[0] == "run":
        Path(argv[argv.index("--save") + 1]).write_text(json.dumps(one(argv[1], system)), encoding="utf8")
        return 0
    with tempfile.TemporaryDirectory() as d:
        files = {t: str(Path(d) / (t + ".json")) for t in CASES}
        jobs = {t: subprocess.Popen([sys.executable, "-I", "-B", str(Path(__file__).resolve()), "run", t, system, "--save", f], stderr=subprocess.PIPE, text=True) for t, f in files.items()}
        bad = {t: j.communicate()[1][-600:] for t, j in jobs.items() if j.wait()}
        assert not bad, bad
        print("== 0x8c0 %s" % system)
        c = {t: json.loads(Path(f).read_text(encoding="utf8")) for t, f in files.items()}
    for x in c.values():
        for s in x["sizes"].values():
            s["first_scaler"], s["output"] = tuple(s["first_scaler"]), tuple(s["output"])
    return compare(c)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
