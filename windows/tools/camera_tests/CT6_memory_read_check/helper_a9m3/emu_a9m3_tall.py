# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
"""Run the built kit 0.14 libraries (T16, Y16, F16, J16, P16, K19, K20; build_a9m3_write.sh) in Unicorn against a model camera. Offline; no camera. (2026-12-24)

  work\\venv\\Scripts\\python.exe -B emu_a9m3_tall.py [apply|modes|guards|pairs|lost|chain|encoder ...]     (no argument: everything, side by side)

  T16 (startsettall_a9m3_v1)      after D5: the start sets for 114 blocks with the picture stage for the whole 3:2 picture (tests 20 and 22)
  Y16 (startsettallaf_a9m3_v1)    after Y5: the same and the two autofocus layouts for that window (tests 21 and 23)
  F16 / J16 (startset57_a9m3_v1 / startset57af_a9m3_v1)   the same with a 5824 x 3840 first scaler (tests 24 and 25)
  P16 (og57cp_a9m3_v1)            the 5760 x 3840 output planes, after F16 or J16
  K19 / K20 (ogfile57r300m1_a9m3_v4)   the 5.7K encoder side

The model is emu_a9m3_startset.py's camera (the image, the parameter chain, the stored records, the Movie object) plus what the camera core's start-up fills
and these steps read: the DFECore copies as the whole start-up fill 0x3321d4 makes them (work/a9m3_tallstage/emu_design014.fill_run), the memory table as
the allocator's own set-up makes it (build/emu_dmm_server.py) and the movie size table (build/emu_size_table.py). None of it is taken from the designs, so
a wrong "old" byte or guard in a design shows here as a refusal.
  apply    each step on its own state: exactly the design's bytes, nothing else, the design's order of writes (switches or the size last), the build line, again
  modes    Movie ran another mode, or runs: nothing is written
  guards   each guard wrong in its first or last byte, and sites holding other bytes: nothing is written
  pairs    each step on every other state of kits 0.4 to 0.14: refused, but for the states it is made for
  lost     a line write that does not arrive: everything is put back in reverse order
  chain    the six tests' camera-core steps one after the other, the bytes at the end against the designs'; L16 / P16 / S16 in the wrong places
  encoder  K19 / K20 on av-cam.bin and libmpr.so: apply, again, back, every other encoder state, guards, lost writes"""
import functools
import struct
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import emu_a9m3_startset as SS  # noqa: E402

W, E, BASE, ROOT, IMAGE = SS.W, SS.E, SS.BASE, SS.ROOT, SS.IMAGE
IMAGE_END = BASE + len(IMAGE)
STEPS = {"T16": ("startsettall_a9m3_v1", ("D",)), "Y16": ("startsettallaf_a9m3_v1", ("Y",)), "F16": ("startset57_a9m3_v1", ("D",)),
         "J16": ("startset57af_a9m3_v1", ("Y",)), "P16": ("og57cp_a9m3_v1", ("D", "F16"))}
OLDER = {"A16": ("startset4k_a9m3_v1", ()), "Z16": ("startsetfull_a9m3_v1", ("D",)), "O16": ("startsetaf_a9m3_v1", ("Y",)),
         "C16": ("recset4k_a9m3_v1", ()), "X16": ("recsettall_a9m3_v1", ("D",))}
MORE = {"L16": ("outsz2560_a9m3_v1", ()), "S16": ("lcdfill_a9m3_v1", ())}
SIZE_WORD = 0x1B02E6C
SD = {k: W.design(n) for k, (n, _) in {**STEPS, **OLDER, **MORE}.items()}


def words_of(k):
    return {int(x["ram_address"], 16) + j: (o, n) for x in SD[k]["sites"] for j, (o, n) in enumerate(zip(bytes.fromhex(x["old"]), bytes.fromhex(x["new"])))}


ALLOW = {k: words_of(k) for k in SD}


