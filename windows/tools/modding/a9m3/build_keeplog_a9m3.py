# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
r"""A9 III 4.00 (a9m3_400): keeplog_a9m3_v1, one coprocessor RAM word that stops the camera core's two forced exceptions, so that the
camera does not restart when a test step's mode is refused and the core's text log survives for the closing dump (A9 III port, kit 0.4,
2026-12-06; work/a9m3_trace/LOG_FILTER.md Q3, modding/A9M3_PORT.md section 13).

  C:/Python313/python.exe -B build/build_keeplog_a9m3.py            checks the code against cpapp-b.bin and prints the design
  C:/Python313/python.exe -B build/build_keeplog_a9m3.py --write    also writes modding/designs/keeplog_a9m3_v1.json (+ _pokes_ram.txt)

THE WRITE. Byte 0x1b03136 = debug block 0x1b03048 + 0xee, 0x00 -> 0x40 (the aligned word 0x1b03134: 00 00 00 00 -> 00 00 40 00).
  - S-Ele Refresh 0x511104: `ldrb.w r0,[0x1b03048 + 0xee]` at 0x511134; `lsls r0,r0,#0x19; bmi 0x51118c` at 0x511168 / 0x51116e: with bit
    6 set the `>= 11 refreshes` test, the line `FW: S-Ele Refresh ng force exception` and the forced exception `str r0,[r0]` at 0x51118a
    are skipped; the refresh itself still runs (0x51118c on) and logs, as stock does for its first ten.
  - WatchDogTimer 0x4f68e4: the same byte and bit at 0x4f68f2 / 0x4f68f6: with bit 6 set it logs `FW: WatchDogTimer TimeOut` and calls
    0xbd1592 (the binary event logger 0x566614 with debug block +0x38 / +0x42) instead of `FW: ... force exception` and `str r0,[r0]`.
  - Bit 1 (variant 0x42, NOT used): 0x511138 `tst.w r0,#2; bne 0x5111ee` would skip the refresh altogether and clear 0x1bd4754. Not
    used so that the camera does exactly what stock does, less the restart.
  - DebugSW 0x1b0310a (bit 2 keeps 0x4f1948 from freezing the text log) is NOT written: the first lines since boot stay in area 3 either
    way, and a freeze keeps area 1's lines around the event instead of letting refresh lines overwrite them. One site only.
The only other reader of the byte is 0x4dabce (copies the u16 at +0xee into a message field). The block 0x1b03048..0x1b03147 is BSS,
zero in both 2026-12-05 dumps (evidence/a9m3/tester_2026-12-05/CT6_*_dump/cp_sizetable_01b03000.bin); the sweep finds no store to it
but +0x40 (another 64-byte line), and the unit-count byte +0x10 (0x1b03058) is in another line too, so the helper's read-modify-write of
the site's line (0x1b03100..0x1b0313f) cannot overwrite a byte the camera keeps.

GUARDS: the code that gives the byte its meaning (read from the coprocessor's memory like the identity pages, compared with the file
here), and the 16 bytes after the site (block +0xf0..+0xff, zero in both dumps).

Design only; nothing has run on an A9 III. A cold boot or a restart clears it (BSS); the power switch alone may not (suspend to RAM).
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import capstone

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "build"))
import locate_file  # noqa: E402

B = 0x108000
BUILD, NAME = "a9m3_400", "keeplog_a9m3_v1"
IMG = locate_file.locate(BUILD, "cpapp-b.bin").read_bytes()
SHA = hashlib.sha256(IMG).hexdigest()
END = B + len(IMG)
MD = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
BLOCK, BLOCK_END = 0x1B03048, 0x1B03148
BYTE = BLOCK + 0xEE
SITE = BYTE & ~3
REFRESH, REFRESH_END, FORCE = 0x511104, 0x511228, 0x51118A
WDT, WDT_END = 0x4F68E4, 0x4F692C
DUMPS = ROOT / "evidence/a9m3/tester_2026-12-05"

# (address, length, expected instructions, why): each must disassemble to exactly these, and is a guard of the design
CODE = [
    (0x51112C, 16, [("movw", "r0, #0x3048"), ("movt", "r0, #0x1b0"), ("ldrb.w", "r0, [r0, #0xee]"), ("tst.w", "r0, #2")],
     "S-Ele Refresh reads the byte (0x511134) and tests bit 1 (0x511138)"),
    (0x511164, 16, [("movw", "r5, #0x9aa0"), ("lsls", "r0, r0, #0x19"), ("movt", "r5, #0x1b1"), ("bmi", "#0x51118c"), ("ldr", "r0, [r5]"),
                    ("cmp", "r0, #0xb")],
     "S-Ele Refresh: bit 6 (lsls #0x19; bmi) skips the >= 11 test and the forced exception"),
    (0x511182, 10, [("movt", "r1, #0x1b1"), ("str", "r0, [r5]"), ("str", "r0, [r1]"), ("str", "r0, [r0]")],
     "the forced exception itself: str r0,[r0] at 0x51118a (the restart pc of runs 2-5)"),
    (0x4F68EA, 16, [("movw", "r0, #0x3048"), ("movt", "r0, #0x1b0"), ("ldrb.w", "r0, [r0, #0xee]"), ("lsls", "r0, r0, #0x19"),
                    ("bmi", "#0x4f690e")],
     "WatchDogTimer: the same byte, bit 6 branches to the log-only path"),
]


def dis(a, n):
    return [(i.mnemonic, i.op_str) for i in MD.disasm(IMG[a - B:a - B + n], a)]


def cstr(a):
    o = a - B
    return IMG[o:IMG.index(b"\0", o)].decode()


def check_code():
    for a, n, want, _ in CODE:
        got = dis(a, n)
        assert got == want, (hex(a), got)
    # the texts of the paths: what the camera logs with and without the bit
    assert cstr(0x511228) == "FW: S-Ele Refresh ng force exception"
    assert cstr(0x4F6948) == "FW: WatchDogTimer TimeOut force exception" and cstr(0x4F692C) == "FW: WatchDogTimer TimeOut"
    # the watchdog's log-only path calls 0xbd1592, which reads the debug block (+0x38, +0x42) and calls the binary event logger
    assert dis(0x4F6924, 4) == [("bl", "#0xbd1592")]
    assert ("bl", "#0x566614") in dis(0xBD1592, 0x48)
    # bit 2 of DebugSW (+0xc2) is the only thing that stops the text log (0x4f198c lsls #0x1d; bmi; ... b.w 0xbdf4e8): not written
    assert dis(0x4F198C, 14) == [("lsls", "r0, r0, #0x1d"), ("bmi", "#0x4f199a"), ("movs", "r0, #1"), ("pop.w", "{r4, r6, r7, lr}"),
                                 ("b.w", "#0xbdf4e8")]
    assert SITE >= END, "the block is BSS, above the image"
    return [(hex(a), n) for a, n, _, _ in CODE]


def check_dumps():
    seen = []
    for d in sorted(DUMPS.glob("CT6_*_dump")):
        page = (d / "cp_sizetable_01b03000.bin").read_bytes()
        assert len(page) == 4096
        blk = page[BLOCK - 0x1B03000:BLOCK_END - 0x1B03000]
        assert blk == bytes(len(blk)), f"{d.name}: the debug block is not all zero"
        seen.append(d.name)
    assert len(seen) == 2, seen
    return seen


def check_other_images():
    """No other build's cpapp-b.bin holds the code guards at these addresses: the step refuses on every other body and firmware on disk."""
    seen = []
    for d in sorted((ROOT / "work/extracted").iterdir()):
        f = [p for p in d.rglob("cpapp-b.bin") if "nflasha8" in p.as_posix()] if d.is_dir() else []
        if not f or d.name == BUILD:
            continue
        img = f[0].read_bytes()
        held = [a for a, n, _, _ in CODE if a - B + n <= len(img) and img[a - B:a - B + n] == IMG[a - B:a - B + n]]
        assert len(held) < len(CODE), f"{d.name} holds every code guard"
        seen.append(f"{d.name} ({len(held)} of {len(CODE)})")
    return seen


