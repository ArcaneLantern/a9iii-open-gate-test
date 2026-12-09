# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
r"""A9 III 4.00 (a9m3_400, ILCE-9M3) rear screen at 3:2 in the open-gate movie state with the focus frames: design lcdfill_a9m3_v1
(the step to ship), and lcdfill_a9m3_v2 (optional, not shipped: v1 plus the viewfinder). Notes: modding/A9M3_PORT_SCREEN.md.

  C:\Python313\python.exe -B build\build_lcd_a9m3.py     writes modding/designs/lcdfill_a9m3_v1.json, lcdfill_a9m3_v2.json, their
                                                         _pokes_ram.txt, and evidence/a9m3/screen/lcd_regions_a9m3.json

Whose display code this is. The A9 III's picture pipeline and encoder tables are the A7 IV's, but its display code is NOT: in its
coprocessor image (cpapp-b.bin 4.00, loaded at 0x108000; every fact asserted below against the A9 III, A7C II, A7 IV and A1 II images):
  VDF block (fit function .. panel-code tables)  the A7C II 2.01's 0x1f8ef8..0x1f9a90, moved as one block by +0x272c (the A7CR's form):
                                                 equal but for 45 BL / 1 BLX targets, 8 MOVW/MOVT pairs (log strings) and 34 accessor
                                                 slot loads; the fit function + tables (0x94 bytes) byte for byte (also the A7 IV's), the
                                                 picture-ratio function the A7S III form (A7C II / A6700 / A1 II), byte for byte; the layout
                                                 has the forced-letterbox test and the De-Squeeze switch (A7C II / A7CR / A6700 order)
  frame tables (AF window, remote send, track.)  the A7 IV's / A7C II's / A1 II's byte for byte at 0x115d40c / 0x115d484 / 0x115d4fc, the
                                                 three equal and nowhere else; their only references are the three checks' table loads
  frame checks                                   the A1 II 4.00's code at the A1 II's addresses: AF window 0x128530 (the A1 II form, not the
                                                 A7 IV's 0x128438 form), remote send 0x128d50, tracking 0x1296f8 (both the A7 IV form; the
                                                 A1 II's 0x1297d8). The AF-window and tracking rectangle getters read the live-view record's
                                                 +0xb8 field set (as the A7C II / A7CR), the remote-send getter +0
  column map                                     0xd68140 = 2, 1, 0, 3, 0, 3, 0, 4

lcdfill_a9m3_v1 = the A7 IV's lcdfill_v2 (works on that camera: F791, F969), as lcdfill_c2_v2 / lcdfill_a7cr_v1 / lcdfill_a1m2_v1 /
lcdfill_a7r5_v1 carry it: the fit word of a 16:9 picture on a panel of code 1 (3:2) 0x1fb678 from 3 (letterbox) to 0 (fill), and the
three frame widgets' expected rectangle for a 16:9 picture on the rear panel (row 1, column 3) from (0, 38, 640, 404) to (0, 0, 640,
480). 7 words, 11 guards, the same old and new words and guard bytes in the same order. Kind ram_words (levels 16/17 form).

lcdfill_a9m3_v2 = v1 plus the viewfinder (a 4:3 panel, panel code 0, fit 3 kept), as the A6700's lcdfill_a6700_v3 (the same A7S III-form
ratio function): the 16:9 constants 9/16 -> 2/3 (0x1fb880 `moveq.w lr, #9` -> `#2`, 0x1fb884 `it eq; moveq r0, #16` -> `#3`, the words
lcdratio32_s3_v1 writes on a working A7S III) and row 2 (the second output) of the three tables from (0, 60, 640, 360) to (0, 26, 640,
428). 15 words, 20 guards. Optional, for after v1 is confirmed on a camera.

The panel shape is NOT in the firmware: a type byte in RAM beyond the image (rear: 0x1be9a94 = [0x1be9a78 + 0x1c], read by 0x70a1d2, 4 or
more counts as 1; viewfinder: 0x1be9bc4 = [0x1be9ba8 + 0x1c], read by 0x70a1e4, 2 or more counts as 2). Panel code = 0x724b64 ->
0x1fc0f4: type -> index table 0x1fc198 = 255, 1, 0, 2, index -> code table 0xdc7b8c = 0, 2, 1: type 3 = 3:2 (code 1), 2 = 4:3 (code 0),
1 = 16:9 (code 2). The writer is traced on this body: 0x1e25e4 reads the panel adjustment data from the body's backup memory into
staging buffers (0x14ddcd0, 0x14ddf90: zero in the file) and copies 0x130 / 0x180 bytes to the two structures (0x1e2734, 0x1e27fe). So
the byte is factory data of the body. Expected rear 3 (Sony: 3.2-type 2,095,104 dots = 1024 x 682 x 3, 3:2) and viewfinder 2 (9,437,184
dots = 2048 x 1536 x 3, 4:3), as Sony's published figures are known here; not read on a camera.

Every stock byte is asserted against the a9m3_400 file. Read-only apart from the files named above. Nothing here talks to a camera.
"""
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

import capstone

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "build"))
import locate_file  # noqa: E402
import find_movw  # noqa: E402
import match_thumb  # noqa: E402

BUILD, SRC_BUILD = "a9m3_400", "a7c2_201"
B = 0x108000
CP = locate_file.locate(BUILD, "cpapp-b.bin").read_bytes()
C2 = locate_file.locate(SRC_BUILD, "cpapp-b.bin").read_bytes()
A4 = locate_file.locate("a7iv_602", "cpapp-b.bin").read_bytes()
M2 = locate_file.locate("a1m2_400", "cpapp-b.bin").read_bytes()
SHA = "5da0e9124aa927f2b2fc7b47fb362522cd617fd647a4ccd45e34a5784ac675fe"
SHA_C2 = "f5a477588698ef965748903b8959a39ce4f59ffd4aee4d4234ef1670f56a1428"
SRC = json.loads((ROOT / "modding/designs/lcdfill_c2_v2.json").read_text(encoding="utf8"))
IMAGE_END = B + len(CP)
CODE_END = IMAGE_END                                              # MOVW/MOVT scans run over the whole image
# A7C II 2.01 (lcdfill_c2_v2, A7C2_PORT_LCDCYCLE.md, build_lcd_a7cr.py)
FIT_C2, FIT_LEN = 0x1F8EF8, 0x94
VDF_C2 = (0x1F8EF8, 0x1F9A90)
RATIO_C2, LAYOUT_C2, PANEL_FN_C2 = 0x1F9120, 0x1F9224, 0x1F99C8
TABLES_C2 = (0xEC4310, 0xEC4388, 0xEC4400)
TABLE_LEN = 0x78
# the three checks: (name, A9 III check, A1 II counterpart, A7 IV counterpart or None)
CHECKS = (("cpActAfWindow (focus area frames), check 0x128530", 0x128530, 0x128530, None),
          ("cpActAfWindowRemoteSend (the same frames for a remote viewer), check 0x128d50", 0x128D50, 0x128D50, 0x128D60),
          ("cpActTrackingFrame (tracking and face frames), check 0x1296f8", 0x1296F8, 0x1297D8, 0x1297E8))
COLUMN_MAP = 0xD68140
RECT_169 = {0: (0, 60, 640, 360), 1: (0, 38, 640, 404), 2: (0, 60, 640, 360)}
RECT_FILL, RECT_32_ON_43 = (0, 0, 640, 480), (0, 26, 640, 428)
MD = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
rect = lambda r: struct.pack("<4H", *r)
cp = lambda a, n: CP[a - B:a - B + n]
c2 = lambda a, n: C2[a - B:a - B + n]
a4 = lambda a, n: A4[a - B:a - B + n]
m2 = lambda a, n: M2[a - B:a - B + n]
entry = lambda t, row: t + 8 * (5 * row + 3)                      # column 3 = a 16:9 picture
dis = lambda img, a, n: [(i.address, i.mnemonic, i.op_str, i.size) for i in MD.disasm(img[a - B:a - B + n], a)]
ins = lambda img, a, n: ["%s %s" % (m, o) for _, m, o, _ in dis(img, a, n)]
REGIONS = ROOT / "evidence/a9m3/screen/lcd_regions_a9m3.json"


def bl_target(o):
    return int(o.lstrip("#"), 16)


