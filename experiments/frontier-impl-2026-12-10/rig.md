# Lane rig: the day session of 2026-12-10

Brief: [briefs/rig.md](briefs/rig.md). Drivers: the frontier round's `fr.py` / `night.py` / `rigx.py`
(`experiments/frontier-2026-12-10/rig/`, unchanged), run from this worktree, with this lane's thin layer
in [rig/](rig/):

| Script | What it does |
| --- | --- |
| `day.py` | `up` (camera on, connect, lamp untouched, managed power off), `singles`, `groups`, `dark`, `move`, `adopt` (rows `fr.py product` wrote), `load`. Captures kept in `C:\strehl-scratch\impl\rig\caps` with `captures.json` there; host CPU load (and, where asked, a thermostat read) with each capture |
| `deadman.py` | the dead-man restore (heater as found, host settings as found if connected, lamp and camera off, managed power as found); `now` or `HH:MM` |
| `hold.py` | C: C3's probe (3.2 s ISO 100 and 0.4 s ISO 800 four-shot groups) at one position through heater phases, thermostat logged every 20 s |
| `lvl.py` | sanity levels of one capture folder (whole-frame mean per frame over the median, rms, neighbour step, trend, clipped share) |
| `annotate.py` | completes `captures.json` with the fields the brief asks for |
| `finish.py` | the restore by hand, every item read back |

