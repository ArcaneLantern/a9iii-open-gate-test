# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
"""A9 III 4.00 port (2026-11-30): build/emu_rc_fit.py's resize calculation run on the A9 III's own code.

  C:\\Python313\\python.exe -B build\\emu_rc_fit_a9m3.py [--trace]     -> evidence/a9m3/rc_fit_a9m3_emu.json

build/emu_rc_fit_a7r5.py with this build's addresses. The A9 III's resize calculation:
  - entry 0xbd3b7e = the A7R V's 0xb07a26 and the A7 IV's 0xa2cabc (match_thumb, 96 bytes, one exact hit from each); its one caller is
    0x529d40 in CalcRC 0x529654 (the A1 II / FX2 generation's; the A7 IV's 0x445a38);
  - core 0xbd3626 (the entry's bl at 0xbd3bdc; A7R V 0xb074a0): the same flow with this generation's frame (0x21c bytes of locals, a 0x90-byte
    clear where the A7R V clears 0x80); it reads the input block at the A7R V's offsets (+0x4d index byte, +0x34.. +0x48, +0x8.. +0x20) and
    its working structure is 0x17df898 (A7R V 0x1660878, A7 IV 0x11e1510; diff_consts on the core; 0xdc bytes, pixel aspect at +0x48 as on
    the A7 IV); the target calculation is 0x13fdf0 (one call at 0xbd3818; the A7R V's core calls its 0x13e4c8 twice; match_seed 46 votes);
  - module settings 0x1b1b480.. (A7R V 0x192c07c.., A7 IV 0x1452488..: the same code sites build it; diff_consts on the core); the three
    settings assumed on the A7 IV / FX30 / A6700 / A7R V runs are put at the same offsets from it. THEY DO NOT MATTER HERE: this target
    calculation never reads the two u16 multipliers (+0x18 / +0x1a) and returns the same words with all three zero (checked below), where the
    A7 IV's and A7R V's code return an empty block without them (work/a9m3_port_ram/settings_reads.py). Every offset it reads is one the
    A7R V run reads;
  - message-buffer get 0x5bb39c (= A7R V 0x53c220, match_thumb exact), handed a scratch buffer.
THE INPUT BLOCK. CalcRC 0x529654 builds it at sp + 0x148 with the A7 IV's 20 words (read from the code): +0 mode word (0x52a3b4), +4 / +8 /
+0xc / +0x10 the four products of the stored drive-parameter record's +5, +7, +4, +6 (h den, v den, h num, v num, each times a request
byte +0x11e / +0x120 / +0x11d / +0x11f), +0x14 / +0x18 the front end, +0x1c / +0x20 the output, +0x24 .. +0x30 the two halves, +0x34 /
+0x38 the reference window, then four sizes and the +0x4c byte. The parameter block (sp + 0x98, 0xac bytes: the A7 IV's 0x9c and one byte
at +0xa8) takes its fields at the A7 IV's offsets (+0, +4, +6, +0x34, +0x45, +0x46, +0x48, +0x4c, +0x50, +0x5b, +0x5c, +0x74, +0x84,
+0x94 stored in the same order), so the A7 IV's 4K parameter bytes are used, padded to 0xac (byte +0xa8 = 0; a run with 1 there is
checked to give the same result).
THE MODE. The A9 III's FF 4K (drive modes 0x820 / 0x8c0) reads the sensor UNBINNED, like the A7 IV: reference window 6018 x 3372 (stock) or
6018 x 3996 (open gate), front end 4384 x 2466 (exactly 16:9), halves 2208 + 2176 (build/emu_rcinput_a9m3.py), and the stock stored
drive-parameter record has +4..+7 = 01 01 01 01 (the A7 IV's; evidence/a9m3/sensor/drvparam_stock_a9m3_400.json, the lead's
emu_drvparam.py a9m3_400 run). No A9 III camera block exists; the A7 IV's code (build/emu_rc_fit.py) is run on the same input for comparison.

What it answers: whether +6/+7 = 27/32 over +4/+5 = 1/1 (the A7 IV's ogsq_v3 bytes: 3996 x 27/32 = 3371.6 rows as counted, 16:9 of 5994)
makes the second scaler take every row of the 4384 x 2466 front end when the true picture is 3,996 rows squeezed into it by the first
scaler; and the same for the real-rows variant (front end 4384 x 2560).
"""
import json
import struct
import sys
from pathlib import Path

