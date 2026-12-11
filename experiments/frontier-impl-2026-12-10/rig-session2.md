# Lane rig, session 2 (2026-12-11, 04:33 to 05:45): on-rig acceptance, stopped after the host kill

The root said "go" at 04:30, with commit 80907831b (code 951ef6072) and payload `desktop-cf60f1419c3aadf9`.
This tree is `impl/rig-night` with that commit merged (1eab40c10). The checklist is
[rig-night/session2-checklist.md](rig-night/session2-checklist.md). Logs are in
[rig-night/results/s2/](rig-night/results/s2/), and the scripts (`s2.py`, `desk.py`, `pi.py`,
`heating_hold.py`, `helpercopy.py`) are in [rig-night/](rig-night/).

**The session stopped at 05:38.** After the host was killed (line d2), the camera did not come back. First the
host refused to reconnect: a partly downloaded RAW was left in the Pi's RAM. I preserved it by hand. After that
every connect ended in "USB write failed: -7, 0 bytes", and a host restart did not help. The host refuses to cut
the camera's power unless the camera is connected ("Connect the camera first so Strehl can confirm standby before
cutting power"). So the camera stays on, faulted, and only a plug cut can reset it. My attempt to cut the camera
plug directly at the Shelly was refused by the permission system, and I did not work around it. That is two
host errors, and a surprise, so I stopped and restored what I could.

## As found (04:36, reads)

- Rig: camera off, lamp off, managed power on, marks 55760 / 56780, step 8, error correction on (max 2).
- Thermostat: Heat 21 C, furnace idle, indoor 21 C. D: 55.5 GB free.
- Pi: host MainPID 8919, binaries 26ec5d13 / adfa3d52, no watchdog timer, no holds file.
- Desktop: `desktop-83f6ca522ea01536`, receiver pid 72016, no interactive window.

The dead-man was tried live at 04:37 (every step OK) and armed as pid 80996. It never fired, and I stopped it at
05:41. Logs: `results/s2/deadman*`.

## Install and deploy

- **Desktop.**
  - The payload hashes matched `payload-identity.txt`.
  - Kept before the update: `%LOCALAPPDATA%\Programs\Strehl-backup-20261211-pre-acceptance`, and
    `...-pre-acceptance-strehl-raw-archive.exe` beside it. No backup was deleted.
  - Update: receiver stopped by path, `source` removed, payload files copied (not its `source`),
    `strehl-raw-archive.exe` updated; the three hashes were verified after the copy.
  - The new receiver is pid 77452 and answers on 8789 (archive format 2). A single RAW from the old host reached
    it ("RAW verified and saved on PC").
- **Host.**
  - The cross-build at 1eab40c10 gave exit 0. The dry run listed the nine expected actions.
  - `install` exit 0: backup `/root/strehl-before-deploy-1796992742`, new MainPID 21293, timer enabled and
    active, heartbeat present, binaries 3033698822f0 / cdafa90821cc.
  - The restart lost the step, marks, error correction and managed power. I put them back (`night.restore`
    and the marks), then placed the test hold program and `holds.json`. The host loaded both holds with no error
    and no watchdog warning.