def block_diff(X, ax, Y, ay, n):
    """The bytes that differ between two stretches, each placed in its instruction (both disassembled the same way): the kinds of
    instruction they lie in, the call-target shifts, and for ldr.w the accessor-slot shifts (same registers, only the offset changed)"""
    x, y = dis(X, ax, n), dis(Y, ay, n)
    assert [(i[0] - ax, i[3]) for i in x] == [(i[0] - ay, i[3]) for i in y], "instruction boundaries differ"
    at = {}
    for k, (p, _, _, s) in enumerate(x):
        for j in range(s):
            at[p - ax + j] = k
    kinds, calls, slots, seen = {}, {}, {}, set()
    for off in (j for j in range(n) if X[ax - B + j] != Y[ay - B + j]):
        assert off in at, "a differing byte outside the disassembled instructions at %#x" % (ay + off)
        k = at[off]
        if k in seen:
            continue
        seen.add(k)
        (p, m1, o1, s), (q, m2_, o2, _) = x[k], y[k]
        assert m1 == m2_, (hex(q), m1, m2_)
        kinds[m1] = kinds.get(m1, 0) + 1
        if m1 in ("bl", "blx", "b.w"):
            d = hex(bl_target(o2) - bl_target(o1))
            calls[d] = calls.get(d, 0) + 1
        elif m1 == "ldr.w":
            r1, r2 = re.fullmatch(r"(\w+), \[(\w+), #(0x[0-9a-f]+)\]", o1), re.fullmatch(r"(\w+), \[(\w+), #(0x[0-9a-f]+)\]", o2)
            assert r1 and r2 and r1.group(1, 2) == r2.group(1, 2), (hex(q), o1, o2)
            d = int(r2.group(3), 16) - int(r1.group(3), 16)
            assert abs(d) <= 0x20 and d % 4 == 0, (hex(q), o1, o2)
            slots["%+#x" % d] = slots.get("%+#x" % d, 0) + 1
        else:
            assert m1 in ("movw", "movt"), (hex(q), m1, o1, o2)
    return {"bytes": n, "instructions": len(x), "differing": kinds, "call_target_shifts": dict(sorted(calls.items(), key=lambda t: -t[1])),
            "accessor_slot_shifts": dict(sorted(slots.items()))}


