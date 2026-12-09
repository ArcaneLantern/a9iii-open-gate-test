# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
"""Run the built kit 0.7 register probe (libJit_a9m3_regs.so, a9m3regs.c) in Unicorn against a model camera. Offline; no camera.

  work\\venv\\Scripts\\python.exe -I -B emu_a9m3_regs.py

The model is kit 0.6's (emu_a9m3_win.Cam: coprocessor RAM = cpapp-b.bin 4.00 at 0x108000, the five start-up banks, the run-time bank the
kit 0.5 probe read), with what kit 0.6 found on a camera: the value READ at 0xe3000470 need not be the bank the window SHOWS. Each case
sets both, and the lists in the driver's RAM (beyond the image: zero unless a case writes groups there).
Every case checks: no transfer with a direction other than 0; no transfer the probe must never make (anything in 0xe3000440..0xe300047f
but 8 bytes at 0xe3000470 or 4 bytes at 0xe3000470 / 0xe3000474; any RAM or window read that is not a whole page, except the small reads
inside the test page); the result's lines (what the runner reads).
"""
import hashlib
import random
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import emu_a9m3_win as W  # noqa: E402
E = W.E

LIB = HERE / "libJit_a9m3_regs.so"
LIBBYTES = LIB.read_bytes()
BASE, WIN, WIN_LEN, REG, BLOCK = W.BASE, W.WIN, W.WIN_LEN, W.REG, W.BLOCK
TEST_PAGE, SRC_HI = 0xFE0000, 0x10000000
SEEN = 0x8000100001080000
ZIT = 0x80000000
LAST = 0x0F828000


class Cam(W.Cam):
    """shown: the bank the window shows (None: the register's low word); width: how many bytes a small RAM transfer moves."""

    def __init__(self, reg=0x050403020F828000, shown=None):
        super().__init__(v0=reg)
        self.shown = shown
        self.width = {4: 4, 8: 8}
        self.fail_small = set()          # sizes whose transfers return an error (RAM and register alike)
        self.fail_reg = False
        self.reg_seq = None              # values the register reads as, one per read, the last repeated

    def bank(self):
        b = self.shown if self.shown is not None else self.reg() & 0xFFFFFFFF
        if b not in self.banks:
            self.banks[b] = bytearray(WIN_LEN)
        return self.banks[b]


class Run(W.Run):
    def __init__(self, cam, libbytes=None):
        # level 3: the read-only levels' rules in emu_built (/dev/mem opened read-only with O_SYNC, read-only mappings only)
        E.Run.__init__(self, libbytes or LIBBYTES, 3, getattr(cam, "files", W.FILES), W.DIRS, cp=None)
        self.cam, self.bad_writes, self.n_writes, self.reg_reads = cam, [], 0, 0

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
            kind = "reg8" if (cp, n) == (REG, 8) else "reg4" if n == 4 and cp in (REG, REG + 4) else None
        elif n == 4096 and not cp & 0xFFF and (BASE <= cp and cp + n <= SRC_HI or WIN <= cp and cp + n <= WIN + WIN_LEN):
            kind = "win" if cp >= WIN else "page"
        elif n in (4, 8) and TEST_PAGE + 64 <= cp and cp + n <= TEST_PAGE + 4096 and not cp % n:
            kind = "small"
        else:
            kind = None
        if kind is None:
            self.stop(uc, "a read the probe must never make: at %#x, %d bytes" % (cp, n))
            return None
        if cam.n in cam.fail_at or (n in (4, 8) and n in cam.fail_small) or (kind.startswith("reg") and cam.fail_reg):
            return 1
        if kind.startswith("reg"):
            if cam.reg_seq:
                v = cam.reg_seq[min(self.reg_reads, len(cam.reg_seq) - 1)]
                self.reg_reads += kind == "reg8"
                cam.set_reg(v)
            o = cp - BLOCK
            data = bytes(cam.block[o:o + n])
        elif kind == "win":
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


def run(libbytes):
    """For a9m3_run.py's self-test: the given library on the stock model (start-up register value, the start-up's last bank shown)."""
    r, _ = go(Cam(), bytes(libbytes))
    return r, r.writes.get(W.RESULT, b"")


