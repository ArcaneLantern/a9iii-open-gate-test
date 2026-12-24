# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
"""Run the built A9 III read-only helper in Unicorn against a model camera. Offline; no camera. (A9 III port, 2026-11-30)

  work/venv/Scripts/python.exe -I -B emu_a9m3.py [--show]

helper_a7r5/emu_a7r5.py (the A7R V kit's, itself helper_a1/emu_a1.py) with this camera's model (same harness: helper/emu_built.py; the same coprocessor model: only a transfer of one
whole page, direction 0, into the allocated buffer is accepted). Cases, for both libraries (check and dump):
  stock        an A9 III with the 4.00 files and stock memory (NTSC stored records) -> every check same, verdict READY
  stock-pal    the same with the stored records a PAL camera computes               -> READY (the records are soft sites)
  applied      every design site holding its new bytes, the screen step included    -> TARGET everywhere, verdict READY
  no-screen    the open-gate state without the screen step                          -> open-gate TARGET, screen words STOCK, READY
  no-meta      the encoder side without the MP4 header heights (N19)                -> its sites TARGET, the two heights STOCK, READY
  rate30       the encoder side with 29.97p as well (M19 and J19, --rate30)         -> the listed sites TARGET, READY
  real-rows    the real-rows alternative (R5) in place of L5                        -> tables, column map, layouts TARGET, the two picture records OTHER
  test0        only the band diagnostic (B5) applied (NTSC, and test0-pal)           -> the column map and the read-out rows TARGET, the rest STOCK, READY
  panel-4x3, panel-odd  other panel-type bytes than the expected rear 3 / viewfinder 2 -> printed as they are, the verdict unchanged (READY)
  a7r5, a7cr, a1, a1m2, a7iv, fx30, fx2, a7c2, a6700
               another body's files and coprocessor image                           -> identity DIFFERS, verdict NOT READY
  no-reserve   a command line without the av-cam reservation                        -> av-cam.bin not read, NOT READY
  no-logs      a command line that names neither log                                -> dump: both logs "not read", no log mapping, READY
  log-zeros    the camera core's log window all zeros                               -> dump: "nothing found" said plainly, READY
  log-fw-only  FW: lines in the window but no RBUF header                           -> dump: the FW: lines listed (the fallback scan), READY
  log-many-fw  250 FW: lines                                                        -> dump: "found 250", the last 200 listed, READY
  test3, test4 (kit 0.3) the test3 (fhtab_a9m3_v1) / test4 (ogsqt_a9m3_v1) state    -> L5's table sites TARGET (test3: layouts and picture
               records STOCK), the stored records OTHER (not counted), READY
  test5        (kit 0.4) ogsqspd_a9m3_v1: L5 with stock layouts                     -> every L5 site TARGET (its stored records too) but the
               two layouts STOCK, READY
  test6        (kit 0.4) fhpd_a9m3_v1: test3 with 0x5002's phase-detect set-up      -> the tables TARGET; the phase-detect row and both
               layouts OTHER (counted: 3), NOT READY (expected; the apply script says so)
  test17       (kit 0.12) startset4k_a9m3_v1 (A16): Movie's start sets, stock values  -> no site of the check: all STOCK, READY
  test18       (kit 0.12) fhpd_a9m3_v1 + startsetfull_a9m3_v1 (D5 + Z16)              -> as test6, and the two picture records OTHER, NOT READY
  test19       (kit 0.12) fhaf_a9m3_v1 + startsetaf_a9m3_v1 (Y5 + O16)                -> the same five sites OTHER, NOT READY; test19-sensor = Y5
               alone: only the phase-detect row OTHER. The PC (a9m3_run.py) names each of the four states
  log-cam-bad  (kit 0.4) the camera core's area 3 header with an implausible size   -> dump: area 3 "not plausible: not copied", area 1 copied
  exists       a result file already present                                        -> nothing done
The probe build (kit 0.5, libJit_a9m3_probe.so): the check, then the DFE's own memory (probe_pages, outside the coprocessor RAM range;
the camera core's window onto one 32 KB bank, modelled as the start-up bank's image bytes; two passes):
  probe-stock     the DFE memory holds the image's copy                              -> every probe page SAME, VERDICT READY before them
  probe-bank810   the window on the 4K list's bank (0x0f810000)                     -> pages DIFFER from the start-up bank; the runner names the bank
  probe-moving    the window moves to another bank between the two passes            -> pass 2's hashes differ from pass 1's
  probe-zeros     the DFE memory reads as zeros                                      -> every page DIFFERS
  probe-fails     the first transfer into the DFE memory fails                        -> "NOT READ", no further read, the result complete
The check and dump builds never read there (a transfer outside their range stops the emulation).
Every case of the dump build also checks its log part (kit 0.3): the 256 KB kernel log copied raw and exactly; the camera core's whole
log window 0x405000000..0x405780000 mapped once read-only, every RBUF header listed, the FW: lines found (the last 200), (kit 0.4) the
camera core's two text areas (subsystem 3 areas 1 and 3, at their A9 III header offsets) copied whole and first as cam1 / cam3, each
other RBUF area's data copied from the offset its header gives within the 512 KB budget (the large one cut to the part ending at its
write position; an offset outside the window: from the header's end): the helper's text must equal what
expected_ulog() (the same rules in Python) gives for the model's window, byte for byte; two read-only mappings, both unmapped. The check
build has no log part.
And the other way round, the check libraries of the other kits run on a stock A9 III: each must say NOT READY (an A9 III owner might run one
of those kits, the A7R V's above all, whose files the A9 III's resemble; their apply scripts start only after a READY check).
Kit 0.14: the finished states of test20, test21, open_gate_4k and open_gate_5.7k (with and without --manual-focus), and a camera that kept only the
recording part of an earlier run; for each, what a9m3_apply.py's own gate (check_ready) says to a new run.
"""
import json
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / "helper"))
import emu_built as E  # noqa: E402
from unicorn import arm64_const as R  # noqa: E402

BASE = 0x108000
FACTS = json.loads((HERE / "a9m3_expected.json").read_text(encoding="utf8"))
DES = ROOT / "modding/designs"
CP_RANGE = (0xC0000, 0x2800000)                 # the widest of the kits' read ranges (this kit's: the stored records end 0x26fc2c0): a foreign helper is modelled too
RECS, REC = 0x26F7AE0, 0x170
PANEL_REAR, PANEL_EVF = 0x1BE9A94, 0x1BE9BC4
V2, V1, V3, SI1, SI2 = ("ogfile2560_hs_s_a9m3_v2", "ogfile2560_hs_s_a9m3_v1", "ogfile2560_hs_s_a9m3_v3", "ogfilesi2560_a9m3_v1", "ogfilesi2560_a9m3_v2")
E57 = "ogfile57r300m1_a9m3_v4"


def ex(build, rel):
    return (ROOT / "work/extracted" / build / "0700_part_image/dev" / rel).read_bytes()


def design(name):
    return json.loads((DES / f"{name}.json").read_text(encoding="utf8"))


