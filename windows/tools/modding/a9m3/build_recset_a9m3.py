# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
"""A9 III 4.00 (a9m3_400): the full-height DFE values placed by the camera core itself, through Movie's closing record set (2026-12-17).

  work\\venv\\Scripts\\python.exe -I -B build\\build_recset_a9m3.py            (checks, prints, compares with the files on disk)
  work\\venv\\Scripts\\python.exe -I -B build\\build_recset_a9m3.py --write    (writes the two designs)

Two RAM-word designs in the camera core's RAM (inside the loaded image cpapp-b.bin), the kind of write every kit step makes:
  recset4k_a9m3_v1    control: the extra records carry the 4K list's OWN values (nothing the DFE holds changes; shows the core places them)
  recsettall_a9m3_v1  the extra records carry dfelist_a9m3_v1's 83 full-height values (kit 0.5 test8's list, for test6's read-out D5)

Facts used, each asserted below (static trace: work\\a9m3_trace\\MOVIE_ENTRY.md, work\\a9m3_recset\\RECSET_DESIGN.md):
 1. Set mode 0x3236dc copies the mode code's 16-byte struct (0x8ea250: table 0xd7e720[code - 0x6e]) to object +0x34..+0x40. Code 0x6f
    (Movie, memory ticket row 1) -> struct 0xfcc0c0 = {0xfcc764, 0xfcc770, 0xfcc77c, 0xfcc788}: descriptors {buffer, bytes, records} of
    its four record sets. The closing call 0x8d9d3a reads object +0x38 (set [1]), stages {buffer, bytes} for unit [+0x5c] slot 1
    (0x8d99a6 -> 0x322ad8: bytes even and <= 0x2000, the half's staged total < 0x2000) and queues {0, 0, type 2, records, 0} at slot 1
    index 0 (0x8dbd4e); then kicks (the core selects the staging bank itself and copies by its own DMA) and gives the ticket back.
 2. Set [1] of code 0x6f (0xfcc9d4, 19 records) ends the mode entry: units' :80 / :83 / :84 = 0, ae.0:80 / af.0:e0 = 0, a0.1:03 / :0b
    pulses, 80.0:11 / :15 = 0. Stills standby shows the stills code's set [1] (17 records) as the last staged list with live view on,
    so this set releases the units rather than stopping the picture (inferred). The extra records go BEFORE its 19 stock records, so
    they are written after the 4K list (queued by set parameter, before the closing) and before the release.
 3. The buffer: the image's copy of list 0x0f8266e0 (drive modes 0xb21 / 0xbc1 only, Super 35 movie; 132 records, image 0xff2780..).
    The start-up link list 0x13a70d0 copies it into the DFE once per camera-core start (open routine 0x321998, called only from the
    start task through 0xba193a); no image word holds an address in its first 0x600 bytes (the link list's own entries aside). After
    start-up those bytes are dead; every power-on reloads them from the core's NOR.
 4. The switch is ONE word, written last: struct 0xfcc0c0's second word 0xfcc770 -> 0xfee480 (the new descriptor). Set mode reads it at
    the next Movie entry. Undo = the word back; every power-on undoes everything.
"""
import hashlib
import json
import struct
import sys
from pathlib import Path

MAP = Path(__file__).resolve().parents[1]
DES = MAP / "modding/designs"
CP = MAP / "work/extracted/a9m3_400/0700_part_image/dev/nflasha8/cpapp-b.bin"
BASE = 0x108000
X = CP.read_bytes()
SHA = hashlib.sha256(X).hexdigest()
u32 = lambda a: struct.unpack_from("<I", X, a - BASE)[0]
img = lambda a, n: X[a - BASE:a - BASE + n]

RAM0, ROM0 = 0x0F808000, 0xFD40A0                # DFE list addresses and their image copy
LIST4K, N4K, LIST4K_IMG = 0x0F8149A0, 132, 0xFE0A40
TABLE, CODE = 0xD7E720, 0x6F
STRUCT = 0xFCC0C0
SWITCH = STRUCT + 4                               # struct word 1 = set [1]'s descriptor
DESC1, BUF1, BYTES1, REC1 = 0xFCC770, 0xFCC9D4, 0x260, 19
# kit 0.11: each design's build id; gen_a9m3_write.py puts it in the words header, the library prints it after its first line
# ('build <id>'), and a9m3_run.py checks it (STEP_BUILD)
BUILD_IDS = {"recset4k_a9m3_v1": "c09876742aa196d38751a8918af65de8", "recsettall_a9m3_v1": "c1eb4b6f1722b84fbd57c3d2652ded10"}
BORROW_LIST, BORROW_N, BORROW_MODES = 0x0F8266E0, 132, (0xB21, 0xBC1)
BORROW = ROM0 + (BORROW_LIST - RAM0)              # 0xff2780
RESERVE = 0x600                                   # the borrowed bytes: descriptor slot, buffer, the guard after it
NEW_DESC = BORROW                                 # 32-byte slot: {buffer, bytes, records} + 20 bytes untouched
NEW_BUF = BORROW + 32
LINKS = 0x13A70D0
UNIT1_STAGING = 0x2000

