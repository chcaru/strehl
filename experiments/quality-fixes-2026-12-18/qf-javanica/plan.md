# Lane qf-javanica: the plan for the jewel beetle's rig night (stage A)

Written on 2026-12-21 from records and code only. Nothing on the rig was read or switched. Ledger row
`quality-fixes-qf-javanica-2026-12-21`, branch `impl/qf-javanica`, base main 2159156b4. The subject is a
staged *Cyphogastra javanica*: head, pronotum and the bases of the wing cases, polarisers crossed by hand.

Labels: MEASURED (in the record named), VERIFIED (read in the code), DERIVED (arithmetic on those), ARGUED,
UNVERIFIED. Times are minutes from the start of the session (T). The restore is complete by T+345.

## 1. Method

- **Programs.** The Pi's host as installed (candidate 16). One headless test desktop: a scratch copy of
  candidate 23's packaged `Strehl.exe`, hash compared first, driven by `scripts/strehl-control.py`, with
  scratch `LOCALAPPDATA`, library, catalogue, cache, presets and output. The owner's receiver stays as it
  runs. No desktop is started within 15 s of another's last call.
- **The driver** opens no file that holds a key. It reads the host's state from the desktop's snapshot and
  sends commands as the desktop's `capture_command`. Plugs are read and switched by their own local calls,
  checked by device id, without a key. The thermostat is read by the read function of the installed
  `heating-hold.py`.
- **Calibration and capture** are the product's own `calibrate`, `accept_calibration` and `start_capture`,
  with its preflight, error correction, highlight groups and managed power.
- **Left as found.** The host's plan, marks, step, highlight groups, outline, error correction and managed
  power are recorded at the first read, and the aperture, ISO, shutter, shots and lens position at the first
  connect. All are sent back at the end and compared field by field.

**The owner's files this desktop touches.** It is pointed by path at the owner's `capture.json`. Everything
the Capture step keeps lies beside that file (VERIFIED, `capture-client.rs` `settings_folder`).

