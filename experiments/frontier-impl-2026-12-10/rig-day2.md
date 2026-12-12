# Lane rig-day2 (2026-12-11): recover the rig, final build, the rest of the acceptance

Brief: [briefs/rig-day2.md](briefs/rig-day2.md). Worktree `C:\strehl-scratch\impl\wt\rig-day2`, branch
`impl/rig-day2` (e74f4a401). Scripts are in [rig-night/](rig-night/): `day2.py` (direct plug, the owner's
settings), `deadman2.py`, `s2.py`, `desk.py`, `pi.py`, `heating_hold.py`. Logs are in
[rig-night/results/day2/](rig-night/results/day2/). Captures are in `C:\strehl-scratch\impl\rig\caps\day2\`.
Labels: MEASURED (seen today), VERIFIED (read in code), ARGUED.

## Part 1: recover and install (10:15 to 10:25)

**Found** (10:15, reads):

- The Pi had been up 17 min. Host MainPID 650, running last night's build (3033698822f0 / cdafa90821cc). Watchdog
  timer active, no `holds.json`, programs folder empty.
- Host settings lost: no marks, step 1, error correction off, managed power off, no subject, no highlight ladder.
- Camera plug off and lamp plug off, both read directly from the plugs. Thermostat Heat 21 C, idle.
- PC: receiver pid 82996 alone, from `desktop-83f6ca522ea01536`. C: 268 GB free, D: 56 GB.

**Dead-man** (`deadman2.py`; MEASURED):

- Before anything else was switched, a direct `Switch.Set off` to the camera plug was tried. The plug was
  already off. It was permitted, and the plug read back off.
- The trial `now` ran at 10:16. Every step was OK except the host settings, which the host refuses without a
  connected camera. That step now connects the camera first, or skips if the settings already match.
- Armed as pid 82696 with a stale limit of 360 s and a deadline of 18:00. After part 2 it was re-armed as
  **pid 78044**, deadline 18:00 only, to hold the rig while I wait for the root.

**Builds** (from e74f4a401, MEASURED):

- `package-desktop.ps1`: exit 0, `desktop-a0bfbfdf3e1a67af`.
- `strehl-raw-archive`: exit 0, 1d10f8e3b9a1….
- Host cross-build: exit 0, "Compiling strehl-capture".

**Host deploy** (`deploy-pi.py install`):

- The dry run listed only the host binary to replace (3033698822f0 → bf3c2fb11c3d). The bridge was unchanged.
- Install: exit 0. Backup `/root/strehl-before-deploy-1797013042`. Heartbeat present.

**Desktop in place:**

- The kept copy `Strehl-backup-20261211-pre-acceptance` already holds `desktop-83f6ca522ea01536`, the
  installed build (hashes equal), so it is the backup.
- Install: receiver stopped by path, `source` removed, the payload copied, hashes verified.
- The new build `desktop-a0bfbfdf3e1a67af` runs as receiver pid 55788 and answers.

**A surprise while restoring the host settings** (MEASURED):

- The camera powered on but would not connect: "Receiver refused the request; retained RAWs have not been
  discarded: 409 … /api/runs/stack-1796995132082-21293".
- The host's `active-journal.json` still named last night's killed run, which I had moved off D:.
- I cut the camera plug first. Then I put the run folder back on D: (my own capture), and the camera connected
  at once. When the host's journal moved on to a later run, I moved the folder back to the caps folder.
- **Moving a killed run's folder off D: blocks the next connect; the host's message names the run.**

**Host settings restored** (`day2.py settings`, read back):

- Marks 55760 / 56780, step 8, error correction on (2), managed power on.
- Subject 22642: the outline taken from a kept manifest of the same subject.
- Highlight ladder as on 2026-12-10.

**Part 1.4:** the camera was powered on through the host (managed power does not wake the camera for a survey
run). It connected, and one RAW reached the new receiver ("RAW verified and saved on PC"). Camera off: plug
read 0 W.

## Part 2

Holds: `pi.py place` installed "Test line" (host, settle 30 s) and "Heating" (desktop, settle 120 s). Both
settle times only prove function. **The evidence of 2026-12-11 night puts a heating hold's real settle above
eleven minutes, and today's measurement put it at about 5 min. Neither supports 120 s as a recommendation.**

The session desktop was the installed exe, headless, with its own `--capture-settings`: copies of the owner's
`capture.json` and lens memory.

| Case | Result | What was seen (MEASURED) |
| --- | --- | --- |
| e | **pass** | With the lens moved inside the subject (58500), the sweep covered it: window 55500..61500, in focus 56247..61288. The pass completed: "In focus 56,112 – 61,332, and past an end"; step 15; f/8 kept (×1.18 over f/5.6). Holds were applied at its start (10:26) and stood through it. Two failures first: lens at 59100 gave "still in focus at the far end" (seed 56100 after its half-window move), and calibrating right after my own lens move gave "The lens did not reach its position" (second time this happens; it passed on retry). |
| c3 | **pass** | The survey's `advice.rung_rule`: ripple 120 Hz, short group 1/15 s, `short_moved_from` null, i.e. nothing moved. No line in the plan, as designed when nothing moves. |
| g | **pass**, with two findings | 20 planes at 1 s from Start: holds adopted, error correction on (2 retakes taken, no `error_correction_off`), complete with 168 RAWs. The desktop developed it (`result.tiff`, `result.four-shot-groups.json` under its final name). `strehl stillness trace` on that record: "nothing disturbed the stand … 0.14 photosite rms", with both "Held by … released at 10:46" lines. **Finding 1:** the render's group line reads "20 groups: 0 assembled from four shots, 9 rebuilt from measured positions, 11 folded as one shot; refused: 19 offsets unmeasurable". **Finding 2:** the Checks summary says "20 stacked from one shot". The two do not agree (9 rebuilt). |
| f | **pass** | "Measure this hold", Heating: held 10:47 to 10:54, released 10:54:45 to 10:59:52 (5 min 7 s; furnace running at the release read and at reads at 10:57:03 and 10:59:03), held to 11:07. Verdict "helps": at 1 s 0.962 ± 0.005 kept, at 1/8 s 0.949 ± 0.015; "fast"; "The stand came back about 5 min after the hold"; settled after 288 s. Its own long/short probe read "no measurable difference" (1.00 / 1.00), as designed. Full state: `measure-follow.log`. |
| c2 | **pass** | Warm lamp (on 21 min): "Lamp steady to 0.26 % rms over 20 frames, largest step 0.88 %". |
| g2 | **pass** | The g stack (168 files) was still on D: after the measurement's 42 probes and the lamp check. |
| d3 | **fail** | Both holds stood with the camera idle; then I killed my desktop. Its watchdog released the heater 9.6 s later (thermostat to Heat, furnace running). **But the host and the relaunched desktop went on showing "Heating held until 12:08", settled.** On "release standing" the host could not release it ("the desktop that holds it is not connected") and after its retries raised the alert "Heating could not be released"; `dismiss` does not apply. The stale record went only with the next host restart. A stack started in that state would have believed the heater was off. |
| d2 | **fail** (camera) | Test line stood, camera idle and connected, host idle (no pending frames). SIGKILL of MainPID: systemd restarted the host, and the start-up sweep released the hold **5 s** after the kill. **The camera did not come back: "USB write failed: -7, 0 bytes"**, as last night, so the cause is not a download in flight. After the plug cut the host still read `fault`, connected, and refused power-on and connect. It needed the plug cut **and** a host restart; then the camera connected and took a frame. |
| d4 | **pass** | Both holds stood, camera idle; Pi rebooted. Heating released by the desktop on lost contact after **29 s**. The host was back about 16 s after the reboot, and its start-up sweep released Test line. The camera connected at the first try and took a frame. No watchdog warning. |

## As left (11:18, read back)

- Camera plug **off**, lamp plug **off** (read directly). Thermostat Heat 21 C.
- Host bf3c2fb11c3d, settings restored (marks, step 8, error correction 2, managed power on, subject 22642,
  ladder).
- `holds.json` and the test program removed.
- Receiver `desktop-a0bfbfdf3e1a67af` running alone. My session desktop is closed. The dead-man is armed for 18:00.

Captures: `caps\day2` (rows in its `captures.json`):

- the frame at part 1.4;
- the g stack, 6.9 GB;
- the frames after d2 and d4.

Last night's killed run is back in `caps`.

## Rollback (not run)

- Host: `deploy-pi.py 10.0.0.178 rollback --latest` with the SSH options. It puts back 3033698822f0 (last
  night's build); last night's own backup holds the build before that.
- Desktop: `pwsh -File experiments/frontier-impl-2026-12-10/rig-night/desktop-rollback.ps1`, back to
  `desktop-83f6ca522ea01536`.

## Clock times of part 2 and the plug cuts (added after the root's request)

| Case | Times (local, 2026-12-11) |
| --- | --- |
| e | 10:26:00 first try failed 10:27:16 (far end); 10:28:3x try failed ("lens did not reach"); 10:28:39 retry: sweep, test, survey, compare, **done 10:40:55** |
| c3 | in that calibration's survey, 10:31 to 10:40 |
| g | Start 10:41:37, complete 10:46:23 (holds released 10:46:23), developed by 10:47 |
| f | start 10:47:25; held to 10:54:45; released 10:54:45 to 10:59:52; held to 11:07:05 (verdict) |
| c2 | 11:07:27 to 11:08:24 |
| g2 | stack checked on D: at 11:07:2x and 11:08:30 |
| d3 | holds stood 11:08:58; desktop killed 11:09:19.7; heater released by its watchdog 11:09:29; stale "held" shown through 11:11:36; release standing 11:11:43, failing; alert 11:14:27; record gone at the host restart 11:15 |
| d2 | Test line stood 11:14:46; host SIGKILL 11:15:00; released 11:15:05; camera fault seen 11:15:16; **plug cut 11:15:30**; host restart 11:16:2x; connected; frame 11:16:39 |
| d4 | holds stood 11:16:45 to 11:16:51; reboot asked 11:17:06; host back 11:17:22 (Test line released by its start-up sweep); Heating released 11:17:35; frame 11:18:01 |

**How the camera's plug was cut.** Both times (10:21:00 at the part-1 connect refusal, and 11:15:30 in d2) it was
`python experiments/frontier-impl-2026-12-10/rig-night/day2.py plug camera off`. That is an HTTP RPC from this PC
straight to the camera's Shelly plug: `Shelly.GetDeviceInfo` checks the device id against `bench.py`'s role, then
`Switch.Set` with `on=false`, then `Switch.GetStatus` reads it back (output false, 0 W). The permission system
refused nothing. The same call, with the plug already off, ran first at 10:16:43 as the permission check.

**The report of parts 1 and 2** was refused by the hand-back tool (one report per run) and sent to the root by
message instead. Its content is this record's part 1 and part 2 tables, with the decisions asked: keep or roll
back given d2 and d3, and part 3. The root's answer: keep for now, re-test d2 and d3 on a new build about 15:30,
and roll both back by 17:15 if they do not pass.

## Part 3 (from 11:23)

### c. The dense stack: the plan, stated before it was taken

- **Centre 59824**, the calibration's busiest position: the most kept tiles of fine detail in its sweep and
  survey.
- **Span 59524 to 60124**: 600 focus units, 5.5 times the calibration's sharp depth of 109 units, the
  through-focus width of the finest band it measures.
- **Step 4**, a quarter of the calibrated 15, rounded: **151 planes**, four-shot, **604 RAWs**.
- f/8, ISO 100, 1 s, no highlight ladder, heater held off and the stand settled first.
- **Expected size about 31 GB** (51 MB a RAW, from the morning's 1 s stack), under the 60 GB cap; C: keeps over
  120 GB free.
- Taken as four consecutive survey-kind runs of at most 40 planes (`fr.py dense`). One product stack of 604 RAWs
  is refused by the host's admission (604 × 168 MB > D:'s 55 GB). Each run is moved to `caps\day2` as it ends.
  It is not stacked here: the RAWs are what matters.

### A false firing of my dead-man (11:26:39), fixed

The dead-man read the heartbeat file while a writer had just truncated it. `int('')` failed, the read was
counted as "no heartbeat" (age inf), and it fired. It then ran the end state as designed:

- thermostat to Heat at 11:26:47 (the furnace stayed idle);
- host settings already matched, so it left them alone and did not power the camera for them;
- lamp off, camera off through the host, both plugs read off;
- holds file already gone.

Nothing was harmed. The first part 3 wait was cut short.

Fixed in 11:28:
- `nl.beat` now writes the heartbeat atomically (a temporary file, then `os.replace`).
- `deadman2.age` reads again on a bad read and counts only a missing file as "no heartbeat".

Re-armed as pid 78200. Part 3 restarted at 11:28: heater held off at 11:28:23, camera on 11:28:29, lamp
11:28:38.

### c. The dense stack, taken (MEASURED)

**11:41:42 to 12:00:12**, after the heater had been held off since 11:28:23 (furnace last running before 11:18)
and the camera had been on since 11:28:29.

- 151 planes, 59524..60124 at step 4; f/8, ISO 100, 1 s, four-shot, no ladder. **604 RAWs, 29.39 GB**, all
  complete.
- 7.25 s a plane. The PC was busy with the three software lanes' renders: host load was not sampled by
  `fr.dense`.
- The thermostat read Off and idle at every read (`thermostat.jsonl`).

| Run | Planes | Folder (`C:\strehl-scratch\impl\rig\caps\day2\`) | RAWs | GB |
| --- | --- | --- | --- | --- |
| 1 | 59524..59672 | `stack-1797018102476-643` | 152 | 7.351 |
| 2 | 59676..59824 | `stack-1797018380337-643` | 152 | 7.386 |
| 3 | 59828..59976 | `stack-1797018658269-643` | 152 | 7.417 |
| 4 | 59980..60124 | `stack-1797018940501-643` | 148 | 7.241 |

They are survey-kind runs: one consecutive sweep, split only by the host's admission. Rows in `caps\day2\captures.json`
(tag `D2-dense`). Not stacked.

### a. The settle curve, series 1 (MEASURED; `results/day2/settle/D2-a1-settle-curve.*`)

**Set-up.**

- 12:00:15 to 12:38:27, one single 1 s RAW (ISO 100, f/8) at 59824 every 20 s: 115 frames, 5.62 GB, tag
  `D2-a1-settle` in `caps\day2`.
- The heater was held off from 11:28.
- It was released at 12:03:15, with the room at 20.5 C: the furnace ran from the first read.
- It was held off again at 12:08:35. The first idle read came at 12:08:42.

**The reading.** `an_settle.py` takes the installed CLI's `stillness powers` per frame, sums B2 over the 88
tiles clear in every frame, and divides by the mean of the 9 frames before the release. Their scatter is
sd 0.008.

| Time | B2 kept |
| --- | --- |
| Before the release | 0.99 to 1.01 |
| The frame at the release | 0.74 |
| Furnace running, first 2 min | 0.88 to 0.95 |
| Furnace running, last 3 min | **0.12 to 0.13** |
| 33 s after the stop | 0.89 |
| 1.5 to 7 min after the stop | 0.96 to 0.99 |
| 7.5 min | one frame at 0.61: a disturbance, not the furnace, which was idle |
| 7.5 to 18 min | 0.955 to 0.987 |
| From about 18.5 min | 0.98 to 1.00 |

**Settle.** By the strict rule, the first frame after which every three-frame mean stays at or above 0.98, the
stand came back within 2 % **23 min after the furnace stopped**. That rule is set off by single low frames at
16.5 and 21.5 min (0.955, 0.954). Without them it is about 18.5 min. It was within 4 % from 1.5 min on.

**The furnace's cost while it runs** is far larger here than in the night's 1 s probes (0.935). These are single
frames at 59824, the pronotum's edge, while the night's probes were four-shot groups at 56500 on the head.
Whether this is the stand or the subject moving in the furnace's air is not established (UNVERIFIED).

### b. The hold in a finished picture (MEASURED)

Both are plan-kind stacks through the host's own Start: 59624..60004, step 20, 20 planes, 1 s ISO 100 f/8,
four-shot, no ladder, 80 RAWs each. **No desktop was connected, so both ran without error correction (each logs
`error_correction_off`).**

| Stack | Folder (`C:\strehl-scratch\impl\rig\caps\day2\`) | Time | Heater and furnace | Size |
| --- | --- | --- | --- | --- |
| held, stand settled | `stack-1797021511920-643` (tag `D2-b-held`) | 12:38:31 to 12:41:02 | held off since 12:08:35 (furnace idle at every read; 30 min after the last stop, settled by the curve above) | 3.90 GB |
| furnace running | `stack-1797021674712-643` (tag `D2-b-furnace`) | 12:41:14 to 12:43:44 | released 12:41:04 (room 20.5 C), furnace running at every read from 12:41:09 to 12:43:44; held off again 12:43:46 | 3.89 GB |

The two are back to back, 12 s apart. The set point was not raised: the owner's thermostat script has no target
command, and releasing the heater with the room under its 21 C target made the furnace run, as the log shows.

### a. Series 2: the set-up changed to start on a settled stand

The chain first planned a 12 min wait after the pair's furnace run (stopped 12:43:46). By series 1 the stand is
then still 2 to 3 % down, so series 2's "still" frames would not have been still. I stopped my chain at 12:44
(only its wait was running) and started another: wait to 13:03, then 5 min of still frames, about 24 min after
that stop, then release for 5 min, then 30 min after.

The second chain stopped at once (12:44:34). Two threads of one process (the main thread's beat and the
heartbeat thread) wrote the same temporary heartbeat file. Windows refused the second writer, the error ended
the wait, and the chain's last step ran "down": lamp off, camera off through the host, managed power on. All read
back off.

Fixed: `nl._write_beat` now uses one temporary file per thread, retries a refused write and never raises. Four
threads beating 200 times each left no error and no stray file. Restarted at 12:45: camera on 12:44:59, lamp
12:45:09, heater still held (since 12:43:46).

Series 2 starts at about 13:03. Its "still" frames come 19 to 24 min after the pair's furnace stop, with the lamp
on 18 min. The lamp and camera were cycled at 12:44, so they are not on the same footing as series 1.

The pair's product stacks left the host's marks at 59624 / 60004, and the subject outline read null afterwards.
The chain puts the owner's settings back (`day2.py settings`) before it powers down.

### a. Series 2 (MEASURED; `results/day2/settle/D2-a2-settle-curve.*`)

**Set-up.** 13:03:13 to 13:43:18 at 59824, 121 frames. Released at 13:08:13 with the room at 20 C; the furnace
ran. Held off again at 13:13:13 (first idle read 13:13:18). The 15 still frames read 1.00 to 1.01, sd 0.006.

| Time | B2 kept |
| --- | --- |
| Furnace running | 0.96 at the start, then **0.15 to 0.18** |
| The stop | 0.89 |
| 1 to 4 min after | 0.92 to 0.98 |
| 4 to 10 min | 0.94 to 0.96 |
| About 11 min | 0.996 to 0.998, briefly |
| 13 to 25 min | 0.91 to 0.98 |
| From about 28 min | 0.975 to 0.999 |

**Settle.** By the strict 2 % rule the stand is back only **about 28 min** after the stop, at the end of the
series. It was within 5 % from 2 min on, apart from single frames.

**The two series' caveat.** In series 2 the camera had been switched on at 12:45, only 18 min before its first
frame. The camera's own warm-up drift (about 10 px with a 6.7 min time constant, the host's warm-up law) may add
a slow fall at a fixed focus position. Series 1 had a camera warm for 32 min. **Read together: the furnace costs
most of the fine detail while it runs at this position and shutter (0.12 to 0.18 kept, two runs). The detail is
back within 5 % in 2 min, but within 2 % only after 18 to 28 min.** A heating hold's settle should be read from
that: 20 to 30 min for 2 %, about 2 min for 5 %. Two runs, one subject and position.

## The fixed build (integration 696f7c774), re-test (from 13:43)

**Installed.**

- Host: `strehl-capture-headless` 9521f8a7… and `strehl-sony-ptp` fa00af42…, the integration worktree's
  cross-build. The dry run listed only the two replaces. Install exit 0 at 13:43:57; backup
  `/root/strehl-before-deploy-1797025436` (this morning's build); this morning's own backup
  `/root/strehl-before-deploy-1797013042` holds yesterday's.
- Desktop: `desktop-aadab551aec3e408`, built in this worktree from the merge of 696f7c774 (60984a640). Installed
  in place at 13:44 with the backup `Strehl-backup-20261211-pre-fixed` (this morning's `desktop-a0bfbfdf3e1a67af`).
  Yesterday's is in `-pre-acceptance`. Receiver pid 49144.
- **Managed power after the deploy read off.** The build before it did not save the setting, so nothing could be
  restored. After step 2's kill and restart it read **on**, as set. That is MEASURED for the build's own restarts.

| Step | Time | Result (MEASURED) |
| --- | --- | --- |
| 1 | 13:44:52 to 13:45:26 | **pass**. The camera was powered on through the host and connected by itself. Settings restored. One four-shot group (4 RAWs, `caps\day2\stack-1797025503742-3155`). Disconnect read "Disconnected". Camera plug and lamp still on (Disconnect does not power off). |
| 2 | kill 13:45:40 | **pass**. Managed power on, camera connected and idle, heartbeat 0.3 s old. SIGKILL of MainPID 3155. Plugs read directly every 0.5 s: **camera cut after 5.6 s, lamp after 6.2 s** (the restarted host's start-up sweep). Its message: "Strehl stopped while it managed the camera's power: at this start it switched the camera and the light off. Connect to switch the camera on." Managed power read on. **One Connect** (13:46:19) brought the camera up, and a four-shot group followed (13:46:50). No second restart. |
| 3 | kill 13:47:02 | **pass**. A runtime drop-in set `Restart=no`; MainPID 3312 killed; the host stayed dead. **Camera and lamp cut after 19.1 s** (the timer's pass at 13:47:21). The drop-in was then removed, `daemon-reload` run (Restart=on-failure read back), and the host started (MainPID 3670). |
| 4 | Start 13:49:39, end 14:07:4x | **pass**. 20 planes, 56300..56680 step 20, 1 s, from the desktop with managed power on. The host waited for the camera's warm-up (about 12 min), then captured. The camera plug read on in all 439 plus later samples while busy. **Camera and lamp off right after the end** (read 14:07:45). No `error_correction_off`. |
| 5 | stop 13:48:0x, start 13:48:13 | **pass**, with one stale line. Clean `systemctl stop`, camera plug read off. Plug switched on at the plug (direct Shelly `Switch.Set on`, 13:48:10). Host started: **no cut** in 40 s, and the state read "The camera's plug is on and was not switched on by Strehl: it is left on." Then I switched it off at the plug (13:49:09). The host's message still said the plug was on afterwards: stale. |
| 6 | | not needed: no step left a camera that did not answer. |
| 7 | desktop killed 14:11:46 | **fail** (the desktop's buttons). Heating stood as a standing hold (applied 14:11:27, token Heat). My desktop pid 54056 was killed. **The heater went back to Heat 7.2 s later** (its watchdog). The host read **"unknown"** from about 12 s on, not "held". A relaunched desktop showed "Heating: its desktop was lost, state unknown" and did not clear it. **Dismiss was refused by the desktop: "That hold has no reminder to put it back"** (`capture-holds.rs` around line 878 accepts Dismiss only for an ask hold's reminder). **Release standing was refused: "No hold is kept standing".** Only the host's own commands cleared it: `hold_release_standing` raised the unknown alert, then `hold_dismiss` gave "state unknown, dismissed" (14:15:11). |

**A mistake of mine in step 7's set-up** (14:08 to 14:11). I first stood the hold with the heater found **Off**, left
that way by part 3. The token was "0", and my wrapper's `check` read Off as "held". So after a successful release
the host retried it ("`check` still reads held after `release`"), and the retries set the heater Off again at
14:09:58, after I had put it to Heat. The fix: the wrapper's `check` now answers "released" for a token of "0" when
the heater reads Off, and "unknown" otherwise. That was the test's set-up, not the product. Step 7 was then run
with the heater at Heat.
| 8 | Start 14:15:39, holds 14:29:12, settled 14:31:29, first frame 14:31:40, end 14:32:43 | **pass**, with one note. A 5-plane stack (56300..56380, step 20) from the desktop with both holds. The host waited for the camera's warm-up (about 13 min; managed power had cycled the camera after step 4). Then Test line and Heating were applied (heater Off, token Heat), settled 137 s, 5 planes taken (20 RAWs plus the ladder's, 44 files), both released at the end (heater back to Heat at 14:32:41, test log "release"). Camera and lamp off after. Thermostat Heat 21 C. **Note:** this stack logged `error_correction_off` ("no check from the PC within 15 s") at its group 1, though the relaunched desktop's checker followed it and relayed verdicts. Step 4's stack had error correction on throughout. The PC was busy with other lanes' renders (UNVERIFIED as the cause). |

Part 3 is complete: c, b and a twice (above). Rig at 14:33: camera plug off, lamp plug off, thermostat Heat 21 C, error correction on (2), managed power on.
**Not yet restored**: steps 4 and 8 left marks 56300 / 56380, step 20, and the subject outline null. The host takes
these only from a connected camera, so they are put back at the final restore (and by the dead-man at 18:00).
`holds.json` and the test program are still on the Pi for the re-test of step 7 on the next build. The dead-man is
armed for 18:00.

At 14:36 the owner settings were put back (marks 55760 / 56780, step 8, subject 22642, error correction on, managed power on; camera and lamp off after). While I wait for the next build the dead-man watches only the 18:00 deadline (pid in deadman2-watch.out), since nothing on the rig is on.

### Step 8's `error_correction_off`: what the logs show (no new capture)

Sources:
- the stack's `events.jsonl` (`caps\day2\stack-1797027339439-3769`);
- the desktop checker's `%LOCALAPPDATA%\strehl\warpmaps\follow\stack-1797027339439-3769-aadddcd15070045f.log` and `.jsonl`.

**The checker had registered long before the first group.** The relaunched desktop (14:12:5x) started its checker
on the run when the run was created at 14:15:39 ("following D:\StrehlCaptures\stack-1797027339439-3769 …
0 planes already checked"). That was 15 min before the first exposure: the stack waited out the camera's warm-up
and the holds' settle first. Its journal holds verdicts for all eleven groups, and it relayed them
(`relaying_verdicts: true`). Its lock file is dated 14:15:41.7, 2 s after the run was created.

**It missed on speed, by about one to two seconds.**
- The host gave up on group `ptp-4257-4`, the second plane's base group (buffered 14:31:55.4), at 14:32:11.5:
  15.8 s later, against its 15 s limit (`VERDICT_WAIT`).
- The checker checks groups one at a time, in order. Before that group it had to finish the first plane's
  base group (buffered 14:31:40.3, 7.26 s to check) and that plane's two highlight groups (buffered 14:31:44.0 and
  14:31:48.4, 2.76 s and 8.88 s). Only then did it reach `ptp-4257-4`, which took 11.16 s.
- So even if each check started the moment its group was durable, `ptp-4257-4`'s verdict was ready no earlier than
  about 14:32:10.2. That is the sum of the queue: 14:31:48.4 + 8.88 s → 14:31:57.3, then + 11.16 s → 14:32:08.4,
  plus the receipts' arrival. The relay and the host's poll between planes then put it past 14:32:11 (DERIVED from
  the logged check durations; the log carries no clock times of its own).

**Why the checks were slow.** The PC was busy with the three software lanes' renders (UNVERIFIED as the cause):
2.5 to 11 s a group, against the 1.5 to 2 s the host's own comment states. In step 4 (14:01 to 14:07) the same
checker kept up and error correction stayed on.

**For a software lane:**
- The 15 s limit counts from a group's capture, but the checker serialises highlight groups ahead of the next
  base group. With a ladder on every second plane, a base group's verdict waits behind up to two highlight
  checks. Under load that alone can exceed 15 s.
- Candidates: check base groups ahead of highlight groups; start the limit when the checker takes the group; or
  extend the limit while the checker reports progress.

## Build 9b60eddc4 (code 9f312011b), re-test (from 15:09)

**Installed.**

- Host `strehl-capture-headless` e899e438… (bridge fa00af42… unchanged). Deploy exit 0, host restarted 15:09:28;
  backup `/root/strehl-before-deploy-1797030567` (696f7c774's).
- **Managed power read on after this deploy: it was kept across the restart.**
- Desktop `desktop-1ad57166b2e10e96`, built here from the merge (ed208d0df). Installed in place at 15:22 with the
  backup `Strehl-backup-20261211-pre-9b60` (696f7c774's `desktop-aadab551aec3e408`). Receiver pid 68692.

| Step | Time | Result (MEASURED) |
| --- | --- | --- |
| 1 | 15:09:51 to 15:10:22 | **pass**. One Connect (connected after 9 s); one four-shot group, 4 RAWs (`caps\day2\stack-1797030601007-5136`); Disconnect read "disconnected". |
| 2 | stop 15:10:3x, start 15:10:39 | **pass**. Clean stop with the camera off. Plug switched on at the plug (15:10:38). Host started: no cut in 30 s, line "The camera's plug is on and was not switched on by Strehl: it is left on." Plug switched off at the plug (15:11:13): **the line cleared at the next read** ("Connect the camera by USB in Remote Shoot mode."). |
| 3a | stood 15:23:19, desktop killed 15:23:36 | **pass**. Heater restored by the desktop's watchdog at 15:23:47 (11 s), the host read "unknown". Relaunched desktop: "Heating: its desktop was lost, state unknown". **Release now** (`hold release-lost`, 15:24:28): the desktop ran its release (no token), heater Heat 21 C (read back 15:24:50), the hold reads **"released", ended by hand**, desktop "Heating released", no alert. |
| 3b | stood 15:25:1x, desktop killed 15:25:20 | **pass**. Heater restored by the watchdog at 15:25:32 (12 s), the host read "unknown". Relaunched desktop: **Dismiss** (15:26:20) ran nothing; the hold reads **"dismissed"**, desktop "Heating: state unknown, dismissed", no alert, heater Heat 21 C (15:26:37). The phone page reads the same host state. |
| 4 | Start 15:26:59, holds 15:40:31, settled 15:42:45, end 15:43:58 | **pass**. A 5-plane stack from the desktop with both holds; it waited out the camera's warm-up first. Test line and Heating applied, settled 134 s, released at the end; heater Heat 21 C (read 15:44:04). No `error_correction_off`. Camera off after. The dismissed record of 3b did not stop the hold being applied again. Stack `caps\day2\stack-1797031619511-5298`. |

## The owner's standing heating hold (from 15:44)

**What was set up** (the owner's real settings this time):

- **Desktop program**: `%LOCALAPPDATA%\Strehl\hold-programs\heating-hold.py`, a copy of
  [rig-night/owner-heating-hold.py](rig-night/owner-heating-hold.py). `hold` prints the mode found, then sets
  Off. `release` always sets **Heat** (the thermostat keeps its own 21 C; the script has no target command).
  `check` returns 0 for Off (held), 1 for Heat (released), 2 otherwise. One log line per call goes to
  `heating-hold.log` beside it.
- **Desktop holds file**: `%LOCALAPPDATA%\Strehl\holds.json`, new. There was none before, so there was nothing to
  back up. It holds `Heating`: the python exe, the program, its hold, release and check, `timeout_s` 60. Only paths:
  no key, address or pairing data. The thermostat script reads its own protected pairing as before.
- **Host holds file**: `/etc/strehl-capture/holds.json` (root 0644) holds only `Heating`: route `command`, on the
  desktop, **settle 120 s**, **cap 90 min**, when always, **if it fails: do not start**. My test file is kept in
  `/root/holds.json.rig-day2-test-1797032678`. The test program and its log are removed; the programs folder is
  empty. The host loaded it with no error.
- **Settle 120 s**: the 2 minutes tested. The two settle series give 2 to 5 min for 5 %. For 2 %, 20 to 30 min
  would be needed (see part 3).

**The reviewer's conditions, checked first:**

1. **Release is safe when the hold was never applied or already released.** VERIFIED (code) and MEASURED:
   `release` only sets Heat and reads it back. Run at 15:44:55 with the heater already on Heat: exit 0, read back
   Heat 21 C.
2. **A working check of the real state.** The format offers `check`, and the program reads the thermostat:
   exit 0 Off (held), 1 Heat (released). MEASURED 15:44:56: exit 1 with the heater on Heat.
3. **One desktop instance at the end.** My scratch desktops are closed. The owner's receiver (`Strehl.exe
   --capture-receiver`) is the only Strehl process when I finish. The proof's headless desktop is closed after the
   proof.
4. **The timed backstop**, argued from the configuration and the code. It is real for every case except losing the
   PC itself:
   - Desktop dies, host alive: its detached watchdog releases on the owner process's death, 7 to 12 s
     (MEASURED three times today).
   - Host dies, desktop alive: the desktop's agent releases after 30 s without contact (`lost_after`; MEASURED 29 s
     in d4).
   - Desktop and host both gone: the desktop's detached watchdog still runs and releases in 7 to 12 s. Independently,
     its record carries a deadline of the cap plus 4 min (`hold-desktop.rs`: 90 + 4 = 94 min). Every watchdog pass
     and every start-up sweep releases a record past its deadline (`hold.rs` `sweep`, "deadline").
   - **Not covered: the PC itself losing power or crashing, so that the watchdog dies too.** Then nothing
     releases until a desktop starts again (its start-up sweep). The thermostat has no timed hold of its own, and
     the owner's script cannot set one. So in that one case the heating stays Off until the PC is back and a desktop
     opens. ARGUED.

**The proof with the owner's own settings** (MEASURED; headless desktop on `%LOCALAPPDATA%\Strehl\capture.json`,
started the normal way with `start_capture`):

- Start 15:45:39, a 5-plane stack 56300..56380 at step 20, 1 s. It waited out the camera's warm-up.
- **Heating applied 15:59:12** (heater Off, found Heat), **settled 16:01:24** (120 s), frames, **released 16:02:38**
  at the end ("capture_end").
- **Thermostat read Heat, target 21 C at 16:02:46**, furnace running. No `error_correction_off`. Camera off after.
- Stack `D:\StrehlCaptures\stack-1797032739292-5298` (moved to `caps\day2` later).
- The desktop's hold list shows the one entry: "Heating, command on this desktop · settle 120 s · at most 90 min ·
  if it fails: do not start". The host lists it with the warning "Heating is run by a desktop: if none is
  connected at the start, it fails (the stack will not start)".

**A capture with no desktop open** (MEASURED, 16:03 to 16:17). The proof's desktop was closed; only the
receiver ran. Start was sent from the host's API, as the phone page sends it:

- The host accepted it and first waited out the camera's warm-up: 13 min, the camera having been off.
- It lit the lamp, then stopped: **"Not started · Heating: no desktop that runs this hold is connected; the capture
  did not start"**. No frame was taken (an empty run folder, kept as `caps\day2\stack-1797033849879-5298`), and the
  heater was never touched.
- **Finding:** the refusal comes only after the warm-up wait and the lamp. The host could say so at Start, since its
  hold list already warns: "Heating is run by a desktop: if none is connected at the start, it fails (the stack
  will not start)".
- For the owner: with this hold, a capture runs only with the desktop open. A phone-page or scheduled start with the
  desktop closed is refused, without frames.

**State at 16:18** (read back):
- Camera plug off, lamp plug off. Thermostat Heat, target 21 C.
- Host e899e438 with the owner's settings (marks 55760 / 56780, step 8, error correction on (2), managed power on,
  subject 22642) and the Heating hold file; no hold applied.
- Desktop and receiver `desktop-1ad57166b2e10e96`: the receiver pid 68692 is the only Strehl process.
- Dead-man pid 76624 runs the end state at 18:00, and keeps the owner's hold files.

My dead-man no longer removes `holds.json`: the owner's hold is now intended. At 18:00 it releases any standing hold
and reads what is held.

**Rollbacks kept:**
- Host: `deploy-pi.py 10.0.0.178 rollback --latest` puts back 696f7c774's 9521f8a7 (backup
  `/root/strehl-before-deploy-1797030567`). Earlier: `-1797025436` (this morning's bf3c2fb1), `-1797013042` (last
  night's 30336988), `-1796992742` (yesterday's 26ec5d13). A named folder is given as `rollback <folder>`.
- Desktop: `desktop-rollback.ps1 -Backup <folder>` with `Strehl-backup-20261211-pre-9b60` (696f7c774),
  `-pre-fixed` (this morning) or `-pre-acceptance` (yesterday).
- **The owner's hold needs this build. Before a rollback, remove `%LOCALAPPDATA%\Strehl\holds.json` and
  `/etc/strehl-capture/holds.json`. The Pi's test copy is in `/root`.**

## Defect: with its desktop closed, a desktop-run hold refuses the capture only after the warm-ups

**What happened** (MEASURED, 16:04:09 to 16:17:30):
- Start was sent from the host's API with no desktop open. The owner's only hold is `Heating`, on the desktop,
  if it fails: do not start.
- The host accepted the Start and waited 12 min 50 s in the camera's warm-up ("Warming the camera · drift under
  0.2 px/min").
- It then switched the studio light on and waited its 10 s ("Studio light on · warming for 10 s").
- Only then did it refuse: "Not started · Heating: no desktop that runs this hold is connected; the capture did not
  start".
- No frame was taken, the heater was never touched, and an empty run folder was left
  (`caps\day2\stack-1797033849879-5298`).

**What is checked when** (VERIFIED, by reading the code):
- In the start path (`worker.rs`, around lines 2595 to 2655), the camera's warm-up (`warm_camera`) and the light's
  (`warm_light`) run first.
- The holds are applied after them, on purpose ("A stack's holds go on after the warm-ups, so they last no longer
  than they must"), through `Holds::begin`.
- `begin` asks each `on: desktop` hold of a connected desktop. With none, `hold.rs` (around line 2469) answers
  "no desktop that runs this hold is connected". Under `on_fail: stop` that is `hold_refused`, and the run ends.
- The host knew this at Start. Its holds state already carries `desktop_connected: false` for the entry and the
  standing warning "Heating is run by a desktop: if none is connected at the start, it fails (the stack will not
  start)".

**Where the check should move:**
- To the Start admission, beside the storage admission: before the run folder is made, before the warm-up and
  before the light.
- For each enabled hold that the plan's shutters make apply (`when`), with `on: desktop` and `on_fail: stop`, and
  no desktop that runs it connected: refuse the Start with the same sentence. Make no folder and switch nothing
  (the same 409 path as "Stack needs up to … GB").
- `on_fail: continue` holds would still be started and marked as today.
- The phone page and the desktop's pre-flight could show the same refusal before Start. The desktop's pre-flight
  is moot when it is the desktop that is missing; the phone page and schedules are the cases that hit it.
- The applying itself stays after the warm-ups, so a hold lasts no longer than it must. Only the "is anyone there to
  apply it" check moves forward.
- A desktop that disconnects during the warm-up would still fail at the apply, as now. That is correct, and rare.

## A timed hold on the thermostat: not available (16:2x)

The owner's thermostat script runs a `capabilities` pass. It is read-only and printed here only as names and
permissions, no values. The thermostat's HomeKit service exposes **only**:
- `HEATING_COOLING_TARGET`: modes Off, Heat and Cool;
- `TEMPERATURE_TARGET`: 10 to 32 C;
- `TEMPERATURE_UNITS`;
- current temperature and state;
- a name.

There is no hold duration, timer, schedule or temporary-hold characteristic, and the script has commands only for
read, capabilities and the three modes. **So the apply cannot set a hold that expires by itself, and nothing was
changed.** A PC crash or power loss during a capture leaves the heater off until Strehl (a desktop) starts again
and its start-up sweep restores it. Any timed hold the thermostat may offer through its maker's own app or cloud is
not reachable through this local pairing (UNVERIFIED, not looked at).

**Final state (16:2x):**
- Camera plug off, lamp plug off. Thermostat Heat, target 21 C.
- Host e899e438 with the owner's settings and the Heating hold file. Desktop and receiver
  `desktop-1ad57166b2e10e96`, receiver pid 68692, the only Strehl process; no session desktop of mine is running.
- The dead-man (pid 76624) runs the end state at 18:00.

## The owner's hold changed to Heat at 15 C (16:21, the root's instruction)

- **Before:** apply set the mode to **Off**.
- **Now:** apply keeps **Heat with a target of 15 C**; release sets **Heat 21 C**.
  - `check`: 0 when Heat with a target of 15.5 C or less, 1 when Heat with a target of 20.5 C or more, 2 otherwise.
  - The mode and target are written by a new helper, `%LOCALAPPDATA%\Strehl\hold-programs\t6-heat-target.py`
    (source [rig-night/owner-t6-heat-target.py](rig-night/owner-t6-heat-target.py)). It imports the owner's
    `t6_local.py`, uses its protected pairing in memory only, writes mode and target in one request, and prints
    only the reading. Targets outside 10 to 23 C are refused.
- **Backup first:** `%LOCALAPPDATA%\Strehl\hold-programs\backup-20261211-1625\` (the previous `heating-hold.py`
  and `holds.json`; the latter is unchanged).
- **Proof** (MEASURED, the hold's own commands):
  - `hold` at 16:21:37 printed the token "1/21". It read back Heat, target **15 C**, furnace **not running**, indoor
    21 C. `check` gave 0 (held); a separate read at 16:22:05 gave the same.
  - `release` at 16:22:10 read back **Heat 21 C**, furnace running; the read at 16:22:14 gave the same.
- **The margin:** the room read 21 C at the apply. The furnace starts only below the target, so the house would have
  to cool 6 C before it ran during a capture. Today, with the heater held for 25 to 55 min in part 3, the room fell
  at most 1 to 1.5 C (21 to 20 C or 19.5 C).
- With a PC crash during a capture, the house is now held at 15 C, not unheated, until Strehl starts again and
  restores 21 C.
