# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
"""A9 III 4.00 (a9m3_400), kit 0.12: the front end's values placed by the camera core itself with EVERY frame, in Movie's two start record sets
(2026-12-23).

  work\\venv\\Scripts\\python.exe -I -B build\\build_startset_a9m3.py            (checks, prints, compares with the files on disk)
  work\\venv\\Scripts\\python.exe -I -B build\\build_startset_a9m3.py --write    (writes the three designs)

Three RAM-word designs in the camera core's RAM (inside the loaded image cpapp-b.bin), the kind of write every kit step makes:
  startset4k_a9m3_v1    test17, control: the 4K list's OWN values (nothing the front end holds changes; shows that the core places them)
  startsetfull_a9m3_v1  test18: the front end at 114 blocks and the two picture records counting in rows of 114 blocks. Goes on fhpd_a9m3_v1 (D5).
  startsetaf_a9m3_v1    test19: the same plus the two 114-row autofocus layouts. Goes on fhaf_a9m3_v1 (Y5).

Facts used, each asserted below (work\\a9m3_startset\\START_SETS.md; the register values and the records come from startset.py and raster114.py there):
 1. Set mode 0x3236dc copies the mode code's 16-byte struct (0x8ea250: table 0xd7e720[code - 0x6e]) to the Movie object 0x13a6694 +0x34..+0x40. Code
    0x6f (Movie) -> struct 0xfcc0c0 = {0xfcc764, 0xfcc770, 0xfcc77c, 0xfcc788}: descriptors {buffer, bytes, records} of its four record sets.
 2. The frame code 0x8da1e4 (every frame) stages set [2] ("sgc pre process", object +0x3c) as the last records of the input half and set [3] ("sgc
    post process", object +0x40) as the last records of the output half, after the driver's own per-frame records. So values placed in front of the two
    sets' own start records are in the front end before its blocks start, in every frame.
 3. Set [1] (object +0x38) is the RELEASE at the end of Movie: it stays stock (kit 0.11 used it by mistake).
 4. The buffer: the image's copy of list 0x0f8266e0 (drive modes 0xb21 / 0xbc1 only; image 0xff2780..), dead after start-up (build_recset_a9m3.checks).
 5. The switch is TWO words, written last: 0xfcc0cc (set [3]) and then 0xfcc0c8 (set [2]). Set mode reads both at the next Movie entry. Both or none: an
    undo takes them back first, in the reverse order (WORDS_UNDO_REVERSE).
 6. A full-height front end needs the sensor side, the picture stage and the autofocus stage to agree on the row count (raster_lint.py, run below on
    exactly the bytes of the design and of the sensor step it goes on). So each full-height design checks that sensor step's bytes in place first.
 7. The values fit full-frame 4K 23.98p (drive mode 0x8c0). The Movie object keeps the mode it last ran in +0x10 and in +0x1c (the first word of its
    parameter block); +0x0c is the running mode, 0 after the release (SetParam 0x3239c4, release 0x8d9d3a; the three dumps taken after Movie on a
    tester's camera). So the step goes in only when the last Movie format was full-frame 4K 23.98p and Movie is not running.
"""
import hashlib
import json
import struct
import sys
from pathlib import Path

MAP = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(MAP / "build"), str(MAP / "work/a9m3_trace"), str(MAP / "work/a9m3_startset")]
import build_recset_a9m3 as R11  # noqa: E402  (kit 0.11's builder: the image, the borrowed list and its checks)
import raster114  # noqa: E402
import raster_lint  # noqa: E402
import startset as SS  # noqa: E402

