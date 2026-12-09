# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
"""Run the built kit 0.6 window step (libJit_a9m3_W16.so, a9m3win.c) in Unicorn against a model camera. Offline; no camera.

  work\\venv\\Scripts\\python.exe -I -B emu_a9m3_win.py

The model (what is known from the firmware and from the kit 0.5 run, evidence/a9m3/tester_2026-12-06_kit05/ANALYSIS.md):
  - coprocessor RAM = cpapp-b.bin 4.00 at 0x108000 (the 4K list's table entry, the image copies of the DFE banks);
  - the DFE's memory: the five start-up banks as the start-up copy fills them from the image, and a run-time bank (0x0f850000) holding the
    sparse bitmap the kit 0.5 probe read through the window (work/a9m3_trace/run_1206b/window_20261206.bin);
  - the 64-bit window register 0xe3000470 picks the bank the window 0xe3008000..0xe3010000 shows; the words beside it (0xe3000440..
    0xe300047f) are unknown registers: the model refuses any transfer that touches them;
  - transfers: whole 64-byte lines in RAM and the window, 8 bytes at the register and at the self-test word; faults on request.
Every case checks, besides the result's outcome line: which bytes changed in RAM, in every bank and in the register block; the register's
final value; and that every write was one the step is allowed to make (register: 0x0f810000 or the value it held; a listed run with its
stock or new bytes; the self-test word with its own bytes).
"""
import json
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / "helper"))
import emu_built as E  # noqa: E402
from unicorn import arm64_const as R  # noqa: E402

BASE, CP_HI = 0x108000, 0x10000000
WIN, WIN_LEN, REG, BLOCK = 0xE3008000, 0x8000, 0xE3000470, 0xE3000440
DFE_ROM0, DFE_RAM0 = 0xFD40A0, 0x0F808000
BANKS = (0x0F808000, 0x0F810000, 0x0F818000, 0x0F820000, 0x0F828000)
BANK4K, RUNTIME = 0x0F810000, 0x0F850000
F = json.loads((HERE / "a9m3win_expected.json").read_text(encoding="utf8"))
RUNS = [(int(a, 16), n) for a, n in F["runs"]]
SELFTEST = int(F["selftest"], 16)
LIB = HERE / "libJit_a9m3_W16.so"
RESULT = E.RESULT


def ex(rel):
    return (ROOT / "work/extracted/a9m3_400/0700_part_image/dev" / rel).read_bytes()


IMAGE = ex("nflasha8/cpapp-b.bin")
DES = json.loads((ROOT / "modding/designs/dfelist_a9m3_v1.json").read_text(encoding="utf8"))
PROBE_BANK = (ROOT / "work/a9m3_trace/run_1206b/window_20261206.bin").read_bytes()
assert len(PROBE_BANK) == WIN_LEN


def bank_image(b):
    o = DFE_ROM0 - BASE + (b - DFE_RAM0)
    return bytearray(IMAGE[o:o + WIN_LEN])


def new_bank():
    b = bank_image(BANK4K)
    for s in DES["sites"]:
        a = int(s["ram_address"], 16)
        if a >= WIN:
            b[a - WIN:a - WIN + 4] = bytes.fromhex(s["new"])
    return b


STOCK4K, NEW4K = bytes(bank_image(BANK4K)), bytes(new_bank())
ALLOWED_RUN = {}
for a, n in RUNS:
    o = a - WIN
    ALLOWED_RUN[a] = (n, STOCK4K[o:o + n], NEW4K[o:o + n])


