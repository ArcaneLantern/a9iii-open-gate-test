# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
"""A9 III 4.00: the picture stage for the WHOLE full-height read-out, on top of kit 0.12's front-end values (test18).  Works in memory only.

test18 (2026-12-23, ran) sends 114 blocks: raster rows 0..113 = autofocus plane, 114..4217 = picture (4 dummy, 26 optical black, 12, margin 30, 3996 active,
margin 30, 6).  Its picture stage still cuts the stock window, 3,396 rows from record row 44.  Here the window starts 12 rows above the active rows, as in every stock
mode (record row 26 + 12 + 30 - 12 = 56), and takes ROWS rows.  Front-end picture row 4056 (counted from the first dummy row) is partly overwritten in every
second frame (../a9m3_startset/timeline.py), so the last row allowed is 4055 = record row 4051: ROWS = 3996, crop 12, 12, 6018 x 3972.

The records come from build/build_og_a9m3.py's row model and planner (fitted on four stock pairs), then the 20 fields that count in raster rows are set by
../a9m3_trace/raster_fields.py's rules (proven on eight stock pairs).  First the model reproduces ogstage_a9m3_v1 (4,020 rows, kit 0.5) byte for byte: the proof
that it is used the way the builder uses it.

  tall.py [--rows N] [--fields]      (read-only)"""
import contextlib
import io
import json
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAP = HERE.parents[1]
sys.path[:0] = [str(MAP / "build"), str(HERE.parent / "a9m3_trace"), str(HERE.parent / "a9m3_startset")]
_argv, sys.argv = sys.argv, [sys.argv[0], "--stock-pd", "--tall-stage"]        # the builder reads its switches when it is loaded
import build_og_a9m3 as OG  # noqa: E402
sys.argv = _argv
import raster_fields as RF  # noqa: E402

REC = (0xDFBDE0, 0xDFC998)
BLOCKS, V, DUMMY, FIRST = 114, 114 * 37, 4, 56
LAST_ROW = 4055                                              # last front-end picture row that no later frame touches too early
ROWS = LAST_ROW - DUMMY - FIRST + 1
u16 = OG.u16


def model():
    """the builder's row model and terms, as its main() makes them"""
    M = OG.F.Model(OG.A)
    rules, _, gx, _, _, several = OG.fit_rules(M, OG.FAMILY)
    base = OG.pair(OG.PAIRS["A"])
    return M, rules, gx, several, base


def terms(base, rows, idx, src):
    g = OG.geom_of(base, 0x8C0)
    g.update({"H": rows, "act": rows - 24, "first": 12, "band": OG.GEO_FULL_BAND, "s": 0, "p": OG.P_NEW, "pb": OG.Fr(OG.P_NEW, 6) + 1})
    OG.with_sums(g)
    return g, OG.stage_terms(g, idx, src)


def pair(rows, raster=True, _c={}):
    """({'L': bytes, 'R': bytes}, base pair) for a window of `rows` rows from record row 56"""
    if "m" not in _c:
        with contextlib.redirect_stdout(io.StringIO()):
            _c["i"] = OG.check_sensor_facts()
            _c["m"] = model()
    M, rules, gx, several, base = _c["m"]
    idx, src, _ = _c["i"]
    g_new, g_rec = terms(base, rows, idx, src)
    cross = OG.a7iv_cross_check(rules, base, gx["A"], g_new, several)
    assert all(not cross[k][h] for k in ("a7iv_only", "differ") for h in "LR"), "the A7 IV's own row model disagrees"
    kept = {h: {o: r for o, r in rules[h].items() if o in set(cross["a7iv_fields"][h])} for h in "LR"}
    rec, _ = OG.build_pair(M, kept, base, gx["A"], g_rec, (6042, rows), (12, 12, 6018, rows - 24), OG.STOCK_OUT)
    out = {}
    for h in "LR":
        r = bytearray(rec[h])
        if raster:
            for o, v in RF.wanted(bytes(r), BLOCKS, V, DUMMY).items():
                struct.pack_into("<H", r, o, v)
        out[h] = bytes(r)
    lint, _ = OG.LINT.lint_design_records(out["L"], out["R"])
    out["lint"] = {k: d for k, (ok, d) in lint.items() if not ok}
    out["lint_n"] = len(lint)
    return out, base


def design_records(name):
    d = json.loads((MAP / "modding/designs" / (name + ".json")).read_text(encoding="utf8"))
    return {int(p["addr"], 16): bytes.fromhex(p["new"]) for p in d["patches"] if int(p["addr"], 16) in REC}


if __name__ == "__main__":
    rows = int(sys.argv[sys.argv.index("--rows") + 1]) if "--rows" in sys.argv else ROWS
    old, base = pair(4020, raster=False)
    want = design_records("ogstage_a9m3_v1")
    print("the model reproduces ogstage_a9m3_v1 (4,020 rows):", all(old[h] == want[a] for h, a in zip("LR", REC)))
    new, _ = pair(rows)
    for h, a in zip("LR", REC):
        r = new[h]
        k = OG.LINT.lrc(r)
        w = RF.wanted(r, BLOCKS, V, DUMMY)
        n = sum(r[o:o + 2] != base[h][o:o + 2] for o in range(0, len(r), 2))
        print("%s %#x: window from record row %d, %d rows (last one = front-end row %d); header +6 %d; first scaler %s -> %s step %s start %s; %d of 1500 fields differ from stock; raster fields right: %s"
              % (h, a, u16(r, 0xA), u16(r, 0xE), u16(r, 0xA) + u16(r, 0xE) - 1 + DUMMY, u16(r, 6), k["in"], k["out"], k["step"], k["start"], n, all(u16(r, o) == v for o, v in w.items())))
    print("record lint: %d rules, broken: %s" % (new["lint_n"], new["lint"] or "none"))
    if "--fields" in sys.argv:
        for h in "LR":
            print(h, " ".join("+%#x:%d->%d" % (o, u16(base[h], o), u16(new[h], o)) for o in range(0, 3000, 2) if base[h][o:o + 2] != new[h][o:o + 2]))