def check():
    """Every fact of the 4.00 image the designs rest on. Returns notes for the design records, and the addresses."""
    assert hashlib.sha256(CP).hexdigest() == SHA, "not the a9m3_400 cpapp-b.bin this builder was written against"
    assert hashlib.sha256(C2).hexdigest() == SHA_C2, "not the a7c2_201 cpapp-b.bin lcdfill_c2_v2 was made from"
    facts = {}
    # ---- the VDF code: the fit function by match_thumb from the A7C II, then byte for byte; the whole block against the A7C II's
    used, hits = match_thumb.match(C2, CP, FIT_C2, 0x50)
    assert used == 0x50 and len(hits) == 1, (used, hits)
    fit = hits[0]
    move = fit - FIT_C2
    assert (fit, move) == (0x1FB624, 0x272C), (hex(fit), hex(move))
    assert cp(fit, FIT_LEN) == c2(FIT_C2, FIT_LEN) == a4(0x1E4B78, FIT_LEN) == m2(0x1FAC50, FIT_LEN) and CP.count(cp(fit, 0x50)) == 1
    d = block_diff(C2, VDF_C2[0], CP, VDF_C2[0] + move, VDF_C2[1] - VDF_C2[0])
    assert d["differing"] == {"movw": 8, "movt": 8, "bl": 45, "blx": 1, "ldr.w": 34}, d["differing"]
    facts["vdf_block_vs_a7c2"] = dict(d, a7c2=[hex(VDF_C2[0]), hex(VDF_C2[1])], a9m3=[hex(VDF_C2[0] + move), hex(VDF_C2[1] + move)], move=hex(move))
    assert cp(VDF_C2[1] + move, 16) == c2(VDF_C2[1], 16), "the bytes after the block are not the A7C II's either"
    ratio, layout, panel_fn = RATIO_C2 + move, LAYOUT_C2 + move, PANEL_FN_C2 + move
    used, hits = match_thumb.match(C2, CP, RATIO_C2, 0x100)
    assert (used, hits) == (0x100, [ratio]) and cp(ratio, 0x104) == c2(RATIO_C2, 0x104) == m2(0x1FAF70, 0x104)
    assert ratio + 0x104 == layout and cp(layout, 4) == bytes.fromhex("f0b503af")                   # push {r4-r7, lr}; add r7, sp, #0xc
    assert match_thumb.match(A4, CP, 0x1E4DA0, 0x40)[1] == [], "the A7 IV's own form of the ratio function was not expected here"
    fit_43, fit_32 = fit + 0x50, fit + 0x54
    assert struct.unpack("<6I", cp(fit_43, 24)) == (3, 3, 0, 0, 0, 2) and struct.unpack("<4I", cp(fit + 0x68, 16)) == (3, 0, 2, 0)
    assert cp(fit + 0x28, 10) == bytes.fromhex("062a" "ecd2" "08a0" "50f82200")                      # cmp r2, #6; bhs; adr r0, table; ldr.w r0, [r0, r2, lsl #2]
    assert ((fit + 0x2C + 4) & ~3) + 0x20 == fit_43, "the function does not read the 16:9 table where the word is"
    # the ratio function (the A7S III form): 16:9 constants, the 100/235 flag case before them, the 2.35:1 case after, once
    const = (ratio + 0x34, ratio + 0x38)
    assert cp(const[0], 4) == bytes.fromhex("4ff0090e") and cp(const[1], 4) == bytes.fromhex("08bf1020") and CP.count(cp(const[0] - 8, 16)) == 1
    assert ins(CP, const[0] - 0x10, 0x10)[0] == "ldr r0, [r7, #0xc]" and cp(const[0] - 0x10 + 2, 4) == bytes.fromhex("4ff0640e")  # flag test; lr = 100 (100/235)
    assert cp(ratio + 0x46, 8) == bytes.fromhex("4ff0870e4ff48070") and CP.count(cp(ratio + 0x46, 8)) == 1   # mov.w lr, #0x87; mov.w r0, #0x100
    assert cp(ratio + 0x1C, 6) == bytes.fromhex("4ff0020e0320"), "the function's own 3:2 case (lr 2, r0 3) is not where expected"
    assert ins(CP, ratio + 0x8C, 0x16)[:2] == ["uxth r2, r1", "cmp.w lr, #2"], "the letterbox branch (fit 3) is not the A7S III form's"
    facts["ratio_constants_169"] = [hex(const[0]), hex(const[1])]
    # ---- the layout: what it calls, and where (the A7C II's 0x1f9224 + 0x272c, the same offsets as the A7CR's 0x1f9244)
    lay = {a: (m, o) for a, m, o, _ in dis(CP, layout, 0x2F0)}
    calls = {a: bl_target(o) for a, (m, o) in lay.items() if m == "bl"}
    panel_wrap = calls[layout + 0x17A]
    assert calls[layout + 0x29E] == fit and calls[layout + 0x2E2] == ratio and list(calls.values()).count(fit) == 1 and list(calls.values()).count(ratio) == 1
    force_test, dsq_on, dsq_calc = calls[layout + 0x2AC], calls[layout + 0x2B6], calls[layout + 0x2D2]
    assert (panel_wrap, force_test, dsq_on, dsq_calc) == (0x724B64, 0x72549A, 0x73A7EE, 0x7255AE), [hex(x) for x in (panel_wrap, force_test, dsq_on, dsq_calc)]
    assert list(calls.values()).count(force_test) == 2 and calls[layout + 0x120] == force_test       # once more in the output-4 branch at the top
    facts["layout"] = {"function": hex(layout), "panel_code_call": hex(layout + 0x17A), "fit_call": hex(layout + 0x29E), "forced_letterbox_test_call": hex(layout + 0x2AC),
                       "desqueeze_switch_call": hex(layout + 0x2B6), "desqueeze_calculator_call": hex(layout + 0x2D2), "ratio_call": hex(layout + 0x2E2),
                       "panel_wrap": hex(panel_wrap), "forced_letterbox_test": hex(force_test), "desqueeze_switch": hex(dsq_on), "desqueeze_calculator": hex(dsq_calc),
                       "note": "the A7C II's layout order (panel code, picture code, fit, forced-letterbox test, De-Squeeze switch, then the calculator or the ratio); "
                               "the forced-letterbox test is called once more in the branch for output 4 at the top (%#x)" % (layout + 0x120)}
    # the forced-letterbox test: the picture record's +0x38 / +0x3e / +0x40 -> 1 only for 1920 x 816 and 3840 x 1632 (the A7CR's 0x6e32e8)
    fi = ins(CP, force_test, 0x64)
    tail = [k for k, s in enumerate(fi) if s.startswith("bl ")]
    ft = bl_target(fi[tail[-1]].split()[-1])
    assert ft == 0x73A78A and cp(ft, 0x32) == locate_file.locate("a7cr_201", "cpapp-b.bin").read_bytes()[0x6E32E8 - B:0x6E32E8 - B + 0x32]
    fti = ins(CP, ft, 0x32)
    assert fti[:4] == ["ldrh.w r1, [r0, #0x40]", "ldrh r2, [r0, #0x38]", "cmp r2, r1", "bne #%#x" % (ft + 0xE)] and "cmp.w r1, #0x330" in fti and \
        "cmp.w r2, #0x780" in fti and "cmp.w r1, #0x660" in fti and "cmp.w r2, #0xf00" in fti, fti
    assert "movs r0, #3" in fi and "str r0, [r5]" in fi                                             # it writes fit = 3 when the test says so
    facts["forced_letterbox_size_test"] = hex(ft)
    # ---- the panel code: wrapper (outputs 1, 2, 4, 0x20) -> function; getters; type -> index and index -> code tables
    wr = {a: (m, o) for a, m, o, _ in dis(CP, panel_wrap, 0x2C)}
    assert wr[panel_wrap + 0xC] == ("movs", "r3, #0xb") and wr[panel_wrap + 0xE] == ("movt", "r3, #0x8000") and wr[panel_wrap + 0x16] == ("b.w", "#%#x" % panel_fn)
    used, hits = match_thumb.match(C2, CP, PANEL_FN_C2, 0x98)
    assert hits == [panel_fn] == [0x1FC0F4], hits
    pf = {a: (m, o) for a, m, o, _ in dis(CP, panel_fn, 0x98)}
    get_evf, get_rear = bl_target(pf[panel_fn + 0x16][1]), bl_target(pf[panel_fn + 0x32][1])
    assert (get_rear, get_evf) == (0x70A1D2, 0x70A1E4) and pf[panel_fn + 0x36] == ("adr", "r1, #0x6c") and pf[panel_fn + 0x3C][0] == "movw" and pf[panel_fn + 0x40][0] == "movt"
    type_table = ((panel_fn + 0x36 + 4) & ~3) + 0x6C
    code_table = int(pf[panel_fn + 0x3C][1].split("#")[1], 16) | int(pf[panel_fn + 0x40][1].split("#")[1], 16) << 16
    t1, t2 = struct.unpack("<4I", cp(type_table, 16)), struct.unpack("<3I", cp(code_table, 12))
    assert (type_table, code_table) == (0x1FC198, 0xDC7B8C) and t1 == (255, 1, 0, 2) == struct.unpack("<4I", c2(type_table - move, 16)) and t2 == (0, 2, 1) == struct.unpack("<3I", c2(0xD257B0, 12))
    assert [t2[t1[k]] for k in (1, 2, 3)] == [2, 0, 1]
    assert match_thumb.match(C2, CP, 0x6B2A0C, 18)[1] == [get_rear] and match_thumb.match(C2, CP, 0x6B2A1E, 18)[1] == [get_evf]
    assert match_thumb.match(M2, CP, 0x705948, 18)[1] == [get_rear] and match_thumb.match(M2, CP, 0x70595A, 18)[1] == [get_evf]
    panel_type = {}
    for at, lim, ret, name in ((get_rear, 4, 1, "rear"), (get_evf, 2, 2, "viewfinder")):
        got = ins(CP, at, 18)
        base = int(got[0].split("#")[1], 16) | int(got[1].split("#")[1], 16) << 16
        assert got == ["movw r0, #%#x" % (base & 0xFFFF), "movt r0, #%#x" % (base >> 16), "ldrb r0, [r0, #0x1c]", "cmp r0, #%d" % lim,
                       "it hs", "movhs r0, #%d" % ret, "bx lr"], (name, got)
        refs = [c for _, c, _ in find_movw.pairs(CP, base, base + 1, code_end=CODE_END)]
        stores = sum(1 for c in refs for _, m, o, _ in dis(CP, c, 32) if m.startswith("strb") and o.endswith("#0x1c]"))
        panel_type[name] = {"byte": hex(base + 0x1C), "structure": hex(base), "getter": hex(at), "counts": "%d or more counts as %d" % (lim, ret),
                            "movw_movt_references": len(refs), "direct_byte_stores_after_a_reference": stores,
                            "beyond_the_image": base + 0x1C >= IMAGE_END, "literal_in_the_image": CP.count(struct.pack("<I", base + 0x1C))}
        assert base + 0x1C >= IMAGE_END and stores == 0 and panel_type[name]["literal_in_the_image"] == 0
    assert [panel_type[k]["byte"] for k in ("rear", "viewfinder")] == ["0x1be9a94", "0x1be9bc4"]
    assert [panel_type[k]["movw_movt_references"] for k in ("rear", "viewfinder")] == [78, 102]
    # the writer: 0x1e25e4 reads the body's backup memory into staging buffers and copies them to the two structures
    writer = {}
    for at, dst, src, n, name in ((0x1E2720, 0x1BE9A78, 0x14DDCD0, 0x130, "rear"), (0x1E27EA, 0x1BE9BA8, 0x14DDF90, 0x180, "viewfinder")):
        w = ins(CP, at, 0x18)
        assert w[:6] == ["movw r0, #%#x" % (dst & 0xFFFF), "movw r1, #%#x" % (src & 0xFFFF), "mov.w r2, #%#x" % n, "movt r0, #%#x" % (dst >> 16),
                         "movt r1, #%#x" % (src >> 16), "blx #0x6750c0"], (name, w)
        assert not any(cp(src, n)), "the staging buffer is not zero in the file"
        writer[name] = {"copy_at": hex(at + 0x14), "to": hex(dst), "from_staging": hex(src), "bytes": hex(n), "staging_in_the_file": "all zero",
                        "type_byte_in_staging": hex(src + 0x1C)}
    assert ins(CP, 0x1E2600, 0x16)[5] == "bl #0xc83b10" and ins(CP, 0x1E2718, 4) == ["bl #0x5b2024"] and ins(CP, 0x1E27E2, 4) == ["bl #0x5b2024"]
    writer["function"] = "0x1e25e4 (backup reads through 0xc83b10, parsed by 0x5b2024 with a descriptor table chosen by the panel-type-detect byte)"
    writer["backup_items"] = "rear: item 0x5f0007, viewfinder: item 0x600000 (decompiled text of 0x1e25e4)"
    facts["panel"] = {"wrapper": hex(panel_wrap), "function": hex(panel_fn), "type_to_index": hex(type_table), "index_to_code": hex(code_table),
                      "code_by_type": {"1": 2, "2": 0, "3": 1}, "type_bytes": panel_type, "writer": writer,
                      "a7r5_type_bytes": {"rear": "0x19e5ba8", "viewfinder": "0x19e5cd8"}, "a7c2_type_bytes": {"rear": "0x1b329c8", "viewfinder": "0x1b32af8"}}
    # ---- the frame tables: the A7C II's / A7 IV's / A1 II's bytes, the three equal and the block once; each found through its check's load
    tables, table_loads = [], []
    for (name, chk, chk_m2, chk_a4), t2_ in zip(CHECKS, TABLES_C2):
        inside = [(v, c) for v, c, _ in find_movw.pairs(CP, 0x1100000, 0x1200000, code_end=chk + 0x200) if chk <= c < chk + 0x200 and cp(v, TABLE_LEN) == c2(t2_, TABLE_LEN)]
        assert len(inside) == 1, (name, inside)
        t, ld = inside[0]
        assert cp(t, TABLE_LEN) == c2(t2_, TABLE_LEN) == a4(0xD7B560, TABLE_LEN) == m2(0xF823C4, TABLE_LEN)
        assert [c for v, c, _ in find_movw.pairs(CP, t, t + TABLE_LEN, code_end=CODE_END)] == [ld], hex(t)
        tables.append(t)
        table_loads.append(ld)
    assert tables == [0x115D40C, 0x115D484, 0x115D4FC] and table_loads == [0x128644, 0x128E18, 0x12985A], ([hex(t) for t in tables], [hex(x) for x in table_loads])
    assert CP.count(cp(tables[0], 3 * TABLE_LEN)) == 1 and all(CP.count(cp(t, TABLE_LEN)) == 3 for t in tables) and CP.count(rect(RECT_169[1])) == 3
    assert sorted(c for v, c, _ in find_movw.pairs(CP, tables[0], tables[2] + TABLE_LEN, code_end=CODE_END)) == table_loads
    crossing = {}
    for t in tables:
        for row, r in RECT_169.items():
            assert cp(entry(t, row), 8) == rect(r)
        assert cp(entry(t, 1) - 8, 8) == rect((107, 0, 426, 480)) and cp(entry(t, 1) + 8, 8) == rect((0, 50, 640, 380))
        assert cp(entry(t, 2) - 8, 8) == rect((106, 26, 428, 428)) and cp(entry(t, 2) + 8, 8) == rect((0, 71, 640, 338)) and cp(t + 0x50, 8) == rect(RECT_32_ON_43)
        for row in (1, 2):
            e = entry(t, row)
            if (e & ~63) != ((e + 7) & ~63):
                crossing["row %d entry %#x" % (row, e)] = [hex(e & ~63), hex((e + 7) & ~63)]
    assert crossing == {"row 1 entry 0x115d53c": ["0x115d500", "0x115d540"]}, crossing
    facts["frame_tables"] = [hex(t) for t in tables]
    facts["table_loads"] = [hex(x) for x in table_loads]
    facts["entries_across_64_byte_lines"] = dict(crossing, note="the tracking table's row 1 entry: its x, y word ends line 0x115d500 and its w, h word starts "
                                                 "line 0x115d540 (each site word lies in one line; this matters for a later C-key routine that reads and writes "
                                                 "per line, as the A1 II's lcdcycle_a1m2_v1 handles its split entry)")
    # ---- the checks: the A1 II's code at the A1 II's addresses (AF window the A1 II form; remote send and tracking the A7 IV form)
    for name, chk, chk_m2, chk_a4 in CHECKS:
        assert match_thumb.match(M2, CP, chk_m2, 480) == (480, [chk]), name
        if chk_a4:
            assert match_thumb.match(A4, CP, chk_a4, 480) == (480, [chk]), name
    assert match_thumb.match(A4, CP, 0x128438, 480)[1] == [], "the AF-window check was expected to be the A1 II's form, not the A7 IV's"
    d = block_diff(M2, 0x128530, CP, 0x128530, 0x128D50 - 0x128530)
    assert set(d["differing"]) <= {"bl", "b.w", "movw", "movt"}, d
    facts["af_window_check_stretch_vs_a1m2"] = d
    assert struct.unpack("<8I", cp(COLUMN_MAP, 32)) == (2, 1, 0, 3, 0, 3, 0, 4) == struct.unpack("<8I", m2(0xD65140, 32))
    assert sorted(c for v, c, _ in find_movw.pairs(CP, COLUMN_MAP, COLUMN_MAP + 4, code_end=CODE_END)) == [0x128634, 0x128E08, 0x12984A]
    # the AF check: output kind, rectangle getter (+0xb8 fields), panel query (+0x1cc), grid 640 x 480, tolerance 5, model aspect +0x1e58
    af = ins(CP, 0x128530, 0x1E0)
    assert af[8] == "bl #0x6a71c8" and "bl #0x698396" in af and af.count("bl #0x698616") == 4 and "movw r1, #0x1e58" in af and "cmp.w r1, #0x320" in af \
        and "cmp.w r1, #0x258" in af and "vmov.f64 d4, #5.000000e+00" in af, af
    assert struct.unpack("<2d", cp(0x128710, 16)) == (480.0, 640.0)
    rs = ins(CP, 0x128D50, 0xE0)
    assert "bl #0x69a7e0" in rs and "bl #0x69a894" in rs and "bl #0x69aa6c" in rs and "ldr.w r0, [r4, #0x4d8]" in rs and "bl #0x6a71c8" not in rs, rs
    tr = ins(CP, 0x1296F8, 0x160)
    assert tr[8] == "bl #0x6a71c8" and "bl #0x6a4aa8" in tr and "bl #0x6a4b12" in tr and "bl #0x6a4e28" in tr and "bl #0x6a4e36" in tr \
        and "cmp.w r0, #0x280" in tr and "cmp.w r0, #0x1e0" in tr, tr
    kind = ins(CP, 0x6A71C8, 0x1C)
    assert kind[:2] == ["ldrh r0, [r0, #0x1e]", "tst.w r0, #1"] and "and r0, r0, #8" in kind
    g_af, g_rs, g_tr = ins(CP, 0x698396, 0x76), ins(CP, 0x69A894, 0x7C), ins(CP, 0x6A4AA8, 0x6A)
    assert "bl #0x6a929e" in g_af and "ldrsh.w r6, [r0, #0xba]" in g_af and "ldrsh.w r3, [r0, #0xb8]" in g_af and "ldrh.w r5, [r0, #0xbe]" in g_af
    assert "bl #0x6a929e" in g_rs and "ldrsh.w ip, [r3, #2]" in g_rs and "ldrsh.w r0, [r0, r8, lsl #3]" in g_rs and not any("#0xb" in s for s in g_rs)
    assert "bl #0x6a929e" in g_tr and "ldrsh.w r3, [r0, #0xba]" in g_tr and "ldrsh.w r3, [r0, #0xb8]" in g_tr
    for at, off in ((0x698616, "#0x1cc"), (0x69AA6C, "#0x1cc"), (0x69A7E0, "#0x1f0")):
        q = ins(CP, at, 0x10)
        assert q[2] == "ldr r0, [r0, #0x1c]" and q[3] == "bl #0x698806" and q[4] == "ldr.w r0, [r0, %s]" % off, (hex(at), q)
    for at, off in ((0x6A4E28, "#4"), (0x6A4E36, "#8")):
        q = ins(CP, at, 0xE)
        assert q[2] == "ldr r0, [r0, #0x1c]" and q[3] == "bl #0x6a4e94" and q[4] == "ldr r0, [r0, %s]" % off, (hex(at), q)
    for acc in (0x6A929E, 0x698806, 0x6A4E94):                                                       # the three record accessors: the A7R V's form
        assert ins(CP, acc, 0xC)[:3] == ["mov r1, r0", "ldr r0, [r1, #0x14]", "cbz r0, #%#x" % (acc + 0x18)], hex(acc)
    facts["checks"] = {"cpActAfWindow": {"check": "0x128530", "form": "the A1 II's (output kind 0x6a71c8 first; rectangle 0x698396 reads the live-view record's +0xb8 + 8s; "
                                         "anything but 1 from it = accept; panel query 0x698616 = AF record +0x1cc: 0 -> row 0, else row 1, an 800 x 600 output with "
                                         "query 1 accepted at once); model aspect +0x1e58"},
                       "cpActAfWindowRemoteSend": {"check": "0x128d50", "form": "the A7 IV's 0x128d60 (accept-anything 0x69a7e0 = AF record +0x1f0; rectangle 0x69a894 "
                                                   "reads +0 + 8s with selector 0 only; query 0x69aa6c = +0x1cc: rows 0 / 1; no second output); model aspect +0x4d8"},
                       "cpActTrackingFrame": {"check": "0x1296f8", "form": "the A7 IV's 0x1297e8 (output kind 0x6a71c8; rectangle 0x6a4aa8 reads +0xb8 + 8s on the grid; "
                                              "size 0x6a4b12; query 0x6a4e28 = tracking record +4; aspect 0x6a4e36 = +8; a 640 x 480 output with query 1 accepted at once)"},
                       "record_accessors": {"live_view": "0x6a929e", "af_widgets": "0x698806", "tracking": "0x6a4e94"},
                       "column_map": hex(COLUMN_MAP), "grid": [640, 480], "tolerance": 5}
    k = {"fit": fit, "fit_43": fit_43, "fit_32": fit_32, "ratio": ratio, "const": const, "tables": tables, "move": move, "layout": layout,
         "panel_type_rear": 0x1BE9A94, "panel_type_evf": 0x1BE9BC4}
    return facts, k


