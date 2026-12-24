# Sony A9 III (ILCE-9M3) open gate test kit — firmware 4.00

**UNTESTED as a whole.** Only test0 and test1 (kit 0.2, 2026-12-04), test3 and test4 (kit 0.3, 2026-12-05), test5 and test6
(kit 0.4, 2026-12-06), test7, test8 and test9 (kit 0.5, 2026-12-06), test10 (kit 0.6, 2026-12-06: it wrote nothing, see Kit 0.7),
probe_register (kit 0.7, 2026-12-08, read-only), test12 (kit 0.8, 2026-12-09: it wrote nothing to the front end, then the camera
restarted in Movie, see Kit 0.9), probe_state (kit 0.10, 2026-12-16, read-only) and test15 and test16 (kit 0.11, 2026-12-21) have
run on a camera. Everything else, kit 0.12's test17, test18 and test19 too, was built from the A9 III's own firmware 4.00 files and
checked in emulation only. It is a test kit for people who accept that. This is kit 0.13; every launcher shows the kit version when
it starts.

## Kit 0.13 (2026-12-24): the keep-log option no longer writes a byte that the camera saves

**The tests are kit 0.12's, unchanged: go on with test17, test18, test19 (next section).** Only the `--keep-log` option and its put back
changed.

**If you ever ran a `_keep_log` launcher (or ticked Keep the log in the app) from kit 0.4 to 0.12, do this once:**

1. Run `keep_log_putback`. Look at its second step, `K17`: if it says NOTHING TO DO, you are finished.
2. If `K17` says DONE, the camera still has to save the value: unplug USB. Set Movie and leave the live view running for about 20
   seconds. Open the menu, change any one setting and change it back. Take one still photo. Then switch the camera off **with the power
   switch** and wait 10 seconds.
3. To check: take the battery out for 10 seconds, switch on, and run it once more. `K17` must say NOTHING TO DO. If it says DONE again,
   the old value had come back: repeat step 2.

**Why.** That option set one byte (`0x1b03136`) in a block of settings that the camera saves when it is switched off with the power switch,
and loads at every start. If that happened, taking the battery out does not undo it, although this kit said it did. The camera core would
then go on without its two forced restarts: after a fault it could freeze instead of restarting. This was read from the firmware. On the
one A9 III that ran the option (2026-12-06 and 2026-12-09) the byte read 0, Sony's value, in every later dump, so it was not kept there:
the kit asked for a battery pull right after those runs, and a battery pull skips the saving.

**What 0.13 does.** The option now changes two branches of the camera core's code instead (step `N16`, in memory only), so that it always
takes the way past its forced restarts. The byte stays as it is. A battery pull undoes it. `keep_log_putback` puts the branches back
(`N17`) and then the byte, if it is set (`K17`). The old step `K16` is no longer sent.

The new steps are **emulated only**: Sony's own two functions make the same calls and writes with the new step as with the old one. One
thing the emulation cannot show: whether the camera core picks up the changed branches at once. If it does not, a refused mode restarts
the camera as it does without the option.

**The phone app in this kit is still 0.12:** leave its **Keep the log (tests)** box off, and use a computer for the put back.

## Kit 0.12 (2026-12-23): the full-height values go out with every frame, and the other stages count the same rows

**What kit 0.11 showed** (run 2026-12-21, thank you, and for the photo): test15 gave the stock picture. test16 gave the full height,
but purple and with horizontal breaks: the same picture as test6. Both times the camera core had sent the longer record set (44
records), and it did not restart. So the way in works: what this kit puts into the camera core's memory does get sent to the front
end. An offline study of the whole chain (nothing was run on a camera) then found three things we had wrong:

- **The wrong set.** The set that test15 and test16 made longer goes out when Movie **ends**. The full-height values arrived after the
  picture was over, and the next Movie start loaded the stock values again. That was our mistake. Nobody needs to run test16 again:
  it cannot show anything new.
- **Missing values.** The front end needs 97 values for the full height. Kit 0.11 had 83 of them, and five of those were two rows off.
- **The other stages.** The sensor, the front end, the picture stage and the autofocus stage must all count the same rows. In test6 and
  test16 the sensor sent 114 blocks of rows, but the front end was still set up for the stock 96 and dropped 3 of every 19. Those are
  the five breaks. The picture stage and autofocus were not set up for 114 blocks either.

**What 0.12 does.** Two other small record sets go out with **every frame** of Movie, just before the front end starts on that frame.
The new tests make those two sets longer. Everything is written into the camera core's own memory, never into the front end and never
into the firmware: the longer sets go into memory that is not used after start-up (the step checks every byte there first), and the two
words that switch them on are written last. If anything goes wrong before that, the step puts back what it wrote. It lasts until the
camera is switched off.

| Launcher | Steps | What it does | Expected in Movie |
|---|---|---|---|
| `test17_start_sets_control` | A16 | the longer sets carry the front end's **own** 4K values (the control) | **exactly the stock picture** |
| `test18_start_sets_full_height` | D5 + Z16 | test6's sensor step, the 97 full-height values with every frame, and the picture stage counting the same rows | **no breaks**, normal colours, a normal 16:9 picture that shows about 9 % more of the scene above and less below. **Autofocus is wrong on purpose in this test: focus by hand** |
| `test19_start_sets_autofocus` | Y5 + O16 | the same, with autofocus set up for the full height as well | test18's picture, with working autofocus |

We expect the purple to go away together with the breaks. That is a conclusion from the study; nobody has seen it yet. The picture is
still a 16:9 window in these tests. The whole 3:2 picture is the next step, once test18 looks right.

**Movie first.** The two sets serve every Movie format, and the new values fit only one: **full-frame 4K at 24p** (23.98p). So the kit
first reads which Movie mode ran last since the camera was switched on, and writes nothing unless it was that one. That is why you visit
Movie once before each test. 25p, 30p, 50p, 60p, S&Q, APS-C S35 and SteadyShot Active are refused.

**Order of work** (the same for each test):

1. Take the battery out for 10 seconds, put it back and switch on. SteadyShot **Off**, APS-C S35 Shooting **Off**, Proxy Recording
   **off**, USB Connection Mode **Mass Storage (MSC)**. No USB cable yet.
