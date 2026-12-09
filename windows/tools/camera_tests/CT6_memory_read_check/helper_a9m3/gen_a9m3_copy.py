# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
"""Write a9m3copy_expected.h (and a9m3copy_expected.json) for a9m3copy.c, the kit 0.8 copy steps W18 / V18 / U18 (A9 III 4.00, 2026-12-09).

  work\\venv\\Scripts\\python.exe -I -B gen_a9m3_copy.py

Design: work/a9m3_w16v2/W16V2_DESIGN.md (modding/A9M3_PORT.md section 22). Everything here comes from the extracted 4.00 update and the
design modding/designs/dfelist_a9m3_v1.json (its 83 window words = the tall list); read-only on the inputs:
  - the start-up link list 0x13a70d0: bank 0x0f828000 is filled from the image copy 0xff40a0 for its first 0x2a00 bytes only (contiguous;
    asserted), the end of the highest of the 81 lists in the table 0xfd3e04; that data is the FINGERPRINT the step checks after selecting
    the bank (unique among the five start-up banks; asserted);
  - the target 0x0f82b000 (4 KB aligned, past the fingerprint, inside the bank; asserted) = window 0xe300b000 when the bank is selected;
  - the 4K list (table entry 0xfd3fcc = {0x0f8149a0, 132}; image copy 0xfe0a40, 4,224 bytes), stock and tall;
  - the RAM self-test words (the 4K list's image copy: ordinary coprocessor RAM read at start-up only, as W16 used).
"""
import hashlib
import json
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EX = ROOT / "work/extracted/a9m3_400/0700_part_image/dev"
DES = ROOT / "modding/designs/dfelist_a9m3_v1.json"
BASE = 0x108000
LABEL = "a9m3copy_v1"
WIN, WIN_LEN, WIN_REG = 0xE3008000, 0x8000, 0xE3000470
DFE_ROM0, DFE_RAM0, LINKS = 0xFD40A0, 0x0F808000, 0x13A70D0
BANK_COPY, BANK_REST = 0x0F828000, 0x0F800000
TARGET = 0x0F82B000
LIST, LIST_N, ENTRY = 0x0F8149A0, 132, 0xFD3FCC
TABLE_LO, TABLE_HI = 0xFD3E04, 0xFD408C
SELFTEST8, SELFTEST4 = 0xFE0A40, 0xFE0A84        # 8- and 4-byte aligned words of the 4K list's image copy, one 64-byte line apart


def c_bytes(b):
    return ", ".join("0x%02x" % x for x in b)


def c_array(name, b):
    return "static const u8 %s[%d] __attribute__((unused)) = { %s };" % (name, len(b), c_bytes(b))


