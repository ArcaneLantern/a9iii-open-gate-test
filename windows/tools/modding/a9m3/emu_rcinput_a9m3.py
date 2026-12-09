# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
"""A9 III 4.00: run the resize set-up 0x5291a4 alone and show the sizes it hands on (A9 III port, 2026-11-30).

  C:\\Python313\\python.exe -B build\\emu_rcinput_a9m3.py [--save] [--designs NAME,NAME]

build/emu_rcinput_a7r5.py with this build's addresses and request layout. The A9 III's resize set-up (SyncRCCalc.cpp; its FATAL prints name
that file) is 0x5291a4 (push at 0x5291a4, pop at 0x5295bc), called once, at 0x52ea3a: r0 = the object 0x17dc468 (movw/movt r5 at
0x52ea28/0x52ea30), r1 = the context 0x17c9d00 + 0x1e7c = the view 0x17cbb7c (sb = 0x17c9d00 from 0x52e7da/0x52e7e0, also on the one
branch into that stretch, 0x52e6da, which follows the same movw/movt at 0x52e67c/0x52e680; movw r0, #0x1e7c; add.w r1, sb, r0).

A HYBRID FORM. The request side is the A1 II's / FX2's (P = context + 0x20 when context +0xa38 is set, else context + 0x930; the size
class at P + 0x9c read by the tbh at 0x529276, = A1 II 0x5214fe, match_thumb exact; view bytes +4/+5 set under the A1 II's conditions:
P +0x1c != 0, +0x20 == 0, +0x88 != 1, +0x6c == 0). The view side is the A7 IV's / A7R V's (output +0x48, drive mode +0x4c, first stage
+0x14, block +0x28) and there is NO OVERRIDE STEP: the set-up's calls are 0x51363c, the sensor-object getter 0xa0f008 with 0xa0f148 and
0xba1c00 (a block run only when context byte +0x103c bits 1-2 are 2), the FATAL print 0xbdf3e2 and the three record readers 0x7d0514
(first scaler -> +0x3c/+0x40/+0x44; = A1 II 0x7cadca, match_thumb exact), 0x7d06ea (+0x14) and 0x7d08d4 (+0x28). Nothing calls an
'output / (1 - margin)' function and the image has no 'rsb #0x10000 + two udiv' sequence (FX2 0xbd3a62, A1 II 0xbceefc;
build/build_ram_words_a9m3.py --fehold asserts both). So the first-scaler size the view hands on is always the records'.

The one size it can change is the OUTPUT (0x5294c4..0x52958c, the A7R V's 0x4b5b1c.. with every request field 4 higher): WHEN REQUEST
+0x20 IS NOT 0 the output (from the movie size table) is limited to the records' first-scaler size, plainly when +0x1c is not 0, through
two ratio tables (0x5295dc / 0x5295fc by P +0x124, 0x52961c / 0x529638 by P +0xa4) when it is 0; width & 0xffe0. With +0x20 = 0 the limit
is skipped (0x5294c8 beq 0x52958e). +0x20 = 1 or 2 takes the stills live-view size (table class 0 entry 1) instead of the class's entry.
Under the A1 II's / FX2's conditions view byte +5 = 1 needs +0x20 = 0, and the FX2 camera's saved view had +4/+5 = 1/1 (F1019): by that
reading the 4K movie request of this request layout has +0x20 = 0 and takes no limit. Not read on an A9 III.

What is run: the function itself on the A9 III's image, RAM zero but for the movie size table (build/emu_size_table.py a9m3_400) and
the request block (P = context + 0x20 because context +0xa38 is set; drive mode at +0; +0x18 = 1 (else the view is marked idle); size class
3 at +0x9c; +0x20 = 0 (the movie request) or 3 with +0x1c = 1 (the limited kind)). The lead's sensor designs (ogsq_a9m3_v1,
ogh2560_a9m3_v1, fhband_a9m3_v1) are run when their files are in modding/designs. Sizes only: nothing reaches hardware.
"""
import json
import struct
import sys
from pathlib import Path

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE
from unicorn import arm_const as A

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "build"))
import emu_size_table  # noqa: E402
import locate_file  # noqa: E402

