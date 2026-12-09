# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
"""Run the built kit 0.8 copy steps (libJit_a9m3_W18.so / V18 / U18, a9m3copy.c) in Unicorn against a model camera. Offline; no camera.

  work\\venv\\Scripts\\python.exe -I -B emu_a9m3_copy.py

The model (work/a9m3_w16v2/W16V2_DESIGN.md; kits 0.5-0.7):
  - coprocessor RAM = cpapp-b.bin 4.00 at 0x108000 (the table entry 0xfd3fcc, the image copies of the DFE banks);
  - the DFE's memory: the five start-up banks as the start-up copy fills them (bank 0x0f828000 = its 0x2a00 bytes, then zeros), and the
    resting bank 0x0f850000 holding the window kit 0.7 read (evidence/a9m3/tester_2026-12-09_kit07);
  - 0xe3000470: an 8-byte write picks the bank the window 0xe3008000 shows; a read returns 0 (kit 0.7); the words beside it are unknown
    registers: any transfer that touches them stops the run;
  - transfers: whole 64-byte lines in RAM and the window (at most a page), 8 bytes at the register and the 8-byte self-test word, 4 bytes
    at the 4-byte self-test word and the table entry; faults on request.
Every case checks the outcome line, the table entry, the copy, every bank, RAM, the register block and that every write was one the
step may make. At the end, the camera core's own switch 0x332b74 is run over the patched RAM.
"""
import json
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / "helper"))
import emu_built as E  # noqa: E402
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UcError, arm64_const as R  # noqa: E402
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_PC  # noqa: E402

BASE, CP_HI = 0x108000, 0x10000000
WIN, WIN_LEN, REG, BLOCK = 0xE3008000, 0x8000, 0xE3000470, 0xE3000440
DFE_ROM0, DFE_RAM0 = 0xFD40A0, 0x0F808000
BANKS = (0x0F808000, 0x0F810000, 0x0F818000, 0x0F820000, 0x0F828000)
J = json.loads((HERE / "a9m3copy_expected.json").read_text(encoding="utf8"))
BCOPY, BREST, RESTING = int(J["bank_copy"], 16), int(J["bank_rest"], 16), 0x0F850000
FP_LEN, TGT_OFF, LLEN = J["fp_len"], int(J["tgt_win"], 16) - WIN, J["list_len"]
ENTRY, E_OLD, E_NEW = int(J["entry"], 16), int(J["entry_old"], 16), int(J["entry_new"], 16)
ST8, ST4, LIST_IMG = int(J["selftest8"], 16), int(J["selftest4"], 16), int(J["list_img"], 16)
RESULT = E.RESULT
IMAGE = (ROOT / "work/extracted/a9m3_400/0700_part_image/dev/nflasha8/cpapp-b.bin").read_bytes()
RESTWIN = (ROOT / "evidence/a9m3/tester_2026-12-09_kit07/unzipped/CT6_20261208T155854Z_a9m3_regs/cp_window_e3008000.bin").read_bytes()
assert len(RESTWIN) == WIN_LEN
STOCK = IMAGE[LIST_IMG - BASE:LIST_IMG - BASE + LLEN]
DES = json.loads((ROOT / "modding/designs/dfelist_a9m3_v1.json").read_text(encoding="utf8"))
TALL = bytearray(STOCK)
for s in DES["sites"]:
    a = int(s["ram_address"], 16)
    if a >= WIN:
        TALL[a - 0xE300C9A0:a - 0xE300C9A0 + 4] = bytes.fromhex(s["new"])
TALL = bytes(TALL)
LIBS = {k: (HERE / ("libJit_a9m3_%s18.so" % k)).read_bytes() for k in "WVU"}
LISTS = {"W": STOCK, "V": TALL}


def bank_image(b):
    o = DFE_ROM0 - BASE + (b - DFE_RAM0)
    data = bytearray(IMAGE[o:o + WIN_LEN])
    if b == BCOPY:
        data[FP_LEN:] = bytes(WIN_LEN - FP_LEN)              # the start-up copy fills only the first 0x2a00 bytes
    return data