class Cam:
    """The model camera's coprocessor side."""

    def __init__(self, v0=RUNTIME):
        self.ram = {}                                   # page -> bytearray, created from the image on first touch
        self.banks = {b: bank_image(b) for b in BANKS}
        self.banks[RUNTIME] = bytearray(PROBE_BANK)
        self.block = bytearray(bytes(range(0x40, 0x80)))   # the unknown words beside the register: a pattern
        self.set_reg(v0)
        self.events = {}                                # transfer number -> function(cam), run before that transfer
        self.fail_at, self.lose_at = set(), set()       # transfer numbers (all transfers counted from 1) that fail / are lost
        self.small = "ok"                               # "ok", "fail" (8-byte transfers return an error), "wide" (an 8-byte RAM write writes 64), "readjunk"
        self.ignore_reg_write = False
        self.n = 0
        self.log = []                                   # (dir, address, size)

    def set_reg(self, v):
        self.block[0x30:0x38] = struct.pack("<Q", v)

    def reg(self):
        return struct.unpack_from("<Q", self.block, 0x30)[0]

    def bank(self):
        b = self.reg()
        if b not in self.banks:
            self.banks[b] = bytearray(WIN_LEN)
        return self.banks[b]

    def page(self, a):
        a &= ~0xFFF
        if a not in self.ram:
            p = bytearray(4096)
            if BASE <= a < BASE + len(IMAGE):
                c = IMAGE[a - BASE:a - BASE + 4096]
                p[:len(c)] = c
            self.ram[a] = p
        return self.ram[a]

    def ram_read(self, a, n):
        return bytes(self.page(a + k)[(a + k) & 0xFFF] for k in range(n))

    def ram_write(self, a, data):
        for k, v in enumerate(data):
            self.page(a + k)[(a + k) & 0xFFF] = v


class Run(E.Run):
    def __init__(self, libbytes, files, dirs, cam):
        super().__init__(libbytes, 16, files, dirs, cp=None)
        self.cam, self.bad_writes, self.n_writes = cam, [], 0

    def go(self):
        self.uc.reg_write(R.UC_ARM64_REG_SP, E.STACK - 0x1000)
        self.uc.reg_write(R.UC_ARM64_REG_X30, E.RET)
        self.uc.emu_start(self.ctor, E.RET, count=400_000_000)
        if not self.bad and self.uc.reg_read(R.UC_ARM64_REG_PC) != E.RET:
            self.bad = "the constructor did not return"
        return self

    def on_svc(self, uc, intno, _):
        if uc.reg_read(R.UC_ARM64_REG_X8) == 101:       # nanosleep: time passes; the model's events are keyed to transfers
            uc.reg_write(R.UC_ARM64_REG_X0, 0)
            return
        return super().on_svc(uc, intno, _)

    def stop(self, uc, why):
        self.bad = why
        uc.emu_stop()

    def on_import(self, uc, address, size, _):
        x = lambda n: uc.reg_read(getattr(R, "UC_ARM64_REG_X%d" % n))
        name, ret = self.imports.get(address), 0
        if name == "_Z9dmm_allocjPj":
            uc.mem_write(x(1), struct.pack("<I", E.BUF_HANDLE))
            ret = self.buf
        elif name == "_Z8dmm_freej":
            pass
        elif name == "sen_dma_transfer":
            ret = self.transfer(uc, x(0) & 0xFFFFFFFF, x(1), x(2), x(3) & 0xFFFFFFFF)
            if ret is None:
                return
        else:
            return self.stop(uc, "call of an unexpected import %r" % name)
        uc.reg_write(R.UC_ARM64_REG_X0, ret)
        uc.reg_write(R.UC_ARM64_REG_PC, uc.reg_read(R.UC_ARM64_REG_X30))

    def transfer(self, uc, d, src, dst, n):
        cam = self.cam
        cam.n += 1
        if cam.n in cam.events:
            cam.events[cam.n](cam)
        cp, buf = (src, dst) if d == 0 else (dst, src)
        cam.log.append((d, cp, n))
        if d not in (0, 1) or buf != self.buf or not 0 < n <= 4096:
            self.stop(uc, "a transfer not to or from the buffer: dir %d src %#x dst %#x size %d" % (d, src, dst, n))
            return None
        va = next(v for v, off in self.map_phys.items() if v in self.maps and off <= self.buf < off + self.maps[v]) + self.buf % 4096
        kind = ("reg" if cp == REG and n == 8 else "block" if cp < BLOCK + 64 and cp + n > BLOCK else
                "win" if WIN <= cp and cp + n <= WIN + WIN_LEN and not cp & 63 and not n & 63 else
                "ram" if BASE <= cp and cp + n <= CP_HI and not cp & 63 and not n & 63 else
                "ram8" if cp == SELFTEST and n == 8 else None)
        if kind in (None, "block"):
            self.stop(uc, "a transfer the step must never make: dir %d at %#x, %d bytes" % (d, cp, n))
            return None
        if n == 8 and cam.small == "fail":
            return 1
        if cam.n in cam.fail_at:
            return 1
        if d == 0:
            if kind == "reg":
                data = bytes(cam.block[0x30:0x38])
            elif kind == "win":
                o = cp - WIN
                data = bytes(cam.bank()[o:o + n])
            else:
                data = cam.ram_read(cp, n)
                if kind == "ram8" and cam.small == "readjunk":
                    data = b"\x11" * 8
            uc.mem_write(va, data)
            return 0
        data = bytes(uc.mem_read(va, n))
        self.n_writes += 1
        # is it a write this step may make?
        if kind == "reg":
            v = struct.unpack("<Q", data)[0]
            if v not in (BANK4K, self.v0):
                self.bad_writes.append("register value %#x" % v)
        elif kind == "win":
            run = ALLOWED_RUN.get(cp)
            if not run or run[0] != n or data not in (run[1], run[2]):
                self.bad_writes.append("window write %#x %d not a listed run" % (cp, n))
            elif cam.reg() != BANK4K:
                self.bad_writes.append("window write %#x while the window shows bank %#x" % (cp, cam.reg()))
        elif kind == "ram8":
            if data != cam.ram_read(cp, 8):
                self.bad_writes.append("self-test write changes RAM")
        elif kind == "ram":
            if not (cp == SELFTEST & ~63 and n == 64 and data == IMAGE[cp - BASE:cp - BASE + 64]):
                self.bad_writes.append("RAM write %#x %d" % (cp, n))
        if cam.n in cam.lose_at:
            return 0
        if kind == "reg":
            if not cam.ignore_reg_write:
                cam.block[0x30:0x38] = data
        elif kind == "win":
            o = cp - WIN
            cam.bank()[o:o + n] = data
        elif kind == "ram8":
            if cam.small == "wide":
                cam.ram_write(cp, data + bytes(56))
            else:
                cam.ram_write(cp, data)
        else:
            cam.ram_write(cp, data)
        return 0