def build():
    code = check_code()
    dumps = check_dumps()
    others = check_other_images()
    guards = [{"ram_address": hex(a), "bytes": IMG[a - B:a - B + n].hex(), "note": why} for a, n, _, why in CODE]
    guards.append({"ram_address": hex(SITE + 4), "bytes": "00" * 16,
                   "note": "debug block +0xf0..+0xff, after the site: zero (BSS) in both 2026-12-05 dumps"})
    d = {
        "design": NAME, "build": BUILD, "camera": "ILCE-9M3 (A9 III), firmware 4.00",
        "title": "Keep the log: the camera core's two forced exceptions (S-Ele Refresh, WatchDogTimer) skipped, so a refused mode does not restart "
                 "the camera and the text log survives for the dump (A9 III 4.00, diagnostics only)",
        "kind": "ram_words",
        "artifact": "cpapp-b.bin, RAM only: the byte is BSS, above the image (ends %#x)" % END,
        "artifact_sha256": SHA,
        "generated_by": "build/build_keeplog_a9m3.py",
        "status": "read from the A9 III's own code and its 2026-12-05 dumps; never written on a camera",
        "sites": [{"ram_address": hex(SITE), "old": "00000000", "new": "00004000",
                   "note": "byte 0x1b03136 (debug block 0x1b03048 + 0xee) 0x00 -> 0x40: bit 6, tested by 0x511168 and 0x4f68f6"}],
        "guards": guards,
        "word_regions": {"SITES": [hex(BLOCK), hex(BLOCK_END)],
                         "guard_only": [[hex(REFRESH), hex(REFRESH_END)], [hex(WDT), hex(WDT_END)]],
                         "note": "sites only in the debug block; guards also in the two functions that test the bit"},
        "while_applied": [
            "a mode the camera core refuses no longer restarts the camera: S-Ele Refresh runs again and again (stock stops after 11 with the "
            "forced exception at 0x51118a); expect a glitching, frozen or black view in Movie instead of a restart",
            "a watchdog time-out logs and is recorded by the binary event logger instead of restarting the camera",
            "the camera does NOT recover by itself: take the battery out afterwards (the power switch may only suspend, and keep the byte)",
            "nothing else changes: the byte has one other reader (0x4dabce, a message field)"],
        "precondition": "none: the block is BSS, written by nothing at run time in the sweep; any mode, stills or movie",
        "restore": "keeplog put back (level 17), a battery pull, or any restart",
        "variants_not_used": {"0x42": "bit 1 as well: skips the refresh altogether and clears 0x1bd4754",
                              "DebugSW 0x1b0310a |= 0x04": "keeps 0x4f1948 from freezing the text log after a debug stop"},
        "checked_against": ["cpapp-b.bin %s: the instructions of every code guard (capstone), the two texts, 0xbd1592's call" % SHA[:16],
                            "dumps " + ", ".join(dumps) + ": 0x1b03048..0x1b03147 all zero",
                            "every other cpapp-b.bin on disk lacks the code guards (guards held of 4): " + ", ".join(others)],
        "code_guards": code,
        "not_shown": ["anything on an A9 III", "what the camera does in an endless refresh (screen, USB, heat)",
                      "whether USB stays usable for the dump while the core is refusing frames"],
    }
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    d = build()
    print(f"{NAME}: site {d['sites'][0]['ram_address']} {d['sites'][0]['old']} -> {d['sites'][0]['new']}; "
          f"{len(d['guards'])} guards ({', '.join(g['ram_address'] for g in d['guards'])}); code and dumps checked")
    if a.write:
        des = ROOT / "modding/designs"
        (des / f"{NAME}.json").write_text(json.dumps(d, indent=1) + "\n", encoding="utf8", newline="\n")
        (des / f"{NAME}_pokes_ram.txt").write_text(f"{d['sites'][0]['ram_address']} {d['sites'][0]['new']}\n", encoding="utf8", newline="\n")
        print("written:", des / f"{NAME}.json")


if __name__ == "__main__":
    main()