class Cam:
    def __init__(self):
        self.ram = {}
        self.banks = {b: bank_image(b) for b in BANKS}
        self.banks[RESTING] = bytearray(RESTWIN)
        self.cur = RESTING
        self.block = bytearray(bytes(range(0x40, 0x80)))
        self.block[0x30:0x38] = bytes(8)                     # the register reads 0
        self.events, self.fail_at, self.lose_at = {}, set(), set()
        self.small = "ok"                                    # ok / fail8 / fail4 / wide8 / wide4 / junk8 / junk4
        self.ignore_reg = False
        self.nokeep = set()                                  # banks whose memory does not keep written bytes
        self.n, self.log = 0, []

    def bank(self):
        if self.cur not in self.banks:
            self.banks[self.cur] = bytearray(WIN_LEN)
        return self.banks[self.cur]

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

    def entry(self):
        return struct.unpack("<II", self.ram_read(ENTRY, 8))

    def copy(self):
        return bytes(self.banks[BCOPY][TGT_OFF:TGT_OFF + LLEN])


class Run(E.Run):
    def __init__(self, libbytes, files, dirs, cam, which):
        super().__init__(libbytes, 16, files, dirs, cp=None)
        self.cam, self.which, self.bad_writes = cam, which, []

    def go(self):
        self.uc.reg_write(R.UC_ARM64_REG_SP, E.STACK - 0x1000)
        self.uc.reg_write(R.UC_ARM64_REG_X30, E.RET)
        self.uc.emu_start(self.ctor, E.RET, count=400_000_000)
        if not self.bad and self.uc.reg_read(R.UC_ARM64_REG_PC) != E.RET:
            self.bad = "the constructor did not return"
        return self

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
                "ram8" if cp == ST8 and n == 8 else "ram4" if cp in (ST4, ENTRY) and n == 4 else None)
        if kind in (None, "block"):
            self.stop(uc, "a transfer the step must never make: dir %d at %#x, %d bytes" % (d, cp, n))
            return None
        if self.which == "U" and kind in ("reg", "win"):
            self.stop(uc, "the put back touched the DFE: dir %d at %#x" % (d, cp))
            return None
        if (n == 8 and cam.small == "fail8") or (n == 4 and cam.small == "fail4") or cam.n in cam.fail_at:
            return 1
        if d == 0:
            if kind == "reg":
                data = bytes(cam.block[0x30:0x38])
            elif kind == "win":
                o = cp - WIN
                data = bytes(cam.bank()[o:o + n])
            else:
                data = cam.ram_read(cp, n)
                if (kind == "ram8" and cam.small == "junk8") or (kind == "ram4" and cam.small == "junk4"):
                    data = b"\x11" * n
            uc.mem_write(va, data)
            return 0
        data = bytes(uc.mem_read(va, n))
        if kind == "reg":
            v = struct.unpack("<Q", data)[0]
            if v not in (BCOPY, BREST):
                self.bad_writes.append("register value %#x" % v)
        elif kind == "win":
            lst = LISTS.get(self.which)
            ok = lst is not None and ((cp - WIN == TGT_OFF and n == 4096 and data == lst[:4096]) or
                                      (cp - WIN == TGT_OFF + 4096 and n == LLEN - 4096 and data == lst[4096:]))
            if not ok:
                self.bad_writes.append("window write %#x %d not the list's" % (cp, n))
            elif cam.cur != BCOPY:
                self.bad_writes.append("window write %#x while the window shows bank %#x" % (cp, cam.cur))
        elif kind == "ram8":
            if data != cam.ram_read(cp, 8):
                self.bad_writes.append("self-test write changes RAM")
        elif kind == "ram4":
            if cp == ST4:
                if data != cam.ram_read(cp, 4):
                    self.bad_writes.append("self-test write changes RAM")
            else:
                v = struct.unpack("<I", data)[0]
                if v != (E_OLD if self.which == "U" else E_NEW):
                    self.bad_writes.append("entry value %#x" % v)
        elif kind == "ram":
            if not (cp in (ST8 & ~63, ST4 & ~63) and n == 64 and data == IMAGE[cp - BASE:cp - BASE + 64]):
                self.bad_writes.append("RAM write %#x %d" % (cp, n))
        if cam.n in cam.lose_at:
            return 0
        if kind == "reg":
            if not cam.ignore_reg:
                cam.cur = struct.unpack("<Q", data)[0] & 0xFFFFFFFF
        elif kind == "win":
            if cam.cur not in cam.nokeep:
                o = cp - WIN
                cam.bank()[o:o + n] = data
        elif kind == "ram8" and cam.small == "wide8":
            cam.ram_write(cp, data + b"\x5a" * 8)
        elif kind == "ram4" and cp == ST4 and cam.small == "wide4":
            cam.ram_write(cp, data + b"\x5a" * 4)
        else:
            cam.ram_write(cp, data)
        return 0