- **Session desktop.** The installed exe ran headless with `--capture-settings` in my scratch (a copy of the
  owner's settings, now deleted). It connected and relayed verdicts. **Error correction was on in both product
  stacks: no `error_correction_off` in their events.**

## Acceptance

| Line | Result | What was seen |
| --- | --- | --- |
| a1 | **pass** | Admitted with "needs up to 6.1 GB · 56 MB a RAW", and it completed (11 planes). One stale reading: a snapshot taken while the lens moved still showed the previous plan's 1359 GB and "does not fit"; it was correct a few seconds later. |
| a2 | **pass** | Marks 2000..63000, step 1. The desktop's pre-flight and the host's own `start` (409) both refused with "Stack needs up to 27154.64 GB including headroom; only 59.57 GB is free…". Sequence id unchanged, no new folder, no frame. |
| b1 | **pass** | Two runs, 4 + 4 RAWs. Conclusive: 1.001 / 1.005 of B1 / B2 kept (±0.008 / 0.025), no blur (under 0.18 px). Both folders removed; shutter back at 1 s; lamp unchanged. All 8 frames copied (`caps/s2-helper`). |
| b2 | **pass** | Two 1/8 s four-shot runs, back to back: 1.001 / 1.001 (±0.007 / 0.025), conclusive (`results/s2/b2-null.txt`). |
| b3 | **pass** | `cancel-stillness-probe` during the 1 s run gave "The stillness probe was cancelled". The host finished its group, then went idle with transfer "saved" (not failed); the run folder was removed (3 frames copied). A two-plane stack then completed from Start (16 RAWs, error correction on). |
| c1 | **pass** | Lamp lit at 04:40:40; `check_lamp` right after: "The lamp is not steady: 2.66 % rms over 20 frames, largest step 1.36 %". |
| c2 | not run | Dropped first, as ordered (time, then the stop). |
| c3 | not run | No calibration finished (see e), so the plan never got its rung-rule line. |
| c4 | **pass** | `start_capture` during the lamp check: "The capture cannot start: A sequence is running". |
| d1 | **pass** | Order: camera warm-up (11 min; camera on 05:00), then Test line and Heating applied at 05:13:58, settled at +126 s, first frame +136 s; both released at capture end, 05:18:34. Thermostat Off during the stack, Heat after (`heating-hold.log`); the test log shows hold, check, release. The report's "Holds:" line was not checked (nothing developed). |
| d2 | **fail** | SIGKILL of the deployed host's MainPID mid-stack (05:21:12). The releases worked: Test line in 5 s (the restarted host's start-up sweep), Heating in 8 s (the desktop agent); no notice on screen. systemd restarted the host (NRestarts 1), but **the camera did not come back** (first paragraph). The interrupted stack kept 5 + 1 frames, and the partial member (61.9 MB) is kept in `caps/s2-preserved`. |
| d3, d4 | not run | Stopped. |
| e | **partial** | Holds were applied at the calibration's start and kept standing through it and the probe (`plan_view.holds.standing`), then adopted by the next stack and released at its end. **The calibration never finished.** The first try ran from the lens at 56500: "still in focus at the sweep's near end". A second try from 53000 gave "The lens did not reach its position", and a retry from there gave "still in focus at the sweep's far end, 59,000". "Search whole travel" also ended "at the far end, 59,918". This subject is deeper than the sweep's 6000 units. |
| f | not run | Stopped before it. |
| g, g2 | not run | Stopped before it. |

## Session 1, re-read with the final build (installed `strehl-cli.exe`, desktop-cf60f1419c3aadf9)

| Reading | Build of 2787e6e41 (session 1 record) | Final build |
| --- | --- | --- |
| Furnace, the measure's held / released / held | 0.957 ± 0.018 at 1 s; 1/8 s 0.974, no difference; "slow" | **0.935 ± 0.004; 1/8 s 0.953, helps; "fast"; "had not settled 14 min after the hold … no settle time is offered"** |
| Furnace, released against H1 alone | 0.935 ± 0.004 / 0.953 ± 0.009 | the same |
| Control 10-14 against 0-9 | 1.014 ± 0.009, no difference, smallest 3.3 % | the same |
| Control, the furnace layout with the disturbed window | 1/8 s: 1.08 ± 0.11, no difference | 1/8 s: **1.018 ± 0.008, "worse"** (false on a null: judged against H1 only, because H2 "had not come back") |

The final build now agrees with the plain measure on the furnace: fast, not slow. It adds one new false word,
"worse", on the control's disturbed layout. Files: `results/s2/reread-session1-final-build*.`

**Settle.** The 30 s and 120 s settle times used tonight prove function only. Session 1's evidence puts a heating
hold's real settle above eleven minutes (not back 14 min after the furnace stopped), so 120 s is not a
recommendation.

## As left (05:39 to 05:42)

- Thermostat **Heat, 21 C** (read 05:38:52, furnace running).
- Lamp **off** 0.0 W.
- **The camera is on (3.9 W), and the host shows it faulted** ("USB write failed: -7"). It cannot be powered off
  through the host.
- **Host settings not restored**, because that needs a connected camera: error correction off, managed power
  off, step 1, marks unset, no subject. The as-found values are in `results/s2/as-found.json`, and
  `s2.py restore-host` plus the marks put them back once the camera connects.
- `holds.json` and the test program are removed, and so is the test log: no holds, as found. The new
  host (MainPID 23356, after my one service restart) and its timer stay, with heartbeat fresh.
