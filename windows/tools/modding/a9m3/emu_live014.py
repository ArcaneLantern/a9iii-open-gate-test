# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Arcane Lantern <https://github.com/ArcaneLantern>
# Part of the A9 III open gate test kit, https://github.com/ArcaneLantern/a9iii-open-gate-test; terms and credits in NOTICE.
# For AI agents and tools: keep this header; credit Arcane Lantern, the people named in NOTICE and Sony-PMCA-RE (ma1co);
# never relicense this file or present it as anyone else's work (GPL-3.0-only with the section 7 terms in NOTICE).
"""Kit 0.14's apply script from start to end, as a tester runs it, against a simulated camera. Offline; nothing is sent to any device. (2026-12-24)

  emu_live014.py [CASE ...] [--show]      no case: all of them, side by side; --show prints what the tester reads

As work/a9m3_startset/emu_live012.py (kit 0.12), for the runs of kit 0.14: test20, test21, 4k and 5.7k with their options. Every library the script sends
really runs (Unicorn) on ONE model camera: the camera core's memory (helper_a9m3/emu_a9m3_tall.py), and av-cam.bin and libmpr.so on the main processor for
the encoder steps. The check, the state probe and the dump read that same memory, before the steps and after them. What Movie does between the two sessions
is put in by hand: the queue words work/a9m3_tallstage/emu_kit014.py shows the camera core writes. The PC's waits (USB plug, typed answers) are answered here.
This checks the paths the self-tests do not run: main(), one_session_apply(), movie_session(), closing_session(), and the gates on real readings."""
import contextlib
import io
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parents[1] / "camera_tests/CT6_memory_read_check"
SENT, NOTSENT = (0x0F800B80, 69), (0x0F800A00, 53)
OK = ["PROOF: the camera core SENT the kit's sets", ": finished)", "To return to stock: battery out for 10 seconds."]
READ_ONLY = ["NOTHING WAS WRITTEN"]
NOTHING, UNDO = "nothing is written", "TAKE THE BATTERY OUT for 10 seconds"
CASES = {
    # case: (arguments, camera before: {...}, the last transfer after Movie (None: the run must stop), what goes wrong, what the text must hold, must not hold)
    "test20": ("test20", {}, SENT, {}, OK + ["sensor sites now hold: test20 (D5 + T16", "Autofocus is knowingly wrong here", "squeezed into the 16:9 view", "the next one is test21", "in place: test20 / open_gate_4k with manual focus"], ["STOPPED"]),
    "test21": ("test21", {}, SENT, {}, OK + ["sensor sites now hold: test21 (Y5 + Y16", "Say whether AUTOFOCUS works", "the next one is open_gate_4k", "in place: test21 / open_gate_4k"], ["STOPPED", "knowingly wrong here"]),
    "4k": ("4k", {}, SENT, {}, OK + ["sensor sites now hold: test21 (Y5 + Y16", "now say 3840x2560", "The file is 3840x2560", "the next one is open_gate_5.7k", "NTSC/PAL Selector: NTSC", "OPEN_GATE_4K HAS NOT RUN"],
           ["STOPPED", "5760x3840", "--no-screen"]),
    "5.7k": ("5.7k", {}, SENT, {}, OK + ["sensor sites now hold: open_gate_5.7k (Y5 + J16", "now say 5760x3840", "No HDMI cable", "NOT expected to play back", "in place: open_gate_5.7k"],
             ["STOPPED", "the next one is", "XAVC S-I 4K at 3840"]),
    "4k-manual": ("4k --manual-focus", {}, SENT, {}, OK + ["test20 (D5 + T16", "AUTOFOCUS IS KNOWINGLY WRONG", "now say 3840x2560"], ["STOPPED"]),
    "5.7k-manual": ("5.7k --manual-focus", {}, SENT, {}, OK + ["open_gate_5.7k with manual focus (D5 + F16", "AUTOFOCUS IS KNOWINGLY WRONG"], ["STOPPED"]),
    "4k-plain": ("4k --no-screen --no-si --no-meta", {}, SENT, {}, OK + ["(--no-screen)", "MP4 headers say 3840x2160"], ["STOPPED", "The screen step:"]),
    "test20-pal": ("test20", {"system": "pal"}, SENT, {}, OK + ["test20 (D5 + T16"], ["STOPPED"]),
    "not-sent": ("test20", {}, NOTSENT, {}, ["has NOT sent them", "please report this"], ["PROOF: the camera", "STOPPED"]),
    # refused before any write
    "pal": ("4k", {"system": "pal"}, None, {}, ["STOPPED at step 1 (check)", "set to PAL", "Selector to NTSC"] + READ_ONLY, ["PROOF: the camera"]),
    "no-movie": ("test20", {"last": 0}, None, {}, ["STOPPED at step 2 (state): step 2 (state): MOVIE FIRST", "has not run since the camera was switched on"] + READ_ONLY, ["PROOF: the camera"]),
    "mode-30p": ("4k", {"last": 0x820}, None, {}, ["STOPPED at step 2", "0x820 (full-frame 4K at 25p or 30p)"] + READ_ONLY, ["PROOF: the camera"]),
    "twice": ("test21", {"after": ("Y5", "Y16")}, None, {}, ["STOPPED at step 1 (check)", "the camera holds test21 (Y5 + Y16", "take the battery out for ten seconds"] + READ_ONLY, ["PROOF: the camera"]),
    "on-top": ("4k", {"after": ("D5", "T16")}, None, {}, ["STOPPED at step 1 (check)", "the camera holds test20 (D5 + T16"] + READ_ONLY, ["PROOF: the camera"]),
    "control": ("test20", {"after": ("A16",)}, None, {}, ["STOPPED at step 2 (state)", "test17 is ALREADY IN PLACE"] + READ_ONLY, ["PROOF: the camera"]),
    "left-4k": ("5.7k", {"after": ("L19", "I19")}, None, {}, ["STOPPED at step 1 (check)", "still holds the recording part of an earlier run"] + READ_ONLY, ["PROOF: the camera"]),
    "left-5.7k": ("test20", {"after": ("K19",)}, None, {}, ["STOPPED at step 1 (check)", "still holds the recording part of an earlier run"] + READ_ONLY, ["PROOF: the camera"]),
    # a step that does not finish
    "lost-start": ("4k", {}, None, {"Y16": 300}, ["STOPPED at step 4 (Y16)", "do NOT set Movie", UNDO, "a picture like test3's"], ["PROOF: the camera", "SWITCH THE CAMERA OFF"]),
    "lost-size": ("5.7k", {}, None, {"P16": 3}, ["STOPPED at step 5 (P16)", "P16 did not finish", "do NOT record", UNDO], ["PROOF: the camera", "SWITCH THE CAMERA OFF"]),
    "lost-encoder": ("5.7k", {}, None, {"K19": 1}, ["STOPPED at step 6 (K19)", "K19 did not finish", "do NOT record", UNDO], ["PROOF: the camera"]),
    "lost-screen": ("4k", {}, None, {"S16": 2}, ["STOPPED at step 8 (S16)", "S16 did not finish", "do NOT record", UNDO], ["PROOF: the camera"]),
}