def appfw_facts():
    """The main processor's side (appFw.so 4.00), read-only: the De-Squeeze names, feature_manager::panel_aspect's table, and the pieces a
    C-key preview-cycle port would start from (build/lcdcycle_c2/find_pieces.py a9m3_400 found them; asserted here byte by byte)."""
    try:
        d = locate_file.locate(BUILD, "appFw.so").read_bytes()
    except SystemExit:
        return "appFw.so not located: not checked"
    assert len(d) == 97216960 and hashlib.sha256(d).hexdigest() == "81a40044a4a2f5ec498a3666d0ba4c1a9256d9ec9fa4cceb08227e42ea6d211d"
    names = {n.decode(): d.count(n) for n in (b"setting_de_squeeze_disp", b"PRM_setting_de_squeeze_disp", b"set_de_squeeze_disp", b"de_squeeze_ratio",
                                              b"sequence_set_anamo_desqueeze_scale", b"EXTERN_VAL_DE_SQUEEZE_DISP_OFF", b"extern_de_squeeze_disp")}
    assert names["setting_de_squeeze_disp"] == names["PRM_setting_de_squeeze_disp"] == names["sequence_set_anamo_desqueeze_scale"] == 0, names
    # the LOAD segments: the first (r-x) ends at file size 0x4978d7d, the second's file data starts at 0x4979158; the tail of the page is zero
    e_phoff, = struct.unpack_from("<Q", d, 0x20)
    e_phentsize, e_phnum = struct.unpack_from("<HH", d, 0x36)
    loads = [struct.unpack_from("<IIQQQQQQ", d, e_phoff + i * e_phentsize) for i in range(e_phnum)]
    loads = [(p[2], p[3], p[5], p[1]) for p in loads if p[0] == 1]                                      # offset, vaddr, filesz, flags
    seg1_end, page_end = 0x4978D7D, 0x4979000
    assert loads[0] == (0, 0, seg1_end, 5) and loads[1][0] == 0x4979158 and not any(d[seg1_end:page_end])
    a64 = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
    a64i = lambda a, n: ["%s %s" % (i.mnemonic, i.op_str) for i in a64.disasm(d[a:a + n], a)]
    assert a64i(0x1F618BC, 4) == ["sub sp, sp, #0x480"]                                                 # process_input_event
    assert a64i(0x28490AC, 0x14) == ["adrp x0, #0x7b72000", "mov x1, #0xd508", "add x0, x0, #0x3a0", "add x0, x0, x1", "ret "]   # system-mode accessor
    assert a64i(0x32C2FD4, 4) == ["mov w1, #0x1f"] and a64i(0x32C2FE4, 4) == ["bl #0x32edf9c"]            # the layout wrapper, lock id 0x1f
    # feature_manager::panel_aspect 0x19019e4: table 0x348c628 by the product index (global 0x54d5500, set at run time by 0x1901804)
    assert a64i(0x19019E4, 0x18) == ["adrp x0, #0x54d5000", "ldrsw x1, [x0, #0x500]", "adrp x0, #0x348c000", "add x0, x0, #0x628", "ldr w0, [x0, x1, lsl #2]", "ret "]
    assert d.find(b"feature_manager::panel_aspect: [aspect 3:2]") == 0x44C7855
    pa = struct.unpack_from("<21I", d, 0x348C628)
    assert pa == (2, 2, 2, 1, 1, 0, 0, 0, 0, 2, 2, 2, 2, 1, 2, 2, 1, 2, 1, 1, 2) and struct.unpack_from("<21I", d, 0x348BFF8) == tuple(range(20, -1, -1))
    assert [pa.count(v) for v in (2, 1, 0)] == [11, 6, 4]
    assert struct.unpack_from("<i", d, 0x54D5500 - 0x10000)[0] == 20 and "str wzr, [x0, #0x500]" in a64i(0x1901854, 4)
    pm = re.findall(rb"PRODUCT_MODEL_[A-Z0-9_]+", d)
    assert len(pm) == 21 and pm[0] == b"PRODUCT_MODEL_LS" and pm[-1] == b"PRODUCT_MODEL_LS2"
    return {"appfw_sha256": "81a40044a4a2f5ec498a3666d0ba4c1a9256d9ec9fa4cceb08227e42ea6d211d", "desqueeze_names": names,
            "desqueeze_note": "no De-Squeeze Display setting or menu item (as the A1 4.00): only the shared EXTERN_VAL / extern names; nothing is known to turn "
                              "the coprocessor's De-Squeeze switch on",
            "panel_aspect": {"getter": "0x19019e4", "table": "0x348c628", "values_by_index": list(pa), "codes": {"0": "16:9", "1": "4:3", "2": "3:2"},
                             "classes_3x2": sum(1 for x in pa if x == 2), "classes": 21,
                             "product_index": "global 0x54d5500, set at run time by 0x1901804 from 0x7b723a0 (bss) through the jump table 0x348be60; the file holds 20",
                             "note": "which product class the A9 III runs as is not in the files, so this table does not settle its panel (11 of 21 classes are 3:2, 6 are 4:3, 4 are 16:9)"},
            "c_key_cycle": {"process_input_event": "0x1f618bc (sub sp, sp, #0x480)", "dlsym_plt": "0x17bc4e0 (GOT 0x54d3bc0)",
                            "system_mode_accessor": "0x28490ac (+0xd508, 26 of 29 votes in 25 callers)",
                            "vdf_set_yuv_layout_wrapper": "0x32c2fbc (the A7 IV wrapper's 16 instructions with lock id 0x1f; the only bl to "
                                                          "detail::vdf_set_yuv_layout 0x32edf9c)",
                            "tail_cave": "0x4978d80..0x4979000 = 640 bytes (first segment ends 0x4978d7d)",
                            "routine_sizes": "A7 IV lcdcycle_v7 1,440 bytes (its cave full), A7C II 1,484, A1 II 1,676"}}


