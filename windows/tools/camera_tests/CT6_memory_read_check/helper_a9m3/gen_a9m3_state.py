# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
"""Write a9m3state_expected.h (and a9m3state_expected.json) for a9m3state.c, the READ-ONLY state probe (A9 III 4.00, 2026-12-16; v2 for kit
0.12, 2026-12-23).

  work\\venv\\Scripts\\python.exe -I -B gen_a9m3_state.py

What the probe needs, taken from the extracted 4.00 update and the kit 0.7 header (a9m3regs_expected.json), each checked here against
the firmware's own code (modding/A9M3_PORT.md sections 26-28, work/a9m3_trace/DEEP_DIVE_2026-12-16.md):
  - the window 0xe3008000..0xe3010000, its register 0xe3000470, the page hashes and the two guards (as kit 0.7);
  - the words it samples (WATCH): the front end's memory power (changeDramPowerState 0x32520c: state now 0x13a68e4, before 0x13a68e0,
    the hold byte 0x14b99c3, the eight ticket counters 0x19009d4.., the last change word 0x19009d0 = old << 17 | new << 21), the DFE's
    last list fetch 0x1900a70 / 0x1900a78, the EDIF context 0x182e280.. (lock ids at 0x182e2b4 / 0x182e2c0), the S-Ele Refresh
    counter 0x1b19aa0 and the keep-the-log debug byte 0x1b03136;
  - the camera core's semaphore table 0x1be3098 (wai_sem 0x638c70: control block = word [0x1be3098 + 4 (id - 1)], count at +0xc),
    its last id (0x81, the word at 0x114eaac), and the two ids the EDIF layer takes: 0x12 (the window) and 0x0e (its DMA channel);
  - kit 0.12: the queue entry of the output half's records (0x1900b10 source, 0x1900b1c count: work/a9m3_startset/counters.py), the flag a
    stage's start sets when its last frame is still running (0x1bd4754), and the pages PAGES, printed whole at the end.
Read-only on the inputs.
"""
import json
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EX = ROOT / "work/extracted/a9m3_400/0700_part_image/dev"
BASE = 0x108000
LABEL = "a9m3state_v2"
BUILD = "5ac4b3d3db71ca610af61e16a84e5f39"      # kit 0.12's build id for this library (printed after its first line; a9m3_run.py STATE_BUILD)
SEMTAB, SEMMAX_WORD, SEM_WIN, SEM_DMA = 0x1BE3098, 0x114EAAC, 0x12, 0x0E
SAMPLES_BEFORE, SAMPLES_AFTER, SAMPLE_MS = 8, 4, 250
# (address, length, name): sampled together, before and after the window is read
WATCH = [(0x19009D0, 0xB0, "dram"), (0x13A68D0, 0x20, "power"), (0x13A65B0, 0x10, "ticketrow"), (0x14B99C0, 0x10, "hold"),
         (0x182E280, 0xA0, "edif"), (0x1B19AA0, 0x10, "srefresh"), (0x1B03130, 0x10, "debug"),
         (0x1900B00, 0x30, "queue"), (0x1BD4750, 0x10, "stagebusy")]               # kit 0.12 (v2)
# kit 0.12 (v2): printed whole at the end (S5); what each holds
PAGES = [(0xFF2000, "the start sets of tests 17 to 19 (0xff2780..)"), (0xFCC000, "Movie's record sets, their descriptors and the struct 0xfcc0c0"),
         (0xDFB000, "picture record L 0xdfbde0"), (0xDFC000, "picture records L and R 0xdfc998"), (0xDFD000, "picture record R"),
         (0xE15000, "autofocus layouts 0xe15710 / 0xe159c0"),
         (0x26F4000, "the front end's output record, RAM copy (0x26f4ae4 / 0x26f4b08)"), (0x26F5000, "DFECore param B (0x26f50f0 + 0x8c x index)"),
         (0x16BD000, "the picture stage's black values"), (0x1921000, "black level data"), (0x1938000, "black level data"),
         (0x138F000, "the driver's own log switch (0x138ff30)"), (0x13AE000, "register-matrix columns 0x13aec8c")]


def c_bytes(b):
    return ", ".join("0x%02x" % x for x in b)


def arm_movw_movt(img, at, value):
    """True if the two ARM words at `at` are MOVW / MOVT of `value` into the same register."""
    w1, w2 = struct.unpack_from("<2I", img, at - BASE)
    lo = ((w1 >> 4) & 0xF000) | (w1 & 0xFFF)
    hi = ((w2 >> 4) & 0xF000) | (w2 & 0xFFF)
    return (w1 & 0x0FF00000) == 0x03000000 and (w2 & 0x0FF00000) == 0x03400000 and (w1 >> 12) & 15 == (w2 >> 12) & 15 and hi << 16 | lo == value