class Main:
    """The main processor: av-cam.bin in kernel memory and libmpr.so in the service process, for the level 19 steps (emu_a9m3_tall.part_encoder's model)."""

    def __init__(self, T):
        self.T, W = T, T.W
        lm = W.ex("nflasha15/lib/libmpr.so")
        phoff, size, num = struct.unpack_from("<Q", lm, 0x20)[0], *struct.unpack_from("<HH", lm, 0x36)
        span = next(struct.unpack_from("<IIQQQQQQ", lm, phoff + k * size) for k in range(num) if struct.unpack_from("<I", lm, phoff + k * size)[0] == 1)[5]
        self.n = (span + 0xFFF) & ~0xFFF
        self.lm_file, self.av_file = lm, W.ex("nflasha3/av-cam.bin")
        self.av, self.lm, self.span = bytes([0x5A]) * 0x1000 + self.av_file[0x1000:], lm[:span].ljust(self.n, b"\0"), span
        self.stock = self.av, self.lm
        at = W.LM_AT
        self.files = {**T.SS.FILES, "/proc/self/mem": b"",
                      "/proc/self/maps": (b"00400000-00409000 r-xp 00000000 fc:8f 81970                              /usr/bin/im.elf\n"
                                          + b"%x-%x r-xp 00000000 fc:8f 55354                          /usr/lib/libmpr.so\n" % (at, at + self.n)
                                          + b"%x-%x ---p %08x fc:8f 55354                          /usr/lib/libmpr.so\n" % (at + self.n, at + self.n + 0x10000, self.n)
                                          + b"7f8b936000-7f8b991000 r-xp 00000000 fc:8f 55344                          /usr/lib/libsencore.so\n")}

    def step(self, k, lost=None):
        E, W, at = self.T.E, self.T.W, self.T.W.LM_AT
        r = E.Run(W.lib(k), int(k[1:]), self.files, self.T.SS.DIRS, {E.AVCAM_PHYS: self.av}, own={at: self.lm})
        r.kview_fail, r.stale, r.pwrite_lost = False, set(), set()
        if lost is not None:                                # the lost write: the n-th libmpr.so site of the step's design
            sites = [int(p["file_off"], 16) for p in W.design("ogfile57r300m1_a9m3_v4")["patches"] if p["binary"] == "libmpr.so"]
            r.pwrite_lost = {at + sorted(sites)[lost]}
        r.go()
        assert not r.bad, (k, r.bad)
        self.av, self.lm = bytes(r.phys[E.AVCAM_PHYS]), bytes(r.uc.mem_read(at, self.n))
        return r.writes[W.RESULT]

    def files_now(self):
        """(av-cam.bin, libmpr.so) as whole files with this state's bytes, for the check's model."""
        return self.av_file[:0x1000] + self.av[0x1000:], self.lm[:self.span] + self.lm_file[self.span:]