def main():
    cp = (EX / "nflasha8/cpapp-b.bin").read_bytes()
    u32 = lambda a: struct.unpack_from("<I", cp, a - BASE)[0]
    assert (u32(ENTRY), u32(ENTRY + 4)) == (LIST, LIST_N), "the 4K list's table entry"
    # every list of the table ends at or below the fingerprint's end; the target is past it
    tab = [(u32(a), u32(a + 4)) for a in range(TABLE_LO, TABLE_HI, 8)]
    assert len(tab) == 81
    hi = max(l + 32 * k for l, k in tab)
    # the start-up copy of bank 0x0f828000
    cov, bank, a, n, banks = bytearray(WIN_LEN), None, LINKS, 0, []
    while a:
        src, dst, nxt, ctl = (u32(a + 4 * k) for k in range(4))
        ln = (ctl & 0xFFF) * 2
        if dst == WIN_REG:
            bank = u32(src)
            banks.append(bank)
        elif bank == BANK_COPY:
            assert src - DFE_ROM0 == (bank - DFE_RAM0) + (dst - WIN)
            for k in range(dst - WIN, dst - WIN + ln):
                cov[k] = 1
        n += 1
        a = nxt
        assert n < 200
    fp_len = max(i for i in range(WIN_LEN) if cov[i]) + 1
    assert all(cov[:fp_len]) and fp_len == 0x2A00 and BANK_COPY + fp_len == hi, (hex(fp_len), hex(hi))
    fp_img = DFE_ROM0 + (BANK_COPY - DFE_RAM0)
    assert fp_img == 0xFF40A0
    fp = cp[fp_img - BASE:fp_img - BASE + fp_len]
    for b in banks:
        if b != BANK_COPY:
            o = DFE_ROM0 + (b - DFE_RAM0) - BASE
            assert cp[o:o + fp_len] != fp, "the fingerprint is not unique"
    tgt_off = TARGET - BANK_COPY
    list_len = 32 * LIST_N
    assert TARGET % 4096 == 0 and tgt_off >= fp_len and tgt_off + list_len <= WIN_LEN
    # the lists
    list_img = DFE_ROM0 + (LIST - DFE_RAM0)
    assert list_img == 0xFE0A40
    stock = bytearray(cp[list_img - BASE:list_img - BASE + list_len])
    tall = bytearray(stock)
    d = json.loads(DES.read_text(encoding="utf8"))
    list_win = 0xE300C9A0                                   # the 4K list's window address while bank 0x0f810000 is shown (the design's sites)
    nw = 0
    for s in d["sites"]:
        at = int(s["ram_address"], 16)
        if at >= WIN:
            o = at - list_win
            assert 0 <= o and o + 4 <= list_len and stock[o:o + 4] == bytes.fromhex(s["old"]), s
            tall[o:o + 4] = bytes.fromhex(s["new"])
            nw += 1
    assert nw == 83
    assert hashlib.sha256(stock).hexdigest().startswith("fe0ca260") and hashlib.sha256(tall).hexdigest().startswith("443a3330")
    for a in (SELFTEST8, SELFTEST4):
        assert list_img <= a < list_img + list_len
    assert SELFTEST8 % 8 == 0 and SELFTEST4 % 4 == 0 and SELFTEST8 // 64 != SELFTEST4 // 64
    entry_line = ENTRY & ~63
    assert all(entry_line <= x < entry_line + 64 for x in (ENTRY, ENTRY + 7))
    out = ["/* generated by gen_a9m3_copy.py from the A9 III 4.00 update and " + DES.name + "; do not edit */",
           '#define COPY_LABEL "%s"' % LABEL,
           "#define WIN_BASE 0x%xUL" % WIN, "#define WIN_LEN 0x%xU" % WIN_LEN, "#define WIN_REG 0x%xUL" % WIN_REG,
           "#define BANK_COPY 0x%xUL" % BANK_COPY, "#define BANK_REST 0x%xUL" % BANK_REST,
           "#define FP_LEN 0x%xU" % fp_len, "#define FP_IMG 0x%xUL" % fp_img,
           "#define TARGET 0x%xU" % TARGET, "#define TGT_WIN 0x%xUL" % (WIN + tgt_off), "#define LIST_LEN %dU" % list_len,
           "#define LIST_IMG 0x%xUL" % list_img, "#define ENTRY_ADDR 0x%xUL" % ENTRY, "#define ENTRY_OLD 0x%xU" % LIST,
           "#define ENTRY_NEW 0x%xU" % TARGET, "#define ENTRY_N %dU" % LIST_N,
           "#define SELFTEST8 0x%xUL" % SELFTEST8, "#define SELFTEST4 0x%xUL" % SELFTEST4,
           c_array("fingerprint", fp), c_array("list_stock", stock), c_array("list_tall", tall)]
    (HERE / "a9m3copy_expected.h").write_text("\n".join(out) + "\n", encoding="utf8", newline="\n")
    info = {"label": LABEL, "design": DES.stem, "bank_copy": hex(BANK_COPY), "bank_rest": hex(BANK_REST), "fp_len": fp_len,
            "fp_img": hex(fp_img), "fp_sha256": hashlib.sha256(fp).hexdigest(), "target": hex(TARGET), "tgt_win": hex(WIN + tgt_off),
            "list_len": list_len, "list_img": hex(list_img), "entry": hex(ENTRY), "entry_old": hex(LIST), "entry_new": hex(TARGET),
            "entry_n": LIST_N, "selftest8": hex(SELFTEST8), "selftest4": hex(SELFTEST4),
            "stock_sha256": hashlib.sha256(stock).hexdigest(), "tall_sha256": hashlib.sha256(tall).hexdigest(), "tall_words": nw}
    (HERE / "a9m3copy_expected.json").write_text(json.dumps(info, indent=1) + "\n", encoding="utf8", newline="\n")
    print("a9m3copy_expected.h: fingerprint %#x bytes from %#x, target %#x (window %#x), list %d bytes, stock %s, tall %s (%d words)" % (
        fp_len, fp_img, TARGET, WIN + tgt_off, list_len, info["stock_sha256"][:16], info["tall_sha256"][:16], nw))


if __name__ == "__main__":
    main()
