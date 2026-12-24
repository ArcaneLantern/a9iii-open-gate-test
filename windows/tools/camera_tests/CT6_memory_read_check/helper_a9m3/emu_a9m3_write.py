# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
"""Run the built A9 III 4.00 write libraries (build_a9m3_write.sh) in Unicorn against a model camera. Offline; no camera. (A9 III port, 2026-11-30)

  work\\venv\\Scripts\\python.exe -I -B emu_a9m3_write.py

helper_a7r5/emu_a7r5_write.py (the A7R V kit's) with this camera's models and steps:
  - coprocessor transfers must be whole 64-byte lines to or from the allocated buffer; a transfer TOWARDS the coprocessor may change only
    bytes of a listed site, and only to that site's stock or new bytes (of the variant in use);
  - L5/L6 (ogsq_a9m3_v1), R5/R6 (ogh2560_a9m3_v1), B5/B6 (test0, fhband_a9m3_v1), F5/F6 (test3, fhtab_a9m3_v1), Q5/Q6 (test4,
    ogsqt_a9m3_v1; kit 0.3), P5/P6 (test5, ogsqspd_a9m3_v1) and D5/D6 (test6, fhpd_a9m3_v1; kit 0.4): the sensor object 0x19555cc -> control 0x1955878 ->
    +0x6bc -> parameter object 0x1955f3c {vtable, 50, ids, 0, records} -> the 0x170-byte stored records; the two modes the designs change
    (0x820, 0x8c0) hold the A9 III's emulated stock records of one timing system (build/emu_drvparam.py a9m3_400 with the 60 Hz or the
    50 Hz table), the others a filler. readcheck.c's MULTI_REC path must pick the variant every record holds and refuse a camera whose
    records agree on none; each sensor step against the others' states, all 42 ordered pairs of the seven, apply and put back, NTSC and
    PAL (nothing written), except L5 / L6 on test5's state (L5 finishes its own state, L6 puts everything back: gen_a9m3_write.COMPLETES);
    (kit 0.4) every sensor step lists the others' table sites as guards: a guard holding foreign bytes refuses;
  - L16/L17 (output size) and S16/S17 (screen words): the movie size table as the A9 III's set-up fills it (build/emu_size_table.py
    a9m3_400), and the loaded image for the screen words;
  - N16/N17 (keep the log, keeplog_a9m3_v2, kit 0.13 option): the two branches; the put back N17, K17 on a camera an earlier kit left with the byte
  - K16/K17 (keep the log, keeplog_a9m3_v1, kit 0.4 option; K16 withdrawn in kit 0.13): the debug block page 0x1b03000 as the 2026-12-05 dump read it; K16 and
    the other words steps never touch each other's bytes; a debug byte already set some other way (0x42, 0x02, 0x01) refuses;
  - L19/L20, N19, M19/M20 (29.97p as well), I19/I20, J19/J20 (S-I with 29.97p): av-cam.bin at its physical address and libmpr.so in the
    process's own mapping; which states build on each other and which put back puts back what.
  - (kit 0.5) H5/H6 (test7, fhpd35_a9m3_v1) and T5/T6 (test9, ogstage_a9m3_v1) among the sensor steps: all 72 ordered pairs of the nine;
    three complete by design (L5 / L6 on test5's state, H5 / H6 on test6's, T5 / T6 on test3's: gen_a9m3_write.COMPLETES);
  - (kit 0.5) E16/E17 (dfelist_a9m3_v2): the 4K DFE list's words in the image's copy only; the model also has the camera core's window
    onto the DFE's memory (the start-up's bank or the 4K list's), which E16 must never touch;
    G16/G17 (dfecore_a9m3_v1): DFECore table D rows 18 / 19 in the image and their three RAM copies, as the start-up fill computes them,
    one word masked (its other half, the frame period, kept);
  - (kit 0.11) C16 (recset4k_a9m3_v1, the control) and X16 (recsettall_a9m3_v1): the Movie closing record set (mode code 0x6f) grown
    to 44 records in the image's dead copy of DFE list 0x0f8266e0, switched on by struct 0xfcc0c0 word 1, the LAST site; level 16
    only (put back = switch the camera off): apply, again, the order of the line writes (the switch's line last), the build line,
    every guard, foreign bytes, lost writes (the undo in reverse order: the switch first), each against the other, and next to the
    other words steps; that the camera core then stages the longer set is work/a9m3_recset/emu_recset.py's part;
  - (kit 0.12) Y5/Y6 (test19, fhaf_a9m3_v1) among the sensor steps: all 90 ordered pairs of the ten, the same three complete by design; its
    first line carries the design's build id. The start-set steps A16 / Z16 / O16 have their own script: emu_a9m3_startset.py;
Cases per library: apply on stock, apply again (nothing to do), put back (byte for byte), a site holding foreign bytes, a lost write
(undo), a guard wrong. Safety: the other kits' libraries of the same steps write nothing on an A9 III (the A7R V kit's among them).
"""
import json
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / "helper"))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "build"))
import emu_built as E  # noqa: E402
from unicorn import arm64_const as R  # noqa: E402
import emu_size_table  # noqa: E402

BASE, CP_HI = 0x108000, 0x10000000
DES = ROOT / "modding/designs"
# the A9 III's own chain, as build/emu_drvparam.py a9m3_400 builds it (evidence/a9m3/helper_constants.json)
IMAGER, CTRL, OBJ, CTRL_DRVPARAM = 0x19555CC, 0x1955878, 0x1955F3C, 0x6BC
IDS, RECS, REC, COUNT, VTABLE, CROP = 0x10807BC, 0x26F7AE0, 0x170, 50, 0x1083F3C, 0x1080884
MODES = (0x820, 0x8C0)
DESC, UNIT, CLIP = 0x39268C, 0x3925EC, 0x390510
LM_AT = 0x7F82D15000
RESULT = E.RESULT
DEFAULT_DESIGN = E.DESIGN


def ex(rel, build="a9m3_400"):
    return (ROOT / f"work/extracted/{build}/0700_part_image/dev" / rel).read_bytes()


def design(name):
    return json.loads((DES / f"{name}.json").read_text(encoding="utf8"))


def lib(name, folder="helper_a9m3", prefix="a9m3"):
    return (HERE.parent / folder / f"libJit_{prefix}_{name}.so").read_bytes()


DFE_WIN, DFE_ROM0, DFE_RAM0 = 0xE3008000, 0xFD40A0, 0x0F808000      # kit 0.5: the window onto the DFE's memory (gen_a9m3.py)


class Mem:
    """Coprocessor memory: the image at 0x108000, zeros elsewhere, with what the model camera adds. window: the DFE bank the camera core's
    window 0xe3008000..0xe3010000 shows (kit 0.5), as the image's copy of that bank; None: no window (a transfer there stops the run)."""

    def __init__(self, image, window=None):
        self.pages, self.image, self.window = {}, image, window

    def page(self, a):
        a &= ~0xFFF
        if a not in self.pages:
            p = bytearray(4096)
            if BASE <= a < BASE + len(self.image):
                chunk = self.image[a - BASE:a - BASE + 4096]
                p[:len(chunk)] = chunk
            elif self.window is not None and DFE_WIN <= a < DFE_WIN + 0x8000:
                o = DFE_ROM0 - BASE + (self.window - DFE_RAM0) + (a - DFE_WIN)
                p[:] = self.image[o:o + 4096]
            self.pages[a] = p
        return self.pages[a]

    def read(self, a, n):
        return bytes(self.page(a + k)[(a + k) & 0xFFF] for k in range(n))

    def write(self, a, data):
        for k, v in enumerate(data):
            self.page(a + k)[(a + k) & 0xFFF] = v

    def snapshot(self):
        return {a: bytes(p) for a, p in self.pages.items()}


