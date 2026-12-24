# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
"""Run the built kit 0.12 start-set libraries (A16, Z16, O16; build_a9m3_write.sh) in Unicorn against a model camera. Offline; no camera. (2026-12-23)

  work\\venv\\Scripts\\python.exe -I -B emu_a9m3_startset.py [apply|guards|pairs|lost]     (no argument: all four parts, one after the other)

  A16 (startset4k_a9m3_v1, test17)     Movie's two start record sets with the 4K list's own values: the control
  Z16 (startsetfull_a9m3_v1, test18)   after D5 (fhpd_a9m3_v1): the front end's values for 114 blocks, and the two picture records
  O16 (startsetaf_a9m3_v1, test19)     after Y5 (fhaf_a9m3_v1): the same and the two autofocus layouts

emu_a9m3_write.py's model (Mem, Run: whole 64-byte lines only, a write may change only a listed site's bytes) holding everything the steps read:
the camera core's image, the parameter chain with the two modes' stored records (NTSC or PAL), and the Movie object's three mode words. The sensor
steps' own libraries (D5, Y5 and the other eight) put their states in place, so a pair here is two real libraries run one after the other.
What it checks:
  apply   each step on the state it is made for: exactly the design's bytes, nothing else; the order of the line writes (the two switch words last:
          0xfcc0cc, then 0xfcc0c8); the build line; again: nothing to do; the guards of the Movie object (0x13a66a0 running mode, 0x13a66a4 /
          0x13a66b0 last mode): every other mode refuses, the message names the address a9m3_apply.py explains
  guards  each guard with one bit wrong: nothing is written
  pairs   each step on every sensor step's state, on kit 0.11's C16 / X16, and on each other's: only the pair it is made for is accepted; and the
          other way round, the sensor steps' put back and kit 0.11's steps on a camera holding these states
  lost    a line write that does not arrive (first, middle, a table word, each switch): everything is put back, the switches first
That the camera core then sends the longer sets with every frame is work/a9m3_startset/emu_kit012.py's part (it runs these libraries' result)."""
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import emu_a9m3_write as W  # noqa: E402

E, BASE, ROOT = W.E, W.BASE, W.ROOT
IMAGE = W.ex("nflasha8/cpapp-b.bin")
STRUCT_LINE, SW3, SW2 = 0xFCC0C0, 0xFCC0CC, 0xFCC0C8
RUNNING, LAST, PARAM = 0x13A66A0, 0x13A66A4, 0x13A66B0          # Movie object 0x13a6694 +0x0c, +0x10, +0x1c
SENSOR = {"L": "ogsq_a9m3_v1", "R": "ogh2560_a9m3_v1", "B": "fhband_a9m3_v1", "F": "fhtab_a9m3_v1", "Q": "ogsqt_a9m3_v1", "P": "ogsqspd_a9m3_v1",
          "D": "fhpd_a9m3_v1", "H": "fhpd35_a9m3_v1", "T": "ogstage_a9m3_v1", "Y": "fhaf_a9m3_v1"}
STEPS = {"A16": ("startset4k_a9m3_v1", None), "Z16": ("startsetfull_a9m3_v1", "D"), "O16": ("startsetaf_a9m3_v1", "Y")}
OLD = {"C16": "recset4k_a9m3_v1", "X16": "recsettall_a9m3_v1"}
DES = {k: W.design(n) for k, n in SENSOR.items()}
SD = {k: W.design(n) for k, (n, _) in {**STEPS, **{k: (n, None) for k, n in OLD.items()}}.items()}
FILES = {**E.tree(), "/dev/mem": b""}
DIRS = {"/tmp_wbshd", "/sys/module/liro/parameters", "/proc/driver/pcie"}
fail, passed = [], []


def ok(cond, text):
    print(("PASS  " if cond else "FAIL  ") + text)
    (passed if cond else fail).append(text)


def camera(system="ntsc", running=0, last=0x8C0, param=None):
    """a stock camera, dial on stills, after Movie last ran mode `last`"""
    m = W.Mem(IMAGE)
    m.write(W.IMAGER, struct.pack("<I", W.CTRL))
    m.write(W.CTRL + W.CTRL_DRVPARAM, struct.pack("<I", W.OBJ))
    m.write(W.OBJ, struct.pack("<6I", W.VTABLE, W.COUNT, W.IDS, 0, W.RECS, W.CROP))
    for i in range(W.COUNT):
        m.write(W.RECS + i * W.REC, bytes([i]) * W.REC)
    for v in DES["L"]["stored_records"].values():
        m.write(W.RECS + v["index"] * W.REC, bytes.fromhex(v[system]["stock"]))
    m.write(RUNNING, struct.pack("<2I", running, last))
    m.write(PARAM, struct.pack("<I", last if param is None else param))
    return m