@functools.lru_cache(None)
def start_up(system):
    """{address: bytes} of the RAM above the image that these steps read, as the camera core's own start-up code fills it"""
    sys.path[:0] = [str(ROOT / "build"), str(ROOT / "work/a9m3_tallstage"), str(ROOT / "work/a9m3_trace"), str(ROOT / "work/a9m3_startset")]
    import emu_design014 as DD
    import emu_dmm_og57_a9m3 as O
    import build_dfecore_a9m3 as DC
    out = {}
    for index in (18, 19):
        out.update({a: bytes([v]) for a, v in DD.fill_run(DC.X, index, system).items() if a >= IMAGE_END})
    s, _ = O.server("a9m3_400")
    for x in SD["P16"]["sites"] + [g for g in SD["P16"]["guards"] if g.get("source") == "start-up code"]:
        a = int(x["ram_address"], 16)
        if a >= 0x2000000:                                   # the allocator's tables: its own bytes, a line around each
            out[a & ~63] = bytes(s.uc.mem_read(a & ~63, 128))
    t, rows, _ = W.emu_size_table.table("a9m3_400")
    out[t] = b"".join(struct.pack("<2HI", *r) for r in rows)
    return out


def camera(system="ntsc", **kw):
    m = SS.camera(system, **kw)
    for a, b in start_up(system).items():
        m.write(a, b)
    return m


def run(step, mem, allowed, **kw):
    return SS.go(step, mem, allowed, **kw)


def state_after(steps, system="ntsc", **kw):
    """a camera on which these libraries have run, one after the other (a letter alone: that sensor step's apply)"""
    mem = camera(system, **kw)
    for s in steps:
        r, t = run(s + "5", mem, SS.allowed_sensor(s, system)) if len(s) == 1 else run(s, mem, ALLOW[s])
        assert not r.bad and "DONE" in t, (steps, s, r.bad, t[-300:])
    return mem


def refused(r, t, before, mem):
    return not r.bad and r.n_writes == 0 and not SS.changed(before, mem) and "nothing is written" in t


def part_apply(k, res):
    ok = lambda c, t: res.append((bool(c), t))
    name, on = STEPS[k]
    d, al = SD[k], ALLOW[k]
    n, at = len(d["sites"]), [int(x["ram_address"], 16) for x in d["sites"]]
    lines = [a & ~63 for a in at]
    for base in ((on,) if k != "P16" else (on, ("Y", "J16"))):
        for system in ("ntsc", "pal"):
            mem = state_after(base, system)
            before = mem.snapshot()
            log = SS.logged(mem)
            r, t = run(k, mem, al)
            ch = SS.changed(before, mem)
            ok(not r.bad and "DONE: every site holds the target bytes (apply)" in t and SS.state(mem, al) == "new" and set(ch) <= set(al) and r.n_writes == n,
               "%s (%s) after %s (%s): %d words new, %d bytes changed, nothing else" % (k, name, " + ".join(base), system, n, len(ch)))
            order = [a for a, _ in log] == lines
            if k == "P16":
                ok(order and at[-1] == SIZE_WORD and lines[-1] not in lines[:3], "%s: the lines are written in the design's order, the output size last" % k)
            else:
                ok(order and at[-2:] == [SS.SW3, SS.SW2] and lines[-2:] == [SS.STRUCT_LINE] * 2 and SS.STRUCT_LINE not in lines[:-2],
                   "%s: the lines are written in the design's order, the two switch words last" % k)
            del mem.write
            r, t2 = run(k, mem, al)
            ok(not r.bad and "NOTHING TO DO" in t2 and r.n_writes == 0, "%s again: nothing to do" % k)
    ok("== level 16: apply the words of %s\nbuild %s\n" % (name, d["build_id"]) in t, "%s: prints its design, then 'build %s' on the next line" % (k, d["build_id"]))
    ok(len(t.encode()) < 900_000, "%s: its report is %d bytes (cap 1 MB)" % (k, len(t.encode())))