def main():
    cp = (EX / "nflasha8/cpapp-b.bin").read_bytes()
    img = lambda a, n: cp[a - BASE:a - BASE + n]
    word = lambda a: struct.unpack_from("<I", cp, a - BASE)[0]
    k7 = json.loads((HERE / "a9m3regs_expected.json").read_text(encoding="utf8"))
    reg_h = (HERE / "a9m3regs_expected.h").read_text(encoding="utf8")
    # the firmware's own code says what the probe assumes
    assert arm_movw_movt(cp, 0x638CD8, SEMTAB), "wai_sem's table address"
    assert word(SEMMAX_WORD) == 0x81 and 1 <= SEM_DMA < SEM_WIN <= word(SEMMAX_WORD), "the semaphore ids"
    assert word(0x638DC0) == 0xE590100C, "wai_sem reads the count at +0xc (ldr r1, [r0, #0xc])"
    assert word(0x13A68E4) == 2 and word(0x13A68E0) == 2, "the power state words' image values"
    cp_lo, cp_hi = int(k7["cp_lo"], 16), int(k7["cp_hi"], 16)
    for a, n, _ in WATCH:
        assert cp_lo <= a and a + n <= cp_hi and (a & 0xFFF) + n <= 0x1000, hex(a)
    assert cp_lo <= SEMTAB and SEMTAB + 4 * word(SEMMAX_WORD) <= cp_hi
    in_page = lambda a, n, pages: all(any(p <= x < p + 0x1000 for p, _ in pages) for x in (a, a + n - 1))
    assert all(p % 0x1000 == 0 and cp_lo <= p and p + 0x1000 <= cp_hi for p, _ in PAGES) and len({p for p, _ in PAGES}) == len(PAGES)
    assert not {p for p, _ in PAGES} & {a & ~0xFFF for a, _, _ in WATCH}, "a page the first sample already prints"
    assert all(in_page(a, n, PAGES) for a, n in ((0xFF2780, 0x600), (0xFCC0C0, 16), (0xFCC764, 0xFCCDB4 - 0xFCC764), (0xDFBDE0, 0xBB8), (0xDFC998, 0xBB8),
                                                (0xE15710, 0x560), (0x26F50F0 + 0x8C * 18, 0x118), (0x13AECD4, 8)))
    assert [word(0xFCC0C0 + 4 * i) for i in range(4)] == [0xFCC764, 0xFCC770, 0xFCC77C, 0xFCC788], "the four sets of mode code 0x6f"
    entry, banktab = bytes.fromhex(k7["entry"][1]), bytes.fromhex(k7["bank_table"][1])
    assert img(int(k7["entry"][0], 16), 8) == entry and img(int(k7["bank_table"][0], 16), len(banktab)) == banktab
    sha_block = reg_h[reg_h.index("static const u8 win_sha[8][32]"):reg_h.index("};", reg_h.index("win_sha")) + 2]
    out = ["/* generated by gen_a9m3_state.py from cpapp-b.bin 4.00 and a9m3regs_expected.json / .h: do not edit */",
           f'#define STATE_LABEL "{LABEL}"', f'#define STATE_BUILD "{BUILD}"',
           f"#define WIN_BASE {int(k7['window'], 16):#x}UL", f"#define WIN_LEN {k7['window_length']:#x}U", f"#define WIN_REG {int(k7['register'], 16):#x}UL",
           f"#define CP_LO {cp_lo:#x}UL", f"#define CP_HI {cp_hi:#x}UL",
           f"#define ENTRY_ADDR {int(k7['entry'][0], 16):#x}UL", f"#define BANKTAB_ADDR {int(k7['bank_table'][0], 16):#x}UL", f"#define BANKTAB_LEN {len(banktab)}U",
           f"#define TEST_PAGE {int(k7['test_page'], 16):#x}UL",
           f"#define SEMTAB {SEMTAB:#x}UL", f"#define SEM_MAX {word(SEMMAX_WORD):#x}U", f"#define SEM_WIN {SEM_WIN:#x}U", f"#define SEM_DMA {SEM_DMA:#x}U",
           f"#define SAMPLES_BEFORE {SAMPLES_BEFORE}", f"#define SAMPLES_AFTER {SAMPLES_AFTER}", f"#define SAMPLE_MS {SAMPLE_MS}",
           f"static const u8 entry_bytes[8] = {{ {c_bytes(entry)} }};",
           f"static const u8 banktab_bytes[BANKTAB_LEN] = {{ {c_bytes(banktab)} }};",
           sha_block,
           "struct watch { u64 address; u32 len; const char *name; };",
           "static const struct watch watches[] = {\n" + "\n".join(f'    {{{a:#x}, {n:#x}, "{nm}"}},' for a, n, nm in WATCH) + "\n};",
           "/* S5: printed whole at the end */",
           "static const u64 last_pages[] = {\n" + "\n".join(f"    {a:#x},      /* {what} */" for a, what in PAGES) + "\n};",
           ""]
    (HERE / "a9m3state_expected.h").write_text("\n".join(out), encoding="utf8", newline="\n")
    j = {"label": LABEL, "build": BUILD, "window": k7["window"], "window_length": k7["window_length"], "register": k7["register"],
         "cp_lo": k7["cp_lo"], "cp_hi": k7["cp_hi"], "entry": k7["entry"], "bank_table": k7["bank_table"], "test_page": k7["test_page"],
         "semaphore_table": hex(SEMTAB), "semaphore_max": hex(word(SEMMAX_WORD)), "sem_window": hex(SEM_WIN), "sem_dma": hex(SEM_DMA),
         "samples": [SAMPLES_BEFORE, SAMPLES_AFTER, SAMPLE_MS], "watch": [[hex(a), n, nm] for a, n, nm in WATCH],
         "pages": [[hex(a), what] for a, what in PAGES],
         "image_values": {"0x13a68e0": word(0x13A68E0), "0x13a68e4": word(0x13A68E4), "0x14b99c3": cp[0x14B99C3 - BASE]}}
    (HERE / "a9m3state_expected.json").write_text(json.dumps(j, indent=1) + "\n", encoding="utf8", newline="\n")
    print("a9m3state_expected.h written: %s, %d watches, %d pages at the end, semaphores %#x / %#x of %#x, %d + %d samples %d ms apart"
          % (LABEL, len(WATCH), len(PAGES), SEM_WIN, SEM_DMA, word(SEMMAX_WORD), SAMPLES_BEFORE, SAMPLES_AFTER, SAMPLE_MS))


if __name__ == "__main__":
    main()
