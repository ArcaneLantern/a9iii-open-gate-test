# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
"""A9 III 4.00 (a9m3_400): the 4K DFE register list rewritten for column 7's full-height stream (kit 0.5, test8 design).

  python build\\build_dfelist_a9m3.py            (compares with modding\\designs\\dfelist_a9m3_v1.json, prints the field table)
  python build\\build_dfelist_a9m3.py --write    (writes the JSON and evidence\\a9m3\\sensor\\dfelist_a9m3_v1_derivation.txt)

Static, read-only on the firmware. Every fact used is asserted here (cpapp-b.bin 4.00):

1. The list. The switch 0x332b74(type 0x6e, drive mode id) returns the table entry 0xfd3fcc = {0x0f8149a0, 0x84 records} for 0x820,
   0x8c0, 0x2820 and 0x28c0 (run in Unicorn, work\\a9m3_trace\\dfe_cfg.py). A record is 32 bytes: six register index bytes, a mask (low
   6 bits = which of the six values count, top 2 bits = bank), a page byte, six 32-bit values. The list's bytes are in cpapp-b.bin at
   0xfd40a0 + (address - 0x0f808000).

2. How the list reaches the DFE, and where the camera core can see it. The start-up DMAC link list at 0x13a70d0 ({source,
   destination, next, control}; length = (control & 0xfff) x 2) is NOT one contiguous copy. It is five banks of 32 KB: each bank starts
   with an 8-byte write to 0xe3000470 (a 64-bit window-base register; values 0x0f808000, 0x0f810000, 0x0f818000, 0x0f820000, 0x0f828000
   from the image words 0xfd408c..0xfd409c), then copies that bank's 32 KB from the image into the window 0xe3008000..0xe300ffff. The
   4K list is bank 0x0f810000 and is one link entry by itself: image 0xfe0a40 -> window 0xe300c9a0, 0x1080 bytes = 132 records.
   So the camera core sees the list at 0xe300c9a0 ONLY while the window register holds 0x0f810000. After start-up it holds the last
   bank's base (0x0f828000), and the DFE driver's own DMA chains move it at run time (0x3248a0.., 0x324fca..: strd to 0xe3000470, then
   copies through 0xe3008000..). The design's window addresses assume base 0x0f810000; its guards (the records' headers and values at
   the window address) make a write refuse unless the window shows exactly this list at that moment.

3. The values. A u16 half of a register is changed only when a rule proves it follows the frame height (section RULES in the derivation
   file); everything else keeps the 4K value. The lists that separate height from width: 0x8c0 (95 blocks, out 3456 x 6144), 0xae0 /
   0x7e0 (95 blocks, the output scaled in the DFE), 0x821 (65 blocks; the 4K frame at 0.6875 in BOTH directions, so 0x8c0 against 0x821
   alone cannot tell height from width), 0x8000 / 0xa000 / 0x5002 (stills form, full width 6144 lines, 41 / 113 / 113 blocks).
"""
import hashlib
import json
import struct
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRACE = ROOT / "work" / "a9m3_trace"
sys.path.insert(0, str(TRACE))
sys.path.insert(0, str(ROOT / "build"))
from a9dis import X, B  # noqa: E402   (cpapp-b.bin 4.00 through locate_file)
import dfe_cfg  # noqa: E402
import dfe_lists  # noqa: E402

DESIGN = ROOT / "modding" / "designs" / "dfelist_a9m3_v1.json"
DERIV = ROOT / "evidence" / "a9m3" / "sensor" / "dfelist_a9m3_v1_derivation.txt"
SWITCH, TABLE_ENTRY, LINKS = 0x332B74, 0xFD3FCC, 0x13A70D0
RAM0, ROM0 = 0x0F808000, 0xFD40A0               # DFE address base of the lists, their image copy
WIN, WIN_LEN, WIN_REG = 0xE3008000, 0x8000, 0xE3000470
LIST, COUNT, BANK = 0x0F8149A0, 0x84, 0x0F810000
MODES_4K = (0x820, 0x8C0, 0x2820, 0x28C0)
REF = (0x8C0, 0xAE0, 0x7E0, 0x821, 0x8000, 0xA000, 0x5002)
BLOCKS_4K, BLOCKS_S35, BLOCKS_FULL = 95, 65, 113
# the final output (a8.2:05) of the lists, rows x width, and the window blocks: the model for the output-stage fields
OUT = {0x8C0: (3456, 6144, 95), 0xAE0: (1728, 3072, 95), 0x7E0: (2304, 4096, 95), 0x821: (2376, 4224, 65)}
TARGET = (4104, 6144, 113)                       # 114 x 36 rows, the same width, column 7's 113 window blocks
AD = (0xA2, 0, 0xAD)                              # a2.0:ad 00010400 -> 00020800 (the form of sensor register 0x35 = 0x80)
u32 = lambda a: struct.unpack_from("<I", X, a - B)[0]

