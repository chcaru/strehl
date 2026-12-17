# Lane rig, night 9 (2026-12-17, from 02:05): tiled capture step 0 and the kept hold's remaining steps

Brief: [briefs/rig-night9.md](briefs/rig-night9.md) and the root's rulings (22:30, 22:35) and go (about 02:05):
block 4 (tiled capture step 0) runs, with a longer night; holds after the two picture stacks; no hold starts after
06:10; restored and read back by 06:50. Procedure: [rig-handover.md](rig-handover.md). Ledger row
`frontier-impl-rig-night9-2026-12-17`.

The owner's words (about 02:00, through the root): "weevil close up is loaded. you can do any other tests you need
tonight btw -- no need to wait for another night unless there's a good reason."

Worktree `C:\strehl-scratch\impl\wt\rig-night9` (`impl/rig-night9`). Scratch `C:\strehl-scratch\impl\rig-night9\s`,
captures `C:\strehl-scratch\impl\rig\caps\night9\`. Small results in
[rig-night/results/night9/](rig-night/results/night9/). New scripts: `d9watch.py` (the long hold's D: and
temperature watchdog); `d8arm.py` takes an arm's `shots`.

## Part 0: as found and safety (02:05 to 02:28)

All MEASURED, read from the devices.
- **02:07:** `idle.ps1` gave `idle_s=217 wow=0 cpu_load=2`. Only the owner's receiver (pid 32716) among Strehl
  processes: **the owner's window was closed.** No quiet flag, no GPU lock. C: 188 GB free, D: 56 GB.
- **Host** ed5946aafd4a (MainPID 91147, unchanged since 12-16 05:10): disconnected; the Heating entry with
  `desktop_connected: false` (**nothing of the owner's held the host**); holds active [], alerts []. Its plan: Start
  23850, End 25206 (`start_set`/`end_set` false), step 8, the ladder (every 2, 1/20 s, reactive 1/200 s), subject
  22642, error correction 2, managed power on: day 8's restore, unchanged. So tonight's restore target (tonight's
  `found.json`) is that.
- Camera plug off, lamp plug off, 0 W. **Thermostat Heat 21, furnace idle, indoor 21 C.**
- **Hashes** (backed up to `C:\strehl-scratch\impl\rig-night9\backup-owner\`): `capture.json` `71d24ac36f880444…`,
  `capture-lens-memory.json` `6bd1cfe95685d383…`, `holds.json` `77ad0fba61a94369…`, `optical-cutoffs.json`
  `e5fb843603eee9d1…`, `optical-restore-choices.json` `c67b6a05ea3015dd…` (all as on day 8). The owner's listing
  (1 249 files with SHA-256) in `owner-before.tsv`; D: 156 entries. The Pi's `holds.json` (`886447b0698d0119…`)
  copied to `/root/holds.json.owner-before-night9`.
- **Candidate 17** copied from `C:\strehl-scratch\impl\integration\c17\package` to
  `C:\strehl-scratch\impl\rig-night9\c17\`: `Strehl.exe` `a94879163404c3c9…acb00` and `strehl-cli.exe`
  `80cdec7490dcde60…50f1`, **equal to the root's** (desktop-fc8611a18cf28ab6). Candidate 16 copied from the
  installed folder to `...\c16\` (`Strehl.exe` `86dd48a3…`), for a repeat.
- **Dead-man** `deadman2.py watch 360 07:00`, pid 107784, armed 02:08:29, before any plug. Loggers: thermostat (pid
  89700), transitions (pid 111340).

### Step 8: the host's test binary on the Pi (02:09 to 02:27)

`linux/pi_tests.py C:\strehl-scratch\impl\rig-night9\pibins night9` (the binary built from main 24bbccdf8,
`strehl_capture-df01e70b51f6f1cb` `3900b36d…6a0e`, `hold-fixture` `c09a6f47…d023`; `results/night9/guard-test.txt`).
Camera off, no capture. Record `linux/pi-tests-night9.json`, copied to `results/night9/`.

| Run | Exit | Result |
| --- | --- | --- |
| parallel (4 threads, `nice -n 19`) | 0 | **297 passed, 0 failed, 0 ignored** (247.6 s) |
| `--test-threads=1` | timeout | **not finished** within the runner's 900 s limit ("running 297 tests"; no failure printed) |

The test folder was deleted and its absence confirmed; no process left. The host's PID and start time unchanged.
The host's folders' listing differed only in `/var/lib/strehl-capture/holds/watchdog.heartbeat` (the host's own
watchdog, every minute). **Step 8: pass in part** (parallel); the serial run needs a longer limit than 900 s for 297
tests on the Pi (the linux lane's 179 took 197.5 s). Not repeated: no time on this night.

## Part 1: what the owner set, and the calibration (02:28 to 02:39)

- **Test desktop S** (candidate 17, pid 101856) through `launch.py S --scratch-local ... --exe <c17 copy>`.
- **Camera** powered through the host 02:28:07, connected 02:28:16. **Exposure as found: ISO 100, 1 s (655370), f/8,
  four-shot.** The host's message: "lens returned to 25206 (it woke at 47371)": **the lens stood at 47371 as the
  owner left it**; the host moved it to its last plan position on connecting. Lamp lit 02:28:16.
- **Live view at 47371** (lens put back there, an offscreen screenshot of a c17 capture window on scratch
  settings, no exposure): [results/night9/liveview-47371.png](rig-night/results/night9/liveview-47371.png). The
  frame is filled by the weevil's green body, **out of focus** at that position.
- **Calibration, as the owner runs it** (`search_whole_travel`, 02:28:37): **failed** at 02:31:04: "The subject is
  still in focus at the sweep's far end, 59,918: move the lens past it and calibrate again". Search: "near 59,918
  … 90 tiles sharpest there"; live sweep in focus 56,400 to 59,816. It took the Heating hold as a stand at
  02:28:37.8 (as on day 8).
- `calibrate` with the lens at 60400 (02:31:23): failed the same at 60,400 (in focus 56,225 to 60,153). With the lens
  at 62000 (02:32:53): failed at 60,487 (in focus 56,298 to 60,157). **The sweep's window ends at 60,487 whatever
  the lens position** (window 54,487 to 60,487; the travel's end is 63,487), so the pass cannot finish for a
  subject whose sharp detail reaches about 60,150 to 60,300. A fact about the product at this end of the travel.
- **The step:** `calibrate_step` with the marks at 56100 and 60400 (02:34:36 to 02:38:13; 25 single RAWs, deleted
  by the product): "Detail stays sharp over about 121 focus units; this run's step of 32 suits it (suggested 17)".
  **Step 17**, width 121.0 units. Kept in `results/night9/calibration-step.json`.
- **Image scale:** not measured here (no render tonight). The positions for the analysis lane: night 7's F1 had the
  weevil in focus at 24082 to 24982 (W 23.1, sharp width 57.5); tonight's subject is in focus at about 56225 to
  60153 with a sharp width of 121 units.
- The calibration's stand released by hand at 02:39:10 (Heat 21 read back; the furnace ran at once, indoor 21 C).
  Stand time 10.5 min.

## Part 2: tiled capture step 0 (02:45 to 03:49)

Both stacks under one hold, through test desktop S (candidate 17), Start by `start_capture`, managed power off (the
camera on since 02:28, the lamp since 02:28:16), error correction 2, f/8, ISO 100. **Exposure by hand** (the brief
and the scoping, section 4.1), not the calibration's. Every frame kept. Not rendered or analysed here: a separate
lane does that. Driver `d8arm.py` (with `shots` per arm); plans in `results/night9/arms.json`.

| Stack | Planes, positions | Exposure | Hold | First exposure | Last group | RAWs, GB | Folder (`caps\night9\`) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **Tile** (four-shot) | 120, **58197 to 60220 at step 17** (the product's step) | **2.5 s** (1638410); highlight groups every 2 at **1/8 s** (65544) with a reactive **1/80 s** (65616) | fresh: Start 02:45:12, hold-on 02:45:13.3 (the hold program read Heat 15 at 02:45:18), `holds_settled` 03:00:20 | 03:00:23 (lamp on 32 min) | 03:35:46 | 960, 29.83 | `stack-1797504313105-91147` |
| **Single-shot arm** | 41, **59404 to 60084 at step 17** (the tile's planes 72 to 112, around the sweep's busiest area at 59737) | **10 s** (6553610), one shot; groups every 2 at **0.5 s** (327690) with a reactive **1/20 s** (65556) | the tile's kept hold: Start 03:38:5x, `hold_applied` 03:38:57 `adopted`, `kept_from_stack`, `settle_left_s: 0` | 03:39:01 | 03:48:53 | 83, 3.07 | `stack-1797507535283-91147` |

MEASURED from the drivers' lines (`results/night9/TILE.log`, `ARM.log`) and the capture journals
(`journal-TILE.json`, `journal-ARM.json`). Both "Complete", **no retakes**.

- **Depth covered and left out.** The live sweeps put the subject in focus from about 56225 to 60153 (Part 1). The
  tile covers 58197 to 60220 from its top (the near-focus end, higher numbers; the travel's labels name 63487 "far"
  but the lens focuses nearer as the number rises, as night 7's 1x subject at about 24000 against tonight's close-up
  at 56000 to 60000 shows: ARGUED). **Left out: about 56225 to 58180** (about 116 planes at step 17), by the disk
  cap: the plan's own estimate for 150 planes was 48.2 GB against the 40 GB allowed on D:, so 120 planes (estimate
  38.6 GB, 37 min). **The tile actually stored 29.8 GB** (31 MB a RAW), so about 150 planes would have fitted D:,
  and about 180 the hold's time (DERIVED); not known before the stack.
- **The arm's planes** are on the tile's grid (planes 72 to 112 of the tile), so each single-shot plane has a
  four-shot plane at the same lens position.
- **The hold:** on from 02:45:13 to the close at 03:49:12 (64 min). It held through both stacks; the cap was 04:15:13.
  The step used: 17, from `calibrate_step` (width 121 units).
- **Indoor temperature** (the thermostat, every 15 min in the hold): 21 C at 02:45, 21 at 03:00, 21 at 03:15, 20.5
  at 03:30, 20 at 03:45 and 03:49. Never under 18.5 C. D: free: 59.6 GB before, 30 GB at the tile's end (DERIVED from
  the watchdog's 39.4 GB at 03:24), 56 GB after the moves.
- **The watchdog** (`d9watch.py`, pid 33464) watched D: and the indoor reading every 10 s; it never acted.
- **What the analysis lane needs** is in this record and in `results/night9/`: the two stack folders above; the
  calibration (`calibration-step.json`; the failed passes' sweeps in Part 1); the exposure and step used (this
  table); the lens positions (as found 47371, the stacks' positions); the live-view screenshot
  (`liveview-47371.png`, taken at the owner's position, out of focus there); the indoor temperatures and hold times
  (above, `thermostat.jsonl`). For the 1x reference: night 7's F1 and F2 (kept by the root).

## Part 3: C7 part (a), the time between shots as today (04:09 to 04:11, in H3's kept time)

`rig-night/d9c7.py 59464`: survey runs (no hold taken), one focus position 59464, f/8, ISO 100, four-shot, lamp on,
6 groups a shutter, one run each, moved off D: as each ended. Read from the capture journals (`results/night9/c7a.json`).
The kept row read the same (held, `kept_until` unchanged) before, during and after the three runs: **a survey run
does not take a kept hold** (MEASURED, rows read every 3 s).

| Shutter | Groups | Period between groups (median) | Capture intent to buffered | Overhead a group (period - 4 x shutter) | First object ready after intent | Gap between objects | Gap - shutter |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0.1 s | 6 | 4.260 s | 4.143 s | **3.86 s** | 1.405 s | 0.706 s | **0.61 s** |
| 0.4 s | 6 | 4.779 s | 4.661 s | **3.18 s** | 1.695 s | 0.896 s | **0.50 s** |
| 1 s | 6 | 7.128 s | 7.013 s | **3.13 s** | 2.358 s | 1.496 s | **0.50 s** |

MEASURED. Folders `caps\night9\stack-1797509336572-91147` (0.1 s), `…09366304…` (0.4 s), `…09400001…` (1 s), 24 RAWs
each. Positive control: the 1 s overhead, 3.13 s a group, is inside the frontier's 3.0 to 3.2 s (`results-cadence.json`).

What these are: the "gap between objects" is the difference of the bridge's per-object ready times (each file's
`seconds` in the `capture_buffered` reply). It holds one exposure and one file's hand-over together; the two are not
separable from the journal. So "gap - shutter" is the camera's time between shots plus a file's transfer, not the
transfer alone (C7 (c) is not run: it needs bridge code). The first object is ready 1.3 to 1.4 s after the intent
beyond its exposure (arming, the first exposure's end, its transfer). At 0.1 s the group is slower than at 0.4 s by
overhead, as the frontier found.

**Not run:** (b), the camera's lossless compressed RAW. Every RAW the host takes goes to the owner's receiver and
`D:\StrehlCaptures`, and no frame of a changed type may go there (the root's ruling); the camera's RAW type was not
changed (it reads `uncompressed` in every reply). What (b) needs: a way to keep lab frames away from the owner's
receiver. **(c)** not run (bridge code).

## Part 4: the kept hold's steps (from 03:49)

"Thermostat" is the appliance (`thermolog.py` and reads at each event); "row" is the host's `holds.active[]` entry;
"journal" the run's `events.jsonl`. Short stacks: 8 planes, 59404 to 59523 at step 17, 1 s, f/8, ISO 100,
four-shot, the owner's ladder (every 2 at 1/20 s, reactive 1/200 s), managed power off. The test desktop is
candidate 17 from its scratch copy, started again after each close (`launch.py ... --exe`); every start was
confirmed by `desktop_connected` and a new process id. Close and watch: `rig-night/d9close.py` (the headless
`shutdown`, which takes the same give-back path as the window's close: `hold-close.md` section 2; the host's rows
read every 0.5 s for 30 s, the process's exit, the thermostat every 5 s); logs `results/night9/*close.log`.

| Step | Result | Evidence (times local) |
| --- | --- | --- |
| **H2: c17 clean close in the kept time** | **pass** | On the arm's kept hold (kept to 04:03:53). Closed at 03:49:08.47. Row `releasing` at +5.95 s, **`released`, `ended: by_hand` at +6.46 s**; the process gone at +7.47 s; the hold program's `release` read back Heat 21 at 03:49:12.4 (+4.0 s); this lane's read Heat 21 at +8.84 s. **No alert** then or in the 60 s after. The desktop's log: "hold close: Heating: given back; the host has it". The night's long hold: 02:45:13 to 03:49:12, 64 min; indoor 21 C at the start, 20 C at the end. |
| **H3: the next stack unmarked, full settle, kept** | **pass** | H3 Start 03:51:52 (indoor 21 C), fresh hold 03:51:53.3 (the program's `hold` at 03:51:59: Heat 15); journal: `hold_applied` 03:52:00 without `adopted`, **no `hold_marked`**, `holds_settled` 04:07:00 (**900 s**), `hold_kept` 04:08:38. No alert. |
| **H3: close 0.4 s after the kept time ends (the review's H2)** | **pass** | Kept to 04:23:38.19; closed at 04:23:38.615 (**+0.42 s**). Row `releasing` at once (the host's own release), **`released`, `ended: between_stacks` at +5.62 s**; process gone at +6.13 s; **one release** in the hold program's log (04:23:42.8, Heat 21 read back); this lane's read Heat 21 at +9.4 s. No alert. The desktop's log: "hold close: a release under way: given back; the host has it". Hold 03:51:53 to 04:23:42, 32 min; indoor 21 C to 20.5 C. |

| **H3's close, its aftermath** | **pass** | The next stack (S10a, Start 04:25:51, indoor 20 C): fresh hold 04:25:52.5; journal `hold_applied` 04:25:59 without `adopted`, **no `hold_marked`**, `holds_settled` 04:40:59 (900 s), `hold_kept` 04:42:37 (kept to 04:57:37.8). |
| **10: a Start in the last minute of the kept time** | **pass** | S10b Start 04:57:00, **37.8 s before `kept_until`** (`rig-night/d9s10.py`). Row `taken_by_start: true` at once; journal `hold_applied` 04:57:03 with **`adopted: true`, `kept_from_stack: true`, `settle_left_s: 0`**, `holds_settled` the same second; the hold program ran `check` only; no refusal, no settle; first plane at once; `hold_kept` 04:58:42 (kept to 05:13:42). |
| **14: the phone page's Release now** | **pass** | On S10b's kept row. The phone page's button sends `hold_release_now` with the hold's name (`web/app.js`, read from the host itself on day 8, `dbf8af7397c5594f…`, equal to main's); sent so at 04:58:46. Row `releasing` at +1.6 s, **`released`, `ended: by_hand`** by +17.9 s (the reads between were 11 s apart); the hold program's `release` read back Heat 21 at 04:58:50.2 (+4.2 s); this lane's read Heat 21 at 04:58:52 (+6 s). No alert in any read. The page's words for the kept row, from that script: "Heating held for the next stack until HH:MM; a Start before then waits no settle. A shut-down of the PC that runs it waits (up to its time limit) until it is given back; a sleep may finish that only when the PC wakes; a power cut leaves it held until that PC starts again: press Release now and wait until it reads released before you switch off" (VERIFIED by reading; the page was not rendered). Hold 04:25:52 to 04:58:50, 33 min; indoor 20 C to 20 C. |
| **13, second half: the host restarted in the kept time** | **pass**, and the camera faulted after it | Stack H4: Start 05:00:59 (indoor 20 C), fresh hold 05:01:00.5, `hold_kept` 05:17:47 (kept to 05:32:47). `systemctl restart strehl-capture` at 05:17:58.6 (`rig-night/d9restart.py`; exit 0; the host's MainPID 91147 became 115392). The host answered at +1.1 s, disconnected, with no row and the alert **"Heating: this host restarted while a desktop held it, so its state is unknown. That desktop is asked to report it put Heating back; check it by hand, or dismiss this."** The desktop's release: the hold program's `release` read back Heat 21 at 05:18:03.1; this lane's read Heat 21 at +4.0 s (05:18:02.6). **The alert cleared by 05:18:16** (the desktop reported). The desktop's words carried the same alert, then nothing. Hold 05:01:00 to 05:18:03, 17 min. **After the restart the camera faulted** on reconnecting: "The camera is not answering. Switch it off and on by hand, then reconnect. USB write failed: -7, 0 bytes" (05:19 to 05:22; plug on at 3.9 W). Its power was cut through the host and read off at the plug (05:22:31), switched on again and connected at 05:22:49 ("lens returned to 59523 (it woke at 46426)"). **The owner's plan re-sent** with `day2.settings()` at 05:23:00 and read back equal. |
| **The stack after the restart** | unmarked | H5's stack (below) had no `hold_marked`: the restart left nothing that marks the next hold. |
| **H5: the control, `STREHL_HOLD_CLOSE=off`** | **pass** (the old behaviour shown) | The test desktop started from a shell with `STREHL_HOLD_CLOSE=off` (pid 104736; not set for any other start). The camera, power-cycled at 05:22, warmed first (Start 05:23:20, warm-up to 05:36:25), then the fresh hold 05:36:25 (the program's `hold` at 05:36:30), `holds_settled` 05:51:32, `hold_kept` 05:53:09. The first `shutdown` (05:53:21) returned exit 1 and did nothing: the row stayed `held`, the thermostat Heat 15, the process ran on (a refused request, not looked into). The second, at 05:55:03, was accepted: process gone by 05:55:10; the watchdog helper's release read back Heat 21 at 05:55:09.7; this lane's read Heat 21 at 05:55:12; **row `held`, then `unknown` from 05:55:17**; **no "hold close" line** in the desktop's log. At the next Start (H6, 05:56:09) **the lost-desktop alert** stood: "Heating: the desktop that applied it was lost, so its state is unknown. That desktop puts it back on its own (its watchdog, or 30 s after losing this host)…". Hold 05:36:25 to 05:55:09, 19 min. |
| **H6: the clearing stack** | **pass** | Test desktop started again without the variable (pid 108344). H6 Start 05:56:08 (indoor 21 C; the last hold, before 06:10), fresh hold 05:56:09.2 with the alert standing; journal `hold_applied` 05:56:16, **`hold_marked` from plane 1, `over_unsettled`**, `holds_settled` 06:11:16, **`hold_released`, `ended: capture_end`** (06:12:56). After it: **alerts []**, no row: the host left unmarked. Hold 05:56:09 to 06:12:56, 17 min. |
| **7: the cap** | **not run** | It needs one hold of 90 minutes (stacks chained by step 10 until one crosses the cap) and did not fit beside the rest; changing `max_minutes` on the Pi is outside what may be changed (the root's ruling of 22:30). |
| **8: the host's test binary on the Pi** | **pass in part** | Part 0: parallel 297 passed, 0 failed; serial not finished within the runner's 900 s. |

**One more fact about the test desktop's `shutdown`:** twice tonight (05:53:21 and 06:13:09) the first `shutdown`
returned exit 1 and the desktop ran on; a second was accepted 1 min 42 s later (05:55:03) and about 2 min 10 s later
(06:15:2x). The close tests above count from the accepted one.
- The first was H5's close (c17 with `STREHL_HOLD_CLOSE=off`): H5's kept hold standing (kept to 06:08:09), no capture
  or settle running; the stack had ended at 05:53:09 and its run was moved off D: (`adopt`) just before the call. The
  second was the restore's close (c17, no variable): no hold (H6's released at 06:12:56), alerts []; the restore's
  plan, focus, mark and exposure commands had run up to 06:13:08, one second before it.
- **The helper's text was not kept**: `d9close.py` and `d8end.py` stored only its exit code. The desktop's own log
  (`desk\S.json.log`, no clock times) has no line about either call. Day 8's four closes by `shutdown` (candidate
  16) each returned exit 0 at the first call (`results/day8/S17.log`, `S16e2.log`, `S12.log` and `d8end`'s line);
  tonight's H2 and H3 closes too.
- **ARGUED, not shown:** the control helper's own refusal of a request bound to a workspace revision that changed
  between its snapshot and the call ("one fresh snapshot, one revision-bound request, never retried",
  `docs/desktop-control.md`); day 8 saw that refusal word for word on a capture command right after a stack ended
  ("Workspace changed; read a fresh snapshot and reconsider the command", day 8 at 14:06, noted in
  `rig-night/d8arm.py`, `dcmd`). The first refusal came with the close fix switched off, so the new close code was
  not in its path.

**Heating off tonight** (the hold program's `hold` to its `release`, MEASURED from `d3log.txt`): the calibration's
stand 10.5 min (02:28:38 to 02:39:10); the long hold 64 min (02:45:13 to 03:49:12); H3 32 min; step 10 and 14 33 min;
step 13 17 min; H5 19 min; H6 17 min. **About 192 min in seven holds.** Indoor 20 to 21.5 C all night (the
thermostat, every 30 s): never under 20 C, so no hold was delayed for temperature.

## Part 5: restore and read-back (06:13 to 06:16)

`rig-night/d8end.py` from 06:13:06, then reads by hand. All MEASURED from the devices.
- No hold held, alerts [] (06:13:06).
- **The owner's plan** sent with `day2.settings()` and read back equal at 06:13:08: Start 23850, End 25206, step 8,
  settle/approach/timeout 500/128/120, the ladder (every 2, 1/20 s, reactive 1/200 s), subject 22642, error correction
  on (2), **managed power on**. As found tonight (day 8's restore; the owner had not changed it while framing).
- **The camera's exposure as found, ISO 100, 1 s (655370), f/8, four-shot**, set and read back (06:13:08); its last
  capture, H6's, was at 1 s. **The camera stays physically where the owner put it**; the lens was left at 59523
  (as found it stood at 47371; the host moves it to its plan's position at every connect).
- Test desktop closed (the second `shutdown`, 06:15:2x; process gone). Only the owner's receiver (pid 32716) among
  Strehl processes.
- Disconnect; lamp off through the host; the host's camera power-off timed out, so **both plugs cut directly:
  camera plug off 0 W, lamp plug off 0 W** (06:15:0x, read again 06:15:38).
- **Thermostat Heat 21** read from the appliance (06:15:17, 06:15:38), the furnace running on its own call, indoor
  21 C.
- **Holds:** host disconnected, active [], alerts []; `%LOCALAPPDATA%\Strehl\holds` empty; **the Pi's `holds.json`
  byte-equal** (`filecmp` True, `886447b0698d0119…`).
- **The owner's files** (06:15:3x): the five equal by SHA-256 (`Get-FileHash`); the full listing (1 249 files)
  equal except `hold-programs\heating-hold.log` (the hold program's own log) and the receiver's `receiver.runs.json`
  and `receiver.stored-sizes.json` (today's runs registered, as on day 8). **D: equal to as found** (156 entries):
  every run moved off.
- **Stopped, all mine:** the watchdog (pid 33464), the thermostat and transition loggers (STOP files, 06:15:2x), then
  the dead-man (pid 107784) at 06:15:4x after the read-back (it never fired). The session backups and the scratch
  copies of the owner's settings deleted at 06:15:50. The process `batch.py queue1.txt` (pid 97748) running at 06:15
  is not this lane's; left alone.

## Captures (`C:\strehl-scratch\impl\rig\caps\night9\`, every frame kept)

| Run | Folder | RAWs | GB |
| --- | --- | --- | --- |
| **Tile** (step 0, four-shot) | `stack-1797504313105-91147` | 960 | 29.83 |
| **Single-shot arm** | `stack-1797507535283-91147` | 83 | 3.07 |
| C7 (a) 0.1 s, 0.4 s, 1 s | `stack-1797509336572-91147`, `…09366304-91147`, `…09400001-91147` | 24 each | 0.62, 0.72, 0.80 |
| Hold stacks H3, S10a, S10b, H4, H5, H6 | `stack-1797508313192-91147`, `…10352397-91147`, `…12221329-91147`, `…12460394-91147`, `stack-1797513801558-115392`, `…15769001-115392` | 64 each | 1.79 to 1.83 each |

43 GB in all. C: 134 GB free at 06:15. Copies of the two candidates' packages (c17, c16) and the Pi test binaries
remain in `C:\strehl-scratch\impl\rig-night9\` (about 0.3 GB) until the merge.