import capstone
from unicorn import Uc, UcError, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE, UC_HOOK_MEM_UNMAPPED, UC_HOOK_MEM_READ
from unicorn import arm_const as A

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "build"))
import locate_file  # noqa: E402
import emu_rc_fit as AIV  # noqa: E402

IMG = locate_file.locate("a9m3_400", "cpapp-b.bin").read_bytes()
BASE = 0x108000
MAP_LO, MAP_HI = 0x100000, 0x2800000
STACK_TOP, INP, PRM, OUTB, AUX, RET, SCRATCH = 0x2700000, 0x2710000, 0x2710100, 0x2710200, 0x2710400, 0x2720000, 0x2730000
ENTRY, CORE, TARGET, WORK = 0xBD3B7E, 0xBD3626, 0x13FDF0, 0x17DF898
CALCRC, CALCRC_CALL = 0x529654, 0x529D40
MSG_GET = 0x5BB39C
PARAM_LEN = 0xAC
SETTINGS_BASE = 0x1B1B480
OWN = ((0x108000, BASE + len(IMG)),)           # code the run may execute: the image's own
SHIFT = SETTINGS_BASE - 0x1452488
SETTINGS = {a + SHIFT: b for a, b in AIV.SETTINGS.items()}
WIDTH, STOCK_ROWS, OG_ROWS = 6018, 3372, 3996
FRONT, OUT4K, HALVES = (4384, 2466), (3840, 2160), (2208, 2176)
STOCK_PA = (1, 1, 1, 1)                         # stored record +4..+7 of 0x820 / 0x8c0 (build/emu_drvparam.py a9m3_400)
MD = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)


def ops(a, n):
    return [(i.mnemonic, i.op_str) for i in MD.disasm(IMG[a - BASE:a - BASE + n], a)]


def code_facts():
    """The addresses above, asserted on the A9 III's image."""
    assert ops(CALCRC_CALL, 4) == [("bl", "#0xbd3b7e")] and ops(0xBD3BDC, 4) == [("bl", "#0xbd3626")] and ops(0xBD3818, 4) == [("bl", "#0x13fdf0")]
    assert ops(0xBD363A, 12)[0] == ("movw", "r1, #0xf898") and ("movt", "r1, #0x17d") in ops(0xBD363A, 14), "the working structure"
    assert ops(0xBD38F8, 12)[0] == ("movw", "r1, #0xb480") and ops(0xBD3900, 4) == [("movt", "r1, #0x1b1")], "the module settings"
    assert ops(0x52996C, 8) == [("mov", "r1, r0"), ("add", "r0, sp, #0x98"), ("movs", "r2, #0xac")], "the parameter block copy (0xac bytes)"
    assert ops(0x5298A8, 8) == [("bl", "#0x52a3b4"), ("str", "r0, [sp, #0x148]")], "input block word 0"
    want = [("ldrb", "r2, [r1, #5]"), ("str", "r0, [sp, #0x14c]"), ("ldrb", "r0, [r1, #7]"), ("str", "r0, [sp, #0x150]"),
            ("ldrb", "r0, [r1, #4]"), ("str", "r0, [sp, #0x154]"), ("ldrb", "r0, [r1, #6]"), ("str", "r0, [sp, #0x158]")]
    got = [(m, o) for m, o in ops(0x5298B2, 0x30) if (m, o) in want]
    assert got == want, ("the four products of record +4..+7", got)
    assert ops(MSG_GET, 2)[0][0] == "push"
    return True