def part_modes(k, res):
    ok = lambda c, t: res.append((bool(c), t))
    name, on = STEPS[k]
    base = state_after(on)
    snap = base.snapshot()

    def with_words(running, last, param):
        mem = W.Mem(IMAGE)
        mem.pages = {p: bytearray(x) for p, x in snap.items()}
        mem.write(SS.RUNNING, struct.pack("<2I", running, last))
        mem.write(SS.PARAM, struct.pack("<I", param))
        return mem
    bad, modes = [], [0] + [m for m in struct.unpack_from("<50I", IMAGE, W.IDS - BASE) if m != 0x8C0]
    for last in modes:
        mem = with_words(0, last, last)
        before = mem.snapshot()
        r, t = run(k, mem, ALLOW[k])
        if not refused(r, t, before, mem) or "!! the bytes at 0x%08x are not as expected; nothing is written" % SS.LAST not in t:
            bad.append(hex(last))
    ok(not bad, "%s when Movie last ran any other mode (none, and the other %d modes): nothing is written, the message names 0x%08x %s" % (k, len(modes) - 1, SS.LAST, bad or ""))
    for words, at in (((0x8C0, 0x8C0, 0x8C0), SS.RUNNING), ((0, 0x8C0, 0x28C0), SS.PARAM)):
        mem = with_words(*words)
        before = mem.snapshot()
        r, t = run(k, mem, ALLOW[k])
        ok(refused(r, t, before, mem) and "!! the bytes at 0x%08x are not as expected" % at in t, "%s with the Movie object's words %s: nothing is written" % (k, "/".join(map(hex, words))))


