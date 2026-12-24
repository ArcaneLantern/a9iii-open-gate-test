# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
"""Write a9m3_expected.h for a9m3read.c from the A9 III 4.00 files and the port designs (A9 III port, 2026-11-30).

  work\\venv\\Scripts\\python.exe -I -B gen_a9m3.py

helper_a7r5/gen_a7r5.py (the A7R V kit's) with this build's files, designs and addresses (modding/A9M3_PORT.md, evidence/a9m3/helper_constants.json,
evidence/a9m3/dmm/dump_addresses_a9m3.json, evidence/a9m3/screen/lcd_regions_a9m3.json). Everything the helper compares against is taken
here from the extracted 4.00 update and from modding/designs/{ogsq_a9m3_v1, outsz2560_a9m3_v1, ogfile2560_hs_s_a9m3_v2, lcdfill_a9m3_v1}.json.
The helper holds no other constant about the camera except the addresses listed at the top of this file.
  - The sensor design's 10 sites (column map, read-out, stream-0, stream-1, LC, geometry rows, two phase-detect layouts, two picture
    records) are hard sites (stock or target, counted). The real-rows alternative (ogh2560_a9m3_v1) has the same table and layout bytes
    and other picture-record bytes: its picture records read OTHER here (R5's own result says what it wrote).
  - The two stored drive-parameter records (modes 0x820, 0x8c0) are soft sites: the camera computes them at start-up (NTSC or PAL table)
    and keeps run-time bytes in them, so they need not equal the emulated ones; the check prints their bytes and the PC reads the design
    offsets.
  - The output-size word is soft (the size table is zero until a movie mode has run), the screen words soft (the screen step is optional).
  - The XAVC S-I step (I19) and the optional 29.97p steps (M19, J19) are not listed: their own libraries check and report their sites.
  - Both builds print the two panel-type bytes (rear 0x1be9a94, viewfinder 0x1be9bc4) after the sites, not counted: the apply reads
    them from its read-only check and sends the screen step only to a 3:2 rear panel (type 3).
Also writes a9m3_expected.json (what the PC checks against) and a9m3_reference.json (what the PC needs to read a dump). Read-only on the inputs.
"""
import hashlib
import json
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EX = ROOT / "work/extracted/a9m3_400/0700_part_image/dev"
DES = ROOT / "modding/designs"