DES, BASE, X, SHA, u32, img = R11.DES, R11.BASE, R11.X, R11.SHA, R11.u32, R11.img
le = R11.le
AREA, RESERVE = SS.AREA, R11.RESERVE
STRUCT, SW2, SW3, TABLE = SS.STRUCT, SS.SW2, SS.SW3, R11.TABLE
DESC = {1: (0xFCC770, 0xFCC9D4, 0x260, 19), 2: (0xFCC77C, 0xFCCC34, 0xC0, 6), 3: (0xFCC788, 0xFCCCF4, 0xC0, 6)}
REC, LAY = raster114.REC, raster114.LAY
COLMAP, CELL35 = 0x13AECD4, 0x13AD05C                  # the two modes' register-matrix columns; the word with test7's matrix byte
MOVIE_OBJ, LAST_MODE = 0x13A6694, 0x8C0
OBJECT = [(MOVIE_OBJ + 0x0C, 0, "Movie object +0x0c, the running mode: 0 = Movie is not running"),
          (MOVIE_OBJ + 0x10, LAST_MODE, "Movie object +0x10, the mode Movie last ran: full-frame 4K 23.98p"),
          (MOVIE_OBJ + 0x1C, LAST_MODE, "Movie object +0x1c, the last parameter block's mode: full-frame 4K 23.98p")]
# each design's build id: gen_a9m3_write.py puts it in the words header, the library prints it after its first line ('build <id>') and
# a9m3_run.py checks it (STEP_BUILD)
DESIGNS = {
    "startset4k_a9m3_v1": {"variant": "control", "on": None, "layouts": False, "build": "90ee0077e9f8ed5da5fea15ddeaf15b1"},
    "startsetfull_a9m3_v1": {"variant": "both", "on": "fhpd_a9m3_v1", "layouts": False, "build": "6364d6e9595c387c34049a9c5d935ff1"},
    "startsetaf_a9m3_v1": {"variant": "both", "on": "fhaf_a9m3_v1", "layouts": True, "build": "8ee1654abe19388491d5ab0832aab084"}}
# code the designs rely on (guards; also asserted here)
CODE = [(0x323800, "set mode: bl 0x8ea250; ldm r0,{r2,r3,r5,r6}; add r1,r4,#0x34; ..; stm r1!,{r2,r3,r5,r6} (the mode code's four descriptors)", 22,
         "c6f126f590e86c0004f1340149f6c020c0f24b106cc1"),
        (0x8DA2CC, "frame code: ldr r1,[r4,#0x3c]; ldr r2,[r4,#0x5c]; movs r3,#1; ldrd r0,r1,[r1]; bl 0x8d99a6 (stage set [2])", 14, "e16be26d0123d1e90001fff766fb"),
        (0x8DA2E6, "frame code: ldr r1,[r4,#0x3c]; ldr r1,[r1,#8] (records of set [2] for the queue entry)", 4, "e16b8968"),
        (0x8DA310, "frame code: ldr r1,[r4,#0x40]; orr; ldr r0,[r1,#8]; cbz (set [3], skipped only when it has no records)", 10, "216c40ea0506886878b3"),
        (0x8DA31A, "frame code: ldr r2,[r4,#0x5c]; ldrd r0,r1,[r1]; movs r3,#2; movs r5,#2; bl 0x8d99a6 (stage set [3])", 14, "e26dd1e9000102230225fff73ffb"),
        (0x8DA332, "frame code: ldr r1,[r4,#0x40]; ldr r1,[r1,#8] (records of set [3] for the queue entry)", 4, "216c8968"),
        (0x322B56, "staging: the half's staged total + bytes must stay below the staging size [+0x25a8]", 16, None)]


def words(at, old, new):
    """the aligned four-byte words of old -> new that differ"""
    assert at % 4 == 0 and len(old) == len(new) and len(old) % 4 == 0
    return [(at + o, old[o:o + 4], new[o:o + 4]) for o in range(0, len(old), 4) if old[o:o + 4] != new[o:o + 4]]


def sensor_sites(name):
    """{address: new bytes} of the sensor step a design goes on; its stock bytes are the file's"""
    out = {}
    for a, (o, n) in raster114.design_patches(name).items():
        assert img(a, len(o)) == o
        out[a] = n
    return out


def checks():
    R11.checks()                                            # table, struct, set [1], the borrowed list
    assert [u32(STRUCT + 4 * i) for i in range(4)] == [0xFCC764, DESC[1][0], DESC[2][0], DESC[3][0]]
    for i, (d, buf, n, recs) in DESC.items():
        assert (u32(d), u32(d + 4), u32(d + 8)) == (buf, n, recs) and n == 32 * recs
    assert (SS.STOCK2, SS.STOCK3) == ((DESC[2][1], 6), (DESC[3][1], 6)) and AREA == R11.BORROW
    for a, text, n, want in CODE:
        if want:
            assert img(a, n).hex() == want, (hex(a), text, img(a, n).hex())
    for a, _, _ in OBJECT:                                  # zero in the file: the core fills them
        assert img(a, 4) == bytes(4)