# Output-stage fields (they change when the DFE scales its output, 0xae0 / 0x7e0) whose value is proven a function of the final
# output rows O and the window blocks Bk: each formula must give 0x8c0's, 0xae0's, 0x7e0's and 0x821's value (None = that list holds
# 16382 there, the "off" value of a scaled output, and is skipped).
MANUAL = {
    ((0xA3, 0, 0x08), 0): ("O + Bk + 1", lambda O, W, Bk: O + Bk + 1, {}),
    ((0xA3, 0, 0x0D), 0): ("O + Bk", lambda O, W, Bk: O + Bk, {}),
    ((0xA3, 0, 0x11), 0): ("O + Bk", lambda O, W, Bk: O + Bk, {}),
    ((0xA3, 0, 0x88), 0): ("O + Bk", lambda O, W, Bk: O + Bk, {}),
    ((0xA3, 0, 0x8D), 0): ("O + Bk", lambda O, W, Bk: O + Bk, {}),
    ((0xA3, 0, 0x91), 0): ("O + Bk", lambda O, W, Bk: O + Bk, {}),
    ((0xA3, 0, 0x98), 1): ("O + Bk - 1", lambda O, W, Bk: O + Bk - 1, {}),
    ((0xA3, 0, 0x98), 0): ("Bk - 1 at 1:1 output (16382 when the DFE scales)", lambda O, W, Bk: Bk - 1, {0xAE0: 16382, 0x7E0: 16382}),
    ((0xA8, 2, 0x05), 1): ("O (the final output rows)", lambda O, W, Bk: O, {}),
}
# Same-u32 analogy: a movie-only register whose whole 32-bit value equals a register proven by the stills lists in every list
ANALOGY = {(0xAB, 0, 0x46): (0xA2, 1, 0x8B)}


def name(k):
    return dfe_lists.name(k)


def half(v, k):
    return None if v is None else (v >> (16 * k)) & 0xFFFF


def check_switch_and_links():
    facts = []
    for m in MODES_4K:
        e, err = dfe_cfg.call(SWITCH, 0x6E, m)
        assert e == TABLE_ENTRY, (hex(m), e, err)
    assert (u32(TABLE_ENTRY), u32(TABLE_ENTRY + 4)) == (LIST, COUNT)
    facts.append("switch 0x332b74(0x6e, mode) = 0x%x for %s; entry = {0x%08x, %d}" % (TABLE_ENTRY, ", ".join("%#x" % m for m in MODES_4K), LIST, COUNT))
    # walk the link list
    a, bank, n, chunks = LINKS, None, 0, []
    while a:
        src, dst, nxt, ctl = (u32(a + 4 * k) for k in range(4))
        ln = (ctl & 0xFFF) * 2
        if dst == WIN_REG:
            bank = u32(src)
            assert ln == 8, "the window write is 8 bytes"
        else:
            assert bank is not None and WIN <= dst and dst + ln <= WIN + WIN_LEN
            # the copy keeps the window offset = the bank offset of the image
            assert src - ROM0 == (bank - RAM0) + (dst - WIN), ("not bank-linear", hex(a))
            chunks.append((bank, src, dst, ln))
        n += 1
        a = nxt
        assert n < 200
    banks = sorted({c[0] for c in chunks})
    assert banks == [0x0F808000, 0x0F810000, 0x0F818000, 0x0F820000, 0x0F828000], [hex(b) for b in banks]
    last = [b for b, *_ in chunks][-1]
    assert last == 0x0F828000
    img = ROM0 + (LIST - RAM0)
    hit = [c for c in chunks if c[1] <= img and img + 32 * COUNT <= c[1] + c[3]]
    assert len(hit) == 1 and hit[0][0] == BANK and hit[0][1] == img == 0xFE0A40 and hit[0][2] == 0xE300C9A0 and hit[0][3] == 32 * COUNT
    facts.append("link list 0x13a70d0: %d entries, 5 banks of the window 0x%x..0x%x selected by 64-bit register 0x%x (last at start-up: "
                 "0x%08x); the 4K list = one entry: image 0x%x -> window 0x%x, %d bytes, bank 0x%08x" % (
                     n, WIN, WIN + WIN_LEN, WIN_REG, last, img, hit[0][2], hit[0][3], BANK))
    return facts


