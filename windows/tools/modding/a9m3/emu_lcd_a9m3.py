# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
r"""Emulate the A9 III 4.00 screen layout pieces, stock and with lcdfill_a9m3_v1 / lcdfill_a9m3_v2 applied, in Unicorn on the A9 III's own
code. (A9 III port, 2026-11-30; made from build/emu_lcd_a7r5.py, build/emu_lcd_a7cr.py and build/emu_lcd_a1m2.py.)

  C:\Python313\python.exe -B build\emu_lcd_a9m3.py [--save]         (--save writes evidence/a9m3/screen/lcdfill_a9m3_emu.json)

Functions run (cpapp-b.bin 4.00, loaded at 0x108000), each called the way its caller calls it (the layout 0x1fb950, the A7C II's 0x1f9224):
  0x724b64  panel code of an output: (output, accessor) -> 0x1fc0f4; output 1 reads the rear type byte RAM 0x1be9a94 (0x70a1d2), output 2
            the viewfinder's 0x1be9bc4 (0x70a1e4), through the tables 0x1fc198 and 0xdc7b8c
  0x1fb624  fit mode (panel code, picture aspect code)                                (the A7 IV's 0x1e4b78, byte for byte)
  0x1fb84c  picture ratio: (_, w | h << 16, panel code, aspect, [fit, flags, out])    -> out = x, y, w, h  (the A7S III form; flag bit 0 =
            the 100/235 letterbox of a 16:9 picture)
  0x73a78a  the size test of the forced letterbox (0x72549a sets fit = 3 and the flag when it answers 1): a picture record with the
            sizes at +0x38 / +0x3e / +0x40
  0x128530  frame check of cpActAfWindow (the A1 II's form), 0x128d50 of cpActAfWindowRemoteSend and 0x1296f8 of cpActTrackingFrame (the
            A7 IV's form). Each runs with its own rectangle getters (0x698396, 0x69a894, 0x6a4aa8 / 0x6a4b12) and small readers; only the
            three record accessors are stubbed:
              0x6a929e  the live-view record: per output selector s the rectangle (x, y, w, h) at +8s AND at +0xb8 + 8s (the AF-window and
                        tracking getters read +0xb8, the remote-send getter +0), its source frame (x0, y0, w, h) at +0x28 + 8s, the output
                        size at +0x50 + 2s (w) and +0x5a + 2s (h)
              0x698806  the AF-window widgets' record: +0x1cc the panel query (0 -> table row 0, else row 1), +0x1f0 "accept anything" (read
                        by the remote-send check only)
              0x6a4e94  the tracking widget's record: +4 the panel query, +8 the picture aspect
            The output kind is the model's flag word at +0x1e (0x6a71c8: bit 1 -> 2 -> selector 1 = the second output, table row 2; 8 ->
            selector 2, rows by the query; else the rear output); the remote-send check has no selector (always 0). Picture aspect of the
            model: +0x1e58 (AF window), +0x4d8 (remote send); 4 = 16:9 -> column 3 through the map 0xd68140. Grid 640 x 480, tolerance 5.
Panels: 1024 x 682 and 720 x 480 (3:2: the A9 III's rear monitor is 1024 x 682 by Sony's dot count; panel code 1, frame row 1) and
2048 x 1536, 1600 x 1200, 1024 x 768 (4:3: the viewfinder is 2048 x 1536 by its dot count; panel code 0, the second output, frame row 2).
Picture aspect 2 (16:9) is the open-gate live view. Every expected value is asserted. Read-only apart from the evidence file.
"""
import hashlib
import json
import struct
import sys
from pathlib import Path

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE, UC_HOOK_MEM_UNMAPPED
from unicorn import arm_const as A

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "build"))
import locate_file  # noqa: E402

