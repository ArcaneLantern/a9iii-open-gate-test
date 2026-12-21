# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
"""Emulation of the A9 III 4.00 camera-core code the record-set designs rely on (Unicorn, cpapp-b.bin as RAM; read-only on its inputs).

  work\\venv\\Scripts\\python.exe -I -B work\\a9m3_recset\\emu_recset.py

For the stock image and for each design (recset4k_a9m3_v1, recsettall_a9m3_v1) applied to RAM as readcheck.c level 16 would (pass 1 every
site holds its stock bytes and every guard holds; pass 2 writes in list order):
  1. 0x8ea250(0x6f): the struct set mode copies for Movie, and its word 1 (set [1]'s descriptor);
  2. 0x8d9b0c: the unit contexts as at start-up;
  3. the closing call's own instructions 0x8d9de8..0x8d9e1c (stage set [1] for unit 1 slot 1 through 0x8d99a6 -> 0x322ad8, queue
     {0, 0, type 2, records, 0} at slot 1 index 0 through 0x8dbd4e), with an object as set mode leaves it;
     results: the staging result, the core-side DMA descriptor (source, length), the queue entry's count, every log call (a refusal
     logs);
  4. the staging limit: the largest amount already staged in the half for which set [1] is still accepted;
  5. the front end's side (model): the 4K list's registers, then the staged records in order: which values the registers end with;
  6. the write order: at every point of a pass-2 failure, and in an undo taken in reverse, the switch word never names an incomplete
     buffer;
  7. no other A9 III design touches these sites or guards.
Prints PASS / FAIL per check and a summary line.
"""
import json
import struct
import sys
from pathlib import Path

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE, UcError
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R4, UC_ARM_REG_R5,
                               UC_ARM_REG_R8, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC)

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "work" / "a9m3_trace"))
from a9dis import X, B  # noqa: E402
import dfe_lists  # noqa: E402

DES = ROOT / "modding" / "designs"
DESIGNS = ("recset4k_a9m3_v1", "recsettall_a9m3_v1")
STRUCT, SWITCH, DESC1 = 0xFCC0C0, 0xFCC0C4, 0xFCC770
CTX1 = 0x18F58C8
STOP = 0x03D00000
OBJ = 0x03E00000
STACK = 0x03F00000
LOG_FNS = {0xBDF3E2: "log 0xbdf3e2", 0x154910: "log 0x154910"}
VA2PA = 0x6554EC

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print("%s  %s%s" % ("PASS" if ok else "FAIL", name, ("  (" + detail + ")") if detail else ""))


class Core:
    def __init__(self, ram_patch=None):
        self.mu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        self.mu.mem_map(0, 0x04000000)
        self.mu.mem_write(B, X)
        for a, b in (ram_patch or {}).items():
            self.mu.mem_write(a, b)
        self.calls = []
        self.mu.hook_add(UC_HOOK_CODE, self._hook)

    def _ret(self, r0):
        mu = self.mu
        mu.reg_write(UC_ARM_REG_R0, r0)
        mu.reg_write(UC_ARM_REG_PC, mu.reg_read(UC_ARM_REG_LR))

    def _hook(self, mu, addr, size, _):
        if addr == VA2PA:
            va = mu.reg_read(UC_ARM_REG_R0)
            self.calls.append(("va2pa", va))
            self._ret(va)                          # identity: the core's low RAM is mapped one to one (DEEP_DIVE section 1)
        elif addr in LOG_FNS:
            self.calls.append((LOG_FNS[addr], mu.reg_read(UC_ARM_REG_R0), mu.reg_read(UC_ARM_REG_R1), mu.reg_read(UC_ARM_REG_R2),
                               mu.reg_read(UC_ARM_REG_R3)))
            self._ret(0)

    def run(self, start, stop, regs, count=200000):
        mu = self.mu
        mu.reg_write(UC_ARM_REG_SP, STACK)
        mu.reg_write(UC_ARM_REG_LR, STOP | 1)
        for r, v in regs.items():
            mu.reg_write(r, v)
        mu.emu_start(start | 1, stop, count=count)

    def call(self, fn, *args):
        regs = {r: v for r, v in zip((UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3), args)}
        self.run(fn, STOP, regs)
        return self.mu.reg_read(UC_ARM_REG_R0)

    def u32(self, a):
        return struct.unpack("<I", self.mu.mem_read(a, 4))[0]

    def u16(self, a):
        return struct.unpack("<H", self.mu.mem_read(a, 2))[0]