def allowed_words(k):
    return {int(x["ram_address"], 16) + j: (o, n) for x in SD[k]["sites"] for j, (o, n) in enumerate(zip(bytes.fromhex(x["old"]), bytes.fromhex(x["new"])))}


def allowed_sensor(k, system):
    al = {}
    for p in DES[k]["patches"]:
        a = int(p["addr"], 16)
        al.update({a + j: (o, n) for j, (o, n) in enumerate(zip(bytes.fromhex(p["old"]), bytes.fromhex(p["new"]))) if o != n})
    for v in DES[k]["stored_records"].values():
        a = W.RECS + v["index"] * W.REC
        al.update({a + j: (o, n) for j, (o, n) in enumerate(zip(bytes.fromhex(v[system]["stock"]), bytes.fromhex(v[system]["design"]))) if o != n})
    return al


ALLOW = {k: allowed_words(k) for k in SD}


def go(step, mem, allowed, **kw):
    r = W.Run(W.lib(step), FILES, DIRS, mem, allowed, **kw).go()
    return r, r.writes.get(W.RESULT, b"").decode("utf8", "replace")


def with_sensor(k, system="ntsc", **kw):
    """a camera on which sensor step k's own library has run (k None: stock)"""
    mem = camera(system, **kw)
    if k:
        r, t = go(k + "5", mem, allowed_sensor(k, system))
        assert not r.bad and "DONE" in t, (k, r.bad)
    return mem


def state(mem, al):
    vals = [(mem.read(a, 1)[0], pr) for a, pr in al.items()]
    return "stock" if all(v == p[0] for v, p in vals) else "new" if all(v == p[1] for v, p in vals) else "mixed"


def changed(before, mem):
    """every address whose byte is not what it was (pages first touched since count against the image)"""
    out = []
    for a, p in mem.pages.items():
        b = before.get(a)
        if b is None:
            b = IMAGE[a - BASE:a - BASE + 4096].ljust(4096, b"\0") if BASE <= a < BASE + len(IMAGE) else bytes(4096)
        if bytes(p) != b:
            out += [a + k for k in range(4096) if p[k] != b[k]]
    return out


def logged(mem):
    log, orig = [], mem.write

    def w(a, data):
        log.append((a, bytes(data)))
        orig(a, data)
    mem.write = w
    return log


# ------------------------------------------------------------------ the parts

def part_apply():
    for k, (name, on) in STEPS.items():
        d, al = SD[k], ALLOW[k]
        n = len(d["sites"])
        at = [int(x["ram_address"], 16) for x in d["sites"]]
        lines = [a & ~63 for a in at]
        for system in ("ntsc", "pal"):
            mem = with_sensor(on, system)
            before = mem.snapshot()
            log = logged(mem)
            r, t = go(k, mem, al)
            ch = changed(before, mem)
            ok(not r.bad and "DONE: every site holds the target bytes (apply)" in t and state(mem, al) == "new" and set(ch) <= set(al) and r.n_writes == n,
               "%s (%s) on %s (%s): %d words new, %d bytes changed, nothing else (%d line writes)" % (k, name, "%s5's state" % on if on else "a stock camera", system, n, len(ch), r.n_writes))
            ok([a for a, _ in log] == lines and at[-2:] == [SW3, SW2] and lines[-2:] == [STRUCT_LINE] * 2 and STRUCT_LINE not in lines[:-2],
               "%s: the lines are written in the design's order, the struct's line only in the last two writes" % k)
            w3, w2 = (struct.unpack_from("<4I", b, 0) for _, b in log[-2:])
            ok(w3 == (0xFCC764, 0xFCC770, 0xFCC77C, 0xFF2790) and w2 == (0xFCC764, 0xFCC770, 0xFF2780, 0xFF2790),
               "%s: first set [3]'s switch, then set [2]'s; sets [0] and [1] stay stock (%s)" % (k, " ".join("%#x" % x for x in w2)))
            del mem.write
            r, t2 = go(k, mem, al)
            ok(not r.bad and "NOTHING TO DO" in t2 and r.n_writes == 0, "%s again: nothing to do" % k)
        ok(("== level 16: apply the words of %s\nbuild %s\n" % (name, d["build_id"])) in t, "%s: the library prints its design, then 'build %s' on the next line" % (k, d["build_id"]))
        print("NOTE  %s: result %d bytes of the 1 MB cap" % (k, len(t.encode())))
        # the Movie object: only "not running, last mode 0x8c0" is accepted, and the refusal names the word
        bad = []
        modes = [0] + [m for m in struct.unpack_from("<50I", IMAGE, W.IDS - BASE) if m != 0x8C0]
        for last in modes:
            mem = with_sensor(on, last=last)
            before = mem.snapshot()
            r, t = go(k, mem, al)
            if r.bad or r.n_writes or changed(before, mem) or "!! the bytes at 0x%08x are not as expected; nothing is written" % LAST not in t:
                bad.append(hex(last))
        ok(not bad, "%s when Movie last ran any other mode (none, and the other %d drive modes): nothing is written, the message names 0x%08x %s" % (k, len(modes) - 1, LAST, bad or ""))
        mem = with_sensor(on, running=0x8C0)
        before = mem.snapshot()
        r, t = go(k, mem, al)
        ok(not r.bad and not r.n_writes and not changed(before, mem) and "!! the bytes at 0x%08x are not as expected" % RUNNING in t,
           "%s with Movie running: nothing is written, the message names 0x%08x" % (k, RUNNING))
        mem = with_sensor(on, last=0x8C0, param=0x28C0)
        r, t = go(k, mem, al)
        ok(not r.bad and not r.n_writes and "!! the bytes at 0x%08x are not as expected" % PARAM in t, "%s with another mode in the last parameter block: nothing is written" % k)