def G(a, n, note):
    return {"ram_address": hex(a), "bytes": cp(a, n).hex(), "note": note}


def a7iv_of(note):
    return re.search(r"\[A7 IV (0x[0-9a-f]+)\]", note).group(1)


def port(k):
    """lcdfill_c2_v2's sites and guards, translated one by one: the fit region by the VDF block's move, each frame table to its own"""
    def tr(a, n):
        if FIT_C2 <= a and a + n <= FIT_C2 + FIT_LEN:
            return a - FIT_C2 + k["fit"]
        for t2_, t in zip(TABLES_C2, k["tables"]):
            if t2_ <= a and a + n <= t2_ + TABLE_LEN:
                return a - t2_ + t
        raise SystemExit("no A9 III counterpart for %#x" % a)
    names = {t2_: name for t2_, (name, _, _, _) in zip(TABLES_C2, CHECKS)}
    sites, guards = [], []
    for s in SRC["sites"]:
        a, old, new = int(s["ram_address"], 16), bytes.fromhex(s["old"]), bytes.fromhex(s["new"])
        assert c2(a, 4) == old, "lcdfill_c2_v2 does not match the A7C II file at %#x" % a
        c = tr(a, 4)
        assert cp(c, 4) == old, "%#x: not what the A9 III holds" % c
        a4a = a7iv_of(s["note"])
        if a == FIT_C2 + 0x54:
            note = ("VDF fit mode for a 16:9 picture on a 3:2 panel (table for picture code 2, entry for panel code 1): 3 letterbox to 0 fill. The rear "
                    "screen then shows the squeezed 16:9 live view over the whole 3:2 panel, i.e. stretched x32/27 vertically [A7C II %#x, A7 IV %s]" % (a, a4a))
        else:
            t2_ = [t for t in TABLES_C2 if t <= a < t + TABLE_LEN][0]
            part = "x, y" if (a - t2_) % 8 == 0 else "w, h"
            note = ("%s: expected live-view rectangle for a 16:9 picture on the rear panel (row 1), %s: stock letterbox (0, 38, 640, 404) to the whole "
                    "panel (0, 0, 640, 480) [A7C II %#x, A7 IV %s]" % (names[t2_], part, a, a4a))
        sites.append({"ram_address": hex(c), "old": old.hex(), "new": new.hex(), "note": note})
    for g in SRC["guards"]:
        a, b = int(g["ram_address"], 16), bytes.fromhex(g["bytes"])
        assert c2(a, len(b)) == b, "lcdfill_c2_v2's guard does not match the A7C II file at %#x" % a
        c = tr(a, len(b))
        assert cp(c, len(b)) == b, "guard %#x: not what the A9 III holds" % c
        note = re.sub(r"FUN_001e4b78", "the fit-mode function", g["note"])
        note = re.sub(r"\[A7 IV (0x[0-9a-f]+)\]", "[A7C II %#x, A7 IV \\1]" % a, note)
        guards.append(G(c, len(b), note))
    return sites, guards