def derive():
    maps = {m: dfe_lists.regmap(m)[0] for m in REF}
    halves, rows, changes = [], [], {}
    for key in sorted(maps[0x8C0]):
        v32, s32 = maps[0x8C0][key], maps[0x821].get(key)
        if key == AD:
            assert v32 == 0x00010400 and s32 == 0x00020800 and maps[0xA000][key] == maps[0x5002][key] == 0x00020800
            halves.append((key, "32", v32, 0x00020800, "SET", "sensor register 0x35 = 0x80 goes with 00020800 in 46 of 47 modes (COLOUR_TRACE.md section 3)", None))
            continue
        if v32 == s32:
            continue
        for k in (0, 1):
            vals = {m: half(maps[m].get(key), k) for m in REF}
            if vals[0x8C0] == vals[0x821]:
                continue
            verdict, new, why = classify(key, k, vals)
            halves.append((key, k, vals[0x8C0], new, verdict, why, tuple(vals[m] for m in (0x8C0, 0x821, 0xAE0, 0x7E0))))
    # second pass: a FLAG half whose values in all four movie lists equal those of a half proven HEIGHT / OUT takes its new value
    # (a3.0's 0x8b / 0x8c / 0x8f / 0x90 against 0x0b / 0x0c / 0x0f / 0x10: the same descriptor group in the movie lists)
    proven = {}
    for key, k, v, new, verdict, why, mv in halves:
        if verdict in ("HEIGHT", "OUT"):
            assert proven.setdefault(mv, (new, key, k))[0] == new
    for i, (key, k, v, new, verdict, why, mv) in enumerate(halves):
        if verdict == "FLAG" and mv in proven:
            pn, pk, ph = proven[mv]
            halves[i] = (key, k, v, pn, "HEIGHT", "the same values as %s %s in 0x8c0, 0x821, 0xae0 and 0x7e0 (proven there); %s" % (
                name(pk), "hi" if ph else "lo", why.replace("undecided, kept", "the stills lists use another form here")), mv)
    for key, k, v, new, verdict, why, mv in halves:
        rows.append((key, "32" if k == "32" else ("hi" if k else "lo"), v, new, verdict, why))
        if k == "32":
            changes[key] = new
        elif new != v:
            cur = changes.get(key, maps[0x8C0][key])
            changes[key] = (cur & ~(0xFFFF << (16 * k))) | (new << (16 * k))
    return rows, changes


def classify(key, k, vals):
    v, s, ae, e7 = vals[0x8C0], vals[0x821], vals[0xAE0], vals[0x7E0]
    a0, a5, a8 = vals[0xA000], vals[0x5002], vals[0x8000]
    if (key, k) in MANUAL:
        text, f, off = MANUAL[(key, k)]
        for m, (O, W, Bk) in OUT.items():
            want = off.get(m, f(O, W, Bk))
            assert vals[m] == want, (name(key), k, hex(m), vals[m], want)
        return "OUT", f(*TARGET), "output-stage rows: %s; holds for 0x8c0, 0xae0, 0x7e0 and 0x821" % text
    if s is None:
        return "KEEP", v, "not in 0x821's list"
    if ae != v or e7 != v:
        return "KEEP", v, "changes when the DFE scales its output (0xae0 %s, 0x7e0 %s): an output-stage field whose height and width cannot be told apart (all outputs 16:9); kept" % (ae, e7)
    d = Fraction(18 * (v - s), BLOCKS_4K - BLOCKS_S35)
    if d.denominator != 1:
        stills = [x for x in (a0, a5) if x is not None]
        tag = "FLAG" if stills and any(x != v for x in stills) else "KEEP"
        return tag, v, "not linear in the window blocks (0x821 %d); stills %s; kept" % (s, stills or "absent")
    new = v + int(d)
    stills = [x for x in (a0, a5) if x is not None]
    if stills:
        if new in stills:
            return "HEIGHT", new, "linear in blocks (%s per block), = the full-height stills value%s" % (
                Fraction(v - s, 30), "" if a8 is None else "; 0x8000 (41 blocks) %d" % a8)
        if all(x == v for x in stills):
            return "KEEP", v, "the full-height stills lists hold the 4K value (%s): not height; kept" % stills
        if min(abs(new - x) for x in stills) <= 2:
            return "HEIGHT", new, "linear in blocks; the stills lists differ by their own offset (%s)" % stills
        return "FLAG", v, "linear in blocks gives %d, the stills lists say %s; undecided, kept" % (new, stills)
    if key in ANALOGY:
        ref = ANALOGY[key]
        assert all(dfe_lists.regmap(m)[0].get(ref) == dfe_lists.regmap(m)[0].get(key) for m in (0x8C0, 0x821, 0xAE0, 0x7E0))
        return "HEIGHT", new, "movie-only; the whole word equals %s (proven by the stills lists) in every movie list" % name(ref)
    return "HEIGHT", new, "movie-only; linear in blocks (0x821 %d), unchanged when the DFE scales its output: an input-side row count" % s