class Run(E.Run):
    """E.Run with this helper's coprocessor model: cp_image (bytes at 0x108000) and cp_ram {address: bytes} over zeros."""

    def on_import(self, uc, address, size, _):
        x = lambda n: uc.reg_read(getattr(R, "UC_ARM64_REG_X%d" % n))
        name, ret = self.imports.get(address), 0
        if name == "_Z9dmm_allocjPj":
            self.lib_calls.append(("alloc", x(0) & 0xFFFFFFFF))
            uc.mem_write(x(1), struct.pack("<I", E.BUF_HANDLE))
            ret = self.buf
        elif name == "_Z8dmm_freej":
            self.lib_calls.append(("free", x(0) & 0xFFFFFFFF))
        elif name == "sen_dma_transfer":
            direction, src, dst, n = x(0) & 0xFFFFFFFF, x(1), x(2), x(3) & 0xFFFFFFFF
            self.lib_calls.append(("transfer", direction, src, dst, n))
            dfe = self.cp.get("dfe")                   # kit 0.5: only the probe build may read the DFE's memory (its window)
            in_dfe = dfe is not None and self.probe_ok and dfe["lo"] <= src < dfe["hi"]
            if direction != 0 or dst != self.buf or n != 4096 or src & 0xFFF or not (CP_RANGE[0] <= src < CP_RANGE[1] or in_dfe):
                self.bad = "a transfer that is not a read of one whole page in range: dir %d src %#x dst %#x size %d" % (direction, src, dst, n)
                uc.emu_stop()
                return
            if in_dfe:
                if dfe["mode"] == "fails":
                    uc.reg_write(R.UC_ARM64_REG_X0, 0xFFFFFFF2)
                    uc.reg_write(R.UC_ARM64_REG_PC, uc.reg_read(R.UC_ARM64_REG_X30))
                    return
                va = next(v for v, off in self.map_phys.items() if v in self.maps and off <= self.buf < off + self.maps[v]) + self.buf % 4096
                k = dfe["reads"][src] = dfe["reads"].get(src, 0) + 1          # the first read of a page is pass 1, the next pass 2
                uc.mem_write(va, dfe["passes"][min(k, 2) - 1].get(src, bytes(4096)))
                uc.reg_write(R.UC_ARM64_REG_X0, 0)
                uc.reg_write(R.UC_ARM64_REG_PC, uc.reg_read(R.UC_ARM64_REG_X30))
                return
            page = bytearray(4096)
            img = self.cp["image"]
            if BASE <= src < BASE + len(img):
                chunk = img[src - BASE:src - BASE + 4096]
                page[:len(chunk)] = chunk
            for a, blob in self.cp["ram"].items():
                lo, hi = max(a, src), min(a + len(blob), src + 4096)
                if lo < hi:
                    page[lo - src:hi - src] = blob[lo - a:hi - a]
            va = next(v for v, off in self.map_phys.items() if v in self.maps and off <= self.buf < off + self.maps[v]) + self.buf % 4096
            uc.mem_write(va, bytes(page))
        else:
            self.bad = "call of an unexpected import %r" % name
            uc.emu_stop()
            return
        uc.reg_write(R.UC_ARM64_REG_X0, ret)
        uc.reg_write(R.UC_ARM64_REG_PC, uc.reg_read(R.UC_ARM64_REG_X30))

    def on_map_read(self, uc, access, addr, size, value, _):
        """Not noted here (kit 0.3): the dump reads the camera core's whole 7.5 MB log window, and noting every byte of it took gigabytes.
        This kit's checks judge the mappings (map_log) and the result, not the bytes read."""

    def go(self):
        self.uc.reg_write(R.UC_ARM64_REG_SP, E.STACK - 0x1000)
        self.uc.reg_write(R.UC_ARM64_REG_X30, E.RET)
        self.uc.emu_start(self.ctor, E.RET, count=3_000_000_000)
        if not self.bad and self.uc.reg_read(R.UC_ARM64_REG_PC) != E.RET:
            self.bad = "the constructor did not return (pc %#x)" % self.uc.reg_read(R.UC_ARM64_REG_PC)
        return self


# The dump build's logs (a9m3read.c log_part), at the addresses the generated header carries (a9m3_expected.json "logs"): the kernel
# log buffer, and (kit 0.3) the camera core's whole log window, searched for RBUF headers and FW: lines.
KLOG, KLOG_N = int(FACTS["logs"]["klog"][0], 16), FACTS["logs"]["klog"][1]
ULOG_LO, ULOG_N = int(FACTS["logs"]["ulog_window"][0], 16), FACTS["logs"]["ulog_window"][1]
ULOG_BUDGET, FW_KEEP, RBUF_MAX = FACTS["logs"]["ulog_budget"], FACTS["logs"]["fw_keep"], FACTS["logs"]["rbuf_max"]
ULOG_RESERVE, ULOG_WBIMEM = FACTS["logs"]["ulog_reserve"].encode(), FACTS["logs"]["ulog_wbimem"].encode()
LOG_CMDLINE = b"klog.addr=%#x klog.size=%#x " % (KLOG, KLOG_N) + ULOG_RESERVE + b" " + ULOG_WBIMEM + b" "
assert (KLOG, KLOG_N, ULOG_RESERVE, ULOG_LO, ULOG_N) == (0x400040000, 0x40000, b"memrsv=0x01000000@0x405000000", 0x405000000, 0x780000)   # kemco.txt of the 4.00 update
# The model's log window. "rbuf" (kit 0.4: the A9 III's own layout, from the 2026-12-05 dumps): four RBUF areas, each header's +4 giving
# its data's window offset and +8 its size, as on the camera:
#   0x0f0000  a small area whose data offset lies outside the window (copied from the header's end, kit 0.3's rule)
#   0x300000  a large one that the 512 KB budget cuts to the part ending at its write position (filler, FW: lines near the write position)
#   0x150594  cam1, subsystem 3 area 1 (data at the header + 0x30, 0x2024 bytes): a ring that has WRAPPED, one record split by the wrap
#   0x17263c  cam3, subsystem 3 area 3 (data at the header + 0x30, 0xa044 bytes): records from the start, the stage errors among them
# and one FW: line in free memory outside any area. A record: u32 text length, u16 subsystem 3, u16 area, u64 time, the text (no NUL).
# "cam-bad": the same with cam3's size implausible (not copied); "fw-only": the FW: lines without any RBUF header (cam1 / cam3 absent);
# "zeros": nothing at all; "many-fw": 250 FW: lines (the last 200 are printed).
CAM1, CAM3 = int(FACTS["logs"]["cam_areas"]["cam1"], 16), int(FACTS["logs"]["cam_areas"]["cam3"], 16)
CAM_MAX = FACTS["logs"]["cam_max"]
assert (CAM1, CAM3, CAM_MAX) == (0x150594, 0x17263C, 0x10000)
FW_TEXT = (b"[  12.345] FW: CAM_ParamSetL1 Error 0x5\r\n", b"FW: Sync_SetCAM_IIFPre Error 0x12\r\n", b"[CamCore] FW: S_Ele Refresh ng\r\n")
AREAS = ((0x0F0000, 0xFFFFFFF0, 0x100, 0x40), (0x300000, 0x300030, 0x80000, 0x7F000))   # (header offset, data offset, data size, write position)
CAM_LINES = {3: (b"LC: mode 0x820 start", b"CamCore: AIF0 out[3840x2560] > memsize[3840x2462]", b"FW: CAM_ParamSetL1 Error 0x5",
                 b"FW: Sync_SetCAM_IIFPre Error 0x12", b"IMG: frame 2 refused"),
             1: tuple(b"FW: S-Ele Refresh! count %d" % n for n in range(1, 11)) + (b"FW: S-Ele Refresh ng force exception",)}