BUILD, B = "a9m3_400", 0x108000
IMG = locate_file.locate(BUILD, "cpapp-b.bin").read_bytes()
SETUP, RECORD_SIZE, PRINT, CALLER = 0x5291A4, 0x7D0514, 0xBDF3E2, 0x52EA3A
OBJECT, CONTEXT, VIEW_OFF = 0x17DC468, 0x17C9D00, 0x1E7C      # what the caller 0x52ea3a passes
H = 0x30000000                                      # harness block, outside the firmware's RAM
OBJ, OBJ2, CTX, VIEW, OUT, STACK, RET = H, H + 0x1000, H + 0x10000, H + 0x20000, H + 0x21000, H + 0x80000, H + 0x90000
DES = ROOT / "modding/designs"
OUTSZ = "outsz2560_a9m3_v1"
SENSOR = ("ogsq_a9m3_v1", "ogh2560_a9m3_v1", "fhband_a9m3_v1")   # the lead's sensor-side designs (run when their files exist)
MODES = (0x8C0, 0x820)                              # the two FF 4K drive modes (one record pair, 0xdfbde0 / 0xdfc998)


def design_writes(name):
    d = json.loads((DES / f"{name}.json").read_text(encoding="utf8"))
    assert d["build"] == BUILD, name
    if d.get("kind") == "ram_words":
        return [(int(s["ram_address"], 16), bytes.fromhex(s["old"]), bytes.fromhex(s["new"])) for s in d["sites"]]
    return [(int(p["addr"], 16), bytes.fromhex(p["old"]), bytes.fromhex(p["new"])) for p in d["patches"]]


def machine(designs):
    uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
    uc.mem_map(0x100000, 0x2700000)
    uc.mem_map(H, 0x100000)
    uc.mem_write(B, IMG)
    t, rows, _ = emu_size_table.table(BUILD)
    assert t == 0x1B02E24 and rows[9] == (3840, 2160, 0x2D9), (hex(t), rows)
    uc.mem_write(t, b"".join(struct.pack("<HHI", *r) for r in rows))
    for name in designs:
        for addr, old, new in design_writes(name):
            if old and any(old) and len(old) == len(new):       # stored-record sites (run-time RAM, zero here) are not checked against the image
                got = bytes(uc.mem_read(addr, len(old)))
                assert got == old or not any(got), (name, hex(addr))
            uc.mem_write(addr, new)
    calls = {"print": 0}

    def hook(uc_, address, size, _):
        calls["print"] += 1
        uc_.reg_write(A.UC_ARM_REG_PC, uc_.reg_read(A.UC_ARM_REG_LR))
    uc.hook_add(UC_HOOK_CODE, hook, begin=PRINT, end=PRINT)
    return uc, calls


def call(uc, addr, r0, r1=0, r2=0, r3=0, stack=()):
    sp = STACK - 0x100
    uc.mem_write(sp, b"".join(struct.pack("<I", x) for x in stack))
    for reg, v in ((A.UC_ARM_REG_R0, r0), (A.UC_ARM_REG_R1, r1), (A.UC_ARM_REG_R2, r2), (A.UC_ARM_REG_R3, r3),
                   (A.UC_ARM_REG_SP, sp), (A.UC_ARM_REG_LR, RET | 1)):
        uc.reg_write(reg, v)
    uc.emu_start(addr | 1, RET, count=400000)
    assert uc.reg_read(A.UC_ARM_REG_PC) == RET, hex(uc.reg_read(A.UC_ARM_REG_PC))


