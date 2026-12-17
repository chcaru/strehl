# Lane rig, day 10 (2026-12-17, from 12:00): the close-up calibration on the real lens, and step 7 (the cap)

Brief: [briefs/rig-day10.md](briefs/rig-day10.md) (db8573d96) and the root's rulings and conditional go (morning
of 12-17): all of block A after noon; stop if any other desktop is connected to the host; the scratch
`capture.json` may name the owner's receiver config read only; A6 read before each stack, not after; the floors
19.5/20 C between holds and 18.5 C inside block B's hold; restore read back by 18:00, the dead-man at 18:15.
Procedure: [rig-handover.md](rig-handover.md). Ledger row `frontier-impl-rig-day10-2026-12-17`.

The owner's word (about 09:20, through the root), verbatim: "you can feel free to use the rig whenever if it doesn't
require pristine conditions that require me to be in bed or out of the house and with the heater off. i will be gone
today from noon to 7pm again, for work. so you can do sentitive work then as an alterantive for the late night rig
run."

Worktree `C:\strehl-scratch\impl\wt\rig-day10` (`impl/rig-day10`, from main 96b1d3c26). Scratch
`C:\strehl-scratch\impl\rig-day10\s`; captures `C:\strehl-scratch\impl\rig\caps\day10\`. Results in
[rig-night/results/day10/](rig-night/results/day10/). New scripts: `d10cal.py` (one calibration run, read and
saved), `d10next.py` (the next stack inside the kept time; the cap watch), `d10size.py` (a stack's stored size from
its receipts).

**Before noon (no rig):** candidate 18's package (desktop-c8e5e28925ffaa62) copied to
`C:\strehl-scratch\impl\rig-day10\c18\`; `Strehl.exe` `5ede2d7035bb4467…7b27d9` and `strehl-cli.exe`
`15d306f4d1200c3b…a446`, **equal to the root's** (09:45). The launcher refused the installed `Strehl.exe` and
`C:\Windows\notepad.exe` (exit 2 each) and passed the scratch copy.

## Part 0: as found and safety (12:00 to 12:01)

All MEASURED, read from the devices.
- **12:00:** `idle.ps1` gave `idle_s=6,155 wow=0`. Among Strehl processes only the owner's receiver (pid 89180,
  candidate 17 installed); **no desktop connected to the host** (the Heating entry's `desktop_connected` false). No
  quiet flag, no GPU lock. C: 411 GB free, D: 56 GB.
- **Host** ed5946aafd4a (MainPID 115392, since night 9's restart): disconnected, holds active [], alerts []. Plan as
  the owner's: Start 23850, End 25206 (`start_set`/`end_set` false), step 8, the ladder (every 2 at 1/20 s, reactive
  1/200 s), subject 22642, error correction 2, managed power on. **A1: `lens_travel` near 1509, far 63487** (both
  ends on record; lens "FE 100mm F2.8 Macro GM OSS + 2X Teleconverter").
- Camera plug off, lamp plug off, 0 W. **Thermostat Heat 21, furnace idle, indoor 21 C.**
- Hashes of the owner's five files as on night 9 (`capture.json` `71d24ac3…`, `capture-lens-memory.json` `6bd1cfe9…`,
  `holds.json` `77ad0fba…`, `optical-cutoffs.json` `e5fb8436…`, `optical-restore-choices.json` `c67b6a05…`); listing
  1 249 files (`owner-before.tsv`); D: 156 entries; the Pi's `holds.json` `886447b0…` copied to
  `/root/holds.json.owner-before-day10`.
- **Dead-man** `deadman2.py watch 360 18:15`, pid 52572, armed 12:00:33, before any plug. Loggers: thermostat (pid
  110900), transitions (pid 101396).
- Test desktop S: candidate 18 from its scratch copy (`launch.py ... --exe`), pid 84724, 12:00:4x.
- **Camera** powered through the host 12:00:45, connected 12:00:55: **exposure as found ISO 100, 1 s (655370), f/8,
  four-shot**; "lens returned to 25206 (it woke at 55306)" (the host's last plan position; the lens's own reading
  at power-on was 55306). Lamp lit 12:00:55.

## Part 1: block A, the calibration at the close-up (12:01 to 12:25)

Candidate 18 (desktop-c8e5e28925ffaa62) throughout. `rig-night/d10cal.py` (one run, saved to `cal-<tag>.json`,
kept in `results/day10/`). MEASURED.

| Step | Start | Result | Sweep window | Positions | In-focus range | `lens_cut` |
| --- | --- | --- | --- | --- | --- | --- |
| **A2** (`STREHL_SWEEP_EXTEND=off`) | lens 62,000, `calibrate` (12:01:12) | **failed**, 12:02:29: "The subject is still in focus at the sweep's far end, 60,487: move the lens past it and calibrate again" (**night 9's words: the control holds**) | 54,487 to 60,487 | 33 | 56,361 to 60,157 | none |
| **A3a** (on) | lens 62,000, `calibrate` (12:02:49) | left the sweep with no failure (stopped at the test pair, 12:04:07) | **51,487 to 63,487** | **65** | **56,283 to 61,813** | absent |
| **A3b** (on) | lens 60,400, `calibrate` (12:04:12) | the same (stopped at the test pair, 12:05:26) | 51,400 to 63,400 | 65 | 56,241 to 62,010 | absent |
| **A3c** (on) | `search_whole_travel` (12:06:15) | the same (search "near 59,918 … 93 tiles"; stopped at the test pair, 12:08:34) | 50,918 to 62,918 | 65 | 56,408 to 62,075 | absent |

- **A3's pass lines: met** in all three: no failure; 65 positions (one added window; at most 129); windows inside
  1,509 to 63,487; ranges below about 56,400 (56,241 to 56,408) and well above 60,157 (61,813 to 62,075); no end
  named. The ranges reach about 1,700 to 1,900 units further than night 9's 60,157 to 60,153.
- **No shutter in a sweep:** during every sweep the host's phases were `moving` and `ready` only (`d3log.txt`); the
  first `capturing` each time was the test pair, as the stage changed to `test`. The three stopped test pairs left
  survey runs with **0 RAWs** on D: (moved to `caps\day10\calibration\`).
- **A4, what is in focus at the ends** (A5's range; the lens moved there, an offscreen live-view screenshot of a
  candidate 18 capture window on scratch settings, no exposure):
  - **At 62,109** ([liveview-62109.png](rig-night/results/day10/liveview-62109.png)): **the weevil's scaled body**
    (the blue-green scales at the lower left of the frame) is sharp, with a few bright glint specks; the head and
    antenna are blurred. Not a stray.
  - **At 56,169** ([liveview-56169.png](rig-night/results/day10/liveview-56169.png)): **the antenna's club and its
    hairy shaft** are sharp (upper right and centre); the body is blurred. Not a stray.
  So the detail past about 60,400 that night 9 left out is the weevil's own body.
- **A5, one full pass** (lens 62,000, `calibrate`, 12:08:43 to 12:22:31, 826 s): sweep 51,487 to 63,487, 65
  positions, range 56,304 to 62,005; test pair; survey "225 single RAWs" (158 frames read); aperture compare (f/8:
  "finest detail x1.23 over f/5.6; f/11 not judged (1 tiles)"); **"Calibrated"**. Readout: **In focus "56,169 -
  62,109, and past an end"**; Sharp depth 126 units (105 to 167); Plan "set Start and End, Step 17 and the
  exposure with an exposure ladder"; Body full scale at 10.4 s; Highlights up to 5.1 stops; Outline 42 % of the frame.
  Its summary: "still in focus at the first frame, 56169: the subject may go on; still in focus at the last frame,
  62109: the subject may go on"; suggested a highlight pass at 8 s with a short group at 1/8. The proof plane that a
  finished pass takes: "clean; 52.7 s a plane".
- **Accept** (`accept_calibration`, 12:22:51): **the host took Start 56169 and End 62109** (`start_set`, `end_set`
  true; no travel refusal), step 17, 8 s (5242890), highlight groups every 2 at 1.3 s (851978) with a reactive 1/8 s
  (65544), f/8, ISO 100, four-shot. Within two sharp widths of A3's ranges: yes at the low end (56,169 against
  56,241 to 56,408), and the high end 62,109 against 61,813 to 62,075.
- **A6a, the plan's size on Accept's plan** (the plan view's strip):

  | Switch | Planes | RAWs | Minutes | GB | Cap line |
  | --- | --- | --- | --- | --- | --- |
  | `STREHL_PLAN_BYTES` on | 351 | **2,812** (= 351 x 4 + 176 ladder planes x 8) | 251 | **235.6** | "Heating will be released after plane 127 of 351: raise its cap or split the stack" |
  | `off` | 351 | 1,404 | 251 | 112.8 | the same |

  `capture.stored_raws` named, at 12:22, **the pass's proof plane** (`stack-1797538955092-115392`, 4 RAWs, about 45 MB
  stored each); after the test desktop was started again (12:24), **`stack-1796854665711-8919`** (an older run of the
  owner's library, 192 RAWs, about 80 MB stored each). The strip's other row: "60 GB free · needs up to 147.8 GB ·
  does not fit". So the 8 RAWs a plane on ladder planes pass; the GB is priced from that old run.
- **Holds during block A** (from `d3log.txt` and the hold program's lines):
  - A2 took no hold (it failed inside the sweep).
  - **A3a: at 12:03:30 the host's row read `unknown`, `failed: the desktop did not answer in time`**, with the
    lost-desktop alert, while the pass was still sweeping; the hold program ran nothing then (Heat 21 throughout).
    It cleared when A3b's pass applied a fresh stand at 12:04:18 (the program's `hold`: Heat 15).
    **No stop or cancel had been sent** (this lane's only stop of A3a was at 12:04:07, at the test stage). The pass
    was in its sweep, at the seam between its first window and the added one: 12:03:17 "Moving to 61987", 12:03:20
    "Focus settled", **12:03:30 the row `unknown` / `failed` "the desktop did not answer in time"** with the
    lost-desktop alert, 12:03:36 "Moving to 52612" (the added window). No capture ran, so no capture journal exists
    for it; the test desktop's log (`desk\S.json.log`, no clock times) has no hold line. The host's transitions
    12:03 to 12:06: [results/day10/d3log-1203-1206.txt](rig-night/results/day10/d3log-1203-1206.txt). Not looked into.
  - A3c's search took a stand at its start (12:06:15.7); A5 ran under it.
  - Released by hand at 12:05:53 and at 12:23:42 (Heat 21 read back each time; furnace idle; indoor 21 C).
  - **When the request is made (C0, from the times; corrects "at the test stage" said at 12:25):** every pass asks
    at its start. A2 (start 12:01:12, its desktop started about 12:01:0x): no row at all. A3a (start 12:02:48, its
    desktop started about 12:02:39): no row until 12:03:30, then `failed` "did not answer in time", 41 to 42 s after
    the start. A3b (start 12:04:12): `held_at` 12:04:12.0, the program's `hold` at 12:04:18. A3c (start 12:06:15):
    `held_at` 12:06:15.7. A5 ran under A3c's stand. Heating off in block A: 12:04:18 to 12:05:53 and 12:06:21 to
    12:23:42, about 19 min.
- **A correction to night 9's ARGUED "top".** The desktop's depth rail labels NEAR at low focus numbers and FAR at
  high ones, and at 56,169 the antenna's club (which stands forward of the body) is sharp while at 62,109 the body is.
  So higher focus numbers are probably further from the lens, not nearer: night 9's tile (58197 to 60220) probably
  covered the body's far part and left out the near part (the antenna club and the head), the opposite of what
  night 9 argued (ARGUED; not measured).

## Part 2: block B, step 7 (the cap), and A6b (from 12:25)

Test desktop: candidate 18 (pid of the S started 12:24). Short stacks: 8 planes, 58000 to 58119 at step 17 (inside
A5's range), **2.5 s** (1638410) with highlight groups every 2 at **1/8 s** (65544) and a reactive **1/80 s**
(65616), f/8, ISO 100, four-shot, error correction 2, managed power off (the camera on since 12:00:45, so warm; the
lamp on). Each later Start by `rig-night/d10next.py start ARM 120` (2 min before the kept row's `kept_until`, the
row read `held` with a `kept_until` first). The D: and temperature watchdog `d9watch.py` (pid 84716) ran
throughout. MEASURED.

**T0** (B1's hold-on): **12:25:42.6**; `until_unix_ms` (the cap) **13:55:42.6**.

| Stack | Start | Hold | First plane | End (`hold_kept` or release) | Indoor | Folder (`caps\day10\`), RAWs, GB |
| --- | --- | --- | --- | --- | --- | --- |
| B1 | 12:25:42 | fresh: `hold_applied` 12:25:49 without `adopted`; `holds_settled` 12:40:49 (900 s) | 12:40:5x | `hold_kept` 12:43:16 (kept to 12:58:16) | 21 C | `stack-1797539142451-115392`, 64, 1.942 |
| B2 | 12:56:20 (2 min before `kept_until`) | `adopted`, `kept_from_stack`, `settle_left_s: 0` (12:56:24) | at once | `hold_kept` 12:58:50 (to 13:13:50) | 20.5 C | `stack-1797540981576-115392`, 64, 1.992 |
| B3 | 13:11:52 | the same (13:11:56) | at once | `hold_kept` 13:14:22 (to 13:29:22) | 20.5 C | `stack-1797541913614-115392`, 64, 1.992 |
| B4 | 13:27:24 | the same (13:27:28) | at once | `hold_kept` 13:29:53 (to 13:44:53) | 20 C | `stack-1797542845536-115392`, 64, 1.994 |
| **B5** (70 planes, 58000 to 59173) | 13:39:56 | the same (13:40:00); `held_at` and `until` still B1's | at once | **the cap at plane 54** (below); the stack ran on to 14:00:41 | 20 C | `stack-1797543597643-115392`, 560, 17.445 |
| B6 | 14:01:1x | **fresh** (below) | | | 20 C | |

**Step 7, the cap (MEASURED, `rig-night/d10next.py capwatch`, rows every 1 s, thermostat every 5 to 7 s):**
- **Before B5's Start** (13:39:54, B4's kept time, 15.8 min before the cap) the plan view read "70 planes · 560 RAWs
  · 21 min · 45.1 GB", end 14:01, and **`caps` empty: no cap line**, though the plan ran 5.3 min past the cap
  (13:55:42). During B5 the desktop's held line read "Heating held until 13:55". (On Accept's 351-plane plan the cap
  line did appear: "Heating will be released after plane 98 of 351" under the calibration's stand, "127 of 351" with
  no hold.) **This sub-line fails.**
- **At the cap** (`until_unix_ms` 13:55:42.6): plane 54 of 70 was being taken. Row `held` at +3.4 s, **`releasing` at
  +8.0 s, `released`, `ended: cap` at +14.0 s**; the hold program's `release` read back Heat 21 at 13:55:52.9
  (+10.3 s); the thermostat read Heat 21, furnace running, indoor 20 C, at +13.0 s. **No alert.** Journal
  (`results/day10/B5.log`): **`hold_marked` with `reason: cap`, `from_plane: 54`** (13:55:58); at the end
  `hold_released` `ended: cap` and `holds` with `held: false`. The stack ran on to its end (70 of 70, "Complete").
- **The words:** the desktop's hold lines went from "Heating held until 13:55" to "Heating released"; the host's
  message stayed the plane counter; no alert or reminder named the cap. The reason is in the row (`ended: cap`) and
  the journal only. **"The desktop and host say why in plain words": not shown.**
- **The capped hold:** 12:25:42.6 to 13:55:52.9, 90 min; heating off throughout (Heat 15, furnace idle), indoor 21 C
  falling to 20 C.

**After the cap: B6** (Start 14:01:13, indoor 20 C): `hold_applied` 14:01:22 **without `adopted`** (the program's
`hold` at 14:01:20: Heat 15), **`holds_settled` 14:16:22 (900 s: a full settle)**, `hold_kept` 14:18:48. **Release
now** through the test desktop at 14:19:02: row `releasing` at 14:19:05, **`released`, `ended: by_hand`** at
14:19:08; the program's `release` read back Heat 21 at 14:19:05.2; thermostat Heat 21, furnace running, indoor 21 C,
at 14:19:22. No alert. Folder `stack-1797544874471-115392`, 64 RAWs, 1.994 GB.

**Step 7: pass** on the cap's own lines (released at the cap whatever ran, `ended: cap`, Heat 21, the stack in flight
marked `reason: cap` from its plane, no alert, the next Start a fresh hold with a full settle). **Not shown:** the
plan's cap line before the Start that crossed the cap, and plain words for the cap on the desktop or the host.
**False results avoided:** the camera was on from 12:00:45 (no warm-up in the hold; every `camera_warm_up` was
"warm"); every Start came 2 min before its kept time ended, after reading the row; B5 was capturing at the cap.

**Heating off in block B:** 12:25:42 to 13:55:53 (90 min) and 14:01:20 to 14:19:05 (18 min). Indoor 21 C at T0,
20 C from 13:30 to the cap, 20 to 21 C after.

### A6b and C4: the plan's expected size against what each stack stored

Expected: the plan view's strip (first cut), read with the plan set **before** the stack's Start. Stored: the sum
of the RAWs' `storage_bytes` in `transfer-receipts.jsonl` (`rig-night/d10size.py`; per-RAW sizes in
`results/day10/*-sizes.tsv`). The strip shows one decimal (about ±2.5 % on 2 GB). MEASURED.

| Stack | Read at | Strip (GB) | Footer | `stored_raws` named | Stored (GB) | Expected / stored - 1 |
| --- | --- | --- | --- | --- | --- | --- |
| B1 | 12:25:33 | 5.2 | "needs up to 4.3 GB · 52 MB a RAW" | `stack-1796854665711-8919` (the owner's older run, 192 RAWs, about 80 MB stored each, other exposures) | 1.942 | **+168 %** (no verdict: not the same exposures) |
| B2 | 12:43:28 (B1 just moved off D:) | 1.9 | | the same | 1.992 | **-4.6 %** (outside 3 % at face value; the true figure between -2 and -7 %) |
| B3 | 12:58:5x (B2 on D:) | 2.0 | "needs up to 4.3 GB" | `stack-1797540981576-115392` (B2) | 1.992 | **+0.4 %** |
| B4 | 13:14:3x (B3 on D:) | 2.0 | | B3 | 1.994 | **+0.3 %** |
| B5 (70 planes) | 13:30:0x (B4 on D:) | 17.4 | "needs up to 25.6 GB · 44 MB a RAW" | B4 | 17.445 | **-0.3 %** |
| B6 | 14:01:0x (B5 on D:) | 2.0 | "needs up to 3.8 GB · 44 MB a RAW" | B5 | 1.994 | **+0.3 %** |

- **The price source is lost when the newest stack leaves D:.** With the stack moved to C: the strip went back to the
  old run: B2's plan read 5.2 GB again at 12:56:16; B5's 45.1 GB at 13:39:54 (17.4 GB with B4 still on D:).
- **Stored bytes a RAW by exposure** (`rig-night/d10byexp.py`, receipts paired with the journal by order and original
  size; 2 mismatches of 560 in B5, none elsewhere), MB: 2.5 s 36.8 (B1), 37.9 to 38.0 (B2 to B6); 1/8 s 26.0 (B1),
  26.5 to 26.6; 1/80 s 21.8 (B1), 22.1. A5's survey: 1.3 s 34.2, 1/25 s 23.3. Night 9's tile (2.5 s, same ladder):
  31.0 a RAW on average.
- The first cut's Depth table and footer on Accept's close-up plan read 472.5 GB and "needs up to 147.77 GB"
  against the strip's 235.6 GB (the 62,109 screenshot and `cal-A5.json`).

## Part 3: block C (14:19 to 14:38): the pass's hold request on a fresh desktop, and the second cut's sizes

The root's question: does a pass started just after its desktop starts lose the hold, and in which build?
`rig-night/d10c1.py`: the test desktop closed and the host read until no desktop was connected; the lens to 62,000;
a fresh desktop started; `calibrate` sent at once (run 1) or 60 s after the host showed it connected (run 2); the
host's rows read every 0.5 s; the pass stopped at the test stage; the stand released. Builds: candidate 18 first cut
(`c18`, `5ede2d70…`), candidate 17 (`c17`, the owner's installed build's package, copied from
`integration\c17\package`, `a9487916…`, checked), candidate 18 second cut (`c18b`, desktop-4cb376ae6fe46497,
`Strehl.exe` `876946e8…c9bc`, `strehl-cli.exe` `8c8abb1a…91a3`, **equal to the root's**). MEASURED.

| Run | Build | Pass start after the desktop's start | Hold row | Alert | Sweep |
| --- | --- | --- | --- | --- | --- |
| C1a | c18 first | 0.88 s | **held** at +7.3 s (`held_at` = the start second) | none | **failed "The lens did not reach its position"** at +40 s; no focus move reached the host |
| C1b | c18 first | 60.9 s | held at +7.3 s | none | window 55,059 to 63,487, 46 positions, range 56,412 to 61,909 |
| C1c1 | c17 | 0.90 s | held at +7.3 s | none | failed: "still in focus at the sweep's near end, 57,487" (window 57,487 to 63,487, 33) |
| C1c2 | c17 | 61.0 s | held at +7.7 s | none | the same failure at 57,487 |
| C2a | c18 second | 1.06 s | held at +7.4 s | none | window 55,059 to 63,487, 46 positions, range 56,395 to 62,050 |
| C2b | c18 second | 61.0 s | held at +7.3 s | none | the same window, range **55,477** to 62,017 |

- **The early loss did not reproduce** in any build (six of six held at once, no alert). A3a's (desktop about 10 s
  old) and A2's (no row) remain single events.
- **The windows differ from block A's** (51,487 to 63,487, 65 positions): these desktops connected with the lens
  already at 62,000, A's saw it move after they connected. The high ends lie within one sweep spacing (187.5) of
  A's; C2b's low end (55,477) does not.
- **C3, the second cut's size figures** (no hold, no capture; the plan set on the host; the strip, footer and
  `stored_raws` from the running desktop; the Depth table from an offscreen screenshot of a capture window), read,
  then the desktop closed and started again, read again: **the same figures both times**.

  | Plan | Strip | Depth table DISK (chosen step) | Footer "needs up to" | `stored_raws` |
  | --- | --- | --- | --- | --- |
  | Accept's close-up (56,169 to 62,109, step 17, 8 s, 1.3 s + 1/8 s) | 351 planes · 2,812 RAWs · 251 min · 124.8 GB | 124.8 GB (the first round's shot showed "—": "receiver not ready" in that shot) | 124.8 GB ("124.79 GB including headroom") | `stack-1796854665711-8919` |
  | The owner's plan (23,850 to 25,206, step 8, 1 s, ladder) | 171 planes · 1,372 RAWs · 35 min · 60.7 GB | 60.7 GB (step 8) | 61.4 GB ("61.41 GB including headroom") | the same |
  | B1's plan | 8 planes · 64 RAWs · 2 min · 2.8 GB | 2.8 GB | 3.8 GB · 44 MB a RAW | the same |

  Screenshots: [c3-r1-P1.png](rig-night/results/day10/c3-r1-P1.png), [c3-r2-P1.png](rig-night/results/day10/c3-r2-P1.png),
  [c3-r1-P2.png](rig-night/results/day10/c3-r1-P2.png), [c3-r1-P3.png](rig-night/results/day10/c3-r1-P3.png).
- Block C's stopped test pairs left three survey runs with 0 RAWs on D:, moved to `caps\day10\calibration\`.

## Part 4: restore and read-back (14:38 to 14:40)

All MEASURED from the devices.
- No held row (the last row `released`, `by_hand`), alerts [].
- **The owner's plan** sent with `day2.settings()` and read back equal at 14:38:0x: Start 23850, End 25206 (marks
  set), step 8, 500/128/120, the ladder, **subject 22642**, error correction 2, **managed power on**.
- **Exposure as found, ISO 100, 1 s (655370), f/8, four-shot**, set and read back (14:38:07). The camera's last capture
  was B6 at 2.5 s (with its 1/80 s group), so a next connect may show that exposure (the known trap).
- **Lens returned to 59523** (14:38:07), then the test desktop closed (accepted at the first call; a second call
  found nothing to close). Disconnect; lamp off through the host; the host's camera power-off timed out, so **both
  plugs were cut directly: camera plug off 0 W, lamp plug off 0 W** (14:39:34).
- **Thermostat Heat 21** read from the appliance (14:39:36; the furnace on its own call, indoor 21 C).
- `%LOCALAPPDATA%\Strehl\holds` empty; **the Pi's `holds.json` byte-equal** (`filecmp` True, `886447b0…`).
- **The owner's files:** the five equal by SHA-256; the full listing (1 249 files) equal except
  `hold-programs\heating-hold.log` and the receiver's `receiver.runs.json` and `receiver.stored-sizes.json`. **D:
  equal to as found** (156 entries).
- **Stopped, all mine:** watchdog, loggers (STOP files), then the dead-man (pid 52572) at 14:40, after the read-back
  (it never fired). Backups of the owner's files and the scratch copies of his settings deleted at 14:40.

## Captures (`C:\strehl-scratch\impl\rig\caps\day10\`, all kept, 32 GB)

| Run | Folder | RAWs | GB |
| --- | --- | --- | --- |
| B1 to B4 | `stack-1797539142451-115392`, `…40981576…`, `…41913614…`, `…42845536…` (all `-115392`) | 64 each | 1.942, 1.992, 1.992, 1.994 |
| B5 (the cap) | `stack-1797543597643-115392` | 560 | 17.445 |
| B6 | `stack-1797544874471-115392` | 64 | 1.994 |
| A5's survey | `calibration\stack-1797538211272-115392` | 225 | (single RAWs, 1.3 s and 1/25 s) |
| Stopped test pairs (A3a, A3b, A3c, C1b, C2a, C2b) | `calibration\stack-1797537845280-115392`, `…37924648…`, `…38113040…`, `…46256197…`, `…46628677…`, `…46774287…` | 0 each | |

The pass's proof plane (`stack-1797538955092-115392`, 4 RAWs, named by `stored_raws` at 12:22) was deleted by the
product before it could be kept (proof planes are removed after their check). Candidates 17, 18 and 18's second cut
remain copied in `C:\strehl-scratch\impl\rig-day10\` (about 0.4 GB) until the merge.

| Folder (`caps\day10\`) | RAWs | Bytes (every file) |
| --- | --- | --- |
| `stack-1797539142451-115392` (B1) | 64 | 1 941 921 986 |
| `stack-1797540981576-115392` (B2) | 64 | 1 991 973 500 |
| `stack-1797541913614-115392` (B3) | 64 | 1 992 289 932 |
| `stack-1797542845536-115392` (B4) | 64 | 1 993 890 032 |
| `stack-1797543597643-115392` (B5) | 560 | 17 446 641 958 |
| `stack-1797544874471-115392` (B6) | 64 | 1 994 005 335 |
| `calibration\stack-1797538211272-115392` (A5's survey) | 225 | 6 961 601 400 |
| `calibration\stack-1797537845280-115392` (A3a's stopped test pair) | 0 | 10 353 |
| `calibration\stack-1797537924648-115392` (A3b's) | 0 | 10 352 |
| `calibration\stack-1797538113040-115392` (A3c's) | 0 | 10 353 |
| `calibration\stack-1797546256197-115392` (C1b's) | 0 | 10 099 |
| `calibration\stack-1797546628677-115392` (C2a's) | 0 | 10 100 |
| `calibration\stack-1797546774287-115392` (C2b's) | 0 | 10 100 |

34 322 385 500 bytes in all (MEASURED at 14:45, listing every file).

## After the session: the root's questions (from the logs; no rig time)

1. **What differed between the launches that lost the hold (A2, A3a) and those that kept it.** Every test desktop
   of the day was started by the same command (`launch.py S --scratch-local C:\strehl-scratch\impl\rig-day10\local
   --exe <copy>`) on the same scratch Capture settings, copied once at 12:00 (the owner's `capture.json`,
   `holds.json` and lens memory, unchanged after): the hold program was configured the same way for every launch.
   What differed, MEASURED from the drivers' lines and `d3log.txt`:
   - A2's desktop (pid 93252) alone ran with `STREHL_SWEEP_EXTEND=off`. It was started at about 12:01:0x, the
     second desktop of the session (the first, pid 84724, ran 12:00:4x to 12:01:0x and took no part); the pass started
     12:01:12. No hold row appeared at any time in A2 (12:01:12 to 12:02:29), not even a failed one.
   - A3a's desktop (first cut, no variable) was started at about 12:02:39; the pass at 12:02:48. The row appeared only
     at 12:03:30, as `failed` "the desktop did not answer in time".
   - The camera had been connected once, at 12:00:55, before both; it stayed connected through block A.
   - In A2, A3a and A3b the lens was moved to the start position by the driver **after** the desktop had connected
     and just before the pass (62,000; 62,000; 60,400). A3b's desktop was then about 90 s old and its hold was
     applied at once. In block C the lens was moved **before** the desktop started, and every hold was applied at
     once, also 0.9 s after the desktop's start.
   - So the two losses share: a desktop under about 10 s old at the pass start and a lens moved after it connected.
     Block C's six runs had the first without the second and all held. Which of the two matters is not shown
     (ARGUED; not tested).
2. **C2b's low end** ([cal-C2b.json](rig-night/results/day10/cal-C2b.json), `sweep.kept_by_position`): 3 kept tiles
   at 55,434, then none at 55,621, 55,808 and 55,995, 1 at 56,183, 7 at 56,370 and more above. The isolated 3 tiles
   at 55,434 carried the range down to 55,477; C2a, the same window, had 0 there (its first tiles at 55,995 and
   56,370). What the 3 tiles showed is not in the data (no image of them). MEASURED.
3. **C1a, "The lens did not reach its position"** ([C1a.log](rig-night/results/day10/C1a.log), `d3log.txt`):
   desktop started 14:20:12.8; `calibrate` sent at 14:20:13.69 (0.88 s after); stage `sweep` at 14:20:13.88; the hold
   applied (`held_at` 14:20:13, the program's `hold` at 14:20:19, row `held` at 14:20:21); **the host read "Focus
   settled" at 62,000 throughout and logged no move from 14:20:13 to 14:20:58**; the pass `failed` at 14:20:53.8
   ("The lens did not reach its position", 40.1 s after its start); the stand released at 14:20:57 (Heat 21 at
   14:21:00). C1b, the same build 61 s after its desktop's start, swept normally.
4. **The host's camera power-off timing out at the session's end** (second session in a row). Today: disconnect
   sent about 14:38:2x; `d3log` 14:38:30 "phase=disconnected conn=False cam=True"; the host's `power camera off`
   then waited 120 s and timed out: `RuntimeError('Timed out', {'phase': 'disconnected', 'busy': False, 'connected':
   False, 'message': 'Disconnected', 'power': {... 'camera': {... 'on': True ...}}})`; the plug was cut directly
   (14:39:2x) and read off, 0 W (14:39:34). Night 9: `d3log` 06:13:11 "phase=disconnected conn=False cam=True", the
   same timeout in `d8end.py`'s line (`camera_host_error`), the plug cut directly (`d3log` 06:15:13 "PLUGS
   camera/light [False, False]"). Both times the power-off was asked after the disconnect; the lamp's went through.
   Not looked into further.
5. **The stacks** in `caps\day10` with RAW counts and bytes: the table above.
