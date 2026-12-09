# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
"""The A9 III 4.00 DFE list step in the form a kit can send safely: dfelist_a9m3_v2 = dfelist_a9m3_v1's words in the IMAGE's copy only
(kit 0.5, 2026-12-06).

  work\\venv\\Scripts\\python.exe -I -B build\\build_dfelist_img_a9m3.py [--write]

dfelist_a9m3_v1 (build/build_dfelist_a9m3.py) lists each of its 83 words twice: at the camera core's window onto the DFE's memory and at
the image's copy of the lists (cpapp-b.bin 0xfe0a40..). work/a9m3_trace/DFE_WINDOW.md then found:
  - the window 0xe3008000..0xe3010000 shows one of the DFE's banks, chosen by register 0xe3000470; only the start-up link list
    (0x13a70d0, run once by Init_DFE in the camera core's start task) ever selects the 4K list's bank 0x0f810000, and it leaves the
    window on 0x0f828000; every run-time list selects other banks, with no lock. So a write through the window would never find the 4K
    list, and setting the register by hand could race a run-time list into another bank: not done;
  - the only way the list reaches the DFE is Init_DFE's copy from the image. Whether that copy runs again after the camera's power
    switch (a suspend, or a new start of the camera core from memory that keeps the image) is not known on the A9 III.
So this design keeps only the image-copy words and guards: ordinary coprocessor RAM inside the loaded image, the kind of write every kit
step makes. Its effect needs the start-up copy to run again (kit 0.5's test8 / test9 ask for a power-switch cycle and the closing dump
shows whether the patch survived and whether the camera core started anew). Without that it changes nothing the DFE uses.
Every word and guard is asserted against cpapp-b.bin; the derivation of the values is dfelist_a9m3_v1's (unchanged).
"""
import hashlib
import json
import sys
from pathlib import Path

MAP = Path(__file__).resolve().parents[1]
DES = MAP / "modding/designs"
CP = MAP / "work/extracted/a9m3_400/0700_part_image/dev/nflasha8/cpapp-b.bin"
BASE = 0x108000
WIN = (0xE3008000, 0xE3010000)


def build():
    img = CP.read_bytes()
    end = BASE + len(img)
    v1 = json.loads((DES / "dfelist_a9m3_v1.json").read_text(encoding="utf8"))
    assert v1["artifact_sha256"] == hashlib.sha256(img).hexdigest()
    sites = [x for x in v1["sites"] if BASE <= int(x["ram_address"], 16) < end]
    window = [x for x in v1["sites"] if WIN[0] <= int(x["ram_address"], 16) < WIN[1]]
    assert len(sites) == len(window) == len(v1["sites"]) // 2 == 83, (len(sites), len(window))
    for x in sites:
        a = int(x["ram_address"], 16)
        assert a % 4 == 0 and img[a - BASE:a - BASE + 4] == bytes.fromhex(x["old"]) and x["old"] != x["new"] and x["note"].endswith("(image)")
    # every window word has its image twin with the same bytes
    pair = {x["note"].replace(" (window)", ""): (x["old"], x["new"]) for x in window}
    assert all(pair[x["note"].replace(" (image)", "")] == (x["old"], x["new"]) for x in sites)
    guards = [g for g in v1["guards"] if BASE <= int(g["ram_address"], 16) < end]
    for g in guards:
        a, b = int(g["ram_address"], 16), bytes.fromhex(g["bytes"])
        assert img[a - BASE:a - BASE + len(b)] == b and 0 < len(b) <= 16
    assert any(int(g["ram_address"], 16) == 0xFD3FCC for g in guards), "the 4K list's table entry is a guard"
    lo = min(int(x["ram_address"], 16) for x in sites)
    hi = max(int(x["ram_address"], 16) for x in sites) + 4
    gonly = sorted({(int(g["ram_address"], 16), int(g["ram_address"], 16) + len(g["bytes"]) // 2) for g in guards
                    if not (lo <= int(g["ram_address"], 16) and int(g["ram_address"], 16) + len(g["bytes"]) // 2 <= hi)})
    d = {"build": "a9m3_400", "kind": "ram_words", "design": "dfelist_a9m3_v2", "artifact_sha256": v1["artifact_sha256"],
         "about": "Kit 0.5 test8 / test9: dfelist_a9m3_v1's 83 words of the 4K modes' DFE register list (height fields for column 7's "
                  "full-height stream, and a2.0:ad 00020800) in the IMAGE's copy only (cpapp-b.bin 0xfe0a40.., the bytes Init_DFE copies "
                  "into the DFE's bank 0x0f810000 at the camera core's start). Nothing in the DFE's own memory or registers is written "
                  "(work/a9m3_trace/DFE_WINDOW.md). It acts only if that start-up copy runs again: kit 0.5 asks for a power-switch cycle.",
         "derived_from": {"design": "dfelist_a9m3_v1", "sha256": hashlib.sha256((DES / "dfelist_a9m3_v1.json").read_bytes()).hexdigest()},
         "sites": [{k: x[k] for k in ("ram_address", "old", "new", "note")} for x in sites],
         "guards": [{k: g[k] for k in ("ram_address", "bytes", "note")} for g in guards],
         "word_regions": {"SITES": [hex(lo), hex(hi)], "guard_only": [[hex(a), hex(b)] for a, b in gonly]}}
    return d


def main():
    d = build()
    text = json.dumps(d, indent=1) + "\n"
    out = DES / "dfelist_a9m3_v2.json"
    print("dfelist_a9m3_v2: %d words, %d guards, sites %s..%s; SHA-256 %s" % (len(d["sites"]), len(d["guards"]), *d["word_regions"]["SITES"],
                                                                               hashlib.sha256(text.encode()).hexdigest()))
    if "--write" in sys.argv:
        out.write_text(text, encoding="utf8", newline="\n")
        print("written", out)
    else:
        print("IDENTICAL" if out.is_file() and out.read_text(encoding="utf8") == text else "DIFFERS from the file on disk (use --write)")


if __name__ == "__main__":
    main()
