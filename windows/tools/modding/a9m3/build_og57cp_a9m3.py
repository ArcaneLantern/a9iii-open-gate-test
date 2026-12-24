# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
"""A9 III 4.00 (a9m3_400), kit 0.14: the camera core hands the encoder 5760 x 3840 pictures: design og57cp_a9m3_v1 (2026-12-24).

  work\\venv\\Scripts\\python.exe -I -B build\\build_og57cp_a9m3.py            (checks, prints, compares with the file on disk)
  work\\venv\\Scripts\\python.exe -I -B build\\build_og57cp_a9m3.py --write    (writes modding/designs/og57cp_a9m3_v1.json)

Goes after startset57_a9m3_v1 (or startset57af_a9m3_v1), whose first scaler makes a 5824 x 3840 picture. Five words, all in the camera core's RAM (the power
switch undoes them), the size last. The same change as the A7 IV's og57cp_v4, in the form this body needs:

 1. + 2. The six output planes (5760 x 3840 at 1.25 bytes a pixel = 27,648,000 bytes) need a bigger memory unit than the 4K's (id 0x2d9, 13,271,040 bytes).
    The A7 IV had to add id 0x43f; the A9 III has it (key 0x580, 53,084,160 bytes), and Sony's own 8192 x 4320 and 7680 x 4320 rows of the same size table
    name it. Six of them only open, in every order and beside the live view's buffers, when at most ONE of the two 0x2ab blocks and at most TWO 0x39 blocks
    are cut for them: layout 0x40's limit 2 -> 1, layout 0x43's limit 1 -> 2 (build/emu_dmm_og57_a9m3.py runs the firmware's own allocator).
 3. A picture this wide needs four scaler units. The rule 0x51319c answers four for a movie of size class 2 or 3 when one instruction in it changes
    (cmp r4, #3 -> cmp r4, r4, as on the A7C II and the A6700); build/check_split_rule.py's test runs the rule for all 2,400 inputs. The saved
    unit-count byte 0x1b03058 (item 0x30072), which the first A7 IV steps used, is NOT written: the camera keeps it.
 4. + 5. The movie size table's row for 4K output (0x1b02e6c, size class 3): 3840 x 2160, id 0x2d9 -> 5760 x 3840, id 0x43f.
Its guards also want the 5.7K picture records and the start sets' two switch words in place (startset57 and startset57af write the same bytes there), so
on any other state, the squeezed one (startsettall) included, nothing is written.
Not here: the encoder and the file (ogfile57r300m1_a9m3_v4) and the rear panel (lcdfill_a9m3_v1).
"""
import contextlib
import hashlib
import io
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "build"))
import check_split_rule as CS  # noqa: E402
import emu_dmm_server as E  # noqa: E402
import emu_size_table  # noqa: E402
import locate_file  # noqa: E402
import parse_dmmcfg as P  # noqa: E402

BUILD, BASE, NAME, BUILD_ID = "a9m3_400", 0x108000, "og57cp_a9m3_v1", "bc74931d30b3669e53950c70196b0676"
X = locate_file.locate(BUILD, "cpapp-b.bin").read_bytes()
SHA = hashlib.sha256(X).hexdigest()
le = lambda v: struct.pack("<I", v)
img = lambda a, n: X[a - BASE:a - BASE + n]
RULE, RULE_WORD, RULE_OLD, RULE_NEW, SAVED_BYTE = 0x51319C, 0x5131EC, "0421032c", "0421a442", 0x1B03058
READER, TABLE_BASE, ROW = 0x529276, 0x1B02DA0, 0x1B02E6C
OUT, PLANE_OLD, PLANE_NEW, KEY, UNIT = (5760, 3840), 0x2D9, 0x43F, 0x580, 53_084_160
MOVIE = [(0x13A66A0, 0, "Movie object: running mode 0 = Movie is not running"), (0x13A66A4, 0x8C0, "Movie object: the mode Movie last ran, full-frame 4K 23.98p"),
         (0x13A66B0, 0x8C0, "Movie object: the last parameter block's mode, full-frame 4K 23.98p")]


def rule_check():
    """check_split_rule.py's own test on this body: (what it reports)"""
    target = CS.bl_target(X, next(a for a in range(RULE, RULE + 0xC8, 2) if X[a - BASE + 1] & 0xF8 == 0xF0 and X[a - BASE + 3] & 0xD0 == 0xD0))
    CS.STEPS = [(NAME, None, BUILD, SAVED_BYTE, RULE, RULE_WORD, RULE_OLD, RULE_NEW)]
    CS.MORE = {BUILD: (target, None, READER, TABLE_BASE, ROW)}
    argv, sys.argv, buf = sys.argv, sys.argv[:1], io.StringIO()
    with contextlib.redirect_stdout(buf):
        CS.main()
    sys.argv = argv
    line = buf.getvalue().splitlines()
    assert line[-1] == "ALL PASS: 1 bodies" and img(RULE_WORD, 4).hex() == RULE_OLD
    return eval(line[0].split(" ", 1)[1], {"__builtins__": {}})                     # the printed dict of plain values