def part_guards(k, res, piece, of):
    ok = lambda c, t: res.append((bool(c), t))
    d, al = SD[k], ALLOW[k]
    snap = state_after(STEPS[k][1]).snapshot()
    wrong, places = [], sorted({x for g in d["guards"] for x in (int(g["ram_address"], 16), int(g["ram_address"], 16) + len(g["bytes"]) // 2 - 1)})
    sites = [d["sites"][i] for i in sorted({0, len(d["sites"]) // 2, len(d["sites"]) - 1, max(len(d["sites"]) - 3, 0)} | {i for i, x in enumerate(d["sites"]) if x["note"].startswith("RAM copy: ")})]
    todo = [("guard", a) for a in places] + [("site", int(x["ram_address"], 16)) for x in sites]
    mine = todo[piece::of]
    for what, at in mine:
        mem = W.Mem(IMAGE)
        mem.pages = {p: bytearray(x) for p, x in snap.items()}
        mem.write(at, bytes([mem.read(at, 1)[0] ^ 1]) if what == "guard" else b"\x5a\x5a\x5a\x5a")
        before = mem.snapshot()
        r, t = run(k, mem, al)
        if not refused(r, t, before, mem):
            wrong.append((what, hex(at)))
    ok(not wrong, "%s with one of its guards or sites wrong (part %d of %d, %d places): nothing is written %s" % (k, piece + 1, of, len(mine), wrong or ""))


def part_pairs(k, res):
    """k on every other state"""
    ok = lambda c, t: res.append((bool(c), t))
    every = {**OLDER, **STEPS}
    states = [()] + [(s,) for s in SS.SENSOR] + [on + (o,) for o, (_, on) in every.items() if o != k] + [("A16", s) for s in SS.SENSOR]          # (the control goes on a stock camera only)
    states += [("D", "T16", "L16"), ("Y", "Y16", "L16"), ("D", "F16", "L16"), ("Y", "J16", "P16"), ("D", "T16", "S16")]
    mine = {STEPS[k][1], ("Y", "J16")} if k == "P16" else {STEPS[k][1]}
    wrong, n = [], 0
    for st in states:
        if st in mine:
            continue
        if k == "P16" and st == ("Y", "J16", "P16"):
            continue                                          # its own finished state
        mem = state_after(st)
        before = mem.snapshot()
        r, t = run(k, mem, ALLOW[k])
        n += 1
        if not refused(r, t, before, mem):
            wrong.append(st)
    ok(not wrong, "%s on %d other states (stock, the ten sensor steps, the other start-set and record-set steps, L16, S16 on top): refused, nothing is written %s" % (k, n, wrong or ""))
    if k == "P16":
        return
    # the sensor steps and the older start sets on a camera holding k's state
    wrong, n = [], 0
    for s in [x + lv for x in SS.SENSOR for lv in "56"] + list(OLDER) + [o for o in STEPS if o not in (k, "P16")]:
        mem = state_after(STEPS[k][1] + (k,))
        before = mem.snapshot()
        r, t = run(s, mem, SS.allowed_sensor(s[0], "ntsc") if len(s) == 2 else ALLOW[s])
        n += 1
        if r.bad or SS.changed(before, mem):
            wrong.append(s)
    ok(not wrong, "%d other steps (the ten sensor steps and their put backs, the older sets) on a camera holding %s's state: nothing changes %s" % (n, k, wrong or ""))


def part_lost(k, res):
    ok = lambda c, t: res.append((bool(c), t))
    name, on = STEPS[k]
    d, al = SD[k], ALLOW[k]
    n, lines = len(d["sites"]), [int(x["ram_address"], 16) & ~63 for x in d["sites"]]
    ram = next(i + 1 for i, x in enumerate(d["sites"]) if int(x["ram_address"], 16) >= IMAGE_END)
    for lose in sorted({1, max(n // 2, 1), ram, n - 1, n}):
        mem = state_after(on)
        before = mem.snapshot()
        log = SS.logged(mem)
        r, t = run(k, mem, al, lose=lose)
        undo = [a for a, _ in log[lose - 1:]]
        ok(not r.bad and "NOT DONE: a step failed; every site this run touched was put back" in t and not SS.changed(before, mem) and undo == lines[:lose][::-1],
           "%s with line write %d of %d lost: everything put back byte for byte, in reverse order" % (k, lose, n))


CHAINS = {"test20": ("D", "T16"), "test21": ("Y", "Y16"), "4k --manual-focus": ("D", "T16", "L16", "S16"), "4k": ("Y", "Y16", "L16", "S16"),
          "5.7k --manual-focus": ("D", "F16", "P16", "S16"), "5.7k": ("Y", "J16", "P16", "S16")}


def part_chain(name, res):
    ok = lambda c, t: res.append((bool(c), t))
    steps = CHAINS[name]
    for system in ("ntsc", "pal"):
        mem = camera(system)
        before = mem.snapshot()
        want, done = {}, []
        for s in steps:
            al = SS.allowed_sensor(s, system) if len(s) == 1 else ALLOW[s]
            r, t = run(s + "5" if len(s) == 1 else s, mem, al)
            done.append(not r.bad and "DONE" in t)
            for a, (o, nw) in al.items():
                assert a not in want or want[a] == nw, "two steps write %#x" % a
                want[a] = nw
        ch = set(SS.changed(before, mem))
        ok(all(done) and all(mem.read(a, 1)[0] == v for a, v in want.items()) and ch <= set(want),
           "%s, the camera core's part (%s; %s): every step done, %d bytes changed, each as its design says" % (name, " + ".join(steps), system, len(ch)))
        again, before = [], mem.snapshot()                    # the test started again on that state: the sensor step's guards see the new picture records
        for s in steps:
            r, t = run(s + "5" if len(s) == 1 else s, mem, SS.allowed_sensor(s, system) if len(s) == 1 else ALLOW[s])
            again.append("nothing to do" if "NOTHING TO DO" in t else "refused" if refused(r, t, before, mem) else "?")
        ok(again == ["refused"] + ["nothing to do"] * (len(steps) - 1) and not SS.changed(before, mem),
           "%s started again without a power switch (%s): nothing changes (%s)" % (name, system, ", ".join("%s %s" % x for x in zip(steps, again))))
    other = {"L16": "P16", "P16": "L16"}
    for s in steps:
        if s in other:
            mem = state_after(steps)
            before = mem.snapshot()
            r, t = run(other[s], mem, ALLOW[other[s]])
            ok(refused(r, t, before, mem), "%s on %s's finished state: refused, nothing is written" % (other[s], name))


def part_encoder(_, res):
    ok = lambda c, t: res.append((bool(c), t))
    av, lm = W.ex("nflasha3/av-cam.bin"), W.ex("nflasha15/lib/libmpr.so")
    av = bytes([0x5A]) * 0x1000 + av[0x1000:]
    phoff, phentsize, phnum = struct.unpack_from("<Q", lm, 0x20)[0], *struct.unpack_from("<HH", lm, 0x36)
    span = next(struct.unpack_from("<IIQQQQQQ", lm, phoff + k * phentsize) for k in range(phnum) if struct.unpack_from("<I", lm, phoff + k * phentsize)[0] == 1)[5]
    lspan = (span + 0xFFF) & ~0xFFF
    lm0, at = lm[:span].ljust(lspan, b"\0"), W.LM_AT
    files = {**SS.FILES, "/proc/self/mem": b"",
             "/proc/self/maps": (b"00400000-00409000 r-xp 00000000 fc:8f 81970                              /usr/bin/im.elf\n"
                                 + b"%x-%x r-xp 00000000 fc:8f 55354                          /usr/lib/libmpr.so\n" % (at, at + lspan)
                                 + b"%x-%x ---p %08x fc:8f 55354                          /usr/lib/libmpr.so\n" % (at + lspan, at + lspan + 0x10000, lspan)
                                 + b"7f8b936000-7f8b991000 r-xp 00000000 fc:8f 55344                          /usr/lib/libsencore.so\n")}
    NEW, V2, V1, V3, SI = "ogfile57r300m1_a9m3_v4", "ogfile2560_hs_s_a9m3_v2", "ogfile2560_hs_s_a9m3_v1", "ogfile2560_hs_s_a9m3_v3", "ogfilesi2560_a9m3_v1"
    des = {n: W.design(n) for n in (NEW, V2, V1, V3, SI)}

    def on(*names):
        a, m = bytearray(av), bytearray(lm0)
        for n in names:
            for p in des[n]["patches"]:
                b, o, nw = (a if p["binary"] == "av-cam.bin" else m), int(p["file_off"], 16), bytes.fromhex(p["new"])
                b[o:o + len(nw)] = nw
        return bytes(a), bytes(m)

    def mp(step, a, m, stale=(), lost=()):
        r = E.Run(W.lib(step), int(step[1:]), files, SS.DIRS, {E.AVCAM_PHYS: a}, own={at: m})
        r.kview_fail, r.stale, r.pwrite_lost = False, {E.AVCAM_PHYS + o for o in stale}, {at + o for o in lost}
        r.go()
        return r, r.writes.get(W.RESULT, b"").decode("utf8", "replace"), bytes(r.phys[E.AVCAM_PHYS]), bytes(r.uc.mem_read(at, lspan))
    full, quiet = on(NEW), lambda r: not r.pwrites and not r.map_writes
    off = {b: sorted(int(p["file_off"], 16) for p in des[NEW]["patches"] if p["binary"] == b) for b in ("av-cam.bin", "libmpr.so")}
    r, t, a, m = mp("K19", av, lm0)
    ok(not r.bad and (a, m) == full and "DONE" in t and "build 848c08de214eb00402899a1668eb01c2" in t, "K19 (%s): %d + %d sites new, every other byte unchanged, the build id printed" % (NEW, len(off["av-cam.bin"]), len(off["libmpr.so"])))
    r, t, a, m = mp("K19", *full)
    ok(not r.bad and (a, m) == full and quiet(r) and "NOTHING TO DO" in t, "K19 again: nothing to do, no write")
    r, t, a, m = mp("K20", *full)
    ok(not r.bad and (a, m) == (av, lm0) and "DONE" in t, "K20: both stock again, byte for byte")
    r, t, a, m = mp("K20", av, lm0)
    ok(not r.bad and (a, m) == (av, lm0) and quiet(r) and "NOTHING TO DO" in t, "K20 on a stock camera: nothing to do")
    for label, names in (("L19's", (V2,)), ("N19's", (V1,)), ("M19's", (V3,)), ("L19 + I19's", (V2, SI))):
        st = on(*names)
        for step in ("K19", "K20"):
            r, t, a, m = mp(step, *st)
            ok(not r.bad and (a, m) == st and quiet(r), "%s on a camera holding %s state: nothing is written" % (step, label))
    for step in ("L19", "L20", "N19", "M19", "M20"):
        r, t, a, m = mp(step, *full)
        ok(not r.bad and (a, m) == full and quiet(r), "%s on a camera holding K19's state: nothing is written" % step)
    st = on(NEW, SI)
    r, t, a, m = mp("I20", *st)
    ok(not r.bad and (a, m) == full, "I20 on K19's state with the S-I step on top: only the S-I sites go back")
    wrong = []
    guards = [int(x["file_off"], 16) for c in des[NEW]["libmpr_code_guards"] for x in c["guards"]]
    for g in guards:
        bad = bytearray(lm0)
        bad[g] ^= 1
        r, t, a, m = mp("K19", av, bytes(bad))
        if r.bad or (a, m) != (av, bytes(bad)) or not quiet(r):
            wrong.append(hex(g))
    ok(not wrong and len(guards) >= 20, "K19 with any one of the %d code and table guards of libmpr.so wrong: nothing is written %s" % (len(guards), wrong or ""))
    wrong = []
    keys = [x["descriptor"] * 0x90 + W.DESC + 0x28 for x in des[NEW]["descriptors"]] + [W.UNIT + 0x20, W.CLIP + 0x50]
    for g in keys:
        bad = bytearray(av)
        bad[g] ^= 1
        r, t, a, m = mp("K19", bytes(bad), lm0)
        if r.bad or (a, m) != (bytes(bad), lm0) or not quiet(r):
            wrong.append(hex(g))
    ok(not wrong, "K19 with any one of the %d av-cam.bin guards wrong (the profile keys, the 4K unit row, clip row 5): nothing is written %s" % (len(keys), wrong or ""))
    for o in (off["libmpr.so"][0], off["libmpr.so"][-1]):
        r, t, a, m = mp("K19", av, lm0, lost=[o])
        ok(not r.bad and (a, m) == (av, lm0) and "NOT DONE" in t, "K19 with the write to libmpr.so %#x lost: everything put back" % o)
    for o in (off["av-cam.bin"][3], off["av-cam.bin"][-1]):
        r, t, a, m = mp("K19", av, lm0, stale=[o])
        ok(not r.bad and (a, m) == (av, lm0) and "NOT DONE" in t, "K19 with the kernel's view not following a write at av-cam.bin %#x: everything put back" % o)


PIECES = 4
JOBS = [("chain", c) for c in CHAINS] + [("pairs", k) for k in STEPS] + [("guards", (k, i)) for k in STEPS for i in range(PIECES if k != "P16" else 1)]
JOBS += [("lost", k) for k in STEPS] + [("apply", k) for k in STEPS] + [("modes", k) for k in STEPS] + [("encoder", "")]
PARTS = {"apply": part_apply, "modes": part_modes, "pairs": part_pairs, "lost": part_lost, "chain": part_chain, "encoder": part_encoder}


def job(j):
    part, k = j
    res = []
    try:
        if part == "guards":
            part_guards(k[0], res, k[1], PIECES if k[0] != "P16" else 1)
        else:
            PARTS[part](k, res)
    except Exception as e:                                    # a model or library fault is a failed check, with its text
        res.append((False, "%s %s stopped: %s: %s" % (part, k, type(e).__name__, str(e)[:300])))
    return res


def main():
    want = [a for a in sys.argv[1:] if a in PARTS or a == "guards"]
    jobs = [j for j in JOBS if not want or j[0] in want]
    passed = failed = 0
    with ProcessPoolExecutor(12) as pool:
        for j, res in zip(jobs, pool.map(job, jobs)):
            for c, t in res:
                print(("PASS  " if c else "FAIL  ") + t)
                passed, failed = passed + bool(c), failed + (not c)
    print("%d checks passed, %d failed" % (passed, failed))
    print("ALL PASS" if not failed else "FAILED: %d" % failed)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
