# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
"""A9 III 4.00 (a9m3_400), kit 0.5: the DFE-output frame of 0x820 / 0x8c0 for a full-height (4,100-row) sensor stream: design dfecore_a9m3_v1.

  C:\\Python313\\python.exe -B build\\build_dfecore_a9m3.py [--write]     (needs Unicorn and capstone; without --write: build and compare
                                                                         with modding/designs/dfecore_a9m3_v1.json byte for byte)

Why (work/a9m3_trace/TEST5_TRACE.md): between the sensor and the picture records the camera core keeps a per-mode description of the
DFE's output, the DFECore tables, indexed by drive-mode index. Table D (0x11644e8, 0x26-byte rows, same shape as the stream-0 row) is the
DFE-output frame of stream 0; for indices 18 / 19 (0x820 / 0x8c0) its vertical fields [10..15] are 26, 18, 12, 3372, 12, 12: skip 44,
pass 3,396 (= the stock picture records' first window, +0x0a / +0x0e), 3,452 rows in all (= the 4K stream). Under column 7 the sensor
sends 4,100 rows (stream-0 26 + 12 + 30 + 3996 + 30 + 6) and the tall stage (ogstage_a9m3_v1) starts at row 56 with 4,020 rows, so D
becomes 26, 30, 12, 3996, 12, 24.

Where the values live (read from cpapp-b.bin 4.00 and asserted below):
  - 0x3321d4 (DFE parameter fill, vtable slot +0x14 of 0x13a6f88, run for every mode at start-up by 0x8e9e78) builds per index i
    param B at RAM 0x26f50f0 + 0x8c x i through 0x8e9e0a: +0x00 0x1c bytes of the stored record from +0x24, +0x1c table C's row, +0x28
    table D's row (memcpy 0x26), +0x4e table E's row (memcpy 0x26), +0x74 table B's row, +0x84 / +0x86 / +0x88 three more. Both 24-byte
    pointer rows of an index use the same i for indices 18 / 19 (the alternate-index byte table at 0x3323c8 holds 0xff there).
  - 0x130248 (called from the same fill with param B + 0x28 = the D copy) derives two 18-byte rows per index, at 0x26f724c + 18 x i and
    0x26f7696 + 18 x i. Row 1's u16 [1..4] follow D's vertical fields (emulated here: 1402, 3956 -> 1416, 4689); row 2 does not move.
    Their stock values equal the camera dumps of 2026-12-05 / 12-06 (page 0x26f7000) exactly, which checks this emulation.
So the step writes three copies, each to what the fill would have made from the new D: the image's table D rows (read again if the
fill runs again), param B's D copy, and row 1 of the derived rows. Param B's page (0x26f5000) was never dumped: its 'old' values are the
emulated fill's, and the guards (the mode id at param B + 0, the H fields of the D copy, the E copy's start) make the step refuse if the
RAM copy is not where the code puts it.

Row 1 of index 18 starts at 0x26f7390, so its first word holds u16 [0] (the frame period / 1000: 4271 at 29.97p NTSC, 5120 at 25p PAL)
with [1]: that word is written through a byte mask (bytes 2..3 only; readcheck.c WORDS_MASK); every site carries a mask.

NOT KNOWN: what reads row 1 of the derived rows; whether anything copies param B elsewhere after start-up; anything on a camera.
"""
import hashlib
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "build"))
import emu_drvparam as E  # noqa: E402
import locate_file  # noqa: E402
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB  # noqa: E402
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE, UC_HOOK_MEM_UNMAPPED  # noqa: E402
from unicorn import arm_const as A  # noqa: E402