def sites_and_guards(changes):
    recs = dfe_lists.records(LIST, COUNT)
    by_rec = {}
    for rom, page, mask, idx, vals in recs:
        for slot in range(6):
            if not mask & (1 << slot):
                continue
            key = (page, mask >> 6, idx[slot])
            if key in changes:
                full = dfe_lists.regmap(0x8C0)[0][key]
                assert vals[slot] == full, ("a changed register is written twice with different values", name(key))
                by_rec.setdefault(rom, []).append((slot, key, vals[slot], changes[key]))
    seen = {k for r in by_rec.values() for _, k, _, _ in r}
    assert seen == set(changes), set(changes) - seen
    sites, guards = [], []
    win = lambda img: WIN + (img - (ROM0 + BANK - RAM0))      # the window shows bank BANK at 0xe3008000
    for rom in sorted(by_rec):
        for addr_of, space in ((win, "window"), (lambda i: i, "image")):
            guards.append((addr_of(rom), X[rom - B:rom - B + 8], "record header %s (%s)" % (X[rom - B:rom - B + 8].hex(), space)))
        for slot, key, old, new in by_rec[rom]:
            a = rom + 8 + 4 * slot
            assert u32(a) == old
            for addr_of, space in ((win, "window"), (lambda i: i, "image")):
                sites.append((addr_of(a), struct.pack("<I", old), struct.pack("<I", new), "%s %08x -> %08x (%s)" % (name(key), old, new, space)))
    guards.append((TABLE_ENTRY, X[TABLE_ENTRY - B:TABLE_ENTRY - B + 8], "the 4K table entry {0x0f8149a0, 0x84} (image)"))
    # unchanged records' values at the window address: the window must hold exactly the 4K list
    picked = 0
    for rom, page, mask, idx, vals in recs:
        if rom in by_rec or picked >= 6:
            continue
        guards.append((win(rom + 8), X[rom + 8 - B:rom + 24 - B], "unchanged record values (window): page %02x" % page))
        picked += 1
    assert picked >= 4
    # guards never overlap sites
    for ga, gb, _ in guards:
        assert len(gb) <= 16
        for sa, _, _, _ in sites:
            assert not (sa < ga + len(gb) and ga < sa + 4), ("guard overlaps site", hex(ga), hex(sa))
    for sa, old, _, _ in sites:
        assert sa % 4 == 0
        if B <= sa < B + len(X):
            assert X[sa - B:sa - B + 4] == old
    return sites, guards