def run(ref, pa=STOCK_PA, width=WIDTH, trace=None, front=FRONT, out=OUT4K, halves=HALVES, byte_a8=0, reads=None):
    uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
    try:
        uc.ctl_set_cpu_model(A.UC_CPU_ARM_CORTEX_A15)
    except Exception:
        pass
    uc.mem_map(MAP_LO, MAP_HI - MAP_LO)
    uc.mem_write(BASE, IMG)
    uc.reg_write(A.UC_ARM_REG_C1_C0_2, uc.reg_read(A.UC_ARM_REG_C1_C0_2) | (0xF << 20))
    uc.reg_write(A.UC_ARM_REG_FPEXC, 0x40000000)
    for a, b in SETTINGS.items():
        uc.mem_write(a, b)
    w = list(AIV.INPUT_4K)
    w[5], w[6], w[7], w[8] = front[0], front[1], out[0], out[1]
    w[9], w[10], w[11], w[12] = halves[0], front[1], halves[1], front[1]
    w[13], w[14] = width, ref
    w[1], w[2], w[3], w[4] = pa[1], pa[3], pa[0], pa[2]
    uc.mem_write(INP, struct.pack("<20I", *w))
    prm = bytearray(AIV.PARAM_4K + bytes(PARAM_LEN - len(AIV.PARAM_4K)))
    prm[0xA8] = byte_a8
    uc.mem_write(PRM, bytes(prm))
    uc.mem_write(OUTB, b"\0" * 0x200)
    log = {"unmapped": [], "stubbed": {}, "reads": set()}
    state = {"last": ENTRY}

    def on_code(u, addr, size, _):
        if addr == RET:
            u.emu_stop()
            return
        if addr == MSG_GET:                              # message-buffer get: hand out a scratch buffer
            u.mem_write(u.reg_read(A.UC_ARM_REG_R1), struct.pack("<I", SCRATCH))
            log["stubbed"][hex(addr)] = log["stubbed"].get(hex(addr), 0) + 1
            u.reg_write(A.UC_ARM_REG_R0, 0)
            u.reg_write(A.UC_ARM_REG_PC, u.reg_read(A.UC_ARM_REG_LR))
            return
        if not any(lo <= addr < hi for lo, hi in OWN):   # a call that leaves the image: returns 0
            log["stubbed"][hex(addr)] = log["stubbed"].get(hex(addr), 0) + 1
            if trace is not None:
                trace.append((hex(state["last"]), hex(addr)))
            u.reg_write(A.UC_ARM_REG_R0, 0)
            u.reg_write(A.UC_ARM_REG_PC, u.reg_read(A.UC_ARM_REG_LR))
            return
        state["last"] = addr

    def on_unmapped(u, access, addr, size, value, _):
        log["unmapped"].append(hex(addr))
        return False

    uc.hook_add(UC_HOOK_CODE, on_code)
    uc.hook_add(UC_HOOK_MEM_UNMAPPED, on_unmapped)
    if reads:
        uc.hook_add(UC_HOOK_MEM_READ, lambda u, acc, addr, sz, val, _: log["reads"].add((addr - reads[0], sz)), begin=reads[0], end=reads[1])
    for r, v in zip((A.UC_ARM_REG_R0, A.UC_ARM_REG_R1, A.UC_ARM_REG_R2, A.UC_ARM_REG_R3), (INP, PRM, OUTB, AUX)):
        uc.reg_write(r, v)
    uc.reg_write(A.UC_ARM_REG_SP, STACK_TOP - 0x800)
    uc.reg_write(A.UC_ARM_REG_LR, RET | 1)
    err = None
    try:
        uc.emu_start(ENTRY | 1, RET, count=20_000_000)
    except UcError as e:
        err = f"{e} pc={uc.reg_read(A.UC_ARM_REG_PC):#x}"
    outb = bytes(uc.mem_read(OUTB, 0x40))
    ws = bytes(uc.mem_read(WORK, 0xDC))
    r = struct.unpack_from("<10H", outb)
    return {"words": list(r), "start": [round(r[2] + r[6] / 4096, 4), round(r[3] + r[7] / 4096, 4)],
            "size": [round(r[4] + r[8] / 4096, 4), round(r[5] + r[9] / 4096, 4)],
            "pixel_aspect_q12": struct.unpack_from("<i", ws, 0x48)[0], "input_words": w, "error": err, "unmapped": log["unmapped"][:4],
            "calls_out_stubbed": log["stubbed"], "settings_reads": sorted(log["reads"])}