2. Set the dial to **Movie**: File Format XAVC HS 4K or XAVC S 4K, **24p**. Wait for the picture and take a photo of the screen (a tripod
   helps). That is the stock view to compare with.
3. Set the dial back to **Still** (mode dial on P, A, S or M) and wait 10 seconds. Then connect the USB cable. Change no setting from
   here on, and keep the camera switched on until the script says it is finished.
4. Run `test17_start_sets_control` (`windows\test17_start_sets_control.cmd`, `macos/test17_start_sets_control.command` or
   `linux/test17_start_sets_control.sh`; in the app: **Test 17**). In one connection it runs two read-only checks and then the test's
   own steps.
5. When it asks: unplug, set the dial to Movie, look for ten seconds, take a photo, record 2 seconds. Then plug the cable in again, still
   in Movie. A last session follows by itself; it only reads. Its **PROOF** line must say that the camera core SENT the kit's sets.
6. Switch the camera off: that removes the test (there is no put back launcher). Send the newest folders in `windows/camera_private`
   (from the app: the log export) and both photos.
7. **Only if test17 looked exactly stock and its PROOF line said SENT:** the same from step 1 with `test18_start_sets_full_height`
   (in the app: **Test 18**). In step 5 press REC **only if the picture is right**: no band, no breaks, normal colours.
8. **Only if test18's picture was right:** the same from step 1 with `test19_start_sets_autofocus` (in the app: **Test 19**).

If the front end does not follow, test18 should show a band at the bottom, as test5 did (do not press REC then), and test19 should
restart the camera, as test1 did. A restart is harmless: the camera comes back stock. If the view freezes or stays black, replug USB if
the camera still answers, so that the script can take its last session; then switch the camera off.

test15 and test16 are withdrawn: their launchers and the app's buttons are gone, and the scripts refuse them. Everything that was
withdrawn before stays withdrawn. Please do not run `open_gate_apply` yet.

## Kit 0.11 (2026-12-17, run 2026-12-21, withdrawn in 0.12): the camera core sends a longer record set

(The launchers named here were removed in kit 0.12: see above.)

Kit 0.10 showed that the front end's memory is asleep whenever a USB session can reach it, so nothing written through its window can be
trusted. We then traced, offline, what the camera does when it enters Movie. Besides the 4K list, the camera core itself sends small
register **record sets** into the front end, from its own memory, with its own locks and at the right moment. That is a way in that does
not need the front end awake: change what the camera core sends, not the front end.

Kit 0.11 made one of those sets longer (44 records: 25 new ones, then the 19 stock ones), in camera-core memory that is not used after
start-up, and switched it on with one word written last. `test15_record_set` carried the 4K list's own values (a control), and
`test16_record_set_tall` test6's sensor step with the 4K list's values for the full sensor height. Both ran on 2026-12-21: the camera
core sent the 44 records, but the set we had picked goes out when Movie ends, so the values never met a picture (see Kit 0.12).

## Kit 0.10 (2026-12-16, run the same day): one read-only probe: is the front end's memory awake, and is its window in use?

**What it showed** (run 2026-12-16, stills and Movie 4K 24p standby, thank you, and for the fix below):

- In both runs the front end's memory was **asleep** (self-refresh) in all 12 samples, with nothing holding it awake, while the live
  picture was on. It had been woken for the Movie entry (at the higher rate) and put back to sleep after it. So a USB session always
  meets that memory asleep. (Correction, kit 0.12: we first read this as "the memory sleeps while Movie runs". The camera's own words say
  that Movie is not running any more by the time a USB session reads them. While the picture runs, every frame passes through that
  memory.)
- Both of the camera core's window locks were **free** in every sample: the camera does not use the window between mode changes.
- The window showed the same data in stills and Movie, for 8-byte and 4 KB reads alike, and none of the front end's banks.
- Nothing changed during the four seconds of either run. That the Movie picture was not open gate is expected: this kit changes
  nothing.
- The tester found and fixed an error: the runner could not write its record file (`manifest.json`) after a `probe_state` run. The
  same fix is in this kit's `a9m3_run.py`, and its self-test now checks that every run's record can be written.

**Why.** After kit 0.8 we went through the camera's own software offline (nothing was run on a camera). Two findings matter:

- The camera core uses the front end's window only while it holds one of its own locks, and the front end's memory only answers
  while it is awake. Kit 0.7's pages from your camera say the front end's memory was **asleep** (self-refresh) in stills and in Movie
  standby, with nothing holding it awake. That would explain why the window has never shown what the camera's lists put there.
- The camera's built-in debug shell cannot be reached by the kit: it listens only on an internal serial port, and it is off in a
  normal start.

**What 0.10 does.** One new launcher, **`probe_state`** (in the app: **State probe**). It is **read-only**: it writes nothing in the
camera's memory, settings or firmware. Over about four seconds it reads, 12 times:

- the front end's memory power state (asleep, awake, or awake at the higher rate), the counts that hold it awake, and its last
  change;
- the camera core's two locks on the window: free or held, and whether anything is waiting for them;
- the window register (8 bytes, as kit 0.7 did).

Between those samples it reads the 32 KB behind the window, twice, and some single 8-byte words of it (only if 8-byte transfers are
exact on ordinary memory), to see whether a small read shows the same as a page read.

**Order of work:**

1. Cold boot (battery out for 10 seconds). Switch on in stills (the Still/Movie/S&Q dial on Still; P, A, S or M). USB Connection
   Mode: Mass Storage (MSC). Connect the USB cable.
2. Run `probe_state` (`windows\probe_state.cmd`, `macos/probe_state.command` or `linux/probe_state.sh`). Enter the firmware version
   shown in the camera's menu (4.00).
3. Without switching off: set the dial to Movie (full-frame 4K 24p), wait 10 seconds in standby **without recording**, unplug and
   replug the USB cable, and run `probe_state` again.
4. For each run, note whether the screen showed the live picture.
5. Send the two newest folders in `windows/camera_private` (from the app: the log export).

It only reads, as `probe_register` did. If the camera stops or restarts anyway: take the battery out for 10 seconds, switch on in
stills, run `dump_info`, and send that folder too.

Kit 0.10 left everything else unchanged from kit 0.9, byte for byte.

## Kit 0.9 (2026-12-09): kit 0.8's tests withdrawn; nothing new to run

**What kit 0.8 showed** (run 2026-12-09, thank you):