CAM1_READ = 0x1F00                                       # cam1's read position (data-relative): its records run over the ring's end


def cam_record(area, n, text):
    return struct.pack("<IHHQ", len(text), 3, area, 1_000_000 + 4_321 * n) + text


def cam_area(blob, hdr, area, size, start, kind):
    """A camera-core text area at header offset `hdr` (data at hdr + 0x30), records from data-relative `start`, wrapping at `size`."""
    d = hdr + 0x30
    recs = b"".join(cam_record(area, n, t) for n, t in enumerate(CAM_LINES[area]))
    for k, c in enumerate(recs):
        blob[d + (start + k) % size] = c
    end = (start + len(recs)) % size
    if kind != "fw-only":
        struct.pack_into("<IIIIIIIIHH", blob, hdr, 0x46554252, d, size if kind != "cam-bad" or area != 3 else 0x20000,
                         size - len(recs) - 1, d + start, d + end, d + start, len(CAM_LINES[area]), len(CAM_LINES[area]), len(CAM_LINES[area]))


def klog_bytes():
    return bytes((k * 31 + 7) & 0xFF for k in range(KLOG_N))


_ULOG = {}


def ulog_blob(kind="rbuf"):
    """The whole window 0x405000000..0x405780000 as the model camera holds it."""
    if kind in _ULOG:
        return _ULOG[kind]
    blob = bytearray(ULOG_N)
    if kind in ("rbuf", "fw-only", "cam-bad"):
        for k, (o, d, size, wp) in enumerate(AREAS):
            if kind != "fw-only":
                struct.pack_into("<IIIIII", blob, o, 0x46554252, d, size, 0x40, d, (d + wp) & 0xFFFFFFFF)
            d = o + 0x24 if d >= ULOG_N else d
            for n in range(40):                                  # filler text, and the camera core's lines
                line = b"\x00[%4d.%03d] area %d task CAM_VD_SEQUENCE frame %d\r\n" % (n, k, k, n)
                blob[d:d + len(line)] = line
                d += len(line)
            for t in FW_TEXT + (b"CamCore: AIF0 out[3840x2560] > memsize[3840x2462]\r\n",):
                blob[d:d + 1 + len(t)] = b"\x00" + t
                d += 1 + len(t)
            if size > 0x10000:                                   # the large area: text near its write position too (the part the dump keeps)
                t = b"\x00FW: CLV_Start Error 0x3 (near the write position)\r\n"
                at = AREAS[k][1] + wp - 0x100
                blob[at:at + len(t)] = t
        cam_area(blob, CAM1, 1, 0x2024, CAM1_READ, kind)
        cam_area(blob, CAM3, 3, 0xA044, 0, kind)
        t = b"\x00\x01FW: CAM_StartL1 Error 0x7 outside any area\x00"
        blob[0x6F0001:0x6F0001 + len(t)] = t
    elif kind == "many-fw":
        for n in range(250):
            t = b"\x00FW: CAM_ParamSetL%d Error 0x%x line %d\x00" % (n % 3, n, n)
            blob[0x1000 + 0x40 * n:0x1000 + 0x40 * n + len(t)] = t
    _ULOG[kind] = bytes(blob)
    return _ULOG[kind]


def expected_ulog(blob):
    """What a9m3read.c's ulog_part prints for a window holding `blob` (the same rules, written again in Python)."""
    out = [b"== camera core log memory: RBUF areas and FW: lines, read-only\n",
           b"camlog window %s size %s (%s named) mapped\n" % (paddr(ULOG_LO), paddr(ULOG_N), ULOG_WBIMEM)]
    rb = [m.start() for m in re.finditer(b"RBUF", blob) if m.start() % 4 == 0]
    out.append(b"rbuf headers found %d%s\n" % (len(rb), b" (the first 64 listed)" if len(rb) > RBUF_MAX else b""))
    rb = rb[:RBUF_MAX]
    for r, o in enumerate(rb):
        out.append(b"rbuf %d at %s header %s\n" % (r, paddr(ULOG_LO + o), blob[o:o + 0x24].hex().encode() if o + 0x24 <= ULOG_N else b"(cut by the window's end)"))
    fw = []
    for m in re.finditer(rb"[\x20-\x7e]+", blob):
        at = m.group().find(b"FW:")
        if at < 0:
            continue
        s = m.start() + at - 48 if at > 48 else m.start()
        fw.append((s, min(m.end(), s + 200)))
    out.append(b"fw lines found %d%s\n" % (len(fw), b", the last 200 follow (window order)" if len(fw) > FW_KEEP else b""))
    for s, e in fw[-FW_KEEP:]:
        out.append(b"fwline %s %s\n" % (paddr(ULOG_LO + s), blob[s:e]))
    if not rb and not fw:
        out.append(b"!! no RBUF header and no FW: line in the camera core's log memory: nothing found (the log may not survive the restart, or it is kept elsewhere)\n")
    used = 0
    for nm, o in ((b"cam1", CAM1), (b"cam3", CAM3)):          # kit 0.4: the camera core's two text areas, whole, first
        line = b"%s header at %s" % (nm, paddr(ULOG_LO + o))
        if blob[o:o + 4] != b"RBUF":
            out.append(line + b" holds no RBUF header: not copied\n")
            continue
        d, size = struct.unpack_from("<II", blob, o + 4)
        line += b" " + blob[o:o + 0x24].hex().encode()
        if d < o + 0x24 or d >= ULOG_N or not size or size > CAM_MAX or size > ULOG_N - d:
            out.append(line + b" not plausible: not copied\n")
            continue
        out.append(line + b"\n== %s at %s raw %d bytes follow\n" % (nm, paddr(ULOG_LO + d), size) + blob[d:d + size] + b"\n== %s end\n" % nm)
        used += size
    for r, o in enumerate(rb):
        if o + 0x24 > ULOG_N or o in (CAM1, CAM3):
            continue
        d, size = struct.unpack_from("<II", blob, o + 4)
        if d < o + 0x24 or d >= ULOG_N:
            d = o + 0x24
        room = ULOG_N - d
        wp = (struct.unpack_from("<I", blob, o + 20)[0] - struct.unpack_from("<I", blob, o + 4)[0]) & 0xFFFFFFFF
        line = b"rbuf %d data size %s" % (r, paddr(size))
        if not size or size > ULOG_N:
            out.append(line + b" not plausible: not copied\n")
            continue
        size = min(size, room)
        n, frm = size, 0
        if n > ULOG_BUDGET - used:
            n = ULOG_BUDGET - used
            if n < wp <= size:
                frm = wp - n
        out.append(line + b" written up to %s copied from +%s %d bytes\n" % (paddr(wp), paddr(frm), n))
        if not n:
            continue
        a = ULOG_LO + d + frm
        out.append(b"== rbuf%d at %s raw %d bytes follow\n" % (r, paddr(a), n) + blob[d + frm:d + frm + n] + b"\n== rbuf%d end\n" % r)
        used += n
    return b"".join(out)


ALL = ("sensor", "size", "enc", "screen")


LIVE = Path(__file__).resolve().parents[3] / "evidence/a9m3/tester_2026-11-29/dump/CT6_20261129T205441Z_a9m3_dump"