# code the design relies on (guards; also asserted here)
CODE_GUARDS = [
    (0x8D9DE8, "closing: ldr r1,[r4,#0x38]; ldr r2,[r4,#0x5c]; movs r3,#1; ldrd r0,r1,[r1]; bl 0x8d99a6 (stage set [1])", 14),
    (0x8D9E04, "closing: ldr r1,[r4,#0x38]; ldr r1,[r1,#8] (records of set [1] for the queue entry)", 4),
    (0x322B56, "staging: the half's staged total + bytes must stay below the staging size [+0x25a8]", 16),
]


def le(v):
    return struct.pack("<I", v)


def records(addr_img, n):
    out = []
    for i in range(n):
        r = img(addr_img + 32 * i, 32)
        out.append((r[:6], r[6], r[7], list(struct.unpack_from("<6I", r, 8))))
    return out


def writes(recs):
    out = []
    for idx, mask, page, vals in recs:
        for k in range(6):
            if mask & (1 << k):
                out.append(((page, mask >> 6, idx[k]), vals[k]))
    return out


def name(k):
    return "%02x.%d:%02x" % k


def tall_changes():
    """The 83 register values of dfelist_a9m3_v1 (applied to the image's 4K list, compared register by register)."""
    d = json.loads((DES / "dfelist_a9m3_v1.json").read_text(encoding="utf8"))
    assert d["artifact_sha256"] == SHA
    stock = bytearray(img(LIST4K_IMG, 32 * N4K))
    tall = bytearray(stock)
    for s in d["sites"]:
        a = int(s["ram_address"], 16)
        if LIST4K_IMG <= a < LIST4K_IMG + 32 * N4K:
            o = a - LIST4K_IMG
            assert stock[o:o + 4] == bytes.fromhex(s["old"])
            tall[o:o + 4] = bytes.fromhex(s["new"])
    rs = lambda b: [(b[32 * i:32 * i + 6], b[32 * i + 6], b[32 * i + 7], list(struct.unpack_from("<6I", b, 32 * i + 8))) for i in range(N4K)]
    ws, wt = writes(rs(stock)), writes(rs(tall))
    assert [k for k, _ in ws] == [k for k, _ in wt]
    ch = [(k, vs, vt) for (k, vs), (_, vt) in zip(ws, wt) if vs != vt]
    keys = [k for k, _, _ in ch]
    assert len(ch) == 83 and len(set(keys)) == 83
    count = {}
    for k, _ in ws:
        count[k] = count.get(k, 0) + 1
    assert all(count[k] == 1 for k in keys), "a changed register is written more than once by the list"
    return ch


def pack(changes, which):
    """Records of six (page, bank) registers, in the list's order of first appearance; unused slots zero (the lists' own form)."""
    groups, order = {}, []
    for k, vs, vt in changes:
        g = (k[0], k[1])
        if g not in groups:
            groups[g] = []
            order.append(g)
        groups[g].append((k[2], vs if which == "stock" else vt))
    out = b""
    for (page, bank) in order:
        regs = groups[(page, bank)]
        for i in range(0, len(regs), 6):
            part = regs[i:i + 6]
            idx = bytes(r[0] for r in part) + bytes(6 - len(part))
            mask = ((1 << len(part)) - 1) | (bank << 6)
            vals = [r[1] for r in part] + [0] * (6 - len(part))
            out += idx + bytes([mask, page]) + struct.pack("<6I", *vals)
    return out


def dfe_cfg_ids():
    import dfe_cfg  # noqa: E402
    return dfe_cfg.mode_ids()


