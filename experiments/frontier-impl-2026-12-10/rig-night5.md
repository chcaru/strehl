# Lane rig, night 5 (2026-12-14, from 02:24): candidate 10, the hold checks, the beetle's exposure arms

Brief: [briefs/rig-night5.md](briefs/rig-night5.md) (main ab7e5941b). The root's message of 02:25 names candidate 10;
its rulings of 02:30 are below. Owner's word: "yep" on 2026-12-13 to "Run tonight's rig session after 02:30 (install
the next build with the ladder fix, the short hold check, about 57 minutes of beetle captures, the furnace forced on
briefly, heater put back to 21 C at the end)?". Worktree `C:\strehl-scratch\impl\wt\rig-day2` (`impl/rig-day2`),
scripts in [rig-night/](rig-night/), scratch `C:\strehl-scratch\impl\rig-night5\s`, captures
`C:\strehl-scratch\impl\rig\caps\night5\`.

## Part 0: as found (02:24) and safety

- Camera plug off, lamp plug off. Thermostat **Heat, 21 C, idle**, indoor 21 C (02:24:20).
- Host dd3dceab09f3 (candidate 7), idle, disconnected. The owner's settings: marks 55760 / 56780, step 8, ladder,
  subject 22642, error correction 2, managed power. Heating hold: `settle_s` 900, `max_minutes` 90. The host also
  listed night 4's `released` standing record.
- **Camera** at the first connect (02:27:34): ISO 100, 1/4 s, f/8, four-shot.
- **PC:** only the owner's receiver (pid 76964, `desktop-fcd97557e3ccd700`). No Wow.exe, no other lane, no quiet flag.
- **Hashes** (backed up to `C:\strehl-scratch\impl\rig-night5\backup-owner\`):

  | File | SHA-256 |
  | --- | --- |
  | `capture.json` | `71d24ac36f880444…` |
  | `capture-lens-memory.json` | `f2441b35b775d9b5…` |
  | `holds.json` | `77ad0fba61a94369…` |
  | `optical-cutoffs.json` | `e5fb843603eee9d1…` |
  | `optical-restore-choices.json` | `c67b6a05ea3015dd…` |

  The Pi's `holds.json` (`886447b0698d0119…`, with `settle_s` 900) is copied to `/root/holds.json.owner-before-night5`.
- **Dead-man:** first armed 02:24:26 (pid 61840, deadline 05:15). It was re-armed at 02:28:12 as **pid 75460**
  because its settings step read the subject outline from a manifest that has since been deleted
  (`caps\stack-1796992721446-8919`, gone in the disposal). `day2.subject()` now falls back to the session's as-found
  `found.json`, which carries the same outline (reference 22642).
- **Thermostat logger:** pid 82572, every 30 s. **Transition logger:** `d3log.py`.

## Part 1: candidate 10 installed (VERIFIED)

- **Pi** (02:24:43): `c8\pi\` checked against `SHA256SUMS.txt` (all OK). Then `deploy\deploy-pi.py install`: host
  dd3dceab09f3 -> **bc2bffff56ac**, bridge fa00af42953c unchanged, backup `/root/strehl-before-deploy-1797243877`, ok.
  **Night 4's trap is gone:** the stale `released` standing record no longer blocked the deploy.
- **PC** (02:25):
  - Payload matched its `desktop-package.json` (0 mismatches). Rollback copy `Strehl-backup-20261214-pre-c10`
    (`desktop-fcd97557e3ccd700`).
  - Receiver stopped by its script, files copied (0 mismatches against the manifest). The install reads
    **`desktop-4d02a6766be6b4b2`** (`strehl-cli --version` agrees).
  - Receiver restarted, same config: **pid 23184**, status ok.
- **First connect** 02:27:27, ready in 8 s. A smoke group of 4 RAWs reached the new receiver ("RAW verified and saved
  on PC") and was deleted by its id (`stack-1797244055217-52011`, started 02:27:34 this session). The owner's settings
  were sent again (the deploy had restarted the host).

## Part 2: the hold, checked as the owner will use it (MEASURED; `d3log.txt`, `thermostat.jsonl`)

Test desktop S (pid 48260) on scratch Capture settings with a copy of the owner's `holds.json`.

| Line | Result | Fact |
| --- | --- | --- |
| The deploy is not blocked by a stale released standing record | **pass** | 02:24:43, with night 4's `released` record listed: deployed (above) |
| …and is refused while a stand is applied, changing nothing | **pass** | Stand on, camera disconnected, 02:29:1x: "refused": "holds are applied (Heating): release them first", exit 2, host MainPID unchanged (52011). With the camera connected it refused first for that ("the camera is connected: disconnect it first") |
| A stand goes on; the state shows the 900 s settle counting down | **pass** | 02:28:42 stand: host `settle_until` 15 min on, cap 90 min on; desktop "Heating held until 03:58 (90 min left); the next capture keeps it, and leaving Capture releases it; settling for 888 s more" |
| A Start during the settle takes the stand over and waits the remainder | **partly seen** | Start 02:29:37 (warm camera not yet: "Warming the camera … about 12 min"). The run's journal counts the stand as its hold from the Start (`holds` event `held: true`). The host's list kept showing it `standing` with the settle counting down. The remainder wait itself was not reached: the camera's warm-up came first |
| Pause does not count | **noted** | Paused 02:30:01 to 02:30:28: "Paused · current operation completed; no further exposures". The stand stayed held, and its settle **kept counting down** through the pause (821 -> 794 s): the settle is wall-clock |
| Stop during the settle stops at once and leaves the stand as it was | **FAIL, safe side** | Stop 02:30:40: stopped in about 6 s ("Stopped · 0 planes / 0 RAWs"). **The stand was released**: `releasing` at 02:30:42, gone at 02:30:46; journal `hold_released`, `ended: capture_end`, never settled. Heater back to Heat 21, **furnace on** by 02:30:55. Nothing was left held and no stack was called held that was not, so the session went on. Stand applied again at 02:31:08 (settle to 02:46:08, cap 04:01:08) |
| The real check's times, six reads | **pass** | 1.48, 1.43, 1.42, 1.50, 1.46, 1.50 s (`heating-hold.py check`, a thermostat read only) |

**Confirmed (the root's condition 1):** a Start takes a stand over, and that capture's end releases it.
- The code (candidate 10's `hold.rs`): `adopt` sets `standing = false` and ties the hold to the run, and `end`
  releases every hold of the run (`Ended::CaptureEnd`).
- The rig: the stopped Start of 02:29:37 released the stand at its end, journal `ended: capture_end`.
- **Product finding: an owner shooting several stacks in a row pays the 15-minute settle each time.** The desktop's
  words "the next capture keeps it" do not say that the capture also ends it.
- So tonight's arms are survey-kind runs under one stand (the root's ruling (a)). Survey runs take no holds, so the
  stand stays; they run without error correction or retakes.

## Part 3: the beetle's exposure arms under one stand (02:46 to 03:33)

**The root's ruling (a) (02:30):** the arms of expose-long 9a were shot as **survey-kind runs** at the listed planes,
under one standing Heating hold that stays.
- Survey runs take no holds, so the stand is not taken over and ended, and the settle is paid once.
- This is night 4's method, and the way the scarab pair was shot. The cost: no error correction and no retakes, so a
  slipped group stays in.
- Rungs are extra four-shot groups at their planes, taken right after the plane's base group (the product's order).
- **Groups manifest:** [rig-night/results/night5/groups-manifest.tsv](rig-night/results/night5/groups-manifest.tsv),
  one row per group: arm, tag, folder, group index in run order, plane (1-based), focus, exposure (s), base or rung.
  The product D1's rows come from its journal (`tier`).
- **Night 4's rung groups:** night 4 shot no rungs. Its blocks had no ladder, and its item-4 stack had the ladder
  off. So nothing of night 4 was rendered as a ladder.

**The stand:** applied 02:31:08 (hold program: found Heat 21, read back Heat 15), settle to 02:46:08, cap 04:01:08.
The furnace was off from 02:31:1x. **Thermostat before and after every arm: Heat 15, furnace idle.** All f/8,
ISO 100, four shots, lamp on, the beetle untouched. Nothing else moved: no other lane ran on the PC, and the lamp
had been on since 02:27.

| # | Arm | Shutter, step, planes | Rungs | Folder (`caps\night5\`) | Groups / RAWs | GB | Time |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | A1 | 1 s, 9, 32 (62 599..62 878) | none | `stack-1797245186087-52011` | 32 / 128 | 6.52 | 02:46:25 to 02:50:29 |
| 2 | B1 | 3.2 s, 20, 15 (62 599..62 879) | none | `stack-1797245434719-52011` | 15 / 60 | 3.72 | 02:50:34 to 02:54:37 |
| 3 | C1 | 3.2 s, 23, 13 (62 599..62 875) | 4 x 0.4 s on planes 1, 3, …, 13 | `stack-1797245681070-52011` | 20 / 80 | 4.41 | 02:54:41 to 02:58:49 |
| 4 | D1 | 5 s, 20, 8 (62 669..62 809) | 4 x 1.6 s on every plane | `stack-1797245933749-52011` | 16 / 64 | 3.98 | 02:58:53 to 03:03:25 |
| 5 | C2 | as C1 | as C1 | `stack-1797246210634-52011` | 20 / 80 | 4.47 | 03:03:30 to 03:07:38 |
| 6 | B2 | as B1 | none | `stack-1797246462490-52011` | 15 / 60 | 3.77 | 03:07:42 to 03:11:44 |
| 7 | A2 | as A1 | none | `stack-1797246709362-52011` | 32 / 128 | 6.53 | 03:11:49 to 03:15:44 |
| 8 | D3 | 5 s, 20, the same 8 | 4 x 1.6 s on planes 1, 3, 5, 7 | `stack-1797246949349-52011` | 12 / 48 | 3.06 | 03:15:48 to 03:19:40 |
| 9 | A3 | as A1 | none | `stack-1797247185209-52011` | 32 / 128 | 6.52 | 03:19:44 to 03:23:38 |
| 10 | B3 | as B1 | none | `stack-1797247423282-52011` | 15 / 60 | 3.74 | 03:23:43 to 03:27:45 |
| 11 | **D1, product path** (the root's condition 4) | 5 s, 20, 8 | 4 x 1.6 s on every plane (the product's ladder) | `stack-1797247677323-52011` | 8 planes, 16 groups / 64 | 3.96 | 03:28:00 to 03:32:37 |

- **Nothing dropped.** All ten arms ran, ending 33 minutes before the cap.
- **The product D1:**
  - a Start from the host API with the owner's error correction; it **took the stand over**: `hold_applied`
    `adopted: true`, "settling 0 s before the first exposure";
  - no retakes and no late checks; error correction on to the end;
  - its end **released the stand**: `hold_released`, `ended: capture_end`, Heat 21 at 03:32:39 with the furnace on.
  - That is the second confirmation of condition 1.
- **Per-group figures (the root's condition 2):** every arm was replayed through the installed checker (`strehl
  follow`, `STREHL_FOLLOW_SMEAR=on`, the frame-blur lane's `r5_replay.py`, scratch cache, capture listings
  unchanged).
  - Each group's member offsets, gains, structure and smear measure are kept in
    `rig-night/results/night5/replay-<arm>/journal.jsonl`.
  - **The report is silent on every arm and on the product D1** ("nothing to report").
  - No arm visibly slipped, so none was shot again (DERIVED from the report only; not scored by the blur reviewer's
    absolute measure tonight).
- The stopped hold-check Start (`stack-1797244174154-52011`, 0 frames) is kept in `caps\night5\`.

## Part 4: the smear report's two blocks (03:32 to 03:45), no hold

16 planes each, not the brief's 8. I chose 16 from candidate 7's minimum; candidate 10's report reads from 8 planes
("fewer than 8 judged four-shot planes"), so 8 would have done. Both blocks: 1 s, step 9, 62 599..62 734, survey
kind, lamp on.

| Block | Furnace | Folder | RAWs, GB | The report (`STREHL_FOLLOW_SMEAR=on`, replay) |
| --- | --- | --- | --- | --- |
| **S-on** 03:32:55 to 03:34:54 | running: on from about 03:32:35 after the D1 release (Heat 21, indoor 20.5); **forced Heat 23 from 03:32:53 to 03:35:10**; then its own call at Heat 21 until the stand stopped it about 03:37:15 | `stack-1797247975739-52011` | 64, 3.07 | **"Moved while shooting: 14 of 16 planes have a frame smeared along one direction. Fine detail is likely reduced."** |
| **S-after** 03:43:00 to 03:44:59 | stopped about 03:37:15 (stand applied 03:37:1x, Heat 15): started **5.7 min after the stop** | `stack-1797248580275-52011` | 64, 3.30 | **"Moved while shooting: 15 of 16 planes have a frame smeared along one direction. Fine detail is likely reduced."** |

- The burner ran about 4.7 minutes in all, 2.3 of them forced.
- Heat 21 alone did not stop it (the house read 20.5 to 21 C), so the stand stopped it. Night 4 found the frames
  worst 5 to 8 minutes after a stop, and S-after fits that.
- Every arm under the stand was silent.

## Part 5: the owner's ordinary Start, no stand (03:45 to 04:02)

The stand was released at 03:45:1x (Heat 21; the furnace ran on its own call). A Start from the test desktop
(`start_capture`, the owner's managed power) on A's plan, 8 planes (62 599..62 662, step 9, 1 s, no ladder, error
correction on). Stack `stack-1797248726810-52011` (36 RAWs, 1.86 GB, kept in `caps\night5\`).
- **The hold went on:** `hold_applied` at 03:45:36.8. Lamp on and warm first ("Studio light on and warm").
- **The settle is shown but not counted down in the host's message.** It read "Holding Heating · settling 900 s
  before the first exposure" unchanged from 03:45:43 to 04:00:3x. The host lists no `settle_until` for a capture's
  hold, unlike a stand's countdown. The desktop's in-flight view was not screenshotted. An oddity, noted.
- **Settled exactly 900 s after the apply** (`holds_settled` 04:00:36.8). **First shot about 04:00:42.**
- Plane 1 was retaken once ("witness tiles disagree locally by 0.81 px at p99 (limit 0.51): motion, a focus slip or a
  wrong member"). The furnace had run until the hold went on at 03:45:36, and this retake was 15 minutes later.
- **Released at the end** (`hold_released`, `ended: capture_end`, 04:01:5x). Thermostat **Heat 21** at 04:02:00
  (furnace on, its own call: indoor 21). Managed power turned the camera and lamp off.

## Part 6: read-back (04:02 to 04:03)

- Connected once to put back the camera's exposure as found: **ISO 100, 1/4 s, f/8, four-shot** (read 04:02:32).
  The owner's settings sent and read back equal: marks 55760 / 56780, step 8, ladder, subject 22642, error correction
  2, managed power.
- Disconnected; **lamp and camera plugs cut and read off (04:02:40)**. **Camera off, lamp off.**
- **Thermostat 04:02:42: Heat, 21 C**, furnace running: indoor 21, the house's own call at the owner's set-point.
- **Holds: active [], alerts [].** Night 4's released record is gone too.
- **Byte-equal to as found:** `capture.json`, `holds.json`, `capture-lens-memory.json`, `optical-cutoffs.json`,
  `optical-restore-choices.json`, and the Pi's `/etc/strehl-capture/holds.json` (with `settle_s` 900).
- **Stopped:** dead-man pid 75460 (after the read-back), my thermostat logger and transition logger, and test desktop
  S. **Running:** only the owner's receiver (pid 23184, `desktop-4d02a6766be6b4b2`).
- **Installed and staying:** PC `desktop-4d02a6766be6b4b2`, Pi host bc2bffff56ac (bridge fa00af42953c). Rollbacks:
  `Strehl-backup-20261214-pre-c10` and `/root/strehl-before-deploy-1797243877` (both candidate 7).
- **Captures:** `caps\night5\` holds 58.9 GB, every frame kept: the ten arms, the product D1, the two smear blocks,
  the ordinary Start and the empty stopped try. **C: 124.7 GB free.**
- The scratch's copies of the owner's settings were deleted. The scratch keeps the replay caches' outputs and logs.

## 2026-12-14 18:58 to 19:00: candidate 13 installed on the PC (install only)

The owner's word (2026-12-14): yes to "Install candidate 13 on your PC once it passes review (the Pi needs no
update)?". No rig, camera, lamp, heater, capture or Pi action.

- **18:58:56, owner away:** `idle.ps1` gave `idle_s=3,432 wow=0 cpu_load=4`.
- **Nothing in progress, and no desktop to close.**
  - The owner's desktop window was **not open**. The only Strehl process was the receiver (pid 23184, started 02:25 by
    night 5's install, CPU time unchanged over 10 s).
  - The receiver's last writes were at 04:01; the newest file in `D:\StrehlCaptures` was from 12-09; the owner's
    settings were last written 12-11.
  - So no window was closed, and it was left closed.
- **Package** `C:\strehl-scratch\impl\integration\c13\package\`: `desktop-9a32c7ee14a2ed8f`. `Strehl.exe` SHA-256
  `7838009941d3ee8c61d29dab210e7b52d01c2754b51079464f448a3c71b57457` as named. All 9 files matched the manifest.
- **Install** (by candidate 10's steps):
  - Rollback copy `%LOCALAPPDATA%\Programs\Strehl-backup-20261214-pre-c13` (`desktop-4d02a6766be6b4b2`).
  - Receiver stopped by its own script at 18:59:38. Files copied in place (`source` folder removed first). Firewall
    rule and shortcuts were not touched.
  - Installed files matched the manifest (0 mismatches). **Installed `Strehl.exe` `7838009941d3ee8c…`**.
  - Receiver started by its own script from the installed copy: **pid 97672**, `/api/status` ok at 18:59:49.
    `strehl-cli --version` gives `strehl 0.1.0-alpha.6 (desktop-9a32c7ee14a2ed8f)`.
- **The owner's files, byte for byte as before** (SHA-256 prefix, size, modification time, compared before 18:59:25 and
  after 18:59:57, all equal):
  - `capture.json` `71d24ac36f880444`
  - `holds.json` `77ad0fba61a94369`
  - `capture-lens-memory.json` `f2441b35b775d9b5`
  - `projects.json` (the library) `371d6ec9bd60aaff`
  - `studio.json`, `workspace.json`, `export-presets.json`, `develop-presets.json`
  - the restoration store `optical-cutoffs.json` `e5fb843603eee9d1`, and `optical-restore-choices.json`
  - `receiver.json`
  - `D:\StrehlCaptures`: 17 470 files, the same total bytes and newest time.
- **Rollbacks kept:**
  - candidate 10 in `C:\strehl-scratch\impl\integration\c10\package\` and `Strehl-backup-20261214-pre-c13`;
  - candidate 7 in `Strehl-backup-20261214-pre-c10`.
- **Rollback command:** run the same install with candidate 10's package:
  `pwsh -NoProfile -File "%LOCALAPPDATA%\StrehlCaptureReceiver\Stop receiver.ps1"`, then
  `robocopy "%LOCALAPPDATA%\Programs\Strehl-backup-20261214-pre-c13" "%LOCALAPPDATA%\Programs\Strehl" /E`, then
  `pwsh -NoProfile -File "%LOCALAPPDATA%\StrehlCaptureReceiver\Start receiver automatically.ps1"`.
- No test desktop was started.

## 2026-12-15 01:06: candidate 14 installed on the PC (install only)

The owner's word (about 01:00): "you can install 14". Candidate 14 is candidate 13 plus one reviewed change: AVIF
exports keep their Exif item in one piece. No rig, camera, lamp, heater, capture or Pi action.

- **01:06:17, nothing in progress:**
  - `idle_s=1,837 wow=0`.
  - The only Strehl process was the receiver (pid 97672, started 12-14 18:59:45, idle). No desktop window.
  - The receiver's last writes were at its start; its error log is empty. The newest file in `D:\StrehlCaptures` is
    from 12-09.
- **Package** `C:\strehl-scratch\impl\integration\c14\package\`: `desktop-d8ec74bdbf584e08`, `Strehl.exe`
  `e55a92508662b7db7b30d7c8830da817935643b76804e5ee620306fc9264c6c3` as named. 0 manifest mismatches.
- **Install** (by the same steps as candidate 13):
  - Backup `%LOCALAPPDATA%\Programs\Strehl-backup-20261215-pre-c14` (`desktop-9a32c7ee14a2ed8f`).
  - Receiver stopped by its script at 01:06:48. Files copied in place. Firewall rule and shortcuts untouched.
  - Installed files match the manifest (0 mismatches). **Installed `Strehl.exe` `e55a9250…`**. `strehl-cli
    --version` gives `desktop-d8ec74bdbf584e08`.
  - Receiver started by its script from the installed copy: **pid 78676**, `/api/status` ok at 01:06:59.
- **The owner's files: equal before (01:06:48) and after (01:06:59)** by SHA-256, size and time:
  - `capture.json`, `holds.json`, `capture-lens-memory.json`, `projects.json`, `studio.json`, `workspace.json`,
    `export-presets.json`, `develop-presets.json`;
  - `optical-cutoffs.json`, `optical-restore-choices.json`, `receiver.json`;
  - `D:\StrehlCaptures`: the same file count, total bytes and newest time.
- **Desktop window:** it was closed before and was left closed. No test desktop was started.
- **Rollback to candidate 13:**
  `pwsh -NoProfile -File "%LOCALAPPDATA%\StrehlCaptureReceiver\Stop receiver.ps1"`, then
  `robocopy "%LOCALAPPDATA%\Programs\Strehl-backup-20261215-pre-c14" "%LOCALAPPDATA%\Programs\Strehl" /E`, then
  `pwsh -NoProfile -File "%LOCALAPPDATA%\StrehlCaptureReceiver\Start receiver automatically.ps1"`.
  The earlier backups (`-pre-c13` with candidate 10, `-pre-c10` with candidate 7, and older) are kept.
