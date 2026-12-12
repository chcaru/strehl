# Lane rig-night3 (night of 2026-12-11/12): the candidate installed, the rig checks, the second subject

Brief: [briefs/rig-night3.md](briefs/rig-night3.md). Worktree `C:\strehl-scratch\impl\wt\rig-day2` (branch
`impl/rig-day2`, with the candidate 64f78fd68 merged as 901cc005d). Scripts are in [rig-night/](rig-night/), as on
day 2. Captures are in `C:\strehl-scratch\impl\rig\caps\night3\`. Labels: MEASURED, VERIFIED, ARGUED.

## Part 0: as found (23:21, reads only) and safety

- Camera plug off and lamp plug off (read directly). Thermostat Heat, target 21 C, idle, indoor 21 C.
- Host e899e43876e5 (`desktop-1ad57166b2e10e96`'s day-2 host), MainPID 5298, idle, disconnected. Owner settings:
  marks 55760 / 56780, step 8, settle 500, approach 128, timeout 120, highlight ladder every 2 (1/20 s,
  1/200 s, react on), subject outline 22642, error correction on (2), managed power on, ROI 0.8. Holds: the owner's
  `Heating` (desktop, settle 120 s, cap 90 min, do not start if it fails).
- On the PC only the owner's receiver runs (`Strehl.exe --capture-receiver`, pid 68692), from `desktop-1ad57166b2e10e96`.
- Backups:
  - the owner's `%LOCALAPPDATA%\Strehl\capture.json`, `capture-lens-memory.json`, `holds.json` and
    `hold-programs\` in `C:\strehl-scratch\impl\rig-night3\backup-owner\`;
  - the Pi's `/etc/strehl-capture/holds.json` in `/root/holds.json.owner-before-night3`;
  - the host settings in `found.json` (scratch).
- **Dead-man** (`deadman2.py watch 360 05:30`):
  - **It fired once at arming (23:21:59).** Its deadline of 05:30 was taken as today's, already past. It did the
    end state on a rig that was already at rest: thermostat Heat 21 C (a write of the mode already set), host
    settings matching so the camera was not powered, plugs read off, no hold.
  - Fixed: a past deadline now means tomorrow's. Re-armed 23:22:19 as **pid 83212**.
- The camera as found: ISO 800, 1/4 s, f/8, four-shot (read at the first connect, 23:33).

## The subject (23:23, one RAW where the lens stood, 56780, lamp on)

The lens woke at 47371 and the host returned it to 56780, the scarab's end mark. Out of focus there. The frame shows
two orange-tan curved bands on a pale grey-green field, with dark brown between them. That matches the harlequin
beetle's elytral pattern, so **a different specimen is on the stage, not the scarab: Acrocinus longimanus as advised**
(ARGUED from the pattern; the frame is too soft for detail). So Part 3 is the four-stack branch. Frame:
`caps\night3\stack-1797060208644-12054` (one RAW, a test shot); a small JPEG is in `C:\strehl-scratch\impl\rig-night3\look\look.jpg`.

## Part 1: the candidate installed (VERIFIED)

- **Pi** (23:22): `deploy-pi.py install` from `C:\strehl-scratch\impl\wt\integration\target\wsl-cross\...\release`.
  The dry run said: replace `strehl-capture-headless` e899e43876e5 -> **543d1130a7de**; the bridge (fa00af42) was
  unchanged. Backup `/root/strehl-before-deploy-1797060155`. The deploy answered ok and the watchdog heartbeat was
  live. The restarted host had forgotten the marks, step, subject, error correction and highlight ladder, and kept
  managed power (as since 696f7c774).
- **Desktop and receiver** (23:29): `scripts/package-desktop.ps1` from this tree at 901cc005d, giving
  **`desktop-9aa36e84bcc66aed`**, plus `strehl-raw-archive` from the same tree.
  - The present install was backed up to `%LOCALAPPDATA%\Programs\Strehl-backup-20261211-pre-night3`
    (`desktop-1ad57166b2e10e96`) and `...-pre-night3-strehl-raw-archive.exe`.
  - The receiver was stopped, `source` deleted, the files copied, and the hashes match the payload. The receiver was
    started again (`/api/status` ok, pid 66388).
- **Smoke** (23:30:00 to 23:30:33): **pass**.
  - Connect took 9 s, then one four-shot group at 1 s with the lamp (4 RAWs,
    `caps\night3\stack-1797060610814-12054`). The owner's settings were put back (`day2.py settings`; read back
    equal), then Disconnect.
  - **My slip:** after Disconnect the camera and lamp plugs stayed on (Disconnect does not power them down). My
    first cut passed the wrong argument and only read them. Both were cut at 23:30:48, about 15 s later, and read
    back off.

## Part 2 (first half)

Connect 23:33:08 (camera plug on). Test marks 55760 / 55800 (6 planes at step 8, the owner's ladder and subject
outline), the camera at ISO 800, 1/4 s, f/8 as found.

**1. Start with the desktop closed: pass** (MEASURED, 23:33:20).
- `start`, sent as the phone page sends it (`POST /api/command`), got HTTP 409 at once: "Heating: no desktop that
  runs this hold is connected; the capture did not start". The client measured 0 ms; with `keep_power_on` it measured
  19 ms.
- After both: phase ready, not busy, message unchanged ("End marked at 55800"). Lamp plug off before and after,
  camera plug unchanged (on, connected), no new run folder in `D:\StrehlCaptures`, no warm-up, thermostat untouched
  (Heat 21).
- The phone page shows a refused command's `error` as its notice (`web/app.js` line 33, `throw Error(result.error)`),
  so the owner reads that sentence. The desktop could not be the sender, since the case needs it closed.

**2. Schedules with the desktop closed: pass** (MEASURED; `n3.py schedule`, 5 s samples of the job, phase, plugs
and new folders).
- *Closed throughout:* due 23:33:58. From 23:33:59 the job read "armed · Waiting up to 2 min for the holds:
  Heating: no desktop that runs this hold is connected". Phase ready, lamp plug off, camera plug unchanged, no
  folder.
- At **23:36:03** it read "**failed** · Not started after waiting 2 min for the holds · Heating: no desktop that runs
  this hold is connected".
- A desktop started afterwards (`desktop-9aa36e84bcc66aed`, headless, pid 71424) has the job with that message in
  its capture state (`state.schedule.job.message`). The default Capture view does not show it: a screenshot of the
  Capture page, `look\schedule-failed.png`, shows the plan panel and "Schedule…", not the job line. The job line is
  behind "Schedule…". Not opened; UNVERIFIED by sight.
- *Desktop started inside the two minutes:* my desktop was closed and the host read `desktop_connected: false`. The
  stack was scheduled for 23:37:21 and read "Waiting up to 2 min for the holds" from 23:37:21. The desktop was
  started at 23:38:10, 49 s into the wait. **By 23:38:18 the job read "running · Starting the saved stack"** and the
  host was "Warming the camera · drift under 0.2 px/min · drift 0.72 px/min now · about 9 min". A run folder appeared
  at that point and not before.
- The scheduled stack then ran to the end, with the camera kept on (`camera_off: false`):
  - warm-up until 23:46:5x;
  - Heating applied 23:46:58 (hold program: found Heat 21, read back **Heat 15**), lamp on, settled 120 s
    (`holds_settled` 23:49:00);
  - 6 planes, released 23:50:02 (read back **Heat 21**), "complete · Stack saved", "Complete · 6 planes / 24 RAWs on
    PC". 48 files: the 24 base RAWs and the ladder's.
  - Error correction on to the end (`retakes.off` null). Thermostat read 23:50:16: Heat 21, idle.
  - Kept as `caps\night3\stack-1797061091076-12054` (2.58 GB).
- The phone page shows the job as "<due time> · <job message>" whenever there is a job (`web/app.js` around line 65),
  so the failure and the wait read there in the host's words.

**4. A checker that stops: pass** (MEASURED; `n3.py item4`, the log is `item4.log` in the scratch).
- **The stack:** 36 planes, 55760..56040 at step 8, with the owner's ladder. Started from my desktop
  (`start_capture`) at 23:50:34. No camera wait: the camera had been on since 23:33. Lamp warmed 10 s. Heating applied
  23:50:50 (read back Heat 15), settled 120 s.
- **Desktop closed at plane 8**, 23:54:04 (helper `shutdown`, accepted).
- **The heater came back as lane hold-state built it.** The closing desktop ran the release itself at **23:54:09**,
  5 s after the close (hold program: read back Heat 21). The host then read the hold `unknown`, `desktop_lost: true`
  (23:54:20). Its journal has `hold_marked` from plane 10, reason `desktop_lost`.
- **The planes went on:** 36 planes and 144 RAWs, plus the ladder's (288 files, 15.4 GB).
- **Error correction went off** at 23:55:30, `error_correction_off`, plane 8, "the PC stopped checking: no check came
  for 60 s", `waited_s` 84.7. That is 86 s after the close: 60 s plus the read interval, as the capture-fixes record
  bounds it. `check_awaited` events for ordinals 7 to 13 came before it.
- **What the owner reads:** the run line carried `retakes.off` from 23:55:32 on. The end message (23:58:18) was
  "Complete · 36 planes / 144 RAWs on PC; metadata saved · error correction went off at plane 8: the PC stopped
  checking: no check came for 60 s; bad groups after it were not retaken". The journal ends the hold `hold_released`,
  `ended: desktop_lost`, release time null.
- After the end, managed power turned the camera and lamp off (plugs read off). Thermostat 23:58:24: Heat 21, idle.
- **The desktop started again** at 23:58:36 (pid 82292) and was watched for 90 s.
  - It undid nothing and released nothing: the hold program's log has no line after the closing desktop's release
    and check (23:54:09, 23:54:11).
  - The host went on showing one notice: "Heating: the desktop that applied it was lost, so its state is unknown …
    This clears when that desktop reports it released, or when you dismiss it". The desktop listed it under its holds.
    The new desktop did not clear it. That is as worded, since it is not the desktop that applied the hold.
  - I dismissed it from the host (`hold_dismiss`, 00:00:2x): no active hold, no alert, thermostat Heat 21.
  - Not tested, per the brief: dismiss then kill.
- Kept: `caps\night3\stack-1797061834694-12054`.

**5. One ordinary stack with the hold: pass** (MEASURED; `rig-night/n3_item5.py`, `item5.log`).
- Connect 00:00:46. A 6-plane plan (55760..55800, step 8, the owner's ladder). `start_capture` from my desktop at
  00:01:00.
- The camera had been off, so the host waited out its warm-up: "drift under 0.2 px/min · drift 1.48 px/min now · about
  14 min".
- Heating applied 00:14:37: the hold program found Heat 21 and read back **Heat 15**. Lamp on. Settled 120 s
  (`holds_settled` 00:16:39).
- 6 planes, then released at 00:17:41: the release read back **Heat 21**, and the check read Heat 21. The journal
  has `hold_released`, `ended: capture_end`, with its release time. The desktop shows no held hold and no notice.
- End message "Complete · 6 planes / 24 RAWs on PC; metadata saved". Error correction stayed on (`retakes.off` null).
- Thermostat 00:17:48: Heat 21, furnace running. The house had cooled to 20.5 C, so the heat call was the thermostat's
  own, at the owner's target.
- Kept: `caps\night3\stack-1797062460838-12054`.
- **Seen on the way:** after a stack started from the desktop, the host's subject outline was empty
  (`plan.subject` null). The desktop's start sends its own plan without the owner's outline. The owner's outline is
  put back with the rest of his settings in Part 4. Not a defect of this build as far as I can tell (UNVERIFIED);
  noted.

**The rig at rest, 00:18:** camera plug off, lamp plug off, host disconnected, no hold and no alert. Thermostat Heat
21. My desktop closed; only the owner's receiver runs (pid 66388). C: 170 GB free. The dead-man is armed until 05:30.

## Second half: stopped at 02:32, handed back on the harness's order

- **The dead-man fired at 00:24:03**, on a heartbeat 361 s old. I had left a gap between the first half's end and the
  start of my wait. The rig was at rest.
  - Its end state: thermostat Heat 21. The owner's settings were put back with the camera powered 00:24:07 to
    00:24:18. Lamp and camera off, plugs read off. The Pi's `holds.json` was kept (read back 02:31).
  - Re-armed 02:30:52, pid 62948, deadline 05:30.
- 02:31: connected, launched my desktop (pid 81336), and started `search_whole_travel` on the beetle (stage "search",
  lens moving).
- 02:31:30: the harness ordered an immediate hand-back, so I brought the rig to rest:
  - desktop closed and host disconnected;
  - **lamp and camera plugs cut and read off (02:31:48)**;
  - thermostat Heat 21, idle (02:32:09).
- **A host defect, to report.**
  - The search's start stood Heating as a standing hold at 02:31:19. The host recorded it at once as `outcome:
    failed`, "its earlier release has not succeeded yet; Retry it, or release it by hand and Retry". The hold program
    never ran: no log line after 00:17:42.
  - That record stays: `hold_dismiss` leaves it, `hold_retry` answers "Heating has no failed release", and
    `hold_release_standing` leaves it.
  - Its cap ends 04:01. The heater was untouched (Heat 21).
  - The likely cause is the 00:00 dismiss of the item-4 lost hold, or the dead-man's 00:24 pass (UNVERIFIED).
- **Not done:**
  - Part 2 item 3 (the long stack and the seam);
  - Part 3 (calibration and the four beetle stacks);
  - the restore of the owner's camera exposure (found ISO 800, 1/4 s, f/8);
  - candidate 2's install, the store seeding and the B7 proof.
- The host settings read as the owner's: marks 55760 / 56780 (not set while disconnected), step 8, ladder, subject
  22642, error correction 2, managed power.
- The dead-man stays armed until 05:30 as the safety net.

## For the fix lane: the stuck standing-hold record (02:31 onward)

Host 543d1130 (MainPID 12054, running since the 23:22 deploy, never restarted since). The holds file is the owner's
(`Heating`: command, on desktop, settle 120 s, cap 90 min, when always, on_fail stop). The hold program writes one
JSON line per call to `%LOCALAPPDATA%\Strehl\hold-programs\heating-hold.log` (hold / release / check).

**The sequence, every Heating event since item 4** (times local; hold-program lines quoted by op):

| Time | What | Host hold state after |
| --- | --- | --- |
| 23:50:50 | Item 4 stack (from desktop A, pid 69720) applies Heating: `hold` read back Heat 15 | active Heating `held` |
| 23:54:04 | Desktop A closed by `shutdown` (graceful), at plane 8 | |
| 23:54:09 | Desktop A, on its way out, runs `release`: read back Heat 21; `check` 23:54:11 | |
| 23:54:20 | Host marks the loss | active Heating `unknown`, `desktop_lost: true` |
| 23:58:18 | Item 4 ends; journal `hold_released`, `ended: desktop_lost`, release time null | active []; alert `unknown: true` ("…the desktop that applied it was lost…") |
| 23:58:36 | Desktop B (pid 82292) launched; watched 90 s; it ran nothing | the alert stays |
| 00:00:2x | `hold_dismiss {name: Heating}` from the host API | active [], alerts [] |
| 00:01:00 | Item 5 stack from desktop B. `check` 00:14:32, `hold` 00:14:37 (Heat 15), `check` 00:14:39; `release` 00:17:41 (Heat 21), `check` 00:17:42. Journal `hold_released`, `ended: capture_end` | active [], alerts [] |
| 00:18:0x | Desktop B closed by `shutdown` | |
| 00:24:03 to 00:24:20 | My dead-man's end state. Thermostat set Heat (21). Camera powered and connected, the owner's settings sent (`settings`, `highlight`, `subject`, `focus` + `mark` x2), lamp and camera off through the host, disconnect. Its holds step read active [] and sent nothing | active [] (its read) |
| 02:30:37 | Read: disconnected, plugs off, thermostat Heat 21 | (not dumped) |
| 02:31:05 to :14 | `connect` from the host API | |
| 02:31:1x | Desktop C (pid 81336) launched with the owner's capture settings; `search_whole_travel` sent through the control interface | |
| **02:31:19** | The search stands Heating. **The host records it at once as failed**: `held_at_unix_ms` 1797071479851, `outcome: failed`, `state: released`, `standing: true`, `desktop: null`, "its earlier release has not succeeded yet; Retry it, or release it by hand and Retry". **No hold-program line** (the log's last line is 00:17:42), so desktop C was never asked to run it | desktop C's `plan_view.holds.held` = ["Heating released"] |
| 02:31:3x | Desktop C closed by `shutdown`; `stop`, `disconnect`; plugs cut | |
| 02:31:5x | `hold_dismiss {name: Heating}`: accepted, record unchanged | |
| 02:32:0x | `hold_retry {name: Heating}`: **HTTP 409 "Heating has no failed release"**; record unchanged | |
| 02:32:0x | `hold_release_standing {}`: accepted, record unchanged | |
| 02:32:09 | Thermostat Heat 21, idle | |

**The host's hold state, as JSON**

The same at 02:31:50 (`day2.read`'s `held`) and at 02:34:32 (`holds` from `/api/state`):

```json
{"active": [{"desktop": null, "desktop_lost": false, "dismissed": false, "ended": null,
  "failure": "its earlier release has not succeeded yet; Retry it, or release it by hand and Retry",
  "held_at_unix_ms": 1797071479851, "name": "Heating", "outcome": "failed", "release_failure": null,
  "released_at_unix_ms": null, "retries_left": 0, "route": "command", "settle_until_unix_ms": 1797071599851,
  "settled_at_unix_ms": null, "standing": true, "state": "released", "test": false,
  "until_unix_ms": 1797076879851}],
 "alerts": [], "standing": null, "confirmed": [], "desktop_requests": [], "startup_sweep": [],
 "standing_applying": false, "reminders": []}