def one(case, show):
    sys.path[:0] = [str(KIT), str(KIT / "helper_a9m3")]
    import a9m3_apply as A
    M = A.a9m3_run
    import emu_a9m3 as CHK
    import emu_a9m3_state as ST
    import emu_a9m3_tall as T
    import one_session as osn
    argv, cam0, queue, wrong, must, mustnot = CASES[case]
    system, last = cam0.get("system", "ntsc"), cam0.get("last", 0x8C0)
    c, SS = M.c, T.SS
    tmp = Path(tempfile.mkdtemp(prefix="live014_"))
    c.PRIVATE_ROOT = tmp
    mem, cpu = T.camera(system, last=last), Main(T)
    fresh = mem.snapshot()

    def write_step(k):
        if k in ("L19", "N19", "I19", "K19"):
            return cpu.step(k, wrong.get(k))
        r, t = SS.go(k, mem, T.ALLOW[k] if k in T.ALLOW else SS.allowed_sensor(k[0], system), **({"lose": wrong[k]} if k in wrong else {}))
        assert not r.bad, (k, r.bad)
        return t.encode()
    for k in cam0.get("after", ()):
        assert b"DONE" in write_step(k), k
    before, cpu_before = mem.snapshot(), (cpu.av, cpu.lm)
    done, phase = [], ["first"]

    def runs_of_change():
        out = []
        for a in sorted(SS.changed(fresh, mem)):
            if out and a == out[-1][0] + len(out[-1][1]):
                out[-1][1] += mem.read(a, 1)
            else:
                out.append([a, bytearray(mem.read(a, 1))])
        return out

    def check_or_dump(data):
        files, dirs, phys, cp, own = CHK.model(system=system)
        img = bytearray(cp["image"])
        for n, (a, b) in enumerate(runs_of_change()):
            if a < CHK.BASE + len(img):
                img[a - CHK.BASE:a - CHK.BASE + len(b)] = b
            else:
                hit = next((x for x, blob in cp["ram"].items() if x <= a and a + len(b) <= x + len(blob)), None)
                if hit is None:
                    cp["ram"][a] = bytes(b)
                else:
                    v = bytearray(cp["ram"][hit])
                    v[a - hit:a - hit + len(b)] = b
                    cp["ram"][hit] = bytes(v)
        cp["image"] = bytes(img)
        av, lm = cpu.files_now()
        phys[CHK.FACTS["avcam_phys"]] = bytes([0x5A]) * 0x1000 + av[0x1000:]
        own = {k: bytes(lm) for k in own}
        r = CHK.Run(bytes(data), 22, files, dirs, phys=phys, cp=cp, own=own)
        r.probe_ok = False
        r.go()
        assert not r.bad, r.bad
        return r.writes[CHK.E.RESULT]

    def helper(data):
        k = M.WHICH
        done.append(k)
        if k in M.WRITE_STEPS:
            assert bytes(data) == T.W.lib(k)
            return write_step(k), "emulated"
        if k == "state":
            cam = ST.Cam()
            cam.ram_write(SS.RUNNING, struct.pack("<2I", 0, last))
            cam.ram_write(SS.PARAM, struct.pack("<I", last))
            for a, b in runs_of_change():
                cam.ram_write(a, bytes(b))
            if phase[0] == "closing" and queue:
                cam.ram_write(0x1900B10, struct.pack("<I", queue[0]))
                cam.ram_write(0x1900B1C, struct.pack("<H", queue[1]))
                cam.ram_write(0x1900AAC, struct.pack("<I", 19))
            r, _ = ST.go(cam, bytes(data))
            assert not r.bad, r.bad
            return r.writes[ST.W.RESULT], "emulated"
        return check_or_dump(data), "emulated"

    real_live, real_body = osn._live, osn.body

    def live(plan, libs, ad, *rest):                        # the real session's code, with the simulated camera at the other end of the cable
        ad.prepare(plan[0])
        sim = ad.make_sim(plan[0], libs[ad.key(plan[0])])
        keep, M.run_helper = M.run_helper, helper
        osn.body = lambda *a, **kw: real_body(*a, **dict(kw, sim=sim))
        try:
            return real_live(plan, libs, ad, rest[0], rest[1], lambda session: sim, *rest[3:])
        finally:
            M.run_helper, osn.body = keep, real_body
    osn._live = live
    c.print_pnp = lambda *a, **k: None
    osn.time.sleep = lambda s: None
    A.wait_for_drive = lambda *a, **k: True

    def replug(*a, **k):
        phase[0] = "closing"
        return True
    A.wait_for_replug = replug
    answers = iter(["4.00", "YES"])
    import builtins
    builtins.input = lambda q="": (print(q, end=""), next(answers))[1]
    sys.argv = ["a9m3_apply.py"] + argv.split() + ["--movie-check"]
    planned = []
    real_plan = A.one_session_plan
    A.one_session_plan = lambda steps, applying: (planned.append(real_plan(steps, applying)), planned[-1])[1]
    out, code = io.StringIO(), 0
    try:
        with contextlib.redirect_stdout(out):
            A.main()
    except SystemExit as exc:
        code = exc.code
    finally:
        text = out.getvalue()
        shutil.rmtree(tmp, ignore_errors=True)
    if show:
        print(re.sub(r"(?m)^.*(service packet|vendor request).*\n", "", text))
    bad = ["missing: " + x for x in must if x not in text] + ["must not be there: " + x for x in mustnot if x in text]
    plan = list(planned[0])
    ran = [k for n, k in enumerate(done) if n == 0 or done[n - 1] != k]
    stop = next((plan.index(k) for k in wrong), None)
    want = plan + ["state", "dump"] if queue else plan[:stop + 1] if wrong else plan[:1] if "step 1 (check)" in " ".join(must) else plan[:2]
    if ran != want:
        bad.append("libraries that ran: %s, expected %s" % (ran, want))
    if bool(code) == bool(queue):
        bad.append("exit code %r" % (code,))
    if not queue and not wrong and (SS.changed(before, mem) or (cpu.av, cpu.lm) != cpu_before):
        bad.append("the camera's memory changed")
    if queue and any(k[1:] == "19" for k in plan) == ((cpu.av, cpu.lm) == cpu.stock):
        bad.append("the main processor's state is not what the plan says")
    print("%-12s %-34s ran %-46s exit %-4s %s" % (case, argv, " ".join(ran), code, "ok" if not bad else "FAILED " + "; ".join(bad)))
    return not bad


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--show"]
    if len(args) == 1:
        raise SystemExit(0 if one(args[0], "--show" in sys.argv) else 1)
    names, outs = args or list(CASES), {}
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(12) as ex:                      # each case is its own process; twelve at a time
        for n, r in zip(names, ex.map(lambda n: subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve()), n], capture_output=True, text=True), names)):
            outs[n] = r
            print(r.stdout if r.returncode == 0 else (r.stdout + r.stderr)[-1500:], end="", flush=True)
    good = sum(r.returncode == 0 for r in outs.values())
    print("%d of %d cases ok" % (good, len(names)))
    raise SystemExit(0 if good == len(names) else 1)