- **test12** read the register that chooses what the front end's window shows, set it to the part of the front end's memory it
  wanted, and checked the window's contents first, as designed. The window did **not** show the expected start-up data, so the step
  **copied nothing** and left the table entry stock. It set the register back and stopped. The camera then **restarted when Movie
  was set**. The two writes to that register were the only change. Kits 0.6 and 0.7 only read it, and Movie worked after both. So
  the register write is the likely cause. The camera came back stock (the next check said READY).
- **test4** restarted in Movie, as on 2026-12-05. **test4_keep_log** froze the camera in Movie and the computer no longer saw it,
  so the closing dump could not read the log. A battery pull is the way out.

**What 0.9 changes:**

- The launchers `test12_list_copy`, `test12_putback`, `test13_tall_list`, `test14_tall_stage` and `test4_keep_log` are gone, and so
  are the app's Test 12, Put back Test 12, Test 13 and Test 14 buttons.
- `a9m3_apply.py` refuses test10 to test14 and putback-test12 (every test that writes that register), even as a dry run, and refuses
  test4 with `--keep-log`. `a9m3_run.py` refuses to send the steps W16, W18, V18 and U18.
- Everything else is unchanged, byte for byte: every step program, the read-only check, the dump and `probe_register`.

There is nothing new to run in this kit. If you ran test4_keep_log and have not yet taken the battery out, do that now (10 seconds).
Please do not run `open_gate_apply`.

## Kit 0.8 (2026-12-09, run 2026-12-09, withdrawn in 0.9): the front end's list as a copy, switched on last

(The launchers named below were removed in kit 0.9: see Kit 0.9.)

**What probe_register showed** (kit 0.7, run 2026-12-08 in stills and in Movie standby, thank you):

- The register that chooses what the front end's window shows **reads 0**, in both states. It cannot be read back, so it cannot be
  used as a check. (Kit 0.6's value came with test6's step applied.)
- The window did not move during either run, and it showed none of the parts of the front end's memory the camera fills at start-up.
- In Movie the camera had asked the front end to fetch the 4K list from **its own memory**, from the address in one table entry
  of the camera's software. In stills it was the stills list. So the front end takes its list fresh at every Movie start, from an
  address the camera hands it.

**What 0.8 does.** It never touches a list the front end uses. It writes a whole 4K list into a part of the front end's memory that
nothing uses, checks it, and only then changes that one table entry to point at it. Until that last 4-byte write the camera is
exactly stock, and the front end never sees a half-written list. The step finds the right part of the front end's memory by its
contents (10,752 bytes that the camera copies there at start-up, byte for byte), not by the register. Any doubt before the last
write: the entry stays as it was, and the step says so. Like everything in this kit it lasts until the camera is switched off.

Four new launchers:

- **`test12_list_copy`**: the **stock** 4K list as the copy. Movie must look **exactly stock**. This proves the route before
  anything changes. Afterwards, still in Movie standby and **without switching off**, run **`probe_register`** once more: its
  line `the DFE's last list fetch` must name the kit 0.8 copy at `0x0f82b000`.
- **`test12_putback`**: the table entry back to the stock list. Switching the camera off does the same.
- **`test13_tall_list`** (only after test12 worked): test6's sensor step, then the **tall** 4K list (the 83 words of kit 0.6) as
  the copy. Expected: **no horizontal breaks**, a normal 16:9 picture moved up by about 10 % of its height. Put back: switch off.
- **`test14_tall_stage`** (only after test13 showed no breaks): the tall stage, the tall list and table D (kit 0.5's test9 in the
  new form). Expected: the stock 16:9 framing over the whole frame, REC works. Put back: switch off.

The steps were run in emulation against the firmware's own data, 48 checks: clean runs of both lists, a run again (it only checks),
the other list already in use (refused), a register that ignores the write (nothing written), memory that does not keep the bytes,
a window that moves before, between and after the writes, every transfer failing, small transfers that move more bytes than asked,
a camera that is not stock 4.00, and the put back. The camera's own code that picks the 4K list was then run over the result: the
four 4K modes get the copy, every other mode is unchanged.

**Order of work for 0.8:**

1. Cold boot (battery out for 10 seconds), switch on in **stills**, SteadyShot OFF. **`test12_list_copy`**. Set Movie (full
   frame, XAVC HS 4K or XAVC S 4K at 24p, or 25p on a PAL camera), look, record 2 seconds; the closing read-only session follows.
2. Still in Movie standby, without switching off: unplug, replug, **`probe_register`**.
3. Send both newest folders in camera_private, and say what the picture did. Then switch off.
4. Only if test12 looked stock and probe_register named the copy: cold boot, **`test13_tall_list`**, then `probe_register` the
   same way. Then `test14_tall_stage`, if test13 showed no breaks.

Use only full-frame 4K at 24p / 25p while a test is applied: the four 4K modes share the list. The kit's version is still 0.8
(the version the licence and credit release gave it); every launcher shows it. The earlier tests and the open-gate launchers are
unchanged; do not run `open_gate_apply` yet.

## Kit 0.7 (2026-12-07, run 2026-12-08, see Kit 0.8): read the front end's window before writing to it

**What test10 showed** (kit 0.6, run 2026-12-06, thank you, and for the photo):

- **W16 stopped before writing anything.** Its first checks read the register that chooses what the front end's window shows. It
  read `0x8000100001080000`, the same six times. W16 was built to expect a plain memory address there, so it refused, as it was
  built to. Nothing was written to the front end; the camera ran test6's sensor step alone (the purple picture with breaks is
  test6's).
- **Autofocus works** with test6's set-up. That is new.
- Neither half of that value is a value the camera's own lists ever write to that register. So before anything is written there
  again, we need to know how that register reads back.

**What 0.7 does.** One new launcher, **`probe_register`**. It is **read-only**: it writes nothing in the camera's memory, settings or
firmware. It:

- tests how many bytes a small transfer moves, first on ordinary memory (8 bytes, and 4 bytes);
- reads the window register as 8 bytes (as test10 did), and as two 4-byte halves if 4-byte transfers were exact on ordinary memory;
- reads the 32 KB behind the window, and again at the end (did it move?);
- reads the camera's own copy lists for the front end (the lists the camera uses to turn the window and fill it) and compares each
  list's data with what the window shows. A list whose data all match names the part of the front end's memory the window really
  shows, and the result puts that beside what the register reads.

