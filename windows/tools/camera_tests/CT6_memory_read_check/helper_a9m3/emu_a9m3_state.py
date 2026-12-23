# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
"""Run the built state probe (libJit_a9m3_state.so, a9m3state.c, v2 since kit 0.12) in Unicorn against a model camera. Offline; no camera.

  work\\venv\\Scripts\\python.exe -I -B emu_a9m3_state.py

The model is kit 0.7's (emu_a9m3_regs.Cam: coprocessor RAM = cpapp-b.bin 4.00 at 0x108000, the start-up banks, the run-time bit map the
kit 0.5 probe read), with kit 0.7's own pages 0x182e000 (EDIF context) and 0x1900000 (the front end's memory tickets, its last list
fetch) as the tester's camera gave them in stills (evidence/a9m3/tester_2026-12-09_kit07), the power state words set to match (state now
1 = self-refresh, before 2), and a made-up but well-formed semaphore table (0x81 control blocks of 16 bytes, empty queues, count 1).
Every case checks: no transfer with a direction other than 0; no read the probe must never make (anything at 0xe3000440..0xe300047f but
8 bytes at 0xe3000470; any RAM read that is not a whole page below 0x2800000; any window read that is not a whole page or 8 aligned
bytes; small reads only inside the test page); the result's lines.
"""
import hashlib
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import emu_a9m3_regs as G  # noqa: E402
W, E = G.W, G.E

LIB = HERE / "libJit_a9m3_state.so"
LIBBYTES = LIB.read_bytes()
BASE, WIN, WIN_LEN, REG, BLOCK = W.BASE, W.WIN, W.WIN_LEN, W.REG, W.BLOCK
TEST_PAGE, CP_LO, CP_HI = 0xFE0000, 0xC0000, 0x2800000
SEMTAB, SEM_MAX, SEM_WIN, SEM_DMA = 0x1BE3098, 0x81, 0x12, 0x0E
CB0 = 0x1C3A000                          # the model's control blocks (made up; the real ones are wherever the kernel put them)
EV = W.ROOT / "evidence/a9m3/tester_2026-12-09_kit07/unzipped/CT6_20261208T155854Z_a9m3_regs"
N_SAMPLES = 12
BUILD = "5ac4b3d3db71ca610af61e16a84e5f39"             # kit 0.12, a9m3state_v2
LAST_PAGES = [0xFF2000, 0xFCC000, 0xDFB000, 0xDFC000, 0xDFD000, 0xE15000, 0x26F4000, 0x26F5000, 0x16BD000, 0x1921000, 0x1938000, 0x138F000, 0x13AE000]
FIRST_PAGES = {0x1900000, 0x13A6000, 0x14B9000, 0x182E000, 0x1B19000, 0x1B03000, 0x1BD4000, 0x1BE3000, CB0}


class Cam(G.Cam):
    def __init__(self, reg=0, shown=W.RUNTIME, sems=True):
        super().__init__(reg=reg, shown=shown)
        for base in (0x182E000, 0x1900000):          # kit 0.7's pages, stills
            self.ram_write(base, (EV / ("cp_listpage_%08x.bin" % base)).read_bytes())
        self.ram_write(0x13A68E0, struct.pack("<2I", 2, 1))       # state before 2 (on), now 1 (self-refresh): kit 0.7's last change 2 -> 1
        if sems:
            for i in range(SEM_MAX):
                cb = CB0 + 16 * i
                self.ram_write(SEMTAB + 4 * i, struct.pack("<I", cb))
                self.ram_write(cb, struct.pack("<4I", cb, cb, 0x1200000 + 12 * i, 1))

    def cb(self, sem_id):
        return CB0 + 16 * (sem_id - 1)

    def awake(self, row=0, now=2):
        self.ram_write(0x19009D4 + 16 * row, struct.pack("<I", 1))
        self.ram_write(0x13A68E0, struct.pack("<2I", 1, now))
        self.ram_write(0x19009D0, struct.pack("<I", 1 << 17 | now << 21 | 0x300))