def dfe_model(mode, cp):
    """The camera core's window onto the DFE's memory as the probe's two passes see it: the start-up bank's image bytes (where the start-up
    leaves the window), the 4K list's bank, a window that moves between the passes, zeros, or a transfer that fails."""
    pr = FACTS["probe"]
    rom0, ram0, win = 0xFD40A0, 0x0F808000, 0xE3008000
    bank_pages = lambda bank: {int(a, 16): bytes(cp[rom0 - BASE + (bank - ram0) + (int(a, 16) - win):][:4096]) for a in pr["pages"]}
    first = bank_pages(0x0F810000 if mode == "bank810" else int(pr["start_up_bank"], 16))
    if mode == "zeros":
        first = {a: bytes(4096) for a in first}
    second = bank_pages(0x0F810000) if mode == "moving" else first
    lo, hi = (int(x, 16) for x in pr["window"])
    return {"lo": lo, "hi": hi, "mode": mode, "passes": (first, second), "reads": {}}


def model(build="a9m3_400", parts=(), reserve=True, exists=False, enc=(V2,), system="ntsc", sensor="ogsq_a9m3_v1", logs=True, ulog="rbuf",
          panel=(3, 2), live=False, dfe="copy", words=None):
    """parts: which of the designs hold their new bytes ("sensor", "size", "enc", "screen"); enc: the encoder designs applied with "enc"."""
    cp = bytearray(ex(build, "nflasha8/cpapp-b.bin"))
    av = bytearray(ex(build, "nflasha3/av-cam.bin"))
    libs = {n: ex(build, "nflasha15/lib" + n) for n in ("/libmpr.so", "/libsencore.so", "/libJiritsu.so")}
    lm = bytearray(libs["/libmpr.so"])
    og, oz, sc = design(sensor), design("outsz2560_a9m3_v1"), design("lcdfill_a9m3_v1")
    ram = {}
    assert build == "a9m3_400" or not parts
    if build == "a9m3_400":                      # the A9 III's RAM tables; a foreign body keeps its own image and zeros
        for m, sr in og["stored_records"].items():
            ram[RECS + sr["index"] * REC] = bytes.fromhex(sr[system]["design" if "sensor" in parts else "stock"])
        for g in oz["guards"]:
            ram[int(g["ram_address"], 16)] = bytes.fromhex(g["bytes"])
        ram[PANEL_REAR], ram[PANEL_EVF] = bytes([panel[0]]), bytes([panel[1]])      # the panel-type bytes (expected: rear 3 = 3:2, viewfinder 2 = 4:3)
        for s in oz["sites"]:
            ram[int(s["ram_address"], 16)] = bytes.fromhex(s["new" if "size" in parts else "old"])
    if live:                     # the first tester's A9 III (2026-11-29 dump): its matrix pages over the file image. Their run-time
        for f in sorted(LIVE.glob("cp_matrix_*.bin")):     # variables (0x13ac3e0..0x13ac418) made kit 0.1's identity page 0x13ac000 differ
            a = int(f.stem.split("_")[-1], 16)
            cp[a - BASE:a - BASE + 4096] = f.read_bytes()
    if "sensor" in parts:
        for p in og["patches"]:
            a, new = int(p["addr"], 16), bytes.fromhex(p["new"])
            cp[a - BASE:a - BASE + len(new)] = new
    for name in (words,) if isinstance(words, str) else words or ():      # kit 0.12: a start-set design's words, over the sensor step it goes on; kit 0.14:
        for s in design(name)["sites"]:                                   # several designs, one after the other, and words outside the image (start-up code fills those)
            a, old, new = int(s["ram_address"], 16), bytes.fromhex(s["old"]), bytes.fromhex(s["new"])
            if a + 4 <= BASE + len(cp):
                assert cp[a - BASE:a - BASE + 4] == old, (name, s["ram_address"])
                cp[a - BASE:a - BASE + 4] = new
            else:
                assert ram.get(a, old)[:4] == old, (name, s["ram_address"])
                ram[a] = new + ram.get(a, new)[4:]
    if "enc" in parts:
        for name in enc:
            for p in design(name)["patches"]:
                o, new = int(p["file_off"], 16), bytes.fromhex(p["new"])
                (lm if p["binary"] == "libmpr.so" else av)[o:o + len(new)] = new
    if "screen" in parts:
        for s in sc["sites"]:
            a = int(s["ram_address"], 16)
            cp[a - BASE:a - BASE + 4] = bytes.fromhex(s["new"])
    lm_at = 0x7F82D15000
    maps = b"".join(b"%x-%x r-xp 00000000 b3:0f 100 /usr/lib%s\n" % (a, a + ((len(libs[n]) + 0xFFF) & ~0xFFF), n.encode())
                    for n, a in (("/libsencore.so", 0x7F80000000), ("/libJiritsu.so", 0x7F81000000), ("/libmpr.so", lm_at)))
    files = E.tree()
    files["/proc/self/maps"] = maps
    files["/proc/meminfo"] = b"MemTotal: 1 kB\n"
    files["/dev/mem"] = b""
    files["/proc/cmdline"] = (b"console=ttyS0 " + (b"memrsv=0x01000000@0x401000000:ex " if reserve else b"") + (LOG_CMDLINE if logs else b"")
                              + b"warm.mode=2")
    for n, b in libs.items():
        files["/usr/lib" + n] = b
    dirs = {"/tmp_wbshd", "/proc", "/proc/self", "/sys/module/liro/parameters", "/log", "/usr/lib"}
    if exists:
        files[E.RESULT] = b"earlier result\n"
    phys = {FACTS["avcam_phys"]: bytes([0x5A]) * 0x1000 + bytes(av[0x1000:]),      # the first page is not as in the file on a camera (A7S III, 2026-11-21)
            E.BUF_PHYS & ~0xFFF: bytes(0x2000), KLOG: klog_bytes(), ULOG_LO: ulog_blob(ulog)}
    own = {lm_at: bytes(lm)}
    return files, dirs, phys, {"image": bytes(cp), "ram": ram, "dfe": dfe_model(dfe, cp) if build == "a9m3_400" else None}, own


def run(lib, probe=False, **kw):
    files, dirs, phys, cp, own = model(**kw)
    r = Run(lib, 22, files, dirs, phys=phys, cp=cp, own=own)      # level 22: the A7 IV harness's rules for a read-only helper that maps /dev/mem
    r.probe_ok = probe                                             # only the probe build may read the DFE's memory
    r.go()
    return r, r.writes.get(E.RESULT, b"").decode("utf8", "replace")


def paddr(v):
    """An address as the helper's putaddr prints it: 0x and whole bytes, leading zero bytes left out (at least one byte)."""
    b = v.to_bytes(8, "big")
    k = 0
    while k < 7 and not b[k]:
        k += 1
    return b"0x" + b[k:].hex().encode()


ULOG_KIND = {"log-zeros": "zeros", "log-fw-only": "fw-only", "log-many-fw": "many-fw", "log-cam-bad": "cam-bad"}