def allocator():
    """the start-up copies of the memory table, from the firmware's own set-up: sites and guards of the two limits and of id 0x43f"""
    E.use_build(BUILD)
    cfg = P.Config(P.find_file(BUILD), build=BUILD)
    s = E.Server(cfg.data, cfg)
    assert s.init() == 0 and not s.ram_copy_equals_file()
    rd = lambda a, n: bytes(s.uc.mem_read(a, n))
    R, sites, guards = P.RAM[BUILD], [], []
    for gid, old, new in ((0x40, 2, 1), (0x43, 1, 2)):
        g = next(g for g in cfg.groups if g["gid"] == gid)
        a = R["group_records"] + g["index"] * 0x50
        limits = rd(a + 0x10, 64)
        assert limits == bytes([old]) + bytes(63) and [u["key"] for u in g["units"]] == [KEY] * 2 and all(u["size"] == UNIT for u in g["units"])
        sites.append((a + 0x10, limits[:4], bytes([new, 0, 0, 0]), "memory layout %#x: at most %d block(s) at a time, was %d" % (gid, new, old)))
        guards.append((a + 4, rd(a + 4, 12), "memory layout %#x: its record (id, block key %#x)" % (gid, g["parent"])))
        guards.append((a + 0x14, limits[4:20], "memory layout %#x: the limits of the other scenes" % gid))
        for u in g["units"]:
            r = R["unit_records"] + u["seq"] * 0x14
            assert struct.unpack("<2I", rd(r + 8, 8)) == (KEY, UNIT)
            guards.append((r + 8, rd(r + 8, 8), "a unit of layout %#x: key %#x, %d bytes" % (gid, KEY, UNIT)))
    n = next(k for k, r in enumerate(cfg.ids) if r["id"] == PLANE_NEW)
    row = rd(R["id_rows"] + 8 * n, 8)
    keys = struct.unpack("<I", row[4:])[0]
    assert struct.unpack("<I", row[:4])[0] == PLANE_NEW and rd(keys, 8) == le(KEY) + b"\xff" * 4
    guards += [(R["id_rows"] + 8 * n, row, "memory id %#x: its row" % PLANE_NEW), (keys, rd(keys, 8), "memory id %#x: its key list" % PLANE_NEW)]
    return sites, guards


def stage_guards():
    """16 bytes of each picture record that only the 5.7K start-set steps write, and the two switch words: [(address, bytes, note)]"""
    load = lambda n: {int(s["ram_address"], 16): bytes.fromhex(s["new"]) for s in json.loads((ROOT / "modding/designs" / (n + ".json")).read_text(encoding="utf8"))["sites"]}
    big, bigaf, tall = (load(n) for n in ("startset57_a9m3_v1", "startset57af_a9m3_v1", "startsettall_a9m3_v1"))
    out = []
    for at, side in ((0xDFBDE0, "left"), (0xDFC998, "right")):
        assert all(bigaf.get(a) == big[a] for a in big if at <= a < at + 3000)
        own = [a for a in big if at <= a < at + 3000 and big[a] != tall.get(a, img(a, 4))]
        k = max(range(at & ~15, at + 3000, 16), key=lambda b: (sum(b <= a < b + 16 for a in own), -b))
        assert sum(k <= a < k + 16 for a in own) >= 2
        out.append((k, b"".join(big.get(a, img(a, 4)) for a in range(k, k + 16, 4)), "the 5.7K %s picture record (startset57 / startset57af) is in place" % side))
    assert all(big[a] == bigaf[a] == tall[a] != img(a, 4) for a in (0xFCC0C8, 0xFCC0CC))
    return out + [(0xFCC0C8, big[0xFCC0C8] + big[0xFCC0CC], "the start sets are switched on")]