def register_check(name, area):
    """read the area back the way the core does: descriptors -> records -> registers"""
    v = SS.values(DESIGNS[name]["variant"])
    d2, d3 = struct.unpack_from("<4I", area, 0), struct.unpack_from("<4I", area, 16)
    got, info = {}, []
    for d, stock, side in ((d2, SS.STOCK2, SS.INPUT), (d3, SS.STOCK3, SS.OUTPUT)):
        buf, n, recs, zero = d
        assert n == 32 * recs and n % 2 == 0 and n < 0x2000 and zero == 0 and AREA + 0x20 <= buf and buf + n <= AREA + len(area)
        raw = area[buf - AREA:buf - AREA + n]
        assert raw[-192:] == img(stock[0], 192), "the set's own six start records are not last"
        for k in range(recs - 6):
            r = raw[32 * k:32 * k + 32]
            vals = struct.unpack_from("<6I", r, 8)
            for j in range(6):
                if r[6] >> j & 1:
                    key = (r[7], r[6] >> 6, r[j])
                    assert key not in got and key[:2] in side and key not in SS.SYNC_GEN, key
                    got[key] = vals[j]
        info.append((recs - 6, 6, hex(buf), n))
    assert got == v, "the records do not carry the wanted values"
    return v, info


def build(name):
    d = DESIGNS[name]
    patch, size = SS.ram(d["variant"])
    area = bytearray(size)
    for a, b in patch.items():
        if AREA <= a < AREA + size:
            area[a - AREA:a - AREA + len(b)] = b
    area = bytes(area)
    assert patch[SW3] == le(AREA + 0x10) and patch[SW2] == le(AREA) and size % 32 == 0 and size + 32 <= RESERVE
    values, info = register_check(name, area)
    sites, same = [], []
    old = img(AREA, size)
    for o in range(0, size, 4):
        if old[o:o + 4] != area[o:o + 4]:
            note = "descriptor of set [%d]'" % (2 if o < 16 else 3) if o < 32 else "records"
            sites.append((AREA + o, old[o:o + 4], area[o:o + 4], note))
        else:
            same.append(AREA + o)
    tables, sensor, lint_patches = {}, {}, {}
    if d["on"]:
        sensor = sensor_sites(d["on"])
        for a, (s, n) in raster114.tables().items():
            if a in REC or d["layouts"]:
                tables[a] = (s, n)
        for a, (s, n) in sorted(tables.items()):
            kind = "picture record" if a in REC else "autofocus layout"
            for at, o4, n4 in words(a, s, n):
                sites.append((at, o4, n4, "%s %#x: rows of 114 blocks" % (kind, a)))
        lint_patches = {**sensor, **{a: n for a, (_, n) in tables.items()}}
        assert not set(tables) & set(sensor), "the design and its sensor step write the same table"
    front = 114 if d["on"] else 96
    facts = raster_lint.facts(lint_patches, front)
    assert not raster_lint.faults(facts), (name, facts, raster_lint.faults(facts))
    if d["on"]:                                             # and the sensor step without this design: what a refusal here would leave behind
        alone = raster_lint.faults(raster_lint.facts(sensor, 96))
        assert alone == ["the sensor sends more blocks than the front end takes"], alone
    sites.append((SW3, le(DESC[3][0]), le(AREA + 0x10), "SWITCH, last but one: struct 0xfcc0c0 word 3 (code 0x6f set [3]) 0xfcc788 -> 0x%x" % (AREA + 0x10)))
    sites.append((SW2, le(DESC[2][0]), le(AREA), "SWITCH, written last: struct 0xfcc0c0 word 2 (code 0x6f set [2]) 0xfcc77c -> 0x%x" % AREA))
    # guards: <= 16 bytes each, none overlapping a site
    guards = []

    def g(a, data, note, src="image"):
        for o in range(0, len(data), 16):
            guards.append((a + o, data[o:o + 16], note, src))

    for a, v, note in OBJECT:                               # first, so that a wrong Movie format is what the step names
        g(a, le(v), note, "movie object")
    g(TABLE, img(TABLE, 8), "mode-code struct table: codes 0x6e, 0x6f")
    g(STRUCT, img(STRUCT, 8), "code 0x6f struct words 0, 1 (sets [0], [1]; [1] is the release and stays stock)")
    g(DESC[2][0], img(DESC[2][0], 24), "code 0x6f stock descriptors of sets [2] and [3]")
    g(DESC[2][1], img(DESC[2][1], 0x180), "code 0x6f stock records of sets [2] and [3] (copied behind the values)")
    for a, text, ln, _ in CODE:
        g(a, img(a, ln), text)
    if d["on"]:
        for a, n in sorted(sensor.items()):
            if a in LAY:                                    # 0x2b0 bytes: its header and its raster fields are enough to know it
                for o, ln in ((0x00, 16), (0xA0, 24)):
                    g(a + o, n[o:o + ln], "sensor step %s in place: layout %#x +%#x" % (d["on"], a, o), "design " + d["on"])
            else:
                g(a, n, "sensor step %s in place" % d["on"], "design " + d["on"])
        g(CELL35, img(CELL35, 4), "register matrix row 20, column 7: 0x80 (test7's cell is stock)")
    else:
        g(COLMAP, img(COLMAP, 8), "register-matrix columns of 0x820 / 0x8c0: stock, no sensor step in place")
    g(AREA - 32, img(AREA - 32, 32), "the 32 bytes before the borrowed list image")
    i = 0
    while i < len(same):                                    # words of the area that already hold the new bytes
        j = i
        while j + 1 < len(same) and same[j + 1] == same[j] + 4 and same[j + 1] - same[i] < 16:
            j += 1
        g(same[i], img(same[i], same[j] + 4 - same[i]), "a word of the area that already holds the new bytes")
        i = j + 1
    g(AREA + size, img(AREA + size, 32), "the borrowed list image after the area (untouched)")
    at = [s[0] for s in sites]
    assert len(at) == len(set(at)) and at[-2:] == [SW3, SW2] and all(o != n and len(o) == len(n) == 4 and img(a, 4) == o for a, o, n, _ in sites)
    for ga, gb, _, src in guards:
        assert 0 < len(gb) <= 16 and not any(ga < sa + 4 and sa < ga + len(gb) for sa in at), hex(ga)
        assert (src != "image") or gb == img(ga, len(gb)), hex(ga)
    return {"values": values, "info": info, "size": size, "sites": sites, "guards": guards, "facts": facts, "tables": tables}