B = 0x108000
IMG = locate_file.locate("a9m3_400", "cpapp-b.bin").read_bytes()
NAMES = ("lcdfill_a9m3_v1", "lcdfill_a9m3_v2")
FILES = {n: ROOT / "modding/designs" / (n + ".json") for n in NAMES}
DESIGNS = {n: json.loads(f.read_text(encoding="utf8")) for n, f in FILES.items()}
RET, STK, OBJ = 0x2810000, 0x2700000, 0x2840000
PANEL_WRAP, FIT, RATIO, FORCE_TEST = 0x724B64, 0x1FB624, 0x1FB84C, 0x73A78A
CHECKS = {"cpActAfWindow 0x128530": 0x128530, "cpActAfWindowRemoteSend 0x128d50": 0x128D50, "cpActTrackingFrame 0x1296f8": 0x1296F8}
AF, RS, TRK = CHECKS
LV_RECORD, AF_RECORD, TRK_RECORD = 0x6A929E, 0x698806, 0x6A4E94
TYPE_REAR, TYPE_EVF = 0x1BE9A94, 0x1BE9BC4
FIT_32, CONST = 0x1FB678, 0x1FB880
TABLES = (0x115D40C, 0x115D484, 0x115D4FC)
REAR = {"3:2 1024x682 (rear monitor)": (1024, 682), "3:2 720x480": (720, 480)}
EVF = {"4:3 2048x1536 (viewfinder)": (2048, 1536), "4:3 1600x1200": (1600, 1200), "4:3 1024x768": (1024, 768)}
ASPECT_169 = 4                                                    # the model's aspect value whose column is 3 (16:9)
R0, E0 = "3:2 1024x682 (rear monitor)", "4:3 2048x1536 (viewfinder)"


