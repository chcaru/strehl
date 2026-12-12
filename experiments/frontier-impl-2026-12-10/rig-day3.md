# Lane rig, day 3 (2026-12-12, from 11:31): candidate 3 installed, the hold fix on the rig

Brief: [briefs/rig-day3.md](briefs/rig-day3.md) (main 329bda483). The root ran Parts 0, 1, 2 and 4, not Part 3 (that is
tonight). Owner's word: "sure" to "Deploy the hold fix to the Pi and the PC today and run a 25-minute capture check on
the rig?". Worktree `C:\strehl-scratch\impl\wt\rig-day2` (`impl/rig-day2`). Scripts are in [rig-night/](rig-night/);
the scratch is `C:\strehl-scratch\impl\rig-day3\s`. Labels: MEASURED, VERIFIED, ARGUED.

**Item 4 was not run today**, by the root's ruling. A seam can only be judged on a sharp subject, which means focusing
on the beetle, and today forbids that. It moves to tonight, after Part 3.

**Disk.** C: had 117 GB free at the start (not this lane's), so the root set today's floor to 100 GB. The host sends
every RAW to the owner's receiver, which writes to `D:\StrehlCaptures`, and a test desktop cannot change that target.
So each check's stack lands there first. I delete it by its exact id once its result is written down.

## Part 0: as found (11:31, reads only) and safety

- Camera plug off, lamp plug off. Thermostat **Heat, 21 C, idle**, indoor 21 C (11:31:45).
- Host 543d1130, MainPID 12054, idle, disconnected. The owner's settings: marks 55760 / 56780, step 8, ladder,
  subject 22642, error correction 2, managed power, Heating hold.
- On the PC: only the owner's receiver (pid 82100, `desktop-cff2da3d9855bc28`). No Strehl window, no render, no Wow.
- Backups:
  - `capture.json`, `capture-lens-memory.json`, `holds.json` and `hold-programs\` in
    `C:\strehl-scratch\impl\rig-day3\backup-owner\`;
  - the Pi's holds file in `/root/holds.json.owner-before-day3`.
- **Dead-man:** pid 66620, stale 360 s, deadline 13:45, armed 11:32:19, before anything was powered.
- **Thermostat logger:** pid 85756 reads every 30 s into `thermostat.jsonl` in the scratch, from 11:33. It reads only
  and does not feed the heartbeat.
- **Test desktop:** started on scratch settings, `--capture-settings C:\strehl-scratch\impl\rig-day3\s\settings\capture.json`.
  That folder holds copies of the owner's `capture.json`, `holds.json` and lens memory. `holds.json` names the
  owner's `heating-hold.py` by absolute path, so the house's Heating hold is the one tested.
- **Transition logger:** `rig-night/d3log.py`, pid 4400, writes `d3log.txt`. It logs the host's phase, message, holds,
  alerts and `retakes.off`, the plugs, and each new hold-program line.

## Part 1: candidate 3 installed (VERIFIED)

- **Pi** (11:32:43): `deploy-pi.py install C:\strehl-scratch\impl\integration\c3\pi`. The host went 543d1130a7de ->
  **2636d0d309ab**; the bridge is unchanged (fa00af42953c). Backup `/root/strehl-before-deploy-1797103943`. ok,
  watchdog heartbeat live.
- **Desktop and receiver** (11:33):
  - Checked first: no Strehl window, render or capture of the owner's running, and the receiver idle.
  - The install was backed up to `Strehl-backup-20261212-pre-c3` (`desktop-cff2da3d9855bc28`); the earlier backups
    are kept.
  - Receiver stopped, files copied, hashes equal to the package: `Strehl.exe` `e0b88469beea…`, `strehl-cli.exe`
    `111123877996…`.
  - The install reads **`desktop-5f7425b3e16f974a`**; `strehl-cli --version` agrees. Receiver restarted from the
    install (pid 58096, `/api/status` ok).
  - The receiver's archive tool is unchanged: c3 changes nothing in `strehl-raw-codec`.
- **Smoke: pass.**
  - Connect 11:33:42, ready in 9 s. One four-shot group at 1/4 s with the lamp: 4 RAWs received in
    `D:\StrehlCaptures\stack-1797104031939-21769`, started 11:33:51 this session, `raws_downloaded` true.
  - That stack was then **deleted by its exact id**.
  - The owner's settings were sent again (the restarted host had forgotten them) and read back equal. Thermostat
    11:34:16: Heat 21, idle.

## Part 2

Plan for the checks: the owner's settings, with test marks 55760 / 55816 (8 planes at step 8, his ladder, outline
and error correction), at the camera's exposure as found (ISO 800, 1/4 s, f/8). The lens stays in the scarab's range;
the beetle is out of focus there. Stacks are started from the test desktop (`start_capture`, the owner's managed
power), so the camera is cycled as the product does it.

### Item 2. A desktop lost mid-stack: **pass** (MEASURED; `d3log.txt`)

- **Stack A**, from test desktop A (pid 80040), started 11:35:11. Camera warm-up until 11:47.
- Lamp on 11:47:17. Heating applied 11:47:32: the hold program found Heat 21 and read back **Heat 15**. Settled 120 s;
  plane 1 at 11:49:39.
- **Desktop A closed at plane 3, 11:49:58.** It ran the release itself at **11:50:01, 3 s later**: read back
  **Heat 21**, check Heat 21.
- The host read the hold `unknown`, `desktop_lost: true` from plane 5 (11:50:13). `hold_marked` from plane 4,
  reason `desktop_lost`.
- Planes 3 and 4 got `check_unanswered` (60 s). **Error correction went off at plane 5**, "the PC stopped checking: no
  check came for 60 s".
- End 11:51:26: "Complete · 8 planes / 32 RAWs on PC; metadata saved · error correction went off at plane 5 … · 2
  planes were not checked in time". Journal `hold_released`, `ended: desktop_lost`.
- **Managed power turned the camera and lamp off at the end:** host camera off, plugs read off at 11:51:35.
  Thermostat 11:51:41: **Heat 21, idle**.
- The host showed one alert: "Heating: the desktop that applied it was lost, so its state is unknown … This clears when
  that desktop reports it released, or when you dismiss it." Active list empty.
- **Start again: no refusal.** Connected 11:51:50. Desktop B (pid 50212) listed that alert. Marks set again (a
  reconnect clears them). `start_capture` at 11:52:05 was **accepted**: "Warming the camera …". No hold refused it.
- Stack A (`D:\StrehlCaptures\stack-1797104111017-21769`, started 11:35:11 this session, 64 files) was **deleted by
  its exact id** after its `manifest.json` and `events.jsonl` were copied to
  `C:\strehl-scratch\impl\rig\caps\day3\A-records\`.

### Item 3. A hold over a hold: **pass** (MEASURED)

- **Stack B**, from desktop B, started 11:52:05 while A's hold read unknown (one alert: "…lost, so its state is
  unknown…"). Camera warm-up until 12:05; lamp 12:05:18.
- **Heating applied over the unsettled hold** at 12:05:33: the program found Heat 21 (A's desktop had put it back) and
  read back **Heat 15**. Journal `hold_marked` from plane 1, **reason `over_unsettled`**, so the stack is marked from
  its first shot.
- Settled 120 s; 8 planes from 12:07:40.
- Released at the end, 12:08:52: read back **Heat 21**, check Heat 21. `hold_released`, `ended: capture_end`.
- **At B's end the host listed no hold and no alert**; A's unknown notice cleared with B's release.
- Camera and lamp off by managed power at the end. Thermostat 12:09:08: Heat 21, idle.
- Stack B (`stack-1797105125169-21769`, started 11:52:05 this session) was deleted by id after its manifest and events
  were copied to `caps\day3\B-records\`.

### Item 1. Night 3's defect: **the refusal is gone; one gap found** (MEASURED)

Night 3's exact state (a capture hold lost, Dismissed, a stack over it, its "stacked" notice) could not be made on this
build: item 3's stack over an unsettled hold ended with no notice at all. So I made the nearest state a search meets,
an unsettled *standing* hold, and sent the stand a search sends (`hold_stand ["Heating"]` through the desktop). The
camera stayed off throughout.

| Time | Step | Host | Heater |
| --- | --- | --- | --- |
| 12:09:16 | Desktop B stands Heating | `held`, standing | hold program: found Heat 21, read back Heat 15 |
| 12:09:3x | Desktop B closed (`shutdown`) | from 12:09:47 `unknown`, `desktop_lost`, standing; alerts [] | B ran its release at 12:09:38: read back **Heat 21**; read 12:09:59: Heat 21 |
| 12:10:0x | Desktop C launched (pid 28668) | C lists `held` ["Heating: its desktop was lost, state unknown"], no alert, no notice | |
| 12:10:1x | **Desktop C sends `hold_stand ["Heating"]`** | **accepted ("applied"), and nothing happens**: still the old `unknown` record; no hold-program line | **Heat 21** (12:10:27): **not held** |
| 12:10:4x | Retry (`hold retry --name Heating`) | refused: "That hold has no failed release to retry" | |
| 12:10:5x | Dismiss (`hold dismiss --name Heating`) | `dismissed`, `ended: desktop_lost`; alerts [] | Heat 21 (12:10:55) |
| 12:11:01 | Desktop C sends `hold_stand` again | **`held`**, new record, desktop C | read back **Heat 15** (12:11:11) |
| 12:11:23 | `hold release-standing` | `released`, `ended: by_hand` | read back **Heat 21** (12:11:32) |

- **Night 3's defect does not recur.** No notice blocked a hold, and nothing waited for a cap.
- **A gap remains** (VERIFIED by reading candidate 3's `hold.rs`, `Holds::stand`, about line 3715):
  - A stand filters out every hold already in `Phase::Held` ("Held already (standing): not applied twice"). A
    standing hold whose desktop was lost stays `Held`, and is shown "unknown".
  - So a search's stand over it is accepted and does nothing. The calibration would then run with the heater not
    held, while the host and desktop say "state unknown" rather than "held". The house is safe (heater on), but the
    picture is not protected, and the desktop's "applied" says nothing of it.
  - Dismiss clears the way and the stand then takes.
- I reported this to the root at 12:12 and held the rig at rest.
- **The root's ruling (12:12): keep candidate 3 on the Pi and the PC; no rollback.** Item 1 reads: **"refusal gone;
  gap: a stand over a lost standing hold is accepted and does nothing until the notice is dismissed"**. The hold lane
  fixes it today, and it is checked again at the start of tonight's session.
- The full transition log is [rig-night/results/day3-d3log.txt](rig-night/results/day3-d3log.txt): the host's
  phase, holds and alerts, and every hold-program line, with times. The thermostat's 30 s reads are in
  [rig-night/results/day3-thermostat.jsonl](rig-night/results/day3-thermostat.jsonl).

### Item 4: not run today

By the root's ruling. A seam can only be judged on a sharp subject, which needs the lens at the beetle's focus, and
today forbids that. A long stack is also outside the owner's "sure". It moves to tonight, after Part 3: a 40-plane
stack under PC load.

## Part 4: restored and read back (12:12 to 12:14)

- Desktop C closed (12:12:3x). Connected and the owner's settings sent (`day2.settings`), then read back equal: marks
  55760 / 56780, step 8, settle 500, approach 128, timeout 120, ladder, subject 22642, error correction on (2), managed
  power on.
- **The camera's ISO had been changed by my smoke group** (`fr.run_positions` sets ISO 100). It was put back to
  **ISO 800, 1/4 s, f/8, four-shot**, read back at 12:13:09.
- Disconnected; lamp and camera plugs cut and **read off (12:13:15)**.
- **Thermostat 12:13:16: Heat, 21 C, idle.** That is the reading as found. Over the session, 92 reads at 30 s
  intervals and after every step; the set-point was 15 only while a hold was applied.
- **Host holds:** nothing held, nothing unknown, **alerts []**. One record of the last standing hold stays listed as
  `released` (`ended: by_hand`); a released standing record leaves the list at the next stand.
- **Byte-equal to the 11:31 backups:** `capture.json`, `capture-lens-memory.json`, `holds.json`, and the Pi's
  `/etc/strehl-capture/holds.json`. The hold program's folder is equal apart from its own log, which grew with
  tonight's lines.
- **Stopped:** dead-man pid 66620 (after the read-back), my thermostat logger and transition logger. Desktops A, B and C
  were all closed.
- **Running:** only the owner's receiver (pid 58096, `desktop-5f7425b3e16f974a`). `timing6b.py` belongs to another
  lane.
- **Test frames:** the three stacks of this session (`stack-1797104031939-21769`, `stack-1797104111017-21769`,
  `stack-1797105125169-21769`) were deleted by id. None of this session's ids remain in `D:\StrehlCaptures`.
  `caps\day3` keeps only A's and B's manifests and journals.
- **Disk:** C: 316 GB free, D: 56 GB.
- **Installed:** Pi host `2636d0d309ab` (bridge `fa00af42953c`); desktop `desktop-5f7425b3e16f974a`
  (`Strehl.exe` `e0b88469beea…`, `strehl-cli.exe` `111123877996…`).
- **Rollbacks:** Pi `/root/strehl-before-deploy-1797103943` (543d1130); PC `Strehl-backup-20261212-pre-c3`
  (`desktop-cff2da3d9855bc28`) and the earlier backups.

## Candidate 5 installed on the PC (15:52 to 15:56; no rig action)

Owner's yes about 11:40: the four-shot fix as the default, accepting first renders 11 to 18 % slower on the CPU
fallback. Payload `C:\strehl-scratch\impl\integration\c5\package\` (integration head ea02c5bf1). The Pi was not
touched: its host 2636d0d309ab is already candidate 5's. No camera, plug, lamp or thermostat action.

**Before (15:52):**
- Only the owner's receiver ran: pid 58096, `--capture-receiver --config …\StrehlCaptureReceiver\receiver.json`,
  bind 0.0.0.0:8789, folder `D:\StrehlCaptures`. No Strehl window, render or export.
- Installed `desktop-5f7425b3e16f974a`: `Strehl.exe` `e0b88469beea0a1b…`, `strehl-cli.exe` `1111238779969007…`.
- The payload matched its manifest, `desktop-package.json`: 9 files, sizes and SHA-256, 0 mismatches. Candidate 5
  changes nothing in `strehl-raw-codec` or `strehl-capture` against candidate 3, so the receiver's archive tool stays.

**Install:**
- Rollback copy `%LOCALAPPDATA%\Programs\Strehl-backup-20261212-pre-c5` (`desktop-5f7425b3e16f974a`).
- Receiver stopped by its script, `source` removed, the files copied. The installed files match the manifest (0
  mismatches).
- The install reads **`desktop-2293450d9d4ed076`**: `Strehl.exe` `18ee44fe2819…`, `strehl-cli.exe` `48f5f34092be…`.
  `strehl-cli --version` gives `strehl 0.1.0-alpha.6 (desktop-2293450d9d4ed076)`.
- Receiver started by its script with the same config: **pid 19672**, listening 0.0.0.0:8789, `/api/status` ok, folder
  `D:\StrehlCaptures`.
- **The Pi host's side was not shown fresh.** Its state (read only) carries the storage report of its last transfer
  (12:08): `mode: host-pc`, folder `D:\StrehlCaptures`, "RAW verified and saved on PC". The host contacts the
  receiver only at a connect or a capture, both excluded here, so its reaching the new receiver is UNVERIFIED until
  the next connect.

**Smoke** ([rig-night/smoke_c5.py](rig-night/smoke_c5.py)):
- The installed CLI, the desktop's render environment, a fresh scratch cache per render (deleted after), GPU fold, the
  GPU lock, below-normal priority, one at a time. Memory sampled every 0.5 s with psutil (`rss`, `private`).
- Stack: the product stack `C:\strehl-scratch\frontier\caps\stack-1796903300319-8919`. Capture listing unchanged.
  Results in [rig-night/results/c5/](rig-night/results/c5/).

| Arm | Master | Expected | Wall | Peak working set | Peak private bytes |
| --- | --- | --- | --- | --- | --- |
| default (no switch) | `dbbd6f276db5…` | `dbbd6f27` (candidate 4/5's default): **equal** | 50.6 s | **23.8 GB** | **42.1 GB** |
| `STREHL_PIXEL_SHIFT_OFFSETS=witness` | `8a3fde3a14b0…` | `8a3fde3a` (the old master): **equal** | 42.0 s | 23.0 GB | 41.4 GB |

- The log names the default as "windows-first … (STREHL_PIXEL_SHIFT_OFFSETS=windows-first)".
- **`STREHL_FOLLOW_SMEAR` unset: nothing new.** No "smear" line in the default render's log, and both arms wrote the
  same output files (`evidence.strehl`, `highlight-report.jsonl`, `live.strehl`, `log.txt`, master, `mem.csv`,
  `result.depth.json` / `.tif`, `result.four-shot-groups.json`, result).
- **Odd:** a GPU-fold render of this 52-frame stack peaks at about **42 GB private bytes** (24 GB working set) on both
  arms. The default arm costs about 0.7 GB more than the witness arm, and its wall time was 8.6 s longer on this one
  pair (not a timing: one run each, other lanes may have been working).

**After (15:56):**
- Byte-equal to the 15:52 copies: `capture.json`, `holds.json`, `capture-lens-memory.json`, the restoration store
  `optical-cutoffs.json`, `optical-restore-choices.json`, and `receiver.json`.
- The GPU lock was released. Only the owner's receiver runs (pid 19672).
- My scratch `C:\strehl-scratch\impl\rig-c5` was deleted: `out\default`, `out\witness`, `out`, `before` (which held
  copies of the owner's files), `s`, then the folder, one `Remove-Item -LiteralPath` each.

### The memory question: old behaviour (MEASURED, 15:56 to 15:57)

The same sampled GPU render of the product stack (scratch cache, desktop render environment, below-normal priority, the
GPU lock), with a scratch copy of the CLI from the oldest rollback that predates 2026-12-10:
`Strehl-backup-20261209-pre-handover`, build **`desktop-bb08ab2446905786`** (12-09; the folder holding 83f6ca52 was
written on 12-10). The backup was not changed: its `strehl-cli.exe` still hashes `c27a7c3b263d1897…`. Free physical
memory before: 42.2 GB of 61.6.

| Build | Master | Wall | Peak working set | Peak private bytes |
| --- | --- | --- | --- | --- |
| `desktop-bb08ab2446905786` (pre-12-10) | `8a3fde3a…` | 41.0 s | 24.5 GB | **43.2 GB** |
| candidate 5 `desktop-2293450d9d4ed076`, default (smoke above) | `dbbd6f27…` | 50.6 s | 23.8 GB | **42.1 GB** |

**The ~42 GB private, ~24 GB working set is old behaviour**: the pre-12-10 build peaks slightly higher on the same
stack. These are one run each, so the wall times are not a timing. Scratch `C:\strehl-scratch\impl\rig-mem` was
deleted.