def aiv_like(ref, pa, front=FRONT, out=OUT4K, halves=HALVES, width=WIDTH):
    """The A7 IV's own code (build/emu_rc_fit.py) on the same input block (the A9 III's front end, output, halves and window)."""
    w = list(AIV.INPUT_4K)
    w[5], w[6], w[7], w[8] = front[0], front[1], out[0], out[1]
    w[9], w[10], w[11], w[12] = halves[0], front[1], halves[1], front[1]
    w[13] = width
    return AIV.run(ref, pa, input_words=w)


REAL = (4384, 2560)
# (name, reference rows, record bytes +4..+7, expected, front end)
CASES = (("stock 6018x3372, record bytes 1/1 1/1 (stock)", STOCK_ROWS, STOCK_PA, "whole", FRONT),
         ("open gate 6018x3996, stock bytes 1/1 1/1", OG_ROWS, STOCK_PA, "cut", FRONT),
         ("open gate 6018x3996, 1/1 27/32 (the A7 IV's ogsq_v3 bytes; the design value)", OG_ROWS, (1, 1, 27, 32), "whole", FRONT),
         ("open gate 6018x3996, 1/1 54/64 (= 27/32)", OG_ROWS, (1, 1, 54, 64), "whole", FRONT),
         ("open gate 6018x3996, 2/1 27/16 (for reference: the A7R V's bytes, the same quotient 27/32)", OG_ROWS, (2, 1, 27, 16), "whole", FRONT),
         ("open gate 6018x3996, 1/1 211/250 (= 0.844, for reference)", OG_ROWS, (1, 1, 211, 250), "info", FRONT),
         ("real rows: front end 4384x2560, output 3840x2560, stock bytes", OG_ROWS, STOCK_PA, "info", REAL),
         ("real rows: front end 4384x2560, output 3840x2560, 1/1 27/32", OG_ROWS, (1, 1, 27, 32), "info", REAL))


