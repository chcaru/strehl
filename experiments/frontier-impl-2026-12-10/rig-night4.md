# Lane rig, night 4 (2026-12-13, from 02:24): candidate 7, the hold recheck, the smear test, item 4

Brief: [briefs/rig-day3.md](briefs/rig-day3.md) (main 329bda483), Parts 0 to 4, with the root's changes of 02:23.
Owner's word: "yeah" (about 11:40 on 12-12) to "Run the 30-minute smear test on the rig tonight after 02:30, with the
beetle left on the stage as it is?", and "sure" to deploying the hold fix to the Pi and the PC. The beetle was not
touched. Worktree `C:\strehl-scratch\impl\wt\rig-day2` (`impl/rig-day2`); scripts are in [rig-night/](rig-night/); the
scratch is `C:\strehl-scratch\impl\rig-night4\s`. Labels: MEASURED, VERIFIED, DERIVED, ARGUED.

## Part 0: as found (02:24, reads only) and safety

- Camera plug off, lamp plug off. **Thermostat Heat, 21 C, idle**, indoor 21 C (02:24:43).
- **Camera** at the first connect (02:27:32): **ISO 100, 1/4 s (65540), f/8, four-shot**. Note: day 3 left it at
  ISO 800; it read ISO 100 tonight.
- **Host** 2636d0d309ab (MainPID 21769), idle, disconnected. The owner's settings: marks 55760 / 56780, step 8, ladder,
  subject 22642, error correction 2, managed power, Heating hold.
  - It also listed day 3's last standing record as `released` (`ended: by_hand`). That is not a hold.
- **PC:** only the owner's receiver (pid 19672, `desktop-2293450d9d4ed076`) and the hold reviewer's rule run (python
  52016 with a demo host 79048). No Wow.exe. Quiet flag set by the root.
- **Hashes of the owner's files**, backed up to `C:\strehl-scratch\impl\rig-night4\backup-owner\`:

  | File | SHA-256 |
  | --- | --- |
  | `capture.json` | `71d24ac36f880444…` |
  | `capture-lens-memory.json` | `f2441b35b775d9b5…` |
  | `holds.json` | `77ad0fba61a94369…` |
  | the restoration fits store `optical-cutoffs.json` | `e5fb843603eee9d1…` |
  | `optical-restore-choices.json` | `c67b6a05ea3015dd…` |

  The hold programs' folder is backed up too. The Pi's `holds.json` (`050c5914d99f5aee…`) is copied to
  `/root/holds.json.owner-before-night4`.
- **Dead-man:** pid 85252, stale 360 s, deadline 06:45, armed 02:24:51, before anything was powered. Its end state is
  the one of night 3: thermostat to Heat (21), the owner's settings, lamp and camera off through the host and then by
  the plugs directly, a final read.
- **Thermostat logger** (`thermolog.py`): pid 49116, a read every 30 s into `thermostat.jsonl`. **Transition logger**
  (`d3log.py`): pid 76604, from 02:28.

## Part 1: candidate 7 installed (VERIFIED)