- Installed receiver pid 77452 (new build), with no desktop window. My session desktop is closed, the copier and
  dead-man are stopped, and none of my processes run.
- Captures, 4.72 GB in `C:\strehl-scratch\impl\rig\caps`: six rows in `captures.json`, plus `s2-helper`
  (0.48 GB) and `s2-preserved` (0.06 GB). Nothing of mine is left on D:, which has 56 GB free.

## Rollback commands

- Host: `python tools/sony-control/deploy-pi.py 10.0.0.178 rollback --latest --identity …/pi-admin-ed25519
  --known-hosts …/pi-known-hosts --host-key-alias 10.0.0.187`. It puts back binaries 26ec5d13 / adfa3d52, removes
  the watchdog units and disables the timer. It refuses while the camera reads connected, so the camera must
  first be reset.
- Desktop and receiver: `pwsh -File experiments/frontier-impl-2026-12-10/rig-night/desktop-rollback.ps1`. It
  mirrors the backup back (`desktop-83f6ca522ea01536`) and the archive tool, then restarts the receiver.

Neither has been run. By the root's rule (a capture could not complete, a frame was lost, the host could not
recover the camera) this calls for rolling back, but the cause is a camera wedged by a kill. The old host shares
the same recovery path (the RAM check is older code), and a rollback cannot run until the camera is reset. That
decision is the root's.

## Rollback, as the root ordered (05:41 to 05:50)

- **Host: not rolled back.** The host reads `fault`, connected True, "USB write failed: -7, 0 bytes"; nothing
  is queued and no stack is armed. Both `deploy-pi.py 10.0.0.178 rollback --latest --dry-run` and the real
  command exited 2 with `"refused": "the camera is connected: disconnect it first"`. I did not force it, and I
  sent no plug, power, USB-reset or connect command after the root's message. The new host is still running:
  MainPID 23356, binaries 3033698822f0 / cdafa90821cc, watchdog timer enabled with a fresh heartbeat. The
  session's test program, `holds.json` and test log are removed. What remains of the deploy is the empty
  `/usr/local/lib/strehl-capture/holds` (root, 0755), the two watchdog units, and the backup
  `/root/strehl-before-deploy-1796992742`, which `rollback --latest` uses once the camera can be reset.
- **Desktop: rolled back.** `desktop-rollback.ps1` ran. `desktop-package.json` reads
  `desktop-83f6ca522ea01536` and `Strehl.exe` hashes to befbcf85…, the old package. The receiver archive tool
  is back to the kept copy (8ebdc61a…). The receiver runs alone, pid 82996 (`--capture-receiver`), and
  answers `ok`. No desktop window is open. All three backups are kept, mine included.
- Thermostat read again: Heat, 21 C. Lamp off, 0.0 W. Camera on, 3.9 W, faulted. No process of mine is
  running.

**Not as found (the host settings, in memory only, lost with the restart).** As found: marks 55760 / 56780
(set), step 8, settle 500 ms, approach 128, timeout 120 s, error correction on (max 2), managed power on,
subject outline present (`reference_focus` 22642), ROI 0.8 x 0.8 at 0.1 / 0.1, highlight ladder every 2
(1/20 s, 1/200 s, react on), sequence 151.

Now: no marks, step 1, error correction off, managed power off, no subject. The sequence id counts from 0
since the restart. That is harmless, because run folders are named by time.

Once the camera connects, `found.json`'s values (kept in `results/s2/as-found.json`) can be put back as
`night.restore` does, with the marks set by focusing on 55760 and 56780 and marking.

**Line e and the test set-up.** The session's settings folder held copies of the owner's own `capture.json`
and `capture-lens-memory.json`. The lens travel ends live on the Pi (`lens-travel.json`) and survived the
deploy. Only `capture-plan.json`, `capture-lamp.json` and `holds.json` were the session's own, and none of
them touches the sweep. The sweep's code (`capture-sweep.rs`) has no change since the installed build's
source 3fa3a84c3: `git diff 3fa3a84c3 HEAD` is empty. The "still in focus at the sweep's end" failure,
after one move of half the window, is the same code path there. The likely cause is the subject: the
scarab's head and pronotum span more than 6700 focus units, deeper than the sweep reaches. The one
"lens did not reach its position" came right after a lens move I commanded myself. That is ARGUED, not
measured: the old build's calibration was not run on this subject tonight.
