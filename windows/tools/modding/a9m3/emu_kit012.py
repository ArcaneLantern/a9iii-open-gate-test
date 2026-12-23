# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
"""Kit 0.12's tests end to end, offline: the kit's own built libraries write into a model camera (helper_a9m3/emu_a9m3_startset.py), and the memory they
leave is then run by the A9 III 4.00 camera core's own front-end driver code (emu_startset.py): set mode, then frames, then the release.

  emu_kit012.py run test17|test18|test19|stock [MODE] [NTSC|PAL] --save FILE    one case (one process each, so that they can run side by side)
  emu_kit012.py compare STOCK TEST17 TEST18 TEST19                             the checks over the saved cases
  emu_kit012.py [MODE]                                                         all of it, the four cases at the same time

  test17 = A16                stock values the new way
  test18 = D5, then Z16       full height, the picture records matched, D5's autofocus layouts
  test19 = Y5, then O16       full height, picture records and autofocus layouts matched
Checks: the row counts agree (raster_lint.py on the memory the libraries left); the stage writers of the firmware set the shared interface alike; after
every frame the front end holds exactly the stock values (test17) or exactly the wanted ones and no other change (test18, test19); in both halves of a
frame the values go out before the blocks start; the queue words a state dump shows; the release at the end of Movie is the stock one.
Nothing here talks to a camera."""
import json
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
HELPER = HERE.parents[1] / "camera_tests/CT6_memory_read_check/helper_a9m3"
sys.path[:0] = [str(HERE), str(HERE.parent / "a9m3_trace")]
TESTS = {"stock": (), "test17": ("A16",), "test18": ("D5", "Z16"), "test19": ("Y5", "O16")}
VARIANT = {"stock": "stock", "test17": "control", "test18": "both", "test19": "both"}
QUEUE_SRC, QUEUE_CNT, RELEASE_CNT = 0x1900B10, 0x1900B1C, 0x1900AAC
WANT = {"stock": (0x0F800A00, 53), "test17": (0x0F800B60, 69), "test18": (0x0F800B80, 69), "test19": (0x0F800B80, 69)}   # START_SETS.md section 10


def libraries(test, system):
    """run the test's libraries on the model; {address: bytes} of everything they changed"""
    sys.path.insert(0, str(HELPER))
    import emu_a9m3_startset as L
    mem = L.camera(system)
    before = mem.snapshot()
    for step in TESTS[test]:
        al = L.ALLOW[step] if step in L.ALLOW else L.allowed_sensor(step[0], system)
        r, t = L.go(step, mem, al)
        assert not r.bad and "DONE" in t, (step, r.bad, t[-300:])
    out = {}
    for a in sorted(L.changed(before, mem)):
        last = max(out) if out else None
        if last is not None and last + len(out[last]) == a:
            out[last] += mem.read(a, 1)
        else:
            out[a] = mem.read(a, 1)
    return out


def run(test, mode, system, frames=3):
    import emu_startset as E
    import raster_lint
    import raster114
    from dfe_sim import MOVIE_OBJ
    patch = libraries(test, system) if TESTS[test] else {}
    m = E.Movie(ram_patch=patch)
    m.set_mode()
    m.kick("set mode")
    states = []
    for n in range(1, frames + 1):
        m.frame(mode, n)
        states.append({E.K(k): v for k, v in m.final().items()})
    queue = (m.s.u32(QUEUE_SRC), m.s.u32(QUEUE_CNT) & 0xFFFF)
    obj = [hex(m.s.u32(MOVIE_OBJ + o)) for o in (0x34, 0x38, 0x3C, 0x40)]
    n_st = len(m.s.staged)
    m.ret["release"] = m.s.call(E.sys.modules["entry_sim"].RELEASE, MOVIE_OBJ, 0, 0, 0)
    rel = [(s["buf"], s["bytes"], s["data"].hex()) for s in m.s.staged[n_st:]]
    front = 96 if VARIANT[test] in ("stock", "control") else 114
    f = raster_lint.facts(patch, front)
    rec, lay = (raster114.iif_pre(0, raster114.REC[0], patch)[0], raster114.iif_pre(3, raster114.LAY[0], patch)[0])
    recr = raster114.iif_pre(0, raster114.REC[1], patch)[0]
    return {"test": test, "variant": VARIANT[test], "mode": mode, "system": system, "states": states, "logs": [g[0] for g in m.s.logs], "ret": m.ret,
            "kicks": [{"name": k["name"], "ret": k["ret"], "records": k["records"], "bytes": k["bytes"], "descriptors": k["descriptors"],
                       "events": {"%d,%d" % kk: v for kk, v in k["events"].items()}} for k in m.kicks],
            "order": [(o[0], o[1], o[2], o[3], E.K(o[4]), o[5]) for o in m.order()], "unmapped": len(m.s.unmapped),
            "queue": queue, "object_sets": obj, "release": rel, "facts": f, "faults": raster_lint.faults(f), "patched_bytes": sum(len(b) for b in patch.values()),
            "interface": {"left = right record": rec == recr, "record = layout": rec == lay, "index": f["if"]}}