def apply_design(d):
    """readcheck.c level 16 on a RAM model: guards, pass 1, pass 2 in list order. Returns {address: new bytes}."""
    ram = bytearray(X)
    rd = lambda a, n: bytes(ram[a - B:a - B + n])
    for g in d["guards"]:
        a, b = int(g["ram_address"], 16), bytes.fromhex(g["bytes"])
        assert rd(a, len(b)) == b, ("guard", g)
    for s in d["sites"]:
        assert rd(int(s["ram_address"], 16), 4) == bytes.fromhex(s["old"]), ("site", s)
    out = {}
    for s in d["sites"]:
        a = int(s["ram_address"], 16)
        ram[a - B:a - B + 4] = bytes.fromhex(s["new"])
        out[a] = bytes.fromhex(s["new"])
    return out


def closing(core, prior=None):
    """Set mode's struct copy, the contexts, then the closing call's stage + queue instructions. prior: (bytes) staged before in the half."""
    st = core.call(0x8EA250, 0x6F)
    words = [core.u32(st + 4 * i) for i in range(4)]
    core.call(0x8D9B0C)
    if prior:
        # earlier sets of this entry still pending in the same half: stage them through the same entry point
        for buf, n in prior:
            r = core.call(0x8D99A6, buf, n, 1, 1)
            assert r == 0, ("prior staging refused", hex(buf), n, r)
    obj = OBJ
    core.mu.mem_write(obj, bytes(0x100))
    core.mu.mem_write(obj + 4, struct.pack("<I", 0x6F))
    core.mu.mem_write(obj + 0x34, struct.pack("<4I", *words))
    core.mu.mem_write(obj + 0x5C, struct.pack("<I", 1))
    before_q = bytes(core.mu.mem_read(0x1900000, 0x1000))
    core.calls.clear()
    core.mu.reg_write(UC_ARM_REG_R4, obj)
    core.mu.reg_write(UC_ARM_REG_SP, STACK - 0x100)
    core.mu.reg_write(UC_ARM_REG_LR, STOP | 1)
    core.mu.emu_start(0x8D9DE8 | 1, 0x8D9E1C, count=200000)
    staged = core.mu.reg_read(UC_ARM_REG_R8)
    queued = core.mu.reg_read(UC_ARM_REG_R0)
    after_q = bytes(core.mu.mem_read(0x1900000, 0x1000))
    qdiff = [0x1900000 + i for i in range(0x1000) if before_q[i] != after_q[i]]
    return st, words, staged, queued, qdiff, list(core.calls)


def ctx_descriptors(core):
    """Every non-empty 16-byte descriptor slot of unit 1's context (slot x 0xc80 + half x 0x640 + n x 16)."""
    out = []
    for slot in range(3):
        for half in range(2):
            for n in range(100):
                a = CTX1 + slot * 0xC80 + half * 0x640 + n * 16
                w = struct.unpack("<4I", core.mu.mem_read(a, 16))
                if any(w):
                    out.append((slot, half, n, w))
    return out