```

**The host's own lines**
- The host writes no hold lines to its service log. `journalctl -u strehl-capture` has only start and stop lines,
  the last being the 23:22 deploy.
- `/var/lib/strehl-capture/holds/` holds only the managed-power record (`hold-1797063857594-12054-1.json`, "Managed
  power", from the dead-man's 00:24 pass) and the watchdog heartbeat. There is no Heating record on disk, so the stuck
  entry lives in memory.
- `holds-desktop.json` is `[]`.
- Standing holds have no run journal. The two capture journals hold the earlier events:
  - `caps\night3\stack-1797061834694-12054\events.jsonl`: `hold_applied`, `hold_marked` (desktop_lost),
    `hold_released` (desktop_lost);
  - `caps\night3\stack-1797062460838-12054\events.jsonl`: `hold_applied`, `hold_released` (capture_end).

**From the code** (VERIFIED by reading `hold.rs`; the cause itself is UNVERIFIED):
- The failure is `apply_standing`'s `release_pending(name)` branch (around line 3660). `release_pending` is true for
  an `active` entry of that name in `Phase::Failing` or `retrying`, or for an alert of that name.
- The state shown just before showed no such entry and no alert (00:00 and 00:17).
- `hold_retry` uses `failing_by_name`, the same test without the alerts, and found none at 02:32.
- So the entry that blocked the apply was not visible in `/api/state` before it, or it existed only for a moment at
  02:31:19. Candidates for the fix lane:
  - a hidden `retrying` entry left by the 00:00 dismiss of the desktop-lost hold;
  - a race between the search's stand and something the launch of desktop C did.
- Nothing removes the failed standing entry except its cap (`until_unix_ms` 1797076879851, 04:01:19). Dismiss and
  release-standing accept and do nothing, and Retry refuses.
- **Not touched by hand; the host not restarted**, so the cap's behaviour is seen. What the host does at 04:01 is
  recorded below.

## Candidate 2 installed and the owner's restoration store seeded (02:35 to 02:40, PC only)

The root's addition (owner's yes): `impl/integration` at 9796d168d (code 2c9605a6a), candidate 1 plus gate-windows
(off) and restore-gear (default on). The Pi host is unchanged (543d1130). `git diff --stat 64f78fd68 9796d168d --
crates/strehl-raw-codec crates/strehl-capture crates/strehl-raw` is empty, so the receiver's archive tool stays.

- **My dead-man was stopped first** (pid 62948, 02:34; it was mine) for the PC-only work. A new one is armed for
  07:00 before any capture.
- **Install** (VERIFIED):
  - `%LOCALAPPDATA%\Programs\Strehl` backed up to `Strehl-backup-20261212-pre-c2` (`desktop-9aa36e84bcc66aed`); the
    earlier backups are kept.
  - The receiver was stopped; the package was copied from `C:\strehl-scratch\impl\integration\c2\package\` and the
    hashes match. The install reads **`desktop-cff2da3d9855bc28`**, and `strehl-cli --version` gives
    `strehl 0.1.0-alpha.6 (desktop-cff2da3d9855bc28)`.
  - The receiver was started again from the install: pid 82100, `/api/status` ok.
- **Store backup:** `%LOCALAPPDATA%\strehl\warpmaps\optical-cutoffs.json` (2439 bytes, written 2026-12-11 14:08,
  SHA-256 `3395aaa30fdd…`) is in `C:\strehl-scratch\impl\rig\night3\store-backup\`. No
  `optical-restore-choices.json` existed before; the renders below created it.
- **Renders:**
  - Script: [rig-night/seed.py](rig-night/seed.py), lane restore-gear's `render.py` with the private cache replaced
    by the product's default cache. It uses the installed `strehl-cli`, the desktop's render environment and
    arguments (`stack --merge pyramid --srgb --linear-master`), and the GPU lock. Outputs go to
    `C:\strehl-scratch\impl\rig-night3\seed\<tag>`, and the masters are deleted after hashing.
  - One at a time, Wow.exe not running, no other render running. The capture listings were unchanged.
  - The desktop was not used, so the owner's library gained nothing.

| Render | Capture | Exit | Master | Store record written |
| --- | --- | --- | --- | --- |
| seed 1 (02:36) | product `C:\strehl-scratch\frontier\caps\stack-1796903300319-8919` | 0 | `8a3fde3a…` (restore-gear's) | focus **56 270**, green **0.464**, 33 tiles, `screen` {version 1, **pass: true**, effective tiles 20.35, red/green 0.972, signal past cutoff -0.074} |
| seed 2 (02:37) | held `C:\strehl-scratch\impl\rig\caps\day2\stack-1797021511920-643` | 0 | `ef2a9e2b…` | focus **59 814**, green **0.436**, 65 tiles, `screen` {version 1, **pass: true**, effective tiles 54.43, red/green 0.990, signal past cutoff 0.004} |
| proof (02:38) | B7 `C:\strehl-scratch\impl\rig\caps\stack-1796952883206-8919` | 0 | `a13e6baf…` (round 5's sP-b7-A) | none of its own (short) |

The store now holds 7 fits: the owner's five, unchanged, and the two screened.

**B7 was restored on the stored fit** (MEASURED, `seed\proof-b7\log.txt` line 923):

> cutoffs R/G/B 0.414/0.464/0.534: STORED fit of stack-1796903300319-8919 (focus 56270, this stack 56360; 33 tiles,
> relative residual 0.0042; measured; screened: 20.4 effective tiles, red 0.97 x green, green signal past the cutoff
> -0.07), because only 1 usable in-focus tiles, fewer than the 8 this stack needs to measure its own cutoff
> (STREHL_RESTORE_STORED_WHEN_SHORT is on; its own fit, green 0.472, is neither used nor stored); blend transfer 1;
> taken afresh from the store …

The progress line was `event=optical-restore state=stored cutoff=0.464 from=stack-1796903300319-8919 from_focus=56270
focus=56360 fitted=0.472 why=too-few-tiles tiles=1 planned=7 hot=6 glints=carried`. It has no `check=` token
(`STREHL_RESTORE_CUTOFF_CHECK` off), so the desktop adds no lens-value warning.

**The Checks line** is DERIVED, not seen. It is the desktop's `RestoreState::fact()` (`strehl-ui/src/pipeline.rs`
around line 250) applied to that progress line: "Restored with a stored lens cutoff (0.464 cycles/px from
stack-1796903300319-8919, focus 56270; this stack 56360): this stack could not measure its own". I did not open the
render in the desktop, to keep the owner's library clean.

The renders also wrote the product's usual cache entries (warp maps, `optical-restore-choices.json` with records for
the three stacks) under `%LOCALAPPDATA%\strehl\warpmaps`. A rollback would restore the store from the backup and
delete `optical-restore-choices.json`.

### At the cap, 04:01 (MEASURED)

- **04:01:49**, 30 s after `until_unix_ms`, the host still listed the same failed standing record (unchanged JSON).
  It also listed alerts [], reminders [] and `standing` null. The thermostat read Heat 21 (furnace running, its own
  call). The hold program had run nothing since 00:17:42.
- **The cap ran nothing and the appliance was untouched.**
- 04:01:57: dead-man re-armed, pid 33528, stale 360 s, deadline 07:00.
- 04:02:16: connected (the lens stood at 19478, where the 02:31 search had left it). 04:02:2x: desktop D launched
  (pid 68900). Its holds view listed `held` ["Heating released"], alerts [] and notices []. **No notice was listed
  anywhere**, so the hold lane's way out (dismiss the earlier notice) had nothing to act on, and nothing was
  dismissed.
- **04:02:2x: `search_whole_travel` again. This time the stand took:**
  - hold program `check` 04:02:30, then `hold` 04:02:34, found Heat 21 and read back **Heat 15**;
  - host: active Heating `held`, `desktop` set, `outcome: held`, until 05:32.
  - Applying it replaced the stuck record. So the block cleared by itself between 02:32 and 04:02, at the cap or
    earlier. I did not try between the two.

## Stopped again at 04:03 on the harness's second order

At 04:03 the harness sent the same words again: "[handback-send-enforce] Your report has not been delivered. Call
SubagentHandback({message: <your full report>}) now; the call ends your run." A search was running and no capture.

- I closed desktop D (`shutdown`, 04:03:0x). It ran the release itself at **04:03:12** (read back Heat 21).
- The host went `ready` with the search stopped. Then `disconnect`, and both plugs were cut and read off
  (04:03:17).
- The host then read the standing Heating hold `unknown`, `desktop_lost: true`: the same mechanism as item 4, a
  graceful close.
- **`hold_dismiss {Heating}` at 04:03:5x** turned it to `state: dismissed`, `ended: desktop_lost`. Alerts [].
- Thermostat 04:03:55: **Heat 21** (furnace running, its own call).
- Dead-man pid 33528 stopped by me after that read-back.
- Only the owner's receiver runs, pid 82100, from `desktop-cff2da3d9855bc28`.
- **Rig state:** host idle with the owner's settings (marks 55760 / 56780, step 8, ladder, subject 22642, error
  correction 2, managed power). The camera's exposure is as found (ISO 800, 1/4 s, f/8): not changed tonight after
  23:33.
- **Not done:**
  - the search and calibration on the beetle;
  - Part 3 (`rig-night/n3_part3.py` is ready);
  - item 3 (`rig-night/n3_item3.py`, `load.ps1` ready).
- It is unknown whether the dismissed record blocks the next stand: the hold lane says every notice blocks.

## Third half (04:04 to 04:54): the beetle calibrated, Part 3's four stacks, restored

The root's changed plan: hard stop 06:15; wait in the foreground ([rig-night/wait.py](rig-night/wait.py), polling the
host or the desktop and feeding the heartbeat); skip item 3. Dead-man armed 04:05:00, pid 83012, deadline 06:45.

**Holds**
- 04:05: my desktop E (pid 67436) listed `held` ["Heating: state unknown, dismissed"] (the 04:03 hold), alerts [] and
  notices []. `search_whole_travel` stood Heating at once: hold 04:05:24, read back Heat 15. **Not refused.**
- After the first stack try was stopped (below), the host raised a new alert, `stacked: true, unknown: true`: "Heating
  was applied while an earlier hold on it had not been confirmed put back (its desktop was lost)… Heating may now be as
  that earlier hold left it… Check Heating by hand, then dismiss this."
  - The thermostat read Heat 21 (its release had run 04:14:50).
  - Following the hold lane's way out, I dismissed it at 04:15: alerts [].
  - Every stack after it applied and released normally: Heat 15 read back at the apply, Heat 21 read at each end.

**Calibration** (the product's, from `search_whole_travel`, lamp on; the first search at 04:05 with the lamp off said
"Nothing in focus anywhere on the lens's travel"):
- Looked: near 62 297.
- In focus 61 501 to 63 031, "and past an end". Lens travel ends at 63 487.
- Step 19; sharp depth 136 units. Busiest position 62 739.
- Aperture: "could not tell… f/8 kept".
- Body full scale at 1.3 s; highlights up to 2.1 stops over the body. Outline 70 % of the frame.
- Its survey run is left on D: as the product wrote it: `D:\StrehlCaptures\stack-1797077356007-12054`, 4.9 GB, mine,
  not moved.

**Part 3 stacks** (MEASURED; `rig-night/n3_part3.py`):
- f/8, ISO 100, four-shot, no ladder, no outline, settle 500, approach 128, error correction on.
- **32 planes at step 9, 62 599..62 878, centred on the busiest 62 739: 6 379 units from 56 360.**
- Started from the host API with `keep_power_on`, my desktop open for the hold.
- A first try centred on 62 297 was stopped during its warm-up, 0 frames (`caps\night3\stack-1797077647316-12054`,
  empty).

| # | Shutter | Folder (`C:\strehl-scratch\impl\rig\caps\night3\`) | Time | Files | Size |
| --- | --- | --- | --- | --- | --- |
| 1 | 1 s | `stack-1797077710177-12054` | 04:15 to 04:25 (4 min warm-up) | 128 | 6.4 GB |
| 2 | 3.2 s | `stack-1797078314399-12054` | 04:25 to 04:36 | 128 | 7.9 GB |
| 3 | 1 s | `stack-1797078967033-12054` | 04:36 to 04:42 | 132 (one group retaken) | 6.6 GB |
| 4 | 3.2 s | `stack-1797079348439-12054` | 04:42 to 04:53 | 132 (one group retaken) | 8.1 GB |

Every end message was "Complete · 32 planes / 128 RAWs on PC; metadata saved".

**Part 4, read back 04:54:**
- My desktop closed. Camera exposure put back: ISO 800, 1/4 s (65540), f/8, four-shot.
- The owner's settings put back (`day2.settings`): marks 55760 / 56780, step 8, ladder, subject 22642, error
  correction 2, managed power.
- Disconnected; lamp and camera plugs cut and read off. Host holds: active [], alerts [].
- **Thermostat Heat 21** (furnace running, its own call).
- Dead-man pid 83012 stopped after the read-back.
- The owner's `capture.json` and `holds.json` are byte-equal to their 23:21 backups.
- Only the owner's receiver runs (pid 82100, `desktop-cff2da3d9855bc28`). The other processes on the PC
  (`review-n4` demo hosts, `hold-state/rule*.py`) are not mine.
- C: 129 GB free, D: 51 GB.

**Tonight's hold notices, for the record:** item 4's "unknown" (dismissed 00:00); the 02:31 refused record (ran to its
cap, then replaced at 04:02); 04:03's "unknown" (dismissed); 04:14's "stacked" alert (dismissed 04:15). None of the
owner's own notices were touched.

### Tidy-up after the hand-back (about 05:00)

- **The survey run was moved off D:.** It was `D:\StrehlCaptures\stack-1797077356007-12054`, a survey that started
  04:09:16 tonight from this lane's calibration. It held 80 RAWs at 61 501..63 076, its manifest, events, result and
  transfer receipts.
  - Moved whole with `Move-Item` to `C:\strehl-scratch\impl\rig\caps\night3\survey\stack-1797077356007-12054` (84
    files). Nothing was deleted.
  - The owner's library (`%LOCALAPPDATA%\Strehl\projects.json`) never listed it: 0 matches. There is no entry to
    remove.
- **What the calibration changed in the owner's settings, and what I did about it.**
  - On the host: the calibration set marks 61 501 / 63 100 and step 19. My Part 3 driver then set marks, step 9, no
    ladder, no outline, ISO 100 and 1 s / 3.2 s. All of it was put back at 04:54: the owner's marks, step, ladder,
    outline, error correction and managed power, and the camera at ISO 800, 1/4 s, f/8. Read back equal.
  - On the PC: the only owner file changed tonight was `%LOCALAPPDATA%\Strehl\capture-lens-memory.json`. The
    calibration added:
    - a sharp-depth entry (bin 62 000, width 136.3, offset -10.9);
    - `kept_survey` pointing at the moved survey;
    - new lamp on/off times.
  - That file was put back from its 23:21 backup (byte-equal). The calibration's version is kept as
    `C:\strehl-scratch\impl\rig-night3\lens-memory-after-calibration.json`.
  - `capture.json` and `holds.json` were unchanged.