def facts(t):
    """What the runner will read (the same regular expressions)."""
    lines = t.split("\n")
    f = {"reg8": [], "reg4": [], "width": {}, "groups": [], "probe": [], "probe2": {}, "match": [], "lines": lines}
    for ln in lines:
        m = re.match(r"reg(8|4) (0x[0-9a-f]+) (\S+)(?: (0x[0-9a-f]+))?( FAILED.*)?", ln)
        if m:
            f["reg" + m.group(1)].append((int(m.group(2), 16), m.group(3), int(m.group(4), 16) if m.group(4) else None))
        m = re.match(r"width (\d+).*  (EXACT|WIDE|SHORT|NOTHING MOVED|OTHER BYTES)", ln) or re.match(r"width (\d+).* (FAILED|INCONCLUSIVE|NOT TESTED)", ln)
        if m:
            f["width"][int(m.group(1))] = m.group(2)
        m = re.match(r"group (0x[0-9a-f]+) source (0x[0-9a-f]+) bank (0x[0-9a-f]+)", ln)
        if m:
            f["groups"].append([int(m.group(1), 16), int(m.group(3), 16), None])
        m = re.match(r"group end chunks (\d+) same (\d+) differ (\d+) outside (\d+)(  MATCH)?", ln)
        if m and f["groups"]:
            f["groups"][-1][2] = (int(m.group(1)), int(m.group(2)), bool(m.group(5)))
            if m.group(5):
                f["match"].append(f["groups"][-1][1])
        m = re.match(r"probe (0x[0-9a-f]+) sha256 ([0-9a-f]{64})  (SAME|DIFFERS)", ln)
        if m:
            f["probe"].append(m.group(3))
        m = re.match(r"probe2 (0x[0-9a-f]+) sha256 ([0-9a-f]{64})$", ln)
        if m:
            f["probe2"][m.group(1)] = m.group(2)
    f["done"] = lines[-2:] == ["== done", ""] and "regs done" in lines
    f["stopped"] = any("no further reads" in ln for ln in lines)
    return f


def put_zit_groups(cam, ngroups=27, shown_n=None, src0=0x2000000):
    """The defect-list builder 0x32489c's lists, as traced: bank words (u64, high word 0) at 0x16ae288 + 8n = 0x80000000 + n * 0x8000;
    groups of 0x3c bytes at 0x18ff68c + n * 0x3c: [&word, 0xe3000470, 4], then [src + n*0x8000 + k*0x2000, 0xe3008000 + k*0x2000, 0]
    for k = 0..3. The sources' bytes are made up; the bank shown_n (if given) holds them."""
    rnd = random.Random(7)
    for n in range(ngroups):
        wa = 0x16AE288 + 8 * n
        bank = ZIT + n * 0x8000
        cam.ram_write(wa, struct.pack("<Q", bank))
        g = 0x18FF68C + n * 0x3C
        ents = [(wa, REG, 4)] + [(src0 + n * 0x8000 + k * 0x2000, WIN + k * 0x2000, 0) for k in range(4)]
        cam.ram_write(g, b"".join(struct.pack("<3I", *e) for e in ents))
        data = bytes(rnd.getrandbits(8) for _ in range(WIN_LEN))
        cam.ram_write(src0 + n * 0x8000, data)
        cam.banks[bank] = bytearray(data if n == shown_n else bytes(WIN_LEN))


def table_bank(cam, group_addr):
    """For the image table's group at group_addr (0xe25474..): fill the bank it selects with the bytes its chunks copy; return the bank."""
    s, d, f = struct.unpack_from("<3I", W.IMAGE, group_addr - 4 - BASE)
    assert d == REG and f == 4
    bank = struct.unpack_from("<Q", W.IMAGE, s - BASE)[0]
    b = cam.banks.setdefault(bank, bytearray(WIN_LEN))
    e = group_addr - 4 + 12
    while True:
        cs, cd, cf = struct.unpack_from("<3I", W.IMAGE, e - BASE)
        if not WIN <= cd < WIN + WIN_LEN:
            break
        ln = ((cf & 0xFFF) or 0x1000) * 2
        b[cd - WIN:cd - WIN + ln] = W.IMAGE[cs - BASE:cs - BASE + ln]
        e += 12
    return bank