It was run in emulation against the firmware's own data, 63 checks: the stock state, test10's value with the window on each kind of
bank, transfers that fail or move more or fewer bytes, a register that changes between reads, a window that moves, a failure part
way. Every case ended as designed.

**Order of work for 0.7:**

1. Cold boot (battery out for 10 seconds), switch on in **stills**, no test applied. **`probe_register`**.
2. Set **Movie**: full frame, XAVC HS 4K or XAVC S 4K at 24p (25p on a PAL camera). Wait 10 seconds in standby; **do not record**.
   **Unplug and replug** the USB cable. **`probe_register`** again.
3. Send **both** newest folders in camera_private.

If the camera stops answering or restarts during either run: take the battery out for 10 seconds and report it (with the folder).
The 4-byte register reads are new; everything else it reads has been read before by kits 0.5 and 0.6.

The test10 / test11 launchers are gone (W16 would stop again in the same way until this is known). The earlier tests and the
open-gate launchers are unchanged; do not run `open_gate_apply` yet.

## Kit 0.6 (2026-12-06, run the same day: W16 wrote nothing, see Kit 0.7): the front end's list written where the front end reads it

**What the run of 2026-12-06 showed** (kit 0.5, thank you, and for the clip and the photo):

- **test7 gave no picture at all**: a few vertical strips of purple noise. The sensor setting it changed is how the sensor sends
  its rows, not the colour. The colour lead is ruled out; the purple is unexplained again.
- **test8 and test9 came back stock after the power switch.** The camera's own log shows why: **on the A9 III every power-on (the
  power switch, a battery pull, a restart) restores the whole camera from a saved start-up image.** A change in memory never survives
  a switch-off, and the camera only ever copies the stock front-end set-up. So the "change the image's copy, then switch off and on"
  route cannot work on this body.
- **probe_dfe**: in standby the camera's window onto the front end's memory shows none of the set-ups the camera copies there at
  start-up, and it did not move during the session.

**What 0.6 does instead.** The kit now writes the front end's 4K list **where the front end reads it, through that window, in the USB
session**, with a new step, **W16**. Nothing like it has run on any camera before, so it is built to stop rather than guess:

- Before anything is written it checks: the camera's table says the 4K modes use that list; the firmware's copy of the list is the
  stock 4.00 one; the kind of transfer it needs works, tried first on ordinary memory with the same bytes written back; and the
  window's position, read six times over half a second, stays the same and makes sense.
- It turns the window to the 4K list, reads the position back, and compares **the whole 32 KB** behind the window with the firmware's
  copy. Any difference outside the list's own lines, and it puts the window back and writes nothing.
- It writes the 83 changed words in 11 short runs. Before and after every run it checks the window has not moved, and it reads every
  run back. If anything fails, it puts back every run it wrote and the window, and says **NOT DONE**. If the window moves by itself,
  it stops at once, writes nothing more, and says **UNDO INCOMPLETE**: then **switch the camera off** (that is enough: every power-on
  copies the stock lists again). Do not set Movie after either.
- When done it turns the window back to where it was.
- **It lasts until the camera is switched off.** There is no put back launcher for test10 and test11: switching the camera off puts
  them back.

All of this was run in emulation against the firmware's own data: 42 cases, including a window that moves at every point, writes that
fail or are lost, junk reads and a register that does not take the value. Every case ended as designed. Whether the front end uses the
list written this way at the next Movie start is what test10 finds out.

**What 0.6 adds:**

- **`test10_dfe_window`**: test6's sensor step, then **W16**. **Expected:** **no horizontal breaks**; a normal 16:9 picture moved up
  about 10 %. Say the **colour** and whether **autofocus** works. Breaks as in test6: the front end did not use the list (report it).
- **`test11_tall_window`** (only if test10 showed no breaks): the picture stage for the whole height (**T5**), **W16** and **G16**
  (the front end passes 4,020 rows). **Expected:** the stock 16:9 framing over the whole frame, no band, and **REC works**. 24p / 25p
  only (not 30p).
- **`test10_keep_log`** (only if test10 restarted the camera): the same with the keep-log step first, so that the dump can read why.
  Battery out afterwards.
- While test10 or test11 is applied use only **full-frame 4K at 24p / 25p**: the front-end list is shared with the camera's other 4K
  modes.
- kit 0.5's launchers (test7, test8, test9 and their put backs) are gone; `probe_dfe` stays.

**Order of work for 0.6:**

1. Cold boot (battery out for 10 seconds), switch on in stills, SteadyShot off, on a tripod. `test10_dfe_window`: Movie, look,
   **record 2 seconds**, the dump follows. Then **switch the camera off**.
2. **Cold boot.** Only if test10 showed no breaks: `test11_tall_window`, the same way. If test10 restarted the camera:
   `test10_keep_log` instead.