def design(name):
    d, b = DESIGNS[name], build(name)
    stock, _ = SS.dfe_lists.regmap(LAST_MODE)
    about = ("A9 III 4.00, Movie (mode code 0x6f): the camera core places %d + %d extra front-end records itself with EVERY frame, in Movie's two start "
             "sets ([2] 'sgc pre process', [3] 'sgc post process'), in front of the six stock start records of each. Area = the dead start-up image copy of "
             "list 0x0f8266e0 (drive modes 0xb21 / 0xbc1): two descriptors at %#x / %#x and the records, %#x bytes; switch = struct 0xfcc0c0 words 3 and 2, "
             "written last. Set [1] (the release) stays stock. Nothing in the front end's memory, window or bank register is written by the kit. RAM only: the "
             "power switch undoes it. Full-frame 4K 23.98p only: the step refuses unless that is what Movie last ran. "
             % (b["info"][0][0], b["info"][1][0], AREA, AREA + 0x10, b["size"]))
    about += {"startset4k_a9m3_v1": "Control: the extra records carry the 4K list's own values for the 91 registers a full-height frame changes.",
              "startsetfull_a9m3_v1": "The extra records carry the front end's values for 114 blocks (91 static, 6 the driver sends with every frame), and the two picture "
                                      "records count in rows of 114 blocks with the stock window. Goes on test6's sensor step fhpd_a9m3_v1, checked in place.",
              "startsetaf_a9m3_v1": "As startsetfull_a9m3_v1, plus the two autofocus layouts for 114 rows. Goes on the sensor step fhaf_a9m3_v1, checked in place."}[name]
    lo, hi = min(s[0] for s in b["sites"] if AREA <= s[0] < AREA + b["size"]), max(s[0] for s in b["sites"] if AREA <= s[0] < AREA + b["size"]) + 4
    ranges = [(lo, hi)] + [(a, a + len(s)) for a, (s, _) in sorted(b["tables"].items())]
    inside = lambda a, n: any(p <= a and a + n <= q for p, q in ranges + [(SW2, SW3 + 4)])
    assert all(inside(s[0], 4) for s in b["sites"])
    gonly = sorted({(a, a + len(x)) for a, x, _, _ in b["guards"] if not inside(a, len(x))})
    out = {"build": "a9m3_400", "kind": "ram_words", "design": name, "build_id": d["build"], "artifact_sha256": SHA, "about": about,
           "generated_by": "build/build_startset_a9m3.py", "goes_on": d["on"],
           "status": "built from the firmware file and emulated; never run on a camera",
           "order": "sites in this order: the area, the tables, then the two switch words LAST (readcheck.c pass 2 writes in list order); an undo takes "
                    "the switch words first (WORDS_UNDO_REVERSE)",
           "records": {"set2": {"extra": b["info"][0][0], "stock": 6, "buffer": b["info"][0][2], "bytes": b["info"][0][3], "descriptor": hex(AREA)},
                       "set3": {"extra": b["info"][1][0], "stock": 6, "buffer": b["info"][1][2], "bytes": b["info"][1][3], "descriptor": hex(AREA + 0x10)},
                       "area": [hex(AREA), hex(AREA + b["size"])],
                       "registers": [{"reg": "%02x.%d:%02x" % k, "stock_4k": "%08x" % stock[k] if k in stock else "per frame", "value": "%08x" % v}
                                     for k, v in sorted(b["values"].items())]},
           "row_count_check": {k: v for k, v in b["facts"].items()},
           "sites": [{"ram_address": hex(a), "old": o.hex(), "new": n.hex(), "note": t} for a, o, n, t in b["sites"]],
           "guards": [{"ram_address": hex(a), "bytes": x.hex(), "note": t, **({"source": s} if s != "image" else {})} for a, x, t, s in b["guards"]],
           "word_regions": {"SITES": [[hex(p), hex(q)] for p, q in ranges], "SWITCH": [hex(SW2), hex(SW3 + 4)],
                            "guard_only": [[hex(p), hex(q)] for p, q in gonly]},
           "not_shown": ["what the front end's hardware does with the values, the sensor link and real timing", "anything on a camera"]}
    return out, b