Results in [rig/results/](rig/results/): `captures.json` (a copy of the one beside the frames),
`series.jsonl` (the driver's event log: every command, lamp, heater and run), `C-hold-thermostat.jsonl`,
`heater-switches.json`, `lamp-on.json`, `levels.json` (`lvl.py` per folder), `deadman.log`,
`as-left-state.json`. No thermostat pairing data, key or address is in any of them (checked by grep).

Nothing was deployed, installed, built or rendered; the GPU was not used. Host load (PC CPU over 1 s
before each capture) was 87 to 100 % until 16:37, then 32 to 98 % (the build lanes).

## As found (15:42 to 15:43) and the dead-man

- `fr.py state` (exit 0): disconnected, camera off 0.0 W, lamp off 0.0 W, managed power on, error
  correction on (max 2 retakes), plan start 55760, end 56780, step 8, highlight ladder every 2, 1/20 s,
  shorter 1/200 s, react on; lens restored to 23055. `fr.py heater read` (exit 0): mode Heat, target
  21 C, indoor 21 C, furnace running (equipment state 1). Same as the root's 08:53 reading.
- `night.py found` wrote `found.json`; `rig.lock` taken 15:43:24.
- Dead-man: `deadman.py now` tried at 15:43:46 with everything as found (exit 0): heater restore
  verified HEAT 21 C, host settings skipped (camera off), safe verified 0.0 W / 0.0 W, managed power on.
  Then armed `deadman.py 18:35` as a detached process, **pid 52596** (15:44:08). Stopped by me at 17:02
  after the verified restore (it had not fired).

## Timeline

| Time | What |
| --- | --- |
| 15:44:51 | camera on, connected 15:44:59 (USB 5000 Mbit/s), managed power off; lamp still off |
| 15:45:15 | room-light frame, lamp off, f/8 ISO 100 3.2 s at 23055 |
| 15:45:40 | **lamp on from cold** (off since 08:32); `lamp-cold-0` begins the same second |
| 15:49:42 | `lamp-5` (lamp on 4.0 min) |
| 15:51:13 | `lit-ref`: the lit level at the room-light settings |
| 15:52:22 | B1 started; the host held it in its camera warm-up wait to 15:58:38 |
| 15:53:57 | heater off (the brief holds it off for A, B, D, E; I had missed this for A: see below) |
| 15:58:38-16:04:19 | B1 captured |
| 16:04:46-16:08:49 | B2 |
| 16:09:09 | `lamp-23` (lamp on 23.5 min) |
| 16:10:22 | lens to 56500; three minutes' settle before C |
| 16:13:44-16:36:37 | C, four phases (below) |
| 16:36:37 | heater off for D and E |
| 16:36:43 | `lamp-51` (lamp on 51 min) |
| 16:39:10-16:51:09 | D |
| 16:52:04-16:54:16 | E, ISO 6400 last |
| 16:55:45-17:01:22 | B3 (the equal-time partner of B1, see B) |
| 17:01:35-17:01:54 | restore and verification |

## Captures

All in `C:\strehl-scratch\impl\rig\caps\` (66 capture folders, **44.67 GB**, under the 45 GB cap;
`du -sb`), `captures.json` beside them with, per capture: identifier, what it is for, shutter, ISO,
aperture, planes, step, focus range, start time, heater mode, lamp state, frames on disk, stored size,
host load. Every frame count is complete (frames on disk equal planned RAWs). Nothing of this session is
left in `D:\StrehlCaptures` (checked against the session start; D: free 56 GB at the end, as at the
start). Levels are whole-frame CFA means, black removed (`lvl.py`), MEASURED.

**Room light.** Lamp off, 3.2 s ISO 100 f/8, defocused field: 0.18 DN. Lit at the same settings
(`lit-ref`): 2362.6 DN. **Room light 0.008 % of the lit level**, far under 0.5 %.

### A. The lamp from cold (C5), f/8 ISO 800 0.4 s, 20 single RAWs at 23055, about 2.4 s apart

| Tag | Folder | Lamp on for | Median DN | Range over median | rms | Neighbour step rms (largest) | Trend per frame |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `lamp-cold-0` | `stack-1796946340414-8919` | 0 s (lit at its first frame) | 2873.7 | 0.946 to 1.027 | 2.67 % | 1.14 % (2.97 %) | -0.43 % |
| `lamp-5` | `stack-1796946582339-8919` | 4.0 min | 2401.5 | 0.997 to 1.008 | 0.29 % | 0.17 % (0.49 %) | -0.03 % |
| `lamp-23` | `stack-1796947749742-8919` | 23.5 min | 2300.4 | 0.998 to 1.002 | 0.13 % | 0.10 % (0.22 %) | +0.02 % |
| `lamp-51` | `stack-1796949403737-8919` | 51 min | 2324.6 | 0.996 to 1.005 | 0.24 % | 0.21 % (0.41 %) | +0.03 % |

From cold the level rose for one frame and then fell 8 % in 46 s (2953 to 2720 DN), and 16 % by four
minutes: the cold series is a clear "not steady" fixture (2.67 % against C5's 0.5 % threshold), the
later three are steady ones (0.13 to 0.29 %). Heater: Heat, furnace idle at the 15:45 and 15:49 reads,
for the first two; off for the other two. The series were taken at 4, 23.5 and 51 minutes, not 5, 15 and
30: B and C were in the way, and C needed three minutes' rest after the long lens move a lamp series
costs.

### B. The equal-time pair (C1)

**The kept stacks do not form the pair.** `dense-f8` (1 s, step 6) and `dense-f8-long` (3.2 s, step 13)
are the same subject, range and aperture at equal capture time, but they are survey-kind runs, not
product stacks; they were shot an hour apart, the first inside the lamp's unsettled episode (1.45 %
rms), and there is one of each, so drift and arm cannot be told apart. C1's acceptance asks for product
stacks. So the pair was captured.

**The marks as found could not be used.** At equal time over 55760..56780 the 1 s arm needs about 100
planes (about 400 RAWs, 20 GB, and an admission estimate of about 70 GB against 55 GB free). I used a slab
inside the marks, 56220..56500 (280 units, the textured head around the stillness position 56500), and
kept every other condition: f/8, ISO 100, product path (`fr.py product`, plan kind, marks, step, start),
heater off, no highlight ladder. No ladder because the ladder would add time differently to each arm
and roughly a third more disk; this subject has no hard glints and its 99.9th percentile at 3.2 s is
5593 DN (about a third of full scale) and under one site in a million clips (B3, every 8th frame), so a
rung would rescue almost nothing. MEASURED, `levels.json`.

**Why these exposures.** "Today": 1 s ISO 100, the longest shutter of the recent product stacks (1/4 to
1 s) and the night's `product-1s`. C1: ISO 100 and the longest camera shutter not above `t_full` and the
4 s cap; at 3.2 s the body's top sits well under 0.8 of full scale and at 4 s the night's 99.99th
percentile (11800 DN at 3.2 s) would pass it, so 3.2 s (DERIVED from rig.md of the round; with `M_s`
nearly flat in T, `Q` is largest at the longest allowed T).

| Tag | Folder | Shutter | Step | Planes / RAWs | Capture time | Mean DN | Heater | Load |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `B1-today-1s` | `stack-1796946742382-8919` | 1 s | 9 | 32 / 128 | 340.5 s (10.07 s a plane) | 508.5 | off (from 15:53:57, before its first frame) | 100 % |
| `B2-c1-3.2s` | `stack-1796947486220-8919` | 3.2 s | 20 | 15 / 60 | 239.0 s (15.80 s a plane) | 1599.3 | off | 100 % |
| `B3-c1-3.2s-equal` | `stack-1796950545381-8919` | 3.2 s | 14 | 21 / 84 | 333.2 s (15.87 s a plane) | 1616.6 | off | 67 % |

Capture time is first capture to "finished" in each folder's `events.jsonl` (MEASURED). B2 was planned
from an estimate of the 1 s arm's plane time (8 s); the 1 s arm took 10.07 s a plane, so B2 is 30 %
short of equal time. **B3 is the equal-time partner: 333.2 s against B1's 340.5 s (2 % apart), same
slab.** B1 and B2 are back to back (5 minutes apart); B3 came 51 minutes after B1, so the A B A B order
was not met: one A, two B. A second 1 s arm did not fit the 45 GB cap. B1 waited in the host's camera
warm-up rule (6.3 min, "drift under 0.2 px/min"); B2 and B3 did not. Lamp on since 15:45:40 for all three.

### C. A hold, measured (C3, C8 step 6), at 56500, f/8

`hold.py C-hold 56500 off,on,off,on 300 30` (exit 0). Each probe is C3's: one four-shot group at 3.2 s
ISO 100, then one at 0.4 s ISO 800 (T / 8, ISO x 8), two capture folders. Levels match: 1592.8 and
1600.0 DN. **A probe took about 33 s (21 s and 12 s runs), so the 30 s cadence could not be held; probes
ran every 60 s, six per phase**, 24 probes, 48 folders, 192 RAWs, 11 GB.

| Phase | Heater | Time | Furnace (thermostat every 20 s) |
| --- | --- | --- | --- |
| 0 | off (since 15:53:57) | 16:13:44-16:19:24 | idle throughout; indoor 21.5 to 20.5 C |
| 1 | Heat | 16:19:24-16:25:07 | **running throughout** (16 reads of 16) |
| 2 | off | 16:25:07-16:30:48 | off; the fan's run-on (about 150 s at night) is inside this phase |
| 3 | Heat | 16:30:48-16:36:37 | **idle throughout** (indoor 21 C at target 21) |

So the series holds one furnace start and stop (phases 0, 1, 2) and a control in which the mode is Heat
and the furnace does not run (phase 3). The thermostat offers no setpoint command, so a run could not
be forced. Log: `C-hold-thermostat.jsonl`; switch times in `heater-switches.json`.

### D. A fresh product stack (P4)

`D-product`, `stack-1796949550043-8919`: 55760..56780, step 20, f/8, ISO 100, 2 s base, 0.2 s rung
every second plane, as `stack-1796903300319-8919`. 52 planes, 78 groups, 312 RAWs (complete), 715.5 s
(13.8 s a plane; the night's 13.9). 13.8 GB. Heater off from 16:36:37 (2.5 min before its start), lamp on
54 min, house empty, host load 35 % at its start.

### E. Flats for the filled blue rows (P6), last

At 23055 (defocused), f/8, each as one single RAW and one four-shot group; shutter set to hold the level.

| ISO | Shutter | Single (DN) | Group (DN, rms over members) |
| --- | --- | --- | --- |
| 100 | 3.2 s | 2307.3 | 2307.0, 0.016 % |
| 400 | 0.8 s | 2325.6 | 2328.3, 0.050 % |
| 1600 | 0.2 s | 2317.1 | 2314.9, 0.048 % |
| 6400 | 1/20 s | 2311.8 | 2311.7, 0.023 % |

1.3 GB. ISO 6400 was taken last. The 1/20 s frames hold six periods of the lamp's 120 Hz ripple: a lane
reading row patterns there should expect faint bands (C5).

## Findings for the other lanes

- **Every script-started product stack ran without error correction.** Each of B1, B2, B3 and D logged
  `error_correction_off`, "no check from the PC within 15 s", at its first group, and with it highlight
  reactions off. The night's product stack `stack-1796903300319-8919` shows the same event, so D matches
  the night's conditions. Whether the receiver answers checks only for stacks started from the desktop,
  or fails under load, is not established (UNVERIFIED). C8 and C6 lanes may want to know.
- The receiver's largest stored file was already 104 MB at the start (`stored_max_bytes`), so the
  admission bound was at least twice that or the cap from the start and the ISO 6400 frames could not
  raise it further (ARGUED from `capacity.rs` as rig.md of the round describes it); E was still last.
- From cold this lamp's light falls 16 % over four minutes and is steady to 0.13 to 0.29 % rms after that.

## Not done, and why

- A B A B in back-to-back order: one 1 s arm and two 3.2 s arms (disk cap). B1/B2 are back to back but
  not equal time; B1/B3 are equal time but 51 minutes apart.
- C's 30 s cadence (a probe takes 33 s); 60 s used.
- Lamp series at 5 / 15 / 30 minutes: taken at 4 / 23.5 / 51.
- Heater held off for A: it was not. The first lamp series, the room-light frame and `lit-ref` ran with
  the heater in Heat (furnace idle at the 15:45:15 and 15:49:42 reads); I noticed at 15:53 and switched it
  off before B1's first frame.
- No analysis beyond sanity levels: other lanes measure.

## As left (verified by reading back, 17:01:35 to 17:02:03)

`finish.py` (exit 0) then `fr.py state` and `heater read` (exit 0 each):

- Lamp off 0.0 W; camera off 0.0 W, "Camera shut down, supply off"; managed power **on**.
- Heater mode **Heat, target 21 C** (verified; furnace running at the time, indoor 21 C).
- Plan start **55760**, end **56780**, step 8, settle, approach, timeout, highlight ladder (every 2,
  1/20 s, 1/200 s, react on), subject, ROI, error correction on (max 2): all equal to `found.json`.
  Camera settings restored before power-off: f/8, ISO 100, 3.2 s, four-shot, lens at 23055.
- `start_set` / `end_set` read True while connected and False after power-off, as found (they report the
  connected session).
- `rig.lock` deleted; dead-man pid 52596 stopped (it had not fired); `C:\strehl-scratch\frontier\rig\` and
  this lane's scratch other than `caps` deleted.

## Second session (17:05 to 17:40), asked by the root

The root asked for the equal-time pair again, back to back and in the opposite order. The rules were
the same. Everything was set up again from scratch, because the first session's scratch had been
deleted. 17:05:57 state as found, the same as the first session left it: camera and lamp off 0.0 W,
managed power on, marks 55760 / 56780, step 8, heater Heat 21 C. Then `found.json`,
`heater-found.json` and the lock. Dead-man trial `now` at 17:06 (exit 0; every step OK). The dead-man
was then armed for 18:30 as **pid 81084**. I stopped it at 17:39 after the verified restore; it had not
fired. Heater off 17:06:36, camera on 17:06:37, lamp on 17:06:48. The lamp had been off since 17:01:43.
Logs: `results/series-2.jsonl`, `results/deadman-2.log`, `results/as-left-state-2.json`. Rows in
`captures.json`.

**Lamp check before the pair** (f/8, ISO 800, 0.4 s, 20 single RAWs at 23055). Both series are kept as
fixtures:

| Tag | Folder | Lamp on for | Median DN | Range | rms | Neighbour step rms (largest) |
| --- | --- | --- | --- | --- | --- | --- |
| `s2-lamp-0` | `stack-1796951208187-8919` | 0 s (5 min after an off) | 2393.6 | 0.972 to 1.030 | 1.42 % | 1.37 % (4.05 %) |
| `s2-lamp-4` | `stack-1796951453426-8919` | 4.1 min | 2317.1 | 0.993 to 1.008 | **0.41 %** | 0.31 % (0.88 %) |

The second series was under 0.5 %, so the pair started. The first arm then waited in the host's camera
warm-up rule until 17:20:24.

**The pairs** were shot on the sub-slab 56220..56500 at f/8 and ISO 100. They went through the product
path with no highlight ladder and the heater off. Capture time runs from the first capture to
"finished" (MEASURED, `events.jsonl`):

| Tag | Folder | Shutter, step | Planes / RAWs | Captured | Capture time | Mean DN | Load |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `B4-c1-3.2s-equal` | `stack-1796951535639-8919` | 3.2 s, 14 | 21 / 84 | 17:20:24-17:25:57 | 333.2 s | 1581.9 | 45 % |
| `B5-today-1s` | `stack-1796952361956-8919` | 1 s, 9 | 32 / 128 | 17:26:05-17:29:54 | **229.4 s** | 498.8 | 95 % |
| `B6-today-1s` | `stack-1796952647213-8919` | 1 s, 9 | 32 / 128 | 17:30:50-17:34:39 | 229.4 s | | 95 % |
| `B7-c1-3.2s` | `stack-1796952883206-8919` | 3.2 s, 20 | 15 / 60 | 17:34:46-17:38:44 | 238.1 s | | 25 % |

- **The 1 s arm's capture time is not stable.** B1 took 340.5 s (10.07 s a plane, 15:58, host load
  100 %). B5 and B6 took 229.4 s each (7.17 s a plane). The 3.2 s arms take 15.8 to 15.9 s a plane
  every time. So B1 / B3 are equal in time only because B1 ran slow. At today's later speed, **B4 / B5
  are not equal time** (333 s against 229 s, 1.45 to 1). The 1 s arm's equal-time partner is the 3.2 s,
  step 20 design (B2's): B6 / B7 read 229 s against 238 s, 4 % apart. Why the 1 s planes ran 2.9 s
  slower at 15:58 is not established. The host load is the obvious candidate (UNVERIFIED).
- B6 / B7 follow the first back-to-back pair's design and order (B1 1 s step 9, then B2 3.2 s step 20).
  The B1 / B3 design did not fit the 22 GB allowance: 9.98 GB against 9.37 GB left. The B2 design also
  matches B6 in time. So the four arms run 3.2 / 1 / 1 / 3.2 s back to back from 17:20 to 17:39. That
  is an A B B A order whose middle pair repeats.
- All six frame counts are complete. B4 waited in the camera warm-up rule before it started. B5, B6
  and B7 found the camera warm and started at once. Lamp on 14 to 32 minutes. Heater off throughout (furnace off since 17:06:36).
- Session 2 kept **21.39 GB** (allowance 22 GB). Everything now in `C:\strehl-scratch\impl\rig\caps` is
  72 folders and 66.06 GB. Nothing of either session is left on D: (56 GB free at the end).

**"error correction off: no check from the PC within 15 s".** These captures log it, once each at the
first group: B1 `stack-1796946742382-8919`, B2 `stack-1796947486220-8919`, D
`stack-1796949550043-8919`, B3 `stack-1796950545381-8919`, B4 `stack-1796951535639-8919`, B5
`stack-1796952361956-8919`, B6 `stack-1796952647213-8919` and B7 `stack-1796952883206-8919`. Those are
every plan-kind (product path) capture. None of the survey-kind captures (lamp series, C probes, flats)
logs it. Not investigated.

**As left (verified by reading back, 17:39:10 to 17:39:50).** `finish.py` (exit 0), `fr.py state`
(exit 0) and `heater read` (exit 0) read as follows:

- Lamp off 0.0 W. Camera off 0.0 W. Managed power on.
- Heater Heat, target 21 C, furnace idle, indoor 21 C.
- Plan start 55760, end 56780, step 8. The highlight ladder, subject, ROI and error correction (on,
  max 2) equal `found.json`. Camera f/8, ISO 100, 3.2 s, four-shot, lens 23055 before power-off.
- `rig.lock` deleted. Dead-man pid 81084 stopped. `C:\strehl-scratch\frontier\rig\` deleted. This
  lane's scratch is only `caps`.
