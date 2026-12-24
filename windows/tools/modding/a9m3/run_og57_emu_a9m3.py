# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
"""A9 III 4.00 (ILCE-9M3): function-level emulation of the 5760x3840 encoder-side designs (kit 0.14, 2026-12-24), stock against changed, in the A9 III's
own av-cam.bin and libmpr.so. The changes are applied in emulated memory only.

  ogfile57r300m1_a9m3_v4 / _v3   (build/build_og57.py --build a9m3_400 --rate300 --m1all [--meta]): 300 Mbps on the 100M settings, M = 1 (no B pictures)
                                 in every descriptor, the HEVC edit list at 0; v4 also makes the MP4 headers say 5760x3840

The checks are build/run_og57_emu_fx30.py's own (check()), with the A9 III's functions and tables as build/run_ogfile_emu_a9m3.py found and asserted them
(find_functions(): the A7 IV's whole bodies). The edit-list site is emulated by build/emu_elst_site_v3.py --build a9m3_400; the MP4 size sites for every
request by build/emu_mp4_meta.py --build a9m3_400 --both.

Run:  work\\venv\\Scripts\\python.exe -B build\\run_og57_emu_a9m3.py     writes evidence/a9m3/encoder/og57_emu_a9m3.json; exits 1 if a check fails
Nothing was run on a camera.
"""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "build"))
import run_og57_emu_fx30 as G  # noqa: E402
import run_ogfile_emu_a9m3 as A  # noqa: E402  (after G: it points the shared codec-memory tables at the A9 III's)
import locate_file  # noqa: E402

BUILD, DEST = "a9m3_400", ROOT / "evidence/a9m3/encoder/og57_emu_a9m3.json"
G.BUILD, G.BODY, G.OTHER_ROWS, G.V, G.D = BUILD, "A9 III", (4, 9, 10, 11), A.V, A.D            # g_videoParamComb has 12 rows here
G.F = SimpleNamespace(pokes=A.E.pokes, COMB=A.COMB, FN=A.FN, NDESC=A.NDESC, DESC=A.DESC, UNIT_TABLE=A.UNIT, PROFILES=A.PROFILES, AvCam=lambda img, fn: A.Cam(img))


def main():
    av = locate_file.locate(BUILD, "av-cam.bin").read_bytes()
    lm = locate_file.locate(BUILD, "libmpr.so").read_bytes()
    A.find_functions(locate_file.locate("a7iv_602", "av-cam.bin").read_bytes(), av)
    assert locate_file.locate(BUILD, "vcd_firmware_imola2.bin").read_bytes() == locate_file.locate("a7iv_602", "vcd_firmware_imola2.bin").read_bytes()
    cfg = A.V.parse_dmmcfg.Config(A.V.parse_dmmcfg.find_file(BUILD, "setting"), BUILD)

    def size_of(i):
        units = [u for kk in cfg.id_json(i).get("keys", []) for u in kk["units"]] if i else []
        return max(u["size_bytes"] for u in units) if units else None

    out, bad = {"about": "A9 III 4.00: function-level emulation of the 5760x3840 encoder-side designs, stock against changed, in the A9 III's own av-cam.bin and "
                         "libmpr.so (build/run_og57_emu_a9m3.py). The requests are built from the descriptors' own fields, not from a traced caller. Nothing was "
                         "run on a camera.", "designs": []}, []
    for name in ("ogfile57r300m1_a9m3_v4", "ogfile57r300m1_a9m3_v3"):
        r = G.check(name, av, lm, size_of)
        out["designs"].append(r)
        print("==", name)
        for k, v in r["checks"].items():
            print("   %s  %s" % ("PASS" if v else "FAIL", k))
            bad += [] if v else [f"{name}: {k}"]
        print("   codec memory: largest need", r["codec_memory"]["largest_need"], "blocks", r["codec_memory"]["row_3"])
    DEST.write_text(json.dumps(out, indent=1) + "\n", encoding="utf8", newline="\n")
    print("ALL CHECKS PASS (%d)" % sum(len(r["checks"]) for r in out["designs"]) if not bad else "FAILED: " + "; ".join(bad))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