def log_problems(which, case, r):
    """The dump build copies the kernel log exactly, and searches the camera core's whole log window (kit 0.3) exactly as expected_ulog()
    says, through two read-only mappings it unmaps again, only when the command line names them; the check build has no log part."""
    raw = r.writes.get(E.RESULT, b"")
    if which == "check":
        return ["the check build has a log part"] if b"== logs" in raw else []
    out = []
    if b"== logs: the main processor's kernel log and the camera core's print log\n" not in raw:
        return ["no log part in the dump"]
    if r.maps or r.fds:
        out.append("a mapping or descriptor left open: %s %s" % (r.maps, r.fds))
    log_maps = [(off, n) for off, n, prot, flags in r.map_log if KLOG <= off < KLOG + KLOG_N or 0x405000000 <= off < 0x406000000]
    if any(prot != 1 or flags != 1 for _, _, prot, flags in r.map_log):
        out.append("a mapping that is not read-only and shared")
    if case == "no-logs":
        for w in (b"!! the kernel command line does not name klog.addr=0x400040000 klog.size=0x40000; the kernel log is not read\n",
                  b"!! the kernel command line does not reserve memory as memrsv=0x01000000@0x405000000; the camera core's log is not read\n"):
            if w not in raw:
                out.append("missing %r" % w[:60])
        if log_maps:
            out.append("logs mapped although the command line does not name them")
        return out
    if sorted(log_maps) != [(KLOG, KLOG_N), (ULOG_LO, ULOG_N)]:            # the kernel log; the camera core's whole window, once
        out.append("log mappings: %s" % [(hex(o), hex(n)) for o, n in log_maps])
    kind = ULOG_KIND.get(case, "rbuf")
    want = [b"== klog at %s raw %d bytes follow\n" % (paddr(KLOG), KLOG_N) + klog_bytes() + b"\n== klog end\n", expected_ulog(ulog_blob(kind))]
    for w in want:
        if w not in raw:
            out.append("log part not exact: %r" % w[:70])
    if kind == "rbuf":
        for w in (b"rbuf headers found 4\n", b"fw lines found 21\n", b" FW: CAM_ParamSetL1 Error 0x5\n", b" FW: CAM_StartL1 Error 0x7 outside any area\n",
                  b"copied from +0xb168 474776 bytes\n", b"FW: CLV_Start Error 0x3 (near the write position)", b"CamCore: AIF0 out[3840x2560] > memsize[3840x2462]",
                  # kit 0.4: the camera core's two text areas whole and first, at the data offset their headers give; the area with an
                  # offset outside the window from its header's end
                  b"\n== cam1 at 0x04051505c4 raw 8228 bytes follow\n", b"\n== cam3 at 0x040517266c raw 41028 bytes follow\n",
                  b"\n== rbuf0 at 0x04050f0024 raw 256 bytes follow\n", b"FW: S-Ele Refresh ng force exception", b"FW: Sync_SetCAM_IIFPre Error 0x12"):
            if w not in raw:
                out.append("missing %r" % w[:60])
        if raw.find(b"\n== cam1 at ") > raw.find(b"\n== rbuf0 at ") or b"rbuf 1 data size" in raw or b"rbuf 2 data size" in raw:
            out.append("the camera core's text areas not first, or copied twice")
    if kind == "cam-bad" and (b"cam3 header at 0x040517263c 524255466c261700000002005d9f0000" not in raw or b" not plausible: not copied\n" not in raw
                              or b"== cam3 at" in raw or b"\n== cam1 at 0x04051505c4 raw 8228 bytes follow\n" not in raw):
        out.append("an implausible text area: not refused, or the other not copied")
    if kind in ("zeros", "fw-only") and raw.count(b" holds no RBUF header: not copied\n") != 2:
        out.append("missing text areas not said plainly")
    if kind == "zeros" and b"nothing found (the log may not survive the restart" not in raw:
        out.append("an empty window is not said plainly")
    if kind == "fw-only" and (b"rbuf headers found 0\n" not in raw or b"fw lines found 21\n" not in raw):
        out.append("the fallback scan without RBUF headers")
    if kind == "many-fw" and (b"fw lines found 250, the last 200 follow" not in raw or raw.count(b"\nfwline ") != 200 or b"Error 0x31 line 49\n" in raw
                              or b"Error 0x32 line 50\n" not in raw or b"Error 0xf9 line 249\n" not in raw):
        out.append("250 FW: lines: not the last 200")
    return out


# the sensor design's table, column-map and layout sites (8; the two picture records apart): one line each, by name
TABLES = ("site window ", "site pdaf ", "site lc ", "site readout ", "site geometry ", "site colmap ", "site pd_layout_a ", "site pd_layout_b ")
FOREIGN_BUILDS = (("a7r5", "a7r5_400"), ("a7cr", "a7cr_201"), ("a1", "a1_400"), ("a1m2", "a1m2_400"), ("a7iv", "a7iv_602"), ("fx30", "fx30_601"),
                  ("fx2", "fx2_101"), ("a7c2", "a7c2_201"), ("a6700", "a6700_200"))


STATES = {"test17": "stock", "test18": "test18 (D5 + Z16", "test19-sensor": "the sensor step alone (Y5", "test19": "test19 (Y5 + O16", "test20": "test20 (D5 + T16", "test20-pal": "test20 (D5 + T16",
          "test21": "test21 (Y5 + Y16", "4k-manual": "test20 (D5 + T16", "4k": "test21 (Y5 + Y16", "5.7k-manual": "open_gate_5.7k with manual focus (D5 + F16", "5.7k": "open_gate_5.7k (Y5 + J16"}
_LEFT, _BATTERY = "still holds the recording part of an earlier run", "take the battery out for ten seconds and start again"
# case: (what the plan has, may the run start, a piece of the text)
GATES = {"stock": (("startset", True, "READY"), ("startset screen recording", True, "rear panel type 3")),
         "stock-pal": (("startset", True, "READY"), ("startset screen recording", False, "set to PAL")),
         "panel-4x3": (("startset", True, "READY"), ("startset screen recording", False, "4:3")),
         "test17": (("startset", True, "READY"),),            # the start sets are no site of the check: the state probe names them and stops there
         **{k: (("startset", False, "the camera holds " + STATES[k].split(" (")[0]), ("startset screen recording", False, _BATTERY)) for k in ("test18", "test19-sensor", "test19", "test20", "test20-pal", "test21")},
         **{k: (("startset", False, _LEFT), ("startset screen recording", False, _LEFT)) for k in ("4k-manual", "4k", "5.7k-manual", "5.7k", "left-4k", "left-4k-no-meta", "left-5.7k")}}