class Run(E.Run):
    """emu_fx30_write.py's run: every import is modelled here, against Mem."""

    def __init__(self, libbytes, files, dirs, mem, allowed, lose=None):
        saved, E.DESIGN = E.DESIGN, DEFAULT_DESIGN
        super().__init__(libbytes, 5, files, dirs, cp=b"")
        E.DESIGN = saved
        self.mem, self.allowed, self.lose, self.n_writes = mem, allowed, lose, 0

    def go(self):
        self.uc.reg_write(R.UC_ARM64_REG_SP, E.STACK - 0x1000)
        self.uc.reg_write(R.UC_ARM64_REG_X30, E.RET)
        self.uc.emu_start(self.ctor, E.RET, count=2_000_000_000)
        if not self.bad and self.uc.reg_read(R.UC_ARM64_REG_PC) != E.RET:
            self.bad = "the constructor did not return"
        return self

    def on_import(self, uc, address, size, _):
        x = lambda n: uc.reg_read(getattr(R, "UC_ARM64_REG_X%d" % n))
        name, ret = self.imports.get(address), 0
        if name == "_Z9dmm_allocjPj":
            uc.mem_write(x(1), struct.pack("<I", E.BUF_HANDLE))
            ret = self.buf
        elif name == "_Z8dmm_freej":
            pass
        elif name == "sen_dma_transfer":
            d, src, dst, n = x(0) & 0xFFFFFFFF, x(1), x(2), x(3) & 0xFFFFFFFF
            cp = src if d == 0 else dst
            in_win = self.mem.window is not None and DFE_WIN <= cp and cp + n <= DFE_WIN + 0x8000
            if d not in (0, 1) or (dst if d == 0 else src) != self.buf or cp & 63 or n & 63 or not 0 < n <= 4096 or ((cp < BASE or cp + n > CP_HI) and not in_win):
                self.bad = "a transfer that is not whole lines to or from the buffer: dir %d src %#x dst %#x size %d" % (d, src, dst, n)
                uc.emu_stop()
                return
            va = next(v for v, off in self.map_phys.items() if v in self.maps and off <= self.buf < off + self.maps[v]) + self.buf % 4096
            if d == 0:
                uc.mem_write(va, self.mem.read(cp, n))
            else:
                data, now = bytes(uc.mem_read(va, n)), self.mem.read(cp, n)
                for k in range(n):
                    if data[k] != now[k] and data[k] not in self.allowed.get(cp + k, ()):
                        self.bad = "a write that changes %#x to %#x, which is not a listed site's stock or new byte" % (cp + k, data[k])
                        uc.emu_stop()
                        return
                self.n_writes += 1
                if self.lose != self.n_writes:
                    self.mem.write(cp, data)
        else:
            self.bad = "call of an unexpected import %r" % name
            uc.emu_stop()
            return
        uc.reg_write(R.UC_ARM64_REG_X0, ret)
        uc.reg_write(R.UC_ARM64_REG_PC, uc.reg_read(R.UC_ARM64_REG_X30))