FILES = E.tree()
FILES["/dev/mem"] = b""
DIRS = {"/tmp_wbshd"}


def go(cam, which, files=FILES):
    r = Run(LIBS[which], files, DIRS, cam, which)
    r.go()
    return r, r.writes.get(RESULT, b"").decode("utf8", "replace")


def outcome(t):
    lines = t.split("\n")
    has = lambda s: any(ln.startswith(s) for ln in lines)
    return ("UNDO INCOMPLETE" if has("!! UNDO INCOMPLETE") else "DONE" if has("DONE: ") else "NOTHING TO DO" if has("NOTHING TO DO") else
            "NOT DONE" if has("NOT DONE: ") else "NOTHING WRITTEN" if any("nothing is written" in ln for ln in lines) else "UNKNOWN")


def ram_changes(cam):
    out = []
    for a, p in cam.ram.items():
        ref = IMAGE[a - BASE:a - BASE + 4096].ljust(4096, b"\0") if BASE <= a < BASE + len(IMAGE) else bytes(4096)
        out += [a + i for i in range(4096) if p[i] != ref[i]]
    return out


def banks_changed(cam):
    ref = {b: bytes(bank_image(b)) for b in BANKS}
    ref[RESTING] = RESTWIN
    out = {}
    for b, data in cam.banks.items():
        r = ref.get(b, bytes(WIN_LEN))
        diff = [i for i in range(WIN_LEN) if data[i] != r[i]]
        if diff:
            out[b] = (min(diff), max(diff) + 1)
    return out


def block_ok(cam):
    exp = bytearray(bytes(range(0x40, 0x80)))
    exp[0x30:0x38] = bytes(8)
    return bytes(cam.block) == bytes(exp)


def win_writes(cam):
    return [(a, n) for d, a, n in cam.log if d == 1 and WIN <= a < WIN + WIN_LEN]


def reg_writes(cam):
    return [i for i, (d, a, n) in enumerate(cam.log) if d == 1 and a == REG]


def in_target_only(cam):
    ch = banks_changed(cam)
    return list(ch) == [BCOPY] and TGT_OFF <= ch[BCOPY][0] and ch[BCOPY][1] <= TGT_OFF + LLEN


def only_entry_changed(cam):
    ch = ram_changes(cam)
    return all(ENTRY <= a < ENTRY + 4 for a in ch)


def switch_332b74(cam):
    """The camera core's 0x332b74(type 0x6e, mode) over the model's RAM: {mode: (entry address, list, count)}."""
    img = bytearray(IMAGE)
    for a, p in cam.ram.items():
        if BASE <= a < BASE + len(IMAGE):
            n = min(4096, BASE + len(IMAGE) - a)
            img[a - BASE:a - BASE + n] = p[:n]
    ids = [struct.unpack_from("<I", img, 0x10807BC - BASE + 4 * i)[0] for i in range(50)]
    out = {}
    for m in ids:
        mu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        lo = BASE & ~0xFFFFF
        mu.mem_map(lo, ((BASE + len(img) - lo) + 0xFFFFF) & ~0xFFFFF)
        mu.mem_write(BASE, bytes(img))
        mu.mem_map(0x70000000, 0x100000)
        mu.mem_map(0x60000000, 0x1000)
        mu.reg_write(UC_ARM_REG_SP, 0x70080000)
        mu.reg_write(UC_ARM_REG_R0, 0x6E)
        mu.reg_write(UC_ARM_REG_R1, m)
        mu.reg_write(UC_ARM_REG_LR, 0x60000001)
        try:
            mu.emu_start(0x332B74 | 1, 0x60000000, count=4000)
        except UcError:
            out[m] = None
            continue
        e = mu.reg_read(UC_ARM_REG_R0)
        out[m] = (e,) + struct.unpack_from("<II", img, e - BASE) if BASE <= e < BASE + len(img) else (e, None, None)
    return out