class Cp:
    def __init__(self, design=None):
        img = bytearray(IMG)
        if design:
            for s in DESIGNS[design]["sites"]:
                a = int(s["ram_address"], 16)
                assert img[a - B:a - B + 4] == bytes.fromhex(s["old"])
                img[a - B:a - B + 4] = bytes.fromhex(s["new"])
            for g in DESIGNS[design]["guards"]:
                a = int(g["ram_address"], 16)
                assert img[a - B:a - B + len(g["bytes"]) // 2] == bytes.fromhex(g["bytes"])
        self.uc = uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        try:
            uc.ctl_set_cpu_model(A.UC_CPU_ARM_CORTEX_A15)
        except Exception:
            pass
        uc.mem_map(0x100000, 0x2800000)                                  # the image, its RAM (the type bytes at 0x1be9xxx), stack/objects up to 0x2900000
        uc.mem_write(B, bytes(img))
        uc.reg_write(A.UC_ARM_REG_C1_C0_2, uc.reg_read(A.UC_ARM_REG_C1_C0_2) | (0xF << 20))
        uc.reg_write(A.UC_ARM_REG_FPEXC, 0x40000000)
        self.stubs, self.log = {}, []
        uc.hook_add(UC_HOOK_MEM_UNMAPPED, lambda u, acc, addr, sz, v, _: self.log.append(f"unmapped {addr:#x} pc={u.reg_read(A.UC_ARM_REG_PC):#x}") or False)

    def stub(self, addr, fn):
        """fn(uc) -> r0; the stubbed function returns to LR at once"""
        if addr not in self.stubs:
            self.uc.hook_add(UC_HOOK_CODE, lambda u, ad, sz, _: self._run_stub(ad), begin=addr, end=addr)
        self.stubs[addr] = fn

    def _run_stub(self, addr):
        u = self.uc
        u.reg_write(A.UC_ARM_REG_R0, self.stubs[addr](u) & 0xFFFFFFFF)
        u.reg_write(A.UC_ARM_REG_PC, u.reg_read(A.UC_ARM_REG_LR))

    def call(self, fn, regs, stack=()):
        u = self.uc
        sp = STK - 0x800
        for i, v in enumerate(stack):
            u.mem_write(sp + 4 * i, struct.pack("<I", v & 0xFFFFFFFF))
        for r, v in zip((A.UC_ARM_REG_R0, A.UC_ARM_REG_R1, A.UC_ARM_REG_R2, A.UC_ARM_REG_R3), tuple(regs) + (0,) * (4 - len(regs))):
            u.reg_write(r, v & 0xFFFFFFFF)
        u.reg_write(A.UC_ARM_REG_SP, sp)
        u.reg_write(A.UC_ARM_REG_LR, RET | 1)
        u.emu_start(fn | 1, RET, count=200000)
        assert not self.log, self.log
        assert u.reg_read(A.UC_ARM_REG_PC) == RET, hex(u.reg_read(A.UC_ARM_REG_PC))
        return u.reg_read(A.UC_ARM_REG_R0)

    def panel_code(self, output, type_byte):
        self.uc.mem_write(TYPE_REAR if output == 1 else TYPE_EVF, bytes([type_byte]))
        return self.call(PANEL_WRAP, (output, 0))

    def fit(self, panel, aspect):
        return self.call(FIT, (panel, aspect))

    def ratio(self, w, h, panel, aspect, fit=None, flags=0):
        out = OBJ + 0x8000
        self.uc.mem_write(out, bytes(8))
        self.call(RATIO, (0, w | h << 16, panel, aspect), (self.fit(panel, aspect) if fit is None else fit, flags, out))
        return list(struct.unpack("<4H", bytes(self.uc.mem_read(out, 8))))

    def force_test(self, w, h, first=0):
        rec = OBJ + 0x9000
        self.uc.mem_write(rec, bytes(0x80))
        self.uc.mem_write(rec + 0x38, struct.pack("<H", first))
        self.uc.mem_write(rec + 0x3E, struct.pack("<HH", w, h))
        return self.call(FORCE_TEST, (rec,))

    def layout(self, w, h, panel, aspect, rec_size=None):
        """the layout's order (0x1fbbee .. 0x1fbc32): fit, then the forced-letterbox test (fit = 3 and flag 1 when it answers 1), then the ratio
        (the De-Squeeze switch 0x73a7ee between them is taken as off: appFw 4.00 has no De-Squeeze Display setting)"""
        f, flag = self.fit(panel, aspect), 0
        if rec_size and self.force_test(*rec_size):
            f, flag = 3, 1
        return self.ratio(w, h, panel, aspect, fit=f, flags=flag)

    def check(self, which, live, out_w, out_h, kind=0, query=1, aspect=ASPECT_169, accept_all=0, live_b8=None):
        """One frame check; live = (x, y, w, h) in output pixels (written at +8s, and at +0xb8 + 8s unless live_b8 is given); kind = the
        output-kind flags (0 rear, 2 second output, 8); 1 = drawn"""
        u = self.uc
        m, lvr, afr, trr = OBJ + 0x10000, OBJ + 0x14000, OBJ + 0x15000, OBJ + 0x16000
        for a in (m, lvr, afr, trr):
            u.mem_write(a, bytes(0x1000 if a != m else 0x3000))
        u.mem_write(m + 0x1E, struct.pack("<H", kind))
        u.mem_write(m + 0x1E58, struct.pack("<I", aspect))                 # cpActAfWindow's model
        u.mem_write(m + 0x4D8, struct.pack("<I", aspect))                  # cpActAfWindowRemoteSend's model (another class: its own offset)
        sel = {2: 1, 8: 2}.get(kind, 0) if which != RS else 0
        x, y, w, h = live
        u.mem_write(lvr + 8 * sel, struct.pack("<2h2H", x, y, w, h))
        u.mem_write(lvr + 0xB8 + 8 * sel, struct.pack("<2h2H", *(live_b8 or live)))
        u.mem_write(lvr + 0x28 + 8 * sel, struct.pack("<2h2H", 0, 0, out_w, out_h))      # the rectangle is given in output pixels
        u.mem_write(lvr + 0x50 + 2 * sel, struct.pack("<H", out_w))
        u.mem_write(lvr + 0x5A + 2 * sel, struct.pack("<H", out_h))
        u.mem_write(afr + 0x1CC, struct.pack("<I", query))
        u.mem_write(afr + 0x1F0, struct.pack("<I", accept_all))
        u.mem_write(trr + 4, struct.pack("<2I", query, aspect))
        self.stub(LV_RECORD, lambda uc: lvr)
        self.stub(AF_RECORD, lambda uc: afr)
        self.stub(TRK_RECORD, lambda uc: trr)
        return self.call(CHECKS[which], (m,))


def letterbox_ok(v, w, h, ratio):
    """x = 0, full width, height within 4 of w / ratio, centred within 1"""
    return v[0] == 0 and v[2] == w and abs(v[3] - w / ratio) <= 4 and abs(2 * v[1] + v[3] - h) <= 1


def run():
    assert hashlib.sha256(IMG).hexdigest() == DESIGNS["lcdfill_a9m3_v1"]["artifact_sha256"] == DESIGNS["lcdfill_a9m3_v2"]["artifact_sha256"]
    st, v1, v2 = Cp(), Cp("lcdfill_a9m3_v1"), Cp("lcdfill_a9m3_v2")
    res = {"build": "a9m3_400", "image_sha256": DESIGNS["lcdfill_a9m3_v1"]["artifact_sha256"],
           "designs": {n: hashlib.sha256(f.read_bytes()).hexdigest() for n, f in FILES.items()}, "cases": []}
    case = lambda **k: res["cases"].append(k)
    # ---- the panel code of the two outputs from their type bytes (stock code; the designs do not touch it)
    rear_codes = {t: st.panel_code(1, t) for t in (1, 2, 3, 4, 7)}
    evf_codes = {t: st.panel_code(2, t) for t in (1, 2, 3)}
    assert rear_codes == {1: 2, 2: 0, 3: 1, 4: 2, 7: 2} and evf_codes == {1: 2, 2: 0, 3: 0}, (rear_codes, evf_codes)
    assert all(c.panel_code(1, 3) == 1 and c.panel_code(2, 2) == 0 for c in (v1, v2))
    case(what="panel code from the type byte (0x724b64 -> 0x1fc0f4)", rear_output={"type 1": 2, "type 2": 0, "type 3": 1,
         "type 4 or more (counted as 1)": 2}, second_output={"type 1": 2, "type 2 or more (counted as 2)": 0},
         panel_codes={"0": "4:3", "1": "3:2", "2": "16:9"}, expected_on_the_camera={"rear 0x1be9a94": 3, "viewfinder 0x1be9bc4": 2})
    # ---- fit mode: of the 36 (panel code, aspect) pairs exactly one changes, in both designs
    changed = {name: [(p, a, st.fit(p, a), c.fit(p, a)) for p in range(6) for a in range(6) if st.fit(p, a) != c.fit(p, a)] for name, c in (("v1", v1), ("v2", v2))}
    assert changed["v1"] == changed["v2"] == [(1, 2, 3, 0)], changed
    case(what="fit mode, all 36 pairs of panel code 0..5 and picture aspect code 0..5", changed_pairs=1,
         the_one="16:9 picture (code 2) on the 3:2 panel (code 1): 3 letterbox -> 0 fill", v1_equals_v2=True)
    for name, pc in (("3:2 panel (rear monitor)", 1), ("4:3 panel (viewfinder)", 0)):
        got = {"stock": st.fit(pc, 2), "v1": v1.fit(pc, 2), "v2": v2.fit(pc, 2)}
        assert got == ({"stock": 3, "v1": 0, "v2": 0} if pc == 1 else {"stock": 3, "v1": 3, "v2": 3}), got
        case(what="fit mode, 16:9 picture", panel=name, **got)
    assert st.fit(2, 2) == v1.fit(2, 2) == v2.fit(2, 2) == 0 and st.fit(5, 2) == v2.fit(5, 2) == 2          # HDMI's kinds of panel code: untouched
    # ---- the live view: the picture-ratio function with the fit word in force
    views = {}
    for name, (w, h) in REAR.items():
        got = [c.ratio(w, h, 1, 2) for c in (st, v1, v2)]
        assert letterbox_ok(got[0], w, h, 16 / 9) and got[1] == got[2] == [0, 0, w, h], (name, got)
        views[name] = got
        case(what="live view, 16:9 picture (the open-gate frame)", panel=name, stock=got[0], v1=got[1], v2=got[2],
             shown_aspect={"stock": round(got[0][2] / got[0][3], 4), "v1": round(got[1][2] / got[1][3], 4), "v2": round(got[2][2] / got[2][3], 4)},
             note="v1 and v2: the whole 3:2 panel, the true shape of the 32/27-squeezed frame")
    for name, (w, h) in EVF.items():
        got = [c.ratio(w, h, 0, 2) for c in (st, v1, v2)]
        assert got[0] == got[1] and letterbox_ok(got[0], w, h, 16 / 9) and letterbox_ok(got[2], w, h, 1.5) and abs(got[2][2] / got[2][3] - 1.5) < 0.01, (name, got)
        views[name] = got
        case(what="live view, 16:9 picture (the open-gate frame)", panel=name, stock=got[0], v1=got[1], v2=got[2],
             shown_aspect={"stock": round(got[0][2] / got[0][3], 4), "v1": round(got[1][2] / got[1][3], 4), "v2": round(got[2][2] / got[2][3], 4)},
             note="v1 leaves the viewfinder's 16:9 letterbox (the squeezed frame, as on the A7 IV); v2 gives it the 3:2 height")
    for name, (w, h) in list(REAR.items()) + list(EVF.items()):          # every other picture shape is untouched, on every panel
        pc = 1 if name in REAR else 0
        for asp in (0, 1, 3, 4, 5):
            assert st.ratio(w, h, pc, asp) == v1.ratio(w, h, pc, asp) == v2.ratio(w, h, pc, asp), (name, asp)
        assert st.ratio(w, h, pc, 2, fit=3, flags=1) == v1.ratio(w, h, pc, 2, fit=3, flags=1) == v2.ratio(w, h, pc, 2, fit=3, flags=1)   # the 100/235 case
    case(what="live view, other picture aspect codes 0, 1, 3, 4, 5 and the 100/235 case of a 16:9 picture on all five panels", stock_equals_v1_equals_v2=True)
    for name, (w, h) in REAR.items():                                   # v2's ratio words alone on the 3:2 panels (fit left at 3)
        assert v2.ratio(w, h, 1, 2, fit=3) == [0, 0, w, h] and st.ratio(w, h, 1, 2, fit=3) == views[name][0], name
    case(what="v2's ratio words alone on the 3:2 panels (fit left at 3)", stock={n: v[0] for n, v in views.items() if n in REAR},
         v2={n: [0, 0, w, h] for n, (w, h) in REAR.items()}, note="the function clamps the 3:2 height to the panel: fit word and constants agree there")
    # ---- the forced letterbox (2.35:1 recordings): the size test, and the layout's order with it
    forced = {"%dx%d" % s: st.force_test(*s) for s in ((1920, 816), (3840, 1632), (1920, 1080), (3840, 2160), (3840, 2560), (5760, 3840), (4672, 3120))}
    assert forced == {"1920x816": 1, "3840x1632": 1, "1920x1080": 0, "3840x2160": 0, "3840x2560": 0, "5760x3840": 0, "4672x3120": 0}, forced
    assert st.force_test(1920, 816, first=816) == 0                       # +0x38 equal to the height: not forced
    case(what="forced-letterbox size test 0x73a78a (0x72549a then sets fit 3 and the 100/235 flag)", results=forced)
    w, h = REAR[R0]
    lay = {"3840x2560 (open gate)": [c.layout(w, h, 1, 2, (3840, 2560)) for c in (st, v1, v2)],
           "3840x1632 (2.35:1)": [c.layout(w, h, 1, 2, (3840, 1632)) for c in (st, v1, v2)]}
    assert lay["3840x2560 (open gate)"] == [views[R0][0], [0, 0, w, h], [0, 0, w, h]] and lay["3840x1632 (2.35:1)"][0] == lay["3840x1632 (2.35:1)"][1] \
        == lay["3840x1632 (2.35:1)"][2] and letterbox_ok(lay["3840x1632 (2.35:1)"][0], w, h, 2.35), lay
    case(what="the layout's order on the 1024 x 682 panel (fit, forced test, ratio): stock / v1 / v2", results=lay,
         note="a 2.35:1 recording keeps its forced 100/235 letterbox with v1 and v2 (the test overrides the fit word); the open-gate frame fills")
    # ---- the three frame checks, rear output (kind 0, panel query 1 -> row 1)
    for label in CHECKS:
        for name, (w, h) in REAR.items():
            s_live, f_live = views[name][0], views[name][1]
            r = {"stock_tables_stock_view": st.check(label, s_live, w, h), "v1_tables_filled_view": v1.check(label, f_live, w, h),
                 "v2_tables_filled_view": v2.check(label, f_live, w, h), "stock_tables_filled_view": st.check(label, f_live, w, h),
                 "v1_tables_stock_view": v1.check(label, s_live, w, h)}
            assert r == {"stock_tables_stock_view": 1, "v1_tables_filled_view": 1, "v2_tables_filled_view": 1, "stock_tables_filled_view": 0,
                         "v1_tables_stock_view": 0}, (label, name, r)
            case(what="frame check (%s), rear output, table row 1" % label, panel=name, **r,
                 note="stock tables with the filled view fail: the fit word alone would lose the focus frames (the A7 IV's F966)")
            for asp, pic in ((3, 1), (2, 0), (1, 3)):                    # the other columns of row 1 are untouched: a 3:2, 4:3 and 1:1 picture
                lv = st.ratio(w, h, 1, pic)
                assert st.check(label, lv, w, h, aspect=asp) == v1.check(label, lv, w, h, aspect=asp) == v2.check(label, lv, w, h, aspect=asp) == 1, (label, name, asp, lv)
        case(what="frame check (%s), rear output, the 3:2, 4:3 and 1:1 pictures on both 3:2 panels" % label, stock=1, v1=1, v2=1)
    # ---- the two checks that know the second output (kind 2 -> selector 1 -> row 2): the viewfinder
    for label in (AF, TRK):
        for name, (w, h) in EVF.items():
            s_live, t_live = views[name][0], views[name][2]
            r = {"stock_tables_stock_view": st.check(label, s_live, w, h, kind=2), "v1_tables_stock_view": v1.check(label, s_live, w, h, kind=2),
                 "v2_tables_v2_view": v2.check(label, t_live, w, h, kind=2), "v2_tables_stock_view": v2.check(label, s_live, w, h, kind=2),
                 "stock_tables_v2_view": st.check(label, t_live, w, h, kind=2)}
            assert r == {"stock_tables_stock_view": 1, "v1_tables_stock_view": 1, "v2_tables_v2_view": 1, "v2_tables_stock_view": 0, "stock_tables_v2_view": 0}, (label, name, r)
            case(what="frame check (%s), second output (the viewfinder), table row 2" % label, panel=name, **r)
    # the remote-send check has no second output: it reads the rear's rows whatever the flags say
    w, h = REAR[R0]
    assert st.check(RS, views[R0][0], w, h, kind=2) == 1 and v1.check(RS, [0, 0, w, h], w, h, kind=2) == 1 and st.check(RS, views[R0][0], w, h, kind=2, query=0) == 0
    case(what="frame check (%s): no second output; with the flags of one it still reads row 0 or 1 by the query" % RS, stock_row1=1, v1_row1=1, stock_row0=0)
    # ---- which row each panel uses, from the stock geometry alone (the stock camera draws its frames on both screens)
    for label in (AF, TRK):
        w, h = REAR[R0]
        rear_rows = {"row 0 (query 0)": st.check(label, views[R0][0], w, h, query=0), "row 1 (query 1)": st.check(label, views[R0][0], w, h, query=1)}
        w, h = EVF[E0]
        still = st.ratio(w, h, 0, 1)                                     # a 3:2 picture in the viewfinder: centred
        evf_rows = {"row 0 (rear flags, query 0)": st.check(label, still, w, h, kind=0, query=0, aspect=3), "row 2 (second output)": st.check(label, still, w, h, kind=2, aspect=3)}
        assert rear_rows == {"row 0 (query 0)": 0, "row 1 (query 1)": 1} and evf_rows == {"row 0 (rear flags, query 0)": 0, "row 2 (second output)": 1} \
            and still == [0, 85, 2048, 1366], (label, rear_rows, evf_rows, still)
        case(what="frame check (%s), stock: which table row fits each panel's stock view" % label,
             rear_3x2_panel_16x9_view=rear_rows, viewfinder_4x3_panel_3x2_picture=evf_rows, viewfinder_3x2_picture_view=still)
    # ---- which rectangle field each check reads (+0 or +0xb8 of the live-view record): what the designs assume the camera keeps equal
    w, h = REAR[R0]
    s_live, f_live = views[R0][0], views[R0][1]
    r = {lab: {"+0 filled, +0xb8 stock": v1.check(lab, f_live, w, h, live_b8=s_live), "+0 stock, +0xb8 filled": v1.check(lab, s_live, w, h, live_b8=f_live)}
         for lab in CHECKS}
    assert r[AF] == r[TRK] == {"+0 filled, +0xb8 stock": 0, "+0 stock, +0xb8 filled": 1} and r[RS] == {"+0 filled, +0xb8 stock": 1, "+0 stock, +0xb8 filled": 0}, r
    case(what="v1 tables, rear output: the two rectangle fields of the live-view record made to disagree", results=r,
         note="the AF-window (0x698396) and tracking (0x6a4aa8) getters read +0xb8 + 8s, the remote-send getter (0x69a894) +0 + 8s, as on the A7C II / "
              "A7CR. The camera is assumed to keep both at the layout's rectangle (not traced)")
    # ---- the checks' own short cuts (stock code, untouched)
    r = {"AF window, 800 x 600 output, query 1, any rectangle": st.check(AF, (0, 0, 2, 2), 800, 600),
         "tracking, 640 x 480 output, query 1, any rectangle": st.check(TRK, (0, 0, 2, 2), 640, 480),
         "remote send, the record's accept-anything word (+0x1f0) set": st.check(RS, (0, 0, 2, 2), 1024, 682, accept_all=1),
         "AF window, the same word set (the A1 II form does not read it)": st.check(AF, (0, 0, 2, 2), 1024, 682, accept_all=1),
         "AF window, 1024 x 682 output, query 1, the same rectangle": st.check(AF, (0, 0, 2, 2), 1024, 682)}
    assert list(r.values()) == [1, 1, 1, 0, 0], r
    case(what="the checks' short cuts (stock code)", results=r)
    # the third output kind (flag 8 -> selector 2) uses the rear's rows by the query: kept right by v1 as the rear is
    r = {lab: [st.check(lab, views[R0][0], w, h, kind=8), v1.check(lab, [0, 0, w, h], w, h, kind=8), v2.check(lab, [0, 0, w, h], w, h, kind=8)] for lab in (AF, TRK)}
    assert all(v == [1, 1, 1] for v in r.values()), r
    case(what="output kind 8 (rows 0 / 1 by the panel query), 3:2 raster: stock view on stock tables, filled view on v1's and v2's", results=r)
    # ---- if the rear panel were 4:3 after all (type byte 2 -> panel code 0, query 0 -> row 0): what each design would do
    w4, h4 = 800, 600
    got = [c.ratio(w4, h4, 0, 2) for c in (st, v1, v2)]
    rr = {"stock": st.check(AF, got[0], w4, h4, query=0), "v1": v1.check(AF, got[1], w4, h4, query=0), "v2": v2.check(AF, got[2], w4, h4, query=0)}
    assert got[0] == got[1] == [0, 75, 800, 450] and got[2] == [0, 33, 800, 534] and rr == {"stock": 1, "v1": 1, "v2": 0}, (got, rr)
    case(what="NOT the expected panel: a 4:3 rear panel (type 2, row 0), 800 x 600", live_view={"stock": got[0], "v1": got[1], "v2": got[2]}, af_window_frames_drawn=rr,
         note="v1's words are never read (screen stays letterboxed, frames kept); v2 would show 3:2 but hide the rear frames (row 0 is in neither design)")
    # ---- for a later preview-cycle port (not built): the A7C II cycle's states with this body's own ratio function and checks
    cyc = {}
    for label, (n, d), ent, want in (("2:1", (1, 2), (0, 60, 640, 360), 2.0), ("2.25:1", (4, 9), (0, 80, 640, 320), 2.25), ("2.4:1", (5, 12), (0, 90, 640, 300), 2.4)):
        for name, (w, h) in REAR.items():
            c = Cp("lcdfill_a9m3_v1")
            c.uc.mem_write(FIT_32, struct.pack("<I", 3))
            c.uc.mem_write(CONST, struct.pack("<2I", 0x0E00F04F | n << 16, 0x2000BF08 | d << 16))      # moveq.w lr, #n ; it eq; moveq r0, #d
            live = c.ratio(w, h, 1, 2)
            for t in TABLES:
                c.uc.mem_write(t + 0x40, struct.pack("<4H", *ent))
            ok = [c.check(lab, live, w, h) for lab in CHECKS]
            cyc["%s on %s" % (label, name)] = {"live_view": live, "shown_ratio": round(live[2] / live[3], 4), "row_1_entry": list(ent), "accepted_by_the_three_checks": ok}
            assert ok == [1, 1, 1] and abs(live[2] / live[3] / want - 1) < 0.012 and live[0] == 0 and live[2] == w, (label, name, live, ok)
    assert struct.unpack("<2I", IMG[CONST - B:CONST - B + 8]) == (0x0E09F04F, 0x2010BF08)
    case(what="for a later C-key cycle (not built here): fit word 3 and the A7C II cycle's constants 1/2, 4/9, 5/12 at 0x1fb880 / 0x1fb884 give each "
              "letterbox, and the three checks accept it against the A7 IV routine's row 1 entries", results=cyc)
    return res


if __name__ == "__main__":
    res = run()
    for c in res["cases"]:
        print(json.dumps(c))
    print(f"{len(res['cases'])} cases as expected")
    if "--save" in sys.argv:
        out = ROOT / "evidence" / "a9m3" / "screen" / "lcdfill_a9m3_emu.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(res, indent=1) + "\n", encoding="utf8", newline="\n")
        print("wrote", out)
