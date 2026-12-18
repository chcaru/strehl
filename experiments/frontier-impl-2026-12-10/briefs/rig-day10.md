# Brief: rig day 10 (2026-12-17): the close-up calibration on the real lens, and step 7 (the cap)

Ledger row `frontier-impl-rig-day10-2026-12-17`. Worktree `C:\strehl-scratch\impl\wt\rig-day10` (`impl/rig-day10`,
from main 96b1d3c26). Record `experiments/frontier-impl-2026-12-10/rig-day10.md`, results `rig-night/results/day10/`.
Scratch `C:\strehl-scratch\impl\rig-day10\s`; captures `C:\strehl-scratch\impl\rig\caps\day10\` only.

The owner's word (about 09:20, through the root), verbatim: "you can feel free to use the rig whenever if it doesn't
require pristine conditions that require me to be in bed or out of the house and with the heater off. i will be gone
today from noon to 7pm again, for work. so you can do sentitive work then as an alterantive for the late night rig
run." The weevil and camera as night 9 left them (close-up; lens at 59523).

Bases: the review's run sheet and second pass (`closeup-cal-review.md` on `impl/review-closeup-cal`), the lane's
section 10 and rig sheet (`closeup-cal.md`), [session-hold.md](../session-hold.md) step 7,
[rig-handover.md](../rig-handover.md) section 2, and nights 8 and 9 ([rig-day8.md](../rig-day8.md),
[rig-night9.md](../rig-night9.md)). Nothing touches the rig before the root's go.

## 0. Guards carried from day 8 and night 9

- Test desktop only through `launch.py NAME --scratch-local DIR --exe <scratch copy>` (scratchguard refuses the
  installed binary and any path outside `C:\strehl-scratch`); candidate 18's package copied to scratch and its
  hashes checked against the root's before the first launch.
- **The owner's window may be open.** Before every launch and every Start: the host's `holds.entries` and the
  desktop processes are read. If a desktop other than the test desktop is connected to the host (two desktops that
  can run the `on: desktop` Heating hold), nothing is started and the root is told.
- No chained Starts; every Start by hand after the previous driver's pid is gone. Each Start names its own subject.
- The camera is warm before a hold (powered more than 14 min) and managed power is off in the cycles, so no
  warm-up runs inside a hold. After a host-side camera fault: power cut through the host, the plug read, then on.
- `shutdown` of the test desktop: its exit code and printed text are both kept (night 9 lost the text); a refusal
  is retried once after 10 s and recorded.
- Every calibration pass takes the Heating hold as a stand (`when: always`; nights 8 and 9). It is released by hand
  at the pass's end or stop, and Heat 21 read back.

## 1. Part 0 (at the go; about 15 min)

The safety order of rig-handover.md section 2: state as found (host, plan, `lens_travel`, holds, alerts,
`desktop_connected`, processes, C:/D: free); backups and SHA-256 of the owner's five files and the full listing; the
Pi's `holds.json` copied aside; **dead-man `deadman2.py watch 360 18:15`** before any plug, able to cut the camera's
plug; thermostat and transition loggers; a D: watchdog (stop the capture under 8 GB; never start under 12 GB). Camera
powered through the host, exposure as found recorded, lamp lit. `lens_travel` recorded (A1).

## 2. Block A: the close-up calibration (candidate 18's test desktop)

| Step | Do | Pass line | Failing input |
| --- | --- | --- | --- |
| A1 | Read `lens_travel` from the host (and whether both ends are on record) | recorded | (reading only) |
| A2 | Desktop started with `STREHL_SWEEP_EXTEND=off`; lens to 62,000; `calibrate`; stopped when it fails or leaves the sweep | **fails with night 9's words at 60,487** ("still in focus at the sweep's far end, 60,487") | the pass leaves the sweep: the control is void (the variable did not reach the desktop) |
| A3 | Desktop started without the variable; three passes stopped at stage `light`: lens at 62,000; lens at 60,400; `search_whole_travel` | no failure; `sweep.positions` at most 129; `sweep.window` inside 1,509 to 63,487; range below about 56,400 and above about 60,157; `lens_cut` absent (or, if present, its side, `at`, `met` and the readout's words); each range's ends recorded | a failure, more than 129 positions, a window or request outside the travel |
| A4 | Lens to the range's high end, then its low end; an offscreen live-view screenshot at each (no exposure) | say what is sharp there: the weevil's body, or a stray (glint, fibre, the pin) | (an observation) |
| A5 | One full pass from 62,000 through survey and compare; then Accept (`accept_calibration`) | "Calibrated"; In focus within two sharp widths of A3's range; Accept sets Start and End, and the host accepts them (marks set, no travel refusal) | any stage `failed`; a refused mark or Start |
| A6a | On Accept's plan: the plan view's strip (planes, RAWs, minutes, GB) on, and with a desktop started with `STREHL_PLAN_BYTES=off`; `capture.stored_raws` (which run it names) | the strip counts 8 RAWs a plane on ladder planes (four-shot, two-rung ladder every second plane) with the switch on; off counts base RAWs only | on counts base RAWs only |
| A6b | Block B's 8-plane stacks: each stack's strip GB before its Start against what it stores (`transfer-receipts.jsonl`, per-RAW stored sizes) | the second stack within 3 %; the first within 10 % only if `stored_raws` priced it from a stack at the same base exposure, and never low where its rungs came from no stored exposure | outside those limits |

No shutter is spent by a sweep: the host's journal and `d3log.txt` are read for capture requests during each sweep
(only focus moves and one `pixel_shift` are expected, as the review's stand-in showed). The calibration's survey,
test pair and aperture compare do take RAWs (as always; the product removes them).

**Heating:** each pass holds the heating off from its start to its release: about 2 to 3 min for A2 and each A3
start, about 8 to 10 min for A5; about 25 min in all.

## 3. Block B: step 7, the 90-minute cap (after noon only; candidate 18's or 17's desktop, recorded)

One kept hold run into its cap with short stacks that also serve A6b. Stacks: 8 planes inside A5's range at the
product's step, 2.5 s with the tile's ladder (every 2 at 1/8 s, reactive 1/80 s), f/8, ISO 100, four-shot, error
correction 2, managed power off (the camera stays on and warm: no warm-up inside the hold). T0 = the first hold-on.

| Time | Do | Must show |
| --- | --- | --- |
| T0 | S1 Start (fresh hold, indoor at least 20 C) | `hold_applied` without `adopted`; `holds_settled` 900 s later; `hold_kept` at its end |
| T0 + 31, + 47, + 63 | S2, S3, S4 each Started about 13 min into the kept time (row read `held` and kept first) | each adopted with `settle_left_s: 0`, kept again; `held_at` and `until` stay S1's |
| about T0 + 78 | The plan view read: the cap line before the Start ("Heating will be released after plane N of M: it has been held X of its 90 minutes"); then S5 Started: about 55 planes (about 18 s a plane, as the tile), planned to run about 4 to 6 min past T0 + 90 | the cap line as quoted, N about where T0 + 90 falls |
| T0 + 90 | (nothing) | **row `released`, `ended: cap`**, within seconds of `until_unix_ms`; journal **`hold_marked` with `reason: cap` from the plane then being taken**, and `holds` with `held: false`; thermostat Heat 21 (read from the appliance); the desktop's and host's words for it; S5 runs on to its end, no alert |
| after S5 | S6 Start | `hold_applied` without `adopted` (its `hold` ran: Heat 15); **`holds_settled` 900 s after it**: a full settle; `hold_kept`; then Release now; Heat 21 read |

**False results avoided:** the kept time never lapses before the cap (each next Start well inside it, the row read
`held` and kept before each Start); no warm-up inside the hold (camera kept on); the stack at the cap is capturing,
not settling or warming (S5 starts at least 10 min before the cap and is planned to run past it); the night 9
first-`shutdown` refusal does not touch this block (no close in it). The heating floor: under 19.5 C indoor before a
fresh hold, the furnace runs on its own call to 20 C first; in the long hold, indoor read every 15 min, and under
18.5 C the capture is ended and the hold released (step 7 then recorded as not shown).

**Heating off in block B:** 90 min (the capped hold) plus about 18 min (S6), about 108 min. Disk: about 2 GB a short
stack, about 14 GB for S5; about 26 GB on C:, each run moved off D: as it ends.

## 4. Clock (if the root says block A runs after noon; times move with the go)

| Time | |
| --- | --- |
| 12:00 to 12:15 | Part 0 (the owner left at noon) |
| 12:15 to 13:25 | Block A (camera warm from 12:10) |
| 13:30 | Block B, T0 (indoor at least 20 C) |
| 15:00 | the cap |
| 15:05 to 15:25 | S5's end, S6 with its full settle, Release now |
| 15:30 to 16:00 | restore and read-back (limit 18:00) |
| after | the record; the short stacks deleted once their journals, receipts and per-RAW sizes are saved |

If block A may run before noon (the root's ruling), its sweeps and A5 run as soon as candidate 18 is there, each
pass's stand released at once, and block B starts at 12:15.

**Cut order if late:** A3's third start (the search), then A4's low-end shot, then A6a's off reading; never block B's
cap or S6, never the restore.

## 5. Restore and read-back (by 18:00)

No hold row, alerts []; the owner's plan re-sent and read back (23850 / 25206, step 8, ladder every 2 at 1/20 s with
reactive 1/200 s, subject 22642, error correction 2, managed power on); exposure as found set and read back; **lens
returned to 59523**; test desktop closed (exit code and text kept); disconnect; lamp and camera off through the
host, both plugs cut and read 0 W; **Heat 21** read from the thermostat; `%LOCALAPPDATA%\Strehl\holds` empty; the
Pi's `holds.json` byte-equal; the owner's files byte-equal apart from the hold program's log and the receiver's run
lists; D: as found; loggers and watchdog stopped by pid; the dead-man stopped by pid after the read-back. The camera
stays physically at the close-up. The two night 9 picture stacks are not touched.

## 6. Load on the PC

Nothing today is timed against the PC: block A reads words and ranges, block B reads holds. Heavy load could slow
the test desktop's sweep reading or the follower, which only lengthens steps. Not sensitive.