BASE = 0x108000
LABEL = "a9m3read_v1"                                 # the A7R V kit's a7r5read_v1 on the A9 III's addresses (the two logs in the dump build)
CP_LO, CP_HI = 0xC0000, 0x2800000                     # coprocessor addresses a read may have: its logs, image and RAM tables (stored records end 0x26fc2c0)
AVCAM_PHYS, AVCAM_RESERVE = 0x401000000, "@0x401000000"   # kemco.txt: memrsv=0x01000000@0x401000000:ex, as every body so far
KEMCO = ROOT / "work/extracted/a9m3_400/update/0800_appli/setting/kemco.txt"
ID_FILES = {"/libmpr.so": "nflasha15/lib/libmpr.so", "/libsencore.so": "nflasha15/lib/libsencore.so", "/libJiritsu.so": "nflasha15/lib/libJiritsu.so"}
# six 4 KB pages of coprocessor code and data that no design touches: a low code page, the record selector's (0x27cf00), the
# drive-parameter calculator's (0x3d8a70), the drive-parameter constructor caller's (0xa1195c), the register matrix's first page
# (0x13acd7c) and the movie size-table set-up's (0x508f4c); each differs from the same address in the 16 other builds on disk
# (evidence/a9m3/helper_constants.json ID_PAGES). Not the column map's page 0x13ae000: it holds the design's column-map site.
ID_PAGES = (0x128000, 0x27C000, 0x3D8000, 0xA11000, 0x13AD000, 0x508000)
# The A9 III sensor's register matrices (IMG_Update_P2SModePreset_DrvMode 0x3d4f48): rows of 36 bytes (the register shadow's address, two
# more pointers = shadow + 1, + 2, then one byte per column, 24 columns), each matrix ended by a zero row. FULL (113 rows) is walked when
# the mode changes, PART (33 rows) when it does not. The column map (50 words, one per drive mode) and the override list (0x5200 -> 22,
# 0x5201 -> 23) follow. Shadow addresses 0x149cbe8..0x149d0e0.
MATRICES = (("full", 0x13ACD7C, 113), ("part", 0x13ADD84, 33))
MROW, NCOL, COLMAP, OVERRIDE, IDS, NMODES = 36, 24, 0x13AEC8C, 0x13AED54, 0x10807BC, 50
OG_INDICES, OG_STOCK_COLUMN, OG_COLUMN = (18, 19), 9, 7     # 0x820 / 0x8c0: column 9 (the 4K window) -> 7 (0x5002's full height, the same sensor mode 1)
SHADOW = (0x149CBE8, 0x149D0E3)                     # first shadow byte .. past the last row's third byte (last row 0x149d0e0)
RECS, REC = 0x26F7AE0, 0x170
MODES = ("0x820", "0x8c0")
# the stored-record bytes that tell the NTSC from the PAL variant on this body (no byte a design changes does): the low half of the
# frame-period word in both halves of the record; the write steps list them too (gen_a9m3_write.VARIANT_GUARDS, asserted below)
VARIANT_GUARDS = (0xD0, 0xD1, 0x13C, 0x13D)
SIZE_TABLE = 0x1B02E24                                # base 0x1b02da0 + 0x84 (build/build_ram_words_a9m3.py; the site is 0x1b02e6c)
DESIGNS = ("ogsq_a9m3_v1", "outsz2560_a9m3_v1", "ogfile2560_hs_s_a9m3_v2", "lcdfill_a9m3_v1", "ogh2560_a9m3_v1")
UNIT, DESC, DSIZE, CLIP, NDESC = 0x3925EC, 0x39268C, 0x90, 0x390510, 689    # build_ogfile (a9m3_400; A9M3_PORT_ENCODER.md)
PANEL_REAR, PANEL_EVF = 0x1BE9A94, 0x1BE9BC4          # rear panel type byte (expected 3 = 3:2) and the viewfinder's (expected 2 = 4:3): A9M3_PORT_SCREEN.md
FIT_WORD, RATIO = 0x1FB678, 0x1FB880                  # fit of a 16:9 picture on a 3:2 panel; the picture-ratio function's two 16:9 constant words
# Kit 0.5, the probe (work/a9m3_trace/COLOUR_TRACE.md, build/build_dfelist_a9m3.py): the DFE's register lists live in its own memory, which
# the camera core sees through a 32 KB window; the start-up link list copies five banks through it and leaves it on the last
DFE_LINKS, DFE_WIN, DFE_WIN_LEN, DFE_WIN_REG = 0x13A70D0, 0xE3008000, 0x8000, 0xE3000470
DFE_ROM0, DFE_RAM0 = 0xFD40A0, 0x0F808000             # the image's copy of the lists (bank bytes at ROM0 + (DFE address - RAM0))
DFE_LIST, DFE_LIST_N = 0x0F8149A0, 132                 # the 4K modes' list (switch 0x332b74 -> entry 0xfd3fcc), 32-byte records
# The resize set-up's view (context 0x17c9d00 + 0x1e7c), the S-Ele refresh counters and the forced-exception pc, the resize object
# (evidence/a9m3/dmm/dump_addresses_a9m3.json: observed in the code, never read on a camera)
VIEW, S_ELE, FORCE_PC, RESIZE_OBJECT = 0x17CBB7C, 0x1B19AA0, 0x51118A, 0x17DC468
# The dump build's logs: the kernel log buffer (kemco.txt: klog.addr / klog.size) and (kit 0.3) the camera core's log memory as a
# whole. The camera core's print 0xbdf3e2 sends each line (`FW: <stage> Error 0x..` among them) to the main processor (0xbdd956, queue
# 0x8f013a, channels 1 and 3), where osal_ulogio.ko keeps it in the memory the command line reserves: memrsv=0x01000000@0x405000000,
# of which wbimem=0x00780000@0x405000000 (ulogio.bin: LOGB 0x5000000, 0x778000 bytes). Kit 0.1 / 0.2 read three addresses in it
# inferred from other bodies (subsystem 0x40510ffc4, areas 0x405150054 / 0x40517209c) and got zeros on the A9 III, as on the A1 and A1 II.
# a9m3read.c now maps the whole window read-only, lists every RBUF header, prints the last 200 printable lines holding "FW:" and copies
# each RBUF area's data (512 KB at most).
KLOG_PHYS, KLOG_SIZE = 0x400040000, 0x40000
ULOG_RESERVE, ULOG_WBIMEM = "memrsv=0x01000000@0x405000000", "wbimem=0x00780000@0x405000000"
ULOG_PHYS, ULOG_SIZE = 0x405000000, 0x780000
# Kit 0.4 (work/a9m3_trace/LOG_FILTER.md): 0xbdf3e2's lines are records in subsystem 3's areas 1 and 3 (/setting/ulogio.bin SUBS 3), whose
# RBUF headers are the 28th and 30th in the window (the 2026-12-05 dumps: data at the header's +4 offset, size at +8, the next header at
# data + size). The dump copies both whole first, as cam1 / cam3 (at most ULOG_CAM_MAX bytes each). The state bytes that decide whether a
# line is kept are read as pages: the debug byte 0x1b03136 (bit 6 skips both forced exceptions; the sizetable pages hold it) and DebugSW
# 0x1b0310a, the text-log freeze flags 0x1bd4bce / 0x1bd4bcf, the pause byte 0x1b2eb24 (only `alog` sets it) and channel 3's budget word
# 0x1b1d600 (it grows by length + 0x10 per line; area 3 stops at 0x9ff0).
ULOG_CAM1_HDR, ULOG_CAM3_HDR, ULOG_CAM_MAX = 0x150594, 0x17263C, 0x10000
LOG_STATE = {"debug_byte": 0x1B03136, "debug_sw": 0x1B0310A, "frozen_1": 0x1BD4BCE, "frozen_2": 0x1BD4BCF, "pause": 0x1B2EB24, "channel3_budget": 0x1B1D600}
# The pages the dump reads beyond the display pages (taken from the screen design's sites and guards below, one page each):
DUMP_FIXED = (("shadow", 0x149C000, 2), ("matrix", 0x13AC000, 3),
              # the movie size table 0x1b02e24 and the S-Ele state bytes 0x1b02f57 / 0x1b03136; the unit-count setting struct 0x1b03048
              ("sizetable", 0x1B02000, 2), ("records", 0x26F7000, 6),
              ("kprint", 0xE0000, 32), ("bootlog", 0xC0000, 8),
              # the memory manager: its two pointers (workspace 0x1b3ca18, unit objects 0x1b3c56c) and the raw write buffer's unit records (0x269bb54..)
              ("dmmglobals", 0x1B3C000, 1), ("dmmrecs", 0x269B000, 1),
              # the sensor object 0x19555cc, the control object 0x1955878 and the drive-parameter object 0x1955f3c
              ("sensorobject", 0x1955000, 1),
              # the resize set-up's view 0x17cbb7c (0x54 bytes: first stage +0x14, first-scaler size +0x3c, output +0x48, mode +0x4c; set-up
              # 0x5291a4, caller 0x52ea3a), the object it is called with (0x17dc468), the S-Ele counters 0x1b19aa0 / 0x1b19aa4 and the resize
              # calculation's working structure 0x17df898 (build/emu_rc_fit_a9m3.py)
              ("view", 0x17CB000, 1), ("resizeobject", 0x17DC000, 1), ("resizestate", 0x1B19000, 1), ("rcwork", 0x17DF000, 2),
              # the panel records: rear panel type byte 0x1be9a94, viewfinder 0x1be9bc4; the fit word 0x1fb678 and the picture-ratio constants
              # 0x1fb880 share one page (no design of this kit writes the constants: lcdfill_a9m3_v2 would)
              ("paneltype", 0x1BE9000, 1), ("fitratio", 0x1FB000, 1),
              # kit 0.4: the camera core's text-log state (LOG_STATE above: freeze flags, the pause byte, channel 3's budget word)
              ("logfreeze", 0x1BD4000, 1), ("logpause", 0x1B2E000, 1), ("logbudget", 0x1B1D000, 1))


def c_bytes(b):
    return "{" + ",".join(str(x) for x in b) + "}"


def design(n):
    d = json.loads((DES / f"{n}.json").read_text(encoding="utf8"))
    assert d.get("build") == "a9m3_400", n
    return d