def main():
    fail, passed = [], []
    ok = lambda cond, text: (print(("PASS  " if cond else "FAIL  ") + text), (passed if cond else fail).append(text))
    image = ex("nflasha8/cpapp-b.bin")
    files = E.tree()
    files["/dev/mem"] = b""
    dirs = {"/tmp_wbshd", "/sys/module/liro/parameters", "/proc/driver/pcie"}

    def go(libbytes, mem, allowed, **kw):
        r = Run(libbytes, files, dirs, mem, allowed, **kw).go()
        return r, r.writes.get(RESULT, b"").decode("utf8", "replace")

    def changed_only(mem, before, allowed):
        for a, p in mem.pages.items():
            b = before.get(a)
            if b is None:
                b = image[a - BASE:a - BASE + 4096].ljust(4096, b"\0") if BASE <= a < BASE + len(image) else bytes(4096)
            if any(p[k] != b[k] and (a + k) not in allowed for k in range(4096)):
                return False
        return True

    # ---- the sensor steps: L5 / L6 (ogsq_a9m3_v1), R5 / R6 (ogh2560_a9m3_v1), B5 / B6 (test0, fhband_a9m3_v1), F5 / F6 (test3,
    # fhtab_a9m3_v1) and Q5 / Q6 (test4, ogsqt_a9m3_v1)
    des = {"L": design("ogsq_a9m3_v1"), "R": design("ogh2560_a9m3_v1"), "B": design("fhband_a9m3_v1"), "F": design("fhtab_a9m3_v1"),
           "Q": design("ogsqt_a9m3_v1"), "P": design("ogsqspd_a9m3_v1"), "D": design("fhpd_a9m3_v1"),
           "H": design("fhpd35_a9m3_v1"), "T": design("ogstage_a9m3_v1"), "Y": design("fhaf_a9m3_v1")}
    NSITES = {"L": 10, "R": 10, "B": 2, "F": 6, "Q": 12, "P": 8, "D": 8, "H": 9, "T": 8, "Y": 6}
    LOSE = {"L": (1, 6, 10, 12), "R": (1, 6, 10, 12), "B": (1, 2, 3, 4), "F": (1, 3, 6, 8), "Q": (1, 6, 12, 14), "P": (1, 5, 8, 10), "D": (1, 5, 8, 10),
            "H": (1, 5, 9, 11), "T": (1, 5, 8, 10), "Y": (1, 3, 6, 8)}
    ACCEPTED = {("P", "L"), ("D", "H"), ("F", "T")}       # gen_a9m3_write.COMPLETES: b on a's state finishes b's own state; b6 puts it all back
    titles = {k: d["design"] for k, d in des.items()}
    ids = list(struct.unpack_from("<%dI" % COUNT, image, IDS - BASE))

    def recs_of(d):
        return {s: {int(m, 16): (RECS + v["index"] * REC, bytes.fromhex(v[s]["stock"]), bytes.fromhex(v[s]["design"])) for m, v in d["stored_records"].items()}
                for s in ("ntsc", "pal")}
    recs = {k: recs_of(d) for k, d in des.items()}
    for s in ("ntsc", "pal"):                                       # every design starts from the same stock records
        assert all(recs["L"][s][m][1] == recs[k][s][m][1] for m in recs["L"][s] for k in recs) and tuple(recs["L"][s]) == MODES
    assert all(ids[v["index"]] == int(m, 16) for m, v in des["L"]["stored_records"].items()), "a mode is not at its index in the id table"

    def table_allowed(d):
        al = {}
        for p in d["patches"]:
            a = int(p["addr"], 16)
            for k, (o, n) in enumerate(zip(bytes.fromhex(p["old"]), bytes.fromhex(p["new"]))):
                if o != n:
                    al[a + k] = (o, n)
        return al

    def allowed_for(kind, system):
        al = table_allowed(des[kind])
        for a, st, nw in recs[kind][system].values():
            for k in range(REC):
                if st[k] != nw[k]:
                    al[a + k] = (st[k], nw[k])
        return al

    def camera(system="ntsc", img=image, imager=IMAGER, mixed=None):
        m = Mem(img)
        m.write(imager, struct.pack("<I", CTRL))
        m.write(CTRL + CTRL_DRVPARAM, struct.pack("<I", OBJ))
        m.write(OBJ, struct.pack("<6I", VTABLE, COUNT, IDS, 0, RECS, CROP))
        for i in range(COUNT):
            m.write(RECS + i * REC, bytes([i]) * REC)
        for mode, (a, st, _) in recs["L"][system].items():
            m.write(a, recs["L"][mixed][mode][1] if mixed and mode == 0x8C0 else st)
        return m

    def state(mem, kind, system):
        vals = [(mem.read(a, 1)[0], pr) for a, pr in allowed_for(kind, system).items()]
        return "stock" if all(v == pr[0] for v, pr in vals) else "new" if all(v == pr[1] for v, pr in vals) else "mixed"
    for kind, (sa, sb) in (("L", ("L5", "L6")), ("R", ("R5", "R6")), ("B", ("B5", "B6")), ("F", ("F5", "F6")), ("Q", ("Q5", "Q6")),
                           ("P", ("P5", "P6")), ("D", ("D5", "D6")), ("H", ("H5", "H6")), ("T", ("T5", "T6")), ("Y", ("Y5", "Y6"))):
        title = titles[kind]
        La, Lb = lib(sa), lib(sb)
        nsites = len(des[kind]["patches"])
        assert nsites == NSITES[kind]
        for system in ("ntsc", "pal"):
            al = allowed_for(kind, system)
            mem = camera(system)
            before = mem.snapshot()
            r, t = go(La, mem, al)
            name = "NTSC (60 Hz)" if system == "ntsc" else "PAL (50 Hz)"
            ok(not r.bad and f"DONE: all {nsites + 2} sites hold the target bytes (apply)" in t and f"the stored records are the {name} variant" in t
               and state(mem, kind, system) == "new" and changed_only(mem, before, al),
               f"{sa} ({title}) on a stock A9 III ({system}): {nsites} sites and the two stored records new ({name} variant), nothing else changed ({r.n_writes} line writes)")
            if "build_id" in des[kind]:                    # kit 0.12: the step's first line names the design and its build
                ok(f"apply the {nsites} sites of {title} (build {des[kind]['build_id']}) and the stored record" in t, f"{sa}: its first line carries the design's build id")
            r, t = go(La, mem, al)
            ok(not r.bad and "NOTHING TO DO" in t and r.n_writes == 0, f"{sa} again ({system}): nothing to do, no write")
            r, t = go(Lb, mem, al)
            ok(not r.bad and "(put back)" in t and "DONE" in t and state(mem, kind, system) == "stock" and changed_only(mem, before, {}),
               f"{sb} ({system}): everything stock again, byte for byte")
            r, t = go(Lb, mem, al)
            ok(not r.bad and "NOTHING TO DO" in t and r.n_writes == 0, f"{sb} on a stock camera ({system}): nothing to do, no write")
        al = allowed_for(kind, "ntsc")
        mem = camera("ntsc", mixed="pal")
        before = mem.snapshot()
        r, t = go(La, mem, {**al, **allowed_for(kind, "pal")})
        ok(not r.bad and r.n_writes == 0 and "hold neither timing variant" in t and changed_only(mem, before, {}),
           f"{sa} with one record of the PAL variant among NTSC ones: refused, nothing is written")
        for lose in LOSE[kind]:
            mem = camera()
            before = mem.snapshot()
            r, t = go(La, mem, al, lose=lose)
            ok(not r.bad and "NOT DONE: a step failed; every site this run touched was put back" in t and state(mem, kind, "ntsc") == "stock" and changed_only(mem, before, {}),
               f"{sa} with line write {lose} lost: reported, every site put back")
    al = allowed_for("L", "ntsc")
    L5 = lib("L5")
    # every sensor step (apply and put back) against every OTHER sensor step's state, NTSC and PAL: nothing may be written (each step lists
    # the same record offsets, gen_a9m3_write.py: B5 / B6 / F5 / F6 / Q5 / Q6 / D5 / D6 refuse the others' records by the bytes they do
    # not change; L5 and R5, whose records are the same, refuse each other by the picture records; kit 0.4: every step lists the others'
    # table sites as guards, so P6 refuses L5's layouts; 7 steps: 42 ordered pairs x 2 levels x 2 systems). The one exception, by design:
    # L5 / L6 on test5's (P5's) state: L5 finishes its own state, L6 puts everything back (gen_a9m3_write.COMPLETES).
    for system in ("ntsc", "pal"):
        every = {kind: allowed_for(kind, system) for kind in des}
        union = {k: v for kind in des for k, v in every[kind].items()}
        for a_kind in des:
            for b_kind in des:
                if a_kind == b_kind:
                    continue
                for lvl in ("5", "6"):
                    mem = camera(system)
                    go(lib(a_kind + "5"), mem, every[a_kind])
                    before = mem.snapshot()
                    # the union lets every step's bytes through for the refusals (nothing may be written there); the accepted pair writes
                    # L's own bytes, which the union would not list where another step (test6) has other new bytes at the same site
                    r, t = go(lib(b_kind + lvl), mem, every[b_kind] if (a_kind, b_kind) in ACCEPTED else union)
                    if (a_kind, b_kind) in ACCEPTED:
                        want = "new" if lvl == "5" else "stock"
                        ok(not r.bad and "DONE" in t and state(mem, b_kind, system) == want and changed_only(mem, before, every[b_kind]),
                           f"{b_kind}{lvl} on a camera holding {a_kind}5's state ({system}): accepted by design, {b_kind}5's whole state is {want} after it")
                        continue
                    ok(not r.bad and r.n_writes == 0 and changed_only(mem, before, {}) and ("hold neither timing variant" in t or "holds neither the stock nor the new bytes" in t
                                                                                         or "guard: holds another sensor step's bytes" in t),
                       f"{b_kind}{lvl} on a camera holding {a_kind}5's state ({system}): refused, nothing is written")
    every = {kind: allowed_for(kind, "ntsc") for kind in des}
    mem = camera()
    mem.write(int(des["L"]["patches"][4]["addr"], 16) + 6, b"\x55")
    r, t = go(L5, mem, al)
    ok(not r.bad and r.n_writes == 0 and "holds neither the stock nor the new bytes; nothing is written" in t, "L5 with a table site holding other bytes: nothing is written")
    colmap = next(int(p["addr"], 16) for p in des["L"]["patches"] if p["note"].startswith("register-matrix column map"))
    for kind in ("L", "B", "F", "Q", "P", "D", "Y"):
        mem = camera()
        mem.write(colmap, b"\x08")                          # 0x820 on another column (8, the 4K60 modes')
        r, t = go(lib(kind + "5"), mem, every[kind])
        ok(not r.bad and r.n_writes == 0 and "holds neither the stock nor the new bytes; nothing is written" in t,
           f"{kind}5 with the column map giving 0x820 another column (8): nothing is written")
    mem = camera()
    a8c0 = recs["L"]["ntsc"][0x8C0][0]
    mem.write(a8c0 + 0x66, b"\x00\x10")
    r, t = go(L5, mem, al)
    ok(not r.bad and r.n_writes == 0 and "hold neither timing variant" in t, "L5 with the 0x8c0 record's window height foreign: nothing is written")
    for kind in ("L", "B", "F", "Q", "P", "D", "Y"):
        mem = camera()
        mem.write(a8c0 + 0xD0, b"\x99")
        r, t = go(lib(kind + "5"), mem, every[kind])
        ok(not r.bad and r.n_writes == 0 and "hold neither timing variant" in t,
           f"{kind}5 with one of its variant-guard bytes foreign (record 0x8c0 +0xd0, the frame period): nothing is written")
    mem = camera()
    mem.write(a8c0 + 6, b"\x1b\x20")                       # the sampling ratio L5 / R5 set, with everything else stock
    r, t = go(lib("B5"), mem, every["B"])
    ok(not r.bad and r.n_writes == 0 and "hold neither timing variant" in t, "B5 with the 0x8c0 record's sampling ratio at 27/32 (an L5 / R5 byte): nothing is written")
    for kind in ("B", "F"):                                 # test4's timing pair (+0x34, 0x5002's form) with everything else stock
        mem = camera()
        q = recs["Q"]["ntsc"][0x8C0]
        mem.write(a8c0 + 0x34, q[2][0x34:0x3A])
        r, t = go(lib(kind + "5"), mem, every[kind])
        ok(not r.bad and r.n_writes == 0 and "hold neither timing variant" in t,
           f"{kind}5 with the 0x8c0 record's timing pair (+0x34..+0x39) at test4's values: nothing is written")
    tt = [int(p["addr"], 16) for p in des["Q"]["patches"] if p["note"].startswith("timing table")]
    assert len(tt) == 2
    for a_t in tt:                                          # Q5 with one timing row holding other bytes (not stock, not test4's)
        mem = camera()
        mem.write(a_t + 8, b"\x77")
        r, t = go(lib("Q5"), mem, every["Q"])
        ok(not r.bad and r.n_writes == 0 and "holds neither the stock nor the new bytes; nothing is written" in t,
           f"Q5 with the timing row at {a_t:#x} holding other bytes: nothing is written")
    # kit 0.4: the guards. One byte of another step's site changed (not a site of the step run): refused, nothing written
    lay = [int(p["addr"], 16) for p in des["L"]["patches"] if p["note"].startswith("phase-detect layout")]
    pic = [int(p["addr"], 16) for p in des["L"]["patches"] if p["note"].startswith(("left picture record", "right picture record"))]
    assert len(lay) == 2 and len(pic) == 2
    for kind, at, what in (("P", lay[0], "phase-detect layout (L5's site)"), ("F", lay[1], "phase-detect layout (L5's site)"),
                           ("F", pic[0], "picture record (L5's site)"), ("D", pic[1], "picture record (L5's site)"),
                           ("L", tt[0], "timing row (test4's site)"), ("P", tt[1], "timing row (test4's site)")):
        for lvl in ("5", "6"):
            mem = camera()
            if lvl == "6":
                go(lib(kind + "5"), mem, every[kind])
            mem.write(at + 0x10, bytes([mem.read(at + 0x10, 1)[0] ^ 0x5A]))
            before = mem.snapshot()
            r, t = go(lib(kind + lvl), mem, every[kind])
            ok(not r.bad and r.n_writes == 0 and changed_only(mem, before, {}) and "guard: holds another sensor step's bytes; nothing is written" in t,
               f"{kind}{lvl} with a {what} at {at:#x} not stock: its guard refuses, nothing is written")
    mem = camera()
    mem.write(OBJ + 0x10, bytes(4))
    r, t = go(L5, mem, al)
    ok(not r.bad and r.n_writes == 0 and "a stored record was not found" in t, "L5 with a null records pointer: nothing is written")
    mem = camera()
    mem.write(IDS + 4 * 19, struct.pack("<I", 0x1234))     # 0x8c0 missing from the id table
    r, t = go(L5, mem, al)
    ok(not r.bad and r.n_writes == 0 and "a stored record was not found" in t, "L5 when mode 0x8c0 is not in the id table: nothing is written")
    mem = camera(imager=0x1774E9C)                         # the pointer where the A7R V has it, not where the A9 III has it
    mem.write(IMAGER, bytes(4))
    r, t = go(L5, mem, al)
    ok(not r.bad and r.n_writes == 0 and "a stored record was not found" in t, "L5 with the A9 III's sensor object empty (the chain at the A7R V's address): nothing is written")
    mem = camera()
    mem.write(CTRL + CTRL_DRVPARAM, bytes(4))
    r, t = go(L5, mem, al)
    ok(not r.bad and r.n_writes == 0 and "a stored record was not found" in t, "L5 with a null drive-parameter pointer at control +0x6bc: nothing is written")
    # the other kits' sensor steps on an A9 III: they must write nothing (an A9 III owner might run another kit)
    foreign = [("A7R V kit L5 (ogsq_a7r5_v1)", HERE.parent / "helper_a7r5/libJit_a7r5_L5.so", 0x1774E9C),
               ("A7R V kit B5 (fhband_a7r5_v1)", HERE.parent / "helper_a7r5/libJit_a7r5_B5.so", 0x1774E9C),
               ("A7R V kit T5 (ogbb_a7r5_v1)", HERE.parent / "helper_a7r5/libJit_a7r5_T5.so", 0x1774E9C),
               ("A7CR kit L5 (ogsq_a7cr_v1)", HERE.parent / "helper_a7cr/libJit_a7cr_L5.so", 0x18AD93C),
               ("A1 II kit L5 (ogsq_a1m2_v1)", HERE.parent / "helper_a1m2/libJit_a1m2_L5.so", 0x1790350),
               ("A1 II kit M5 (ogm2_a1m2_v1, the mode swap)", HERE.parent / "helper_a1m2/libJit_a1m2_M5.so", 0x1790350),
               ("A1 II kit B5 (fhband_a1m2_v1)", HERE.parent / "helper_a1m2/libJit_a1m2_B5.so", 0x1790350),
               ("A1 kit L5 (ogsq_a1_v1)", HERE.parent / "helper_a1/libJit_a1_L5.so", 0x13399E0),
               ("A1 kit T5 (ogbb_a1_v1)", HERE.parent / "helper_a1/libJit_a1_T5.so", 0x13399E0),
               ("FX30 kit L5 (ogsq_fx30_v1)", HERE.parent / "helper_fx30/libJit_fx30_L5.so", 0x13BD0D8),
               ("FX3 kit L5 (ogsq_fx3_v1)", HERE.parent / "helper_fx3/libJit_fx3_L5.so", 0x127AB68),
               ("FX2 kit L5 (ogsq_fx2_v1)", HERE.parent / "helper_fx2/libJit_fx2_L5.so", 0x1750860),
               ("A6700 kit L5 (ogsq_a6700_v1)", HERE.parent / "helper_a6700/libJit_a6700_L5.so", 0x17FAB08),
               ("A7C II kit level 5 (ogsq_c2_v1)", HERE.parent / "helper_c2/libJit_c2_level5_ogsq_c2_v1.so", 0x18AEB8C),
               ("A7 IV level 5 (ogsq_v3)", HERE.parent / "helper/libJit_level5_ogsq_v3.so", 0x12B9CE0)]
    for label, path, their_imager in foreign:
        if not path.is_file():
            print("NOTE  %s not built: skipped" % label)
            continue
        mem = camera(imager=their_imager)                  # even with its pointer chain made to reach the A9 III's real parameter object
        for off in (0x684, 0x690, 0x698, 0x6AC, 0x6BC, 0x6CC):
            mem.write(CTRL + off, struct.pack("<I", OBJ))
        before = mem.snapshot()
        r, t = go(path.read_bytes(), mem, {})
        ok(not r.bad and r.n_writes == 0 and changed_only(mem, before, {}), f"{label} on an A9 III, its chain led to the A9 III's records: nothing is written")

    # ---- L16 / L17 (output size) and S16 / S17 (screen words)
    t_, srows, _ = emu_size_table.table("a9m3_400")
    assert t_ == 0x1B02E24

    dump_page = (ROOT / "evidence/a9m3/tester_2026-12-05/CT6_20261205T163402Z_a9m3_dump/cp_sizetable_01b03000.bin").read_bytes()
    assert len(dump_page) == 4096

    dcore = design("dfecore_a9m3_v1")

    def words_mem(window=0x0F810000):
        m = Mem(image, window)                             # kit 0.5: the DFE window showing the 4K list's bank, unless a case says otherwise
        if window is not None:                             # its pages in the model from the start, so that a snapshot holds them
            for k in range(8):
                m.page(DFE_WIN + 0x1000 * k)
        for k, (w, h, mid) in enumerate(srows):
            m.write(t_ + 8 * k, struct.pack("<2HI", w, h, mid))
        m.write(0x1B03000, dump_page)                      # the debug block's page as the camera held it (after test4's restart)
        for g in dcore["guards"]:                          # kit 0.5: DFECore's RAM copies as the start-up fill computes them (the design's
            a = int(g["ram_address"], 16)                  # stock words and its guards; build/build_dfecore_a9m3.py emulated the fill)
            if not BASE <= a < BASE + len(image):
                m.write(a, bytes.fromhex(g["bytes"]))
        for x in dcore["sites"]:
            a = int(x["ram_address"], 16)
            if not BASE <= a < BASE + len(image):
                old, mask = bytes.fromhex(x["old"]), bytes.fromhex(x.get("mask", "ffffffff"))
                m.write(a, bytes(old[k] if mask[k] else 0x5A ^ k for k in range(4)))      # the unmasked bytes: a value no step may change
        return m
    for name, s_apply, s_back in (("outsz2560_a9m3_v1", "L16", "L17"), ("lcdfill_a9m3_v1", "S16", "S17"), ("keeplog_a9m3_v1", "K16", "K17"), ("keeplog_a9m3_v2", "N16", "N17"),
                                  ("dfelist_a9m3_v2", "E16", "E17"), ("dfecore_a9m3_v1", "G16", "G17")):
        dw = design(name)
        w_allowed = {}
        for s in dw["sites"]:
            a = int(s["ram_address"], 16)
            mask = bytes.fromhex(s.get("mask", "ffffffff"))
            for k, (o, n) in enumerate(zip(bytes.fromhex(s["old"]), bytes.fromhex(s["new"]))):
                if mask[k]:
                    w_allowed[a + k] = (o, n)
        La, Lb = lib(s_apply), lib(s_back)

        def wstate(mem):
            vals = [(mem.read(a, 1)[0], pr) for a, pr in w_allowed.items()]
            return "stock" if all(v == pr[0] for v, pr in vals) else "new" if all(v == pr[1] for v, pr in vals) else "mixed"
        mem = words_mem()
        assert wstate(mem) == "stock", "the model does not hold the design's stock words"
        before = mem.snapshot()
        r, t = go(La, mem, w_allowed)
        ok(not r.bad and "DONE" in t and wstate(mem) == "new" and changed_only(mem, before, w_allowed),
           f"{s_apply} ({name}) on the model: {len(dw['sites'])} word(s) new, nothing else changed ({r.n_writes} line writes)")
        r, t = go(La, mem, w_allowed)
        ok(not r.bad and "NOTHING TO DO" in t and r.n_writes == 0, f"{s_apply} again: nothing to do")
        r, t = go(Lb, mem, w_allowed)
        ok(not r.bad and "DONE" in t and wstate(mem) == "stock" and changed_only(mem, before, {}), f"{s_back}: stock again, byte for byte")
        r, t = go(Lb, mem, w_allowed)
        ok(not r.bad and "NOTHING TO DO" in t and r.n_writes == 0, f"{s_back} on stock words: nothing to do")
        bad_guard = None
        for g in dw["guards"]:
            mem = words_mem()
            ga = int(g["ram_address"], 16)
            mem.write(ga, bytes([mem.read(ga, 1)[0] ^ 1]))
            r, t = go(La, mem, w_allowed)
            if r.bad or r.n_writes:
                bad_guard = ga
                break
        ok(bad_guard is None, f"{s_apply} with any one of its {len(dw['guards'])} guards wrong: nothing is written")
        mem = words_mem()
        a0 = int(dw["sites"][0]["ram_address"], 16)
        mem.write(a0, b"\x5a\x5a\x5a\x5a")
        r, t = go(La, mem, w_allowed)
        ok(not r.bad and r.n_writes == 0, f"{s_apply} with its first word holding other bytes: nothing is written")
        mem = words_mem()
        r, t = go(La, mem, w_allowed, lose=1)
        ok(not r.bad and "NOT DONE" in t and wstate(mem) == "stock", f"{s_apply} with the first line write lost: everything put back")
    # kit 0.5: E16 / E17 write the image's copy of the DFE list only (dfelist_a9m3_v2): never the DFE window, whatever bank it shows
    el = design("dfelist_a9m3_v2")
    e_allowed = {int(x["ram_address"], 16) + k: (o, n) for x in el["sites"] for k, (o, n) in enumerate(zip(bytes.fromhex(x["old"]), bytes.fromhex(x["new"])))}
    for bank in (0x0F828000, 0x0F810000, None):
        mem = words_mem(bank)
        r, t = go(lib("E16"), mem, e_allowed)
        win_touched = [k for k in range(8) if mem.page(DFE_WIN + 0x1000 * k) != (words_mem(bank).page(DFE_WIN + 0x1000 * k))] if bank else []
        ok(not r.bad and "DONE" in t and not win_touched and all(mem.read(int(x["ram_address"], 16), 4) == bytes.fromhex(x["new"]) for x in el["sites"]),
           "E16 with the DFE window %s: every word new in the image's copy, the window untouched" % ("on bank %#x" % bank if bank else "not modelled (a transfer there would stop the run)"))
    for other in ("K16", "N16", "L16", "G16"):                        # E16 and the other words steps never touch each other's bytes
        mem = words_mem()
        go(lib("E16"), mem, e_allowed)
        before = mem.snapshot()
        ow = {}
        for x in design({"K16": "keeplog_a9m3_v1", "N16": "keeplog_a9m3_v2", "L16": "outsz2560_a9m3_v1", "G16": "dfecore_a9m3_v1"}[other])["sites"]:
            a, mask = int(x["ram_address"], 16), bytes.fromhex(x.get("mask", "ffffffff"))
            for k, (o, n) in enumerate(zip(bytes.fromhex(x["old"]), bytes.fromhex(x["new"]))):
                if mask[k]:
                    ow[a + k] = (o, n)
        r, t = go(lib(other), mem, ow)
        ok(not r.bad and "DONE" in t and changed_only(mem, before, ow), f"E16 then {other}: {other} changed only its own words")
    masked = [x for x in dcore["sites"] if x.get("mask", "ffffffff") != "ffffffff"]
    mem = words_mem()
    keep = {int(x["ram_address"], 16): mem.read(int(x["ram_address"], 16), 4) for x in masked}
    g_allowed = {int(x["ram_address"], 16) + k: (o, nn) for x in dcore["sites"] for k, (o, nn) in
                 enumerate(zip(bytes.fromhex(x["old"]), bytes.fromhex(x["new"]))) if bytes.fromhex(x.get("mask", "ffffffff"))[k]}
    r, t = go(lib("G16"), mem, g_allowed)
    r2, t2 = go(lib("G17"), mem, g_allowed)
    ok(masked and not r.bad and "DONE" in t and not r2.bad and "DONE" in t2 and all(mem.read(a, 4) == v for a, v in keep.items()),
       "G16 then G17 with %d masked word(s): their other bytes (the frame period) kept through both" % len(masked))
    # keep-log against the other words steps: each writes only its own word; K16 / K17 refuse a debug byte set to anything but 0x00 / 0x40
    kl = {0x1B03134 + k: (0, n) for k, n in enumerate(bytes.fromhex("00004000"))}
    for other, oname in (("L16", "outsz2560_a9m3_v1"), ("S16", "lcdfill_a9m3_v1")):
        mem = words_mem()
        r, t = go(lib("K16"), mem, kl)
        before = mem.snapshot()
        ow = {}
        for s_ in design(oname)["sites"]:
            a = int(s_["ram_address"], 16)
            for k, (o, n) in enumerate(zip(bytes.fromhex(s_["old"]), bytes.fromhex(s_["new"]))):
                ow[a + k] = (o, n)
        r2, t2 = go(lib(other), mem, ow)
        ok(not r.bad and "DONE" in t and not r2.bad and "DONE" in t2 and changed_only(mem, before, ow) and mem.read(0x1B03136, 1) == b"\x40",
           f"K16 then {other}: both done, {other} changed only its own words, the debug byte still 0x40")
    for v in (0x42, 0x02, 0x01):
        mem = words_mem()
        mem.write(0x1B03136, bytes([v]))
        r, t = go(lib("K16"), mem, kl)
        r2, t2 = go(lib("K17"), mem, kl)
        ok(not r.bad and r.n_writes == 0 and not r2.bad and r2.n_writes == 0 and mem.read(0x1B03136, 1) == bytes([v]),
           f"K16 / K17 with the debug byte already {v:#04x} (set some other way): nothing is written")
    mem = words_mem()
    mem.write(0x1B03108, b"\x00\x00\x04\x00")              # DebugSW bit 2 set by someone else: same 64-byte line; K16 must keep it
    r, t = go(lib("K16"), mem, kl)
    ok(not r.bad and "DONE" in t and mem.read(0x1B0310A, 1) == b"\x04" and mem.read(0x1B03136, 1) == b"\x40",
       "K16 with DebugSW 0x1b0310a = 0x04 (the same 64-byte line): done, DebugSW kept")
    # kit 0.13: N16 / N17 never touch the debug block; with a byte that K16 (kits 0.4 to 0.12) left, the put back N17 then K17 gives stock
    n_new = {int(x["ram_address"], 16) + k: (o, n) for x in design("keeplog_a9m3_v2")["sites"] for k, (o, n) in enumerate(zip(bytes.fromhex(x["old"]), bytes.fromhex(x["new"])))}
    both = {**kl, **n_new}
    block = lambda m: m.read(0x1B03000, 0x1000)
    mem = words_mem()
    stock0, blk = mem.snapshot(), block(mem)
    r, t = go(lib("N16"), mem, n_new)
    ok(not r.bad and "DONE" in t and block(mem) == blk, "N16: the page of the debug block (saved by the camera) stays byte for byte as it was")
    r, t = go(lib("K17"), mem, both)
    ok(not r.bad and r.n_writes == 0, "K17 alone while N16 is applied: nothing is written (its guards are Sony's two branches)")
    for first, what in ((None, "N16 on a stock camera"), ("K16", "N16 on a camera that kept K16's byte"), ("K16 only", "a camera that kept K16's byte, N16 never applied")):
        mem = words_mem()
        if first:
            go(lib("K16"), mem, kl)
        if first != "K16 only":
            r, t = go(lib("N16"), mem, both)
            ok(not r.bad and "DONE" in t, what + ": applied")
        r, t = go(lib("N17"), mem, both)
        r2, t2 = go(lib("K17"), mem, both)
        ok(not r.bad and not r2.bad and ("DONE" if first != "K16 only" else "NOTHING TO DO") in t and ("DONE" if first else "NOTHING TO DO") in t2 and changed_only(mem, stock0, {}),
           what + ", then the put back N17, K17: stock, byte for byte")
    mem = Mem(image)                                       # before a movie mode has run its size set-up the table is zero
    r, t = go(lib("L16"), mem, {})
    ok(not r.bad and r.n_writes == 0, "L16 with the size table still zero (no movie mode has run): nothing is written")
    # kit 0.11: C16 / X16, the Movie closing record set grown to 44 records (recset4k_a9m3_v1 / recsettall_a9m3_v1): level 16 only, every
    # site a word of the loaded image, the switch word (struct 0xfcc0c0 word 1) the LAST site, an undo in reverse order
    rs_des = {"C16": design("recset4k_a9m3_v1"), "X16": design("recsettall_a9m3_v1")}
    rs_allowed = {k: {int(x["ram_address"], 16) + j: (o, n) for x in d["sites"] for j, (o, n) in enumerate(zip(bytes.fromhex(x["old"]), bytes.fromhex(x["new"])))}
                  for k, d in rs_des.items()}
    SWITCH_LINE, AREA = 0xFCC0C0, (0xFF2780, 0xFF2D40)

    def logged(mem):
        log, orig = [], mem.write

        def w(a, data):
            log.append(a)
            orig(a, data)
        mem.write = w
        return log

    def rs_state(mem, k):
        vals = [(mem.read(a, 1)[0], pr) for a, pr in rs_allowed[k].items()]
        return "stock" if all(v == pr[0] for v, pr in vals) else "new" if all(v == pr[1] for v, pr in vals) else "mixed"
    for k, d in rs_des.items():
        al, n_sites, build = rs_allowed[k], len(d["sites"]), d["build_id"]
        line_of = [int(x["ram_address"], 16) & ~63 for x in d["sites"]]
        assert int(d["sites"][-1]["ram_address"], 16) == SWITCH_LINE + 4 and line_of.count(SWITCH_LINE) == 1
        mem = words_mem()
        assert rs_state(mem, k) == "stock", "the model does not hold the design's stock words"
        before = mem.snapshot()
        log = logged(mem)
        r, t = go(lib(k), mem, al)
        ok(not r.bad and "DONE" in t and rs_state(mem, k) == "new" and changed_only(mem, before, al) and r.n_writes == n_sites,
           f"{k} ({d['design']}) on the model: {n_sites} words new ({n_sites - 1} descriptor and record words, then the switch), nothing else changed")
        ok(log == line_of and log[-1] == SWITCH_LINE and all(AREA[0] <= a < AREA[1] for a in log[:-1]),
           f"{k}: the lines are written in the design's order, every one in the borrowed area {AREA[0]:#x}..{AREA[1]:#x} but the LAST, the switch's line {SWITCH_LINE:#x}")
        ok(("== level 16: apply the words of %s\nbuild %s\n" % (d["design"], build)) in t,
           f"{k}: the library prints its design, then 'build {build}' on the next line")
        del mem.write
        r, t = go(lib(k), mem, al)
        ok(not r.bad and "NOTHING TO DO" in t and r.n_writes == 0, f"{k} again: nothing to do")
        mem = words_mem(None)
        r, t = go(lib(k), mem, al)
        ok(not r.bad and "DONE" in t and rs_state(mem, k) == "new", f"{k} with no DFE window in the model (a transfer there would stop the run): done")
        bad_guard = None
        for g in d["guards"]:
            mem = words_mem()
            ga = int(g["ram_address"], 16)
            mem.write(ga, bytes([mem.read(ga, 1)[0] ^ 1]))
            r, t = go(lib(k), mem, al)
            if r.bad or r.n_writes:
                bad_guard = ga
                break
        ok(bad_guard is None, f"{k} with any one of its {len(d['guards'])} guards wrong: nothing is written")
        for what, a, v in (("the descriptor's first word", int(d["sites"][0]["ram_address"], 16), b"\x5a" * 4),
                           ("a record word in the middle", int(d["sites"][n_sites // 2]["ram_address"], 16), b"\x5a" * 4),
                           ("the switch word (another address, 0xfcc9d4)", SWITCH_LINE + 4, struct.pack("<I", 0xFCC9D4))):
            mem = words_mem()
            mem.write(a, v)
            r, t = go(lib(k), mem, al)
            ok(not r.bad and r.n_writes == 0, f"{k} with {what} holding other bytes: nothing is written")
        for lose, what in ((1, "the first line write"), (n_sites // 2, "a line write in the middle"), (n_sites, "the switch's line write (the last)")):
            mem = words_mem()
            before = mem.snapshot()
            log = logged(mem)
            r, t = go(lib(k), mem, al, lose=lose)
            undo = log[lose - 1:]
            ok(not r.bad and "NOT DONE" in t and rs_state(mem, k) == "stock" and changed_only(mem, before, {})
               and undo == line_of[:lose][::-1],
               f"{k} with {what} lost: everything put back byte for byte, in reverse order ({'the switch first' if lose == n_sites else 'from the lost word back'})")
    for a_, b_ in (("C16", "X16"), ("X16", "C16")):
        mem = words_mem()
        r, t = go(lib(a_), mem, rs_allowed[a_])
        snap = mem.snapshot()
        r2, t2 = go(lib(b_), mem, rs_allowed[b_])
        ok(not r.bad and "DONE" in t and not r2.bad and r2.n_writes == 0 and mem.snapshot() == snap and rs_state(mem, a_) == "new",
           f"{b_} on {a_}'s state: nothing is written, {a_}'s state stays whole (switch the camera off between them)")
    for other, oname in (("E16", "dfelist_a9m3_v2"), ("K16", "keeplog_a9m3_v1"), ("N16", "keeplog_a9m3_v2"), ("L16", "outsz2560_a9m3_v1"), ("G16", "dfecore_a9m3_v1"),
                         ("S16", "lcdfill_a9m3_v1")):
        ow = {int(x["ram_address"], 16) + j: (o, n) for x in design(oname)["sites"] for j, (o, n) in
              enumerate(zip(bytes.fromhex(x["old"]), bytes.fromhex(x["new"]))) if bytes.fromhex(x.get("mask", "ffffffff"))[j]}
        for k in rs_des:
            mem = words_mem()
            r, t = go(lib(other), mem, ow)
            before = mem.snapshot()
            r2, t2 = go(lib(k), mem, rs_allowed[k])
            r3, t3 = go(lib(other), mem, ow)
            ok(not r.bad and "DONE" in t and not r2.bad and "DONE" in t2 and changed_only(mem, before, rs_allowed[k]) and not r3.bad
               and "NOTHING TO DO" in t3, f"{other} then {k}: both done, {k} changed only its own words, {other} still applied")
    for label, path in (("A7R V kit L16 (outsz2560_a7r5_v1)", HERE.parent / "helper_a7r5/libJit_a7r5_L16.so"),
                        ("A7R V kit S16 (lcdfill_a7r5_v1)", HERE.parent / "helper_a7r5/libJit_a7r5_S16.so"),
                        ("A7CR kit L16 (outsz2560_a7cr_v1)", HERE.parent / "helper_a7cr/libJit_a7cr_L16.so"),
                        ("A7CR kit S16 (lcdfill_a7cr_v1)", HERE.parent / "helper_a7cr/libJit_a7cr_S16.so"),
                        ("A1 II kit L16 (outsz2560_a1m2_v1)", HERE.parent / "helper_a1m2/libJit_a1m2_L16.so"),
                        ("A1 II kit S16", HERE.parent / "helper_a1m2/libJit_a1m2_S16.so"),
                        ("FX30 kit S16 (lcd32dsq_fx30_v1)", HERE.parent / "helper_fx30/libJit_fx30_S16.so"),
                        ("FX30 kit L16 (outsz2560_fx30_v1)", HERE.parent / "helper_fx30/libJit_fx30_L16.so"),
                        ("FX2 kit S16 (lcd32dsq_fx2_v1)", HERE.parent / "helper_fx2/libJit_fx2_S16.so"),
                        ("FX2 kit L16 (outsz2560_fx2_v1)", HERE.parent / "helper_fx2/libJit_fx2_L16.so"),
                        ("A1 kit L16 (outsz2560_a1_v1)", HERE.parent / "helper_a1/libJit_a1_L16.so"),
                        ("A1 kit S16 (lcdratio32_a1_v1)", HERE.parent / "helper_a1/libJit_a1_S16.so"),
                        ("A1 kit W16 (lcdfill_a1_v1)", HERE.parent / "helper_a1/libJit_a1_W16.so"),
                        ("A6700 kit L16 (outsz2560_a6700_v1)", HERE.parent / "helper_a6700/libJit_a6700_L16.so"),
                        ("A6700 kit S16", HERE.parent / "helper_a6700/libJit_a6700_S16.so"),
                        ("A7 IV level 16 (outsz2560_v1)", HERE.parent / "helper/libJit_level16_outsz2560_v1.so"),
                        ("A7 IV level 16 (lcdfill_v2)", HERE.parent / "helper/libJit_level16_lcdfill_v2.so")):
        if path.is_file():
            mem = words_mem()
            before = mem.snapshot()
            r, t = go(path.read_bytes(), mem, {})
            ok(not r.bad and r.n_writes == 0 and changed_only(mem, before, {}), f"{label} on an A9 III: nothing is written")
        else:
            print("NOTE  %s not built: skipped" % label)

    # ---- the encoder side: L19 / L20 / N19 / M19 / M20, and XAVC S-I 4K: I19 / I20 / J19 / J20
    av, lm = ex("nflasha3/av-cam.bin"), ex("nflasha15/lib/libmpr.so")
    av = bytes([0x5A]) * 0x1000 + av[0x1000:]
    phoff, phentsize, phnum = struct.unpack_from("<Q", lm, 0x20)[0], *struct.unpack_from("<HH", lm, 0x36)
    span = next(struct.unpack_from("<IIQQQQQQ", lm, phoff + k * phentsize) for k in range(phnum) if struct.unpack_from("<I", lm, phoff + k * phentsize)[0] == 1)[5]
    lspan = (span + 0xFFF) & ~0xFFF
    lm0 = lm[:span].ljust(lspan, b"\0")
    mfiles = dict(files)
    mfiles["/proc/self/mem"] = b""
    mfiles["/proc/self/maps"] = (b"00400000-00409000 r-xp 00000000 fc:8f 81970                              /usr/bin/im.elf\n"
                                 + b"%x-%x r-xp 00000000 fc:8f 55354                          /usr/lib/libmpr.so\n" % (LM_AT, LM_AT + lspan)
                                 + b"%x-%x ---p %08x fc:8f 55354                          /usr/lib/libmpr.so\n" % (LM_AT + lspan, LM_AT + lspan + 0x10000, lspan)
                                 + b"7f8b936000-7f8b991000 r-xp 00000000 fc:8f 55344                          /usr/lib/libsencore.so\n")
    V2, V1, V3, SI, SJ = "ogfile2560_hs_s_a9m3_v2", "ogfile2560_hs_s_a9m3_v1", "ogfile2560_hs_s_a9m3_v3", "ogfilesi2560_a9m3_v1", "ogfilesi2560_a9m3_v2"
    sts = {}
    for dn in (V2, V1, V3, SI, SJ):
        fl = design(dn)
        sts[dn] = {"av-cam.bin": [], "libmpr.so": []}
        for p in fl["patches"]:
            sts[dn][p["binary"]].append((int(p["file_off"], 16), bytes.fromhex(p["old"]), bytes.fromhex(p["new"])))
    count = lambda dn: "%d + %d" % (len(sts[dn]["av-cam.bin"]), len(sts[dn]["libmpr.so"]))

    def applied(blob, dn, which):
        b = bytearray(blob)
        for o, old, new in sts[dn][which]:
            b[o:o + len(new)] = new
        return bytes(b)

    def on(*dns):
        a, m = av, lm0
        for dn in dns:
            a, m = applied(a, dn, "av-cam.bin"), applied(m, dn, "libmpr.so")
        return a, m

    def mp(step, av_mem, lm_mem, libpath=None, **wrong):
        r = E.Run(libpath.read_bytes() if libpath else lib(step), int(step[1:]), mfiles, dirs, {E.AVCAM_PHYS: av_mem}, own={LM_AT: lm_mem})
        r.kview_fail = False
        r.stale = {E.AVCAM_PHYS + o for o in wrong.get("stale", ())}
        r.pwrite_lost = {LM_AT + o for o in wrong.get("pwrite_lost", ())}
        r.go()
        return r, r.writes.get(RESULT, b"").decode("utf8", "replace"), bytes(r.phys[E.AVCAM_PHYS]), bytes(r.uc.mem_read(LM_AT, lspan))
    assert E.AVCAM_PHYS == 0x401000000
    (av2, lm2), (av1, lm1), (avm, lmm) = on(V2), on(V1), on(V3)
    ok(av1 == av2 and lm1 != lm2, "the two encoder designs v1 and v2 differ only in libmpr.so (the two MP4 header heights, `mov w5` on this body)")
    ok(lmm == lm2 and avm != av2, "the 29.97p design v3 differs from v2 only in av-cam.bin (%d more sites)" % (len(sts[V3]["av-cam.bin"]) - len(sts[V2]["av-cam.bin"])))
    r, t, a, m = mp("L19", av, lm0)
    ok(not r.bad and a == av2 and m == lm2 and "DONE" in t, f"L19 ({V2}): {count(V2)} sites new, every other byte unchanged")
    r, t, a, m = mp("L19", av2, lm2)
    ok(not r.bad and a == av2 and m == lm2 and not r.pwrites and not r.map_writes, "L19 again: no write")
    r, t, a, m = mp("L20", av2, lm2)
    ok(not r.bad and a == av and m == lm0 and "DONE" in t, "L20: both stock again, byte for byte")
    r, t, a, m = mp("N19", av, lm0)
    ok(not r.bad and a == av1 and m == lm1 and "DONE" in t, f"N19 ({V1}, --no-meta): its {count(V1)} sites new, the heights stock")
    r, t, a, m = mp("L20", av1, lm1)
    ok(not r.bad and a == av and m == lm0 and "DONE" in t, "L20 on a camera holding N19's state: both stock again, byte for byte")
    r, t, a, m = mp("L19", av1, lm1)
    ok(not r.bad and a == av2 and m == lm2 and "DONE" in t and len(r.pwrites) == 2 and not r.map_writes, "L19 on a camera holding N19's state: only the two heights written")
    # M19 / M20: the same with 29.97p (--rate30), in L19's place
    r, t, a, m = mp("M19", av, lm0)
    ok(not r.bad and a == avm and m == lmm and "DONE" in t, f"M19 ({V3}, --rate30): {count(V3)} sites new, every other byte unchanged")
    r, t, a, m = mp("M19", avm, lmm)
    ok(not r.bad and a == avm and m == lmm and not r.pwrites and not r.map_writes and "NOTHING TO DO" in t, "M19 again: nothing to do, no write")
    r, t, a, m = mp("M20", avm, lmm)
    ok(not r.bad and a == av and m == lm0 and "DONE" in t, "M20: both stock again, byte for byte")
    r, t, a, m = mp("M20", av, lm0)
    ok(not r.bad and a == av and m == lm0 and not r.pwrites and not r.map_writes and "NOTHING TO DO" in t, "M20 on a stock camera: nothing to do, no write")
    r, t, a, m = mp("M19", av2, lm2)
    ok(not r.bad and a == avm and m == lmm and "DONE" in t and not r.pwrites, "M19 on a camera holding L19's state: only the 29.97p sites of av-cam.bin written (v2's sites are v3's)")
    r, t, a, m = mp("L19", avm, lmm)
    ok(not r.bad and a == avm and m == lmm and not r.pwrites and not r.map_writes and "NOTHING TO DO" in t, "L19 on a camera holding M19's state: nothing to do, no write")
    for label, (a0, m0) in (("L19's", (av2, lm2)), ("N19's", (av1, lm1))):
        r, t, a, m = mp("M20", a0, m0)
        ok(not r.bad and a == av and m == lm0 and "DONE" in t, f"M20 on a camera holding {label} state: both stock again, byte for byte (M20 is the put back of every encoder version)")
    r, t, a, m = mp("L20", avm, lmm)
    left = sum(1 for o, old, new in sts[V3]["av-cam.bin"] if a[o:o + len(new)] == new)
    ok(not r.bad and m == lm0 and left == len(sts[V3]["av-cam.bin"]) - len(sts[V2]["av-cam.bin"]) and "DONE" in t,
       f"L20 on a camera holding M19's state: it puts back L19's sites only, {left} 29.97p sites stay (so the kit's put back is M20)")
    bad_av = bytearray(av)
    bad_av[design(V2)["descriptors"][0]["descriptor"] * 0x90 + DESC + 0x28] ^= 1
    for step in ("L19", "M19"):
        r, t, a, m = mp(step, bytes(bad_av), lm0)
        ok(not r.bad and a == bytes(bad_av) and m == lm0 and not r.pwrites and not r.map_writes, f"{step} with a guard of av-cam.bin wrong (a descriptor's profile key): nothing is written")
    for step, dn in (("L19", V2), ("M19", V3)):
        guards = [int(x["file_off"], 16) for x in design(dn)["libmpr_code_guards"][0]["guards"]]
        for g in guards:
            bad_lm = bytearray(lm0)
            bad_lm[g] ^= 1
            r, t, a, m = mp(step, av, bytes(bad_lm))
            if r.bad or a != av or m != bytes(bad_lm) or r.pwrites or r.map_writes:
                ok(False, "%s with the code guard at %#x wrong: nothing is written" % (step, g))
                break
        else:
            ok(len(guards) == 8, f"{step} with any one of the {len(guards)} instructions around the two MP4 heights wrong: nothing is written")
        for g, what in ((UNIT + 0x20, "the 4K unit row"), (CLIP + 0x50, "clip row 5")):
            bad = bytearray(av)
            bad[g] ^= 1
            r, t, a, m = mp(step, bytes(bad), lm0)
            ok(not r.bad and a == bytes(bad) and m == lm0 and not r.pwrites and not r.map_writes, f"{step} with {what} of av-cam.bin not the file's: nothing is written")
        r, t, a, m = mp(step, av, lm0, pwrite_lost=[sts[dn]["libmpr.so"][0][0]])
        ok(not r.bad and a == av and m == lm0 and "NOT DONE" in t, f"{step} with a libmpr.so write lost: everything put back")
        r, t, a, m = mp(step, av, lm0, stale=[sts[dn]["av-cam.bin"][3][0]])
        ok(not r.bad and a == av and m == lm0 and "NOT DONE" in t, f"{step} with the kernel's view not following a write: everything put back")
    # the S-I steps
    si, sj = sts[SI], sts[SJ]
    ok(not ({o for o, _, _ in sj["av-cam.bin"]} & {o for o, _, _ in sts[V3]["av-cam.bin"]}) and not ({o for o, _, _ in sj["libmpr.so"]} & {o for o, _, _ in sts[V3]["libmpr.so"]}),
       "the S-I steps' sites (%s; with 29.97p %s) are none of L19's or M19's" % (count(SI), count(SJ)))
    av3, lm3 = on(V2, SI)
    r, t, a, m = mp("I19", av2, lm2)
    ok(not r.bad and a == av3 and m == lm3 and "DONE" in t, f"I19 after L19 (the apply's order): the {count(SI)} S-I sites new, L19's and every other byte as they were")
    r, t, a, m = mp("I19", av3, lm3)
    ok(not r.bad and a == av3 and m == lm3 and not r.pwrites and not r.map_writes and "NOTHING TO DO" in t, "I19 again: nothing to do, no write")
    r, t, a, m = mp("L19", av3, lm3)
    ok(not r.bad and a == av3 and m == lm3 and not r.pwrites and not r.map_writes, "L19 on a camera holding L19 and I19 (an apply run again): no write")
    r, t, a, m = mp("I20", av3, lm3)
    ok(not r.bad and a == av2 and m == lm2 and "DONE" in t, "I20: the camera holds exactly L19's state again")
    r, t, a, m = mp("L20", av3, lm3)
    ok(not r.bad and (a, m) == on(SI) and "DONE" in t, "L20 on a camera holding both: puts back L19's sites only, the S-I sites stay (the S-I put back is its own step)")
    r, t, a, m = mp("I19", av, lm0)
    ok(not r.bad and (a, m) == on(SI) and "DONE" in t, "I19 on a stock camera (without L19): its own sites only")
    r, t, a, m = mp("I19", av1, lm1)
    ok(not r.bad and (a, m) == on(V1, SI) and "DONE" in t, "I19 after N19 (--no-meta)")
    r, t, a, m = mp("I19", av2, lm2, pwrite_lost=[si["libmpr.so"][0][0]])
    ok(not r.bad and a == av2 and m == lm2 and "NOT DONE: a step failed; every site this run touched was put back" in t, "I19 with its libmpr.so write lost: everything it wrote put back")
    r, t, a, m = mp("I19", av2, lm2, stale=[si["av-cam.bin"][5][0]])
    ok(not r.bad and a == av2 and m == lm2 and "NOT DONE" in t, "I19 with the kernel's view not following a write: everything it wrote put back")
    for step, dn, (a0, m0) in (("I19", SI, (av2, lm2)), ("J19", SJ, (avm, lmm))):
        fsg = [(int(x["descriptor"]) * 0x90 + DESC + 0x28) for x in design(dn)["descriptors"]]
        for g in fsg + [UNIT + 0x20, CLIP + 0x50]:
            bad_av = bytearray(a0)
            bad_av[g] ^= 1
            r, t, a, m = mp(step, bytes(bad_av), m0)
            if r.bad or a != bytes(bad_av) or m != m0 or r.pwrites or r.map_writes:
                ok(False, "%s with the guard at %#x wrong: nothing is written" % (step, g))
                break
        else:
            ok(True, f"{step} with any one of its {len(fsg) + 2} av-cam.bin guards wrong (the {len(fsg)} profile keys, the 4K unit row, clip row 5): nothing is written")
        bad_lm = bytearray(m0)
        bad_lm[sts[dn]["libmpr.so"][0][0] - 4] ^= 1
        r, t, a, m = mp(step, a0, bytes(bad_lm))
        ok(not r.bad and a == a0 and m == bytes(bad_lm) and not r.pwrites and not r.map_writes, f"{step} with comb row 9's codec / width guard not the file's: nothing is written")
    # J19 / J20: the S-I step with 29.97p (--rate30), in I19's place, after M19
    avj, lmj = on(V3, SJ)
    r, t, a, m = mp("J19", avm, lmm)
    ok(not r.bad and a == avj and m == lmj and "DONE" in t, f"J19 after M19 (--rate30): the {count(SJ)} S-I sites new, M19's and every other byte as they were")
    r, t, a, m = mp("J19", avj, lmj)
    ok(not r.bad and a == avj and m == lmj and not r.pwrites and not r.map_writes and "NOTHING TO DO" in t, "J19 again: nothing to do, no write")
    r, t, a, m = mp("J20", avj, lmj)
    ok(not r.bad and a == avm and m == lmm and "DONE" in t, "J20: the camera holds exactly M19's state again")
    r, t, a, m = mp("J19", av3, lm3)
    ok(not r.bad and (a, m) == on(V2, SJ) and "DONE" in t and not r.pwrites, "J19 on a camera holding L19 and I19: only the 29.97p S-I sites written (I19's sites are J19's)")
    r, t, a, m = mp("J20", av3, lm3)
    ok(not r.bad and a == av2 and m == lm2 and "DONE" in t, "J20 on a camera holding L19 and I19: the S-I sites stock again (J20 is the put back of either S-I version)")
    r, t, a, m = mp("M20", *on(V2, SI))
    ok(not r.bad and (a, m) == on(SI) and "DONE" in t, "M20 on a camera holding L19 and I19: the HS/S sites stock, the S-I sites stay (J20 is theirs)")
    r, t, a, m = mp("J20", av2, lm2)
    ok(not r.bad and a == av2 and m == lm2 and not r.pwrites and not r.map_writes and "NOTHING TO DO" in t, "J20 without an S-I step applied (--no-si): nothing to do, no write")
    # the put back's order J20, M20 from every applied state of the kit
    for label, state_ in (("L19 + I19", on(V2, SI)), ("N19 + I19", on(V1, SI)), ("M19 + J19", on(V3, SJ)), ("L19", on(V2)), ("N19", on(V1)), ("M19", on(V3))):
        r, t, a, m = mp("J20", *state_)
        r2, t2, a, m = mp("M20", a, m)
        ok(not r.bad and not r2.bad and a == av and m == lm0, f"J20 then M20 on a camera holding {label}: av-cam.bin and libmpr.so stock again, byte for byte")
    for label, path in (("A7R V kit L19 (ogfile2560_hs_s_a7r5_v2)", HERE.parent / "helper_a7r5/libJit_a7r5_L19.so"),
                        ("A7R V kit M19 (ogfile2560_hs_s_a7r5_v3)", HERE.parent / "helper_a7r5/libJit_a7r5_M19.so"),
                        ("A7R V kit I19 (ogfilesi2560_a7r5_v1)", HERE.parent / "helper_a7r5/libJit_a7r5_I19.so"),
                        ("A7CR kit L19 (ogfile2560_hs_s_a7cr_v2)", HERE.parent / "helper_a7cr/libJit_a7cr_L19.so"),
                        ("A1 II kit L19 (ogfile2560_hs_s_a1m2_v2)", HERE.parent / "helper_a1m2/libJit_a1m2_L19.so"),
                        ("A1 II kit I19", HERE.parent / "helper_a1m2/libJit_a1m2_I19.so"),
                        ("A6700 kit L19 (the same libmpr compile)", HERE.parent / "helper_a6700/libJit_a6700_L19.so"),
                        ("A6700 kit I19", HERE.parent / "helper_a6700/libJit_a6700_I19.so"),
                        ("FX30 kit L19 (ogfile2560_hs_s_fx30_v2)", HERE.parent / "helper_fx30/libJit_fx30_L19.so"),
                        ("FX3 kit L19 (ogfile2560_hs_s_fx3_v2)", HERE.parent / "helper_fx3/libJit_fx3_L19.so"),
                        ("FX3 kit I19 (ogfilesi2560_fx3_v1)", HERE.parent / "helper_fx3/libJit_fx3_I19.so"),
                        ("FX2 kit L19 (ogfile2560_hs_s_fx2_v2)", HERE.parent / "helper_fx2/libJit_fx2_L19.so"),
                        ("A1 kit L19 (ogfile2560_hs_s_a1_v2)", HERE.parent / "helper_a1/libJit_a1_L19.so"),
                        ("A1 kit I19 (ogfilesi2560_a1_v1)", HERE.parent / "helper_a1/libJit_a1_I19.so"),
                        ("A7 IV level 19 (ogfile2560_hs_s_v2)", HERE.parent / "helper/libJit_level19_ogfile2560_hs_s_v2.so"),
                        ("A7 IV level 19 (ogfilesi2560_v1)", HERE.parent / "helper/libJit_level19_ogfilesi2560_v1.so")):
        if path.is_file():
            r, t, a, m = mp("L19", av, lm0, libpath=path)
            ok(not r.bad and a == av and m == lm0 and not r.pwrites and not r.map_writes, f"{label} on an A9 III: nothing is written")
        else:
            print("NOTE  %s not built: skipped" % label)
    print("%d checks passed, %d failed" % (len(passed), len(fail)))
    print("ALL PASS" if not fail else "FAILED: %d" % len(fail))
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