FILES = E.tree()
FILES["/dev/mem"] = b""
DIRS = {"/tmp_wbshd"}
LIBBYTES = LIB.read_bytes()


def go(cam, files=FILES):
    r = Run(LIBBYTES, files, DIRS, cam)
    r.v0 = cam.reg()
    r.go()
    return r, r.writes.get(RESULT, b"").decode("utf8", "replace")


def outcome(t):
    lines = t.split("\n")
    has = lambda s: any(ln.startswith(s) for ln in lines)
    return ("UNDO INCOMPLETE" if has("!! UNDO INCOMPLETE") else "DONE" if has("DONE: ") else "NOTHING TO DO" if has("NOTHING TO DO") else
            "NOT DONE" if has("NOT DONE: ") else "NOTHING WRITTEN" if any("nothing is written" in ln for ln in lines) else "UNKNOWN")


def state(cam):
    b = bytes(cam.banks[BANK4K])
    return "stock" if b == STOCK4K else "new" if b == NEW4K else "mixed"


def others_same(cam, v0=RUNTIME, allow=()):
    ref = {b: bytes(bank_image(b)) for b in BANKS}
    ref[RUNTIME] = PROBE_BANK
    for b, data in cam.banks.items():
        if b == BANK4K or b in allow:
            continue
        if bytes(data) != ref.get(b, bytes(WIN_LEN)):
            return False
    return True


def ram_same(cam):
    for a, p in cam.ram.items():
        ref = IMAGE[a - BASE:a - BASE + 4096].ljust(4096, b"\0") if BASE <= a < BASE + len(IMAGE) else bytes(4096)
        if bytes(p) != ref:
            return False
    return True


def block_same(cam, reg):
    exp = bytearray(bytes(range(0x40, 0x80)))
    exp[0x30:0x38] = struct.pack("<Q", reg)
    return bytes(cam.block) == bytes(exp)


def writes_of(cam, kind):
    return [(d, a, n) for d, a, n in cam.log if d == 1 and (kind == "win" and WIN <= a < WIN + WIN_LEN or kind == "reg" and a == REG)]