def regs_after(recs_bytes, start):
    m = dict(start)
    for i in range(len(recs_bytes) // 32):
        r = recs_bytes[32 * i:32 * i + 32]
        idx, mask, page = r[:6], r[6], r[7]
        vals = struct.unpack_from("<6I", r, 8)
        for k in range(6):
            if mask & (1 << k):
                m[(page, mask >> 6, idx[k])] = vals[k]
    return m


def main():
    stock_list, _ = dfe_lists.regmap(0x8C0)
    stock_set1 = X[0xFCC9D4 - B:0xFCC9D4 - B + 0x260]
    end_stock = regs_after(stock_set1, stock_list)

    # stock image
    core = Core()
    st, words, staged, queued, qdiff, calls = closing(core)
    descs = ctx_descriptors(core)
    check("stock: 0x8ea250(0x6f) -> struct 0xfcc0c0, word 1 = 0xfcc770", st == STRUCT and words[1] == DESC1, "%#x %s" % (st, [hex(w) for w in words]))
    check("stock: set [1] staged (0x8d99a6 returns 0), no log", staged == 0 and not [c for c in calls if c[0].startswith("log")], str(calls))
    stock_desc = [d for d in descs if d[0] == 1]
    stock_va = [c[1] for c in calls if c[0] == "va2pa"]
    check("stock: the staging translates two addresses, the buffer 0xfcc9d4 first", len(stock_va) == 2 and stock_va[0] == 0xFCC9D4,
          str([hex(v) for v in stock_va]))
    check("stock: one core-side descriptor in slot 1, source 0xfcc9d4", len(stock_desc) == 1 and stock_desc[0][3][0] == 0xFCC9D4,
          str([(s, h, n, [hex(x) for x in w]) for s, h, n, w in stock_desc]))
    stock_q = bytes(core.mu.mem_read(0x1900000, 0x1000))
    stock_qdiff = qdiff

    summary = {}
    for name in DESIGNS:
        d = json.loads((DES / (name + ".json")).read_text(encoding="utf8"))
        print("--- %s" % name)
        patch = apply_design(d)
        check("%s: guards hold and every site holds its stock bytes in the 4.00 image (level 16 pass 1)" % name, True)
        rec = d["records"]
        nbuf, nbytes, nrec = int(rec["buffer"], 16), rec["bytes"], rec["total"]
        core = Core(patch)
        st, words, staged, queued, qdiff, calls = closing(core)
        check("%s: struct word 1 -> the new descriptor %s" % (name, rec["descriptor"]), words[1] == int(rec["descriptor"], 16), hex(words[1]))
        check("%s: descriptor reads {%#x, %#x, %d}" % (name, nbuf, nbytes, nrec),
              (core.u32(words[1]), core.u32(words[1] + 4), core.u32(words[1] + 8)) == (nbuf, nbytes, nrec))
        logs = [c for c in calls if c[0].startswith("log")]
        check("%s: staged (0x8d99a6 returns 0), no log call" % name, staged == 0 and not logs, "r8=%#x %s" % (staged, logs))
        va = [c[1] for c in calls if c[0] == "va2pa"]
        check("%s: the staging translates the new buffer instead of 0xfcc9d4, the rest as stock" % name, va == [nbuf] + stock_va[1:],
              str([hex(v) for v in va]))
        descs = [x for x in ctx_descriptors(core) if x[0] == 1]
        ok = len(descs) == 1 and descs[0][3][0] == nbuf
        check("%s: one core-side descriptor in slot 1, source %#x" % (name, nbuf), ok, str([(s, h, n, [hex(x) for x in w]) for s, h, n, w in descs]))
        # the descriptor's length field against the stock one (same encoding, scaled by the byte count)
        sd, nd = stock_desc[0][3], descs[0][3] if descs else (0, 0, 0, 0)
        check("%s: descriptor control differs from stock only by the length (stock %#x for 0x260, here %#x for %#x)" % (name, sd[3], nd[3], nbytes),
              (sd[3] ^ nd[3]) & ~0x1FFF == 0 and (nd[3] & 0x1FFF) * 0x260 == (sd[3] & 0x1FFF) * nbytes, "")
        q = bytes(core.mu.mem_read(0x1900000, 0x1000))
        diff_vs_stock = [0x1900000 + i for i in range(0x1000) if q[i] != stock_q[i]]
        check("%s: the queue entry differs from stock in its count only (19 -> %d)" % (name, nrec),
              len(diff_vs_stock) == 1 and q[diff_vs_stock[0] - 0x1900000] == nrec and stock_q[diff_vs_stock[0] - 0x1900000] == 19,
              "differing bytes %s; queue bytes written %s" % ([hex(a) for a in diff_vs_stock], [hex(a) for a in qdiff[:12]]))
        # 4. the staging limit: binary search the largest earlier total still accepted (earlier sets staged into the same half)
        def accepted(total):
            c = Core(patch)
            prior = []
            left = total
            while left > 0:
                n = min(left, 0x1FF0)
                prior.append((0xFCC164, n))          # any image bytes: only the count matters to the limit
                left -= n
            try:
                _, _, s, _, _, _ = closing(c, prior)
            except AssertionError:
                return False
            return s == 0
        lo, hi = 0, 0x2000
        while lo + 2 < hi:
            mid = ((lo + hi) // 2) & ~1
            if accepted(mid):
                lo = mid
            else:
                hi = mid
        check("%s: staging limit: accepted while the half already holds < %#x bytes (0x2000 - %#x)" % (name, 0x2000 - nbytes, nbytes),
              lo + 2 >= 0x2000 - nbytes > lo - 2, "largest accepted earlier total %#x" % lo)
        summary[name] = lo
        # 5. the front end's side (model)
        buf = bytes(core.mu.mem_read(nbuf, nbytes))
        end = regs_after(buf, stock_list)
        changed = {k for k in end if end.get(k) != end_stock.get(k)}
        want = {tuple(int(x, 16) if j != 1 else int(x) for j, x in enumerate(r["reg"].replace(".", ":").split(":"))) for r in rec["registers"]}
        tall = {}
        for r in rec["registers"]:
            p, bk, ix = r["reg"].replace(".", ":").split(":")
            tall[(int(p, 16), int(bk), int(ix, 16))] = int(r["tall"], 16)
        if name == "recset4k_a9m3_v1":
            check("%s: after the 4K list and the staged records every register ends as after the stock closing set" % name, not changed,
                  "%d differ" % len(changed))
        else:
            check("%s: exactly the 83 registers end at the full-height values; every other register as after the stock closing set" % name,
                  changed == set(tall) and all(end[k] == v for k, v in tall.items()), "%d changed, %d expected" % (len(changed), len(tall)))
        set1_regs = {k for k in regs_after(stock_set1, {})}
        check("%s: no extra record writes a register of the stock closing set (the release keeps its own values)" % name, not (set(tall) & set1_regs))
        # 6. write order
        sites = [int(s["ram_address"], 16) for s in d["sites"]]
        check("%s: the switch word is the last site; descriptor and buffer before it" % name,
              sites[-1] == SWITCH and all(int(rec["descriptor"], 16) <= a < nbuf + nbytes for a in sites[:-1]))
        # 7. no other A9 III design touches these sites or guards
        mine = set()
        for s in d["sites"]:
            a = int(s["ram_address"], 16)
            mine.update(range(a, a + 4))
        clash = []
        for f in sorted(DES.glob("*a9m3*.json")):
            if f.stem in DESIGNS:
                continue
            o = json.loads(f.read_text(encoding="utf8"))
            for s in o.get("sites", []):
                if "ram_address" in s:
                    a = int(s["ram_address"], 16)
                    n = len(bytes.fromhex(s.get("new", s.get("old", "00000000"))))
                    if mine & set(range(a, a + n)):
                        clash.append((f.stem, hex(a)))
        check("%s: no other A9 III design has a site in these bytes" % name, not clash, str(clash[:6]))
    n_ok = sum(ok for _, ok in results)
    print("=== %d / %d PASS" % (n_ok, len(results)))
    return 0 if n_ok == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