def compare(cases):
    import emu_startset as E
    c = {x["test"]: x for x in cases}
    n = [0, 0]

    def ok(name, cond, note=""):
        n[0 if cond else 1] += 1
        print("  %-4s %s%s" % ("ok" if cond else "BAD", name, "  (" + str(note) + ")" if note != "" else ""))
    for t in ("test18", "test19"):                          # emu_startset's own checks: stock, control and the full-height case
        print("frames of %s, next to stock and test17:" % t)
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            E.checks(c["stock"], c["test17"], c[t])
        lines = buf.getvalue().splitlines()
        for ln in lines:
            if ln.startswith(("  BAD", "PASS", "FAIL")):
                print("   ", ln.strip())
        good = sum(ln.startswith("  ok ") for ln in lines)
        ok("%s: every check of emu_startset" % t, lines[-1].startswith("PASS"), "%d checks" % good)
    a, b = c["test18"], c["test19"]
    ok("test18 and test19 send the front end the same records in the same order", a["order"] == b["order"] and a["states"] == b["states"])
    for t, x in c.items():
        ok("%s: the queue words a state dump shows are %#x, %d" % (t, *WANT[t]), tuple(x["queue"]) == WANT[t], "%#x, %d" % tuple(x["queue"]))
        want = ["0xfcc764", "0xfcc770"] + (["0xfcc77c", "0xfcc788"] if t == "stock" else ["0xff2780", "0xff2790"])
        ok("%s: set mode gave the Movie object sets %s" % (t, " ".join(want)), x["object_sets"] == want)
        ok("%s: the release at the end of Movie is the stock one" % t, x["release"] == c["stock"]["release"] and x["ret"]["release"] == c["stock"]["ret"]["release"] and len(x["release"]) == 1,
           "%d record(s) set(s), %#x bytes" % (len(x["release"]), x["release"][0][1]))
        ok("%s: sensor, front end, picture and autofocus agree on the rows" % t, not x["faults"], "blocks %d / %d, last rows %d, %d, %d" % tuple(x["facts"][k] for k in ("sensor", "front", "last", "pic", "af")))
        same = x["interface"]["record = layout"]
        ok("%s: the picture and the autofocus stage %s" % (t, "set the shared interface alike" if t != "test18" else "have an interface each (D5's layouts name number 1)"),
           x["interface"]["left = right record"] and (same if t != "test18" else x["interface"]["index"][0] != x["interface"]["index"][1]))
    print("%s %d ok, %d bad; bytes changed by the libraries: %s" % ("PASS" if not n[1] else "FAIL", *n, {t: x["patched_bytes"] for t, x in c.items() if t != "stock"}))
    return 1 if n[1] else 0


def main(argv):
    if argv and argv[0] == "run":
        save = argv[argv.index("--save") + 1]
        rest = argv[2:argv.index("--save")]
        mode = next((int(x, 0) for x in rest if x.startswith("0x")), 0x8C0)
        system = next((x.lower() for x in rest if x.lower() in ("ntsc", "pal")), "ntsc")
        Path(save).write_text(json.dumps(run(argv[1], mode, system)), encoding="utf8")
        return 0
    if argv and argv[0] == "compare":
        return compare([json.loads(Path(p).read_text(encoding="utf8")) for p in argv[1:5]])
    extra = [x for x in argv if x.startswith("0x") or x.lower() in ("ntsc", "pal")]
    with tempfile.TemporaryDirectory() as d:
        files = {t: str(Path(d) / (t + ".json")) for t in TESTS}
        jobs = [subprocess.Popen([sys.executable, "-I", "-B", str(Path(__file__).resolve()), "run", t, *extra, "--save", f]) for t, f in files.items()]
        assert not [j for j in jobs if j.wait()], "a case failed"
        print("== mode %s" % (" ".join(extra) or "0x8c0 ntsc"))
        return compare([json.loads(Path(f).read_text(encoding="utf8")) for f in files.values()])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