def run(designs, kind=0, mode=0x8C0):
    uc, calls = machine(designs)
    p = CTX + 0x20
    uc.mem_write(OBJ + 0xC, struct.pack("<I", CTX))
    uc.mem_write(OBJ + 0x38, struct.pack("<I", OBJ2))
    uc.mem_write(CTX + 0xA38, struct.pack("<I", 1))   # P = context + 0x20, view +1 = 0
    for off, v in ((0x00, mode),       # drive mode (view +0x4c)
                   (0x18, 1),          # with +0 != 1: the view is live (view +0 = 1)
                   (0x1C, 1),          # read only when +0x20 != 0: the limit takes the first-scaler size as it is
                   (0x20, kind),       # 0 = no limit; 1, 2 = the stills live view sizes; other = the output limited to the first-scaler size
                   (0x9C, 3)):         # size class 3: base + 0xcc = 0x1b02e6c
        uc.mem_write(p + off, struct.pack("<I", v))
    call(uc, SETUP, OBJ, VIEW)
    view = bytes(uc.mem_read(VIEW, 0x54))
    call(uc, RECORD_SIZE, mode, 0, 0, 0, stack=(OUT, OUT + 8, OUT + 16))
    rec = struct.unpack("<HH", uc.mem_read(OUT, 4))
    u = lambda o: struct.unpack_from("<HH", view, o)
    return {"designs": list(designs), "request_kind_0x20": kind, "mode": hex(mode), "view": view.hex(), "flags_0_2_4_5": [view[0], view[2], view[4], view[5]],
            "first_stage": list(u(0x14)), "first_stage_block_0x14": list(struct.unpack_from("<10H", view, 0x14)),
            "block_0x28": list(struct.unpack_from("<10H", view, 0x28)),
            "first_scaler_in_view": list(u(0x3C)), "view_0x40": list(u(0x40)), "view_0x44": list(u(0x44)),
            "first_scaler_by_records": list(rec), "output": list(u(0x48)), "view_mode": hex(struct.unpack_from("<I", view, 0x4C)[0]),
            "log_prints": calls["print"], "sizes_agree": list(u(0x3C)) == list(rec)}