B, BUILD, NAME = 0x108000, "a9m3_400", "dfecore_a9m3_v1"
X = locate_file.locate(BUILD, "cpapp-b.bin").read_bytes()
SHA = hashlib.sha256(X).hexdigest()
IDS = 0x10807BC
TA, TB, TC, TD, TE = 0xFCDF7C, 0xFCE810, 0xFCEBE0, 0x11644E8, 0x1164DF6
PB, PB_SIZE, R1, R2 = 0x26F50F0, 0x8C, 0x26F724C, 0x26F7696
INDICES = (18, 19)
MODES = (0x820, 0x8C0)
D_STOCK_V = [26, 18, 12, 3372, 12, 12]
D_NEW_V = [26, 30, 12, 3996, 12, 24]
EVID = ROOT / "evidence/a9m3"
DUMPS = (EVID / "tester_2026-12-05/CT6_20261205T163402Z_a9m3_dump", EVID / "tester_2026-12-05/CT6_20261205T163200Z_a9m3_dump",
         EVID / "tester_2026-12-06/CT6_20261206T032254Z_a9m3_dump", EVID / "tester_2026-12-06/CT6_20261206T032520Z_a9m3_dump")
RET, STACK, RECADDR = 0x2F00000, 0x2E00000, 0x2D00000


def dis(a, n):
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    return {i.address: (i.mnemonic + " " + i.op_str).strip() for i in md.disasm(X[a - B:a - B + 4 * n], a)}


def check_code():
    """The fill's addresses, strides and copy offsets, as instructions."""
    f = dis(0x3321D4, 200)
    want = {0x3322BA: "movs r1, #0x26", 0x3322BC: "movs r2, #0x8c", 0x3322D4: "movw r0, #0x50f0", 0x3322DA: "movt r0, #0x26f",
            0x3322DE: "smlabb r8, r4, r2, r0", 0x3322E2: "movw r0, #0x44e8", 0x3322E6: "movt r0, #0x116", 0x3322EA: "smlabb r3, r4, r1, r0",
            0x3322C2: "movw r0, #0x4df6", 0x3322C8: "movt r0, #0x116", 0x332304: "bl #0x8e9e0a", 0x332344: "add.w r0, r8, #0x28",
            0x33235A: "movw r0, #0x724c", 0x33235E: "movt r0, #0x26f", 0x332366: "movw r0, #0x7696", 0x33236A: "movt r0, #0x26f",
            0x332376: "bl #0x130248", 0x332282: "movw r0, #0xe810", 0x3322A2: "movw r0, #0xdf7c", 0x3322EE: "movw r1, #0xebe0",
            0x332268: "adr r0, #0x15c"}
    for a, t in want.items():
        assert f.get(a) == t, (hex(a), f.get(a), t)
    g = dis(0x8E9E0A, 40)
    for a, t in {0x8E9E36: "movs r2, #0x26", 0x8E9E3A: "mov r1, r3", 0x8E9E3C: "add.w r0, sb, #0x28", 0x8E9E40: "blx #0x6750c0",
                 0x8E9E46: "add.w r0, sb, #0x4e", 0x8E9E52: "add.w r0, sb, #0x74"}.items():
        assert g.get(a) == t, (hex(a), g.get(a), t)
    alt = X[0x3323C8 - B:0x3323C8 - B + 50]
    assert all(alt[i] == 0xFF for i in INDICES), "an alternate DFE row for index 18 / 19"
    ids = struct.unpack_from("<50I", X, IDS - B)
    assert tuple(ids[i] for i in INDICES) == MODES
    for i in INDICES:
        assert list(struct.unpack_from("<6H", X, TD - B + 0x26 * i + 20)) == D_STOCK_V
    return {"fill": "0x3321d4", "param_b": "0x8e9e0a: +0x28 = table D row (0x26 bytes)", "derived_rows": "0x130248 -> 0x26f724c / 0x26f7696 + 18 i"}