def finish(sites, guards):
    """Aligned file words, guards of 16 bytes at most, nothing overlapping; each site word within one 64-byte line."""
    for s in sites:
        a = int(s["ram_address"], 16)
        assert a % 4 == 0 and cp(a, 4).hex() == s["old"] and s["old"] != s["new"] and (a & ~63) == ((a + 3) & ~63), hex(a)
    for g in guards:
        a, n = int(g["ram_address"], 16), len(g["bytes"]) // 2
        assert a % 4 == 0 and 0 < n <= 16 and cp(a, n).hex() == g["bytes"], hex(a)
    spans = sorted([(int(s["ram_address"], 16), 4) for s in sites] + [(int(g["ram_address"], 16), len(g["bytes"]) // 2) for g in guards])
    assert all(a + n <= b for (a, n), (b, _) in zip(spans, spans[1:])), "a guard overlaps a site or a guard"


COMMON = {"build": BUILD, "camera": "ILCE-9M3 (A9 III), firmware 4.00", "kind": "ram_words",
          "artifact": "cpapp-b.bin 4.00 (ILCE-9M3), its loaded image in coprocessor RAM: the words are in the file, the change is made in RAM only",
          "artifact_sha256": SHA, "generated_by": "build/build_lcd_a9m3.py"}
PANELS_NOTE = ("rear LCD type byte RAM 0x1be9a94 (expected 3 = 3:2: Sony gives 3.2-type 2,095,104 dots = 1024 x 682 x 3), viewfinder type byte 0x1be9bc4 "
               "(expected 2 = 4:3: 9,437,184 dots = 2048 x 1536 x 3): RAM beyond the image that 0x1e25e4 fills at start-up from the body's backup memory "
               "(factory data), NOT in the files and not read on a camera")
REF_DESIGNS = ("lcdfill_c2_v2", "lcdfill_v2", "lcdfill_a7r5_v1", "lcdfill_a7cr_v1", "lcdfill_a1m2_v1")


def regions_of(k):
    return {"FIT": [hex(k["fit_43"]), hex(k["fit_43"] + 24)], "FRAMES": [[hex(t), hex(t + TABLE_LEN)] for t in k["tables"]],
            "FIT_GUARD": [hex(k["fit"]), hex(k["fit"] + FIT_LEN)], "RATIO": [hex(k["const"][0]), hex(k["const"][1] + 4)],
            "RATIO_GUARD": [hex(k["ratio"]), hex(k["ratio"] + 0x104)]}


def design_v1(facts, k, app):
    sites, guards = port(k)
    finish(sites, guards)
    for ref_name in REF_DESIGNS:
        ref = json.loads((ROOT / "modding/designs" / (ref_name + ".json")).read_text(encoding="utf8"))
        assert [(s["old"], s["new"]) for s in ref["sites"]] == [(s["old"], s["new"]) for s in sites], "not the words of " + ref_name
        assert [g["bytes"] for g in ref["guards"]] == [g["bytes"] for g in guards], "not the guards of " + ref_name
    assert len(sites) == 7 and len(guards) == 11 and int(sites[0]["ram_address"], 16) == k["fit_32"] == 0x1FB678
    assert [int(s["ram_address"], 16) for s in sites[1:]] == [e + o for t in k["tables"] for e in (entry(t, 1),) for o in (0, 4)]
    r = regions_of(k)
    return dict(COMMON, design="lcdfill_a9m3_v1",
                title="Rear screen (LCD) at 3:2 in movie mode with the focus frames: VDF fills the 3:2 panel with the 16:9 live view, and the frame widgets "
                      "expect the live view there (A9 III 4.00 port)",
                ported_from={"design": "lcdfill_c2_v2", "build": SRC_BUILD, "status": "the A7 IV's lcdfill_v2 (works on an A7 IV: F791, F969) in the A7C II's "
                             "form, whose VDF block this body holds (+0x272c); the same old and new words and the same guard bytes, in the same order, as "
                             "lcdfill_c2_v2, lcdfill_v2, lcdfill_a7r5_v1, lcdfill_a7cr_v1 and lcdfill_a1m2_v1"},
                table="VDF fit-mode table 0x1f8f48 and the frame widgets' rectangle tables 0xec4310, 0xec4388, 0xec4400 (entry: rear panel, 16:9) [A7C II "
                      "addresses; A9 III: fit function %#x, fit table %#x, frame tables %s; A7 IV: 0x1e4bc8, 0xd7b560, 0xd7b5d8, 0xd7b650]"
                      % (k["fit"], k["fit_43"], ", ".join(hex(t) for t in k["tables"])),
                summary={"sites": len(sites), "bytes": 4 * len(sites), "guards": len(guards),
                         "panel": "rear LCD, 3:2 (panel code 1 from type byte 3 at RAM 0x1be9a94, expected)", "picture": "16:9 live view (picture code 2)",
                         "fit_stock": "letterbox (3)", "fit_new": "fill (0)", "frame_rectangle_stock": list(RECT_169[1]), "frame_rectangle_new": list(RECT_FILL),
                         "viewfinder": "unchanged: a 4:3 panel (panel code 0) keeps the 16:9 letterbox and shows the squeezed frame, as on the A7 IV (lcdfill_a9m3_v2 adds it)",
                         "address_moves": {"fit function and tables from the A7C II": "+%#x" % k["move"],
                                           "frame tables": "A7C II 0xec4310 -> %#x, A1 II 0xf823c4 -> %#x" % (k["tables"][0], k["tables"][0])},
                         "goes_with": ["the A9 III open-gate state (a 16:9 live view holding the whole 3:2 sensor area, squeezed 32/27), when built"]},
                while_applied="every 16:9 picture on the rear screen is stretched over the 3:2 panel (other movie formats and 16:9 playback look wrong there until the "
                              "step is put back); the viewfinder and HDMI are unchanged; a 2.35:1 recording keeps its forced 100/235 letterbox",
                checked_in_the_image=dict(facts, appfw=app), sites=sites, guards=guards,
                word_regions={"FIT": r["FIT"], "FRAMES": r["FRAMES"], "guard_only": [r["FIT_GUARD"]],
                              "note": "for a helper header in the gen_*_write.py WORD_REGIONS form (helper_a1m2 reads these keys): sites only inside FIT and FRAMES, "
                                      "guards also in the fit function"},
                checked_against=["cpapp-b.bin 4.00 (ILCE-9M3): every site and guard byte; the fit function and tables byte-identical to the A7C II's (0x1f8ef8 -> %#x, "
                                 "match_thumb: one hit), the A7 IV's 0x1e4b78 and the A1 II's 0x1fac50; the whole VDF block the A7C II's but for calls, MOVW/MOVT "
                                 "and accessor slots; the frame tables byte-identical to the A7C II's, A7 IV's and A1 II's (%#x, each the only table its check "
                                 "loads: %s); column map %#x = 2,1,0,3,0,3,0,4" % (k["fit"], k["tables"][0], facts["table_loads"], COLUMN_MAP),
                                 "lcdfill_c2_v2.json (every byte also asserted on the A7C II file), lcdfill_v2.json, lcdfill_a7r5_v1.json, lcdfill_a7cr_v1.json, "
                                 "lcdfill_a1m2_v1.json: the same old and new words and the same guard bytes, in the same order",
                                 "emulated: build/emu_lcd_a9m3.py (the A9 III's own panel-code function, fit function, picture-ratio function, forced-letterbox "
                                 "test and the three frame checks with their own getters)"],
                not_checked=["on a camera: nothing of this design has run on an A9 III",
                             PANELS_NOTE + ". If the rear byte reads 2 (4:3) the fit word is not read and the screen stays letterboxed",
                             "that the frame widgets use row 1 for the rear panel (the checks ask the AF record's +0x1cc / the tracking record's +4; row 1 is the "
                             "only row that takes the stock 16:9 view of a 3:2 panel: emulated, and it is the A7 IV's row)",
                             "the AF-window and tracking checks read the live-view rectangle from the record's +0xb8 + 8s fields, the remote-send check from +0 + 8s "
                             "(as on the A7C II / A7CR): that the camera keeps both at the layout's rectangle, as the emulation does, is assumed",
                             "that the open-gate live view of the A9 III port is a 16:9 frame (picture code 2) holding the whole 3:2 area, as on the A7 IV: if the "
                             "sensor-side design gives a native 3:2 live view instead, this step is not needed (3:2 on a 3:2 panel fills already)",
                             "the layout's De-Squeeze switch %s: if anything turned it on, the layout would use the calculator %s instead of the picture-ratio "
                             "function (appFw 4.00 has no De-Squeeze Display setting)" % (facts["layout"]["desqueeze_switch"], facts["layout"]["desqueeze_calculator"]),
                             "that a write into the loaded image at these addresses takes effect on this body (it does on the A7 IV)"])


def design_v2(facts, k, app):
    sites, guards = port(k)
    const, ratio = k["const"], k["ratio"]
    sites += [{"ram_address": hex(const[0]), "old": cp(const[0], 4).hex(), "new": "4ff0020e",
               "note": "picture-ratio function %#x (the A7S III form), 16:9 picture: `moveq.w lr, #9` to `#2` (the numerator of height = width x n / d) "
                       "[A7S III 0x1e4f98 (lcdratio32_s3_v1, works), A6700 0x1f61a4 (lcdfill_a6700_v3), A7C II 0x1f9154]" % ratio},
              {"ram_address": hex(const[1]), "old": cp(const[1], 4).hex(), "new": "08bf0320",
               "note": "picture-ratio function, 16:9 picture: `it eq; moveq r0, #16` to `#3` (the denominator). With 2 and 3 the function adds 3 to the width "
                       "first, as for its own 3:2 pictures: a 4:3 panel's letterbox gets the 3:2 height [A7S III 0x1e4f9c, A6700 0x1f61a8, A7C II 0x1f9158]"}]
    assert cp(const[0], 4) == bytes.fromhex("4ff0090e") and cp(const[1], 4) == bytes.fromhex("08bf1020")
    guards += [G(ratio, 16, "first 16 bytes of the picture-ratio function, as in the file [A7C II 0x1f9120, A7S III 0x1e4f64]"),
               G(const[0] - 16, 16, "the 16 bytes before the constants: the flag test and the 100/235 case, as in the file [A7S III 0x1e4f88]"),
               G(const[1] + 4, 16, "the 16 bytes after the constants (the 1:1 and 256:135 cases), as in the file [A7S III 0x1e4fa0]")]
    names = [name for name, _, _, _ in CHECKS]
    for name, t in zip(names, k["tables"]):
        e = entry(t, 2)
        for off, part in ((0, "x, y"), (4, "w, h")):
            sites.append({"ram_address": hex(e + off), "old": rect(RECT_169[2])[off:off + 4].hex(), "new": rect(RECT_32_ON_43)[off:off + 4].hex(),
                          "note": "%s: expected live-view rectangle for a 16:9 picture on the second output (the viewfinder; row 2), %s: stock %s to %s, the "
                                  "table's own rectangle of a 3:2 picture there [A7 IV %#x]" % (name, part, RECT_169[2], RECT_32_ON_43, entry(0xD7B560 + (t - k["tables"][0]), 2) + off)})
        guards += [G(e - 8, 8, "the entry before (1:1 on the second output: 106, 26, 428, 428), as in the file"),
                   G(e + 8, 8, "the entry after (fifth aspect on the second output: 0, 71, 640, 338), as in the file")]
    finish(sites, guards)
    assert len(sites) == 15 and len(guards) == 20
    # the same ratio words and ratio-guard bytes as the working A7S III step and the A6700's optional v3
    for ref_name, n_const in (("lcdratio32_s3_v1", 0), ("lcdfill_a6700_v3", 5)):
        ref = json.loads((ROOT / "modding/designs" / (ref_name + ".json")).read_text(encoding="utf8"))
        assert [(s["old"], s["new"]) for s in ref["sites"][n_const:n_const + 2]] == [(s["old"], s["new"]) for s in sites[7:9]], ref_name
        rg = [g["bytes"] for g in ref["guards"] if len(g["bytes"]) == 32]
        assert all(g["bytes"] in rg for g in guards[11:14]), ref_name
    a7r5 = json.loads((ROOT / "modding/designs/lcdfill_a7r5_v2.json").read_text(encoding="utf8"))
    assert [(s["old"], s["new"]) for s in a7r5["sites"][9:]] == [(s["old"], s["new"]) for s in sites[9:]], "row 2 words differ from lcdfill_a7r5_v2's"
    # the letterbox this form gives for 2/3 on the viewfinder's sizes, in the widgets' 640 x 480 grid: within their tolerance of 5
    for w, h in ((2048, 1536), (1600, 1200), (1024, 768), (800, 600)):
        hh = ((((w + 3) << 8) // 3) * 2 >> 8) & 0xFFFE
        got = (0, (h - hh) // 2 * 480 / h, 640, hh * 480 / h)
        assert all(abs(p - q) <= 2 for p, q in zip(got, RECT_32_ON_43)), (w, h, got)
    r = regions_of(k)
    return dict(COMMON, design="lcdfill_a9m3_v2",
                title="Rear screen (3:2 panel) AND viewfinder (4:3 panel) show the open-gate live view at 3:2 with the focus frames: lcdfill_a9m3_v1 plus the "
                      "16:9 letterbox ratio 9/16 -> 2/3 and the second output's frame rectangles (A9 III 4.00)",
                status="OPTIONAL, not the screen step to ship: nothing of it has run on an A9 III, and the A7 IV kit it follows leaves the viewfinder alone. It takes "
                       "lcdfill_a9m3_v1's place. Applied over v1 the seven shared words are found already changed and the other eight are written; its put back "
                       "restores all fifteen. v1's own put back would restore only its seven words and leave v2's other eight (none of v1's guards covers them): put "
                       "v2 back with v2's own step",
                ported_from={"rear": "lcdfill_a9m3_v1 (lcdfill_v2's words)",
                             "viewfinder": "the A7S III form's constants as lcdratio32_s3_v1 writes them (works on an A7S III, both panels 4:3) and as the A6700's "
                                           "optional lcdfill_a6700_v3 carries them (the same ratio function); row 2 as lcdfill_a7r5_v2 / lcdfill_a6700_v3"},
                summary={"sites": len(sites), "bytes": 4 * len(sites), "guards": len(guards), "includes": "the 7 words of lcdfill_a9m3_v1",
                         "ratio_stock": "9/16", "ratio_new": "2/3", "viewfinder_frame_rectangle_stock": list(RECT_169[2]),
                         "viewfinder_frame_rectangle_new": list(RECT_32_ON_43),
                         "note": "the remote-send check 0x128d50 reads rows 0 and 1 only; its row 2 is changed with the other two so that the three tables stay equal",
                         "goes_with": ["the A9 III open-gate state, when built"]},
                while_applied="every 16:9 picture on the rear screen and in the viewfinder is shown at 3:2; HDMI is unchanged (its panel codes give fit 0 or 2, "
                              "where the ratio is not used); a 2.35:1 recording keeps its forced 100/235 letterbox (another case of the function)",
                checked_in_the_image=dict(facts, appfw=app), sites=sites, guards=guards,
                word_regions={"FIT": r["FIT"], "RATIO": r["RATIO"], "FRAMES": r["FRAMES"], "guard_only": [r["FIT_GUARD"], r["RATIO_GUARD"]],
                              "note": "sites only inside FIT, RATIO (the two constant words) and FRAMES; a guard may also lie in the fit-mode function with its tables or "
                                      "in the picture-ratio function"},
                checked_against=["cpapp-b.bin 4.00: every site and guard byte; the picture-ratio function byte-identical to the A7C II's (0x1f9120 -> %#x) and the "
                                 "A1 II's 0x1faf70 (the A7S III form)" % ratio,
                                 "lcdratio32_s3_v1.json / lcdfill_a6700_v3.json: the same two ratio words and ratio-guard bytes; lcdfill_a7r5_v2.json: the same row 2 words",
                                 "emulated: build/emu_lcd_a9m3.py"],
                not_checked=["on a camera: nothing of this design has run on an A9 III", PANELS_NOTE,
                             "that the viewfinder is the output the AF-window and tracking checks call the second one (output-kind flag bit 1 -> row 2)",
                             "that the viewfinder's output is a 4:3 raster (2048 x 1536, or a smaller 4:3 one): emulated at 2048 x 1536, 1600 x 1200, 1024 x 768"])


def regions(v1, v2, k, app):
    r = regions_of(k)
    pages = sorted({hex(x & ~0xFFF) for x in (k["fit_32"], k["const"][0], k["tables"][0], k["tables"][2] + TABLE_LEN - 1, k["panel_type_rear"], k["panel_type_evf"])})
    return {"about": "Where the A9 III 4.00 screen designs may have a site, and where only a guard, and what a read-only dump should copy and decode for the screen "
                     "step (cpapp-b.bin addresses; build/build_lcd_a9m3.py, modding/A9M3_PORT_SCREEN.md). In the form of evidence/a7r5/screen/lcd_regions_a7r5.json "
                     "and helper_a6700/lcd_regions_a6700.json. Not yet copied into a helper folder.",
            "lcdfill_a9m3_v1": {"sites": [r["FIT"]] + r["FRAMES"], "sites_note": "the fit words of a 16:9 picture (the site is %#x); the three frame tables" % k["fit_32"],
                                "guards": [r["FIT_GUARD"]], "guards_note": "a guard may also lie in the fit-mode function with its tables"},
            "lcdfill_a9m3_v2": {"sites": [r["FIT"], r["RATIO"]] + r["FRAMES"], "sites_note": "v1's regions and the two words holding the ratio function's 16:9 constants",
                                "guards": [r["FIT_GUARD"], r["RATIO_GUARD"]], "guards_note": "as v1, and the picture-ratio function"},
            "reference_entries": {
                "about": "the display keys of a helper reference file in the helper_a1m2/a1m2_reference.json form (ref['panel_type'], ref['screen_words'], "
                         "ref['screen_design'], ref['c3_ratio_constants']); it prints `panel types: rear N (aspect), viewfinder N (aspect)`. Expected on an "
                         "A9 III: rear 3 (3:2), viewfinder 2 (4:3)",
                "panel_type": {"rear": hex(k["panel_type_rear"]), "evf": hex(k["panel_type_evf"]), "codes": {"1": "16:9", "2": "4:3", "3": "3:2"},
                               "expected": {"rear": 3, "evf": 2}},
                "screen_design": v1["design"],
                "screen_words": [{"address": s["ram_address"], "stock": s["old"], "new": s["new"], "note": s["note"]} for s in v1["sites"]],
                "c3_ratio_constants": {"addresses": [hex(k["const"][0]), hex(k["const"][1])],
                                       "note": "the picture-ratio function's 16:9 constants in the A7S III form (stock 4ff0090e 08bf1020: moveq.w lr, #9 / it eq; "
                                               "moveq r0, #16): what a later C-key routine would write per state (lcdcycle_c2_v1's words, A7C II 0x1f9154 / 0x1f9158), "
                                               "and what lcdfill_a9m3_v2 sets to 2/3 (4ff0020e 08bf0320)"},
                "fit_word_16x9_on_3x2_panel": hex(k["fit_32"])},
            "dump_decoder": {
                "about": "A9 III 4.00 coprocessor RAM the read-only dump should copy and decode for the screen step. Panel type: 3 = 3:2, 2 = 4:3, 1 = 16:9 "
                         "(type -> panel code 0x1fc0f4, tables 0x1fc198 / 0xdc7b8c: 3 -> 1, 2 -> 0, 1 -> 2).",
                "panel_type_rear": hex(k["panel_type_rear"]),
                "panel_type_rear_note": "byte [0x1be9a78 + 0x1c], read by 0x70a1d2 (>= 4 counts as 1); copied at start-up from the body's backup memory (0x1e2734). "
                                        "Expected 3 (3:2): Sony gives the monitor as 2,095,104 dots = 1024 x 682 x 3",
                "panel_type_rear_expected": 3,
                "panel_type_second": hex(k["panel_type_evf"]),
                "panel_type_second_note": "byte [0x1be9ba8 + 0x1c], read by 0x70a1e4 (>= 2 counts as 2): the viewfinder (copied at 0x1e27fe). Expected 2 (4:3): "
                                          "9,437,184 dots = 2048 x 1536 x 3",
                "panel_type_second_expected": 2,
                "panel_codes": {"1": "16:9", "2": "4:3", "3": "3:2"},
                "report": "print both bytes with their meaning and say which screen design fits: rear 3 -> lcdfill_a9m3_v1 acts (expected); rear 2 -> v1's words are "
                          "never read (the rear panel is 4:3: a row 0 design would be needed, not built); rear 1, 0 or 4 and more -> 16:9 or unknown, stop and report. "
                          "second 2 -> the viewfinder is 4:3 (v2's extra words apply); anything else -> report only",
                "pages": pages,
                "fit_words_169": [hex(k["fit_43"]), hex(k["fit_32"])],
                "fit_words_note": "fit mode of a 16:9 picture on panel code 0 (4:3) and 1 (3:2): 3, 3 stock; the screen step sets the second to 0 (3 letterbox, 0 fill)",
                "ratio_169": {"address": hex(k["const"][0]), "stock": "4ff0090e08bf1020", "patched_v2": "4ff0020e08bf0320",
                              "note": "moveq.w lr, #9 / it eq; moveq r0, #16 (the A7S III form): n is byte 2 of the first word, d byte 2 of the second"},
                "frame_tables": {"cpActAfWindow": hex(k["tables"][0]), "cpActAfWindowRemoteSend": hex(k["tables"][1]), "cpActTrackingFrame": hex(k["tables"][2])},
                "frame_table_layout": "3 rows (0 and 1 rear output by the panel query: 1 on the 3:2 panel; 2 second output) x 5 aspect columns (3:2, 4:3, 1:1, 16:9, "
                                      "fifth) x (x, y, w, h) u16 on a 640 x 480 grid; the 16:9 column is entry 3: row r at table + 8 * (5 * r + 3)",
                "frame_rows_169_stock": {str(rr): list(v) for rr, v in RECT_169.items()},
                "frame_rows_169_v1": {"0": list(RECT_169[0]), "1": list(RECT_FILL), "2": list(RECT_169[2])},
                "frame_rows_169_v2": {"0": list(RECT_169[0]), "1": list(RECT_FILL), "2": list(RECT_32_ON_43)},
                "screen_words_v1": [{"address": s["ram_address"], "stock": s["old"], "new": s["new"]} for s in v1["sites"]],
                "screen_words_v2": [{"address": s["ram_address"], "stock": s["old"], "new": s["new"]} for s in v2["sites"]],
                "desqueeze_note": "the layout %s has a De-Squeeze switch (%s) but appFw 4.00 has no De-Squeeze Display setting: nothing to read"
                                  % (hex(k["layout"]), "0x73a7ee")}}


def check_regions(reg, d):
    """helper gen_*_write.words_header's rules, applied here so a header generator cannot fail on them."""
    r = reg[d["design"]]
    sr = [(int(a, 16), int(b, 16)) for a, b in r["sites"]]
    gr = sr + [(int(a, 16), int(b, 16)) for a, b in r["guards"]]
    within = lambda a, n, regs: any(lo <= a and a + n <= hi for lo, hi in regs)
    assert all(within(int(s["ram_address"], 16), 4, sr) for s in d["sites"]), d["design"]
    assert all(within(int(g["ram_address"], 16), len(g["bytes"]) // 2, gr) for g in d["guards"]), d["design"]


def designs():
    facts, k = check()
    app = appfw_facts()
    return design_v1(facts, k, app), design_v2(facts, k, app), k, app


if __name__ == "__main__":
    v1, v2, k, app = designs()
    reg = regions(v1, v2, k, app)
    for d in (v1, v2):
        check_regions(reg, d)
        out = ROOT / "modding" / "designs" / (d["design"] + ".json")
        out.write_text(json.dumps(d, indent=1) + "\n", encoding="utf8", newline="\n")
        pokes = out.with_name(d["design"] + "_pokes_ram.txt")
        pokes.write_text("".join("%s %s\n" % (s["ram_address"], s["new"]) for s in d["sites"]), encoding="utf8", newline="\n")
        print("%s: %d sites, %d guards; sha256 %s" % (out.name, len(d["sites"]), len(d["guards"]), hashlib.sha256(out.read_bytes()).hexdigest()))
        for s in d["sites"]:
            print("  %s %s -> %s  %s" % (s["ram_address"], s["old"], s["new"], s["note"][:96]))
        for g in d["guards"]:
            print("  guard %s %s" % (g["ram_address"], g["bytes"]))
    REGIONS.parent.mkdir(parents=True, exist_ok=True)
    REGIONS.write_text(json.dumps(reg, indent=1) + "\n", encoding="utf8", newline="\n")
    print("wrote", REGIONS.relative_to(ROOT))