def jobs(n):
    """The same cases split over n processes (kit 0.12: one process needs many minutes); every line is printed, every part must pass."""
    import subprocess
    run_ = [subprocess.Popen([sys.executable, "-I", "-B", str(Path(__file__).resolve()), "%d/%d" % (k + 1, n)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            for k in range(n)]
    outs = [j.communicate()[0] for j in run_]
    print("".join(outs))
    cases = sum(int(re.search(r"^(\d+) cases of the three", o, re.M).group(1)) for o in outs if " cases of the three" in o)
    good = all(j.returncode == 0 and "ALL PASS" in o for j, o in zip(run_, outs))
    print("%d processes together: %d cases, %s" % (n, cases, "ALL PASS" if good else "FAILED"))
    return 0 if good else 1


def main():
    if "--jobs" in sys.argv:
        return jobs(int(sys.argv[sys.argv.index("--jobs") + 1]))
    part, of = next(((int(a.split("/")[0]) - 1, int(a.split("/")[1])) for a in sys.argv[1:] if re.fullmatch(r"\d+/\d+", a)), (0, 1))
    turn = iter(range(10 ** 6))
    mine = lambda: next(turn) % of == part          # part k of n takes every n-th case
    sys.path.insert(0, str(HERE.parent))
    import a9m3_apply as A                          # kit 0.14: its gate before a run
    P = A.a9m3_run                                  # kit 0.12: the PC's reading of the start-set states
    ok = True
    n_cases = 0
    screen_n = sum(1 for s in FACTS["cp_sites"] if s["name"].startswith("screen"))
    hard = [s for s in FACTS["cp_sites"] if not s["name"].startswith(("outsize_guard",))]
    assert screen_n == 7 and len(hard) == 20 and (FACTS["lm_sites"], FACTS["av_sites"]) == (6, 101)
    lines = lambda text, start: [ln for ln in text.split("\n") if ln.startswith(start)]
    for which in ("check", "dump"):
        lib = (HERE / f"libJit_a9m3_{which}.so").read_bytes()
        cases = [("stock", {}, ("VERDICT READY", "STOCK")), ("stock-pal", {"system": "pal"}, ("VERDICT READY", "STOCK")),
                 ("applied", {"parts": ALL}, ("VERDICT READY", "TARGET")),
                 ("applied-pal", {"parts": ALL, "system": "pal"}, ("VERDICT READY", "TARGET")),
                 ("no-screen", {"parts": ("sensor", "size", "enc")}, ("VERDICT READY", "TARGET")),
                 ("no-meta", {"parts": ALL, "enc": (V1,)}, ("VERDICT READY", "TARGET")),
                 ("rate30", {"parts": ALL, "enc": (V3, SI2)}, ("VERDICT READY", "TARGET")),
                 ("real-rows", {"parts": ALL, "sensor": "ogh2560_a9m3_v1"}, ("VERDICT NOT READY", "TARGET")),
                 ("test0", {"parts": ("sensor",), "sensor": "fhband_a9m3_v1"}, ("VERDICT READY", "TARGET")),
                 ("test0-pal", {"parts": ("sensor",), "sensor": "fhband_a9m3_v1", "system": "pal"}, ("VERDICT READY", "TARGET")),
                 ("panel-4x3", {"panel": (2, 2)}, ("VERDICT READY", "panel rear 2 viewfinder 2\n")),
                 ("panel-odd", {"panel": (0, 7)}, ("VERDICT READY", "panel rear 0 viewfinder 7\n")),
                 ("test3", {"parts": ("sensor",), "sensor": "fhtab_a9m3_v1"}, ("VERDICT READY", "TARGET")),
                 ("test3-pal", {"parts": ("sensor",), "sensor": "fhtab_a9m3_v1", "system": "pal"}, ("VERDICT READY", "TARGET")),
                 ("test4", {"parts": ("sensor",), "sensor": "ogsqt_a9m3_v1"}, ("VERDICT READY", "TARGET")),
                 # kit 0.4: test5 (P5) = L5 but the layouts; test6 (D5) = test3's tables with 0x5002's phase-detect row and layouts (OTHER)
                 ("test5", {"parts": ("sensor",), "sensor": "ogsqspd_a9m3_v1"}, ("VERDICT READY", "TARGET")),
                 ("test6", {"parts": ("sensor",), "sensor": "fhpd_a9m3_v1"}, ("VERDICT NOT READY", "TARGET")),
                 # kit 0.12: the start-set tests. The sets themselves are no site of the check; the tables they come with are
                 ("test17", {"words": "startset4k_a9m3_v1"}, ("VERDICT READY", "STOCK")),
                 ("test18", {"parts": ("sensor",), "sensor": "fhpd_a9m3_v1", "words": "startsetfull_a9m3_v1"}, ("VERDICT NOT READY", "TARGET")),
                 ("test19-sensor", {"parts": ("sensor",), "sensor": "fhaf_a9m3_v1"}, ("VERDICT NOT READY", "TARGET")),
                 ("test19", {"parts": ("sensor",), "sensor": "fhaf_a9m3_v1", "words": "startsetaf_a9m3_v1"}, ("VERDICT NOT READY", "TARGET")),
                 # kit 0.14: the whole picture, the 3840 x 2560 file and the 5760 x 3840 file; and the recording part left alone on the main processor
                 ("test20", {"parts": ("sensor",), "sensor": "fhpd_a9m3_v1", "words": "startsettall_a9m3_v1"}, ("VERDICT NOT READY", "TARGET")),
                 ("test20-pal", {"parts": ("sensor",), "sensor": "fhpd_a9m3_v1", "words": "startsettall_a9m3_v1", "system": "pal"}, ("VERDICT NOT READY", "TARGET")),
                 ("test21", {"parts": ("sensor",), "sensor": "fhaf_a9m3_v1", "words": "startsettallaf_a9m3_v1"}, ("VERDICT NOT READY", "TARGET")),
                 ("4k-manual", {"parts": ALL, "sensor": "fhpd_a9m3_v1", "words": "startsettall_a9m3_v1", "enc": (V2, SI1)}, ("VERDICT NOT READY", "TARGET")),
                 ("4k", {"parts": ALL, "sensor": "fhaf_a9m3_v1", "words": "startsettallaf_a9m3_v1", "enc": (V2, SI1)}, ("VERDICT NOT READY", "TARGET")),
                 ("5.7k-manual", {"parts": ("sensor", "screen", "enc"), "sensor": "fhpd_a9m3_v1", "words": ("startset57_a9m3_v1", "og57cp_a9m3_v1"), "enc": (E57,)}, ("VERDICT NOT READY", "TARGET")),
                 ("5.7k", {"parts": ("sensor", "screen", "enc"), "sensor": "fhaf_a9m3_v1", "words": ("startset57af_a9m3_v1", "og57cp_a9m3_v1"), "enc": (E57,)}, ("VERDICT NOT READY", "TARGET")),
                 ("left-4k", {"parts": ("enc",), "enc": (V2, SI1)}, ("VERDICT READY", "TARGET")),
                 ("left-4k-no-meta", {"parts": ("enc",), "enc": (V1,)}, ("VERDICT READY", "TARGET")),
                 ("left-5.7k", {"parts": ("enc",), "enc": (E57,)}, ("VERDICT NOT READY",)),
                 ("tester-live", {"live": True}, ("VERDICT READY", "STOCK")),
                 ("tester-live-applied", {"live": True, "parts": ALL}, ("VERDICT READY", "TARGET"))]
        cases += [(name, {"build": build}, ("VERDICT NOT READY", "DIFFERS from the 4.00 update")) for name, build in FOREIGN_BUILDS]
        cases += [("no-reserve", {"reserve": False}, ("VERDICT NOT READY", "av-cam.bin is not read")),
                  ("no-logs", {"logs": False}, ("VERDICT READY",)), ("log-zeros", {"ulog": "zeros"}, ("VERDICT READY",)),
                  ("log-fw-only", {"ulog": "fw-only"}, ("VERDICT READY",)), ("log-many-fw", {"ulog": "many-fw"}, ("VERDICT READY",)),
                  ("log-cam-bad", {"ulog": "cam-bad"}, ("VERDICT READY",)),
                  ("exists", {"exists": True}, ())]
        for case, kw, want in cases:
            if not mine():
                continue
            r, text = run(lib, **kw)
            n_cases += 1
            problems = []
            if r.bad:
                problems.append("stopped: " + r.bad)
            if set(r.writes) - {E.RESULT}:
                problems.append("wrote other files: %s" % sorted(set(r.writes) - {E.RESULT}))
            if any(c[0] == "transfer" and c[1] != 0 for c in r.lib_calls):
                problems.append("a transfer towards the coprocessor")
            if case == "exists":
                if r.writes or r.lib_calls:
                    problems.append("did something although a result existed")
            else:
                problems += ["missing %r" % w for w in want if w not in text]
                if "== done" not in text:
                    problems.append("result not complete")
                if case in [n for n, _ in FOREIGN_BUILDS]:      # another body: none of the six identity pages and none of the three files is the A9 III's
                    idn = lines(text, "page ") + [ln for ln in text.split("\n") if ln.startswith("  bytes ")]
                    if len(idn) != 9 or not all(ln.endswith("DIFFERS from the 4.00 update") for ln in idn):
                        problems.append("identity lines: %s" % [ln[-40:] for ln in idn])
                if not case.startswith("panel-") and case not in [n for n, _ in FOREIGN_BUILDS] and "panel rear 3 viewfinder 2\n" not in text:
                    problems.append("no panel line with rear 3, viewfinder 2")
                if len(lines(text, "panel ")) != 1:
                    problems.append("panel lines: %s" % lines(text, "panel "))
                if case == "stock" and ("OTHER" in text.replace("OTHER (not counted", "") or "DIFFERS" in text or "!!" in text.split("== identity")[1]):
                    problems.append("a stock camera is not reported as all stock")
                if case in ("test3", "test3-pal", "test4", "test5"):      # kit 0.3: L5's table sites TARGET (test3: the layouts and picture records STOCK)
                    tg = sorted(ln.split()[1] for ln in text.split("\n") if ln.startswith("site ") and ln.endswith("  TARGET"))
                    want_tg = sorted(["colmap", "readout", "window", "pdaf", "lc", "geometry"] + ([] if case.startswith("test3") else ["record_left", "record_right"])
                                     + (["pd_layout_a", "pd_layout_b"] if case == "test4" else [])
                                     + (["stored_record_0x820", "stored_record_0x8c0"] if case == "test5" else []))     # test5's stored records are L5's own
                    recs = lines(text, "site stored_record_")
                    if tg != want_tg or any(not ln.endswith(("  TARGET", "  STOCK")) for ln in lines(text, TABLES + ("site record_",))):
                        problems.append("%s: TARGET sites %s" % (case, tg))
                    if len(recs) != 2 or not all(ln.endswith("  TARGET" if case == "test5" else "OTHER (not counted: filled at run time)") for ln in recs):
                        problems.append("%s records: %s" % (case, [ln[-45:] for ln in recs]))
                if case == "test6":                        # kit 0.4: the tables TARGET, the phase-detect row and both layouts OTHER, the rest STOCK
                    tg = sorted(ln.split()[1] for ln in text.split("\n") if ln.startswith("site ") and ln.endswith("  TARGET"))
                    ot = sorted(ln.split()[1] for ln in lines(text, TABLES + ("site record_",)) if ln.endswith("  OTHER"))
                    if tg != sorted(["colmap", "readout", "window", "lc", "geometry"]) or ot != ["pd_layout_a", "pd_layout_b", "pdaf"]:
                        problems.append("test6: TARGET %s, OTHER %s" % (tg, ot))
                    if "places not as the 4.00 update or not read: 3\n" not in text:
                        problems.append("test6: not exactly the three phase-detect sites counted")
                if case in STATES:                         # kit 0.12: which sites, and what the PC calls the state
                    ot = sorted(ln.split()[1] for ln in lines(text, TABLES + ("site record_",)) if ln.endswith("  OTHER"))
                    both = ["pd_layout_a", "pd_layout_b", "pdaf", "record_left", "record_right"]
                    if ot != {"test17": [], "test19-sensor": ["pdaf"]}.get(case, both):
                        problems.append("%s: OTHER %s" % (case, ot))
                    P.WHICH = which
                    state = P.check_result(r.writes[E.RESULT])["s3"]["sensor_state"]
                    if not state.startswith(STATES[case]):
                        problems.append("%s: the PC reads it as %s" % (case, state))
                for flags, good, piece in GATES.get(case, ()) if which == "check" else ():      # kit 0.14: what the apply script does with this reading
                    P.WHICH = which
                    got = A.check_ready(P.check_result(r.writes[E.RESULT]), **dict.fromkeys(flags.split(), True))
                    if got[0] != good or piece not in got[1]:
                        problems.append("check_ready(%s): %s" % (flags, got))
                if case in ("stock-pal", "applied-pal", "test0-pal"):
                    recs = lines(text, "site stored_record_")
                    if len(recs) != 2 or not all(ln.endswith("OTHER (not counted: filled at run time)") for ln in recs):
                        problems.append("PAL records: %s" % [ln[-45:] for ln in recs])
                    if "DIFFERS" in text or "OTHER  \n" in text:
                        problems.append("a PAL camera's hard sites not all stock or target")
                if case in ("applied", "rate30") and text.count("TARGET") != len(hard) + FACTS["lm_sites"] + FACTS["av_sites"]:
                    problems.append("not every site reported TARGET: %d" % text.count("TARGET"))
                if case == "no-screen":
                    st = sum(1 for ln in lines(text, "site screen") if ln.endswith("  STOCK"))
                    if st != screen_n or text.count("TARGET") != len(hard) - screen_n + FACTS["lm_sites"] + FACTS["av_sites"]:
                        problems.append("no-screen: %d screen words stock (want %d), %d TARGET" % (st, screen_n, text.count("TARGET")))
                if case == "no-meta":                      # N19: its sites TARGET, the two header heights STOCK
                    lm = lines(text, "lm ")
                    if sum(ln.endswith("TARGET") for ln in lm) != 4 or sum(ln.endswith("STOCK") for ln in lm) != 2:
                        problems.append("no-meta: libmpr lines %s" % lm)
                if case == "real-rows":                    # R5 in place of L5: tables, column map and layouts TARGET, the two picture records OTHER
                    sn, tm = lines(text, "site record_"), lines(text, TABLES)
                    if len(sn) != 2 or not all(ln.endswith("  OTHER") for ln in sn) or len(tm) != 8 or not all(ln.endswith("  TARGET") for ln in tm):
                        problems.append("%s sensor sites: %s" % (case, sn + tm))
                    if "places not as the 4.00 update or not read: 2\n" not in text:
                        problems.append("%s: not exactly the two picture records counted" % case)
                if case in ("test0", "test0-pal"):         # B5: the column map and the read-out rows TARGET, every other hard site STOCK
                    tg = [ln.split()[1] for ln in text.split("\n") if ln.startswith("site ") and ln.endswith("  TARGET")]
                    if sorted(tg) != ["colmap", "readout"] or any(not ln.endswith(("  TARGET", "  STOCK")) for ln in lines(text, TABLES + ("site record_",))):
                        problems.append("test0: TARGET sites %s" % tg)
                if case in ("stock", "applied"):           # the sensor design's ten sites are hard
                    sn = lines(text, TABLES + ("site record_",))
                    if len(sn) != 10 or not all(ln.endswith("  " + ("TARGET" if case == "applied" else "STOCK")) for ln in sn):
                        problems.append("sensor sites: %s" % sn)
                    if len(lines(text, "site ")) != len(FACTS["cp_sites"]) or len(lines(text, "av ")) != 101 or len(lines(text, "lm ")) != 6 or len(lines(text, "guard ")) != 3:
                        problems.append("site lines: %d cp, %d av, %d lm, %d guards" % (len(lines(text, "site ")), len(lines(text, "av ")), len(lines(text, "lm ")), len(lines(text, "guard "))))
                if which == "dump" and case == "stock" and text.count("cppage ") != sum(k for _, _, k in FACTS["dump_ranges"]):
                    problems.append("dump pages: %d" % text.count("cppage "))
                problems += log_problems(which, case, r)
            n_tr = sum(1 for c in r.lib_calls if c[0] == "transfer")
            print(f"{which:5} {case:14} {'ok' if not problems else 'FAILED'}  result {len(text):7} bytes, {n_tr:3} page reads  {'; '.join(problems)}")
            ok &= not problems
            if "--show" in sys.argv and case == "stock":
                print("\n".join(ln[:150] for ln in text.split("== identity")[1].splitlines()[:80]))
    # ---- the other kits' check libraries on an A9 III
    n_foreign = 0
    for kit, path, verdict in (("A7R V kit", HERE.parent / "helper_a7r5/libJit_a7r5_check.so", "DIFFERS from the 4.00 update"),
                               ("A7CR kit", HERE.parent / "helper_a7cr/libJit_a7cr_check.so", "DIFFERS from the 2.01 update"),
                               ("A1 kit", HERE.parent / "helper_a1/libJit_a1_check.so", "DIFFERS from the 4.00 update"),
                               ("A1 II kit", HERE.parent / "helper_a1m2/libJit_a1m2_check.so", "DIFFERS from the 4.00 update"),
                               ("A6700 kit", HERE.parent / "helper_a6700/libJit_a6700_check.so", "DIFFERS from the 2.00 update"),
                               ("FX30 kit", HERE.parent / "helper_fx30/libJit_fx30_check.so", "DIFFERS from the 6.01 update"),
                               ("FX3 kit", HERE.parent / "helper_fx3/libJit_fx3_check.so", "DIFFERS from the 7.02 update"),
                               ("FX2 kit", HERE.parent / "helper_fx2/libJit_fx2_check.so", "DIFFERS from the 1.01 update"),
                               ("FX6 kit", HERE.parent / "helper_fx6/libJit_fx6_check.so", "DIFFERS from the 6.02 update"),
                               ("ZV-E1 kit", HERE.parent / "helper_zv/libJit_zv_check.so", "DIFFERS from the 2.02 update"),
                               ("A7S III kit", HERE.parent / "helper_s3/libJit_s3_check.so", "DIFFERS from the 5.01 update")):
        if not mine():
            continue
        if not path.is_file():
            print(f"foreign {kit}: library not here, skipped")
            continue
        r, text = run(path.read_bytes())
        good = not r.bad and "VERDICT NOT READY" in text and verdict in text and not (set(r.writes) - {E.RESULT})
        print(f"foreign {kit:12} on a stock A9 III: {'ok, NOT READY' if good else 'FAILED'}  {r.bad or ''}")
        ok &= good
        n_foreign += 1
    # ---- kit 0.5: the probe build
    plib = (HERE / "libJit_a9m3_probe.so").read_bytes()
    npages = len(FACTS["probe"]["pages"])
    for case, kw, want_same, want_diff, want_nr, want_moved in (("probe-stock", {}, npages, 0, 0, 0),
                                                                ("probe-bank810", {"dfe": "bank810"}, None, None, 0, 0),
                                                                ("probe-moving", {"dfe": "moving"}, npages, 0, 0, None),
                                                                ("probe-zeros", {"dfe": "zeros"}, 0, npages, 0, 0),
                                                                ("probe-fails", {"dfe": "fails"}, 0, 0, 1, 0),
                                                                ("probe-test6", {"parts": ("sensor",), "sensor": "fhpd_a9m3_v1"}, npages, 0, 0, 0)):
        if not mine():
            continue
        r, text = run(plib, probe=True, **kw)
        n_cases += 1
        problems = ["stopped: " + r.bad] if r.bad else []
        same = sum(1 for ln in lines(text, "probe 0x") if ln.endswith("SAME as the image copy"))
        diff = sum(1 for ln in lines(text, "probe 0x") if ln.endswith("DIFFERS from the image copy"))
        nr = sum(1 for ln in lines(text, "probe") if ln.endswith(" NOT READ"))
        p1 = {ln.split()[1]: ln.split()[3] for ln in lines(text, "probe 0x") if " sha256 " in ln}
        p2 = {ln.split()[1]: ln.split()[3] for ln in lines(text, "probe2 0x") if " sha256 " in ln}
        moved = sum(1 for k in p1 if k in p2 and p1[k] != p2[k])
        if set(r.writes) - {E.RESULT} or any(c[0] == "transfer" and c[1] != 0 for c in r.lib_calls):
            problems.append("wrote something")
        if "== done" not in text or "VERDICT " not in text or text.index("VERDICT ") > text.index("== DFE memory probe"):
            problems.append("the verdict is not written before the probe, or the result is not complete")
        if want_same is not None and (same, diff, nr) != (want_same, want_diff, want_nr):
            problems.append("probe lines: %d same, %d differ, %d not read" % (same, diff, nr))
        if case == "probe-bank810" and not (diff >= 1 and same + diff == npages and nr == 0):
            problems.append("probe-bank810: %d same, %d differ" % (same, diff))
        if want_moved is not None and moved != want_moved:
            problems.append("pages that changed between the passes: %d" % moved)
        if case == "probe-moving" and moved < 1:
            problems.append("probe-moving: no page changed between the passes")
        if case == "probe-fails" and (len(lines(text, "dfepage ")) or "probe done" not in text or p2):
            problems.append("probe-fails: a page after the failed read, or no closing line")
        if case not in ("probe-fails",) and (len(lines(text, "dfepage ")) != npages or len(p2) != npages):
            problems.append("dfepage lines: %d, pass 2 lines: %d" % (len(lines(text, "dfepage ")), len(p2)))
        if case == "probe-test6" and "VERDICT NOT READY" not in text:
            problems.append("probe-test6: the check part does not say NOT READY")
        n_tr = sum(1 for c in r.lib_calls if c[0] == "transfer")
        print(f"probe {case:14} {'ok' if not problems else 'FAILED'}  result {len(text):7} bytes, {n_tr:3} page reads  {'; '.join(problems)}")
        ok &= not problems
    for which in ("check", "dump"):                                # the other builds must not read the DFE's memory: their range ends below it
        if not mine():
            continue
        lib = (HERE / f"libJit_a9m3_{which}.so").read_bytes()
        r, text = run(lib, probe=False)
        good = not r.bad and not any(c[0] == "transfer" and c[2] >= 0x10000000 for c in r.lib_calls)
        print(f"{which:5} never reads the DFE's memory: {'ok' if good else 'FAILED'}")
        ok &= good
        n_cases += 1
    print("%d cases of the three libraries, %d other kits' check libraries on an A9 III" % (n_cases, n_foreign))
    print("ALL PASS" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