def site_name(p):
    n = p["note"]
    if p["kind"] == "R":
        if n.startswith(("left picture record", "right picture record")):
            return "record_left" if n.startswith("left") else "record_right"
        assert n.startswith("phase-detect layout of 0x820 / 0x8c0"), n[:40]
        return {0xE15710: "pd_layout_a", 0xE159C0: "pd_layout_b"}[int(p["addr"], 16)]
    for k, v in (("stream-0", "window"), ("stream-1", "pdaf"), ("LC table", "lc"), ("read-out", "readout"), ("geometry table", "geometry"),
                 ("register-matrix column map", "colmap")):
        if n.startswith(k):
            return v
    raise SystemExit("site without a name: " + n[:60])


def kemco_facts():
    """The kernel command line of the 4.00 update: the av-cam reservation and the log lines the helper looks for must be in it."""
    words = KEMCO.read_text(encoding="latin1").split()
    assert "memrsv=0x01000000@0x401000000:ex" in words and AVCAM_RESERVE in "memrsv=0x01000000@0x401000000:ex"
    assert "klog.addr=%#x" % KLOG_PHYS in words and "klog.size=%#x" % KLOG_SIZE in words and ULOG_RESERVE in words and ULOG_WBIMEM in words
    assert ULOG_WBIMEM == "wbimem=0x%08x@%#x" % (ULOG_SIZE, ULOG_PHYS) and ULOG_RESERVE.endswith("@%#x" % ULOG_PHYS)
    return hashlib.sha256(KEMCO.read_bytes()).hexdigest()