| File beside `capture.json` | Read | Written tonight |
| --- | --- | --- |
| `capture.json` | yes | no: only when a connection is saved in the window (`Work::Configure`) |
| `capture-plan.json`, `capture-lamp.json`, `capture-step-offer.json`, `capture-focus-offsets.json` | yes | no: only by their own settings, which are not touched |
| `capture-camera.toml` | if present | no |
| `holds.json` | yes | no |
| `holds\` (the hold's record) | yes | **yes, needed by the hold**; the record goes when it is given back |
| `capture-lens-memory.json` | yes | **yes**: when the lamp's switch is seen, and by a calibration (this subject's width, its survey's folder) |
| `hold-programs\` state and log | by the program | **yes, by the installed hold program itself** |

- **The hold cannot work without its record being written there.** That is also the safe place: the receiver
  sweeps those records at log-on.
- **The lens memory** is copied, with its size and time, before the desktop starts. It is not put back: the root
  ruled that the trace of a real calibration stays.
- **The kept survey.** A desktop that *starts* deletes the survey folder this memory names, before any calibration
  (VERIFIED, `capture-workspace.rs`, `kept_checked`; only a run marked as a survey or a test, never a stack). So the
  memory is read first, and if it names a folder no desktop is started. A folder that is missing is tolerated: the
  delete then does nothing (`own_run::remove`). This lane's own survey is copied aside before its desktop is closed.
- The library, the projects list, checks and presets are not beside `capture.json`, so they are scratch.

## 2. Ends, step and passes

- **The tool finds the ends.** The lens starts at 60,000, inside its travel (1,509 to 63,487), where the
  prior subject was in focus. The sweep extends itself. If nothing is found, `search_whole_travel` once.
- **The framing early.** The first test frame is developed plainly and compared with the owner's box; the
  root gets its path. The framing is not changed whatever it shows.
- **Expected** from the prior subject at this distance, a guess until the calibration: span 5,900 to 6,300
  units, sharp depth 110 to 126, calibration step 15 to 17.

**Three passes, each over the whole depth** (the root's ruling). The passes' step is three times the
calibration's, and never over 45. Pass 2 starts a third of that step later, pass 3 two thirds, and the end mark
moves with the start, so the three grids interleave exactly. Each pass is a complete stack; together they sample
at the calibration's step. All three share exposure, rungs, aperture and direction. **About 134 to 141 planes a
pass.** No reason against it was found: the lens goes to absolute positions, always from the same side, and the
journal records the position read back and the lamp's watts at every plane (VERIFIED on night 11's stack). What
is not known is how well frames of different holds register to one another; that decides only the union.

Seconds a plane and minutes a pass. A four-shot group takes 4 T + 3.2 s, a rung group about 3 s over its
exposures and 4.3 s at least (8 s MEASURED on night 11, the others DERIVED):

| Base | Every plane: s | 141 planes, min | GB a pass | Every second plane: s | 141 planes, min | GB a pass |
| --- | --- | --- | --- | --- | --- | --- |
| 1 s | 15.8 | 37 | 61 | 11.5 | 27 | 44 |
| 2 s | 19.8 | 47 | 61 | 15.5 | 36 | 44 |
| 4 s | 29 | 68 | 61 | 24 | 56 | 44 |
| 8 s | 48.8 | 115 | 61 | 42 | 99 | 44 |

**The rule, written before the exposure is known.** A pass may take **at most 62 minutes** (section 6). The first
line that fits is taken:

1. the calibration's base, highlight groups on every plane;
2. the same with groups on every second plane, the product's default;
3. the same with the base shortened by at most one stop;
4. if that does not fit either, the base goes down by what is missing and the record says by how many stops. The
   three passes together still gather three times one pass's light.

Example: at a calibrated 8 s, line 3 gives 4 s with groups on every second plane: 56 minutes and 44 GB a pass.
If a pass takes 41 minutes or less, a fourth hold fits and is kept for a repeat.

## 3. Exposure and highlight groups

**What the product does (VERIFIED, `survey-cmd.rs`, `worker.rs`).** The base puts the body's top at 0.8 of
full scale. The shortest rung puts the brightest highlight of the survey's short frames, plus one stop, at 0.8.
Up to two middle rungs are added while they bring enough sites to a signal over noise of 50. When the PC counts
64 or more pinned 2 x 2 cells in a plane's shortest rung, the host takes one more group about two stops
shorter. All of it is on by default.

**The headroom reading, before the capture.** Three planes, near, middle and far: in each third of the range,
where the survey holds the most highlight. At each, four-shot groups at the base, at each planned rung, and two
and four stops under the shortest rung, down to 1/250 s. From the RAWs, per colour: the glint peak in stops
over the base's full scale, taken from the longest exposure that does not pin it, and the photosites and
cells at the pin in every exposure. A peak counts only when four neighbouring sites of its colour, or two of
the four members, show it. **Input that must fail:** the base itself, which must read pinned at the same
places.

**The rule that fixes the rungs.**

1. The product's rungs stand if the brightest glint of the three planes, in the worst colour, lies at or under
   **half of full scale** in the shortest rung. The stop of margin is there because three planes are not all.
2. If not, the shortest rung is shortened until it does. If neighbouring rungs are then more than 10 times
   apart, a third goes between.
3. Planned rungs stop at 1/125 s: the lamp's ripple is 0.4 to 1.1 % there and 3.1 % at 1/250 s (MEASURED,
   hunt log Q8). The reaction stays on and may go two stops further.

**The line the capture must pass:** no glint pinned in any colour in the shortest group of any plane that has
rungs, the reactive group counted. It is read on the three planes before pass 1 and over every rung
group afterwards. If it fails, the capture goes ahead when the reaction covers it, and the record says by how
many stops each colour falls short.

## 4. The new bulb

- Lit once and not cut again until the end, the gaps between holds included. The first 3 minutes do not count.
- **Light:** 6 four-shot groups at one plane, one a minute (24 frames), with the regions and the rule of
  session 2's `analyse.py` unchanged. **Watts:** the host's own readings from its state; no direct request to a
  plug while the host works, which collided once in session 2.
- **Lines** (the root's): no step over 4 % between neighbours, no drift over 6 % across 16 shots, no step over
  6 % inside a group. The failing bulb broke them (19.5 % and 24 %), which is the input that fails.
- **Failure:** wait 10 minutes, read once more, then capture anyway and flag it.

## 5. If a plug or the PC does not answer

- **What the host does.** During the planes no plug request can end a run; the risk sits at Start and at the
  end (VERIFIED in the record of lane `qf-plugretry`, on its own branch). Before every group it reads the PC's
  free space, one try of 3 s; a miss ends the run ([qf-closeupplan.md](../qf-closeupplan.md) section 6). Not seen
  in 4,982 groups.
- **After a fault** the lamp is cut, the camera stays on, frames in flight wait on the Pi and come with the
  reconnect. **Nothing resumes a stack** (VERIFIED, same record).
- **The heating is given back at the fault** (seen in the rehearsal), so a new try needs the 20 minutes and a new settle.
- **What is done:** reconnect and collect the frames, lamp on, exposure and plan set again, since a camera that was
  switched off wakes at other settings; the driver refuses to start on settings that are not the planned ones. A pass
  that broke is not mended. The next hold takes a whole pass again, pass 1's positions first if pass 1 broke.
- **At most two attempts for each pass.** Then restore, record, stop.

## 6. Heating

- **Route:** the installed hold program, run by the desktop when the host asks. No edit on the Pi.
- **Each hold:** 900 s of settle, cap 90 minutes from hold-on. Released through the product when its pass ends,
  then **at least 20 minutes given back** and running as it likes.
- **Three holds of equal use.** The calibration asks for a stand by itself, which would eat the first hold. So the host's
  own tick for the Heating hold is switched off for the calibration and on again after it; it is one of the settings
  put back at the end. Hold 1 then begins at T+37, and its settle runs under the headroom reading. That gives each hold
  67 minutes, of which a pass may use 62.
- **Read-backs:** the setting found, twice at the start; after every release; twice, 60 s apart, at the end.
  Any difference is reported at once.

## 7. If this PC dies in the middle of a held capture

- **Capture:** the next free-space check gets no answer; the run ends in a fault. **Lamp:** cut by the host.
- **Camera: it stays on.** The host cuts a camera only when it stops answering (VERIFIED, `worker.rs`
  `camera_safe`), and the PC-side dead-man dies with the PC.
- **Heating:** it stays at the hold's target, or at the setting found if that is lower; never off. When the PC runs
  again and the owner's account logs on, the receiver gives back the setting found by itself. Nothing outside
  the PC can.

**Guard: each plug's own off timer, rolling.** The dead-man's process sets both plugs' `toggle_after` to 45 minutes and
sets it again every 10, each time read back. If the PC dies, camera and lamp go off by themselves within 45 minutes. It
needs no key and nothing on the Pi. It never sets a timer on a plug that is off, and it waits while the host itself
asks the plugs at a run's start and end. The timer is kept inside the plug and never turned a plug on (MEASURED at
45 minutes and at 60 s, [qf-rigsessions.md](../qf-rigsessions.md) section 8). Before the camera is powered, the lamp's plug alone shows that
setting it again does not interrupt the lamp and that it is no saved setting. If it interrupts, one timer to T+342 is
used instead.

**The PC-side dead-man** is armed before the camera is powered. It fires on a heartbeat older than 360 s or at T+333.
It imports nothing of this lane's driver: it cuts both plugs by their direct calls, closes the desktop, and runs the
installed hold program's `release` until `check` reads released. It repeats until all of it reads true.

## 8. Timeline and what is dropped first

| Time | Step |
| --- | --- |
| T+0 | B0, read-only: processes, listings, plugs, the setting found twice, lens memory, then the desktop and the host's state |
| T+6 | B1: dead-man armed; the timer proof on the lamp's plug; camera and lamp on; first frame: framing, and where frames land |
| T+14 | Bulb: six groups from the third lit minute |
| T+22 | B2: calibration, with the Heating tick off |
| T+37 | Hold 1; during its settle the headroom reading on three planes; settings fixed and committed |
| T+53 | B3: pass 1, last exposure by T+120; release |
| T+140 | Hold 2; pass 2 from T+155 to T+222 at the latest; release |
| T+243 | Hold 3; pass 3 from T+258 to T+325 at the latest |
| T+325 | B5: restore and read-backs |
| T+345 | The limit |

**Dropped, in this order:** the second bulb reading; the far exposures of the headroom reading; pass 3; pass 2. Never dropped: the restore, its read-backs, the completeness check.

**B4** (hunt log Q8) is dropped by the word on the plan: the time belongs to the three passes and a repeat.

**Completeness of a pass:** `result.json` says complete; every planned group, base and rung, has four stored
members; every receipt has a file of the stated size; nothing is pending on the Pi; 12 frames spread over it
restore and decode. The desktop is closed as soon as a pass is complete and its hold given back, so that it starts no
render outside the queue, and opened again for the next pass.

## 9. Disk and where the frames land

- C: has 311 GB free, the floor is 100 (MEASURED). Three passes take about 132 GB with groups on every second plane, 183
  with groups on every plane; tests and the kept survey add 15 to 20 (DERIVED from night 11's plane sizes).
- **The receiver's folder** was set by the owner to `C:\strehl-scratch\impl\rig\caps\javanica`. A running receiver takes a
  change made through the product at once (VERIFIED, `receiver.rs` `folder`), and the desktop shows the folder it
  uses. The first test frame settles it.
- **If frames land on the capture drive all the same**, a pass is larger than the root's exception allows. No pass is started
  and the root is told.

## 10. The rehearsal

Run on 2026-12-21 against the repository's stand-in host on this PC (`world.py`): scratch settings, simulated plugs, and a
hold fixture that cannot reach the thermostat. Candidate 23's desktop, offscreen. The driver is `jav.py`, the dead-man
`deadman.py`. All MEASURED:

- **Commands:** every one of the night went through the desktop: power, connect, exposure, aperture, four shots, test
  groups, the Heating tick, stand and release, calibrate and its stop, plan with two rungs, a pass of 6 planes with rungs,
  restore. A pass took over the settled stand without a second hold.
- **A camera fault in the middle of a pass:** the host cut the camera, the hold was given back at once, the reconnect
  worked, and the driver refused to start on the settings the camera woke with.
- **The restore:** settings, plan, tick and lens as found; both plugs off at 0 W with no timer left and their saved settings
  as found; `check` released.
- **The dead-man by itself:** the driver was killed in a running pass with the hold on. It fired 63 s after the last heartbeat
  (limit set to 60 s), cut the camera 1 s later and the lamp 2 s after that, and gave the heating back. All read true
  again 40 s later.
- **The plugs' own timers:** set again 27 times without the plug switching. When they were not set again, in a
  first run with a fault in the driver, both plugs went off by themselves.
- **Faults found in the driver and mended:** a marker that stopped the timers' renewal after a failed command; a wait for
  a released hold that never ended; managed power put back after the camera was off, which the host refuses.
- **Not rehearsed:** anything that needs RAWs (the calibration's survey, the checker, error correction, reactive groups).
  The stand-in needed an uncommitted change so that its simulated rig takes four shots.

## 11. Not settled, not known

- The exposure, the span, and so the length. Whether alignment holds over the whole range on this subject; it held
  on the prior one ([qf-closeupp0.md](../qf-closeupp0.md)).
- Whether the three passes join into one stack without light steps. It is tried after the night and does not gate it.

## 12. The word on the plan, and the last rehearsal

- **Go, with conditions.** B4 is dropped. A broken pass 1 is retaken with exactly its own planes. The Heating tick as
  found is written to a file before it is switched off, switched on again as soon as the calibration ends, and read back
  in the restore. If the dead-man ends the session while the tick is off, putting it back comes first. A calibration
  result far from the prior subject's, with no reason in the subject, is measured again inside the first hold's settle.
- **Rehearsed again whole** ([rehearse.sh](rehearse.sh)) with the driver as it will run (SHA-256 `9fd99dce...` for
  `jav.py`, `ab2655a6...` for `deadman.py`): opening, timer proof, a pass, a fault in a pass and its recovery, a third
  pass, the restore with every line read back; then the driver killed in a pass, ended by the dead-man 61 s after the
  last heartbeat (MEASURED). The stand-in's four shots are [a patch](stand-in-four-shots.patch), not product code.
- **The joining script** ([join.py](join.py)): night 11's 64 planes split into two halves and joined again give the same
  128 groups, names, hashes and receipts in the same order (VERIFIED). Candidate 23's stack of the joined
  folder is, byte for byte, the known master of the whole (`cc01f466...`, MEASURED).
- **The start moved 30 minutes later, the end did not.** T is now that later start and the limit is T+315. Up to T+222
  nothing changes; hold 3 begins at T+243, pass 3 at T+258, and its last exposure is at T+295. If a whole third pass does
  not fit, it takes the planes nearest the lens, at the same settings and shifted start, and is dropped if under a third
  would fit. The dead-man's deadline is T+303.