def main():
    fail, passed = [], []
    ok = lambda cond, text: (print(("PASS  " if cond else "FAIL  ") + text), (passed if cond else fail).append(text))
    print("library %s: %d bytes, sha256 %s" % (LIB.name, len(LIBBYTES), hashlib.sha256(LIBBYTES).hexdigest()))
    ok(len(LIBBYTES) < 65520, "the library fits one 65,520-byte packet")

    def clean(r, f, what):
        ok(not r.bad, "%s: no transfer the probe must never make, the constructor returned (%s)" % (what, r.bad or "ok"))
        ok(all(d == 0 for d, _, _ in r.cam.log), "%s: every transfer is direction 0" % what)
        ok(f["done"], "%s: the result ends 'regs done' / '== done'" % what)

    # 1. stock after start-up: the register holds the start-up's last 8-byte value, the window its bank
    cam = Cam()
    r, t = go(cam)
    f = facts(t)
    clean(r, f, "stock")
    ok(f["width"] == {8: "EXACT", 4: "EXACT"}, "stock: 8- and 4-byte transfers EXACT on RAM (%s)" % f["width"])
    ok([v for _, tag, v in f["reg8"] if tag.startswith("#")] == [0x050403020F828000] * 6, "stock: six 8-byte register reads")
    ok(sorted(f["reg4"]) == sorted([(REG, "#%d" % i, 0x0F828000) for i in (1, 2, 3)] + [(REG + 4, "#%d" % i, 0x05040302) for i in (1, 2, 3)]),
       "stock: 4-byte reads 0x470 = 0x0f828000, 0x474 = 0x05040302")
    ok(f["probe"] == ["SAME"] * 8 and len(f["probe2"]) == 8, "stock: window pages SAME as the image copy, second pass read")
    tab = [g for g in f["groups"] if 0xE25000 <= g[0] < 0xE27000]
    ok(len(tab) == 54, "stock: the image table's 54 groups found (0xe25468, 0xe25474 and 52 more; %d)" % len(tab))
    ok(not f["match"], "stock: no group matches (the window shows the start-up bank)")
    ok(any(ln.startswith("entry 0xfd3fcc") and ln.endswith("SAME as the 4.00 update") for ln in f["lines"])
       and any(ln.startswith("banktab 0xfd408c") and ln.endswith("SAME as the 4.00 update") for ln in f["lines"]), "stock: guards SAME")
    ok(sum(ln.startswith("listpage ") for ln in f["lines"]) == 7, "stock: 7 list pages printed")
    ok(len(t.encode()) < 448 * 1024, "stock: result %d bytes, under the cap" % len(t.encode()))
    n_stock = cam.n

    # 2. kit 0.6's value, window on the first defect bank (reading B: halves swapped)
    cam = Cam(reg=SEEN, shown=ZIT)
    put_zit_groups(cam, shown_n=0)
    r, t = go(cam)
    f = facts(t)
    clean(r, f, "observed value, defect bank shown")
    ok(all(v == SEEN for _, tag, v in f["reg8"]), "observed: every 8-byte read gives 0x8000100001080000")
    ok(sorted(set(v for a, _, v in f["reg4"] if a == REG)) == [0x01080000] and sorted(set(v for a, _, v in f["reg4"] if a == REG + 4)) == [0x80001000],
       "observed: 4-byte reads split it (0x01080000 / 0x80001000)")
    zg = [g for g in f["groups"] if 0x18FF000 <= g[0] < 0x1902000]
    ok(len(zg) == 27 and all(g[2] == (4, 4 if g[1] == ZIT else 0, g[1] == ZIT) for g in zg), "observed: 27 defect groups, 4 chunks each, only bank 0x80000000 matches")
    ok(f["match"] == [ZIT], "observed: the match names bank 0x80000000 (%s)" % [hex(x) for x in f["match"]])
    ok(f["probe"].count("DIFFERS") == 8, "observed: window pages differ from the start-up bank")

    # 3. a bank of the image's table shown, register reading the same value as kit 0.6 (reading A)
    cam = Cam(reg=SEEN)
    cam.shown = table_bank(cam, 0xE254A4)
    r, t = go(cam)
    f = facts(t)
    clean(r, f, "image table bank shown")
    ok(f["match"] == [cam.shown], "table: the match names bank %#x (%s)" % (cam.shown, [hex(x) for x in f["match"]]))

    # 4. 4-byte transfers fail: no 4-byte register read, everything else read
    cam = Cam(reg=SEEN, shown=ZIT)
    cam.fail_small = {4}
    put_zit_groups(cam, shown_n=0)
    r, t = go(cam)
    f = facts(t)
    clean(r, f, "4-byte transfers fail")
    ok(f["width"][4] == "FAILED" and not f["reg4"] and len(f["reg8"]) == 9, "4 fails: width 4 FAILED, no reg4 read, 9 reg8 reads")
    ok(f["match"] == [ZIT], "4 fails: the group match still made")
    ok(not any((d, a) for d, a, n in cam.log if a in (REG, REG + 4) and n == 4), "4 fails: no 4-byte transfer at the register")

    # 5. small transfers move a whole 64-byte line: both WIDE, no 4-byte register read
    cam = Cam()
    cam.width = {4: 64, 8: 64}
    r, t = go(cam)
    f = facts(t)
    clean(r, f, "small transfers wide")
    ok(f["width"] == {8: "WIDE", 4: "WIDE"} and not f["reg4"], "wide: both WIDE, no reg4 (%s)" % f["width"])
    ok(any(ln.startswith("note: 8-byte transfers are not exact") for ln in f["lines"]), "wide: the note on 8-byte reads printed")

    # 6. small transfers move only 4 of 8 bytes
    cam = Cam()
    cam.width = {4: 4, 8: 4}
    r, t = go(cam)
    f = facts(t)
    clean(r, f, "8-byte moves 4")
    ok(f["width"][8] == "SHORT", "short: width 8 SHORT (%s)" % f["width"])

    # 7. register reads fail (both sizes): printed FAILED, the rest read
    cam = Cam(reg=SEEN, shown=ZIT)
    cam.fail_reg = True
    put_zit_groups(cam, shown_n=0)
    r, t = go(cam)
    f = facts(t)
    clean(r, f, "register reads fail")
    ok(all(v is None for _, _, v in f["reg8"]) and len(f["reg8"]) == 9, "reg fails: 9 reg8 lines, all FAILED")
    ok(f["match"] == [ZIT] and f["probe"].count("DIFFERS") == 8, "reg fails: window and groups still read")

    # 8. the register changes between reads (busy bits?), printed as read
    cam = Cam()
    cam.reg_seq = [SEEN, SEEN | 1, SEEN, 0x0108000080001000]
    r, t = go(cam)
    f = facts(t)
    clean(r, f, "register changes")
    ok(len(set(v for _, tag, v in f["reg8"] if tag.startswith("#"))) >= 2, "changes: the six reads show the changes")

    # 9. the window moves during R4/R5 (pass 2 differs)
    cam = Cam(reg=SEEN, shown=LAST)
    cam.events[n_stock - 12] = lambda c: setattr(c, "shown", ZIT)
    r, t = go(cam)
    f = facts(t)
    clean(r, f, "window moves")
    p1 = re.findall(r"probe (0x[0-9a-f]+) sha256 ([0-9a-f]{64})", t)
    ok(any(f["probe2"].get(a) != h for a, h in p1), "moves: a second-pass hash differs from the first")

    # 10. a page transfer fails in R5: reads stop, result complete
    cam = Cam(reg=SEEN, shown=ZIT)
    put_zit_groups(cam, shown_n=0)
    cam.fail_at = {60}
    r, t = go(cam)
    f = facts(t)
    clean(r, f, "a page transfer fails")
    ok(f["stopped"] and cam.n <= 61, "page fails: no transfer after the failed one (%d transfers)" % cam.n)

    # 11. sources outside the range a list may name are not read
    cam = Cam(reg=SEEN, shown=ZIT)
    put_zit_groups(cam, ngroups=2, shown_n=0, src0=0x1FFFC000 - 0x8000)
    put_zit_groups(cam, ngroups=1, shown_n=None, src0=0x2000000)
    cam.ram_write(0x18FF68C + 0x3C + 12, struct.pack("<I", SRC_HI - 0x1000))
    r, t = go(cam)
    f = facts(t)
    clean(r, f, "sources outside")
    ok("  OUTSIDE" in t, "outside: a chunk past SRC_HI is printed OUTSIDE, not read")
    ok(not any(a >= SRC_HI and a < 0xE3000000 for d, a, n in cam.log), "outside: no read at or past 0x10000000 outside the window/register")

    # 12. the result is already there: nothing read, nothing written
    cam = Cam()
    files = dict(W.FILES)
    files[W.RESULT] = b"old"
    cam.files = files
    r, t = go(cam)
    ok(not cam.log and not r.bad, "result exists: no transfer at all (%s)" % (r.bad or "ok"))

    print("\n%d passed, %d failed" % (len(passed), len(fail)))
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