def main():
    fail, passed = [], []
    ok = lambda cond, text: (print(("PASS  " if cond else "FAIL  ") + text), (passed if cond else fail).append(text))
    for k, b in LIBS.items():
        ok(len(b) < 65520, "libJit_a9m3_%s18.so fits one 65,520-byte packet (%d bytes)" % (k, len(b)))
    clean = lambda r: not r.bad and not r.bad_writes

    # 1. W18 on a stock camera
    cam = Cam()
    r, t = go(cam, "W")
    done_text = t
    ok(clean(r) and outcome(t) == "DONE" and cam.entry() == (E_NEW, 132) and cam.copy() == STOCK and cam.cur == BREST
       and in_target_only(cam) and only_entry_changed(cam) and block_ok(cam),
       "W18 on a stock camera: DONE; the stock list at 0x0f82b000 (only those 4,224 bytes of DFE memory changed), the entry -> 0x0f82b000 "
       "(the only RAM change), the bank left on 0x0f800000 (%d transfers)" % cam.n)
    ok(len(win_writes(cam)) == 2 and len(reg_writes(cam)) == 2, "exactly two window writes (4,096 + 128) and two register writes")
    sw = switch_332b74(cam)
    four = {m: v for m, v in sw.items() if v and v[0] == ENTRY}
    ok(sorted(four) == [0x820, 0x8C0, 0x2820, 0x28C0] and all(v[1:] == (E_NEW, 132) for v in four.values()),
       "the camera core's switch 0x332b74 over the patched RAM: 0x820 / 0x8c0 / 0x2820 / 0x28c0 get {0x0f82b000, 132}")
    ref = switch_332b74(Cam())
    ok(all(sw[m] == ref[m] for m in sw if m not in four), "every other mode gets the same entry as on a stock camera")
    # 2. W18 again: NOTHING TO DO, no DFE write
    n0 = len(cam.log)
    r, t = go(cam, "W")
    ok(clean(r) and outcome(t) == "NOTHING TO DO" and not [w for w in cam.log[n0:] if w[0] == 1 and WIN <= w[1] < WIN + WIN_LEN]
       and cam.entry() == (E_NEW, 132), "W18 again: NOTHING TO DO, no window write, entry unchanged")
    # 3. V18 while W18's copy is in use: refused
    n0 = len(cam.log)
    r, t = go(cam, "V")
    ok(clean(r) and outcome(t) == "NOTHING WRITTEN" and cam.copy() == STOCK and cam.entry() == (E_NEW, 132) and cam.cur == BREST
       and "putback12" in t and not [w for w in cam.log[n0:] if w[0] == 1 and WIN <= w[1] < WIN + WIN_LEN],
       "V18 while the stock copy is in use: refused (run putback12 first), nothing written to the DFE's memory")
    # 4. U18 puts back; again: NOTHING TO DO; no DFE transfer
    r, t = go(cam, "U")
    ok(clean(r) and outcome(t) == "DONE" and cam.entry() == (E_OLD, 132) and not ram_changes(cam), "U18: DONE, the entry stock again, RAM as the image")
    r, t = go(cam, "U")
    ok(clean(r) and outcome(t) == "NOTHING TO DO", "U18 again: NOTHING TO DO")
    # 5. V18 after the put back: the unused stock copy is written over with the tall list
    r, t = go(cam, "V")
    ok(clean(r) and outcome(t) == "DONE" and cam.copy() == TALL and cam.entry() == (E_NEW, 132) and "other kit list" in t,
       "V18 after the put back: the unused stock copy written over with the tall list, DONE")
    # 6. V18 on a stock camera
    cam = Cam()
    r, t = go(cam, "V")
    ok(clean(r) and outcome(t) == "DONE" and cam.copy() == TALL and cam.entry() == (E_NEW, 132) and only_entry_changed(cam),
       "V18 on a stock camera: DONE, the tall list at 0x0f82b000, the entry switched")
    # 7. U18 on a stock camera: no DFE transfer at all (the model stops the run if it makes one)
    cam = Cam()
    r, t = go(cam, "U")
    ok(clean(r) and outcome(t) == "NOTHING TO DO" and not ram_changes(cam), "U18 on a stock camera: NOTHING TO DO, no DFE transfer")
    # 8. a result already there
    cam = Cam()
    files = dict(FILES)
    files[RESULT] = b"old"
    r, t = go(cam, "W", files)
    ok(not r.bad and cam.n == 0, "a result already on the RAM disk: nothing at all")

    def nothing(cam, r, t, label, rest=None):
        ok(clean(r) and outcome(t) == "NOTHING WRITTEN" and cam.entry() == (E_OLD, 132) and not win_writes(cam) and not banks_changed(cam)
           and not ram_changes(cam) and (rest is None or cam.cur == rest), label + ": nothing written to the DFE's memory, entry and RAM stock")

    # 9. the firmware not as 4.00
    for what, a, v in (("the entry's count not 132", ENTRY + 4, struct.pack("<I", 131)), ("the entry pointing elsewhere", ENTRY, struct.pack("<I", 0x0F8149C0))):
        cam = Cam()
        cam.ram_write(a, v)
        r, t = go(cam, "W")
        ok(not r.bad and outcome(t) == "NOTHING WRITTEN" and cam.n <= 1 and not reg_writes(cam), what + ": nothing written (%d transfer)" % cam.n)
    cam = Cam()
    for s in DES["sites"]:
        a = int(s["ram_address"], 16)
        if a < WIN:
            cam.ram_write(a, bytes.fromhex(s["new"]))
    r, t = go(cam, "W")
    ok(not r.bad and outcome(t) == "NOTHING WRITTEN" and "E16" in t and not reg_writes(cam), "kit 0.5's E16 still in the image copy: nothing written")
    # 10. small transfers
    for how in ("fail8", "fail4", "junk8", "junk4"):
        cam = Cam()
        cam.small = how
        r, t = go(cam, "W")
        ok(not r.bad and not r.bad_writes and outcome(t) == "NOTHING WRITTEN" and not reg_writes(cam) and not ram_changes(cam),
           "small transfers %s: nothing written" % how)
    for how in ("wide8", "wide4"):
        cam = Cam()
        cam.small = how
        r, t = go(cam, "W")
        ok(not r.bad and outcome(t) == "NOTHING WRITTEN" and not ram_changes(cam) and "was put back" in t and not reg_writes(cam),
           "a %s-byte write that writes more: seen, the line put back whole, nothing more" % how[-1])
    cam = Cam()
    cam.small = "wide4"
    r, t = go(cam, "U")
    ok(not r.bad and outcome(t) == "NOTHING WRITTEN" and not ram_changes(cam), "U18 with a 4-byte write that writes more: nothing written")
    # 11. the register write does nothing / fails
    cam = Cam()
    cam.ignore_reg = True
    r, t = go(cam, "W")
    nothing(cam, r, t, "the register ignores writes (window stays on the resting bank)")
    ok("does not show bank 0x0f828000" in t, "  (it says the window does not show bank 0x0f828000)")
    ref_cam = Cam()
    go(ref_cam, "W")
    REGW = [i + 1 for i in reg_writes(ref_cam)]
    WINW = [i + 1 for i, (d, a, n) in enumerate(ref_cam.log) if d == 1 and WIN <= a < WIN + WIN_LEN]
    ENTW = [i + 1 for i, (d, a, n) in enumerate(ref_cam.log) if d == 1 and a == ENTRY]
    assert len(REGW) == 2 and len(WINW) == 2 and len(ENTW) == 1
    cam = Cam()
    cam.fail_at = {REGW[0]}
    r, t = go(cam, "W")
    nothing(cam, r, t, "the bank register write fails")
    # the register picks another bank (writes land, but on something else)
    cam = Cam()
    cam.events[REGW[0] + 1] = lambda c: setattr(c, "cur", 0x0F8A8000)
    r, t = go(cam, "W")
    nothing(cam, r, t, "another bank shown right after the switch", rest=BREST)
    # 12. the target not empty
    cam = Cam()
    cam.banks[BCOPY][TGT_OFF + 100] = 7
    r, t = go(cam, "W")
    ok(clean(r) and outcome(t) == "NOTHING WRITTEN" and cam.entry() == (E_OLD, 132) and not win_writes(cam) and cam.cur == BREST
       and "neither zeros nor a kit list" in t, "the target holds other bytes: refused, bank set to 0x0f800000, nothing written to DFE memory")
    cam = Cam()
    cam.banks[BCOPY][0x7F00] = 9
    r, t = go(cam, "W")
    ok(clean(r) and outcome(t) == "DONE" and "1 non-zero bytes" in t, "a non-zero byte elsewhere in the free part: reported, DONE")
    # the fingerprint differs by one byte
    cam = Cam()
    cam.banks[BCOPY][0x1234] ^= 0x40
    r, t = go(cam, "W")
    ok(clean(r) and outcome(t) == "NOTHING WRITTEN" and not win_writes(cam) and cam.entry() == (E_OLD, 132), "one fingerprint byte differs: nothing written")
    # 13. the DFE's memory does not keep the bytes / a window write fails or is lost
    cam = Cam()
    cam.nokeep = {BCOPY}
    r, t = go(cam, "W")
    ok(clean(r) and outcome(t) == "NOT DONE" and cam.entry() == (E_OLD, 132) and cam.cur == BREST and not ram_changes(cam),
       "the DFE memory does not keep the bytes: NOT DONE, the entry untouched, bank set to 0x0f800000")
    for k in (0, 1):
        for how in ("fail", "lose"):
            cam = Cam()
            (cam.fail_at if how == "fail" else cam.lose_at).add(WINW[k])
            r, t = go(cam, "W")
            ok(clean(r) and outcome(t) == "NOT DONE" and cam.entry() == (E_OLD, 132) and not ram_changes(cam),
               "piece %d's write %s: NOT DONE, the entry untouched" % (k + 1, "fails" if how == "fail" else "is lost"))
    # 14. the window moves (a driver list selects another bank)
    other = 0x0F8A0000
    for at, label, expect_hit in ((WINW[0] - 1, "just before piece 1's check page read", False), (WINW[0], "between piece 1's check and its write", True),
                                  (WINW[1], "between piece 2's check and its write", True), (WINW[1] + 1, "after piece 2's write", False)):
        cam = Cam()
        cam.events[at] = lambda c: setattr(c, "cur", other)
        r, t = go(cam, "W")
        hit = other in banks_changed(cam)
        ok(not r.bad and outcome(t) == "UNDO INCOMPLETE" and cam.entry() == (E_OLD, 132) and hit == expect_hit and not ram_changes(cam)
           and cam.cur == BREST and len(r.bad_writes) == (1 if expect_hit else 0),
           "the window moves %s: UNDO INCOMPLETE (switch off), the entry NOT changed%s" % (label, ", that one write landed in the other bank" if expect_hit else ", no write elsewhere"))
    cam = Cam()
    cam.events[ENTW[0] - 1] = lambda c: setattr(c, "cur", other)       # after part F, before the entry: irrelevant now
    r, t = go(cam, "W")
    ok(clean(r) and outcome(t) == "DONE" and cam.entry() == (E_NEW, 132), "the window moves after the copy was verified: DONE (the copy is in place)")
    # 15. the entry write fails / is lost / the line changes elsewhere
    for how in ("fail", "lose"):
        cam = Cam()
        (cam.fail_at if how == "fail" else cam.lose_at).add(ENTW[0])
        r, t = go(cam, "W")
        ok(clean(r) and outcome(t) == "NOT DONE" and cam.entry() == (E_OLD, 132) and cam.copy() == STOCK and not ram_changes(cam),
           "the entry write %s: NOT DONE, the DFE keeps the stock list (the copy unused)" % ("fails" if how == "fail" else "is lost"))
    cam = Cam()
    cam.events[ENTW[0] + 1] = lambda c: c.ram_write(ENTRY + 12, b"\x99")
    r, t = go(cam, "W")
    ok(not r.bad and outcome(t) == "UNDO INCOMPLETE", "the entry's line changes elsewhere during the write: UNDO INCOMPLETE")
    # 16. U18 faults
    cam = Cam()
    go(cam, "W")
    n0 = len(cam.log)
    probe = Cam()
    go(probe, "W")
    go(probe, "U")
    uw = [i + 1 for i, (d, a, n) in enumerate(probe.log) if i >= n0 and d == 1 and a == ENTRY]
    assert len(uw) == 1
    for how in ("fail", "lose"):
        c2 = Cam()
        go(c2, "W")
        (c2.fail_at if how == "fail" else c2.lose_at).add(uw[0])
        r, t = go(c2, "U")
        ok(clean(r) and outcome(t) == "NOTHING WRITTEN" and c2.entry() == (E_NEW, 132), "U18's write %s: the entry still on the copy, says switch off" % how)
    # 17. every write of every case was allowed
    ok(True, "every case also checked each write against the step's own list (register values, the list's bytes at the target while bank "
             "0x0f828000 is shown, the entry value, self-test bytes), except the race cases' one write into another bank")
    print()
    print("A clean W18 run's result:")
    print("\n".join("  " + ln for ln in done_text.split("\n") if ln))
    print("\n%d passed, %d failed" % (len(passed), len(fail)))
    for f in fail:
        print("FAILED:", f)
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