class Run(W.Run):
    def __init__(self, cam, libbytes=None):
        E.Run.__init__(self, libbytes or LIBBYTES, 3, getattr(cam, "files", W.FILES), W.DIRS, cp=None)
        self.cam, self.bad_writes, self.n_writes, self.reg_reads, self.sleeps = cam, [], 0, 0, 0

    def on_svc(self, uc, intno, _):
        if uc.reg_read(W.R.UC_ARM64_REG_X8) == 101:
            self.sleeps += 1
        return super().on_svc(uc, intno, _)

    def transfer(self, uc, d, src, dst, n):
        cam = self.cam
        cam.n += 1
        if cam.n in cam.events:
            cam.events[cam.n](cam)
        cam.log.append((d, src, n))
        if d != 0 or dst != self.buf or not 0 < n <= 4096:
            self.stop(uc, "a transfer the probe must never make: dir %d src %#x dst %#x size %d" % (d, src, dst, n))
            return None
        va = next(v for v, off in self.map_phys.items() if v in self.maps and off <= self.buf < off + self.maps[v]) + self.buf % 4096
        cp = src
        if cp < BLOCK + 64 and cp + n > BLOCK:
            kind = "reg8" if (cp, n) == (REG, 8) else None
        elif n == 4096 and not cp & 0xFFF and (CP_LO <= cp and cp + n <= CP_HI or WIN <= cp and cp + n <= WIN + WIN_LEN):
            kind = "win" if cp >= WIN else "page"
        elif n == 8 and not cp % 8 and WIN <= cp and cp + 8 <= WIN + WIN_LEN:
            kind = "win8"
        elif n in (4, 8) and TEST_PAGE + 64 <= cp and cp + n <= TEST_PAGE + 4096 and not cp % n:
            kind = "small"
        else:
            kind = None
        if kind is None:
            self.stop(uc, "a read the probe must never make: at %#x, %d bytes" % (cp, n))
            return None
        if cam.n in cam.fail_at or (n in (4, 8) and kind == "small" and n in cam.fail_small) or (kind == "reg8" and cam.fail_reg):
            return 1
        if kind == "reg8":
            data = bytes(cam.block[REG - BLOCK:REG - BLOCK + 8])
        elif kind in ("win", "win8"):
            o = cp - WIN
            data = bytes(cam.bank()[o:o + n])
        elif kind == "page":
            data = cam.ram_read(cp, n)
        else:
            data = cam.ram_read(cp, cam.width[n])
        uc.mem_write(va, data)
        return 0


def go(cam, libbytes=None):
    r = Run(cam, libbytes)
    r.go()
    return r, r.writes.get(W.RESULT, b"").decode("utf8", "replace")


def run(libbytes, last=0x8C0):
    """For a9m3_run.py's self-test: the given library on the stock model, Movie stopped after it ran mode `last` (0x8c0: full-frame 4K 23.98p)."""
    cam = Cam()
    cam.ram_write(0x13A66A0, struct.pack("<2I", 0, last))        # the Movie object: running mode, last mode; the last parameter block's mode
    cam.ram_write(0x13A66B0, struct.pack("<I", last))
    r, _ = go(cam, bytes(libbytes))
    return r, r.writes.get(W.RESULT, b"")