def part_guards():
    for k, (name, on) in STEPS.items():
        d, al = SD[k], ALLOW[k]
        base = with_sensor(on)
        snap = base.snapshot()
        wrong = []
        for g in d["guards"]:
            a, b = int(g["ram_address"], 16), bytes.fromhex(g["bytes"])
            for at in {a, a + len(b) - 1}:                   # its first and its last byte
                mem = W.Mem(IMAGE)
                mem.pages = {p: bytearray(x) for p, x in snap.items()}
                mem.write(at, bytes([mem.read(at, 1)[0] ^ 1]))
                before = mem.snapshot()
                r, t = go(k, mem, al)
                if r.bad or r.n_writes or changed(before, mem) or "nothing is written" not in t:
                    wrong.append(hex(at))
        ok(not wrong, "%s with any one of its %d guards wrong (first or last byte): nothing is written %s" % (k, len(d["guards"]), wrong or ""))
        for i, what in ((0, "a descriptor word"), (len(d["sites"]) // 2, "a word in the middle"), (len(d["sites"]) - 3, "a word just before the switches"),
                        (len(d["sites"]) - 2, "set [3]'s switch"), (len(d["sites"]) - 1, "set [2]'s switch")):
            mem = with_sensor(on)
            mem.write(int(d["sites"][i]["ram_address"], 16), b"\x5a\x5a\x5a\x5a")
            before = mem.snapshot()
            r, t = go(k, mem, al)
            ok(not r.bad and not r.n_writes and not changed(before, mem), "%s with %s holding other bytes: nothing is written" % (k, what))


def part_pairs():
    refused = lambda r, t, before, mem: not r.bad and r.n_writes == 0 and not changed(before, mem) and "nothing is written" in t
    for k, (name, on) in STEPS.items():
        for system in ("ntsc", "pal"):
            wrong = []
            for s in [None] + list(SENSOR):
                if s == on:
                    continue
                mem = with_sensor(s, system)
                before = mem.snapshot()
                r, t = go(k, mem, ALLOW[k])
                if not refused(r, t, before, mem):
                    wrong.append(s)
            ok(not wrong, "%s on every other sensor state (%s%s; %s): refused, nothing is written %s"
               % (k, "stock, " if on else "", ", ".join(s + "5" for s in SENSOR if s != on), system, wrong or ""))
    # kit 0.11's record-set steps share the area
    for old in OLD:
        for k, (name, on) in STEPS.items():
            mem = with_sensor(on)
            r, t = go(old, mem, ALLOW[old])
            assert not r.bad and "DONE" in t, old
            before = mem.snapshot()
            r, t = go(k, mem, ALLOW[k])
            ok(refused(r, t, before, mem), "%s on a camera holding kit 0.11's %s: refused, nothing is written" % (k, old))
            mem = with_sensor(on)
            r, t = go(k, mem, ALLOW[k])
            before = mem.snapshot()
            r, t = go(old, mem, ALLOW[old])
            ok(refused(r, t, before, mem), "kit 0.11's %s on a camera holding %s: refused, nothing is written" % (old, k))
    for a, (_, ona) in STEPS.items():
        for b in STEPS:
            if a == b:
                continue
            mem = with_sensor(ona)
            go(a, mem, ALLOW[a])
            before = mem.snapshot()
            r, t = go(b, mem, ALLOW[b])
            ok(refused(r, t, before, mem), "%s on a camera holding %s: refused, nothing is written" % (b, ("%s5 + " % ona if ona else "") + a))
    # the sensor steps on a camera holding the full-height states: a put back there would leave a front end that waits for blocks nobody sends
    for a, (_, ona) in STEPS.items():
        if not ona:
            continue
        for s in SENSOR:
            for lvl in ("5", "6"):
                mem = with_sensor(ona)
                go(a, mem, ALLOW[a])
                before = mem.snapshot()
                r, t = go(s + lvl, mem, {**allowed_sensor(s, "ntsc")})
                whole = state(mem, ALLOW[a]) == "new" and state(mem, allowed_sensor(ona, "ntsc")) == "new"
                ok(not r.bad and whole and not changed(before, mem), "%s%s on a camera holding %s5 + %s: nothing changes" % (s, lvl, ona, a))
    # a sensor step on the control's state: the control changes no table of theirs, so D5 goes in; then Z16 refuses (the control's area)
    mem = with_sensor(None)
    go("A16", mem, ALLOW["A16"])
    r, t = go("D5", mem, allowed_sensor("D", "ntsc"))
    before = mem.snapshot()
    r2, t2 = go("Z16", mem, ALLOW["Z16"])
    ok(not r.bad and "DONE" in t and refused(r2, t2, before, mem), "A16, then D5: D5 is applied (test6 with the control's stock values); Z16 on that is refused")
    # the keep-the-log option next to each: N16 (kit 0.13), and a byte that K16 (kits 0.4 to 0.12) left
    b_ = bytes.fromhex
    for keep, kl in (("K16", {0x1B03134 + j: (0, n) for j, n in enumerate(b_("00004000"))}),
                     ("N16", {0x51116C + j: x for j, x in enumerate(zip(b_("b1150dd4"), b_("b1150de0")))} | {0x4F68F8 + j: x for j, x in enumerate(zip(b_("09d413a0"), b_("09e013a0")))})):
      for k, (_, on) in STEPS.items():
        mem = with_sensor(on)
        r, t = go(keep, mem, kl)
        before = mem.snapshot()
        r2, t2 = go(k, mem, ALLOW[k])
        ok(not r.bad and "DONE" in t and not r2.bad and "DONE" in t2 and set(changed(before, mem)) <= set(ALLOW[k]), "%s (keep the log), then %s: both done, only its own words" % (keep, k))


def part_lost():
    for k, (name, on) in STEPS.items():
        d, al = SD[k], ALLOW[k]
        n = len(d["sites"])
        lines = [int(x["ram_address"], 16) & ~63 for x in d["sites"]]
        table = next((i + 1 for i, x in enumerate(d["sites"]) if x["note"].startswith("picture record")), n // 3)
        for lose, what in ((1, "the first line write"), (n // 2, "a line write in the middle"), (table, "a table's line write" if on else "a record's line write"),
                           (n - 1, "set [3]'s switch"), (n, "set [2]'s switch (the last)")):
            mem = with_sensor(on)
            before = mem.snapshot()
            log = logged(mem)
            r, t = go(k, mem, al, lose=lose)
            undo = [a for a, _ in log[lose - 1:]]
            ok(not r.bad and "NOT DONE: a step failed; every site this run touched was put back" in t and not changed(before, mem) and undo == lines[:lose][::-1],
               "%s with %s lost: everything put back byte for byte, in reverse order%s" % (k, what, " (the switches first)" if lose >= n - 1 else ""))
            if on:
                ok(state(mem, allowed_sensor(on, "ntsc")) == "new", "%s: %s5's state stays whole after it" % (k, on))


PARTS = {"apply": part_apply, "guards": part_guards, "pairs": part_pairs, "lost": part_lost}


def main():
    want = [a for a in sys.argv[1:] if a in PARTS] or list(PARTS)
    for p in want:
        PARTS[p]()
    print("%s: %d checks passed, %d failed" % (" ".join(want), len(passed), len(fail)))
    print("ALL PASS" if not fail else "FAILED: %d" % len(fail))
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