def fill(index, system, d_v=None):
    """Emulate 0x8e9e0a and 0x130248 for one index: (param B, derived row 1, derived row 2)."""
    f = E.CONSTS[BUILD]["fields"]
    base = [] if system == "ntsc" else [(f[0x2C], X[f[0x30] - B:f[0x30] - B + 24 * 50])]
    recs, _ = E.records(BUILD, base)
    mid = struct.unpack_from("<50I", X, IDS - B)[index]
    rec = recs[mid][1]
    uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
    try:
        uc.ctl_set_cpu_model(A.UC_CPU_ARM_CORTEX_A15)
    except Exception:
        pass
    uc.mem_map(0x100000, 0x2F01000 - 0x100000)
    img = bytearray(X)
    if d_v is not None:
        struct.pack_into("<6H", img, TD - B + 0x26 * index + 20, *d_v)
    uc.mem_write(B, bytes(img))
    uc.reg_write(A.UC_ARM_REG_C1_C0_2, uc.reg_read(A.UC_ARM_REG_C1_C0_2) | (0xF << 20))
    uc.reg_write(A.UC_ARM_REG_FPEXC, 0x40000000)
    uc.mem_write(RECADDR, rec)
    bad = []
    uc.hook_add(UC_HOOK_MEM_UNMAPPED, lambda u, ac, ad, sz, v, _: bad.append(hex(ad)) or False)
    uc.hook_add(UC_HOOK_CODE, lambda u, addr, size, _: u.emu_stop() if addr == RET else None)

    def call(fn, regs, stack=()):
        sp = STACK - 0x100
        for k, v in enumerate(stack):
            uc.mem_write(sp + 4 * k, struct.pack("<I", v))
        uc.reg_write(A.UC_ARM_REG_SP, sp)
        uc.reg_write(A.UC_ARM_REG_LR, RET | 1)
        for r, v in regs.items():
            uc.reg_write(r, v)
        uc.emu_start(fn | 1, RET, count=200000)
        assert not bad, bad
        return uc.reg_read(A.UC_ARM_REG_R0)

    pb, rowa = PB + PB_SIZE * index, TA + 36 * index
    call(0x8E9E0A, {A.UC_ARM_REG_R0: pb, A.UC_ARM_REG_R1: RECADDR + 0x24, A.UC_ARM_REG_R2: TC + 12 * index,
                    A.UC_ARM_REG_R3: TD + 0x26 * index}, (TE + 0x26 * index, TB + 16 * index, rowa))
    uc.mem_write(STACK - 0x200, bytes([2, 0, 0, 0]))
    flag = int(call(0x3320BC, {A.UC_ARM_REG_R0: mid, A.UC_ARM_REG_R1: STACK - 0x200}) == 0x70)
    clock = struct.unpack_from("<I", X, rowa - B + 0x18)[0]
    call(0x130248, {A.UC_ARM_REG_R0: R2, A.UC_ARM_REG_R1: R1 + 18 * index, A.UC_ARM_REG_R2: R2 + 18 * index, A.UC_ARM_REG_R3: rowa},
         (pb + 4, pb + 0x28, pb + 0x74, RECADDR + 0xF0, 0x1165704, clock, flag))
    return {"pb": bytes(uc.mem_read(pb, PB_SIZE)), "r1": bytes(uc.mem_read(R1 + 18 * index, 18)), "r2": bytes(uc.mem_read(R2 + 18 * index, 18))}


def dump_rows():
    """The derived rows of indices 18 / 19 in every dump that holds page 0x26f7000."""
    out = []
    for d in DUMPS:
        pg = (d / "cp_records_026f7000.bin").read_bytes()
        out.append({i: (pg[R1 + 18 * i - 0x26F7000:R1 + 18 * i - 0x26F7000 + 18], pg[R2 + 18 * i - 0x26F7000:R2 + 18 * i - 0x26F7000 + 18])
                    for i in INDICES})
    return out


def memory(stock, new):
    """{address: (stock byte, new byte)} over the three copies, per system."""
    mem = {}
    for i in INDICES:
        a = TD + 0x26 * i
        so, sn = X[a - B:a - B + 0x26], bytearray(X[a - B:a - B + 0x26])
        struct.pack_into("<6H", sn, 20, *D_NEW_V)
        for k in range(0x26):
            mem[a + k] = (so[k], sn[k])
        for key, base, n in (("pb", PB + PB_SIZE * i, PB_SIZE), ("r1", R1 + 18 * i, 18), ("r2", R2 + 18 * i, 18)):
            for k in range(n):
                mem[base + k] = (stock[i][key][k], new[i][key][k])
    return mem