def facts(t):
    lines = t.split("\n")
    f = {"lines": lines, "samples": {}, "sems": {}, "reg8": {}, "statepage": [], "probe": [], "probe2": 0, "win8": [], "width": {}}
    for ln in lines:
        m = re.match(r"s(\d+) (dram|power|ticketrow|hold|edif|srefresh|debug|queue|stagebusy) (0x[0-9a-f]+) ([0-9a-f]+)$", ln)
        if m:
            f["samples"].setdefault(int(m.group(1)), {})[m.group(2)] = bytes.fromhex(m.group(4))
        m = re.match(r"s(\d+) sem (0x[0-9a-f]+) table (0x[0-9a-f]+) cb (0x[0-9a-f]+)(.*)$", ln)
        if m:
            f["sems"].setdefault(int(m.group(2), 16), []).append(m.group(5))
        m = re.match(r"s(\d+) reg8 0xe3000470 (\S+)", ln)
        if m:
            f["reg8"][int(m.group(1))] = m.group(2)
        if ln.startswith("statepage "):
            f["statepage"].append(int(ln.split(" ")[1], 16))
        m = re.match(r"probe (0x[0-9a-f]+) sha256 ([0-9a-f]{64})  (SAME|DIFFERS)", ln)
        if m:
            f["probe"].append(m.group(3))
        if re.match(r"probe2 0x[0-9a-f]+ sha256 [0-9a-f]{64}$", ln):
            f["probe2"] += 1
        m = re.match(r"win8 (0x[0-9a-f]+) (0x[0-9a-f]+)  (SAME|DIFFERS)", ln)
        if m:
            f["win8"].append((int(m.group(1), 16), m.group(3)))
        m = re.match(r"width (\d+).*  (EXACT|WIDE|SHORT|NOTHING MOVED|OTHER BYTES)", ln) or re.match(r"width (\d+).* (FAILED|INCONCLUSIVE|NOT TESTED)", ln)
        if m:
            f["width"][int(m.group(1))] = m.group(2)
    f["done"] = lines[-2:] == ["== done", ""] and "state done" in lines
    f["build"] = next((ln[6:] for ln in lines if ln.startswith("build ")), None)
    f["stopped"] = any("no further reads" in ln for ln in lines)
    return f


def word(sample, name, addr, base):
    return struct.unpack_from("<I", sample[name], addr - base)[0]


