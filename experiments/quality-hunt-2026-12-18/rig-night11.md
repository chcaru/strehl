# Lane rig-night11 (2026-12-18, from 01:34): candidate 19 on the rig, and captures for the quality hunt

Brief: the root's message of about 01:30 (blocks A to G, limits) and the round's
[README.md](README.md). The owner's words at 01:25, through the root: "you can use the rig tonight as usual".
Procedure: `experiments/frontier-impl-2026-12-10/rig-handover.md`. Worktree
`C:\strehl-scratch\impl\wt\rig-night11` (`impl/rig-night11`, from main a9f1e46c7). Scratch
`C:\strehl-scratch\impl\rig-night11\`; captures `C:\strehl-scratch\impl\rig\caps\night11\<block>\`; small
results in [rig-night11/](rig-night11/). Scripts in `experiments/frontier-impl-2026-12-10/rig-night/` on this
branch (new: `d11deadman.py`, `d11sets.py`, `d11chain.py`, `d11watch.py`).

## Programme (written 01:35; times move with the night)

| Time | Block | What | Heating |
| --- | --- | --- | --- |
| 01:35 to 01:45 | 0 | Safety order; dead-man `d11deadman.py` (deadman2's end state plus the camera's exposure, aperture and shots as found and the lens to 59,523), deadline 06:50; loggers; camera on; live view at 59,523 to check the stage | none |
| 01:36 to 01:45 | A1, A2, A4 | A pass at once after launch; close, reopen within 15 s, pass; the request log's place | stands under about 2 min |
| 02:30 to 02:50 | A5, A3 | Full pass at the close-up, Accept; the cap line on Accept's long plan, read with the stand held | about 15 min |
| 02:50 to 04:15 | B | The product close-up stack under one hold: settle 15 min, the slab sized so settle plus capture ends about 80 min after hold-on | about 85 min |
| 04:15 to 04:40 | D | Darks, lamp off, while the house heats (at least 20 min) | none |
| 04:40 to 05:30 | C, C2, E, F | A stand (15 min settle), then survey runs at one plane: repeats, settle check, ISO set, flicker set; requests fitted | about 45 min |
| 05:30 to 05:45 | G | qh-capture R5 (furnace running, after the release) | none |
| 06:00 to 06:30 | | Restore and read-back (limit 06:45) | |

Heating off in all: about 150 min of the 170 allowed. Indoor under 19.0 C: release and no more hold work.

## Part 0: as found and safety (01:34 to 01:36)

All MEASURED, read from the devices.
- **01:34:** `idle.ps1` `idle_s=466 wow=0`. Among Strehl processes only the owner's receiver (pid 109400); the
  owner's desktop closed; **no desktop connected to the host**. No quiet flag. C: 434 GB free, D: 56 GB.
- **Host** ed5946aafd4a (MainPID 115392): disconnected; holds active [], alerts []; `lens_travel` near 1509, far
  63487; the owner's plan as day 10 left it (Start 23850, End 25206, `start_set`/`end_set` false, step 8, the
  ladder every 2 at 1/20 s with reactive 1/200 s, subject 22642, error correction 2, managed power on).
- Camera plug off, lamp plug off, 0 W. **Thermostat Heat 21, furnace idle, indoor 21 C.**
- The owner's five files hashed as on day 10 (`71d24ac3…`, `6bd1cfe9…`, `77ad0fba…`, `e5fb8436…`, `c67b6a05…`),
  backed up; listing 1 249 files (`owner-before.tsv`); D: 156 entries; `%LOCALAPPDATA%\Strehl\holds` 0 files;
  **`%LOCALAPPDATA%\Strehl\logs` absent**. The Pi's `holds.json` `886447b0…` copied to
  `/root/holds.json.owner-before-night11`.
- **Candidate 19** copied from `C:\strehl-scratch\impl\integration\c19\package` to
  `C:\strehl-scratch\impl\rig-night11\c19\`: `Strehl.exe` `795f8f95bcfbf4173b4b3539c5784f2968c534d2ac9423b4b51a21587d8699f8`,
  equal to the package's and to the installed copy's (build `desktop-ba170de2daa14c26`); `strehl-cli.exe`
  `461a76b2…`.
- **Dead-man** `d11deadman.py watch 360 06:50`, pid 48292, armed 01:35:57, before any plug. Loggers: thermostat
  (pid 65436), transitions (pid 105308).
- **Camera** powered through the host 01:36:17, connected 01:36:26: **as found ISO 100, 1 s (655370), f/8,
  four-shot**; "lens returned to 59523 (it woke at 55306)". Lamp lit 01:36:26.
- **The stage** (an offscreen live-view shot at 59,523, [liveview-59523.png](rig-night11/liveview-59523.png)):
  the weevil as on day 10, framed the same (antenna and club above, the scaled body below; peaking on the antenna
  shaft and body). Unchanged.

## Part 1: block A, candidate 19 (01:36 onwards)

| Step | Result | Evidence |
| --- | --- | --- |
| **A1**: a pass at once after launch | **the first move reached the host; the pass did not hold** | Desktop started 01:36:48.2 (lens at 62,000 before it started); `calibrate` 0.72 s after. The desktop's request log (`desk\S.json.log`): 01:36:48.648 "this desktop runs its holds as desktop c5d523c4"; 01:36:48.793 "sent hold_stand"; 01:36:48.823 "queued focus {"target":21400} … behind 1 waiting and one sent"; 01:36:48.943 "accepted hold_stand"; **01:36:48.946 "hold request 42 from the host: hold Heating (to desktop 59b432b5)"**. The host moved at once (`d3log`: 01:36:56 "Moving to 22465", the marks' middle first), the sweep finished (65 positions, window 51,487 to 63,487, range 55,593 to 62,047), stopped at stage `light` (01:38:46). **59b432b5 was this lane's offscreen screenshot instance**, which had registered at 01:36:36.259 ("this desktop runs its holds as desktop 59b432b5" in its log) and exited about 10 s before. The host's row: `failed`, "the desktop did not answer in time", `ended: desktop_lost`, with the lost-desktop alert. **The heating never changed** (Heat 21 throughout). Cause (ARGUED from these lines): the host addressed the hold to the last desktop it had seen, one that had just exited. Dismissed at 01:39:5x after Heat 21 was read. |
| **A2**: clean close, reopen within 15 s, pass | **pass** | Closed (`shutdown`, accepted) 01:39:58.1 to 01:39:58.6; a new desktop started 01:39:58.9 ("this desktop runs its holds as desktop 78362483" at 01:39:59.375); `calibrate` 0.93 s after; "hold request 43 from the host: hold Heating (to desktop 78362483)" at 01:39:59.723: **to the new desktop**. Row `held` at +8.5 s (`held_at` 01:39:59.7); the program's `hold` at 01:40:06.6 (Heat 15). No alert. The sweep ran (65 positions, range 56,313 to 62,090), stopped at the test stage 01:42:03; released by hand, the program's `release` at 01:42:14 (Heat 21). **Heating off 2 min 8 s**, a few seconds over the 2 minutes allowed before 02:30. |
| **A4**: where the request log goes | **pass** | `capture-requests.log` under the test desktop's scratch `LOCALAPPDATA` (`rig-night11\local\Strehl\logs\`, 28 kB at 01:42) and under the screenshot instance's (`shotlocal\Strehl\logs\`); **`%LOCALAPPDATA%\Strehl\logs` does not exist** (checked 01:36, 01:43; again at the restore). |

**A1's cause (VERIFIED from code, `crates/strehl-capture/src/hold.rs` `Holds::desktop_for`):** the host asks
"of those connected that define it, the one connected longest", connected meaning it called within
`desktop_fresh` (15 s). The screenshot instance (first call 01:36:36) was still fresh at 01:36:48.9 and older than
the test desktop (first call 01:36:48.6), so it was chosen. A2's clean close left no such instance. This is a
trap of the test set-up (two instances within 15 s), not a candidate 19 defect; a release goes to the desktop that
holds (`to`), so a screenshot taken while an older test desktop runs is safe. Rule for the night: no new desktop
asks for a hold within 15 s of another instance's last call.

## Part 2: darks before the night's holds (01:44 to 01:58)

- **First try, not dark (01:44 to 01:51):** the lamp's plug was cut and read 0 W (01:44:24), but **managed power
  lit the lamp for every survey run** ("Studio light on · warming for 10 s"; `d3log` PLUGS light on at 01:45:03).
  Six runs at 59,523 (8 s, 1 s, 1/100 s, 2.5 s, 4 s, 5 s) are lit repeats, kept in
  `caps\night11\D-early-LIT-not-dark\` and marked so in the index. `d11sets.py` now switches managed power off for a
  dark set (and back after), and reads the lamp's plug before and after every run.
- **Darks, early (01:52 to 01:58), MEASURED:** managed power off, lamp plug 0 W before and after each run. ISO 100,
  four-shot, at 59,523: 4 groups at 8 s, 4 at 1 s, 4 at 1/100 s, 2 at 2.5 s, 2 at 4 s, 2 at 5 s
  (`caps\night11\D-early\`). Managed power back on at the end.
- **How dark the room is:** `strehl-cli lamp-check` (candidate 19) over the 8 s set: frame levels 0.25 to 0.48 DN
  above black, against 858 to 916 DN for the lit 8 s frames at the same plane. About 1/2 600 of the lit level
  (MEASURED; results in `rig-night11/lamp-check-*.json`).

## Part 3: A5, the full pass at the close-up (02:30 to 02:51): failed twice, no Accept

- **The stand:** `calibrate` 02:30:14 from 62,000; "hold request 45 from the host: hold Heating (to desktop
  78362483)" at 02:30:14.656; row `held` from 02:30:14.6, cap (`until`) **04:00:14**, settle until 02:45:14; the
  program's `hold` (Heat 15) at **02:30:20**: the heating's off time for this hold. A watchdog `d11watch.py`
  (night 9's `d9watch.py` with the limits tonight's: D: under 12 GB, indoor under 19.0 C) ran from 02:30.
- **First try (02:30:14 to 02:32:02), this lane's error:** "Nothing in focus anywhere on the lens's travel (53
  positions from 1,637 to 63,487)". The dark set had left the lamp's plug cut (0 W at 02:33:57; the host's light
  commands cannot pass a cut plug). Plug on, lamp lit, 180.6 W read at 02:34:11. `d11sets.py` now puts the plug back
  after a dark set and checks a lit set's lamp at over 100 W.
- **Second try (02:34:17 to 02:49:11), under the same stand: failed, "The survey: The survey did not finish in
  time".** Sweep 33 positions (sweep range not kept in the failure readout); search; test pair at the busiest
  position (02:36:40); survey from 02:36:57, "300 single RAWs". The desktop's `gives_up_seconds` read 399 s at the
  survey's start. The host finished the survey at 02:50:49 (`finished`, "complete", 300 RAWs) and set four-shot again
  (02:50:50, "4 RAWs per focal plane"). From its journal (MEASURED): 92 frames at 1.3 s (851978), 92 at 1/25 s
  (65561), one at 5 s, the rest at the camera's exposure without a change; **816 s from the first capture to the last,
  median 2.96 s a frame**. `crates/strehl-ui/src/capture-tools.rs`: `SURVEY_TIMEOUT` = 360 s (plus the light's
  warm-up, `survey_deadline`). Day 10's pass (candidate 18) surveyed 225 RAWs and finished; why tonight's survey
  had 300 frames, and whether day 10's met the same limit, is UNVERIFIED (not looked into tonight). The survey's
  RAWs are kept: `caps\night11\calibration\A5-survey-stack-1797590217326-115392` (304 files, 9.35 GB), with
  `events.jsonl`.
- **The sweep's detail by position** (the failed readout's `kept_by_position`, MEASURED, 187.5-unit spacing):
  highest at 60,112 (16), 60,674.5 (17), 61,049.5 (14) and 56,549.5 (16); 0 below 53,924.
- **No Accept was possible.** Block B therefore used day 10's Accept on the same subject and framing (step 17, 8 s,
  ladder every 2 at 1.3 s with a reactive 1/8 s, f/8, ISO 100, four-shot), the root told at 02:53.

## Part 4: block B, the product close-up stack (from 02:52)

- **Plan** (`d8arm.py plan B`, 02:52:28): **60,000 to 61,071 at step 17, 64 planes**, ISO 100, 8 s (5242890), f/8,
  four-shot, highlight groups every 2 at 1.3 s (851978) with a reactive 1/8 s (65544), error correction 2, managed
  power off (the camera on since 01:36). The slab covers the sweep's densest detail (60,112 to 61,049). The plan
  view: "64 planes · 512 RAWs · 46 min · 22.5 GB", ends 03:38, **caps [] (no release inside the stack)**, "Heating
  held until 04:00 (68 min left); the next capture keeps it". A first cut of 71 planes (51 min estimate, ends 03:43)
  was trimmed because day 10 measured 52.7 s a plane at the close-up (64 x 52.7 s = 56 min, about 03:49).
- **Start** 02:52:38 (`start_capture`, subject "weevil B"): "Holding Heating · settling 0 s before the first
  exposure": the stand adopted (same `held_at`, cap 04:00:14). **First plane 02:52:48, 22.5 min after the heating
  went off** (02:30:20).
- **Clean, MEASURED:** "Complete · 64 planes / 256 RAWs on PC; metadata saved" at 03:37:30 (44.7 min, 41.9 s a
  plane); the hold held throughout (one row, `held`, no alert; the watchdog quiet; indoor 20.5 to 21 C); the hold kept
  at the end (`hold_kept`, kept until 03:52:30). The folder holds **512 RAWs** (`frame-*.ARW.straw`), 19 GB: 64 groups
  at 8 s, 32 at 1.3 s, 32 at 1/8 s (the reactive group shot at every ladder plane), from `events.jsonl` (128
  `capture_intent`). The host's "256 RAWs" counts something else (UNVERIFIED which). 2 `check_awaited`, one
  `error_correction` event, no retake.
- **A3, the cap line, read from the running test desktop with the hold kept** (`strehl-control.py plan-view`,
  03:38, B's plan still loaded): caps "Heating will be released at 04:00, about plane 32 of 64: it has been held 67
  of its 90 minutes; release it now and Start holds it afresh after its settle, or split the stack". Words, clock
  time and plane all present (PASS). The screenshot taken at the same moment
  ([A3-cap-line.png](rig-night11/A3-cap-line.png), an offscreen instance) does not show the line: the panel's visible
  part ends above it. The screenshot also shows the rail's START and END labels drawn over each other at 61,000
  (a cosmetic fault, recorded only).
- **Released by hand** (`hold release-now`) at 03:38:26; the program's `release` at 03:38:29 (Heat 21, furnace on).
  **Heating off for this hold: 02:30:20 to 03:38:29, 68 min**; with A2's 2 min 8 s, 70 min so far tonight.
- Moved off D: to `caps\night11\product\stack-1797591159745-115392` (03:46; 516 files, 19 712 981 605 bytes after
  the move).

## Part 5: block D, the darks after B (03:39 to 03:48), the heating on

`d11sets.py D 60544 off ...`: managed power off, the lamp switched off and its plug cut, **the plug read 0 W before
and after every run**; ISO and shutter read back after every run, all as asked. Camera on since 01:36 (warm). Four-shot
survey runs at 60,544 (`caps\night11\D\`), MEASURED:

| ISO | Shutter | Groups | Frames | Time |
| --- | --- | --- | --- | --- |
| 100 | 8 s (base) | 8 | 32 | 03:39:08 to 03:43:58 |
| 100 | 2.5 s | 4 | 16 | 03:44:02 to 03:45:04 |
| 100 | 1.3 s (the ladder's rung) | 4 | 16 | 03:45:08 to 03:45:49 |
| 100 | 1/8 s | 4 | 16 | 03:45:53 to 03:46:19 |
| 320 | 2.5 s | 4 | 16 | 03:46:22 to 03:47:25 |
| 100 | 1 s (qh-raw R2) | 4 | 16 | 03:47:29 to 03:48:06 |
| 100 | 1/100 s (qh-raw R2) | 4 | 16 | 03:48:10 to 03:48:34 |

Managed power back on 03:48:36; the lamp's plug on, 170.9 W. Together with the early set (part 2) the darks give
qh-raw R2's early and late pairs and qh-capture R3's 2.5 s, 4 s and 5 s.

## Part 6: the second hold, blocks C, C2, E, F (from 03:58)

- **The repeat plane: 60,680** (a plane of B; the sweep's densest detail at 60,674.5). Live view at 1 s
  ([liveview-60680.png](rig-night11/liveview-60680.png)): the body's scales in focus at the lower left, the antenna
  and its club defocused in front; no clear hair or seta stands in front of a deeper surface (qh-compute R1, in
  part).
- **The stand:** `hold_stand` at 03:58:42.8 from the test desktop; "hold request 52 … to desktop 78362483"; `held`
  from 03:58:43, cap **05:28:43**; the program's `hold` (Heat 15) at **03:58:48**. Survey runs left it standing
  (rows `held`, `standing` true throughout).
- **C** from 04:13:58, 15 min 10 s after the heating went off: 16 groups at 8 s (04:13:58 to 04:23:36), then qh-raw
  R1's 8 groups at 1 s (04:23:41 to 04:24:52); ISO 100 read back; indoor 20.5 C. Each survey run begins with the
  host's approach and first-plane settle, so its first groups also serve qh-capture R2 (ring-down).
- **C2** (04:25:26 to 04:30:34): 6 single-group runs at 8 s, each after a move to 60,697 and back to 60,680 (+17,
  one product step), through `d11sets.py --move-away 17`; no new code in the capture loop.
- **E** (04:30:41 to 04:43:37), interleaved over 4 rounds (A B C D E A B C D E …): ISO 100 2.5 s, ISO 320 2.5 s,
  ISO 400 2 s, ISO 800 1 s (8 groups each, 2 a round) and ISO 100 2 s (4 groups, 1 a round, qh-capture R4's "same
  time as B"). **ISO and shutter read back after every run, all as set**; ISO 100 set again at the end.
- **F** (04:43:44 to 04:48:07), flicker: ISO 100, 4 groups each at 1/8, 1/25, 1/30, 1/50, 1/60, 1/100, 1/125 and
  1/250 s (the camera has 1/125, not 1/120).
- **E-R4** (04:48:57 to 04:56:34), qh-capture R4 in full: A B C interleaved over 4 rounds, one group a run: ISO 100
  8 s, ISO 400 2 s, ISO 100 2 s.
- Indoor 20 to 21 C throughout (the watchdog's limit 19.0 never reached); no alert.
- **Released by hand** 04:57:07; the program's `release` 04:57:10 (Heat 21, the furnace started at once). **Heating
  off for this hold: 03:58:48 to 04:57:10, 58 min.**
- **G, qh-capture R5** (04:57:38 to 05:03:02), after the release: 6 single-group runs at 60,680, 8 s, ISO 100, the
  thermostat read before and after each: **furnace running (state 1) at every read**, Heat 21, indoor 21 C.

**Heating off tonight: 2 min 8 s (A2) + 68 min 9 s (hold 1) + 58 min 22 s (hold 2) = 128.7 min**, of the 170
allowed; 20 min 19 s of heat between the two long holds (03:38:29 to 03:58:48).

## Part 7: the requests file (`C:\strehl-scratch\impl\qh\rig-requests.md`, read 01:43, 02:20, 03:49)

| Request | Done | Where |
| --- | --- | --- |
| qh-raw R1 (repeats at the base shutter and at 1 s) | **run**: 16 groups at 8 s and 8 at 1 s, held | `C\` |
| qh-raw R2 (darks at 8 s, 1 s, 1/100 s, early and late) | **run**, both pairs; lens not capped (no hands) | `D-early\`, `D\` |
| qh-compute R1 (aim the repeat plane at in-focus texture with a hair in front) | **in part**: 60,680 has in-focus scales; no hair found in front | `C\` and the live view |
| qh-capture R1 (pixel-shift interval) | not shot: **withdrawn** by its lane (01:47) | |
| qh-capture R2 (ring-down after a Start's approach) | **no extra frames**: every survey run starts with an approach; B's first plane is in B | `C\`, `E\`, `F\`, `product\` |
| qh-capture R3 (darks at 2.5, 4, 5 s) | **run**, 2 groups each (8 frames), early; 2.5 s also late | `D-early\`, `D\` |
| qh-capture R4 (ISO set interleaved) | **run** in full (E-R4) besides E's own interleave | `E-R4\`, `E\` |
| qh-capture R5 (repeats with the furnace running) | **run**, 6 groups | `G-R5-furnace\` |

## Part 8: restore (05:03 to 05:06), read back

All MEASURED from the devices.
- Holds: none held (`released`, `by_hand`), alerts []; `%LOCALAPPDATA%\Strehl\holds` 0 files; **the Pi's
  `holds.json` byte-equal** (`filecmp` True, `886447b0…`).
- **The owner's plan** (`day2.settings`, 05:03): Start 23850, End 25206, step 8, 500/128/120, the ladder (equal),
  subject 22642, error correction 2, **managed power on** (as found; the dark sets had switched it off and back).
  After the disconnect `start_set`/`end_set` read false, as found.
- **Camera as found:** ISO 100, 1 s (655370), f/8, four-shot, set and read back; **lens 59523** read back.
- Test desktop closed (`shutdown` accepted at the first call); its process gone. Lamp and camera off through the host;
  **camera plug off 0 W, lamp plug off 0 W** (05:03:42).
- **Thermostat Heat 21** (05:03:43; the furnace on its own call, indoor 21 C).
- **The owner's five files equal** to the backups; the full listing (1 249 files) equal except
  `hold-programs\heating-hold.log` and the receiver's `receiver.runs.json` and `receiver.stored-sizes.json` (as on
  day 10). **`%LOCALAPPDATA%\Strehl\logs` does not exist.**
- **D: equal to as found** (156 entries, 56 GB free); every run of tonight moved to
  `C:\strehl-scratch\impl\rig\caps\night11\` (51 GB).
- Processes: the watchdog ended by its STOP file; the dead-man (pid 48292) and the two loggers (65436, 105308),
  all started by this lane, stopped by id. Strehl processes left: the owner's receiver (pid 109400) only.

## Kept here

[captures.json](rig-night11/captures.json) and [captures-README.md](rig-night11/captures-README.md) (copies of the
two files at `caps\night11\`), the transitions log [d3log.txt](rig-night11/d3log.txt), the test desktop's request log
[desktop-requests.log](rig-night11/desktop-requests.log), the thermostat log
[thermostat.jsonl](rig-night11/thermostat.jsonl), the plan view at A3, the live views and the level checks.
