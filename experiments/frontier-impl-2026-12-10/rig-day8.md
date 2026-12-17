# Lane rig, day 8 (2026-12-16, from 13:17): f/7.1 against f/8, and the kept hold's rig acceptance

Brief: the root's message of 13:17 (rig day 8). Plan item C4 (is f/7.1 better than f/8 as a finished picture today?)
as three arms on one band, G1 f/8, G2 f/7.1, G3 f/8 (the null); then the rig acceptance of the kept heating hold,
[session-hold.md](session-hold.md) section 6, steps 1 to 17. Procedure: [rig-handover.md](rig-handover.md).

The owner's word of today, through the root, verbatim: "I'm at work. you can use the rig as much as you need right
now. I won't be home until 7:00pm tonight". The weevil staged full body, as on night 7; polarisers as the owner left
them. Nobody in the room.

Worktree `C:\strehl-scratch\impl\wt\rig-day2` (`impl/rig-day2`). Scripts in [rig-night/](rig-night/), new today:
`d8arm.py` (an arm's plan, its Start through the test desktop and its journal), `d8chain.py` and `d8g3.py` (the next
arm after the previous one), `d8acc.py` (an acceptance cycle), `d8notice.py` (a sleep, wake or session-end notice to
the test desktop's own notice window), `d8step4.py` (steps 4 and 11), `d8then.py` (run a script after a process
ends), `d8render.py` (`n7render.py` with the scratch moved), `d8look.py` and `d8lines.py` (journal and render lines),
`d8end.py` (the session's end), `d8check.py` (the owner's files after against before). Scratch `C:\strehl-scratch\impl\rig-day8\s`, captures `C:\strehl-scratch\impl\rig\caps\day8\`.
Small results in [rig-night/results/day8/](rig-night/results/day8/).

## Part 0: as found (13:17 to 13:21) and safety

All MEASURED, read from the devices themselves unless said otherwise.
- **13:17:** `idle.ps1` gave `idle_s=10,239 wow=0 cpu_load=3` (13:19: `idle_s=10,397`, `cpu_load=1`).
- **Host** ed5946aafd4a (MainPID 91147), bridge fa00af42953c, as installed at 05:10. Disconnected, holds active [],
  alerts []. Its plan was **blank** as the install had left it: Start 0, End 0, step 1, no ladder, no subject outline;
  error correction on (2), managed power on. Its warm-up rule: mode `rate`, under 0.2 px/min by the law
  10.4 exp(-t / 6.7 min) px, at most 20 min.
- **Camera plug off, lamp plug off, 0 W** (13:19:33). **Thermostat Heat 21, furnace running, indoor 21 C**
  (13:18:54).
- **PC:** only the owner's receiver (pid 32716, listening on 8789). No python, cargo or Wow. No quiet flag, no GPU
  lock. `%LOCALAPPDATA%\Strehl\holds` empty. C: 168 GB free, D: 56 GB free, 35.8 GB of memory free.
- **Hashes** (backed up to `C:\strehl-scratch\impl\rig-day8\backup-owner\` at 13:20; the listing of the owner's
  `Strehl` folder, cache and store included, and the receiver's folder, 1 356 files with SHA-256, in
  `C:\strehl-scratch\impl\rig-day8\owner-before.tsv`; the D: listing, 156 entries, in `d-before.txt`):

  | File | SHA-256 |
  | --- | --- |
  | `capture.json` | `71d24ac36f880444…` |
  | `capture-lens-memory.json` | `6bd1cfe95685d383…` |
  | `holds.json` | `77ad0fba61a94369…` |
  | `optical-cutoffs.json` | `e5fb843603eee9d1…` |
  | `optical-restore-choices.json` | `c67b6a05ea3015dd…` |

  All five equal night 7's. The Pi's `holds.json` (`886447b0698d0119…`) is copied to
  `/root/holds.json.owner-before-day8`.
- **The restore target.** `day2.py` takes the owner's settings from the session's `found.json`. Today's as-found plan
  was the blank one, so it was kept as `found-today.json`, and night 7's `found.json` (the owner's values: Start 23850,
  End 25206, step 8, the ladder every 2 at 1/20 s with a reactive 1/200 s, subject 22642, error correction 2, managed
  power) became today's `found.json`. VERIFIED by printing `day2.TARGET` before the dead-man was armed.
- **Dead-man** `deadman2.py watch 360 18:40`, pid 92276, armed 13:20:11, before the camera was powered. It can cut the
  camera's plug. **Loggers:** thermostat every 30 s (pid 54524), host and hold transitions (`d3log.py`, pid 88040).
- **Test desktop S** (pid 98332, 13:20:30) through `launch.py S --scratch-local C:\strehl-scratch\impl\rig-day8\local`:
  copies of the owner's `capture.json`, `holds.json` and lens memory, a scratch library, output, cache and store. No
  `capture-plan.json`, as the owner has none (`plan_settings`: exposure, step as-today; stillness probe off).

## Part 1: camera, owner's plan, two calibration passes (13:20 to 13:36)

- **Camera** powered through the host 13:20:39, connected 13:20:47 (USB 5000 Mbit/s; the lens returned to 25206).
  **Exposure at this first connect: ISO 100, 5 s (3276810), f/8, four-shot.** Night 7's restore set 1 s at 04:53:34
  without a capture after it; the camera keeps its last capture's exposure (night 7's retake was at 5 s). **Lamp lit
  13:20:47.**
- **13:20:58:** the owner's plan sent with `day2.settings()` and read back equal (Start 23850, End 25206, step 8, ladder,
  subject 22642, error correction 2, managed power).
- **Calibration at f/8, as the owner runs it** (`search_whole_travel` through test desktop S, sent 13:21:01, done
  13:28:31, 455 s). Readout, verbatim where quoted, MEASURED (snapshot kept in `results/day8/calibration-f8.json`):
  - "Looked near 24,236" ("search of the whole travel, 53 positions in 65 s: 308 tiles sharpest there"). Busiest
    position 24654.
  - **In focus 24047 to 24992. The tool's Start 24018 and End 25021** (night 7: 24053 and 25011; in focus 24082 to
    24982).
  - Sharp depth 57.5 units (p10 49.0, p90 85.2), step 8 ("a step of 8 suits it"). The coherent width W is not computed
    with `plan.step` as-today (night 7's W 23.1 came from the `plan.step` switch on).
  - Exposure: body full scale at 6.7 s; highlights up to 6.9 stops over the body's top; suggested the highlight pass at
    **5 s** with a short group at 1/40 (night 7: the same). The survey's shutters 1.3 s and 1/25 s.
  - Aperture: "f/8: finest detail x1.24 over f/5.6; f/11 no better and twice the exposure" (f/5.6 fine 0.806 +-
    0.008; f/11 0.925 +- 0.008; 128 tiles). **f/8 kept.**
  - What it set on the host: Start 24018, End 25021, step 8, highlight groups every 2 at 0.5 s (327690) with a
    reactive 1/40 s (65576), 5 s, ISO 100, f/8, four-shot.
- **The calibration took a hold by itself.** At 13:21:02 the host held Heating as a stand (`standing: true`, settle to
  13:36:02, cap 14:51:02); the hold program ran `hold` at 13:21:08 (Heat 21 found, Heat 15 read back). The owner's
  entry reads `when: always`. Furnace: running at 13:21:05, idle at 13:21:17. The pass's survey ran inside that
  settle (light on 150 s at its survey). A fact, not judged.
- **The f/7.1 exposure.** 13:29:13: f/7.1 sent through the desktop's capture command (the host read 710 at 13:29:14);
  13:29:15 `calibrate` (the plain pass). Done 13:34:53 (344 s), "Exposure updated". **The pass did not work at
  f/7.1:** its survey and test pair were taken at f/8 (the aperture check lists the survey's 29 frames at f/8), it
  compared f/5.6 and f/11 and **left the camera at f/5.6**: "f/5.6: f/8 x1.09, within the error and twice the
  exposure" (f/5.6 fine 0.919 +- 0.074 on 188 tiles). It set f/5.6, 2.5 s, step 7, Start 24047, End 25032, highlight
  0.25 s with a reactive 1/50 s. The desktop's control notes say the pass uses the lens's preferred aperture "unless
  the aperture was set by hand since New capture"; a capture command is not that. Snapshot in
  `results/day8/calibration-f71.json`. So the product's exposure tool gave no f/7.1 value.
- **f/7.1 exposure as used:** the plan's aperture picker's own rule (`crates/strehl-ui/src/capture-aperture.rs`: "A
  new aperture keeps the exposure: the base shutter and every highlight shutter move by the square of the f-number
  ratio, each to the nearest shutter the camera offers"), applied by hand, because the picker has no control
  operation: (7.1 / 8)^2 = 0.788, so 5 s to **4 s** (2621450), 0.5 s to **0.4 s** (262154), 1/40 s to **1/50 s**
  (65586). DERIVED. Sent through the desktop's capture commands (`aperture`, `exposure`), the route the picker's
  commands take.

## Part B: f/8, f/7.1, f/8 on one band (13:36 to 15:xx)

**The band:** 24175 to 24415 at step 8, **31 planes**, centred on night 7's 24215..24375 (40 units of margin each
side), inside the subject (in focus 24047 to 24992). Highlight groups every 2 planes, the calibration's rule, with
its reactive group. ISO 100, four-shot, error correction 2, managed power on, Start through the test desktop
(`start_capture`, subject "weevil"). Driver `rig-night/d8arm.py`; logs in `results/day8/`.

**Why 31 planes (the floor).** The plan's own estimate was 15 min for 31 planes at 5 s. The host's warm-up rule waits
about 13.7 min after every camera power-on, and managed power turns the camera off at each stack's end. So G2 and G3
each pay a warm-up inside the hold: settle 15 + G1 15 + (14 + 13) + (14 + 15) + gaps is about 87 to 89 min after
hold-on, over the 80 minutes asked. The root's ruling (13:31): 31 planes, managed power as the owner shoots, **G3
under a fresh hold**, Release now on the kept row straight before G3's Start (that counts as step 6, G3 as step 5).
**Plain fact:** with managed power and the warm-up rule, a third stack of this length does not fit under the
90-minute cap of one kept hold.

**Before G1** (13:35:57): the calibration's stand released through the test desktop (`hold release-standing`). The
hold program ran `release` at 13:36:00 (Heat 21 read back, furnace running) and the row read `released`, `by_hand`.
Thermostat at 13:36:05: Heat 21, furnace running, indoor 21 C.

| Arm | f, base, highlight groups | Stand | Start | Hold-on | First exposure | Hold-on to first exposure | Lamp on at first exposure | Last group | RAWs, GB | Thermostat during (mode, set-point, furnace, indoor) | Folder (`caps\day8\`) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| G1 | f/8, 5 s; 0.5 s + 1/40 s | fresh hold (G1's own) | 13:36:10 | 13:36:11.9 | 13:51:23 | 15.2 min | 31.0 min | 14:06:07 | 252, 8.11 | Heat 15, idle, 20.5 to 21.5 C | `stack-1797456971587-91147` |
| G2 | f/7.1, 4 s; 0.4 s + 1/50 s | G1's kept hold, adopted | 14:07:26 | (13:36:11.9) | 14:20:05 | 44.0 min (12.6 min from Start) | 0.6 min | 14:32:36 | 252, 8.05 | Heat 15, idle, 20 to 21 C | `stack-1797458847623-91147` |
| G3 | f/8, 5 s; 0.5 s + 1/40 s | fresh hold, G1's kept hold released 6 s before Start | 14:33:03 | 14:46:24.1 | 15:01:35 | 15.2 min | 15.8 min | 15:16:21 | 252, 8.14 | before hold-on Heat 21, **furnace running** 14:33:03 to 14:46:29; then Heat 15, idle, 20.5 to 21 C | `stack-1797460384426-91147` |

MEASURED from the drivers' lines (`results/day8/G1.log`, `G2s.log`, `G3.log`), the capture journals
(`journal-G*.json`) and `thermostat.jsonl`. "First exposure" is the first `capture_intent`; each plane takes its
highlight groups first (0.5 s, then the reactive group), then the base group. Every arm: 31 of 31 planes, "Complete
· 31 planes / 124 RAWs on PC", **no retakes**, 16 highlight groups and 16 reactive groups (252 RAWs).

- **Camera:** on from 13:20:39 to G1's end (age 932 s at G1's Start: "warm", no wait). Managed power turned camera and
  lamp off at each stack's end. For G2 and G3 the driver powered the camera through the host straight after the
  previous end (14:06:14 and 14:32:39), so the aperture and exposure could be set (the plan takes them only from a
  connected camera); the Start's warm-up then waited **12.3 min** (G2, 14:07:27 to 14:19:48, from age 73 s) and
  **13.2 min** (G3, 14:33:04 to 14:46:13, from age 24 s), each ending at 0.205 px/min. The lamp was lit 10 s before
  the end of each warm-up.
- **G3's order of events:** the Start warmed the camera first and applied the hold only after the warm-up. The kept
  hold had been released at 14:33:00, so the house heated at Heat 21 for the whole warm-up (furnace running from
  14:33:03, indoor 20 C); the hold went on at 14:46:24 (the program read Heat 15, furnace idle, at 14:46:29) and its
  900 s settle followed. Furnace stop to first exposure: G1 15.1 min (13:36:17 to 13:51:23), G3 15.1 min (14:46:29 to
  15:01:35); G2 44 min after the last furnace run.
- **Step 3's cap line,** read before G3's Start (14:32:57): the plan view showed no cap line (`caps` empty); its
  summary "31 planes · 124 RAWs · 15 min · 4.0 GB", end 15:01; the kept hold's cap was 15:06:11.
- **EXIF** (VERIFIED, ExifTool on RAWs restored from the stored archives by `strehl_raw_codec::archive::read_original`,
  a temporary example deleted after use; frames 1, 5, 9 and the last of each arm): G1 and G3 f/8.0, 5 s, 0.5 s,
  1/40 s, ISO 100; G2 **f/7.1**, 4 s, 0.4 s, 1/50 s, ISO 100. Lens "FE 100mm F2.8 Macro GM OSS + 2X Teleconverter".

### The checker's replay (`STREHL_FOLLOW_SMEAR=on`, installed candidate 16, MEASURED)

`rig-night/r5_replay.py`, capture listings unchanged on every replay; journals in `results/day8/replay-G*.jsonl`.

| Arm | Smear report | Groups | Flagged members | Score median / p10 | Witness shift rms / p90 | Verdicts | Plane 1's base group, member scores |
| --- | --- | --- | --- | --- | --- | --- | --- |
| G1 | nothing to report | 63 | 0 | 0.969 / 0.930 | 0.117 / 0.171 px | pass 27, demote 4, highlight 32 | 0.962 / 0.965 / 0.991 / 0.985 (demote) |
| G2 | nothing to report | 63 | 0 | 0.977 / 0.938 | 0.124 / 0.196 px | pass 29, demote 2, highlight 32 | 0.921 / 0.980 / 0.977 / 0.982 (demote) |
| G3 | nothing to report | 63 | 0 | 0.969 / 0.934 | 0.108 / 0.157 px | pass 26, demote 5, highlight 32 | 0.973 / 0.986 / 0.970 / 0.991 (pass) |

Every demotion reads "offsets unmeasurable (too little scene structure)". The test desktop's own checker during
capture: G1 "27 four-shot groups pass, 4 need attention", G2 29 and 2, G3 26 and 5; each "moved : nothing to
report". The smear report did not fire on any arm, so no arm was repeated.

### The renders (installed `strehl-cli`, MEASURED)

`rig-night/d8render.py` (`n7render.py` with the scratch moved to `rig-day8`, and an `IGNORE_QUIET=1` word because the
root's quiet flag was set for these arms): the desktop's render settings for a four-shot capture, every setting at
its default, a fresh private cache per render seeded with the owner's restoration store and choices as found
(`e5fb8436…`, `c67b6a05…`), capture listing unchanged, `MIN_FREE=30`. Renders started 14:52 (G1) and 14:54 (G2), during G3's
settle, and 15:17 (G3), about 40 s each. Masters: G1 `c0b7d317…`, G2 `f612ecb4…`, G3 `b941fa77…`.

| Arm | Usable in-focus tiles (planned; near clipping) | Screened effective tiles | Cutoffs R/G/B | Target sigma | Designed rise |
| --- | --- | --- | --- | --- | --- |
| G1 | **29** (44; 15) | 9.8 | 0.621 / 0.696 / 0.801 | 0.64 px | x1.62 |
| G2 | **32** (45; 13) | 14.1 | 0.685 / 0.768 / 0.884 | 0.58 px | x1.67 |
| G3 | **32** (45; 13) | 12.0 | 0.674 / 0.756 / 0.870 | 0.60 px | x1.64 |

Each render stored its cutoffs in its own cache ("stored for stacks that cannot measure it"). Highlights: G1 "31
planes fused (0 of them a demoted base group's member 1, 2 with a demoted highlight group's member 1)", G2 (0, 0), G3
(1, 0); "0 the base exposure alone" in all three. Lines in `results/day8/render-G*.txt`.

**The test desktop's own render:** it stacked G1 when G1 ended (render log `results/day8/render-G1-desktop.txt`,
the same restoration lines as the CLI's: 29 tiles, sigma 0.64 px, the same cutoffs). It did not stack G2 or G3:
its follower finished both, its output folder gained nothing, and its activity history lists one stack job (G1). Not
looked into.

## Part A: the kept hold's rig acceptance (session-hold.md section 6)

"Thermostat" is the appliance itself (`thermostat.jsonl`, every 30 s, plus reads at each event); "row" is the host's
`holds.active[]` entry for Heating; "journal" is the run's `events.jsonl`. All MEASURED unless marked.

**A fault of this lane (15:19):** the step 17 cycle was chained to start when the step 4 watcher's process ended. Its
first check (`tasklist`, one read) found the watcher absent while it still ran, and the cycle started stack S17 at
15:19:56, 3 min 32 s after G3's end, inside G3's kept time (to 15:31:21). So **steps 4 and 11 were not shown on G3**:
a Start took the kept hold. The chain now needs five absent reads in a row. Steps 4 and 11 were scheduled again (S4
with step 10, below). Nothing touched the owner's files or the heating beyond what a Start does.

**Release-path stacks** (S17 onwards): 10 planes 24215 to 24287 at step 8, the owner's exposure (1 s, f/8, ISO 100,
four-shot) and ladder (every 2 at 1/20 s, reactive 1/200 s), error correction 2. Managed power off for these cycles,
so the camera stayed on between them (the root's ruling); the lamp stayed off. Driver `rig-night/d8acc.py`; logs
`results/day8/S*.log`. The test desktop's notice window was found by its own process id and image path
(`rig-night/d8notice.py`, the delivery functions of `session-hold/e2e-round2.py`); nothing was broadcast.

| Step | Result | Evidence (times local) |
| --- | --- | --- |
| 1 | **pass** | G1. Journal: `hold_applied` 13:36:19 without `adopted` (held at 13:36:11.9); `holds_settled` 13:51:19 (907 s after hold-on); at the end `hold_kept` 14:06:07 (no `hold_released`) and `holds` with `held: true`. Row at the end: `held`, `standing: true`, `kept_until_unix_ms` 14:21:07.8 = the stack's end + 900 s, before `until_unix_ms` 15:06:11.9. Thermostat Heat 15, furnace idle, from the hold program's `hold` (13:36:17) to the end (61 reads). The desktop: "Heating held for the next stack until 14:21 (15 min left): a Start before then begins without its settle; after that it is released. A shut-down waits …" |
| 2 | **pass** | G2, Start 14:07:26, 78 s after G1's end. Journal: `hold_applied` 14:20:01 with `adopted: true`, `kept_from_stack: true`, `settle_left_s: 0`; `holds_settled` the same second. The hold program ran `check` at 14:20:01 and no `hold`. The first exposure followed at 14:20:05 without the 900 s wait (after the camera's warm-up, 12.3 min). `hold_kept` 14:32:36; `held_at` 13:36:11.9 and `until` 15:06:11.9 unchanged. |
| 9 | **pass in part** | G2: Start to `hold_applied` 754 s (the warm-up). During the warm-up the row read `taken_by_start: true` and `held` (14:07:27 to 14:20:01). The warm-up ended at 14:19:48, before `kept_until` 14:21:07, so "stays held even past `kept_until`" was not exercised by G2; it was by nothing today (S17's warm-up also ended at 15:30:12, before 15:31:21). `kept_from_stack: true`, `settle_left_s: 0`; Heat 15 throughout. Managed power: camera and lamp off between G1 and G2 (camera off 14:06:08 to 14:06:14, when this lane powered it to set f/7.1). |
| 3 | **replaced** (the root's ruling) | G3 was shot under a fresh hold. The cap line read before its Start (14:32:57): none (`caps` empty; plan end 15:01, cap 15:06:11). |
| 6 | **pass** | Release now on G2's kept row (through the test desktop, 14:32:57): row `releasing` at 14:33:00, then `released`, `ended: by_hand`; the hold program's `release` at 14:33:01 read back Heat 21; thermostat Heat 21 at 14:33:00. No alert. Step 15: furnace running from 14:33:03 (indoor 20 C). |
| 5 | **pass** | G3, Start 14:33:03. Journal: `hold_applied` 14:46:32 without `adopted` (its `hold` ran at 14:46:29: Heat 15 read back); `holds_settled` 15:01:32, 900 s after hold-on (14:46:24.1); `hold_kept` 15:16:21. The hold went on after the 13.2 min warm-up, not at the Start (Part B). |
| 4 and 11 | **not shown on G3** | S17 took G3's kept hold at 15:19:56 (above). Run again with S4 and S10: below. |
| 10 (by accident) | see note | S17's Start at 15:19:56 in G3's kept time (not its last minute): row `taken_by_start: true` at once; warm-up to 15:30:12; "Checking that Heating is still held" 15:30:14; `hold_applied` 15:30:16 `adopted: true`, `kept_from_stack: true`, `settle_left_s: 0`; the hold program ran `check` only. No refusal, no settle. `hold_kept` 15:32:16, `kept_until` 15:47:16. |
| 17 | **pass** | S17's kept row. Release now through the test desktop: pressed 15:32:20, reply 15:32:21. `WM_QUERYENDSESSION` sent 15:32:21.954, **held 4 012 ms**, returned 15:32:25.965 (result 1); `WM_ENDSESSION`(1) held 1 802 ms. The hold program's `release` ran at 15:32:24.0 and **read back Heat 21 from the thermostat 1.9 s before the query returned**; this lane's own reads: Heat 21 at 15:32:29 and 15:32:30 (furnace running, indoor 20 C). Row `released`, `ended: by_hand`, no alert. The test desktop then closed by hand (`shutdown`, 15:34:47) and started again (pid 97016). Step 15: furnace running through the 2 min after. |
| 16, session end | **pass** | S16e: Start 15:35:49 (the first try at 15:35:15 was refused: the test desktop, started again, already knew the subject "weevil"; each Start now names its own subject), fresh hold 15:35:50.8, `holds_settled` 15:50:58, `hold_kept` 15:52:58. `WM_QUERYENDSESSION` sent 15:53:02.210, **held 4 001 ms**, returned 15:53:06.216 (result 1); `WM_ENDSESSION`(1) held 136 ms. The hold program's `release` read back Heat 21 at 15:53:04.9, 1.3 s before the query returned; this lane's read Heat 21 at 15:53:08. Row `released`, `ended: by_hand`, no alert. Closed by hand (`shutdown`) 15:55:16, started again (pid 63568). Step 15: furnace running after. |
| 16, sleep then wake | **pass** | S16s: Start 15:55:39, fresh hold 15:55:40.6, `hold_kept` 16:12:47. `PBT_APMSUSPEND` sent 16:12:51, **returned after 1 511 ms** (result 1). The hold program's `release` read back Heat 21 at 16:12:54.5; this lane's read Heat 21 at 16:12:54 (3.2 s after the notice). Row `releasing` at 16:12:54, `released`, `ended: by_hand`, at 16:13:06. `PBT_APMRESUMEAUTOMATIC` 16:15:04 returned at once; the row still `released`, no alert. Step 15: furnace running after. |
| 12 | **pass**, with a standing alert after | S12: Start 16:15:31, fresh hold 16:15:32.0, `hold_kept` 16:32:39 (kept to 16:47:39). The test desktop closed (`shutdown`) at 16:32:43. The hold program's `release` read back Heat 21 at 16:32:48.4 (5.4 s after); this lane's read Heat 21, furnace running, at 16:32:50 (7.4 s). **The host's row did not read released:** it stayed `held` to 16:32:50, then read `unknown` (desktop lost) from 16:32:57 to S13a's Start (16:35:07). At that Start the row went and an alert stood: "Heating: the desktop that applied it was lost, so its state is unknown. That desktop puts it back on its own (its watchdog, or 30 s after losing this host); check it by hand. This clears when that desktop reports it released, or when you dismiss it." The new test desktop (pid 3940) applied S13a's hold with that alert still standing. |
| 13, first half, try 1 | **not shown** | S13a: Start 16:35:06, fresh hold 16:35:07.0 (the hold program ran `hold` at 16:35:12), with step 12's alert standing. Journal: `hold_applied` 16:35:13, then at once **`hold_marked` from plane 1, reason `over_unsettled`**; `holds_settled` 16:50:13; at the end **`hold_released`, `ended: capture_end`** (16:52:17; Heat 21 read back by the program at 16:52:16), not `hold_kept`. The alert cleared at 16:52:18. So no hold was kept when the test desktop (pid 3940) was killed at 16:52:20: nothing to release. Heat 21 read at 16:52:22. The killed desktop left its catalog lease (`projects-S.json.headless-lock`, holding pid 3940): the next start of the test desktop refused ("Headless catalog is already leased", exit 1). The lease was removed by hand (16:55:3x) and the desktop started again (pid 52676). |
| 13, first half, try 2 | **pass**, with the same row as step 12 | S13b: Start 16:55:50, fresh hold 16:55:51.0 (no alert standing), `hold_kept` 17:12:57 (kept to 17:27:57). The test desktop (pid 52676, started by this lane) **killed** (`taskkill /F`) at 17:13:01. Its watchdog's release: the hold program's `release` read back Heat 21 at 17:13:06.3 (4.3 s after); this lane's read Heat 21, furnace running, at 17:13:09 (7.2 s). The host's row stayed `held` to 17:13:09, then read `unknown` (desktop lost) from 17:13:19; no alert while no Start came. The lease left by the killed desktop was removed (it named pid 52676) and the desktop started again (pid 87044). At 17:15:16 Heat 21 was read by hand and the row dismissed through the test desktop (`hold dismiss`, the lost row's own button): row `dismissed`, alerts []. Done so that the next stack's hold would not be marked as S13a's was. |
| 4 and 11, try 2 | **not shown** | S11: Start 17:15:27, fresh hold 17:15:28.8 after the dismissal. Journal: `hold_applied`, then at once **`hold_marked` from plane 1, `over_unsettled`** (17:15:35), and at the end `hold_released`, `ended: capture_end` (17:32:39): no kept hold, so nothing to watch. The host's code says why (`crates/strehl-capture/src/hold.rs`, "a hold put on over one never confirmed put back (its desktop lost) can be undone under the capture at any moment by that desktop's own watchdog … every such capture is marked from its first shot"): dismissing the lost row does not clear it; S13a showed the same after step 12, and the stack after S13a was kept again. |
| 4 and 11, try 3 | **pass** | S11c: Start 17:33:10, fresh hold 17:33:10.9, no mark; `hold_kept` 17:50:17, `kept_until` 18:05:17.9. Nothing started after it. Row `releasing` at 18:05:18 (**0.4 s after `kept_until`**); the hold program's `release` read back Heat 21 at 18:05:21.3; row `released`, **`ended: between_stacks`**, at 18:05:23; this lane's read Heat 21 at 18:05:24. No alert. Step 15: furnace running from 18:05:24 (indoor 20 C). |
| 15 | **logged** | After every release above the furnace's state was read (all "running": the house read 20 to 21 C against Heat 21 each time). |

**Not run:** 14 (the phone page's Release now), 10 in the last minute of the kept time, 13 second half (host
restart), 8 (the host test binary), 7 (left out by the brief). Time went to the two runs of 13's first half and of 4
and 11. For 14 the installed phone page was read (`/app.js` from the host, SHA-256 `dbf8af7397c5594f…`, equal to
main's `crates/strehl-capture/web/app.js`): its kept row reads "Heating held for the next stack until HH:MM; a Start
before then waits no settle. A shut-down of the PC that runs it waits (up to its time limit) until it is given back;
a sleep may finish that only when the PC wakes; a power cut leaves it held until that PC starts again: press Release
now and wait until it reads released before you switch off", and its Release now sends `hold_release_now`. The
words step 14 quotes ("If the PC that runs it loses power or sleeps first...") are not in it. VERIFIED by reading;
not pressed.

## Part C: restore and read-back (18:05 to 18:08)

`rig-night/d8end.py` from 18:05:39, then reads by hand. All MEASURED from the devices.
- **18:05:39:** no hold held (S11c's row `released`, `between_stacks`), alerts [].
- **18:05:42:** the owner's plan sent with `day2.settings()` and read back equal: Start 23850, End 25206, step 8,
  settle/approach/timeout 500/128/120, the ladder (every 2, 1/20 s, reactive 1/200 s), subject 22642, error correction
  on (2), managed power on. After the disconnect the host reads the same values with `start_set` and `end_set` false
  (this morning, as found after the install, it read Start 0, End 0, step 1).
- **18:05:42:** the camera's exposure set and read back **ISO 100, 1 s (655370), f/8, four-shot**, as night 7's
  restore. The camera's last capture was also at 1 s (S11c's plane 10, its base group only).
- **18:05:42:** test desktop closed (`shutdown`, exit 0). Only the owner's receiver (pid 32716) runs.
- **Disconnect; lamp off through the host.** The host's camera power-off timed out (the host read the camera still
  on after the disconnect), so **both plugs were cut directly: camera plug off 0 W, lamp plug off 0 W** (18:07:49, read
  again 18:08:21).
- **Thermostat, from the appliance: Heat 21** (18:07:51, 18:08:21), the furnace running on its own call (indoor 20 C,
  under the owner's set-point).
- **Holds:** host disconnected, the Heating row `released`, alerts []; `%LOCALAPPDATA%\Strehl\holds` empty (0 files).
- **The Pi's `holds.json`:** byte-equal (`filecmp` True, `886447b0698d0119…`).
- **The owner's files (18:08:07):** the five of the hand-over list equal by SHA-256 (`Get-FileHash`, 18:08:15). The
  full listing (1 356 files, path, size, modification time, SHA-256) equal except three: the hold program's own log
  `hold-programs\heating-hold.log` (23 992 to 31 743 bytes; the known exception), and the receiver's
  `receiver.runs.json` (188 391 to 191 450 bytes) and `receiver.stored-sizes.json` (same size, new hash): the owner's
  receiver registered today's runs as it received them. The owner's cache and restoration store: unchanged
  (the test desktop ran on scratch everything).
- **D:** equal to as found (156 entries): every run of today moved to `caps\day8\`; the calibration passes' own
  survey runs were removed by the product.
- **Stopped, all mine:** the dead-man (pid 92276) at 18:08:21, after the read-back (it never fired); the thermostat
  and transition loggers (STOP files, 18:08); every driver ended by itself or was stopped by its pid (three chained
  cycles stopped before they started, above). The session backups of the owner's files and the scratch copies of his
  settings were deleted at 18:08 (they hold the pairing key).

## Captures (`C:\strehl-scratch\impl\rig\caps\day8\`, every frame kept)

| Run | Folder | RAWs | GB |
| --- | --- | --- | --- |
| G1 f/8 | `stack-1797456971587-91147` | 252 | 8.11 |
| G2 f/7.1 | `stack-1797458847623-91147` | 252 | 8.05 |
| G3 f/8 | `stack-1797460384426-91147` | 252 | 8.14 |
| S17, S16e, S16s, S12, S13a, S13b, S11, S11c | `stack-1797463197125-91147`, `…64150542…`, `…65340426…`, `…66531834…`, `…67706786…`, `…68950883…`, `…70128651…`, `…71190750…` (all `-91147`) | 80 each | 1.66 to 1.67 each |

36 GB in `caps\day8\`; 4.1 GB more in `C:\strehl-scratch\impl\rig-day8\` (the three CLI renders' masters and pictures
in `render\out\G*\`, kept for the analysis lane, and the session's logs). C: 145 GB free at 18:08.