3. Send the dumps (the whole newest folders in camera_private: W16's own result says what it read and wrote), the clips and photos.

**For each test, please report:** the framing, whether the **breaks** are there, the **colour**, **autofocus**, the format and frame
rate, a photo, the clip, and whether it **restarted** (and when: in standby or at REC).

## Kit 0.5 (2026-12-06, run the same day): the front end that every test so far left alone

**What the run of 2026-12-06 showed** (kit 0.4, thank you, and for the clip):

- **test6 held and recorded.** The sensor read its full height, with the camera's own full-height phase-detect set-up, and no
  restart. Still purple, so the phase-detect set-up is not what makes it purple.
- **test5 held in standby**, where test1 and test4 restarted within a second. The only difference is the phase-detect layouts, so
  those were what the camera refused. Its picture was not taller, had a band of garbage near the bottom, and REC restarted the camera.
- **The clip has five horizontal breaks** at the same rows in every frame. Measured: six slices of 576 sensor rows at the normal
  scale, with about 108 rows missing between them.
- **Keep-log did not help**: the frozen camera never switched to the mode the dump needs, so nothing could be read.

**The cause, found in the firmware.** Between the sensor and the picture stages the A9 III has a front-end block (the DFE) with its own
set-up for each movie mode. Every test so far changed the sensor and the picture side, never this block, so it kept the 4K mode's own
set-up: it expects 96 blocks of rows and the sensor now sends 114. That explains the breaks (16 of every 19 blocks kept) and test5's
band. The colour has a strong lead: one sensor setting that the full-height mode has and the 4K front-end set-up does not expect. Not
proven yet.

**A limit we found while building this kit.** The front end keeps its set-up in its own memory. The camera copies it there from the
firmware image **once, when it starts**, and afterwards never looks at that part of the front end's memory again. So a step cannot
safely change the front end's copy in a running camera. What a step can change is the image's copy (ordinary memory, like every other
step). That only matters if the camera copies it again, and **whether the power switch makes it do that, and keeps our changes, is not
known on an A9 III**. test8 finds that out.

**What 0.5 adds:**

- **`test7_colour_byte`**: test6 plus **one byte** of the sensor setting (the one the colour lead points to). **Expected:** test6's
  picture, breaks included. Say whether the **colour is now normal**.
- **`test8_dfe_list`**: test6, then a new step, **E16**, which sets the front end's 4K list for the full height **in the firmware
  image's copy**. The script then asks for a **power-switch cycle** (switch off, 10 seconds, switch on; **not** the battery) before you
  set Movie. **Expected if the camera copies the list again and keeps the changes:** no breaks, the 16:9 picture moved up about 10 %.
  **Breaks as in test6:** it did not; the dump says whether the changes survived the switch.
- **`test9_tall_stage`** (only if test8 showed no breaks): test8 plus the picture stage for the whole height (**T5**) and **G16**,
  which tells the front end to pass 4,020 rows; the same power-switch cycle. **Expected:** the stock 16:9 framing over the whole frame,
  no band, and **REC works**. 24p / 25p only (not 30p).
- Put back with `test7_putback`, `test8_putback`, `test9_putback`, or a cold boot (needed between tests anyway).
- While test8 or test9 is applied use only full-frame 4K at 24p / 25p: the front-end list is shared with the camera's other 4K modes.
- **`probe_dfe`** (optional, READ-ONLY): the read-only check, then a read of the camera's window onto the front end's memory, twice,
  compared with the firmware file. No kit has read that memory before: if the camera stops, take the battery out for 10 seconds.

**Order of work for 0.5:**

1. `test7_colour_byte` from a cold boot, SteadyShot off, on a tripod: Movie, look, **record 2 seconds**, the dump follows.
2. **Cold boot.** `test8_dfe_list`: after the steps the script asks you to unplug, **switch off and on with the power switch**, set
   Movie, look, record 2 seconds, and plug in again for the dump.
3. **Cold boot.** Only if test8 showed no breaks: `test9_tall_stage`, the same way.
4. **Cold boot**, and 2 seconds of the same scene with the stock camera.
5. Optional: `probe_dfe`.
6. Send the dumps and the clips.

**For each test, please report:** the framing, whether the **breaks** are there, the **colour**, **autofocus**, the format and frame
rate, a photo, the clip, and whether it **restarted** (and when: in standby or at REC).

## Kit 0.4 (2026-12-06): two tests that split test4, and a dump that reads the camera core's own text log

**What the run of 2026-12-05 showed** (kit 0.3, thank you):

- **test3 held**: no restart. So the camera core runs the full-height sensor setting under a 4K movie mode with test1's tables and stored
  records. The picture was purple all over, without banding.
- **test4 restarted exactly like test1** (a vertical glitch on Movie, then a restart, back to normal 16:9). So what the camera refuses is
  in what test1 adds on top of test3: the picture records, the phase-detect layouts, or the stored picture ratio.
- **Neither dump found an `FW:` line.** We traced why in the firmware: the camera core does write its text log (the stage errors among
  it), into two small areas that kit 0.3's dump did not copy (the binary area before them used the whole copy budget). And a restart
  starts that log over: after test4 one line was left.
- Every design so far used a phase-detect (autofocus) set-up that is not the one the camera's own full-height mode uses. test6 tries the
  camera's own.

**What 0.4 changes:**

- **Two new tests:**
  - **`test5_stock_layouts`**: all of test1 except the two phase-detect layouts, which stay the 4K mode's own. **Expected if the camera
    takes it:** the whole 3:2 picture squeezed into the 16:9 view (things look about 16 % shorter). If it **holds**, test1's layouts were
    what the camera refused. If it **restarts** like test1 and test4, the picture records or the ratio were.
  - **`test6_pd_set_up`**: test3 with the camera's own full-height phase-detect set-up (its phase-detect rows and both layouts, copied byte
    for byte). **Expected:** test3's picture (16:9, moved up about 9 %). Please say whether it is **still purple**, and whether
    **autofocus** works (half-press on something with contrast, near and far).
  - Put back with `test5_putback` / `test6_putback`, or a cold boot (needed anyway between the two tests).
  - After test6 the read-only check says `VERDICT NOT READY`: that is expected (it counts the three phase-detect places as OTHER, since
    they hold the camera's own full-height bytes), and the report names them.
- **The dump copies the camera core's two text log areas first** and prints them line by line at the top of the report, with a line
  that says whether that log was stopped. A dump taken after a test that held shows the lines; after a restart it shows what was written
  since the restart.
- Every step program that changes the sensor was rebuilt: each now also checks, before it writes, that no other sensor test's bytes are
  in place, and refuses if any are. The encoder, output-size and screen programs are byte for byte the same as in 0.3, and so is the
  read-only check program; the dump program changed.
- **Optional: keep the log** (`--keep-log`; launchers `test5_keep_log`, `test6_keep_log`, `test1_keep_log` (`test4_keep_log` was removed in kit 0.9), and the
  app's **Keep the log (tests)** box). When the camera core refuses a mode it forces a restart, and the restart wipes the log lines
  that say which stage refused and why. A new step program (**K16**; since kit 0.13 **N16**, see Kit 0.13) changes the camera core's memory so that it
  skips its two forced restarts (the one after a refused mode and its watchdog's). It is sent right after the read-only check, before
  the test's own step. Then:
  - a refused mode does **not** restart the camera. Expect a **frozen, glitching or black view** in Movie instead, perhaps for as long
    as you stay in Movie. That is expected: leave the camera as it is, and replug for the closing dump, which reads the log;
  - the camera **does not recover by itself**. After the closing dump, **take the battery out for 10 seconds** (the power switch is
    not enough: it may only put the camera to sleep and keep the step). `keep_log_putback` puts the step back as well.
  - Use it **only after the same test without it restarted the camera**, from a cold boot. Nothing else changes.
  - Like everything here it was checked against the firmware files and in emulation only, never on an A9 III. If the camera stops
    answering, take the battery out and report what the screen did.

**Order of work for 0.4 (please do not run `open_gate_apply` until these are known):**

1. `check_readonly` (must say `VERDICT READY`).
2. `test5_stock_layouts` from a cold boot, SteadyShot off, on a tripod. Set **Movie**, look at the rear screen, **record 2 seconds**. The
   script then asks for an unplug and replug in Movie and runs the read-only dump itself.
3. **Cold boot** (battery out for 10 seconds).
4. `test6_pd_set_up`: the same (Movie, look, record 2 seconds, the dump).
5. **Cold boot**, and record 2 seconds of the **same scene from the same tripod position** with the stock camera, to compare the framing.
6. Send **both dumps** (the newest folders in `windows/camera_private`, or the app's Export logs) and the clips.
7. **Only if test5 or test6 restarted the camera:** cold boot, run the same test again with its `_keep_log` launcher (or the app's box
   ticked), note what the screen does in Movie, let the dump run, then **take the battery out for 10 seconds**. Send those dumps too.
   (Kit 0.4 also asked for `test4_keep_log`; it froze the camera on 2026-12-09 and was removed in kit 0.9.)

**For each test, please report:** the framing (squeezed, moved up, or as stock), the **colour** (purple or normal), whether **autofocus**
works, the **format and frame rate** (24p / 25p / 30p; XAVC HS or XAVC S), a **photo** of the rear screen, the 2-second clip, and whether
the camera **restarted**.

## Kit 0.3 (2026-12-06): two new tests, and a dump that catches the camera's own error line

**What the run of 2026-12-04 showed** (kit 0.2, thank you):

- **test0 survived Movie** and a recording, with a magenta colour cast. So the camera core accepts the full-height sensor setting in a 4K
  movie mode. Your report did not say whether **the picture moved up** (about 9 %): that is what test0 is for. Please tell us if you
  remember, or check it again with test3 below.
- **test1 restarted the camera on Movie.** The restart is the firmware's own 'S-Ele Refresh ng force exception' (pc 0x51118a). It is
  **not** rows that never arrived: one of the camera core's set-up stages (`CAM_ParamSetL0/L1/L2`, `CLV_ParamSet`, `Sync_SetCAM_IIFPre`,
  `Sync_SetCLV_IIFPre`, `CLV_Start`, `CAM_StartL1`, `CAM_startL0`, ...) **refused the parameters of test1's sensor step** on 11 frames in
  a row, and the firmware then forces the restart. Each stage first prints a line `FW: <stage> Error 0x..` that names it. Kit 0.2's dump
  looked for that log in the wrong place and found zeros.

**What 0.3 changes:**

- **`dump_info` (and the closing session of every test) now searches the camera core's whole log memory** for `FW:` lines and log areas,
  and prints them first in the report, the ones naming a stage or an `Error` at the top. If it finds nothing it says so plainly (the log
  may not survive the restart).
- **Two new tests split test1 in two:**
  - **`test3_tables_only`**: test1's sensor tables and stored records, with the camera's STOCK picture records. **Expected:** a normal
    16:9 picture moved **up** by about 9 %, as test0. A restart here means the tables themselves are what the camera refuses.
  - **`test4_timing_pair`**: all of test1 plus the sensor's second timing pair in the form the camera's own full-height mode uses.
    **Expected if the camera takes it:** the whole 3:2 picture squeezed into the 16:9 view (things look about 16 % shorter).
  - Put back with `test3_putback` / `test4_putback`, or a cold boot (needed anyway between the two tests).
- All the step programs that change the sensor were rebuilt (each now also refuses test3's and test4's state); the encoder, output-size
  and screen programs are byte for byte the same as in 0.2. The read-only check program is the same too; only the dump changed.

**Order of work for 0.3 (done on 2026-12-05):**

1. `check_readonly` (must say `VERDICT READY`).
2. `test3_tables_only` from a cold boot, SteadyShot off, on a tripod. Set **Movie**, look at the rear screen, **record 2 seconds**. The
   script then asks for an unplug and replug in Movie and runs the read-only dump itself (or run `dump_info` before you switch off).
3. **Cold boot** (battery out for 10 seconds).
4. `test4_timing_pair`: the same (Movie, look, record 2 seconds, the dump).
5. Send **both dumps** (the newest folders in `windows/camera_private`, or the app's Export logs).

**For EVERY test, please report:**

- whether the picture **moved up** compared with stock, or what the framing looked like;
- the **format and frame rate** you used (24p / 25p / 30p; XAVC HS or XAVC S);
- a **photo** of the rear screen;
- whether the camera **restarted** (an odd or black picture for a few seconds, then a normal one).

## Kit 0.2 (2026-11-30)

Kit 0.2 fixed kit 0.1's `VERDICT NOT READY` on a stock A9 III 4.00. The camera has to show six code pages that
prove it is an A9 III 4.00. One of them (0x13ac000) holds a few bytes the firmware writes while it runs, so it never matched on a
real camera: the first tester's check said `identity: 8 same, 1 differ` with every other site stock. Kit 0.2 uses the next page
(0x13ad000), which matched on that camera. Only the read-only check and dump programs changed; every write step is the same as in 0.1.
If you ran 0.1: nothing was written (a NOT READY check stops before any write). Run `check_readonly` again with 0.2.

## What the kit is for

What it aims for: a true **3840 x 2560 (3:2) recording of the whole sensor** in XAVC HS 4K, XAVC S 4K and XAVC S-I 4K at 24p (23.98p), or
25p on a PAL camera, with the rear screen showing the picture at 3:2. 29.97p is a separate, later option (`open_gate_apply_rate30`).
(The 4K movie modes read the 6000 x 4000 global-shutter sensor at full width without binning, but only a 16:9 band of it: 6018 x 3372. One
stock mode of the camera reads 6000 x 3996, the whole height, in the same sensor mode.)

Everything is written into the running camera's **memory** over USB. Nothing is written to the firmware or to the settings. A cold boot
(battery out for 10 seconds) returns the camera to stock.

## Read this first: what to expect

The same open gate works on the A7 IV, A7S III and FX3, and the A9 III has the A7 IV's picture pipeline and encoder tables. The A9 III
looks like the A7 IV in the way that matters: its 4K mode reads a 16:9 band, and one stock mode reads the full height **in the same
sensor setting**. The kit switches the 4K movie modes to that full-height setting, which is what the A7 IV's working open gate does. What
nobody has seen yet:

- **Whether the camera core runs that full-height setting in a movie mode.** In stock it is used by another mode. On the A1 and A1 II (a
  different sensor) a full-height change applied cleanly, and then the camera core restarted itself as soon as the 4K movie view ran. That
  restart is harmless (the change is in memory only, and the camera comes back completely stock), but it is quick and easy to miss.

(The top of this page says which tests have run. The order now is the one in "Kit 0.12" at the top.)

**test0 is the gentle one.** It changes only which sensor setting the 4K modes use (and its read-out rows); the rest of the camera keeps
asking for its usual 3840 x 2160 picture. **Expected: the stock 3840 x 2160 picture moves UP by about 9 % of its height** (more visible
above, less below): the sensor then reads the full 3:2 height, and the camera keeps its usual window from the top of it. **If the camera
restarts instead, stop there and send the dump** (the test ends with a read-only session that saves it).

**A restart is easy to miss.** Watch the screen when you set Movie (an odd or black picture for a few seconds, then a normal one). The
tests end with a read-only session that reads the camera's logs and prints `THE CAMERA RESTARTED BY ITSELF` with the reason when that
happened. After a restart the camera is stock again; nothing needs putting back.

## Requirements

- A9 III with firmware **4.00** exactly (Menu, Setup, Version).
- A charged battery, a USB cable that carries data, a memory card in the camera.
- Camera: **USB Connection Mode = Mass Storage (MSC)**, the Still/Movie/S&Q dial on **Still**, mode dial on P, A, S or M, SteadyShot **Off**.
- Start from a cold boot (battery out for 10 seconds) that has not been in Movie since. test17, test18 and test19 are different: they
  need one visit to Movie first (see "Kit 0.12" at the top).

## Setup

| System | Do once | Launchers |
|---|---|---|
| Windows | `windows\setup.cmd` (Python 3.10+ and the libusb driver: it explains) | `windows\*.cmd` |
| macOS | `macos/setup.command` | `macos/*.command` |
| Linux | `linux/setup.sh` | `linux/*.sh` (live runs ask for your password: the card's USB driver has to be taken over) |
| Android | install `android/A9III-OpenGate.apk`, connect the camera with a USB-C cable (phone as host) | buttons in the app |

The Android app (0.12) runs this kit's own scripts and libraries and has a button for every test this kit offers. It sends every USB
write to the camera in pieces of 16 KB, as a PC does (the fix the other kits' apps got on 2026-11-29). It has not run on a phone with
an A9 III.

Every launcher accepts `--dry-run` (shows what would be sent; sends nothing) and `--selftest`.

**Windows driver (once):** install the libusb-win32 driver for the camera with [Zadig](https://zadig.akeo.ie): Options, List All
Devices, pick the camera, choose libusb-win32, Replace Driver. The first run switches the camera to service mode, where it shows up as a
new device: install the driver for that one too, then run the step again.

**macOS:** each live run asks for your Mac password (it hands the camera's USB connection to the script). If macOS refuses to open a
`.command` file: System Settings, Privacy & Security, "Open Anyway".

**The desktop window:** `windows/open_gate_window.cmd`, `macos/open_gate_window.command` and `linux/open_gate_window.sh` open a window
with every write launcher as a button, the boxes *Replug between steps* and *Movie check after apply*, the extra options, Self-test and
Dry run. It runs the same script as the launchers and asks its questions in dialogs. It needs a Python with Tk; more in
`desktop/README.md`.

If a run stops, it prints the reason and whether anything was sent. Two common ones: *the camera is in service mode but that device has
no libusb driver yet* (do the Zadig step for the new device and run again); *a libJit.so is already on the service partition* (a session
broke half-way: replug and run the same step with `--remove-only`).

## One USB connection

Every write launcher sends all its steps in **one** USB connection: plug in once and leave the cable in until the script says it is
finished. It starts with this kit's read-only check (the program `check_readonly` runs) in that connection and writes nothing unless it
says `VERDICT READY`. Each step is one pinned program, checked against its hash before it is sent, and the run stops at the first step
that does not end in DONE or NOTHING TO DO. If a run stops at its second step saying the camera may not take a second program in one
session, cold boot and run it again with `--replug` added (one connection per step, with an unplug and replug between, after a saved
READY check).

## Order of work (kit 0.2; for kit 0.12 see "Kit 0.12" at the top: test17, test18, then test19, before anything below)

1. **`check_readonly`**: reads only. It must end in `VERDICT READY`. It also prints `panel types: rear N (...), viewfinder N (...)`;
   expected is `rear 3 (3:2), viewfinder 2 (4:3)`.
2. **`dump_info`**: reads only. It saves the camera's logs and some tables: the stock state, to compare later dumps with.
3. **`test0_sensor_band`** (run this first of the tests). In Movie (XAVC HS 4K or XAVC S 4K at 24p, or 25p on PAL; full frame), on a
   tripod, compare the framing with the stock view of the same scene:
   - **Expected:** the normal 16:9 picture moved **up** by about 9 % of its height (more visible above, less below): the sensor reads
     its full height in this setting. Go on to the open gate.
   - Exactly the stock framing: the camera did not take the full-height setting in this mode. Report it.
   - **A restart** (an odd or black picture for a few seconds, then a normal one): **stop, and send the dump**. A band, lines or a colour
     cast: report them too.

   Put back with `test0_putback` or a cold boot. Optional, after test0: `test1_sensor_only` (the open gate's sensor step alone: the whole
   3:2 picture squeezed into the 16:9 view) and `test2_real_rows_only`. (test5 and test6 on this camera are the kit 0.4 diagnostics
   above, not the bottom-band test of other kits.)
4. **`open_gate_apply`**: the full state: the read-only check and five steps in ONE USB connection (leave the cable in); with
   `--movie-check` (or the window's box) then one closing read-only session in Movie. Variants: `open_gate_apply_no_screen`,
   `open_gate_apply_real_rows` (the first scaler makes a 4384 x 2560 picture; only after the default has worked, or if the default's file
   comes out 3840 x 2466), `open_gate_apply_no_meta` (MP4 headers left at 3840x2160), and `open_gate_apply_rate30` (29.97p as well: **only
   after the 23.98p / 25p result is known**).
5. **`open_gate_putback`** (or a cold boot) returns to stock.

The screen step is sent only if the check reads **rear panel type 3** (3:2). If it reads anything else the run stops before writing
anything and tells you to use `open_gate_apply_no_screen`; please report the panel line.

If the camera restarts or freezes: do **not** pull the battery or switch it off (that wipes the logs). Replug USB and run `dump_info`,
then send the folder (see below). The dump copies the camera's own logs, which name the cause and show whether a restart happened.

## While it is applied

- Use only XAVC HS 4K, XAVC S 4K or XAVC S-I 4K, **full frame**, at **24p (23.98p)** on an NTSC camera or **25p** on a PAL camera.
- **29.97p (30p) will not record correctly** after `open_gate_apply`: it shares the sensor's full-height read-out, but its encoder is not
  set up. `open_gate_apply_rate30` sets it up as well (untested like everything else; try it only after 23.98p / 25p).
- The changed formats' other frame rates (50p, 59.94p, 100p/120p, S&Q) find no encoder set-up: their recordings are refused when they
  start. Do not record them, nor with APS-C S35 Shooting or with Proxy Recording. Other formats are not touched.
- The camera's second pair of 4K settings (drive modes 0x2820 / 0x28c0, which the firmware also has) stays stock. If a recording comes out
  3840 x 2160 at 16:9 while the kit is applied, the camera used that pair: please report your settings.
- **De-Squeeze Display stays off.** This kit has no De-Squeeze menu; the screen step shows the whole picture at 3:2.
- Keep the camera switched on between the steps. Every power-on clears the patch: the power switch, a battery pull and a restart of
  the camera core all restore the camera from its saved start-up image (seen in kit 0.5's logs).
- With the screen step every 16:9 picture on the rear screen is stretched over the 3:2 panel (the open-gate live view is then right;
  other movie formats and 16:9 playback look stretched until the put back). The viewfinder is not changed: it shows the open-gate picture
  squeezed into 16:9.
- The MP4 headers say 3840x2560; Sony's XML metadata still says 3840x2160.
- Playing the 3840x2560 clips in the camera is **expected** to work (the A9 III's playback code is the A7 IV's, which plays them), but it
  was never shown on an A9 III: try one clip, and if the camera says it cannot display it, check clips on a computer.

## What nobody knows yet

These come from the port notes (`PORT_NOTES.md`); a camera run answers them:

- whether the front end takes the full-height values when they come with every frame, and whether the breaks and the purple then go away
  (test18);
- whether autofocus works at the full height (test19), and heat;
- a few dark columns at the left and right edges are possible (the full-height setting was made for a 6000-wide read-out);
- the whole 3:2 picture: its picture stage and front-end values are the step after test18. The older `open_gate_apply` uses values that
  the study behind kit 0.12 found wrong, so do not run it; for the later design the points below still count;
- the output of the squeezed design could come out **3840 x 2466** instead of 3840 x 2560, if the camera's 4K movie request takes a path the
  emulation did not (the dump's resize view then says `OUTPUT LIMITED`);
- the raw buffer holds the taller picture with only a few rows to spare;
- the panel type bytes; 25p and 29.97p; in-camera playback.

Known since the first tests: the camera core runs the full-height sensor setting under a Movie mode (test0, test3, test6); every
power-on, the power switch too, removes everything this kit writes (kit 0.5). By the offline study, test1 and test4 most likely restarted
because two stages waited for rows that the front end never sent.

## What to send back

Zip `windows/camera_private` (every OS writes there; the Android app has an Export logs button) and say:

- for each test: whether the picture moved up / the framing, the colour, whether autofocus works, the format and frame rate, a phone
  photo of the screen, the 2-second clip, and whether the camera restarted,
- for a recording: the file's resolution and whether the picture is the whole 3:2 frame,
- the `panel types:` line.

## What is inside

`windows/tools` holds everything every OS runs: the session scripts, 53 pinned helper libraries with their C source and build scripts,
the designs (JSON: every byte each step changes, with the stock bytes it must find first), the builders and emulations that produced
them, and a pinned copy of Sony-PMCA-RE for the USB service login. `PORT_NOTES.md` has the technical summary.

Safety rules the scripts keep: each library is checked against its pinned hash before it is sent; each step first compares the camera's
bytes with the stock firmware's and writes nothing if anything differs; a step that fails half way puts back what it wrote; every sensor
step refuses a camera that holds another sensor step's state; the camera's identity is checked by six code pages unique to A9 III 4.00
(another camera, or another firmware version, is refused).

Licence: GPL-3.0 (see `LICENSE`). Use at your own risk.

## Licence and credit

Copyright (C) 2026 Arcane Lantern — https://github.com/ArcaneLantern

Licensed under the GNU General Public License, version 3 only (GPL-3.0-only), with additional terms under section 7. See [LICENSE](LICENSE) and [NOTICE](NOTICE).

If you use this work, or anything taken from it (code, designs, patch sites and values, helper libraries, findings), including a port to another camera:

- keep the copyright line and the link above, and the LICENSE and NOTICE files;
- credit **Arcane Lantern** with a link to https://github.com/ArcaneLantern, in your source, your README and where your program shows its legal notices;
- mark your changes, and don't present this work, or a work based on it, as your own original work or claim copyright in it;
- keep the licence: a work based on this one stays GPL-3.0-only with the NOTICE terms, so it can't be relicensed (MIT, Apache or closed source);
- don't use the name Arcane Lantern, or our contributors' names, to promote your work or in its name: "based on Arcane Lantern's work" with the link is the credit to give.

Thank you to Maximapple, leogenot (macOS layer) and gsaintmartin (Linux layer). Sony-PMCA-RE (MIT, ma1co) is vendored in `windows/tools/third_party`. See NOTICE for every contribution and third-party licence.

Contributors keep the copyright in their own contributions (see NOTICE). Not affiliated with Sony. This kit comes with ABSOLUTELY NO WARRANTY; patching a camera is at your own risk.