def build():
    rule = rule_check()
    sites, guards = allocator()
    t, rows, _ = emu_size_table.table(BUILD)
    k = (ROW - t) // 8
    assert rows[k] == (3840, 2160, PLANE_OLD) and rows[k - 1] == (3840, 2160, 0x43E) and (ROW - t) % 8 == 0
    assert [r for r in rows if r[2] == PLANE_NEW][:1] == [(8192, 4320, PLANE_NEW)], "Sony's own rows with this id"
    big = max(int(w * h * 1.25) for w, h, i in rows if i == PLANE_NEW)
    assert OUT[0] * OUT[1] * 5 // 4 <= big <= UNIT and OUT[0] % 32 == 0
    sites.append((RULE_WORD, bytes.fromhex(RULE_OLD), bytes.fromhex(RULE_NEW), "split rule %#x: cmp r4, #3 -> cmp r4, r4: a movie of size class 2 or 3 runs on four scaler units" % RULE))
    sites.append((ROW + 4, le(PLANE_OLD), le(PLANE_NEW), "movie size table, 4K output row: the planes' memory id"))
    sites.append((ROW, struct.pack("<HH", 3840, 2160), struct.pack("<HH", *OUT), "movie size table, 4K output row: 3840 x 2160 -> %d x %d, written last" % OUT))
    guards = [(a, le(v), n, "movie object") for a, v, n in MOVIE] + [(a, b, n, "start-up code") for a, b, n in guards]
    for a, n in ((RULE_WORD - 16, 16), (RULE_WORD + 4, 16), (RULE_WORD + 20, 16)):
        guards.append((a, img(a, n), "split rule %#x around the instruction" % RULE, "image"))
    guards += [(a, b, t, "design startset57_a9m3_v1") for a, b, t in stage_guards()]
    for a, r in ((ROW - 8, rows[k - 1]), (ROW + 8, rows[k + 1])):
        guards.append((a, struct.pack("<HHI", *r), "movie size table: the row %s" % ("before" if a < ROW else "after"), "start-up code"))
    at = {a + j for a, _, _, _ in sites for j in range(4)}
    assert all(a % 4 == 0 and o != n and len(o) == len(n) == 4 for a, o, n, _ in sites) and len(at) == 4 * len(sites)
    assert all(0 < len(b) <= 16 and not at & set(range(a, a + len(b))) for a, b, _, _ in guards)
    assert all(img(a, 4) == o for a, o, _, _ in sites if a < BASE + len(X)) and SAVED_BYTE not in at
    return {"build": BUILD, "kind": "ram_words", "design": NAME, "build_id": BUILD_ID, "artifact_sha256": SHA,
            "about": "A9 III 4.00: 5760 x 3840 output planes from the camera core for the full-frame 4K movie format: two limits of the memory table (six units of id 0x43f beside "
                     "the live view), one instruction of the split rule (four scaler units), the plane id and, last, the output size. RAM only: the power switch undoes it. "
                     "Goes after the 5.7K start-set step; the 5760 x 3840 encoder step belongs to it. The saved unit-count byte is not touched.",
            "generated_by": "build/build_og57cp_a9m3.py", "goes_on": "startset57_a9m3_v1 or startset57af_a9m3_v1",
            "status": "built from the firmware file and emulated; never run on a camera",
            "order": "sites in this order, the output size last; an undo takes them in reverse (WORDS_UNDO_REVERSE)",
            "split_rule": rule, "saved_byte_not_written": hex(SAVED_BYTE),
            "sites": [{"ram_address": hex(a), "old": o.hex(), "new": n.hex(), "note": t} for a, o, n, t in sites],
            "guards": [{"ram_address": hex(a), "bytes": b.hex(), "note": t, **({"source": s} if s != "image" else {})} for a, b, t, s in guards],
            "word_regions": {"SITES": [[hex(a), hex(a + 4)] for a, _, _, _ in sites[:3]] + [[hex(ROW), hex(ROW + 8)]],
                             "guard_only": [[hex(a), hex(a + len(b))] for a, b, _, _ in guards]},
            "not_shown": ["ids 0x1b9, 0x2ef, 0x425 and 0x45d (and the big 0x1df / 0x615) no longer open beside the planes; what opens them in Movie is not known",
                          "the spare 4K picture (saved item 0x300AF, bit 0 of byte 0x1b77c7a): were it switched on, only five planes would open", "anything on a camera"]}


if __name__ == "__main__":
    d = build()
    text = json.dumps(d, indent=1) + "\n"
    path = ROOT / "modding/designs" / (NAME + ".json")
    for s in d["sites"]:
        print("  ", s["ram_address"], s["old"], "->", s["new"], s["note"])
    print("%s: %d sites, %d guards; split rule: %s" % (NAME, len(d["sites"]), len(d["guards"]), {k: v for k, v in d["split_rule"].items() if k != "step"}))
    if "--write" in sys.argv:
        path.write_text(text, encoding="utf8", newline="\n")
        print("written", path.name, hashlib.sha256(text.encode()).hexdigest())
    else:
        print("IDENTICAL" if path.is_file() and path.read_text(encoding="utf8") == text else "differs from the file on disk (use --write)")