def main():
    extra = [n for n in SENSOR if (DES / f"{n}.json").exists()]
    if "--designs" in sys.argv:
        extra += [n for n in sys.argv[sys.argv.index("--designs") + 1].split(",") if n and n not in extra]
    assert (DES / f"{OUTSZ}.json").exists(), "run build/build_ram_words_a9m3.py first"
    m, lim = "movie request (+0x20 = 0)", "limited kind (+0x20 = 3)"
    cases = {}
    for kind, k in ((0, m), (3, lim)):
        cases[f"stock, {k}"] = ((), kind, 0x8C0)
        cases[f"outsz, {k}"] = ((OUTSZ,), kind, 0x8C0)
        for n in extra:
            cases[f"{n}, {k}"] = ((n,), kind, 0x8C0)
            cases[f"{n} + outsz, {k}"] = ((n, OUTSZ), kind, 0x8C0)
    cases["stock, movie request, mode 0x820"] = ((), 0, 0x820)
    cases["outsz, movie request, mode 0x820"] = ((OUTSZ,), 0, 0x820)
    cases["stock, movie request, mode 0x2820"] = ((), 0, 0x2820)
    cases["stock, movie request, mode 0x8c1 (Super 35 4K)"] = ((), 0, 0x8C1)
    cases["stock, movie request, mode 0x7e0 (4K 50/60p)"] = ((), 0, 0x7E0)
    res = {k: run(*v) for k, v in cases.items()}
    for k, r in res.items():
        print("%-56s first scaler %dx%d (records %dx%d, %s); output %dx%d; stage %dx%d; flags %s; prints %d"
              % (k, *r["first_scaler_in_view"], *r["first_scaler_by_records"], "agree" if r["sizes_agree"] else "DIFFER", *r["output"], *r["first_stage"],
                 r["flags_0_2_4_5"], r["log_prints"]))
    checks = []

    def check(name, ok):
        checks.append((name, bool(ok)))
        print("  %s  %s" % ("PASS" if ok else "FAIL", name))
    check("stock, modes 0x8c0 and 0x820: first scaler 4384x2466 in the view and by the records, output 3840x2160",
          all(res[k]["first_scaler_in_view"] == [4384, 2466] and res[k]["sizes_agree"] and res[k]["output"] == [3840, 2160]
              for k in (f"stock, {m}", "stock, movie request, mode 0x820")))
    check("stock FF 4K first stage block: memory width 6080 x 3396 rows (6042 wide, crop 12, 12, 6018 x 3372)",
          res[f"stock, {m}"]["first_stage_block_0x14"] == [6080, 3396, 0, 0, 6042, 3396, 12, 12, 6018, 3372])
    check("the view's first-scaler size is the records' in every case (nothing on the A9 III overrides it)", all(r["sizes_agree"] for r in res.values()))
    check("outsz2560_a9m3_v1 alone, movie request: output 3840x2560, first scaler 4384x2466 unchanged (both modes)",
          all(res[k]["output"] == [3840, 2560] and res[k]["first_scaler_in_view"] == [4384, 2466] for k in (f"outsz, {m}", "outsz, movie request, mode 0x820")))
    check("limited kind, stock: output 3840x2160 kept (the first-scaler picture is larger)", res[f"stock, {lim}"]["output"] == [3840, 2160])
    check("limited kind, outsz alone: the output height is cut to the first scaler's 2466 rows", res[f"outsz, {lim}"]["output"] == [3840, 2466])
    if "ogsq_a9m3_v1" in extra:
        r = res[f"ogsq_a9m3_v1 + outsz, {m}"]
        check("ogsq_a9m3_v1 + outsz, movie request: stage 4020 rows, records still give 4384x2466 (the squeeze), output 3840x2560",
              r["first_stage"][1] == 4020 and r["first_scaler_in_view"] == [4384, 2466] and r["output"] == [3840, 2560])
        check("ogsq_a9m3_v1 + outsz, limited kind: output cut to 3840x2466", res[f"ogsq_a9m3_v1 + outsz, {lim}"]["output"] == [3840, 2466])
    if "ogh2560_a9m3_v1" in extra:
        check("ogh2560_a9m3_v1 + outsz: stage 4020 rows, records give 4384x2560 and the output stays 3840x2560 in both request kinds",
              all(res[f"ogh2560_a9m3_v1 + outsz, {k}"]["first_stage"][1] == 4020 and res[f"ogh2560_a9m3_v1 + outsz, {k}"]["first_scaler_in_view"] == [4384, 2560]
                  and res[f"ogh2560_a9m3_v1 + outsz, {k}"]["output"] == [3840, 2560] for k in (m, lim)))
    check("the view's drive mode word (+0x4c) is the request's", res[f"stock, {m}"]["view_mode"] == "0x8c0" and res["stock, movie request, mode 0x820"]["view_mode"] == "0x820")
    check("no case reaches a log print", all(r["log_prints"] == 0 for r in res.values()))
    verdict = {"override_step_exists": False, "fehold_design": "none (no such code on the A9 III)", "sensor_designs_run": extra,
               "stock_first_stage_in_view": res[f"stock, {m}"]["first_stage_block_0x14"], "stock_first_scaler": res[f"stock, {m}"]["first_scaler_in_view"],
               "movie_request_output_with_outsz": res[f"outsz, {m}"]["output"],
               "limited_kind_output_with_outsz_over_a_2466_row_first_scaler": res[f"outsz, {lim}"]["output"],
               "meaning": "the first-scaler size the second scaler is told is always the records'; the squeeze design cannot be overridden. The only size the "
                          "set-up can change is the OUTPUT, and only for requests whose +0x20 is not 0 (the A7R V's +0x1c: the same code with the request "
                          "fields 4 higher). The A1 II's / FX2's view-flag conditions (+0x20 == 0 for byte +5) and the FX2 camera's saved view (+4/+5 = 1/1) "
                          "say the 4K movie request of this layout has +0x20 = 0"}
    print("verdict:", json.dumps(verdict))
    ok = all(v for _, v in checks)
    print("%d of %d checks pass" % (sum(v for _, v in checks), len(checks)))
    if "--save" in sys.argv:
        out = {"about": "A9 III 4.00, 0x5291a4 (resize set-up, SyncRCCalc.cpp; A1 II request layout, A7R V view and output-limit form, no override) run alone: "
                        "the first-scaler size and the output size the view hands on, against the size the mode's records give (build/emu_rcinput_a9m3.py). "
                        "Sizes only; nothing here reaches hardware.",
               "addresses": {"resize_setup": hex(SETUP), "caller": hex(CALLER), "object_r0": hex(OBJECT), "context": hex(CONTEXT),
                             "view": hex(CONTEXT + VIEW_OFF), "view_first_stage_block": hex(CONTEXT + VIEW_OFF + 0x14),
                             "view_first_scaler_size": hex(CONTEXT + VIEW_OFF + 0x3C),
                             "view_output_size": hex(CONTEXT + VIEW_OFF + 0x48), "view_drive_mode": hex(CONTEXT + VIEW_OFF + 0x4C),
                             "second_view": hex(CONTEXT + 0x1ECC) + " (r1 of the next call, 0x52abd0)",
                             "record_size_reader": hex(RECORD_SIZE), "log_print": hex(PRINT)},
               "verdict": verdict, "cases": res, "checks": [{"check": n, "pass": v} for n, v in checks]}
        (ROOT / "evidence/a9m3").mkdir(parents=True, exist_ok=True)
        (ROOT / "evidence/a9m3/rcinput_emu_a9m3.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf8", newline="\n")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