def design(rows, changes, sites, guards, facts):
    win_sites = [a for a, *_ in sites if a >= WIN]
    img_sites = [a for a, *_ in sites if a < WIN]
    regions = [["%#x" % min(img_sites), "%#x" % (max(img_sites) + 4)], ["%#x" % min(win_sites), "%#x" % (max(win_sites) + 4)]]
    inside = lambda a, n: any(int(lo, 16) <= a and a + n <= int(hi, 16) for lo, hi in regions)
    extra = sorted({(a, len(b)) for a, b, _ in guards if not inside(a, len(b))})
    guard_only = [["%#x" % a, "%#x" % (a + n)] for a, n in extra]
    img = hashlib.sha256(X).hexdigest()
    return {
        "build": "a9m3_400", "kind": "ram_words", "design": "dfelist_a9m3_v1", "artifact_sha256": img,
        "about": ("Kit 0.5 test8: the 4K DFE register list (modes 0x820/0x8c0/0x2820/0x28c0, {0x0f8149a0, 132 records}) with its "
                  "height fields set for column 7's full-height stream (113 window blocks, 4,788 lines, 4,104 rows x 6,144) and a2.0:ad "
                  "00020800. %d registers, %d words; each word is listed twice: at the camera-core window address (valid ONLY while "
                  "the 64-bit window register 0xe3000470 holds 0x0f810000; the DFE driver moves it at run time) and at the image copy "
                  "in cpapp-b.bin (used only if the start-up copy runs again). Guards: the changed records' headers at both addresses, "
                  "the table entry, and unchanged records' values at the window address. build/build_dfelist_a9m3.py; derivation in "
                  "evidence/a9m3/sensor/dfelist_a9m3_v1_derivation.txt." % (len(changes), len(sites) // 2)),
        "sites": [{"ram_address": "%#x" % a, "old": o.hex(), "new": n.hex(), "note": note} for a, o, n, note in sites],
        "guards": [{"ram_address": "%#x" % a, "bytes": b.hex(), "note": note} for a, b, note in guards],
        "word_regions": {"SITES": regions, "guard_only": guard_only},
        "windows": [["%#x" % WIN, "%#x" % (WIN + WIN_LEN)]],
        "probe": {"dfe_base": "%#x" % WIN, "dfe_addr_base": "%#x" % RAM0, "image_base": "%#x" % ROM0, "list_dfe_addr": "%#x" % LIST,
                  "records": COUNT, "window_register": "%#x" % WIN_REG, "window_base_needed": "%#x" % BANK,
                  "window_base_after_start_up": "0x0f828000",
                  "list_window_addr": "%#x" % (WIN + (LIST - BANK)),
                  "banks": {"%#x" % b: ["%#x" % (ROM0 + b - RAM0), "%#x" % (ROM0 + b - RAM0 + WIN_LEN)] for b in
                            (0x0F808000, 0x0F810000, 0x0F818000, 0x0F820000, 0x0F828000)},
                  "pages": ["%#x" % p for p in range(WIN, WIN + WIN_LEN, 0x1000)]},
        "facts": facts,
    }


def text(rows, changes, sites, guards, facts, sha):
    out = ["A9 III 4.00: the 4K DFE list for the full-height stream (dfelist_a9m3_v1), written by build/build_dfelist_a9m3.py",
           "JSON SHA-256 %s" % sha, "", "FACTS (asserted)"] + ["  " + f for f in facts]
    out += ["", "RULES",
            "  HEIGHT  same in 0xae0 / 0x7e0 (not output-scaled), linear in the window blocks between 0x8c0 (95) and 0x821 (65) with an",
            "          integer step at 113, and equal to the full-height stills lists (0xa000 / 0x5002) where they hold the register",
            "          (within their own offset of 2), or movie-only and an input-side row count",
            "  OUT     an output-stage rows field with a formula proven on 0x8c0, 0xae0, 0x7e0 and 0x821 (O = final rows, Bk = blocks)",
            "  SET     a2.0:ad, the form of sensor register 0x35 = 0x80",
            "  KEEP    not a height field by the data (width, or the stills lists hold the 4K value), or not in 0x821's list",
            "  FLAG    may follow the height but no rule decides it: KEPT at the 4K value (a risk for the test)",
            "",
            "TARGET  final output 4104 x 6144, 113 window blocks (0x8c0: 3456 x 6144, 95)", "",
            "reg       half    4K value -> new    verdict  why"]
    for key, h, v, new, verdict, why in rows:
        fmt = "%08x" if h == "32" else "%d"
        out.append("%-9s %-4s %10s -> %-10s %-7s %s" % (name(key), h, fmt % v, fmt % new, verdict, why))
    nflag = sum(1 for r in rows if r[4] == "FLAG")
    nkeep = sum(1 for r in rows if r[4] == "KEEP")
    out += ["", "%d registers change (%d words, each at two addresses = %d sites); %d guards; %d halves KEEP, %d FLAG" % (
        len(changes), len(sites) // 2, len(sites), len(guards), nkeep, nflag)]
    return "\n".join(out) + "\n"


def main():
    facts = check_switch_and_links()
    rows, changes = derive()
    sites, guards = sites_and_guards(changes)
    d = design(rows, changes, sites, guards, facts)
    blob = (json.dumps(d, indent=1) + "\n").encode("utf8")
    sha = hashlib.sha256(blob).hexdigest()
    txt = text(rows, changes, sites, guards, facts, sha)
    print(txt)
    if "--write" in sys.argv:
        DESIGN.write_bytes(blob)
        DERIV.write_text(txt, encoding="utf8", newline="\n")
        print("written", DESIGN, sha)
    else:
        assert DESIGN.read_bytes() == blob, "the JSON on disk differs from this build"
        assert DERIV.read_text(encoding="utf8") == txt
        print("SAME as on disk:", sha)


if __name__ == "__main__":
    main()