- **Pi** (02:26): `c7\pi\` checked against its `SHA256SUMS.txt` (all OK).
  - **The first install was refused**: "holds are applied: release them first". The host listed only day 3's leftover
    standing record, already `released`. `pi-install.py` refuses on any entry of `holds.active`, released or not
    (line 165), and only a new stand removes such a record.
  - With the camera off and nothing held, I restarted the idle host (`systemctl restart strehl-capture`, 02:26:3x).
    The list read empty, the startup sweep empty, the thermostat Heat 21.
  - Then `deploy-pi.py install` (c7's own copy): host 2636d0d309ab -> **dd3dceab09f3**, bridge fa00af42953c
    unchanged, hold watchdog timer installed and active. Backup `/root/strehl-before-deploy-1797157601`. ok,
    heartbeat live (MainPID 33580).
- **PC** (02:27):
  - Payload matched `desktop-package.json` (0 mismatches). Rollback copy `Strehl-backup-20261213-pre-c7`
    (`desktop-2293450d9d4ed076`).
  - Receiver stopped by its script, files copied, installed files match the manifest. Install reads
    **`desktop-fcd97557e3ccd700`** (`strehl-cli --version` agrees).
  - Receiver restarted with the same config: **pid 76964**, status ok.
  - The receiver's `strehl-raw-archive.exe` was left as installed (`1d10f8e3…`, built from the same codec source;
    candidate 7 lists its own build `aab57bf8…` as unchanged).
- **First connect** (02:27:25): ready in 8 s. **The Pi reached the new receiver**: a smoke group of 4 RAWs at the
  camera's found exposure arrived ("RAW verified and saved on PC", `host-pc`). The stack
  (`D:\StrehlCaptures\stack-1797157652871-33580`, started 02:27:32 this session) was deleted by its exact id.
  The owner's settings were sent again (the restarted host had lost them).

## Part 2, item 1 recheck: **pass** (MEASURED; `d3log.txt`, `thermostat.jsonl`)

Test desktops A, B and C on scratch Capture settings, with a copy of the owner's `holds.json` naming his
`heating-hold.py`. Test plan 55760..55784 (4 planes), the camera's found exposure (ISO 100, 1/4 s, f/8).

| Time | Step | Host | Heater |
| --- | --- | --- | --- |
| 02:29:06 | Desktop A stands Heating | `held`, standing | found Heat 21, read back **Heat 15** |
| 02:29:19 | A closed (graceful) | `unknown`, `desktop_lost` | A ran its release: **Heat 21** (02:29:41) |
| 02:30:1x | Desktop B launched | B shows "Heating: its desktop was lost, state unknown" | |
| 02:30:29 | **B stands Heating over the lost standing hold** | **`held`, a new record (B)**. Plus a notice: "Heating: the desktop that applied it was lost, so its state is unknown … This clears when that desktop reports it released, or when you dismiss it." | found Heat 21, read back **Heat 15** (02:30:39) |
| 02:41:13 | **Start over B's healthy standing hold** (warm camera; host API, keep_power_on) | taken over; `hold_applied` +12.0 s; `hold_marked` from plane 1, reason `over_unsettled` | stays Heat 15 |
| | | **first shot +15.1 s** after Start; the lamp's 10 s warm-up is in that | |
| 02:41:56 | 4 planes, released at the end; the A notice cleared too | alerts [] | **Heat 21** (02:42:10) |
| 02:42:27 | B stands again; desktop C launched (same folder) | `held` (B) | Heat 15 (02:42:34) |
| 02:42:43.0 | **B killed** (`taskkill /F`) | | B's watchdog released 02:42:46: **Heat 21** |
| 02:42:44.0 | **Start, 1.0 s after the kill** | accepted (0.03 s); **a fresh hold by C**: check 02:42:47-49, hold 02:42:53 (Heat 15); `hold_applied` +11.3 s; `hold_marked` from plane 1, `over_unsettled`; **settled 120 s**; first shot +134.5 s | Heat 15 |
| 02:45:41 | 4 planes, released at the end | alerts [] | **Heat 21**, furnace running (02:45:43) |

- **Stand over a lost standing hold:** the hold goes on again. No silent no-op and no dead-end notice: the day-3 gap
  is closed.
- **Start within 3 s of the holder's kill:** a fresh hold is applied and fully settled before the first frame. The
  journal's first `exposure_intent` is 7.5 s after `holds_settled`, so no plane was shot unheld.
- **Start over a healthy standing hold:** first shot 15.1 s after Start. The hold was confirmed at +12.0 s, and
  about 10 s of that is the lamp's warm-up (`warmup_seconds` 10), so the take-over costs about 2 s with this
  check (DERIVED).
- **The real check's answer time**, six runs of the owner's `heating-hold.py check` (a thermostat read only): 1.60,
  1.44, 1.65, 2.43, 1.60, 1.42 s. That is far from the hold's limits (the check's 20 s in the reviewer's record;
  `timeout_s` 60 in `holds.json`).
- **Every notice met is true and names a button that exists.** The only notice was "…its desktop was lost, so its
  state is unknown…", with Dismiss, which the desktop offers. It cleared by itself when the next stack released
  (alerts [] at 02:41:56 and 02:45:41). No refusal was met.
- Thermostat Heat 21 after each release. The item-1 stacks
  (`stack-1797158473132-33580`, `stack-1797158564015-33580`) were deleted from D: by id; their manifests and
  journals are kept in `caps\night4\item1-records\`.

## Part 3: what smears the frames (02:46 to 04:31)

**Set-up.**
- The beetle as on night 3, untouched: focus 62 739, f/8, ISO 100, 1 s, four-shot, the lamp on throughout from 02:48.
- Blocks are survey-kind runs of N groups at that one position (`rig-night/n4series.py`).
- The owner's Heating hold stood throughout (Heat 15, re-stood after each deliberate furnace run). It was stood by
  test desktop C. Thermostat read every 30 s (299 reads), and after every block.

**Instrument** (`rig-night/n4score.py`). The blur reviewer's absolute measure, his code imported unchanged
(`rb_measure.my_measure`, `rb_analyse` on impl/review-blur 4acb6d9f5):
- per frame, Qa = median over the four colour planes of sqrt((Y/Y_ref)/(X/X_ref)), on the reference's 16 tiles;
- smeared when Qa < 0.970;
- the direction is theta against the reference (90 = along the sensor's y);
- the in-group column is the reviewer's M (Qg < 0.978) in place of the lane's detector.

References:
- **n1**: night 3's still stack, the group at 62 743, the plane nearest 62 739.
- **block A**.
- **C7**: tonight's settled block, 24 min after a furnace stop, used once A proved shaken.

**The reference caveat** (MEASURED, a control run first). C7 scored against n1's planes from -36 to +36 units of
62 743 reads a median of **0.900 to 0.954**, best at +18 units. Every block of tonight, still or not, reads 0.90 to
0.94 against n1. The cause is a focus or scene offset since night 3 (ARGUED), not smear. So **n1 can say "much worse"
but not "still"**. The still verdict below is against C7, cross-checked by the in-group column.

**Live-view recorder.** `stillness_recorder.py live`, 20 s with the largest magnifier at the frame's centre, run before
every block and after the last of each series.
- **It never gave a reading.** Every run kept 1 of about 125 frames ("too few frames registered").
- By eye the frames are the elytron's setae, dim and partly out of focus (`live\A-before\`, `live\C1-before\` in the
  scratch), at 0.03 to 0.2 s spacing. So the estimator's quarter test rejects them.
- **It cannot tell still from shaken here** (MEASURED). Its frames are kept for an offline look.

**The blocks** (MEASURED; thermostat at the block's start; "furnace" = equipment state 1):

| Block | Start | Heater, furnace | Groups | Qa vs n1, median | Qa vs C7: median, share < 0.970, theta | In-group share | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A, baseline | 02:48 | Heat 15; furnace stopped about 02:46:4x (ran about 1 min after item 1's release) | 24 | **0.861** (all 96 under) | (reference) | 0.344 | **shaken** |
| C1 to C7, decay | 02:55 to 03:11 | Heat 15, idle | 8 each | 0.872, 0.917, 0.911, 0.923, 0.914, 0.912, 0.917 | C7 is the reference | 0.28, 0.13, 0.13, 0.06, 0.13, 0.13, 0.00 | recovers within about 12 min of the burner stop |
| A2, baseline | 03:16 | Heat 15, idle | 24 | 0.913 | **0.991**, 0.115, 75 | 0.083 | still |
| B0 (my load failed to start: a spin loop only) | 03:23 | idle | 24 | 0.912 | 0.990, 0.115 | 0.115 | still |
| **B, GPU render loop** (product stack, 42 s a render) | 03:31 | idle | 24 | 0.927 | **1.010**, 0.000 | 0.031 | **still**: PC load does not smear |
| A3, baseline after B | 03:39 | idle | 24 | 0.901 | 0.982, 0.375, 67 | 0.240 | borderline |
| **F-on 1** (Heat 23, burner on since 03:44:53) | 03:48 | **furnace running** | 8 | **0.373** | **0.397**, 1.000, 72 | 0.406 | **badly shaken** |
| F-off 1 to 7 (burner off 03:49:3x) | 03:51 to 04:07 | Heat 15, idle | 8 each | 0.886, 0.858, 0.856, 0.928, 0.924, 0.927, 0.936 | 0.970, 0.940, 0.938, **1.019**, 1.014, 1.019, 1.029 | 0.31, 0.41, 0.31, 0.16, 0.13, 0.00, 0.03 | shaken for about 8 min after the burner stops (worst at 5 to 8 min), still from about 10 min |
| D, lamp on 1 h 24 min | 04:11 | idle | 24 | 0.921 | 1.012, 0.052 | 0.167 | still |
| **F-on 2** (Heat 23 from 04:24:14; burner on since 04:22:35) | 04:25 | **furnace running** | 24 | **0.343** | **0.365**, 1.000, 72 | 0.500 | **badly shaken** (on, off, on: confirmed) |

**The cause is the furnace** (MEASURED, repeated on, off, on).
- With the burner running, every frame loses about 60 % of its y-detail against x (Qa 0.34 to 0.40), at a theta of
  about 72 degrees from the image x axis.
- After the burner stops, the frames stay soft for about 8 minutes, and are worst 5 to 8 minutes after the stop (the
  blower's run-on is a candidate; ARGUED, the thermostat does not report the fan). They read still from about 10
  minutes on.
- Night 3's stacks 2 to 4, shot within 11 minutes of furnace calls, fit this.
- A GPU render loop (block B) and the lamp on for 1 h 24 min (block D) do not smear.
- Block A, 1.5 to 4 minutes after a one-minute furnace run, was shaken, so even a short call matters.
- **R, something rigid: not shot.** Night 3's whole-travel search found detail only on the beetle (61 501 to
  63 031, past the near end). No stage or mount surface is reachable by focus. So this cannot tell the stand from the
  pinned specimen. The slide swap needs the owner's hands and was not asked for.
- **Depth in pixels** was not measured (the reviewer's point measure was not run). The smear is the same over the
  frame only by the four-colour-plane agreement of Qa, not mapped. Whether the background smears with the subject was
  not seen: there is no background detail.
- **Kept:** the most smeared block (F-on 2, `caps\night4\stack-1797164725806-33580`) and a clean one (C7,
  `caps\night4\stack-1797160264562-33580`). F-on 1 is kept until the crops are cut. Every other block was deleted
  after scoring, by exact id. The scores of every frame are in `rig-night4\s\score\*.json` (copied to
  [rig-night/results/night4/](rig-night/results/night4/)).

Crops (native green plane, one site per 2 x 2, 400 x 400 px at origin y 2000, x 1800, one display transform, frame 1 of
each): [still C7](rig-night/results/night4/crops/C7-still-frame1-G-y2000-x1800.png) and
[furnace on, F-on 2](rig-night/results/night4/crops/Fon2-furnace-on-frame1-G-y2000-x1800.png). In the second, the
elytron's setae are drawn out into streaks running down the frame. In the first they are sharp.

## Item 4: the 40-plane stack under PC load (04:17 to 04:23)

- **Recipe** (`rig-night/n4item4.py`): plan 62 559..62 910 at step 9, 40 planes, f/8, ISO 100, 1 s, four-shot, no
  ladder, no outline. The owner's error correction (2) was on.
- **Start:** from the host API with keep_power_on. Test desktop C ran the Heating hold and the checker. The standing
  hold was adopted (`hold_applied` with `adopted: true`) and released at the end.
- **PC load:** the product's GPU render of the product stack in a loop (`rig-night/n4load.py`, scratch cache,
  below-normal priority, free memory checked over 35 GB before each, about 42 s a render). Masters were `dbbd6f27…`
  every time.
- **Error correction stayed on to the end** (`retakes.off` null). There was no `check_awaited` event: every check came
  within 15 s under the load. The end message was right: "Complete · 40 planes / 160 RAWs on PC; metadata saved"
  (160 files on disk).
- **No retake happened, by itself or on request.**
  - No check asked for one.
  - At plane 25 (04:20:32) I asked for plane 5 again through desktop C (`queue_retakes [5]`). The host skipped it:
    `manual_retake_skipped`, plane 5, "its newest try passed".
  - So the product offers no retake of a passing plane, and **the late-retake seam could not be made or checked**.
    Nothing was built for it.
- **The smear report** (`STREHL_FOLLOW_SMEAR=on`), by replaying the captures through the installed checker (`strehl
  follow`, the frame-blur lane's `r5_replay.py`, scratch cache, capture listings unchanged):

  | Capture | Load | Planes | The line |
  | --- | --- | --- | --- |
  | item 4 (still) | GPU render loop running | 40 | **silent** ("nothing to report") |
  | F-on 2 (furnace, 24 groups at one position) | quiet | 24 | **"Moved while shooting: 20 of 24 planes have a frame smeared along one direction. Fine detail is likely reduced."** |
  | C7 (still) and F-on 1 (furnace), 8 groups each | quiet | 8 | silent: under the 16-plane minimum, as designed |

- **Keeping up under load:**
  - live: no check awaited past 15 s;
  - offline replay of the item-4 stack under the GPU loop: per-plane check median 0.41 s (max 1.58 s); the smear
    measure's own cost median 0.016 s a plane.

  Tonight gives **no planes behind**.
- The item-4 frames were deleted after this was written; their `manifest.json` and `events.jsonl` are in
  `caps\night4\item4-records\`.

Block E, the baseline at the end (04:39, 11 min after the second furnace run): Qa vs n1 0.931; vs C7 **1.025**,
share 0.000; in-group 0.094. **Still.** Its frames were deleted after scoring.

## Part 4: restored and read back (04:44 to 04:46)

- 04:44:3x: the standing hold released through desktop C (Heat 21). The camera's exposure was put back to the found
  **ISO 100, 1/4 s, f/8, four-shot** (read back 04:44:48). The owner's settings were sent (`day2.settings`) and read
  back equal: marks 55760 / 56780, step 8, ladder, subject 22642, error correction 2, managed power.
- Desktop C closed. Lamp off, disconnected, **both plugs cut and read off (04:45:07)**.
- **Thermostat 04:45:08: Heat, 21 C**, furnace running: indoor 21, its own call after the hold came off. Of the 329
  reads, the set-point was 15 only while a hold stood, and 23 only in the two deliberate furnace runs (03:44:53 to
  03:49:3x and 04:24:14 to 04:28:24, each under six minutes).
- **Holds: nothing held, alerts [].** The last standing record stays listed as `released`, `ended: by_hand`. It is
  not a hold, but it **will make the next `deploy-pi.py install` refuse**, as at 02:26, until a stand or a host
  restart clears it.
- **Byte-equal to as found:** `capture.json`, `holds.json`, `capture-lens-memory.json`, the restoration store
  `optical-cutoffs.json` and `optical-restore-choices.json` on the PC, and `/etc/strehl-capture/holds.json` on the Pi.
- **Stopped:** dead-man pid 85252 (after the read-back), my thermostat and transition loggers, and the GPU load loop.
  Test desktops A, B, C closed (B killed on purpose in item 1).
- **Running:** only the owner's receiver (pid 76964, `desktop-fcd97557e3ccd700`).
- **Installed and staying:** Pi host dd3dceab09f3 (bridge fa00af42953c), desktop `desktop-fcd97557e3ccd700`.
- **Disk:** C: 144 GB free.
  - `caps\night4` keeps the most smeared block (F-on 2, 24 groups) and the clean C7 (8 groups), plus the item-1 and
    item-4 journals.
  - The scratch keeps the recorder's live frames and the scores, about 570 MB. Its copies of the owner's settings and
    of the pairing key were deleted.

## 2026-12-13 11:46: the heating hold's settle 120 -> 900 s (the owner's yes, about 12:30, recorded by the root)

The owner's words: "Change the heating hold's settle time in your Strehl settings from 2 minutes to 15 minutes?"
"yes".

- **Where it lives** (VERIFIED from the files and from candidate 7's code, 3d9a3d5e2):
  - The Heating hold is a file hold (`defined: "file"`) of the **Pi's `/etc/strehl-capture/holds.json`**, which
    carries its `settle_s`, `max_minutes` and `on_fail`.
  - The PC's `%LOCALAPPDATA%\Strehl\holds.json` only names its programs and `timeout_s`.
  - The desktop's "Use this settle" edits only holds made in the UI (`HoldIntent::UseSettle` finds `defined == "ui"`),
    so it does not apply here.
- **The change:**
  - The file was copied beside itself as `/etc/strehl-capture/holds.json.before-settle-900` (copy2: bytes, mode,
    times). Then the one byte string `"settle_s": 120` was replaced by `"settle_s": 900`, in place.
  - The file is still 196 bytes, LF only (14 lines), mode 0644, root:root.
  - SHA-256 **before `050c5914d99f5aee…`** (equal to the backup), **after `886447b0698d0119…`**. Script:
    [rig-night/pi_settle.py](rig-night/pi_settle.py).
- **Taking effect:** the host compares the file's modification time and size at every read of its holds (`reload`,
  `stamp`) and reloads on a change, so **no restart was needed and none was done**. The host was idle: disconnected,
  nothing held, no stand being applied.
  - The desktop shows the host's list (`holds.entries`), so the owner's window shows 900 s at its next read of the
    host's state, without a restart (ARGUED from the code; his window was not touched).
- **Verified (11:46:27, reads only):** the host's `holds.entries` reads `settle_s: 900` for Heating, and
  `holds.plan.settle_s` reads 900. No settings error. No Start, stand, camera power or lamp.
- **The cap, from the code (not changed):**
  - `max_minutes` counts from the moment the hold is applied: `cap_at = now + max_minutes`, set when it goes on, and
    a standing hold adopted by a stack keeps its own.
  - So with a 15 min settle, 75 min of capture remain within the 90 min cap.
  - When the cap passes during a capture, the host's clock releases the hold in the background (`Ended::Cap`): the
    heater goes back, the capture goes on unheld, and the stack is marked from the shot the release begins in, reason
    `cap`. A standing hold is released at its cap without a mark.
- **Read-back 11:46:39:** plugs off (camera and lamp), thermostat Heat 21 and idle, no hold applied (one `released`
  record only), alerts [], camera off, host disconnected.