def main():
    checks()
    print("checks: struct 0xfcc0c0 -> sets [0]..[3]; frame code stages sets [2] and [3]; the area %#x.. is dead start-up data (%#x bytes reserved)" % (AREA, RESERVE))
    for name in DESIGNS:
        d, b = design(name)
        text = json.dumps(d, indent=1) + "\n"
        out = DES / (name + ".json")
        by = {}
        for s in d["sites"]:
            k = s["note"].split(":")[0].split(" of ")[0]
            by[k] = by.get(k, 0) + 1
        print("%s: %d registers in %d + %d records, area %#x bytes, %d sites %s, %d guards (%d bytes); rows %s; SHA-256 %s"
              % (name, len(b["values"]), b["info"][0][0], b["info"][1][0], b["size"], len(d["sites"]), by, len(d["guards"]),
                 sum(len(g["bytes"]) // 2 for g in d["guards"]), {k: b["facts"][k] for k in ("sensor", "front", "last", "pic", "af")},
                 hashlib.sha256(text.encode()).hexdigest()))
        if "--write" in sys.argv:
            out.write_text(text, encoding="utf8", newline="\n")
            print("  written", out)
        else:
            print("  IDENTICAL" if out.is_file() and out.read_text(encoding="utf8") == text else "  differs from the file on disk (use --write)")


if __name__ == "__main__":
    main()