def main():
    code_facts()
    trace = [] if "--trace" in sys.argv else None
    res = {"about": __doc__, "assumed_settings": {hex(a): b.hex() for a, b in SETTINGS.items()}, "cases": {}}
    ok = True
    for name, ref, pa, want, front in CASES:
        out = (3840, 2560) if front == REAL else OUT4K
        halves = (2208, 2176)
        e = run(ref, pa, WIDTH, trace, front, out, halves, reads=(SETTINGS_BASE - 0x80, SETTINGS_BASE + 0x200))
        a = aiv_like(ref, pa, front, out, halves)
        entry = {"record_bytes_4_7": list(pa), "reference_window": [WIDTH, ref], "front_end": list(front), "output": list(out), "a9m3": e,
                 "a7iv_code_on_the_same_input": {k: a[k] for k in ("words", "start", "size", "pixel_aspect_q12", "error")}, "expected": want}
        rows = front[1]
        whole = e["error"] is None and e["size"][1] > rows - 0.01 and e["start"][1] < 0.01
        entry["takes_every_row"] = whole
        entry["columns_left_out_each_side"] = e["start"][0]
        entry["rows_left_out_top"] = e["start"][1]
        entry["equal_to_the_a7iv_code"] = e["words"] == a["words"]
        good = e["error"] is None and (want == "info" or (want == "whole") == whole)
        entry["as_expected"] = good
        ok &= good
        res["cases"][name] = entry
        print(f"{name:84} takes {e['size']} from {e['start']} (pixel aspect {e['pixel_aspect_q12']}) {'every row' if whole else 'ROWS CUT'}"
              f" {'' if good else 'NOT AS EXPECTED'} {e['error'] or ''} | A7 IV code {a['size']} from {a['start']} ({'same words' if entry['equal_to_the_a7iv_code'] else 'DIFFERENT'})")
    # byte +0xa8 of the parameter block (new on this generation): the result does not depend on it
    e0 = run(OG_ROWS, (1, 1, 27, 32))
    e1 = run(OG_ROWS, (1, 1, 27, 32), byte_a8=1)
    res["parameter_byte_0xa8_irrelevant"] = e0["words"] == e1["words"]
    ok &= res["parameter_byte_0xa8_irrelevant"]
    reads = sorted({o for c in res["cases"].values() for o, _ in c["a9m3"]["settings_reads"]})
    res["settings_offsets_read"] = [hex(o - 0x80) for o in reads]
    res["settings_assumed_offsets"] = [hex(a - SETTINGS_BASE) for a in SETTINGS]
    # Unlike the A7 IV's and A7R V's target calculation, this one does not read the two u16 multipliers (+0x18, +0x1a; the A7R V's
    # 0x13f6ea / 0x13f704): the result is the same with the three assumed settings zero (work/a9m3_port_ram/settings_reads.py also shows
    # that the A7 IV's and A7R V's code return an empty block without them).
    kept = dict(SETTINGS)
    SETTINGS.clear()
    try:
        bare = {name: run(ref, pa, WIDTH, None, front, (3840, 2560) if front == REAL else OUT4K, (2208, 2176))["words"] for name, ref, pa, _, front in CASES}
    finally:
        SETTINGS.update(kept)
    res["result_without_the_assumed_settings_is_the_same"] = all(bare[k] == res["cases"][k]["a9m3"]["words"] for k in bare)
    res["multipliers_0x18_0x1a_read"] = any(o - 0x80 in (0x18, 0x1A) for o in reads)
    ok &= res["result_without_the_assumed_settings_is_the_same"] and not res["multipliers_0x18_0x1a_read"]
    if trace is not None:
        print("calls out of the image (from, to):", sorted(set(trace)))
    c = res["cases"]
    pick = lambda k: {"takes_every_row": c[k]["takes_every_row"], "size": c[k]["a9m3"]["size"], "start": c[k]["a9m3"]["start"],
                      "pixel_aspect_q12": c[k]["a9m3"]["pixel_aspect_q12"], "equal_to_the_a7iv_code": c[k]["equal_to_the_a7iv_code"]}
    res["stock_reference"] = pick("stock 6018x3372, record bytes 1/1 1/1 (stock)")
    res["open_gate_stock_bytes"] = pick("open gate 6018x3996, stock bytes 1/1 1/1")
    res["design_value_27_32"] = pick("open gate 6018x3996, 1/1 27/32 (the A7 IV's ogsq_v3 bytes; the design value)")
    res["real_rows"] = {"stock bytes": pick("real rows: front end 4384x2560, output 3840x2560, stock bytes"),
                        "27/32": pick("real rows: front end 4384x2560, output 3840x2560, 1/1 27/32")}
    # what the lead's sensor designs write at stored record +4..+7 (when their files exist): stock 01 01 01 01, design 01 01 1b 20 (27/32 over 1/1)
    stored = {}
    for n in ("ogsq_a9m3_v1", "ogh2560_a9m3_v1"):
        p = ROOT / f"modding/designs/{n}.json"
        if p.exists():
            d = json.loads(p.read_text(encoding="utf8"))
            for m in ("0x820", "0x8c0"):
                for var in ("ntsc", "pal"):
                    rec = d["stored_records"][m][var]
                    stored[f"{n} {m} {var}"] = [bytes.fromhex(rec["stock"])[4:8].hex(), bytes.fromhex(rec["design"])[4:8].hex()]
    res["designs_stored_record_bytes_4_7"] = stored
    ok &= all(v == ["01010101", "01011b20"] for v in stored.values())
    print("designs' stored record +4..+7 (stock -> design):", stored or "no design files")
    res["all_as_expected"] = ok
    out = ROOT / "evidence/a9m3/rc_fit_a9m3_emu.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1, default=list) + "\n", encoding="utf8", newline="\n")
    print("stock:", res["stock_reference"])
    print("open gate, stock bytes:", res["open_gate_stock_bytes"])
    print("open gate, 27/32:", res["design_value_27_32"])
    print("real rows:", res["real_rows"])
    print("parameter byte +0xa8 irrelevant:", res["parameter_byte_0xa8_irrelevant"], "| settings offsets read:", res["settings_offsets_read"],
          "| same result without the assumed settings:", res["result_without_the_assumed_settings_is_the_same"])
    print("all as expected:", ok)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