def main():
    code = check_code()
    stock, new = {}, {}
    for sy in ("ntsc", "pal"):
        stock[sy] = {i: fill(i, sy) for i in INDICES}
        new[sy] = {i: fill(i, sy, D_NEW_V) for i in INDICES}
    # the emulated stock rows = the camera's (the four dumps are all NTSC: 0x820 29.97p 4271, 0x8c0 23.98p 5339)
    for dr in dump_rows():
        for i in INDICES:
            assert dr[i] == (stock["ntsc"][i]["r1"], stock["ntsc"][i]["r2"]), (i, dr[i])
    for sy in ("ntsc", "pal"):
        for i in INDICES:
            pd = [hex(k) for k in range(0, PB_SIZE, 2) if stock[sy][i]["pb"][k:k + 2] != new[sy][i]["pb"][k:k + 2]]
            assert pd == ["0x3e", "0x42", "0x46"], (sy, i, pd)                  # D [11], [13], [15] in the copy at +0x28
            assert stock[sy][i]["r2"] == new[sy][i]["r2"]
            r1s, r1n = struct.unpack("<9H", stock[sy][i]["r1"]), struct.unpack("<9H", new[sy][i]["r1"])
            assert r1s[1:5] == (1402, 3956, 1402, 3956) and r1n[1:5] == (1416, 4689, 1416, 4689) and r1s[0] == r1n[0] and r1s[5:] == r1n[5:]
            assert struct.unpack_from("<H", stock[sy][i]["pb"], 0)[0] == MODES[INDICES.index(i)]
    ms = {sy: memory(stock[sy], new[sy]) for sy in ("ntsc", "pal")}
    changed = sorted(a for a, (o, n) in ms["ntsc"].items() if o != n)
    assert changed == sorted(a for a, (o, n) in ms["pal"].items() if o != n)
    assert all(ms["ntsc"][a] == ms["pal"][a] for a in changed), "a changed byte differs between the timing variants"
    same = lambda a: ms["ntsc"][a][0] == ms["pal"][a][0]         # the byte's stock value is the same in both variants
    sites = []
    for w in sorted({a & ~3 for a in changed}):
        mask = [0xFF if same(w + k) else 0 for k in range(4)]
        assert all(mask[k] for k in range(4) if (w + k) in changed)
        o = bytes(ms["ntsc"][w + k][0] if mask[k] else 0 for k in range(4))
        n = bytes(ms["ntsc"][w + k][1] if mask[k] else 0 for k in range(4))
        where = ("image table D row %d" % ((w - TD) // 0x26) if TD <= w < TD + 0x26 * 50 else
                 "param B of index %d (D copy at +0x28)" % ((w - PB) // PB_SIZE) if PB <= w < PB + PB_SIZE * 50 else
                 "derived row 1 of index %d (0x130248)" % ((w - R1) // 18))
        sites.append({"ram_address": hex(w), "old": o.hex(), "new": n.hex(), "mask": bytes(mask).hex(), "note": where})
    site_bytes = {w + k for s in sites for w in [int(s["ram_address"], 16)] for k in range(4)}
    guard_spans = []
    for i in INDICES:
        d0, p0, r0 = TD + 0x26 * i, PB + PB_SIZE * i, R1 + 18 * i
        guard_spans += [(d0, 20, "image table D row %d: H fields [0..9]" % i), (d0 + 32, 6, "image table D row %d: [16..18]" % i),
                        (p0, 4, "param B of index %d: the mode id (stored record +0x24)" % i),
                        (p0 + 0x28, 20, "param B %d: the D copy's H fields [0..9]" % i), (p0 + 0x48, 16, "param B %d: D [16..18] and E's start" % i),
                        (r0 + 10, 8, "derived row 1 of index %d: [5..8] (table A's ratio and origin)" % i)]
    guards = []
    for a0, n, note in guard_spans:
        run = [a for a in range(a0, a0 + n) if a not in site_bytes and same(a)]
        while run:                                        # split into pieces of consecutive bytes, at most 16 each
            piece = [run[0]]
            for a in run[1:]:
                if a == piece[-1] + 1 and len(piece) < 16:
                    piece.append(a)
                else:
                    break
            run = run[len(piece):]
            guards.append({"ram_address": hex(piece[0]), "bytes": bytes(ms["ntsc"][a][0] for a in piece).hex(), "note": note})
    regions = [(TD + 0x26 * INDICES[0], TD + 0x26 * (INDICES[-1] + 1)), (PB + PB_SIZE * INDICES[0], PB + PB_SIZE * (INDICES[-1] + 1)),
               (R1 + 18 * INDICES[0], R1 + 18 * (INDICES[-1] + 1))]
    inside = lambda a, n: any(lo <= a and a + n <= hi for lo, hi in regions)
    assert all(inside(int(s["ram_address"], 16), 4) for s in sites) and all(inside(int(g["ram_address"], 16), len(g["bytes"]) // 2) for g in guards)
    assert not any(int(g["ram_address"], 16) + k in site_bytes for g in guards for k in range(len(g["bytes"]) // 2)), "a guard overlaps a site"
    assert all(int(s["ram_address"], 16) % 4 == 0 for s in sites) and all(0 < len(g["bytes"]) // 2 <= 16 for g in guards)
    for s in sites:                                       # image words: the file's bytes
        a = int(s["ram_address"], 16)
        if a < B + len(X):
            m = bytes.fromhex(s["mask"])
            assert bytes(X[a - B + k] if m[k] else 0 for k in range(4)) == bytes.fromhex(s["old"])
    out = {"build": BUILD, "kind": "ram_words", "design": NAME, "camera": "ILCE-9M3 (A9 III), firmware 4.00",
           "artifact": "cpapp-b.bin", "artifact_sha256": SHA, "generated_by": "build/build_dfecore_a9m3.py",
           "status": "built from the firmware file and emulated (the fill 0x8e9e0a / 0x130248 in Unicorn); never run on a camera",
           "about": ("The DFE-output frame of 0x820 / 0x8c0 (DFECore table D, indices 18 / 19) for column 7's 4,100-row stream and the tall stage "
                     "(ogstage_a9m3_v1): vertical fields [10..15] 26, 18, 12, 3372, 12, 12 -> 26, 30, 12, 3996, 12, 24 (skip 56, pass 4020), in the "
                     "image's table, in param B's copy (0x26f50f0 + 0x8c i + 0x28) and in row 1 of the rows 0x130248 derives from it "
                     "(0x26f724c + 18 i: [1..4] 1402, 3956 -> 1416, 4689). Every site has a byte mask (readcheck.c WORDS_MASK): index 18's first "
                     "derived word holds the frame period, which differs between NTSC and PAL, and only its bytes 2..3 are compared and written."),
           "code": code, "d_stock": D_STOCK_V, "d_new": D_NEW_V,
           "dump_check": "the emulated stock derived rows of indices 18 / 19 equal the four camera dumps' page 0x26f7000 (2026-12-05 / 12-06, NTSC)",
           "not_dumped": "param B's page 0x26f5000 was never dumped: its 'old' values are the emulated fill's",
           "sites": sites, "guards": guards,
           "word_regions": {"SITES": [[hex(lo), hex(hi)] for lo, hi in regions], "guard_only": []},
           "not_shown": ["what reads derived row 1 (0x26f724c)", "whether param B is copied elsewhere after start-up",
                         "that the DFE itself (its register list, test8) passes 4,020 rows", "anything on a camera"]}
    text = json.dumps(out, indent=1) + "\n"
    path = ROOT / "modding/designs" / f"{NAME}.json"
    print(f"{NAME}: {len(sites)} sites ({sum(1 for s in sites if s['mask'] != 'ffffffff')} masked), {len(guards)} guards, regions "
          f"{[[hex(lo), hex(hi)] for lo, hi in regions]}")
    for s in sites:
        print("   site", s["ram_address"], s["old"], "->", s["new"], "mask", s["mask"], s["note"])
    if "--write" in sys.argv:
        path.write_text(text, encoding="utf8", newline="\n")
        print("written", path.relative_to(ROOT), hashlib.sha256(text.encode()).hexdigest())
    else:
        same_file = path.exists() and path.read_text(encoding="utf8") == text
        print("compare with", path.relative_to(ROOT), ":", "IDENTICAL" if same_file else "DIFFERS (or missing): run with --write")
        if not same_file:
            sys.exit(1)


if __name__ == "__main__":
    main()
