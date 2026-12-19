# Lane rig-day12 (2026-12-18, 12:21 to 13:08): the rig pass for Q7 (lane qf-survey's fix)

Brief: the root's message of about 12:15 (lane `rig-day12`, round [README.md](README.md)). The run sheet:
[qf-survey.md](qf-survey.md) section 8 and [reviews/qf-survey.md](reviews/qf-survey.md) section 10 (step 5 skipped,
as the brief says). Procedure: [rig-handover.md](../frontier-impl-2026-12-10/rig-handover.md), with this round's
rules (no heating hold, thermostat read only, no key printed or copied). Worktree
`C:\strehl-scratch\impl\wt\rig-day12` (`impl/rig-day12`, from `impl/qf-survey` head `4e3e553f9`). Scratch
`C:\strehl-scratch\impl\rig-day12\`; captures `C:\strehl-scratch\impl\rig\caps\day12\`. Driver:
[rig-day12/d12.py](rig-day12/d12.py); small results in [rig-day12/results/](rig-day12/results/).

## Verdict

**The fix is confirmed on the rig (MEASURED).** Three passes on the weevil at the close-up, all "Calibrated": every
survey finished complete well inside its deadline, the stall timer and the deadline stayed quiet, no Stop, no
fall-back, the cluster was found every time and its f/8 readings were 120.2, 116.1 and 117.7 units against the
run sheet's 114 to 128. The seeded pass and the lens-memory pass read as the run sheet expects line by line.

Two things the root must weigh (sections 5 and 6): the run sheet's second pass needed a third pass, because the
lens memory is looked up in the bin of the pass's sweep seed and a pass started from 62,000 again missed the
first pass's entry (a pre-existing behaviour); and on passes 2 and 3 the aperture comparison chose f/5.6 and the
readout restated the width to 108.8 and 110.1 units, step 15, beside a summary that says 116 and 118, step 16.

## 1. Build

- `cargo build --locked --release -p strehl-ui --bin strehl-ui` with `CARGO_BUILD_JOBS=8` and NASM on `PATH`,
  12:21:57 to 12:30:22, **exit 0**, 380 "Compiling" lines including `strehl-ui`, `strehl-cli` and
  `strehl-capture` (log `C:\strehl-scratch\impl\rig-day12\build.log`). Tree clean at `4e3e553f9` when it began
  (the only later commits on this branch are this lane's script and record). No quiet flag at the start.
- The binary `target\release\strehl-ui.exe`, copied to `C:\strehl-scratch\impl\rig-day12\bin\Strehl.exe`:
  SHA-256 `aa60a7081aa42a8fd5669d9a2dbe9a48785806628f02801a706e1231165bd084`, both copies (VERIFIED).
- The Pi's host as installed (no deploy): `strehl-capture-headless` `ed5946aafd4a`, `strehl-sony-ptp`
  `fa00af42953c`, MainPID 115392.

## 2. The test desktop and its settings

- Scratch Capture settings written by `d12.py settings` at 12:30:41: the host's address and pairing key and the
  receiver config path read from the owner's `capture.json` at run time, never printed or logged; no `holds.json`
  and no lens memory beside it. Deleted at the restore (13:07:51); a search of the scratch for the key found no
  file holding it (13:07:58).
- Launched 12:30:41 (pid 26904) with a scratch `LOCALAPPDATA`, library, output and session, no `STREHL_*`
  variable inherited, through `scratchguard` checks. Its request log: "this desktop runs its holds as desktop
  2a6caa89" with no hold named; the host's Heating entry read `desktop_connected: false` before and after it
  started and before every pass.
- **Reading of the brief, for the root.** The test desktop follows its runs through the receiver's registry, so
  its settings name the owner's receiver config path (the hand-over's assembled settings carry it). The desktop
  process reads that file and the registry as the product does; this lane's scripts never opened, listed or
  hashed anything under `StrehlCaptureReceiver`.
- One offscreen screenshot instance (pid 107516, 12:31:3x, scratch settings, its own scratch `LOCALAPPDATA`)
  checked the stage: [liveview-59523-1600x1100.png](rig-day12/results/liveview-59523-1600x1100.png) shows the
  weevil framed as on day 10 (antenna and club above, the blue-green scaled body below, the same outline).

## 3. The heating: no hold, the thermostat only read

- **Every pass sends a stand request whatever the desktop's holds** (`stand_for_pass` asks when the host has an
  enabled hold that can stand; there is no desktop switch against it). The brief's "make sure it cannot ask"
  cannot be met by settings alone. It was met in effect: no desktop that runs Heating was connected (checked
  before each pass), so the host failed each request at once. Its row read `released`, outcome `failed`, "no
  desktop that runs this hold is connected", **no alert**, nothing run (`d12log.txt`, 12:34:36 and later). The
  rows were gone from the host's list by the restore (`active []`, `alerts []`).
- Thermostat reads only (the owner's script, `read`): 12:26 Heat 21, furnace idle, indoor 21 C; the furnace ran on
  its own call at 12:45 and 13:06; 13:07:58 Heat 21, idle, 21 C. Never written. No hold program exists in the
  test desktop's settings; the owner's `hold-programs` was not opened.

## 4. What was run (MEASURED)

| Time | Step |
| --- | --- |
| 12:26:06 | As found (`d12.py found`, reads only) |
| 12:30:31 | Dead-man `d12.py deadman watch 360 15:30`, pid 50576 (deadman2's end state without any thermostat step, the camera as found, the plan as found, lamp and camera cut); logger pid 30444 |
| 12:31:02 to 12:31:14 | Camera powered through the host, connected 12:31:11 (ISO 100, 1 s, f/8, four-shot, "lens returned to 59523"); lamp lit, 164.9 W at its plug. Managed power left on, as found |
| 12:34:35 to 12:45:12 | Pass 1 from 62,000 (seeded from the sweep) |
| 12:45:41 | Pass 1's survey moved to `caps\day12\pass1\` |
| 12:45:53 to 12:56:5x | Pass 2 from 62,000: a second seeded pass (section 5) |
| 12:57:25 | Pass 2's survey moved to `caps\day12\pass2\`; aperture f/8, ISO 100, 1 s, four-shot set back on the host |
| 12:57:41 to 13:06:52 | Pass 3 from where pass 2 left the lens (56,571): the lens-memory pass |
| 13:07:31 | Pass 3's survey moved to `caps\day12\pass3\` |
| 13:07:41 to 13:07:58 | Restore and read-back (section 8) |
| 13:08:13, 13:08:25 | Logger stopped by its file; dead-man stopped by pid after the last plug read (it never fired) |

No Accept was pressed in any pass.

## 5. The passes against the run sheet

The run sheet's f/8 readings are the survey reader's (`survey.step.width`); passes 2 and 3 then had their result
restated to f/5.6 by the aperture comparison (section 6), so their f/8 reading is taken from the lens memory's
record and the summary sentence of the same result ("about 116 focus units; a step of 16"), which hold the reading
before the restatement (`capture-workspace.rs` 2492 and 2894 to 2902, VERIFIED by reading).

**Pass 1, seeded from the sweep** (run sheet step 2, from 62,000; scratch lens memory empty):

| Expected | Reading | Result |
| --- | --- | --- |
| `sweep_curve_width` 700 to 1,100 | 851.0 (235 tiles) | pass |
| `survey_plan.source` "sweep" | "sweep" | pass |
| `w0` 84 to 189 | 119.3 | pass |
| cluster 55 at `w0 / 4.5` | 55 at 26.5 (119.3 / 4.5 = 26.5) | pass |
| RAWs 130 to 175 | 138 planned, 138 RAWs in the folder (110 at 1.3 s, 28 at 1/25 s) | pass |
| Journal ends `finished` "complete" before `deadline_s` | "complete", 138 of 138, 385.9 s from `created` against 611.8 s | pass |
| No `stop` in the journal | none | pass |
| "Calibrated" | "Calibrated" at 577 s | pass |
| Sharp depth 114 to 128 | **120.2 units** (p10 101.0, p90 146.1) | pass |
| Source "dense cluster: ... spaced ~28 units" | "dense cluster: 62 positions spaced 26 units" (12.2 widths) | pass |
| No `step.fallback` | absent | pass |
| Step 16 to 18 | 17 | pass |
| In focus within two widths of day 10's 56,169 to 62,109 | 56,175 to 62,141 (6 and 32 units off) | pass |
| Refutes: width under 110 or over 135; source "default" | not met | not refuted |

Run sheet step 3, from pass 1's journal: RAWs 138 against `raws` 138; first to last frame 378.7 s against
`seconds` 361.2 s (+4.8 %; `created` to `finished` 385.9 s, +6.8 %); `focus_intent` targets: the grid 119 to 120
apart (41 gaps), the cluster 26 to 27 apart (42 gaps), as planned.

**Pass 2, an unplanned second seeded pass.** The driver moved the lens to 62,000 again, as for pass 1. The pass
seeds its sweep at the lens position (the desktop had not moved the lens itself, so `moved` is true and the seed
is the position) and looks the lens memory up in that position's 2,000-unit bin (62,000); pass 1 had recorded its
width at its busiest position's bin (60,142, bin 60,000). So pass 2 found no remembered width and seeded from the
sweep again (`capture-workspace.rs` 1984 to 2043, `capture-measure.rs` 956 to 984, VERIFIED by reading; the
behaviour dates from `1cf40c51f`, not from this fix). Its readings, all MEASURED:

| Line | Reading |
| --- | --- |
| Curve, plan | 936.5 (244 tiles); "sweep", `w0` 137.5, cluster 55 at 30.6, 141 RAWs, 368.6 s, deadline 622.8 s |
| Journal | "complete", 141 of 141 (112 at 1.3 s, 29 at 1/25 s), 395.3 s from `created`; first to last 388.1 s (+5.3 %); no stop; grid 137 to 138 apart, cluster 30 to 31 |
| Sweep | 51,487 to 63,487, 65 positions, range 55,064 to 62,032, **busiest 56,571** (pass 1: 60,142) |
| f/8 width | **116.1 units** (lens memory record; summary "about 116 focus units; a step of 16"): -3.4 % against pass 1 |
| Source, fall-back | "dense cluster: 61 positions spaced 30 units" (14.2 widths as restated); no `fallback` |
| Readout as shown | Sharp depth "109 units", Step 15, "set f/5.6" (restated, section 6); In focus "56,192 – 62,379, and past an end" |

**Pass 3, the lens-memory pass** (run sheet step 4: "calibrate again", from where the last pass left the lens,
56,571, bin 56,000, where pass 2's 116.1 was remembered). The reason for this third pass is the one above: pass 2
did not exercise step 4.

| Expected | Reading | Result |
| --- | --- | --- |
| `survey_plan.source` "lens memory" | "lens memory" | pass |
| `w0` the previous reading | 116.08 (pass 2's record) | pass |
| cluster 41 at `w / 4` | 41 at 29.0 | pass |
| RAWs 115 to 160 | 120 planned, 120 in the folder (90 at 1.3 s, 30 at 1/25 s) | pass |
| Journal "complete" before `deadline_s` | "complete", 120 of 120, 333.9 s against 531.2 s; first to last 326.7 s against 307.5 s planned (+6.2 %); no stop | pass |
| Sharp depth 114 to 128 at f/8 | **117.7 units** (lens memory record; summary "about 118 focus units; a step of 16") | pass |
| Source "dense cluster" at about 30 units | "dense cluster: 36 positions spaced 29 units" (9.9 widths as restated) | pass |
| No `fallback` | absent | pass |
| Within 4 % of the first pass | -2.1 % against pass 1's 120.2 (+1.4 % against pass 2's 116.1) | pass |
| Refutes: a fall-back, a width outside 110 to 135, over 6 % between passes | not met at f/8 | not refuted |
| Readout as shown | Sharp depth "110 units", Step 15, "set f/5.6" (restated); In focus "56,205 – 62,386" | see section 6 |

Its sweep: window 53,571 to 63,487, 54 positions, range 56,206 to 62,294, busiest 56,612; curve 851.8 (306 tiles).
Journal: grid 116 to 117 apart (47 gaps), cluster 29 apart (40 gaps).

**The deadline and the stall timer stayed quiet in every pass.** `gives_up_seconds` counted down from about
603, 614 and 504 s at the first RAWs and stood at 247, 239 and 223 s with 129 of 138, 136 of 141 and 110 of 120
taken. No give-up words, no Stop, no `stop` event. Planned against taken, first to last frame: 361.2 / 378.7 s,
368.6 / 388.1 s, 307.5 / 326.7 s: the host's timing read 4.8 to 6.2 % under the rig (the run sheet said 8 to 9 %).
The running line read as designed, "Survey: 0 of 138 RAWs, about 6 min left" to "Survey: 138 RAWs taken, read on
this PC". No capture during a sweep in any pass.

Each pass also shot its test pair (2 single RAWs), the aperture arms (9 at f/5.6 and 9 at f/11) and one proof
plane; the product deleted those folders itself (only the survey folders were new on D: after each pass).

## 6. What read wrongly or surprised (for the root; nothing changed here)

1. **The readout and the summary disagree after the aperture choice.** On passes 2 and 3 the comparison chose
   f/5.6 ("f/5.6: finest detail ×1.17 over f/8"; "f/5.6: f/8 ×1.13, within the error and twice the exposure"), and
   the result's width and step were restated to f/5.6: the readout says "Sharp depth 109 units" / "110 units" and
   Step 15, the summary in the same result says "about 116" / "about 118 focus units; a step of 16". The restated
   108.8 falls under the run sheet's 110 line if read as the survey's reading. The owner's standing choice is f/8.
   Pass 1 kept f/8 ("f/8: finest detail ×1.14 over f/5.6").
2. **The lens memory misses a pass started where the previous one started** (section 5, pass 2): record at the
   busiest position's bin, lookup at the sweep seed's bin. In the owner's flow the lens is left at the busiest
   position, and a second Calibrate from there finds it (pass 3).
3. **The busiest position flips** between the antenna club (about 56,600, passes 2 and 3) and the body (60,142,
   pass 1), so the cluster sits on different parts of the subject: 116 to 118 units at the club, 120 at the body.
4. **A finished pass fills its plan onto the host without Accept** (`plan_fill`): after pass 3 the host held Start
   56,146 and End 62,445 with both marks set, step 15, a ladder at 0.8 s with a reactive 1/13 s, f/5.6 and 4 s.
   The brief's "the result is read, not applied" does not hold for the host's plan; the restore put the owner's
   back (section 8).
5. In focus on passes 2 and 3 reaches 62,351 and 62,358 in the summary, about 2.1 widths above day 10's 62,109,
   "still in focus at the last frame" (the run sheet's two-width line is for the first pass, which met it).

## 7. As found (12:26 to 12:31, MEASURED from the devices)

| Item | As found |
| --- | --- |
| Host | `disconnected`, "Camera shut down · supply off", sequence 97, MainPID 115392 |
| Owner's plan | Start 23,850, End 25,206, `start_set`/`end_set` false, step 8, 500 / 128 / 120, ladder every 2 at 1/20 s with a reactive 1/200 s, subject 22,642, error correction on (2), managed power on, ROI 0.1 / 0.1 / 0.8 / 0.8 |
| `lens_travel` | near 1,509, far 63,487 (FE 100mm F2.8 Macro GM OSS + 2X Teleconverter) |
| Lens | `lens_restored` to 59,523; "lens returned to 59523" at the connect |
| Camera at first connect | ISO 100, 1 s (655370), f/8, four-shot |
| Holds | Heating enabled, on a desktop, `on_fail` stop, `desktop_connected` false; active [], alerts [], reminders [] |
| Plugs | camera off 0 W, lamp off 0 W |
| Thermostat (read) | Heat 21, furnace idle, indoor 21 C |
| `capture.json`, `holds.json` (size and time only) | 239 B, 672 B, times recorded |
| `capture-lens-memory.json` | `6bd1cfe9…` |
| `optical-cutoffs.json`, `optical-restore-choices.json` | `e5fb8436…`, `c67b6a05…` |
| `%LOCALAPPDATA%\Strehl` listing (names, sizes, times; `hold-programs` left out) | 1,218 files; `holds` empty; `logs` absent |
| `D:\StrehlCaptures` | 156 entries; 59.6 GB free |
| Pi `holds.json` | `886447b0…` |
| Processes | the owner's receiver (pid 109400) the only Strehl process; no quiet flag |

## 8. Restore and as left (13:07:41 to 13:08:25, MEASURED from the devices)

`d12.py restore`: desktop closed (`shutdown` accepted, pid 26904 gone); host idle; holds none; the owner's plan sent
again (Start, End, step and ladder differed after the passes); the camera set to ISO 100, 1 s, f/8, four-shot, lens
59,523, read back equal (13:07:50); lamp off through the host, camera off through the host; the settings file with
the key deleted.

| Item | As left | Equal |
| --- | --- | --- |
| Owner's plan | every field above, `start_set`/`end_set` false, ROI and `lens_travel` equal (`plan_diff` empty, 13:07:58) | yes |
| Camera | ISO 100, 1 s, f/8, four-shot, lens 59,523 before power-off; `lens_restored` to 59,523 | yes |
| Host | `disconnected`, "Camera shut down · supply off"; MainPID 115392, NRestarts 0 (never restarted) | yes (sequence now 115) |
| Holds | active [], alerts [], reminders []; Heating `desktop_connected` false | yes |
| Plugs | camera off 0 W, lamp off 0 W (13:07:51, read again 13:08:23) | yes |
| Thermostat (read) | Heat 21, idle, 21 C | yes |
| Owner's five files | sizes and times of `capture.json` and `holds.json`; SHA-256 of the other three | yes |
| `%LOCALAPPDATA%\Strehl` listing | 1,218 files, no line differs; `holds` empty; `logs` absent | yes |
| `D:\StrehlCaptures` | 156 entries, listing identical; 59.6 GB free | yes |
| Pi `holds.json` | `886447b0…` | yes |
| Scratch files holding the key | none | |
| Processes of this lane | desktop 26904, screenshot 107516, passes, restore, logger 30444, dead-man 50576: all gone | |

The camera was on from 12:31:02 to 13:07:51.

## 9. Kept on disk

| Folder (`C:\strehl-scratch\impl\rig\caps\day12\`) | What | Files | Bytes |
| --- | --- | --- | --- |
| `pass1\stack-1797626167959-115392` | Pass 1's survey (seeded, banded cluster 55 at 26.5) | 142 (138 RAWs) | 4,482,221,581 |
| `pass2\stack-1797626842362-115392` | Pass 2's survey (seeded, cluster 55 at 30.6, at the antenna club) | 145 (141 RAWs) | 4,519,819,433 |
| `pass3\stack-1797627536255-115392` | Pass 3's survey (lens memory, cluster 41 at 29.0) | 124 (120 RAWs) | 3,789,385,366 |

12,791,426,380 bytes in all, counted and compared before and after each move. Pass 1's folder is the run sheet's
"real banded cluster to replay offline against every long position"; pass 3's is the lens-memory cluster.

In the repository, [rig-day12/results/](rig-day12/results/) (7.4 MB): each pass's progress log (`cal-pass*.log`),
its 3 s polls (`cal-pass*.jsonl`), its final calibration snapshot (`cal-pass*.json`), the journal readings
(`journal-pass*.json`), the driver's log (`d12.log`), the transitions log (`d12log.txt`), the thermostat reads,
the dead-man's log, the trimmed as-found and as-left records, and the live view. Checked for addresses and keys
before the commit (none). The scratch folder's caches and the binary copy are deleted after the commit.

## 10. Traps met

- Calibrate from a fixed lens position for a lens-memory pass, and the memory may be missed (section 5).
- The pass's stand request goes out whatever the desktop's holds; check `desktop_connected` false first.
- A finished pass leaves its own plan and aperture on the host without Accept; restore the plan from a script.
- The driver's first end-of-pass test ended on pass 2 while its proof plane was still running; it now waits for
  the proof's line (pass 2 was read again after the proof, `cal-pass2.json`).
- The aperture comparison's restatement changes the readout's width; read the survey's f/8 reading from the lens
  memory or the summary.

## Part 2: the aperture series (13:14 to 13:35)

The root's message after part 1: a capture only, no analysis. Which aperture is sharper at the close-up was never
measured; the passes' aperture comparison flipped. Driver: [rig-day12/d12ap.py](rig-day12/d12ap.py) (`series`,
`manifest`); the as-found, dead-man, camera-up and restore steps are part 1's `d12.py`. No test desktop ran: every
run went to the host directly as a survey-kind `capture_positions` run, so no plan was written and no hold was
asked. Small results in [rig-day12/results/part2/](rig-day12/results/part2/).

### What was shot (MEASURED)

| Time | Step |
| --- | --- |
| 13:14:49 | As found again (equal to part 1's as-left: plan, holds none, plugs 0 W, Heat 21 idle 21 C, owner files, 1,218 listed files, D: 156 entries and 59.6 GB free, Pi `holds.json` `886447b0…`, MainPID 115392) |
| 13:15:05 | Dead-man pid 111244 (deadline 15:00); logger pid 92912 |
| 13:15:09 to 13:15:21 | Camera powered through the host, connected 13:15:18 (ISO 100, 1 s, f/8, four-shot, lens returned to 59,523); lamp lit |
| 13:15:22 to 13:18:42 | Warm-up: the series waited until the camera had been on 210 s with the lamp lit |
| 13:18:42 to 13:33:59 | Ten runs, each moved off D: as it ended (`files` and `bytes` equal before and after each move) |
| 13:34:07 to 13:34:20 | Restore and read-back |
| 13:34:31, 13:34:40 | Logger stopped; dead-man stopped by pid after the last plug read (it never fired) |

- **Positions:** 33, 15 units apart, 59,902 to 60,382, centred on pass 1's busiest 60,142; ascending in every run,
  the host's approach to 59,774 first (from below). Every `focus_complete` read back the position asked (330 of
  330).
- **Exposure:** single-shot (`shots_per_plane` 1 read back), ISO 100; apertures and shutters set exactly as asked
  and read back from the host and from the camera's own `FNumber` on every frame: f/5.6 at 0.5 s, f/6.3 at 0.6 s,
  f/7.1 at 0.8 s, f/8 at 1 s, f/11 at 2 s. No nearest value was needed.
- **Order:** round 1 f/5.6, 6.3, 7.1, 8, 11 (13:18:49 to 13:26:20); round 2 f/11, 8, 7.1, 6.3, 5.6 (to
  13:33:58). 75 to 92 s a run of 33 RAWs from f/5.6 to f/8, 124 s at f/11.
- **33 RAWs in every run, 330 in all; nothing missing.** Lamp 193.9 to 201.5 W at the frames (the host's reading
  in each `capture_buffered`).
- **The furnace** (thermostat read every 30 s, never written; Heat 21 throughout) ran on its own call from about
  13:26:5x to 13:29:0x, during **round 2's f/11 run (29 of 33 frames) and the start of its f/8 run (16 of 33)**;
  the manifest marks each frame with the nearest read (at most 15 s away). Round 1 was shot with the furnace idle.
  The hand-over's unreviewed settle facts (frames smear while it runs and for about 8 to 9 minutes after) would
  touch every run of round 2; the mirrored order lets round 1 stand alone.

### The manifest

`C:\strehl-scratch\impl\rig\caps\day12\aperture\manifest.json` (a copy in
[results/part2/manifest.json](rig-day12/results/part2/manifest.json)): the positions, the ten runs (round,
aperture and shutter as set and read back, folder, times, move check), and one row per RAW: file, round, aperture
as set and as the camera read it, shutter code and seconds, the camera's shutter value, ISO as set and as the
camera read it, position commanded and read back, capture time, the lamp's watts, and the nearest thermostat read
(mode, target, state, indoor, seconds off).

| Round | f/5.6 0.5 s | f/6.3 0.6 s | f/7.1 0.8 s | f/8 1 s | f/11 2 s |
| --- | --- | --- | --- | --- | --- |
| 1 | 33 | 33 | 33 | 33 | 33 |
| 2 | 33 | 33 | 33 | 33 (16 with the furnace running) | 33 (29 with the furnace running) |

Folders `aperture\r<round>-f<aperture>-stack-<id>`: 371 files (330 RAWs, the runs' own records and the
manifest), **11,325,963,450 bytes**.

### As left (13:34:20, MEASURED from the devices)

Plan equal (`plan_diff` empty: Start 23,850, End 25,206, marks unset, step 8, ladder, subject, error correction,
managed power, ROI); camera ISO 100, 1 s, f/8, four-shot and lens 59,523 read back before power-off; host
disconnected, "Camera shut down · supply off", MainPID 115392; holds none, alerts none; camera plug off 0 W, lamp
plug off 0 W (13:34:14, read again 13:34:39); thermostat Heat 21, idle, 21 C (read); the owner's five files equal;
the owner's listing 1,218 files, no line differs; `D:\StrehlCaptures` listing equal, 59.6 GB free; Pi `holds.json`
equal; no scratch file holds the key; no process of this lane left.

## Part 3: the aperture comparison and Stop on the rig (17:09 to 18:04)

The root's message after part 2's analysis (f/5.6 visibly softer than f/8 at this staging, f/7.1 equal, f/11
worse): run lane `qf-apcompare`'s fix and the survey reviewer's last Stop change (`7258a2334`) on the rig. Run
sheet: [reviews/qf-apcompare.md](reviews/qf-apcompare.md) section 10 with the lane's
[qf-apcompare.md](qf-apcompare.md) section 8. Driver: `d12.py` (new: the owner-desktop and idle guard before every
pass, copies of each new run's journal while a pass runs, `stopcal`), [rig-day12/d12ap3.py](rig-day12/d12ap3.py)
(one pass's readings). Results in [rig-day12/results/part3/](rig-day12/results/part3/).

### Verdict

**The aperture fix holds; the survey does not (MEASURED).** All three passes kept f/8 and left the camera at f/8.
f/5.6 read 0.766, 0.747 and 0.807 of f/8 and f/11 read 0.852, 0.843 and 0.898, with errors of 0.015 to 0.025.
The readout, the summary and the Plan row agreed in every pass, and the Plan row never set an aperture. Passes 1
and 2 judged both arms clearly behind. Pass 3 said "could not tell" and kept f/8, because the reference's own
control failed. That came from the survey: on passes 2 and 3 (lens memory) the dense cluster gave no width and
the reader fell back to every long position. It read 146.3 and then 167.0 units, against 114.1 on pass 1. The
lens memory carried each high reading into the next pass's plan. This is Q7's machinery and refutes its
part-1 confirmation on this staging. Stop worked on the real host: with frames arriving, the survey stopped
within 3 s, and only the run in hand was touched. The "before the host names it" case was not reached (the host
named the survey within the desktop's first look); a Stop before its first RAW stopped it with 0 RAWs.

### Build and set-up

- `git merge --no-ff impl/qf-review-apcompare` (`07974f8f9`) into this branch: `765247204`. Full release build
  (`cargo build --locked --release -p strehl-ui --bin strehl-ui`, `CARGO_BUILD_JOBS=8`) 17:09:16 to 17:18:15,
  **exit 0**, 380 "Compiling" lines including `strehl-cli` and `strehl-ui`. `Strehl.exe` SHA-256
  `821d001c3f11ec95b8bd699b2df3e1b9af36d70942354d7d6ad1040be4854759` (the copy and `target` equal). No quiet flag.
- As found 17:18:33: identical to part 2's as left (plan, holds none, plugs 0 W, Heat 21 idle 21 C, owner files,
  1,218 listed files, D: 156 entries and 59.6 GB free, Pi `holds.json` `886447b0…`, MainPID 115392). Strehl
  processes: the owner's receiver (pid 109400) and the root's integration desktop from
  `C:\strehl-scratch\impl\integration\c20\` (pids 67668 and its worker 104596); none from the installed folder.
- Dead-man pid 100440 (deadline 19:30), logger pid 23264, test desktop pid 93728 (scratch settings as in part 1,
  no holds file, empty scratch lens memory). Camera powered 17:19:05, connected 17:19:14.
- **Trap: the camera woke at part 2's last exposure** (ISO 100, 0.5 s, f/5.6), not at the f/8 and 1 s that
  part 2's restore set and read back before power-off. The restore's target was set to the owner's ISO 100,
  1 s, f/8 (part 1's as found), and the camera was set to it at 17:19:3x, before pass 1.
- Guard before every pass and Stop test (`guard_pass`): no Strehl process from the installed folder other than
  the receiver; Heating `desktop_connected` false; `idle_s` 28,312 to 30,557. Each pass's stand request failed
  at the host as in part 1 ("no desktop that runs this hold is connected", no alert). The thermostat was only
  read (before and after each pass; no 30 s log in this part): Heat 21 throughout; the furnace running at
  17:44:34 and 17:44:56 (after pass 2, before pass 3), idle at the other five reads, so it may have run during
  pass 2's end or pass 3's start.

### The three passes (MEASURED)

Pass 1 started from 62,000; passes 2 and 3 from where the previous pass left the lens.

| Line | Pass 1 (17:22:06) | Pass 2 (17:34:07) | Pass 3 (17:44:58) |
| --- | --- | --- | --- |
| Survey plan | "sweep", `w0` 118.7 (curve 848), cluster 55 at 26.4, 138 RAWs, 361 s, deadline 612 s | "lens memory", `w0` 114.1, cluster 41 at 28.5, 123 RAWs, 315 s, deadline 542 s | "lens memory", `w0` 146.3, cluster 41 at 36.6, 113 RAWs, 291 s, deadline 507 s |
| Journal | complete, 138 RAWs, 385.2 s | complete, 123 RAWs, 341.6 s; cluster shot (40 gaps of 28 to 29) | complete, 113 RAWs, 315.4 s; cluster shot (40 gaps of 36 to 37) |
| Width (114 to 128) | **114.1**, "dense cluster: 61 positions spaced 26 units", no fall-back, step 16 | **146.3**, fall-back "every long position (the dense cluster gave no width)" (cluster: 7 positions), step 20 | **167.0**, fall-back, same reason (cluster: 10 positions), step 23 |
| Busiest | 56,629 | 56,624 | 56,602 |
| Arms planned | 34 RAWs, spacing 29 and 28 | 34, spacing 36 and 37 | 34, spacing 41 and 42 |
| Arms shot (copied journals) | f/5.6 17 RAWs 56,412 to 56,869; f/11 17, 56,399 to 56,855; ascending | f/5.6 17, 56,343 to 56,928; f/11 17, 56,329 to 56,915 | f/5.6 17, 56,280 to 56,947; f/11 17, 56,266 to 56,934 |
| f/5.6 `fine` (0.70 to 0.86) | **0.766** ± 0.018 (frames 0.009), 156 tiles, shift +29 | **0.747** ± 0.023 (0.010), 181 tiles, +27 | **0.807** ± 0.019 (0.015), 220 tiles, +25 |
| f/11 `fine` (0.74 to 0.88, judged) | **0.852** ± 0.025 (0.007), 155 tiles, shift -9 | **0.843** ± 0.015 (0.007), 181 tiles, -11 | **0.898** ± 0.021 (0.011), 222 tiles, -12 |
| Control (f/8 even against odd) | 1.001 ± 0.002, passed | 1.008 ± 0.003, passed | **0.169 ± 0.254, failed** (the reference: 20 survey frames 73 units apart) |
| Verdict, choice | measured, f/8; `within_error` [800]; not kept within the error | the same | **could_not_tell**, f/8 kept |
| Aperture row | "f/8: finest detail ×1.31 over f/5.6; finest detail ×1.17 over f/11" | "f/8: finest detail ×1.34 over f/5.6; finest detail ×1.19 over f/11" | "could not tell: two sweeps at one aperture differed by ×0.17; f/8 kept" |
| Compare stage, check | 126 s, 4.4 s | 126 s, 4.0 s | 126 s, 5.0 s |
| Readout / summary / Plan | Sharp depth 114 / "about 114 … a step of 16" / Step 16, no aperture | 146 / "about 146 … step of 20" / Step 20 | 167 / "about 167 … step of 23" / Step 23 |
| Host after the pass | f/8; marks 56,086 to 62,257 set, step 16 | f/8; 56,036 to 62,234, step 20 | f/8; 56,079 to 62,173, step 23 |
| Proof | "not clean, kept" | "clean" | "not clean, kept" |

Against the run sheets:
- **Pass (the aperture fix):** f/8 kept and left in all three; no "As measured at" restatement; the words agree
  in every pass; f/5.6 in its band in all three, f/11 in its band in passes 1 and 2 (0.898 in pass 3 is just over
  0.88); `fine_error_frames` 0.007 to 0.015 (under 0.06); f/11 judged every time (155 to 222 tiles); compare
  stage 126 s (under 200), check 4 to 5 s (under 60). f/5.6 across the passes 0.747 to 0.807: 0.060 apart, more
  than the "within 0.05" keep-line and less than the 0.08 refutation, with the arms spaced 29, 36 and 41 units
  as the survey's width grew. No swing as in part 1 (0.876, 1.167, 0.882 with one pick of f/5.6 each in passes 2
  and 3).
- **Not confirmed in pass 3:** the control failed, so the verdict was "could not tell" rather than "clearly
  behind". The lane's sheet lists "the control failing" among its refutations; the review's corrected sheet does
  not. Its cause here is upstream (the survey's fall-back left the f/8 reference sparse), and the rule did what
  it says: it kept f/8.
- **Fail (the survey, Q7):** "a sharp depth in 114 to 128" fails on passes 2 and 3, each with a fall-back. In
  part 1 the same lens-memory geometry (41 at 29, busiest 56,612) found 36 cluster positions and read 117.7; here
  at 28.5 it found 7. The fall-back reads high, the lens memory remembers it, and the next pass plans its
  cluster from it (146.3, then 167.0): the readings climb from pass to pass. Not looked into (no analysis on the
  rig). The three surveys are kept for an offline replay.

### Stop on the real host (MEASURED)

| Test | Pressed | Host at the press | After |
| --- | --- | --- | --- |
| With frames arriving (`stopcal frames`, 17:55:19) | 17:56:44, at 3 of 103 RAWs | sequence 145, capturing, "Plane 4 of 103" | `stopped` at 17:56:47 (3 s); the count stopped at 4 (the RAW in flight); the run's folder deleted by the owner's Stop (`D:` back to its listing); no other sequence changed; the pass "Calibration stopped"; four-shot set again |
| Before the host names the survey (`stopcal unnamed`, 17:59:28) | 18:00:47, at the first snapshot in stage `survey` (polled every 0.3 s) | already named: sequence 147 listed in `capture_requests`, capturing, "Studio light on and warm", 0 RAWs | `stopped` at 18:00:51 (4 s), 0 RAWs; the request's row `ended: stopped`; its empty folder (4 files, 11,505 bytes) moved to `ap-stop\` |

The second test did not reach its case: the host named the survey before the desktop's snapshot showed the
stage, so the unnamed path (`stop_unnamed`) was not exercised on the rig. It was exercised only in the
review's unit tests. Nothing was left capturing after either test (`phase` `stopped`, not busy, no pending
frames).

### Restore and as left (18:03:30 to 18:04:05, MEASURED from the devices)

Desktop closed (pid 93728); the owner's plan sent again (Start, End, step and ladder differed); camera ISO 100,
1 s, f/8, four-shot, lens 59,523, read back equal before power-off; lamp and camera off through the host; plugs
0 W (18:03:40, again 18:04:02); `plan_diff` empty (marks unset, ROI equal); holds: one row `released` /
`failed` ("no desktop that runs this hold is connected"), no alert, nothing held; Heat 21, idle, 21 C (read);
the owner's five files equal; the owner's listing 1,218 files, no line differs; `D:\StrehlCaptures` listing equal,
59.6 GB free; Pi `holds.json` equal, MainPID 115392; no scratch file holds the key; the logger and dead-man (it
never fired) stopped, none of this lane's processes left. `lens_restored.from` now reads 44,562 (the lens's own
reading at the last power-on); `to` is 59,523 as found.

### Kept

| Folder (`C:\strehl-scratch\impl\rig\caps\day12\`) | What | Bytes |
| --- | --- | --- |
| `ap-pass1\stack-1797643419242-115392` | pass 1's survey (138 RAWs, the cluster found) | 4,450,889,472 |
| `ap-pass2\stack-1797644122160-115392` | pass 2's survey (123 RAWs, the cluster not read) | 3,897,817,200 |
| `ap-pass3\stack-1797644771725-115392` | pass 3's survey (113 RAWs, the cluster not read) | 3,584,871,879 |
| `ap-stop\stack-1797645646680-115392` | the second Stop's survey (0 RAWs) | 11,505 |

11,933,590,056 bytes in all. The arms and test runs were deleted by the product; their journals were copied as
they ran ([results/part3/runs/](rig-day12/results/part3/runs/)).

## Part 4: the survey after the cluster fix (18:55 to 19:44)

The root's message after part 3: the cluster finder cut a run at exactly twice the smallest gap, so the
lens-memory cluster (spacings like 28.5 on a whole-unit lens) fell apart; fixed on `impl/qf-survey` `452e5c033`
(the run grows by its own median gap; a fall-back width from a grid under 2.5 frames a width is never remembered).
Run sheet: [qf-survey.md](qf-survey.md) section 8 as merged. Driver as in part 3, plus
[rig-day12/d12p4.py](rig-day12/d12p4.py) (one pass's lines). Results in
[rig-day12/results/part4/](rig-day12/results/part4/).

### Verdict

**The cluster fix holds; two of the run sheet's number lines are missed (MEASURED).** All three surveys read
their width from the dense cluster: 61 positions counted for 55 planned, 42 for 41 and 38 for 41. No pass fell
back and none was held. The remembered width did not climb from the memory: pass 3 planned from 108.6 and read
118.9 because its busiest position moved from the antenna club to the body. All three passes kept f/8 and left
the camera there, and the readout, summary and Plan row agreed every time. Against the root's lines:
- Widths 111.0, 108.6, 118.9: passes 1 and 2 fall under the 114 floor, and pass 2 is 1.4 units under the 110
  refutation line.
- Against section 8: pass 1 sits in its 106 to 124 band; pass 2 is within 5 % of pass 1 (-2.2 %); pass 3 is
  +7.1 % over pass 1, past the sheet's 6 % "ratchet" line, but not by the memory.
- The f/8 control passed in the engine every time, but read 1.079 and 0.901 on passes 2 and 3, outside the
  sheet's 0.95 to 1.05.

### Build and set-up

- `git merge --no-ff impl/qf-survey` (`452e5c033`): `96057510f`. Release build 18:56:02 to 19:02:54, **exit 0**;
  "Compiling" for `strehl-cli` and `strehl-ui` (the crates the merge changed; the rest was cached from part 3).
  `Strehl.exe` SHA-256 `82135e53c509590c95ebbcb5db2e289d861c2666d02dcfae5f2bbb0ed9793fa5`. No quiet flag.
- As found 19:03:08: equal to part 3's as left (one difference: `lens_restored.from`, the lens's own power-on
  reading, 44,562). The only Strehl process from the installed folder was the receiver (109400). Dead-man pid
  101192 (deadline 21:00), logger 103052, test desktop 85384 (scratch settings, no holds file, empty scratch lens
  memory). Camera powered 19:03:34, connected 19:03:41 at ISO 100, 1 s, f/8, four-shot (this time as the owner's).
- Guard before each pass: no owner desktop, Heating `desktop_connected` false, `idle_s` 34,563 to 36,143. Each
  pass's stand request failed at the host as before. Thermostat (read before and after each pass): Heat 21; the
  furnace was running at 19:06:17 (just before pass 1) and idle at the six later reads.

### The three passes (MEASURED)

| Line | Pass 1 (19:06:17, from 62,000) | Pass 2 (19:21:20, from 56,655) | Pass 3 (19:32:35, from 56,570) |
| --- | --- | --- | --- |
| Plan | "sweep", curve 845.8, `w0` 118.2, cluster 55 at 26.3, 186 RAWs, 479 s, deadline 788 s | "lens memory", `w0` 111.0 (pass 1's), cluster 41 at 27.7, 130 RAWs, 334 s, deadline 570 s | "lens memory", `w0` 108.6 (pass 2's), cluster 41 at 27.1, 129 RAWs, 330 s, deadline 564 s |
| Journal | complete, 186 RAWs, 516.4 s | complete, 130 RAWs, 361.5 s | complete, 129 RAWs, 358.7 s |
| Reader's source | "dense cluster: **61** positions spaced 26 units" (55 planned), 12.8 widths | "dense cluster: **42** positions spaced 28 units" (41 planned), 10.7 widths | "dense cluster: **38** positions spaced 27 units" (41 planned), 9.6 widths |
| `fallback`, `held` | absent, absent | absent, absent | absent, absent |
| Sharp depth, step | **111.0** (p10 89.5, p90 144.8), step 15 | **108.6** (p10 72.4, p90 145.0), step 15 | **118.9** (p10 62.0, p90 144.9), step 16 |
| Busiest | 56,655 (the club) | 56,570 (the club) | **60,104 (the body)** |
| Lens memory after | 56,000: 111.0 | 56,000: 111.0, 108.6 | 56,000: 111.0, 108.6; 60,000: 118.9 |
| Arms (17 asked, 17 read each, ascending) | f/5.6 56,445 to 56,888; f/11 56,431 to 56,875 (spacing 27, 28) | 56,364 to 56,799; 56,351 to 56,785 | 59,878 to 60,353; 59,864 to 60,340 |
| Control (f/8 even against odd) | 0.992 ± 0.003, passed | **1.079 ± 0.088**, passed | **0.901 ± 0.082**, passed |
| f/5.6 `fine` | 0.788 ± 0.027, 158 tiles | 0.821 ± 0.033, 168 tiles | 0.872 ± 0.035, 151 tiles |
| f/11 `fine` | 0.881 ± 0.034, 152 tiles | 0.894 ± 0.031, 173 tiles | 0.853 ± 0.016, 132 tiles |
| Pick | f/8 (measured, `within_error` [800]); camera left at f/8 | the same | the same |
| Aperture row | "f/8: finest detail ×1.27 over f/5.6; finest detail ×1.14 over f/11" | "×1.22 over f/5.6; ×1.12 over f/11" | "×1.15 over f/5.6; ×1.17 over f/11" |
| Readout / summary / Plan | 111 / "about 111" / Step 15 | 109 / "about 109" / Step 15 | 119 / "about 119" / Step 16 |
| Compare stage, check | 131 s, 9.9 s | 133 s, 11.1 s | 126 s, 3.6 s |

Pass 1's survey planned 186 RAWs against day 12's 138 for the same seed band (the merge's planner): 516 s, inside
its 788 s deadline. In focus: 56,182 to 62,390 "and past an end", 56,098 to 62,174, 56,142 to 62,330. f/5.6 in
the sheet's 0.70 to 0.86 on passes 1 and 2 and 0.872 on pass 3; f/11 in 0.74 to 0.90 on all three.

### Restore and as left (19:43:33 to 19:44:05, MEASURED from the devices)

Desktop closed (pid 85384); the owner's plan sent again (Start, End, step and ladder differed); camera ISO 100,
1 s, f/8, four-shot, lens 59,523 read back before power-off; lamp and camera off through the host; plugs 0 W
(19:43:42, again 19:44:03); `plan_diff` empty; holds active [], alerts []; Heat 21, idle, 21 C (read); the
owner's five files equal; listing 1,218 files, no line differs; `D:\StrehlCaptures` listing equal, 59.6 GB free;
Pi `holds.json` equal, MainPID 115392; no scratch file holds the key; logger and dead-man (it never fired)
stopped; none of this lane's processes left.

### Kept

| Folder (`C:\strehl-scratch\impl\rig\caps\day12\`) | What | Bytes |
| --- | --- | --- |
| `p4-pass1\stack-1797649662650-115392` | pass 1's survey, 186 RAWs | 5,899,690,222 |
| `p4-pass2\stack-1797650557995-115392` | pass 2's survey, 130 RAWs | 4,109,866,274 |
| `p4-pass3\stack-1797651230928-115392` | pass 3's survey, 129 RAWs | 4,091,519,377 |

14,101,075,873 bytes in all; the arms' journals copied in [results/part4/runs/](rig-day12/results/part4/runs/).