def main():
    cp = (EX / "nflasha8/cpapp-b.bin").read_bytes()
    av = (EX / "nflasha3/av-cam.bin").read_bytes()
    lm = (EX / "nflasha15/lib/libmpr.so").read_bytes()
    og, oz, fl, sc, rr = (design(n) for n in DESIGNS)
    sha_cp = hashlib.sha256(cp).hexdigest()
    assert sha_cp == "5da0e9124aa927f2b2fc7b47fb362522cd617fd647a4ccd45e34a5784ac675fe"
    assert og["artifact_sha256"] == sha_cp == rr["artifact_sha256"] == sc["artifact_sha256"] == oz["emulated_image_sha256"]
    assert fl["artifact_sha256"] == {"libmpr.so": hashlib.sha256(lm).hexdigest(), "av-cam.bin": hashlib.sha256(av).hexdigest()}
    assert (EX / "nflasha15/share/pmbp/DeviceInfo.xml").read_bytes() == (HERE / "DeviceInfo.xml").read_bytes()
    kemco_sha = kemco_facts()
    # the real-rows alternative has the same table and layout sites as the default, only other picture-record bytes
    pic = lambda d: [(p["addr"], p["old"], p["new"]) for p in d["patches"] if not p["note"].startswith(("left picture record", "right picture record"))]
    assert pic(og) == pic(rr) and len(pic(og)) == 8
    out, blobs = [], []

    def blob(b):
        blobs.append(f"static const unsigned char B{len(blobs)}[] = {c_bytes(b)};")
        return f"B{len(blobs) - 1}"

    out.append(f'#define A9M3_LABEL "{LABEL}"\n#define CP_LO {CP_LO:#x}U\n#define CP_HI {CP_HI:#x}U\n#define AVCAM_PHYS {AVCAM_PHYS:#x}UL\n'
               f'#define AVCAM_RESERVE "{AVCAM_RESERVE}"\n#define PANEL_REAR {PANEL_REAR:#x}U\n#define PANEL_EVF {PANEL_EVF:#x}U')
    out.append("struct id_file { const char *name; unsigned char sha256[32]; };\nstruct id_page { unsigned int address; unsigned char sha256[32]; };\n"
               "struct cp_site { const char *name; unsigned int address, length; const unsigned char *stock, *target; int soft;\n"
               "                 const unsigned short *doff; const unsigned char *dval; unsigned int ndiff; };   /* target = stock + these, when target is null */\n"
               "struct mp_site { unsigned long offset; unsigned int length; const unsigned char *stock, *target; };\n"
               "struct av_guard { const char *name; unsigned long offset; unsigned int length; unsigned char sha256[32]; };\n"
               "struct dump_range { const char *name; unsigned int address, pages; };")
    rows = [f'    {{"{n}", {c_bytes(hashlib.sha256((EX / p).read_bytes()).digest())}}},' for n, p in ID_FILES.items()]
    out.append("static const struct id_file id_files[] = {\n" + "\n".join(rows) + "\n};")
    # ---- coprocessor sites
    sites = []
    for p in sorted(og["patches"], key=lambda p: int(p["addr"], 16)):
        a, old, new = int(p["addr"], 16), bytes.fromhex(p["old"]), bytes.fromhex(p["new"])
        assert cp[a - BASE:a - BASE + len(old)] == old and len(old) == len(new)
        sites.append((site_name(p), a, old, new, 0))
    assert len({s[0] for s in sites}) == len(sites) == 10
    ids = list(struct.unpack_from("<%dI" % NMODES, cp, IDS - BASE))
    assert tuple(og["stored_records"]) == MODES and og["record_size"] == REC
    for m, sr in og["stored_records"].items():            # soft: computed at start-up, run-time bytes; the PC reads the design offsets
        assert sr["index"] == ids.index(int(m, 16))
        sites.append((f"stored_record_{m}", RECS + sr["index"] * REC, bytes.fromhex(sr["ntsc"]["stock"]), bytes.fromhex(sr["ntsc"]["design"]), 1))
    assert len(oz["sites"]) == 1 and SIZE_TABLE <= int(oz["sites"][0]["ram_address"], 16) < SIZE_TABLE + 0x80
    for s in oz["sites"]:                                 # soft: the size table is zero until a movie mode has run
        sites.append(("outsize", int(s["ram_address"], 16), bytes.fromhex(s["old"]), bytes.fromhex(s["new"]), 1))
    for k, g in enumerate(oz["guards"]):
        sites.append((f"outsize_guard{k}", int(g["ram_address"], 16), bytes.fromhex(g["bytes"]), None, 1))
    for k, s in enumerate(sc["sites"]):                   # soft: the screen step is optional (apply --no-screen); reported, not counted
        a, old = int(s["ram_address"], 16), bytes.fromhex(s["old"])
        assert BASE <= a < BASE + len(cp) and cp[a - BASE:a - BASE + 4] == old
        sites.append((f"screen{k}", a, old, bytes.fromhex(s["new"]), 1))
    assert len(sc["sites"]) == 7 and int(sc["sites"][0]["ram_address"], 16) == FIT_WORD
    pages = {x & ~0xFFF for _, a, o, _, _ in sites for x in (a, a + len(o) - 1) if a < BASE + len(cp)}
    assert not any(p in pages for p in ID_PAGES), "an identity page holds a design site"
    assert 0x13AE000 in pages, "the column map's page is expected to hold a design site (it is not an identity page)"
    rows = [f"    {{{a:#x}, {c_bytes(hashlib.sha256(cp[a - BASE:a - BASE + 4096]).digest())}}}," for a in ID_PAGES]
    out.append("static const struct id_page id_pages[] = {\n" + "\n".join(rows) + "\n};")
    rows = []
    for name, a, old, new, soft in sites:
        assert CP_LO <= a and a + len(old) <= CP_HI and len(old) <= 3072
        if new is not None and len(old) > 64:              # a long site: its target as the stock bytes with a list of changed bytes (a9m3read.c same_patched)
            ks = [k for k in range(len(old)) if old[k] != new[k]]
            blobs.append("static const unsigned short D%d[] = {%s};" % (len(blobs), ",".join(str(k) for k in ks)))
            doff = "D%d" % (len(blobs) - 1)
            rows.append(f'    {{"{name}", {a:#x}, {len(old)}, {blob(old)}, 0, {soft}, {doff}, {blob(bytes(new[k] for k in ks))}, {len(ks)}}},')
        else:
            rows.append(f'    {{"{name}", {a:#x}, {len(old)}, {blob(old)}, {blob(new) if new is not None else "0"}, {soft}, 0, 0, 0}},')
    out.append("static const struct cp_site cp_sites[] = {\n" + "\n".join(rows) + "\n};")
    # ---- main-processor sites: the encoder side (hard)
    lmr, avr, av_hi = [], [], 0
    for p in fl["patches"]:
        o, old, new = int(p["file_off"], 16), bytes.fromhex(p["old"]), bytes.fromhex(p["new"])
        src = lm if p["binary"] == "libmpr.so" else av
        assert src[o:o + len(old)] == old
        (lmr if p["binary"] == "libmpr.so" else avr).append(f"    {{{o:#x}UL, {len(old)}, {blob(old)}, {blob(new)}}},")
        if p["binary"] == "av-cam.bin":
            av_hi = max(av_hi, o + len(old))
    assert (len(lmr), len(avr)) == (6, 101)
    out.append("static const struct mp_site lm_sites[] = {\n" + "\n".join(lmr) + "\n};")
    out.append("static const struct mp_site av_sites[] = {\n" + "\n".join(avr) + "\n};")
    spans = [(int(p["file_off"], 16), len(p["old"]) // 2) for p in fl["patches"] if p["binary"] == "av-cam.bin"]
    free = lambda k: all(DESC + DSIZE * (k + 4) <= so or so + sn <= DESC + DSIZE * k for so, sn in spans)
    d0 = next(k for k in range(NDESC - 4) if free(k))
    guards = (("unit_rows_0_2", UNIT, 0x30), ("clip_rows_2_7", CLIP + 0x20, 0x60), (f"descriptors_{d0}_{d0 + 3}", DESC + DSIZE * d0, 4 * DSIZE))
    rows = []
    for name, o, n in guards:
        assert all(o + n <= so or so + sn <= o for so, sn in spans), name
        rows.append(f'    {{"{name}", {o:#x}UL, {n}, {c_bytes(hashlib.sha256(av[o:o + n]).digest())}}},')
        av_hi = max(av_hi, o + n)
    out.append("static const struct av_guard av_guards[] = {\n" + "\n".join(rows) + "\n};")
    av_lo = min([so for so, _ in spans] + [o for _, o, _ in guards]) & ~0xFFF
    out.append(f"#define AV_LO {av_lo:#x}UL\n#define AV_HI {av_hi:#x}UL")
    # the dump's display pages: every page holding a screen site or guard
    disp_pages = sorted({int(x["ram_address"], 16) & ~0xFFF for x in sc["sites"] + sc["guards"]})
    dump_ranges = list(DUMP_FIXED) + [(f"display{k}", p, 1) for k, p in enumerate(disp_pages) if not any(a <= p < a + 4096 * n for _, a, n in DUMP_FIXED)]
    rows = [f'    {{"{n}", {a:#x}, {k}}},' for n, a, k in dump_ranges]
    assert all(CP_LO <= a and a + 4096 * k <= CP_HI for _, a, k in dump_ranges)
    starts = sorted((a, a + 4096 * k) for _, a, k in dump_ranges)
    assert all(e <= s for (_, e), (s, _) in zip(starts, starts[1:])), "two dump ranges overlap"
    covered = lambda a, n: any(lo <= a and a + n <= lo + 4096 * k for _, lo, k in dump_ranges)
    assert all(covered(a, n) for a, n in ((PANEL_REAR, 1), (PANEL_EVF, 1), (FIT_WORD, 4), (RATIO, 8), (VIEW, 0x54), (S_ELE, 8), (RESIZE_OBJECT, 4),
                                          (SIZE_TABLE, 0x80), (RECS, REC * NMODES), (MATRICES[0][1], OVERRIDE + 24 - MATRICES[0][1]),
                                          (SHADOW[0], SHADOW[1] - SHADOW[0]), (0x19555CC, 4), (0x1955878, 0x6C0), (0x17DF898, 4)))
    out.append("#if DUMP\nstatic const struct dump_range dump_ranges[] = {\n" + "\n".join(rows) + "\n};")
    # the dump build's log part (a9m3read.c log_part)
    out.append(f"#define KLOG_PHYS {KLOG_PHYS:#x}UL\n#define KLOG_SIZE {KLOG_SIZE:#x}UL\n"
               f'#define KLOG_ADDR_TEXT "klog.addr={KLOG_PHYS:#x}"\n#define KLOG_SIZE_TEXT "klog.size={KLOG_SIZE:#x}"\n'
               f'#define ULOG_RESERVE "{ULOG_RESERVE}"\n#define ULOG_WBIMEM "{ULOG_WBIMEM}"\n'
               f"#define ULOG_PHYS {ULOG_PHYS:#x}UL\n#define ULOG_SIZE {ULOG_SIZE:#x}UL\n"
               f"#define ULOG_CAM1_HDR {ULOG_CAM1_HDR:#x}u\n#define ULOG_CAM3_HDR {ULOG_CAM3_HDR:#x}u\n#define ULOG_CAM_MAX {ULOG_CAM_MAX:#x}u\n#endif")
    # kit 0.5: the probe build's pages: the window's 8 pages, each with the SHA-256 of the start-up bank's image bytes at that offset
    u32 = lambda a: struct.unpack_from("<I", cp, a - BASE)[0]
    assert (u32(0xFD3FCC), u32(0xFD3FD0)) == (DFE_LIST, DFE_LIST_N), "the 4K list's table entry"
    a, bank, chunks, nlink = DFE_LINKS, None, [], 0
    while a:
        src, dst, nxt, ctl = (u32(a + 4 * k) for k in range(4))
        ln = (ctl & 0xFFF) * 2
        if dst == DFE_WIN_REG:
            assert ln == 8
            bank = u32(src)
        else:
            assert bank is not None and DFE_WIN <= dst and dst + ln <= DFE_WIN + DFE_WIN_LEN
            assert src - DFE_ROM0 == (bank - DFE_RAM0) + (dst - DFE_WIN), "a chunk not at its bank offset in the image"
            chunks.append((bank, dst - DFE_WIN, ln, hashlib.sha256(cp[src - BASE:src - BASE + ln]).hexdigest()))
        nlink += 1
        a = nxt
        assert nlink < 200
    banks = sorted({c[0] for c in chunks})
    last_bank = chunks[-1][0]
    assert banks == [0x0F808000, 0x0F810000, 0x0F818000, 0x0F820000, 0x0F828000] and last_bank == 0x0F828000
    lst = [c for c in chunks if c[0] == DFE_LIST & ~0x7FFF and c[1] <= (DFE_LIST & 0x7FFF) and (DFE_LIST & 0x7FFF) + 32 * DFE_LIST_N <= c[1] + c[2]]
    assert len(lst) == 1 and DFE_WIN + lst[0][1] == 0xE300C9A0
    probe_pages = [DFE_WIN + 0x1000 * k for k in range(DFE_WIN_LEN // 0x1000)]
    img = lambda a, n: cp[DFE_ROM0 - BASE + (last_bank - DFE_RAM0) + (a - DFE_WIN):][:n]
    assert all(len(img(a, 4096)) == 4096 for a in probe_pages), "a probe page lies past the image's copy"
    probe_lo, probe_hi = probe_pages[0], probe_pages[-1] + 4096
    rows = [f"    {{{a:#x}, {c_bytes(hashlib.sha256(img(a, 4096)).digest())}}}," for a in probe_pages]
    out.append(f"#if PROBE\n#define PROBE_LO {probe_lo:#x}U\n#define PROBE_HI {probe_hi:#x}U\n"
               "static const struct id_page probe_pages[] = {\n" + "\n".join(rows) + "\n};\n#endif")
    text = ("/* Generated by gen_a9m3.py from the A9 III 4.00 files and the port designs. Do not edit. */\n#ifndef DUMP\n#define DUMP 0\n#endif\n"
            "#ifndef PROBE\n#define PROBE 0\n#endif\n"
            + "\n".join(blobs) + "\n" + "\n".join(out) + "\n")
    (HERE / "a9m3_expected.h").write_text(text, encoding="utf8", newline="\n")
    facts = {"label": LABEL, "cp_lo": CP_LO, "cp_hi": CP_HI, "avcam_phys": AVCAM_PHYS, "avcam_reserve": AVCAM_RESERVE,
             "id_files": {n: hashlib.sha256((EX / p).read_bytes()).hexdigest() for n, p in ID_FILES.items()},
             "id_pages": {hex(a): hashlib.sha256(cp[a - BASE:a - BASE + 4096]).hexdigest() for a in ID_PAGES},
             "cp_sites": [{"name": n, "address": hex(a), "length": len(o), "soft": s} for n, a, o, _, s in sites],
             "lm_sites": len(lmr), "av_sites": len(avr), "av_guards": [g[0] for g in guards], "dump_ranges": [[n, hex(a), k] for n, a, k in dump_ranges],
             "kemco_sha256": kemco_sha,
             "logs": {"klog": [hex(KLOG_PHYS), KLOG_SIZE], "ulog_reserve": ULOG_RESERVE, "ulog_wbimem": ULOG_WBIMEM,
                      "ulog_window": [hex(ULOG_PHYS), ULOG_SIZE], "ulog_budget": 512 * 1024, "fw_keep": 200, "rbuf_max": 64,
                      "cam_areas": {"cam1": hex(ULOG_CAM1_HDR), "cam3": hex(ULOG_CAM3_HDR)}, "cam_max": ULOG_CAM_MAX},
             "designs": {d["design"]: hashlib.sha256((DES / (d["design"] + ".json")).read_bytes()).hexdigest() for d in (og, oz, fl, sc, rr)},
             "probe": {"pages": [hex(a) for a in probe_pages], "window": [hex(probe_lo), hex(probe_hi)], "start_up_bank": hex(last_bank),
                       "sha256": {hex(a): hashlib.sha256(img(a, 4096)).hexdigest() for a in probe_pages}}}
    (HERE / "a9m3_expected.json").write_text(json.dumps(facts, indent=1) + "\n", encoding="utf8", newline="\n")
    # ---- what the PC needs to read a dump without the firmware files
    matrices = {}
    for name, base, nrows in MATRICES:
        rows_ = []
        for k in range(nrows):
            o = base - BASE + MROW * k
            a, p2, p3 = struct.unpack_from("<3I", cp, o)
            assert SHADOW[0] <= a < SHADOW[1] and (p2, p3) == (a + 1, a + 2)
            rows_.append([a, cp[o + 12:o + MROW].hex()])
        assert not any(cp[base - BASE + MROW * nrows:base - BASE + MROW * (nrows + 1)]), "a matrix does not end in a zero row"
        matrices[name] = {"address": hex(base), "rows": rows_}
    assert int(matrices["part"]["address"], 16) == MATRICES[0][1] + MROW * (MATRICES[0][2] + 1)
    colmap = list(struct.unpack_from("<%dI" % NMODES, cp, COLMAP - BASE))
    override = list(struct.unpack_from("<4I", cp, OVERRIDE - BASE))
    assert override == [0x5200, 22, 0x5201, 23] and struct.unpack_from("<I", cp, OVERRIDE + 16 - BASE)[0] == 0      # ended by mode id 0
    assert [hex(ids[i]) for i in OG_INDICES] == list(MODES) and all(colmap[i] == OG_STOCK_COLUMN for i in OG_INDICES)
    assert [hex(ids[i]) for i, col in enumerate(colmap) if col == OG_COLUMN] == ["0x5002"], "the full-height column is not 0x5002's alone"
    cm = next(p for p in og["patches"] if p["note"].startswith("register-matrix column map"))
    assert int(cm["addr"], 16) == COLMAP + 4 * OG_INDICES[0] and bytes.fromhex(cm["new"]) == struct.pack("<2I", OG_COLUMN, OG_COLUMN)
    full = matrices["full"]["rows"]
    assert full[0][1][2 * OG_STOCK_COLUMN:2 * OG_STOCK_COLUMN + 2] == "01" and full[0][1][2 * OG_COLUMN:2 * OG_COLUMN + 2] == "01", "sensor mode 1 in both columns"
    # the vertical window rows of the FULL matrix (A9M3_PORT.md section 2): 15 window on (bit 0), 16 start block, 17 height in 36-row blocks
    window_rows = {"window_flags": 15, "start_block": 16, "height_blocks": 17}
    cell = lambda r, col: bytes.fromhex(full[r][1])[col]
    assert [(cell(r, OG_STOCK_COLUMN), cell(r, OG_COLUMN)) for r in window_rows.values()] == [(17, 16), (9, 0), (95, 0)]
    assert [full[r][0] - full[0][0] for r in window_rows.values()] == [0x72, 0x78, 0x7E]       # shadow 0x149cc5a / 60 / 66 (row 0: 0x149cbe8)
    shadow0 = min(a for a, _ in full)
    emu = json.loads((ROOT / "evidence/a9m3/sensor/drvparam_stock_a9m3_400.json").read_text(encoding="utf8"))["modes"]
    # the record offsets the PC decodes (u16 each): checked here against the design's stock and new records
    roff = {"height": 0x66, "pdaf_rows": 0x8C, "readout_word": 0xEC, "lc4": 0xFE, "lc6": 0x16A, "sampling_ratio": 0x4}
    fh = design("fhband_a9m3_v1")
    ft, qt = design("fhtab_a9m3_v1"), design("ogsqt_a9m3_v1")              # test3, test4 (kit 0.3)
    t5, t6 = design("ogsqspd_a9m3_v1"), design("fhpd_a9m3_v1")            # test5, test6 (kit 0.4)
    u = lambda b, k: struct.unpack_from("<H", b, roff[k])[0]
    keys = ("height", "pdaf_rows", "readout_word", "lc4", "lc6")
    for m in MODES:
        st, nw = (bytes.fromhex(og["stored_records"][m]["ntsc"][k]) for k in ("stock", "design"))
        assert emu[m]["record"] == st.hex()
        assert [u(st, k) for k in keys] == [3372, 570, 5130, 360, 419]
        assert [u(nw, k) for k in keys] == [3996, 678, 5809, 42, 59]
        assert st[4:8] == b"\x01\x01\x01\x01" and nw[4:8] == b"\x01\x01\x1b\x20"
        tb = bytes.fromhex(fh["stored_records"][m]["ntsc"]["design"])
        assert [u(tb, k) for k in keys] == [3372, 570, 5809, 360, 419] and tb[4:8] == b"\x01\x01\x01\x01"
        t3, t4 = (bytes.fromhex(x["stored_records"][m]["ntsc"]["design"]) for x in (ft, qt))
        assert [u(t3, k) for k in keys] == [3996, 678, 5809, 42, 59] and t3[4:8] == b"\x01\x01\x01\x01"     # L5's window, stock ratio
        assert [u(t4, k) for k in keys] == [3996, 678, 5809, 42, 59] and t4[4:8] == b"\x01\x01\x1b\x20" and t4[0x34:0x3a] != nw[0x34:0x3a]
        # kit 0.4: test5 writes L5's stored records exactly (only its layouts differ: stock); test6 has 0x5002's 224 phase-detect rows
        assert all(t5["stored_records"][m][v] == og["stored_records"][m][v] for v in ("ntsc", "pal"))
        t6r = bytes.fromhex(t6["stored_records"][m]["ntsc"]["design"])
        assert design("fhpd35_a9m3_v1")["stored_records"][m] == t6["stored_records"][m], "kit 0.5: test7 writes test6's stored records"
        assert [u(t6r, k) for k in keys] == [3996, 224, 5809, 42, 59] and t6r[4:8] == b"\x01\x01\x01\x01" and (t6r[0x84], t6r[0x86]) == (3, 4)
    # The kit's other sensor designs, for the PC's reading of a result: the real-rows design writes the same stored-record bytes and the
    # same table / layout bytes as the default (so only the picture records tell them apart); the band diagnostic has its own stored
    # records. A picture record the helper prints as OTHER is named by its SHA-256.
    assert all(rr["stored_records"][m][v] == og["stored_records"][m][v] for m in MODES for v in ("ntsc", "pal"))
    assert not [p for p in fh["patches"] if p["kind"] == "R"]
    pics = {"record_left": {}, "record_right": {}}
    for p in rr["patches"]:
        if p["note"].startswith(("left picture record", "right picture record")):
            pics[site_name(p)][hashlib.sha256(bytes.fromhex(p["new"])).hexdigest()] = rr["design"]
    for p in design("ogstage_a9m3_v1")["patches"]:          # kit 0.5: test9's tall-stage picture records, named by their SHA-256 as well
        if p["note"].startswith(("left picture record", "right picture record")):
            pics[site_name(p)][hashlib.sha256(bytes.fromhex(p["new"])).hexdigest()] = "ogstage_a9m3_v1"
    for m in MODES:
        assert design("ogstage_a9m3_v1")["stored_records"][m] == ft["stored_records"][m], "kit 0.5: test9 writes test3's stored records"
    # kit 0.12: test18's Z16 (on test6's sensor step) and test19's O16 (on fhaf_a9m3_v1) write the same picture records, in rows of 114 blocks;
    # O16 the two layouts as well. Named by their SHA-256; the values themselves are words of the two start-set designs.
    zd, od, ad = design("startsetfull_a9m3_v1"), design("startsetaf_a9m3_v1"), design("startset4k_a9m3_v1")

    def with_words(d, a, n):
        out = bytearray(cp[a - BASE:a - BASE + n])
        for s in d["sites"]:
            o = int(s["ram_address"], 16) - a
            if 0 <= o < n:
                assert out[o:o + 4] == bytes.fromhex(s["old"])
                out[o:o + 4] = bytes.fromhex(s["new"])
        return bytes(out)
    for p in og["patches"]:
        if p["note"].startswith(("left picture record", "right picture record")):
            a, n = int(p["addr"], 16), len(p["old"]) // 2
            assert with_words(zd, a, n) == with_words(od, a, n) != with_words(ad, a, n) == cp[a - BASE:a - BASE + n]
            pics[site_name(p)][hashlib.sha256(with_words(zd, a, n)).hexdigest()] = "startsetfull_a9m3_v1 / startsetaf_a9m3_v1 (kit 0.12: rows of 114 blocks)"
    # kit 0.14: the taller picture stage (T16 / Y16) and the 5.7K one (F16 / J16): the same start sets, their own picture records; Y16 and J16
    # write their own autofocus layouts as well
    tl = {n: design(n + "_a9m3_v1") for n in ("startsettall", "startsettallaf", "startset57", "startset57af")}
    for p in og["patches"]:
        if p["note"].startswith(("left picture record", "right picture record")):
            a, n = int(p["addr"], 16), len(p["old"]) // 2
            for x, what in (("startsettall", "the whole 3:2 picture"), ("startset57", "the whole 3:2 picture, 5760 x 3840")):
                assert with_words(tl[x], a, n) == with_words(tl[x + "af"], a, n)
                pics[site_name(p)][hashlib.sha256(with_words(tl[x], a, n)).hexdigest()] = "%s_a9m3_v1 / %saf_a9m3_v1 (kit 0.14: %s)" % (x, x, what)
    assert all(len(v) == 5 for v in pics.values())
    # kit 0.4: test6 copies 0x5002's own layouts over the 4K's; the check reads them as OTHER and the PC names them by SHA-256
    pdl = {"pd_layout_a": {}, "pd_layout_b": {}}
    for p in t6["patches"]:
        if p["note"].startswith("phase-detect layout of 0x820 / 0x8c0"):
            pdl[site_name(p)][hashlib.sha256(bytes.fromhex(p["new"])).hexdigest()] = t6["design"] + " (0x5002's own layout)"
            a, n = int(p["addr"], 16), len(p["old"]) // 2                  # kit 0.12: test19's own layouts for 114 rows
            assert with_words(zd, a, n) == cp[a - BASE:a - BASE + n] != with_words(od, a, n)
            pdl[site_name(p)][hashlib.sha256(with_words(od, a, n)).hexdigest()] = "startsetaf_a9m3_v1 (kit 0.12: 114 rows)"
            assert with_words(tl["startsettall"], a, n) == with_words(tl["startset57"], a, n) == cp[a - BASE:a - BASE + n]       # kit 0.14: on D5 its layouts stay
            assert with_words(tl["startsettallaf"], a, n) == with_words(tl["startset57af"], a, n)
            pdl[site_name(p)][hashlib.sha256(with_words(tl["startsettallaf"], a, n)).hexdigest()] = "startsettallaf_a9m3_v1 / startset57af_a9m3_v1 (kit 0.14: 114 rows, the taller stage)"
    assert all(len(v) == 3 for v in pdl.values())
    # kit 0.12: test19's sensor step: test3's window with the autofocus rows of Sony's own full-height modes (3 / 6 / 678)
    t19 = design("fhaf_a9m3_v1")
    for m in MODES:
        t19r = bytes.fromhex(t19["stored_records"][m]["ntsc"]["design"])
        assert [u(t19r, k) for k in keys] == [3996, 678, 5809, 42, 59] and t19r[4:8] == b"\x01\x01\x01\x01" and (t19r[0x84], t19r[0x86]) == (3, 6)
    # kit 0.12: what the state report compares: the area the start sets are built in, the struct's four set descriptors, the core's queue entry
    AREA, AREA_LEN, STRUCT = 0xFF2780, 0x600, 0xFCC0C0
    old11 = [design(n) for n in ("recset4k_a9m3_v1", "recsettall_a9m3_v1")]
    assert u32(STRUCT) == 0xFCC764 and [u32(STRUCT + 4 * i) for i in range(4)] == [0xFCC764, 0xFCC770, 0xFCC77C, 0xFCC788]
    area = lambda d: hashlib.sha256(with_words(d, AREA, AREA_LEN)).hexdigest()
    assert all(area(x) == area(zd) for x in (od, *tl.values())) and len({area(x) for x in (ad, zd, *old11)} | {hashlib.sha256(cp[AREA - BASE:AREA - BASE + AREA_LEN]).hexdigest()}) == 5
    startsets = {"area": hex(AREA), "area_length": AREA_LEN, "struct": hex(STRUCT), "struct_stock": [hex(u32(STRUCT + 4 * i)) for i in range(4)],
                 "struct_new": [hex(int.from_bytes(with_words(zd, STRUCT, 16)[4 * i:4 * i + 4], "little")) for i in range(4)],
                 "areas": {hashlib.sha256(cp[AREA - BASE:AREA - BASE + AREA_LEN]).hexdigest(): "stock", area(ad): "startset4k_a9m3_v1 (test17, the control)",
                           area(zd): "the full-height sets (test18 and later)", area(old11[0]): "kit 0.11's recset4k_a9m3_v1", area(old11[1]): "kit 0.11's recsettall_a9m3_v1"},
                 "tables": {n: {"address": a, "length": k} for n, a, k in ((site_name(p), p["addr"], len(p["old"]) // 2) for p in og["patches"] if p["kind"] == "R")},
                 "tables_stock": {site_name(p): hashlib.sha256(bytes.fromhex(p["old"])).hexdigest() for p in og["patches"] if p["kind"] == "R"},
                 "movie_object": {"running": "0x13a66a0", "last_mode": "0x13a66a4", "parameter_mode": "0x13a66b0"},
                 "queue": {"source": "0x1900b10", "count": "0x1900b1c", "release_count": "0x1900aac",
                           "seen": [["0xf800a00", 53, "stock (Movie)"], ["0xf800a00", 54, "stock (stills)"], ["0xf800b60", 69, "test17"], ["0xf800b80", 69, "test18 and later"]]}}
    assert not [p for p in t5["patches"] if p["note"].startswith("phase-detect layout")]
    sys.path.insert(0, str(HERE))
    import gen_a9m3_write                                  # the write steps' variant guards are the ones the PC reads a record by
    assert gen_a9m3_write.VARIANT_GUARDS == VARIANT_GUARDS
    for m in MODES:
        st = {v: bytes.fromhex(og["stored_records"][m][v]["stock"]) for v in ("ntsc", "pal")}
        assert all(st["ntsc"][k] != st["pal"][k] for k in VARIANT_GUARDS)
    ref = {"about": "A9 III 4.00 reference data for reading an a9m3read dump; from cpapp-b.bin and build/emu_drvparam.py a9m3_400",
           "matrices": matrices, "matrix_row_bytes": MROW, "matrix_columns": NCOL, "column_map_address": hex(COLMAP), "column_map": colmap,
           "override_list": [[hex(override[0]), override[1]], [hex(override[2]), override[3]]],
           "open_gate_columns": {"indices": list(OG_INDICES), "modes": list(MODES), "stock": OG_STOCK_COLUMN, "open_gate": OG_COLUMN,
                                 "note": "column 9: the 4K window (rows 15/16/17 = 17/9/95); column 7: 0x5002's full-height set-up (16/0/0), the same sensor mode 1"},
           "window_rows": window_rows,
           "mode_ids": [hex(x) for x in ids], "records_address": hex(RECS), "record_size": REC, "shadow_first": hex(shadow0),
           "emulated_stock_records": {m: v["record"] for m, v in emu.items()}, "size_table_address": hex(SIZE_TABLE),
           "stored_records_design": og["stored_records"], "stored_records_design_test0": fh["stored_records"],
           "stored_records_design_test3": ft["stored_records"], "stored_records_design_test4": qt["stored_records"],
           "stored_records_design_test6": t6["stored_records"], "stored_records_design_test19": t19["stored_records"],
           "startsets": startsets,
           "pd_layouts": pdl,
           # kit 0.5: the DFE window, its banks and every chunk the start-up copies into it (bank, window offset, length, SHA-256 of the
           # image bytes), so that the PC can tell from the probe's pages which bank the window shows; and test7's stored records
           "dfe": {"window": hex(DFE_WIN), "window_length": DFE_WIN_LEN, "window_register": hex(DFE_WIN_REG), "banks": [hex(b) for b in banks],
                   "start_up_bank": hex(last_bank), "chunks": [[hex(b), o, n, h] for b, o, n, h in chunks],
                   "list_4k": {"bank": hex(lst[0][0]), "window_offset": DFE_LIST & 0x7FFF, "length": 32 * DFE_LIST_N,
                               "sha256": hashlib.sha256(cp[DFE_ROM0 - BASE + (DFE_LIST - DFE_RAM0):][:32 * DFE_LIST_N]).hexdigest()}},

           "record_variant_guards": [hex(k) for k in VARIANT_GUARDS],
           "picture_records": pics,
           "window": {"stock_height": 3372, "design_height": og["summary"]["sensor"]["window"][1],
                      "record_offsets": {k: hex(v) for k, v in roff.items()}},
           "screen_words": [{"address": s["ram_address"], "stock": s["old"], "new": s["new"], "note": s.get("note", "")} for s in sc["sites"]],
           "screen_design": sc["design"],
           "panel_type": {"rear": hex(PANEL_REAR), "evf": hex(PANEL_EVF), "codes": {"1": "16:9", "2": "4:3", "3": "3:2"}, "expected": {"rear": 3, "evf": 2}},
           "fit_word_16x9_on_3x2_panel": hex(FIT_WORD),
           "ratio_constants": {"address": hex(RATIO), "stock": cp[RATIO - BASE:RATIO - BASE + 8].hex(),
                               "note": "the picture-ratio function's 16:9 constants (mov.w lr, #9; it eq; movs r0, #16): no step of this kit writes them"},
           "ram": {"view": hex(VIEW), "view_note": "first stage +0x14, first-scaler size +0x3c, output +0x48, mode +0x4c (0x54 bytes)",
                   "s_ele_counters": hex(S_ELE), "force_exception_pc": hex(FORCE_PC), "resize_object": hex(RESIZE_OBJECT),
                   "sensor_object": "0x19555cc", "drive_parameter_pointer": "control +0x6bc"},
           "log_state": {"addresses": {k: hex(v) for k, v in LOG_STATE.items()}, "cam_areas": {"cam1": hex(ULOG_CAM1_HDR), "cam3": hex(ULOG_CAM3_HDR)},
                         "note": "work/a9m3_trace/LOG_FILTER.md: debug_byte bit 6 skips both forced exceptions (0x00 stock); debug_sw bit 2 keeps "
                                 "lines flowing after a debug stop; frozen_1 / frozen_2 != 0: the text log was stopped; pause != 0: `alog` paused "
                                 "it; channel3_budget: bytes area 3 has taken (it stops at 0x9ff0)"}}
    assert ref["ratio_constants"]["stock"] == "4ff0090e08bf1020" and len(ref["emulated_stock_records"]) == NMODES
    assert cp[FORCE_PC - BASE:FORCE_PC - BASE + 2] == bytes.fromhex("0060"), "0x51118a is not `str r0, [r0]`"
    assert cp[FIT_WORD - BASE:FIT_WORD - BASE + 4] == bytes.fromhex("03000000")
    (HERE / "a9m3_reference.json").write_text(json.dumps(ref) + "\n", encoding="utf8", newline="\n")
    print(f"a9m3_expected.h: {len(sites)} coprocessor sites ({len(sc['sites'])} of the screen, {len(MODES)} stored records), "
          f"{len(lmr)} libmpr sites, {len(avr)} av-cam sites, {len(dump_ranges)} dump ranges ({sum(k for _, _, k in dump_ranges)} pages), "
          f"{len(text)} bytes of header")


if __name__ == "__main__":
    main()
