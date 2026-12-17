# Brief: rig night 9 (2026-12-17, from the root's go after 02:30; restored by 05:45)

Ledger row `frontier-impl-rig-night9-2026-12-17`. Worktree `C:\strehl-scratch\impl\wt\rig-night9`
(`impl/rig-night9`, from main 24bbccdf8). Record `experiments/frontier-impl-2026-12-10/rig-night9.md`, results
`rig-night/results/night9/`. Scratch `C:\strehl-scratch\impl\rig-night9\s`; captures
`C:\strehl-scratch\impl\rig\caps\night9\` only.

The owner's word (22:20 on 12-16, through the root): yes to "a rig night after 02:30 for the hold steps not run and
the time-between-shots test". The weevil staged as on day 8 unless block 4 is chosen (it needs the owner to restage).

Procedure: [rig-handover.md](../rig-handover.md) section 2 (the safety order, binding) and the day 8 record
[rig-day8.md](../rig-day8.md). Steps: [session-hold.md](../session-hold.md) section 6. The clean close:
`hold-close.md` and `reviews/hold-close.md` on `impl/integration` (read only).

This is a run sheet. Times assume the go at 02:35; every later time moves with it. Nothing touches the rig, the
host's settings or the thermostat before the go.

## The root's rulings (22:30 and 22:35 on 12-16), which override the sections below

1. The order and times stand. **Step 7 is not run**: it needs a whole 90-minute hold and does not fit beside the
   rest; the record says so.
2. **Block 3 (C7) is planned**; the root confirms it at the go. Block 4 stays on paper (no word from the owner, and
   no disk freed tonight).
3. **Step 8: yes.** Built from this worktree (main 24bbccdf8, the installed host's code; c17 changes no host code),
   in WSL, 4 jobs, `--locked`, target in WSL's `/tmp` and deleted after the copy. Done at 22:31 (exit 0;
   `results/night9/guard-test.txt` has the hashes). On the Pi it runs from a scratch folder and is removed after;
   `holds.json` byte-equal after it.
4. **C7 (b) is dropped.** Every RAW the host takes, survey runs included, goes to the owner's receiver and
   `D:\StrehlCaptures`, and a frame of a changed RAW type may not go there. The camera's RAW type is not changed
   tonight. What (b) would need: a way to keep lab frames away from the owner's receiver.
5. **C7 (c)** is not run; the hand-over share read from the journals is labelled as what it is.
6. **Heating:** the house must not fall below 19 C indoor. The thermostat's indoor reading is read and recorded at
   each hold's start and end. Under 19.5 C: no new hold; the furnace runs on its own call until it reads 20 C or
   more. If that costs time, cut H5 first, then H4. Never cut H6 or the restore.
7. **A failing c17 hold step:** one c16 repeat, in place of H5.
8. **Script changes:** done and shown. `launch.py` needs `--exe` (scratchguard `check_exe`: under
   `C:\strehl-scratch`, not the installed folder); refused, exit 2, with no `--exe`, with the installed
   `Strehl.exe` and with `C:\Windows\notepad.exe`; a scratch path passes (`results/night9/guard-test.txt`).
   `desk.py`, `d8notice.py` and `d8acc.py` take the binary from `DESK_EXE`.
9. Unchanged: the dead-man before the first plug, able to cut the camera's plug; the camera never left on; restored
   and read back by 05:45; the owner's plan, files, receiver and window as on day 8; only my own processes stopped;
   no sleep, lock, log-off or shut-down.

## 0. What day 8 taught, and how tonight guards against it

| Day 8 | Tonight |
| --- | --- |
| A Start warms the camera first (up to 13.7 min by the owner's rule) and applies the hold only after | The camera is powered at 02:41, 15 min before the first Start; managed power is **off** for every hold cycle (the root's ruling of 13:31), so the camera stays warm; it is turned back on at the restore |
| One `tasklist` read missed a live driver, and a chained Start took G3's kept time | No chained Starts. Each step is started by hand after the previous driver's pid is gone (`wait.py proc`), and every Start first reads the host's rows and refuses if a kept hold is present that the step did not expect |
| A killed desktop left its catalog lease (`projects-S.json.headless-lock`); the next launch refused | After a kill, the lease is removed only when it names the killed pid; the relaunch is confirmed by a **new** desktop id in `holds.entries` and `desktop_connected` true, not by the first read |
| A close or kill under candidate 16 left the row `unknown`; the next hold was marked `over_unsettled` from plane 1 and released at its end; dismissing did not clear it | Every test that can leave `over` (the off control) is followed by a clearing stack before anything that needs a kept hold, and the night ends with a stack that is kept and released cleanly, so the owner's next stack is not marked |
| A desktop started again knew the subject "weevil" and refused the Start | Every Start names its own subject (`weevil N9-<step>`) |
| The test desktop stacked only its first capture | Not needed tonight: no picture is judged from a hold stack |

## 1. Before the go (no rig)

1. From the root at the go: candidate 17's build id, the SHA-256 of its `Strehl.exe` and `strehl-cli.exe`, and
   which of block 3 (C7) or block 4 (tiled step 0) runs.
2. Copy `C:\strehl-scratch\impl\integration\c17\package` to `C:\strehl-scratch\impl\rig-night9\c17\` and check
   the hashes against the root's. The same for the candidate 16 backup
   (`%LOCALAPPDATA%\Programs\Strehl` as installed) into `...\c16\`, for a repeat of a failing step.
3. Script changes, in `rig-night/` on this branch, each checked by a refusal test before the night:
   - `launch.py NAME --scratch-local DIR --exe EXE`: the desktop binary given; `scratchguard.py` refuses (exit 2)
     an `--exe` outside `C:\strehl-scratch` or inside `%LOCALAPPDATA%\Programs\Strehl`. Failing input: the
     installed path must be refused.
   - `desk.py` and `d8notice.py`: the control helper's `--exe` and the notice window's image path from
     `DESK_EXE`, never the installed one.
   - `n9step.py STEP`: one cycle (plan, Start through the test desktop, follow to the end, the step's action,
     120 s of rows and thermostat reads), from `d8acc.py`, with the guards of section 0.
4. Step 8's test binary: the aarch64 test binary of candidate 17's tree, cross-built with
   `linux/cross-test-build.sh` (WSL), before 02:30. If the root does not want the build, step 8 is dropped.

## 2. Part 0, the safety order (02:35 to 02:56)

| Time | Do | Must show |
| --- | --- | --- |
| 02:35 | `idle.ps1`; processes (`Win32_Process`): only the receiver among Strehl processes; no quiet flag, no GPU lock held by another lane; C: free | idle and no game; **C: at least 115 GB free** (stop line below) |
| 02:36 | `session.py found` (saved as `found-today.json`); night 7's owner `found.json` copied in as the restore target; `day2.py read`; `pi.py look` | the host disconnected, holds active [] and alerts []; plugs off 0 W; thermostat Heat 21 as found; `day2.TARGET` prints the owner's values (23850 / 25206, step 8, ladder every 2 at 1/20 s with reactive 1/200 s, subject 22642, error correction 2, managed power on) |
| 02:38 | Back up and hash the owner's five files; `ownerlist.py` before; D: listing; the Pi's `holds.json` copied to `/root/holds.json.owner-before-night9` | hashes recorded |
| 02:39 | **Dead-man** `deadman2.py watch 360 05:50`; `thermolog.py`, `d3log.py` | `armed: pid N`; a deadline of 05:50 (absolute) as well as the heartbeat; it can cut the camera's plug |
| 02:40 | Step 8 (if the binary is there): `pi_tests.py`, serial then parallel, in its own folder; no camera, no capture | both exit 0, or each failure named and run again alone; the folder deleted and checked gone |
| 02:41 | Test desktop c17 through `launch.py S --scratch-local ... --exe <c17 copy>`; camera powered through the host; exposure as found read and saved; `day2.settings()`; lamp on; `power_plan` off for the cycles | desktop connected (new desktop id); exposure as found recorded; the owner's plan read back |

## 3. The holds (02:56 to 05:22)

Every hold stack: **8 planes**, 24215 to 24271 at step 8, the owner's exposure (1 s, f/8, ISO 100, four-shot), the
owner's ladder (every 2 at 1/20 s, reactive 1/200 s), error correction 2, managed power off, Start through the test
desktop (`start_capture`). About 2 min of capture, 64 RAWs, about 1.4 GB.

"Thermostat" is the appliance (`thermolog.py`, plus a read at each event); "row" is `holds.active[]`. After every
release: the furnace's `state` logged (step 15). Each step is stopped and recorded if it fails; the rig is made
safe (hold released, Heat 21 read) and the next step goes on unless the fault makes that unsafe.

| Hold | Clock | Do | Must show | Failing input (what marks it failed) | Heating off |
| --- | --- | --- | --- | --- | --- |
| H1 | 02:56 to 03:30 | S1 Start (fresh hold), 900 s settle, kept. In the kept wait: block 3 part (a) (or block 4's checks). At kept_until - 40 s: **S2 Start (step 10)**. At S2's end, **step 14**: Release now as the phone page sends it (`hold_release_now`, the host command its button sends; the page's row words read from the host's own `/app.js` and the rows) | S2: row `taken_by_start: true`, `hold_applied` with `adopted`, `kept_from_stack`, `settle_left_s: 0`; no refusal, no settle; S2 `hold_kept`. Step 14: row `released`, `ended: by_hand`; Heat 21 read within seconds; no alert | S2 refused, or a settle begins, or `settle_left_s` above 0; after Release now the row not `released` within 10 s, or the thermostat not Heat 21 within 20 s | about 34 min |
| H2 | 03:31 to 03:49 | S3 Start (fresh), kept. **Clean close (i)**: test desktop closed in the kept time (`shutdown`, the headless close, which takes the same give-back path as the window, `hold-close.md` section 2), 30 s into the kept time | process gone within about 6 s (the review's rig estimate); the hold program's release reads back Heat 21 before the process is gone; row `released`, **`ended: by_hand`**, from the first read after; no alert; the desktop's log line "given back; the host has it" | row `held` then `unknown` about 13 s later (the old behaviour), or an alert, or no Heat 21 within 20 s | about 18 min |
| H3 | 03:50 to 04:23 | Desktop started again (c17). S4 Start (fresh). In the kept wait: block 3 part (b). **Close just after the kept time ends (H2 of the review)**: `shutdown` 0.4 s after `kept_until` | S4: **no `hold_marked`**, a full 900 s settle, `hold_kept` (the clean close left nothing). The close: row `released`, **`ended: between_stacks`**; no alert; one release in the hold program's log | S4 marked, or released at `capture_end`; after the close the row `releasing` for more than 40 s, or the next Start refused ("its earlier release has not succeeded yet") | about 33 min |
| H4 | 04:24 to 04:42 | Desktop started again. S5 Start (fresh; must show unmarked and kept after the H2-case close). **Step 13, second half**: `systemctl restart strehl-capture` on the Pi in the kept time (the one host restart allowed); then the owner's plan sent again with `day2.settings()` and read back | S5 unmarked, kept. After the restart: the desktop's "the host restarted" path releases (Heat 21 read within seconds); its words for it; no hold left held on the host after it is back | Heat 15 still read 60 s after the host is back; a hold row `held` after the restart with no desktop holding it | about 18 min |
| H5 | 04:43 to 05:03 | **Control: `STREHL_HOLD_CLOSE=off`.** Desktop started with that variable (launched from a shell where it is set; not set for any other launch). S6 Start (fresh), kept, `shutdown` in the kept time | the old behaviour: Heat 21 by the watchdog helper about 2 to 5 s after; row `held`, then **`unknown` from about 13 s**; no "hold close" line in the desktop's log | the row reads `released` `by_hand` (the variable did not reach the desktop: the control is void; recorded, not repeated) | about 18 min |
| H6 | 05:04 to 05:22 | Desktop started again **without** the variable. S7 Start (the clearing stack) | the lost-desktop alert at the Start; `hold_marked` `over_unsettled` from plane 1; `hold_released` `capture_end`; alerts [] after (as day 8's S13a): the host left clean | S7 kept (then the control showed nothing) or the alert still standing at its end | about 17 min |

**Total heating off: about 138 min in six holds** (34 + 18 + 33 + 18 + 18 + 17), none over 34 min; furnace
stopped by each hold for at most that long. The house will heat after each release (Heat 21 against an indoor 20 to
21 C): expected, logged.

**If a c17 hold step fails** (H2, H3 or H4's must-show): the same step once with the candidate 16 copy
(`--exe <c16 copy>`) in place of the next hold whose result the night can spare, in this order of sacrifice: H5 and
H6 (the control and its clearing stack). With c16, H2's close is expected to show the old behaviour; that is the
reading that tells a c17 fault from an old one. If H5 is sacrificed, H6 is not needed.

**Step 7 (the cap): proposed cut.** Under the owner's 90-minute cap it needs one hold of 90 min (stacks chained by
step 10 until a stack crosses the cap): 90 min of heating off for one reading, and it does not fit beside the
rest. Changing `max_minutes` on the Pi is outside what day 8 did. If the root wants it, it replaces H4 to H6 (H1 is
extended to its cap with step 10 every 15 min and a 50-plane stack started 10 min before the cap).

**Stop lines.** Captures end by 05:22 (the plan ends there; never after 05:25). C: under 103 GB free: no further
Start. A hold row in an unexpected state, an alert not explained above, or the thermostat not read back: release
and stop the step. A step running late: drop steps from the end of the table (H6 is kept whenever H5 ran).

## 4. Block 3: C7, the time between shots (in the kept waits of H1 and H3)

What is measured (`docs/proposals/2026-12-image-quality-frontier/capture.md`, C7): seconds per shot of a four-shot
group, split into the host's journal phases (focus, arming, capture intent to buffered, hand-over), at 0.1, 0.4
and 1 s.

- **(a) As today** (H1's kept wait, about 10 min): survey runs at one focus position (24243), lamp on, ISO 100,
  f/8, four-shot, 6 groups at each shutter; `cadence.py` (a copy reading tonight's register) fits period =
  overhead + 4 x shutter. Positive control: the fit must reproduce the frontier's 3.0 to 3.2 s a group
  (`results-cadence.json`) within 0.2 s, or the method, not the camera, is read.
- **(b) Lossless compressed RAW** (H3's kept wait, about 10 min), **only if** the camera bridge already offers the
  camera's RAW file type among its properties (read at connect from `camera_status.properties`; no bridge or host
  change is made). The same 18 groups; one frame of each type decoded by the installed `strehl-cli` and compared on
  the same static scene: difference against the photon noise of two uncompressed frames (the control: two
  uncompressed frames must read as noise alone). The camera's RAW type is put back and read back at once, and the
  receiver's archive checked to store the compressed frames (one test group first; if the receiver refuses, (b)
  stops there).
- **(c) Transfer deferred to the next group:** not run tonight. It needs bridge code. Instead, the share of each
  group spent after the fourth exposure (the hand-over of four files) is read from the journal's per-file times, which
  sizes what (c) could save.

**A result that changes nothing:** (a) reads 0.78 +- 0.05 s a shot as before, and (b) saves under 0.2 s a shot or
is not bit-identical. Then C7 closes as the plan says: 0.78 s is the camera's, and the lever is C1 alone.

**Not done:** no feature built, no Pi or bridge change, no frame dropped or discarded (every RAW kept, so no
shutter actuation is spent on a frame not used; the camera shoots electronically), no 16-shot or mechanical shutter,
no change left on the camera. About 150 RAWs, about 3 to 4 GB.

## 5. Block 4 (alternative, decided by the owner before 02:30): tiled capture step 0

`docs/proposals/2026-12-tiled-capture-scoping.md`, sections 4.1 and 9. In place of block 3; the hold steps use its
stacks.

**What must be found as the owner set it, checked before the night is spent on it (02:41 to 03:00):**
- The lens at its near end: the host's `position` within 100 units of 63487 at the first connect.
- The area framed: a screenshot of the test desktop's live preview (`strehl-control.py screenshot --route
  capture`, no exposure) shows the head, pronotum and a leg's base.
- In focus at closest focus: the product's calibration at f/8 (`calibrate`, as the scoping says, for the aperture
  and the range); its in-focus range must start within 300 units of the near end. If any of the three fails, block 4
  is not run; block 3 runs instead, and that is recorded.

**The stacks.** Exposure by hand: 2.5 s (1638410) with a ladder of 1/8 s (65544) and 1/80 s (65616), not the
calibration's (about 13 s at this magnification). The tile: H1's S1 in place of the 8-plane stack (fresh hold,
900 s settle, kept): its planes capped so it ends within 70 min of hold-on. The single-shot arm (10 s, 0.5 s,
1/20 s, one shot): S2 by step 10 in the last minute of S1's kept time, sized to end before the cap; its end kept;
then step 14 on it. H2 to H6 as section 3 with 8-plane stacks. No hold is spent twice.

**Disk: block 4 cannot run tonight unless the root frees C:.** The tile is 29 to 57 GB and the arm 7 to 14 GB.
D: has 55 GB free and each run must be moved off it when it completes, but C: has 118 GB with a floor of 100:
the tile alone would take C: under the floor. Needed: at least 60 GB more free on C: (or a scratch drive the root
names) before the go. Without it, the tile is capped at about 40 planes, which does not answer step 0, and block 4
should not be chosen.

**Time:** about 2.5 to 3 h with the arm (the scoping's figure); with the hold steps H2 to H6 after it, the night does
not end by 05:22. If block 4 runs: H1 (tile, step 10, arm, step 14), H2 (clean close), H3 (H2 close and unmarked
check) only; H4 to H6 dropped.

## 6. Disk

Six hold stacks of about 1.4 GB and block 3's 3 to 4 GB: about 12 GB on C:, from 118 to about 106 GB. Each run is
moved off D: as it completes (`adopt`). The hold stacks' RAWs are not picture evidence: if C: reaches 105 GB, those
of H1 to H6 are deleted after their journals and manifests are copied into the record, each folder by its exact id.

## 7. Restore and read-back (05:22 to 05:45)

1. No hold held (release any standing row through the test desktop); alerts [] (H6 cleared it; if not, read
   Heat 21 by hand, then the row's Dismiss).
2. `power_plan` on; the owner's plan with `day2.settings()` and read back (camera connected).
3. The camera's exposure as found at tonight's first connect, set and read back; the last capture at that
   exposure if it differs (H6's stack is shot at the owner's 1 s; if as found is not 1 s, say so).
4. Test desktop closed; disconnect; lamp and camera off through the host; **both plugs cut directly and read off,
   0 W**.
5. Thermostat **Heat 21** read from the appliance; holds active none held, alerts []; `%LOCALAPPDATA%\Strehl\holds`
   empty; the Pi's `holds.json` byte-equal (`filecmp`).
6. `ownerlist.py` after against before: the five files byte-equal; expected changes only in `heating-hold.log` and
   the receiver's `receiver.runs.json` and `receiver.stored-sizes.json` (day 8). D: listing equal.
7. Loggers stopped; the dead-man stopped by its pid **after** the read-back; my processes only; the backups and
   the scratch copies of the owner's settings deleted. SendMessage "RIG RESTORED" with the read-back lines.

## 8. Needed from the root at the go

- Candidate 17's build id and hashes (and that the smoothness run is over).
- Block 3 or block 4; for block 4, 60 GB more on C: and the owner's restage done.
- Step 8: yes (and the cross-build of the test binary before 02:30) or drop.
- C7 (b): yes to the camera's RAW file type changed for about 10 min and put back, or drop (b).
- Step 7: cut (proposed) or run in place of H4 to H6.