def checks():
    # 1. the struct, the table, set [1]'s descriptor
    assert u32(TABLE + 4 * (CODE - 0x6E)) == STRUCT and u32(TABLE) == 0xFCC0B0
    assert [u32(STRUCT + 4 * i) for i in range(4)] == [0xFCC764, DESC1, 0xFCC77C, 0xFCC788]
    assert (u32(DESC1), u32(DESC1 + 4), u32(DESC1 + 8)) == (BUF1, BYTES1, REC1)
    assert BYTES1 == 32 * REC1
    # 2. the code
    assert img(0x8D9DE8, 14) == bytes.fromhex("a16be26d0123d1e90001fff7d8fd")
    assert img(0x8D9E04, 4) == bytes.fromhex("a16b8968")
    # 3. the borrowed bytes: list 0x0f8266e0 belongs to drive modes 0xb21 / 0xbc1 only; its image copy is a link-list source
    sys.path.insert(0, str(MAP / "work/a9m3_trace"))
    import dfe_lists  # noqa: E402
    e = None
    for m in dfe_cfg_ids():
        en = dfe_lists.entry(m)
        if en and en[1] == BORROW_LIST:
            assert m in BORROW_MODES and en[2] == BORROW_N, (hex(m), en)
            e = en
    assert e, "no drive mode uses the borrowed list"
    for m in BORROW_MODES:
        assert dfe_lists.entry(m)[1:] == (BORROW_LIST, BORROW_N)
    a, covered = LINKS, False
    while a:
        src, dst, nxt, ctl = (u32(a + 4 * k) for k in range(4))
        ln = (ctl & 0xFFF) * 2
        if src <= BORROW and BORROW + 32 * BORROW_N <= src + ln:
            covered = True
        a = nxt
    assert covered, "the borrowed list is not one start-up link source"
    links, a = set(), LINKS
    while a:
        links.update(range(a, a + 16))
        a = u32(a + 8)
    lo, hi = BORROW, BORROW + RESERVE
    pointing = [BASE + 4 * i for i in range(len(X) // 4) if lo <= struct.unpack_from("<I", X, 4 * i)[0] < hi and BASE + 4 * i not in links]
    assert not pointing, [hex(p) for p in pointing]
    return e


def build(which):
    ch = tall_changes()
    extra = pack(ch, which)
    stock1 = img(BUF1, BYTES1)
    buf = extra + stock1
    n = len(buf) // 32
    assert len(buf) % 32 == 0 and NEW_BUF + len(buf) + 32 <= BORROW + RESERVE <= BORROW + 32 * BORROW_N and len(buf) < UNIT1_STAGING
    desc = le(NEW_BUF) + le(len(buf)) + le(n)
    new = {}                                      # address -> 4 new bytes
    for i in range(0, 12, 4):
        new[NEW_DESC + i] = desc[i:i + 4]
    for i in range(0, len(buf), 4):
        new[NEW_BUF + i] = buf[i:i + 4]
    sites, guard_words = [], []
    for a in sorted(new):
        old = img(a, 4)
        if old != new[a]:
            sites.append((a, old, new[a], "buffer" if a >= NEW_BUF else "descriptor"))
        else:
            guard_words.append(a)
    sites.append((SWITCH, le(DESC1), le(NEW_DESC), "SWITCH, written last: struct 0xfcc0c0 word 1 (code 0x6f set [1]) 0xfcc770 -> 0x%x" % NEW_DESC))
    # guards: <= 16 bytes each, none overlapping a site
    guards = []
    def g(a, n, note):
        for o in range(0, n, 16):
            m = min(16, n - o)
            guards.append((a + o, img(a + o, m), note))
    g(TABLE, 8, "mode-code struct table: codes 0x6e, 0x6f")
    g(STRUCT, 4, "code 0x6f struct word 0 (set [0])")
    g(STRUCT + 8, 8, "code 0x6f struct words 2, 3 (sets [2], [3])")
    g(DESC1, 12, "code 0x6f set [1] stock descriptor {0xfcc9d4, 0x260, 19}")
    g(BUF1, BYTES1, "code 0x6f set [1] stock records (copied behind the extra records)")
    for a, text, ln in CODE_GUARDS:
        g(a, ln, text)
    g(BORROW - 32, 32, "the 32 bytes before the borrowed list image (end of the list before it)")
    g(NEW_DESC + 12, 20, "the rest of the borrowed list's record 0 (untouched)")
    runs, i = [], 0
    while i < len(guard_words):                   # words of the buffer that already hold the new bytes
        j = i
        while j + 1 < len(guard_words) and guard_words[j + 1] == guard_words[j] + 4 and guard_words[j + 1] - guard_words[i] < 16:
            j += 1
        runs.append((guard_words[i], guard_words[j] + 4 - guard_words[i]))
        i = j + 1
    for a, ln in runs:
        g(a, ln, "a buffer word that already holds the new bytes")
    end = NEW_BUF + len(buf)
    g(end, 32, "the borrowed list image after the buffer (untouched)")
    for ga, gb, _ in guards:
        assert not any(ga < sa + 4 and sa < ga + len(gb) for sa, _, _, _ in sites), hex(ga)
    return ch, buf, n, sites, guards


def design(which):
    ch, buf, n, sites, guards = build(which)
    dname = "recset4k_a9m3_v1" if which == "stock" else "recsettall_a9m3_v1"
    extra = n - REC1
    about = ("A9 III 4.00, Movie (mode code 0x6f): the camera core places %d extra DFE register records itself at every Movie entry, in the "
             "closing record set (set [1]) BEFORE its 19 stock records: written after the 4K list and before the units' release. "
             "Buffer = the dead start-up image copy of list 0x0f8266e0 (drive modes 0xb21 / 0xbc1), descriptor at %#x {%#x, %#x bytes, %d records}; "
             "switch = struct 0xfcc0c0 word 1 0xfcc770 -> %#x, written last. Nothing in the DFE's memory, window or bank register is written "
             "by the kit. RAM only: every power-on undoes it. " % (extra, NEW_DESC, NEW_BUF, len(buf), n, NEW_DESC))
    about += ("Control: the extra records carry the 4K list's own values for the 83 registers dfelist_a9m3_v1 changes (no DFE value "
              "changes in a 4K movie mode)." if which == "stock" else
              "The extra records carry dfelist_a9m3_v1's 83 full-height values (column 7's 113-block, 4,788-line stream; pair with D5).")
    lo = min(s[0] for s in sites if s[0] != SWITCH)
    hi = max(s[0] for s in sites if s[0] != SWITCH) + 4
    gonly = sorted({(ga, ga + len(gb)) for ga, gb, _ in guards if not (lo <= ga and ga + len(gb) <= hi)})
    d = {"build": "a9m3_400", "kind": "ram_words", "design": dname, "build_id": BUILD_IDS[dname], "artifact_sha256": SHA, "about": about,
         "derived_from": {"design": "dfelist_a9m3_v1", "sha256": hashlib.sha256((DES / "dfelist_a9m3_v1.json").read_bytes()).hexdigest()},
         "order": "sites in this order: descriptor and buffer first, the switch word LAST (readcheck.c pass 2 writes in list order); "
                  "undo must take the switch first (WORDS_UNDO_REVERSE)",
         "records": {"extra": extra, "stock": REC1, "total": n, "bytes": len(buf), "descriptor": hex(NEW_DESC), "buffer": hex(NEW_BUF),
                     "registers": [{"reg": name(k), "stock": "%08x" % vs, "tall": "%08x" % vt} for k, vs, vt in ch]},
         "sites": [{"ram_address": hex(a), "old": o.hex(), "new": nw.hex(), "note": note} for a, o, nw, note in sites],
         "guards": [{"ram_address": hex(a), "bytes": b.hex(), "note": note} for a, b, note in guards],
         "word_regions": {"SITES": [hex(lo), hex(hi)], "SWITCH": [hex(SWITCH), hex(SWITCH + 4)],
                          "guard_only": [[hex(a), hex(b)] for a, b in gonly]}}
    return d


def main():
    e = checks()
    print("checks: table 0xd7e720[0x6f] = 0xfcc0c0; set [1] {0xfcc9d4, 0x260, 19}; closing / staging code as read; borrowed list %#x "
          "(drive modes %s only, entry %#x, %d records, image %#x) is one start-up link source; no image word names its first %#x bytes"
          % (BORROW_LIST, "/".join(hex(m) for m in BORROW_MODES), e[0], BORROW_N, BORROW, RESERVE))
    for which in ("stock", "tall"):
        d = design(which)
        text = json.dumps(d, indent=1) + "\n"
        out = DES / (d["design"] + ".json")
        r = d["records"]
        print("%s: %d extra + %d stock = %d records (%d bytes), %d sites (last = the switch), %d guards; SHA-256 %s"
              % (d["design"], r["extra"], r["stock"], r["total"], r["bytes"], len(d["sites"]), len(d["guards"]),
                 hashlib.sha256(text.encode()).hexdigest()))
        if "--write" in sys.argv:
            out.write_text(text, encoding="utf8", newline="\n")
            print("  written", out)
        else:
            print("  IDENTICAL" if out.is_file() and out.read_text(encoding="utf8") == text else "  differs from the file on disk (use --write)")


if __name__ == "__main__":
    main()