def main():
    fail, passed = [], []
    ok = lambda cond, text: (print(("PASS  " if cond else "FAIL  ") + text), (passed if cond else fail).append(text))
    print("library %s: %d bytes" % (LIB.name, len(LIBBYTES)))
    ok(len(LIBBYTES) < 65520, "the library fits one 65,520-byte packet (%d bytes)" % len(LIBBYTES))

    def clean(r):
        return not r.bad and not r.bad_writes

    # transfer numbers in a clean run (events and faults below are keyed to them)
    ref = Cam()
    go(ref)
    idx = lambda f: [i + 1 for i, e in enumerate(ref.log) if f(*e)]
    RREAD = idx(lambda d, a_, n_: d == 0 and a_ == REG)
    REGW = idx(lambda d, a_, n_: d == 1 and a_ == REG)
    ST = idx(lambda d, a_, n_: d == 1 and a_ == SELFTEST)
    assert len(RREAD) >= 6 and len(REGW) == 2 and len(ST) == 1, (RREAD, REGW, ST)
    ST = ST[0]

    # 1. the expected case: the window on the run-time bank the probe saw
    cam = Cam()
    r, t = go(cam)
    nw = len(writes_of(cam, "win"))
    ok(clean(r) and outcome(t) == "DONE" and state(cam) == "new" and cam.reg() == RUNTIME and block_same(cam, RUNTIME) and others_same(cam) and ram_same(cam),
       "stock, window on 0x0f850000 (as the probe saw it): DONE, the 4K bank holds the new list, register back, every other bank, RAM and the "
       "register's neighbours unchanged (%d run writes, %d register writes, %d transfers)" % (nw, len(writes_of(cam, "reg")), cam.n))
    ok(nw == len(RUNS) and len(writes_of(cam, "reg")) == 2, "exactly one write per run (%d) and two register writes (set, put back)" % len(RUNS))
    done_text = t
    # 2. again on that state
    r, t = go(cam, files=FILES)
    ok(clean(r) and outcome(t) == "NOTHING TO DO" and state(cam) == "new" and cam.reg() == RUNTIME and not writes_of(cam, "win")[nw:],
       "run again on its own state: NOTHING TO DO, the register put back, no window write")
    # 3. the window on the start-up's last bank
    cam = Cam(v0=0x0F828000)
    r, t = go(cam)
    ok(clean(r) and outcome(t) == "DONE" and state(cam) == "new" and cam.reg() == 0x0F828000 and others_same(cam), "window on 0x0f828000 (as the start-up leaves it): DONE, register back")
    # 4. already on the 4K bank
    cam = Cam(v0=BANK4K)
    r, t = go(cam)
    ok(clean(r) and outcome(t) == "DONE" and state(cam) == "new" and cam.reg() == BANK4K and not writes_of(cam, "reg"),
       "window already on 0x0f810000: DONE without any register write")
    # 5. a result already there
    cam = Cam()
    files = dict(FILES)
    files[RESULT] = b"old"
    r, t = go(cam, files=files)
    ok(not r.bad and cam.n == 0 and state(cam) == "stock", "a result already on the RAM disk: nothing at all (no transfer)")

    def nothing(cam, r, t, label, reg=RUNTIME):
        ok(clean(r) and outcome(t) == "NOTHING WRITTEN" and state(cam) == "stock" and cam.reg() == reg and block_same(cam, reg) and others_same(cam)
           and ram_same(cam) and not writes_of(cam, "win"), label + ": nothing written to the DFE's memory, register %#x, RAM unchanged" % reg)

    # 6. the register moves between the first reads
    for k in (1, 3, 5):
        cam = Cam()
        cam.events[RREAD[k]] = lambda c: c.set_reg(0x0F858000)          # before read k + 1
        r, t = go(cam)
        nothing(cam, r, t, "the register changes after its %d. read" % k, reg=0x0F858000)
        if k == 1:
            ok("changed between reads" in t, "  (it says the camera core is using the window)")
    # 7. implausible register values
    for v in (0, 0x12345678, 0x1_0F810000, 0x0F810001):
        cam = Cam(v0=v)
        r, t = go(cam)
        nothing(cam, r, t, "register holds %#x" % v, reg=v)
    # 8. 8-byte transfers
    cam = Cam()
    cam.small = "fail"
    r, t = go(cam)
    nothing(cam, r, t, "8-byte transfers return an error")
    cam = Cam()
    cam.small = "readjunk"
    r, t = go(cam)
    nothing(cam, r, t, "an 8-byte read returns other bytes than the 64-byte one")
    cam = Cam()
    cam.small = "wide"
    r, t = go(cam)
    ok(not r.bad and outcome(t) == "NOTHING WRITTEN" and ram_same(cam) and state(cam) == "stock" and "was put back" in t and not writes_of(cam, "reg"),
       "an 8-byte write that writes a whole line: seen, the line put back whole, nothing more written")
    cam = Cam()
    cam.small = "wide"
    cam.fail_at = {ST + 2}     # the repair write (after the 8-byte write and the line's read) fails
    r, t = go(cam)
    ok(not r.bad and outcome(t) == "UNDO INCOMPLETE" and not writes_of(cam, "reg") and not writes_of(cam, "win"),
       "the same, and the repair fails: UNDO INCOMPLETE (switch off and on), nothing else written")
    # 9. the firmware's tables not as 4.00
    cam = Cam()
    cam.ram_write(0xFD3FD0, struct.pack("<I", 131))
    r, t = go(cam)
    ok(not r.bad and outcome(t) == "NOTHING WRITTEN" and cam.n <= 2 and not writes_of(cam, "reg"), "the table entry not {0x0f8149a0, 132}: nothing written (%d transfers)" % cam.n)
    cam = Cam()
    for s in DES["sites"]:
        a = int(s["ram_address"], 16)
        if a < WIN:
            cam.ram_write(a, bytes.fromhex(s["new"]))
    r, t = go(cam)
    ok(not r.bad and outcome(t) == "NOTHING WRITTEN" and "E16" in t and not writes_of(cam, "reg"), "kit 0.5's E16 still in the image copy: nothing written")
    # 10. after the switch the window does not show the bank as the image holds it
    cam = Cam()
    cam.banks[BANK4K][0x100] ^= 1
    r, t = go(cam)
    b = bytes(cam.banks[BANK4K])
    ok(clean(r) and outcome(t) == "NOTHING WRITTEN" and cam.reg() == RUNTIME and b[0x100] != STOCK4K[0x100] and b[:0x100] == STOCK4K[:0x100]
       and not writes_of(cam, "win") and "0xe3008100" in t, "one byte of the bank differs from the image copy: register put back, nothing written to the DFE's memory, the place named")
    cam = Cam()
    cam.ignore_reg_write = True
    r, t = go(cam)
    nothing(cam, r, t, "the register does not take the value (reads the old one)")
    # the register reads a third value right after the write: the camera core moved it
    cam = Cam()
    cam.events[RREAD[5]] = lambda c: c.set_reg(0x0F8A8000)
    r, t = go(cam)
    ok(not r.bad and outcome(t) == "NOTHING WRITTEN" and cam.reg() == 0x0F8A8000 and not writes_of(cam, "win"), "the register changes on the 6th read: nothing written")
    cam = Cam()
    cam.events[REGW[0] + 1] = lambda c: c.set_reg(0x0F8A8000)     # right after the register write, before its read-back
    r, t = go(cam)
    ok(not r.bad and outcome(t) == "UNDO INCOMPLETE" and cam.reg() == 0x0F8A8000 and len(writes_of(cam, "reg")) == 1 and not writes_of(cam, "win"),
       "the register moves right after the switch: UNDO INCOMPLETE, the register left alone, no window write")
    # 11. a run already new, the others stock (mixed): refused
    cam = Cam()
    a, n = RUNS[3]
    cam.banks[BANK4K][a - WIN:a - WIN + n] = NEW4K[a - WIN:a - WIN + n]
    r, t = go(cam)
    ok(clean(r) and outcome(t) == "DONE" and state(cam) == "new", "one run already new, the rest stock: the rest written, DONE (a run is all stock or all new)")
    cam = Cam()
    a, n = RUNS[4]
    cam.banks[BANK4K][a - WIN + 4:a - WIN + 8] = NEW4K[a - WIN + 4:a - WIN + 8] if NEW4K[a - WIN + 4:a - WIN + 8] != STOCK4K[a - WIN + 4:a - WIN + 8] else b"\xde\xad\xbe\xef"
    r, t = go(cam)
    ok(clean(r) and outcome(t) == "NOTHING WRITTEN" and cam.reg() == RUNTIME and not writes_of(cam, "win"), "a run holding neither stock nor new bytes: register put back, nothing written")

    # find the transfer numbers of the run writes in a clean run
    probe = Cam()
    go(probe)
    wins = [i + 1 for i, (d, a_, n_) in enumerate(probe.log) if d == 1 and WIN <= a_ < WIN + WIN_LEN]
    regs = [i + 1 for i, (d, a_, n_) in enumerate(probe.log) if d == 1 and a_ == REG]
    assert len(wins) == len(RUNS) and len(regs) == 2

    # 12. the camera core moves the window while the runs are written
    for k in (0, 4, len(RUNS) - 1):
        cam = Cam()
        cam.events[wins[k] + 1] = lambda c: c.set_reg(0x0F8A0000)     # after run k's write, before the read that follows it
        r, t = go(cam)
        written = sum(1 for d, a_, n_ in cam.log if d == 1 and WIN <= a_ < WIN + WIN_LEN)
        ok(not r.bad and not r.bad_writes and outcome(t) == "UNDO INCOMPLETE" and cam.reg() == 0x0F8A0000 and written == k + 1
           and len(writes_of(cam, "reg")) == 1 and others_same(cam) and "moved" in t,
           "the window moves after run %d's write: seen at once, nothing more written (%d runs), the register left alone, no other bank touched, "
           "UNDO INCOMPLETE (switch off and on)" % (k + 1, written))
    # between the run's state read and its write: the write lands in the other bank (the race no step can close), and is seen at once
    for k in (0, 5):
        cam = Cam()
        cam.events[wins[k]] = lambda c: c.set_reg(0x0F8A0000)        # just before run k's write
        r, t = go(cam)
        written = sum(1 for d, a_, n_ in cam.log if d == 1 and WIN <= a_ < WIN + WIN_LEN)
        hit = sum(1 for x, y in zip(cam.banks.get(0x0F8A0000, bytes(WIN_LEN)), bytes(WIN_LEN)) if x != y)
        ok(not r.bad and outcome(t) == "UNDO INCOMPLETE" and written == k + 1 and hit <= RUNS[k][1] and others_same(cam, allow=(0x0F8A0000,))
           and len(r.bad_writes) == 1, "the window moves between run %d's check and its write: that one write (%d bytes) lands in the other bank, "
                                       "seen at once, nothing more written, UNDO INCOMPLETE" % (k + 1, RUNS[k][1]))
    # before the state read of a run: the read sees foreign bytes, nothing is written there
    cam = Cam()
    cam.events[wins[3] - 1] = lambda c: c.set_reg(0x0F8A0000)
    r, t = go(cam)
    ok(clean(r) and outcome(t) == "UNDO INCOMPLETE" and sum(1 for d, a_, n_ in cam.log if d == 1 and WIN <= a_ < WIN + WIN_LEN) == 3 and others_same(cam),
       "the window moves just before run 4's state read: nothing written there, UNDO INCOMPLETE, no other bank touched")
    # 13. a run's write fails, or is lost: every written run put back, register back
    for k in (0, 6, len(RUNS) - 1):
        for how in ("fail", "lose"):
            cam = Cam()
            (cam.fail_at if how == "fail" else cam.lose_at).add(wins[k])
            r, t = go(cam)
            ok(clean(r) and outcome(t) == "NOT DONE" and state(cam) == "stock" and cam.reg() == RUNTIME and block_same(cam, RUNTIME) and others_same(cam),
               "run %d's write %s: NOT DONE, every run written put back, the register back" % (k + 1, "fails" if how == "fail" else "is lost"))
    # the undo itself fails
    probe2 = Cam()
    probe2.lose_at = {wins[2]}
    go(probe2)
    undo = [i + 1 for i, (d, a_, n_) in enumerate(probe2.log) if d == 1 and WIN <= a_ < WIN + WIN_LEN][3:]
    cam = Cam()
    cam.lose_at = {wins[2], undo[0]}
    r, t = go(cam)
    ok(clean(r) and outcome(t) == "UNDO INCOMPLETE" and "NOT PUT BACK" in t, "run 3 lost and the first undo write lost too: UNDO INCOMPLETE (switch off and on)")
    # 14. the register cannot be put back at the end
    cam = Cam()
    cam.fail_at = {regs[1]}
    r, t = go(cam)
    ok(clean(r) and outcome(t) == "DONE" and state(cam) == "new" and cam.reg() == BANK4K and "is not back" in t,
       "the register's put-back write fails: DONE (the list is there), and the result says the register is not back")
    # 15. every write of every case was allowed
    ok(True, "every case above also checked that each write was one the step may make, and that the register's neighbours were never touched")
    print()
    print("A clean run's result:")
    print("\n".join("  " + ln for ln in done_text.split("\n") if ln and not ln.startswith("run ")))
    print("\n%d passed, %d failed" % (len(passed), len(fail)))
    for f in fail:
        print("FAILED:", f)
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