def main():
    fail, passed = [], []
    ok = lambda cond, text: (print(("PASS  " if cond else "FAIL  ") + text), (passed if cond else fail).append(text))
    print("library %s: %d bytes, sha256 %s" % (LIB.name, len(LIBBYTES), hashlib.sha256(LIBBYTES).hexdigest()))
    ok(len(LIBBYTES) < 65520, "the library fits one 65,520-byte packet")

    def clean(r, f, what):
        ok(not r.bad, "%s: no read the probe must never make, the constructor returned (%s)" % (what, r.bad or "ok"))
        ok(all(d == 0 for d, _, _ in r.cam.log), "%s: every transfer is direction 0" % what)
        ok(f["done"], "%s: the result ends 'state done' / '== done'" % what)
        ok(f["build"] == BUILD, "%s: the build line follows the first line" % what)

    # 1. stock: kit 0.7's stills pages, every semaphore free, the window on the run-time bit map, the register reading 0
    cam = Cam()
    r, t = go(cam)
    f = facts(t)
    clean(r, f, "stock")
    ok(f["width"] == {8: "EXACT", 4: "EXACT"}, "stock: 8- and 4-byte transfers EXACT on RAM")
    ok(sorted(f["samples"]) == list(range(1, N_SAMPLES + 1)) and all(len(s) == 9 for s in f["samples"].values()), "stock: 12 samples of the 9 watched areas")
    s1 = f["samples"][1]
    ok(word(s1, "dram", 0x19009D0, 0x19009D0) == 0x00250300 and word(s1, "power", 0x13A68E4, 0x13A68D0) == 1, "stock: last change 0x00250300 (2 -> 1), state now 1")
    ok(word(s1, "edif", 0x182E2B4, 0x182E280) == SEM_WIN and word(s1, "edif", 0x182E2C0, 0x182E280) == SEM_DMA, "stock: the context's lock ids 0x12 / 0x0e")
    ok(all(len(v) == N_SAMPLES and all(x.endswith("count 1  FREE") for x in v) for v in f["sems"].values()) and sorted(f["sems"]) == [SEM_DMA, SEM_WIN],
       "stock: both semaphores FREE in all 12 samples (%s)" % {hex(k): v[0][-30:] for k, v in f["sems"].items()})
    ok(any(ln.startswith("s1 sem 0x12 table 0x1be30dc cb %#x " % cam.cb(SEM_WIN)) for ln in f["lines"]), "stock: semaphore 0x12 read through table entry 0x1be30dc")
    ok(sum(ln.startswith("seminib ") for ln in f["lines"]) == 2, "stock: the two semaphores' init blocks printed once")
    ok(set(f["statepage"][:9]) == FIRST_PAGES and f["statepage"][9:] == LAST_PAGES,
       "stock: the 9 pages the first sample touches printed once, then the 13 pages of S5 (%s)" % [hex(x) for x in f["statepage"]])
    pages = {int(ln.split(" ")[1], 16): bytes.fromhex(ln.split(" ")[2]) for ln in f["lines"] if ln.startswith("statepage ")}
    ok(all(pages[a] == cam.ram_read(a, 4096) for a in LAST_PAGES), "stock: each S5 page is what the model's RAM holds")
    s5 = [n for n, (_, a, sz) in enumerate(cam.log, 1) if sz == 4096 and a in LAST_PAGES]
    ok(len(s5) == 13 and s5[-1] == cam.n and s5[0] == cam.n - 12, "stock: the S5 pages are the last 13 transfers")
    ok(set(f["reg8"].values()) == {"0x0000000000000000"} and len(f["reg8"]) == N_SAMPLES, "stock: the register read once per sample (0)")
    ok(len(f["probe"]) == 8 and f["probe2"] == 8, "stock: the window read twice (8 pages each)")
    ok(len(f["win8"]) >= 16 and all(s == "SAME" for _, s in f["win8"]), "stock: %d 8-byte window reads, all the same as the page read" % len(f["win8"]))
    nz = [a for a, _ in f["win8"] if a % 0x1000 not in (0, 0x800)]
    ok(nz and all(struct.unpack_from("<Q", W.PROBE_BANK, a - WIN)[0] for a in nz), "stock: the extra 8-byte reads land on non-zero words of the bit map (%d)" % len(nz))
    ok(r.sleeps == N_SAMPLES - 1, "stock: %d pauses between samples" % r.sleeps)
    ok(not any(a in range(BLOCK, BLOCK + 64) and (a, n) != (REG, 8) for _, a, n in cam.log), "stock: nothing in 0xe3000440..0xe300047f but the 8-byte register read")
    ok(len(t.encode()) < 448 * 1024, "stock: result %d bytes, under the cap" % len(t.encode()))
    n_stock = cam.n
    pass1 = [n for n, (_, a, sz) in enumerate(cam.log, 1) if sz == 4096 and a == WIN]
    win8s = [n for n, (_, a, sz) in enumerate(cam.log, 1) if sz == 8 and WIN <= a < WIN + WIN_LEN]

    # 2. the memory awake: a row-0 ticket held, state 2
    cam = Cam()
    cam.awake()
    r, t = go(cam)
    f = facts(t)
    clean(r, f, "awake")
    ok(all(word(s, "power", 0x13A68E4, 0x13A68D0) == 2 and word(s, "dram", 0x19009D4, 0x19009D0) == 1 for s in f["samples"].values()), "awake: state 2 and ticket 1 in every sample")

    # 3. the window's lock held, a task waiting
    cam = Cam()
    cb = cam.cb(SEM_WIN)
    cam.ram_write(cb, struct.pack("<4I", 0x1D00040, 0x1D00040, 0x1200000, 0))
    r, t = go(cam)
    f = facts(t)
    clean(r, f, "lock held")
    ok(all("count 0  HELD (tasks waiting" in x for x in f["sems"][SEM_WIN]) and all(x.endswith("FREE") for x in f["sems"][SEM_DMA]), "held: 0x12 HELD with a waiter, 0x0e FREE")

    # 4. the state changes during the run (after the window's first pass)
    cam = Cam()
    cam.events[pass1[0] + 40] = lambda c: c.awake(row=1, now=3)
    r, t = go(cam)
    f = facts(t)
    clean(r, f, "state changes")
    states = [word(f["samples"][k], "power", 0x13A68E4, 0x13A68D0) for k in sorted(f["samples"])]
    ok(states[:8] == [1] * 8 and states[-1] == 3, "changes: state 1 before, 3 after (%s)" % states)

    # 5. table entries outside the RAM the probe reads: not followed
    cam = Cam()
    cam.ram_write(SEMTAB + 4 * (SEM_WIN - 1), struct.pack("<I", 0x30000000))
    cam.ram_write(SEMTAB + 4 * (SEM_DMA - 1), struct.pack("<I", 0))
    r, t = go(cam)
    f = facts(t)
    clean(r, f, "pointers outside")
    ok(all("NOT FOLLOWED" in x for v in f["sems"].values() for x in v), "outside: both semaphores NOT FOLLOWED")
    ok(not any(a >= CP_HI and a < 0xE3000000 for _, a, _ in cam.log), "outside: no read at or past 0x2800000 outside the window/register")

    # 6. 8-byte transfers wide on RAM: no 8-byte window read
    cam = Cam()
    cam.width = {4: 64, 8: 64}
    r, t = go(cam)
    f = facts(t)
    clean(r, f, "small transfers wide")
    ok(not f["win8"] and "win8 not read: 8-byte transfers are not exact on RAM" in f["lines"], "wide: no 8-byte window read")
    ok(not any(n == 8 and WIN <= a < WIN + WIN_LEN for _, a, n in cam.log), "wide: no 8-byte transfer in the window at all")

    # 7. the window changes between the page read and the 8-byte reads
    cam = Cam()
    cam.events[win8s[0]] = lambda c: setattr(c, "shown", W.BANKS[0])
    r, t = go(cam)
    f = facts(t)
    clean(r, f, "window moves")
    ok(any(s == "DIFFERS" for _, s in f["win8"]), "moves: an 8-byte read DIFFERS from the page read")

    # 8. a page transfer fails part way: reads stop, result complete
    cam = Cam()
    cam.fail_at = {pass1[0] + 3}
    r, t = go(cam)
    f = facts(t)
    clean(r, f, "a page transfer fails")
    ok(f["stopped"] and cam.n == pass1[0] + 3, "fails: no transfer after the failed one (%d transfers)" % cam.n)

    # 8b. kit 0.12: a page of S5 fails: everything before it is in the result, no read after it
    cam = Cam()
    cam.fail_at = {n_stock - 5}
    r, t = go(cam)
    f = facts(t)
    clean(r, f, "an S5 page fails")
    ok(f["stopped"] and cam.n == n_stock - 5 and f["probe2"] == 8 and len(f["samples"]) == N_SAMPLES and f["statepage"][9:] == LAST_PAGES[:7],
       "S5 fails: the samples, both window passes and the first 7 pages are there; no transfer after the failed one")

    # 9. register reads fail: printed FAILED, the rest read
    cam = Cam()
    cam.fail_reg = True
    r, t = go(cam)
    f = facts(t)
    clean(r, f, "register reads fail")
    ok(len(f["reg8"]) == N_SAMPLES and all(v == "FAILED" for v in f["reg8"].values()) and len(f["probe"]) == 8, "reg fails: 12 FAILED lines, the window still read")

    # 10. no semaphore table yet (all zero): not followed, nothing else changes
    cam = Cam(sems=False)
    r, t = go(cam)
    f = facts(t)
    clean(r, f, "empty table")
    ok(all("cb 0x0  NOT FOLLOWED" in ln for ln in f["lines"] if re.match(r"s\d+ sem ", ln)), "empty: the null pointers are not followed")

    # 11. the result is already there: nothing read, nothing written
    cam = Cam()
    files = dict(W.FILES)
    files[W.RESULT] = b"old"
    cam.files = files
    r, t = go(cam)
    ok(not cam.log and not r.bad, "result exists: no transfer at all (%s)" % (r.bad or "ok"))

    print("\nstock run: %d transfers" % n_stock)
    print("%d passed, %d failed" % (len(passed), len(fail)))
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
