# Lane rig: the night session of 2026-12-10/11 (1 s hold series, stacks through a furnace start)

The root asked for a clean 1 s night series to judge "Measure this hold" against: a 30-minute control and
a 30-minute furnace series, then one stack through a furnace start. The installed host and receiver were
used as they were, driven by script. Nothing was deployed. Nothing was installed or rendered, and the GPU
was not used.

Scripts are in [rig-night/](rig-night/). They are a thin layer over the frontier round's drivers
(`experiments/frontier-2026-12-10/rig/`: `rigx`, `night`, `fr`) and the day session's `rig/day.py`. Logs
and readings are in [rig-night/results/](rig-night/results/).

| Script | What it does |
| --- | --- |
| `nl.py` | Redirects the drivers' scratch to `C:\strehl-scratch\impl\rig-night`. Holds the heartbeat, the thermostat logger and the verified heater switch. |
| `session.py` | `found`, `up`, `run` (control, then furnace series with no gap, then the stack), `stack-again`, `finish` |
| `deadman.py` | The dead-man restore: `dry`, `now`, `watch STALE_S DEADLINE` |
| `an.py` | `tool` (`stillness powers` / `compare`), `plain` (my own same-shutter measure from the RAWs), `settle` |
| `an_check.py` | Control for the plain measure on the afternoon's series C, and a planted blur |
| `look.py` | Read-only looks |

No pairing data, key, password or address is in any result file (`grep -E "pairing_key|bearer|authorization|10\.0\.0\.|password"`: no match).

## As found (00:28, reads only; `results/as-found.json`)

- Host disconnected. Camera off 0.0 W, lamp off 0.0 W, managed power on. Plan start 55760, end 56780,
  step 8, settle 500 ms, approach 128, timeout 120 s. Highlight ladder every 2 (1/20 s, 1/200 s, react on).
  Error correction on, max 2. ROI 0.8 x 0.8. The scheduled job's stage was `complete`, and the warm-up
  program was in rate mode (0.2 px/min, at most 20 min). When connected, the camera read f/8, ISO 100,
  3.2 s, four-shot, with the lens restored to 23055.
- Thermostat: Heat, target 21 C, furnace idle, indoor 22 C (it read 21 C at 23:53).
- D: had 55.5 GB free.

## Dead-man

- **Dry run, 23:53:56.** `deadman.py dry` ran on a test heartbeat file with a stale limit of 10 s. It
  fired at 10.2 s, read the thermostat and the host, and printed the plan. It sent nothing (exit 0).
- **Live trial, 00:30:01, with everything as found.** `deadman.py watch 10` ran on the stale heartbeat
  (2008 s old). It fired and set the thermostat to Heat (read back: Heat, 21 C). It skipped the host
  settings because the camera was not connected. Safe read 0.0 W for both camera and lamp, and managed
  power was as found. Every step was OK (exit 0).
- **Armed, 00:30:21:** `watch 360 05:30`, **pid 80048**. It fires when the heartbeat is more than 6 min
  old, or at 05:30. Before touching anything else it puts the thermostat back to the mode found. It then
  waits up to 15 min for an idle host, restores the host settings, turns the lamp and camera off through
  the host, restores managed power and reads everything back. The drivers beat only while their main
  thread makes progress, so a hung driver lets the heartbeat go stale. **It never fired. I stopped it at
  02:29:14, after the verified restore.** Log: `results/deadman.log`, `results/deadman-watch.out`.
- The thermostat script has no target command, so neither the dead-man nor I can write the target. The
  target was never changed: 21 C throughout.

## Timeline (local; unix ms in `results/switches.jsonl`, thermostat in `results/thermostat.jsonl`)

| Time | What |
| --- | --- |
| 00:30:24 | Heater held off (command 1796977824286, read back Off; indoor 21 C) |
| 00:30:33 | Camera powered on (my first `up` then sent a second power command and got 409 "Wait for the active camera operation". That was my bug, not the host's; see below) |
| 00:30:51 | Connected (USB 5000 Mbit/s), managed power off, **lamp lit** (1796977851412) |
| 00:30:53 | Lens to 56500. Camera and lamp warmed 23.7 min, no frames taken |
| 00:54:31-01:24:20 | **Control**: 30 probes, heater Off throughout |
| 01:24:31-01:54:20 | **Furnace series**: H1 01:24:31, R 01:34:31-01:39:31, H2 01:39:31-01:54:31 |
| 01:56:00-02:01:36 | **Stack 1** (`N-stack`). The furnace was released at its first plane: a bug (below) |
| 02:02:07 | Heater held off (365.5 s after stack 1's release: **5.5 s over the six-minute limit**) |
| 02:23:04-02:28:37 | **Stack 2** (`N-stack-2`), released at plane 16 of 46 |
| 02:28:46-02:29:08 | Restore and read-back (`session.py finish`); dead-man stopped 02:29:14 |

**The probe.** Each probe was taken at 56500, f/8: one four-shot group at 1 s ISO 100 (the long arm), then
one at 1/8 s ISO 800 (the short arm). Probes ran every 60 s and each took 22 to 26 s (long run median 11.8 s,
short run 10.5 to 10.8 s). Every tick of both series was kept; none was skipped or overrun.

**Furnace state, from the log and not from the commands** (a read every 20 s, every 10 s during the stacks;
no read failed):

- Control: 91 reads, mode Off, never running.
- H1: 29 reads, never running.
- **R: 17 reads, running at every one.** At the release it read running at once (01:34:35).
- H2: 43 reads, never running. Indoor 20 to 21 C.

H1 would have been extended if the room had not been below the target. At 20.5 C it was below, so H1 was
not extended.

**Host.** PC load (1 s before each run): control median 25 to 37 %, furnace series 83 to 95 % (other lanes
building), stack 1 99 % at its start. My own `strehl-cli` release build (4 m 51 s) overlapped the start of
stack 2. Plane times were not affected: **7.15 s a plane (stack 1) and 7.12 s (stack 2)**. They match the
day's unloaded 1 s stacks (7.17 s).

**Error correction was off** in both stacks: each logs `error_correction_off`, "no check from the PC within
15 s", at its first group. No desktop window was following (notes/error-correction-off.md). I did not work
around it. The probes are survey-kind and do not use it.

## What was taken (all in `C:\strehl-scratch\impl\rig\caps`, rows appended to its `captures.json`)

The 122 rows carry `session: rig-night 2026-12-10/11`. The rows already there were not changed: the file
was rewritten through the same json round-trip, which leaves them byte-identical. A copy of tonight's rows
is in `results/captures.json`. The thermostat log and the switches are also beside the frames, as
`night-2026-12-11-thermostat.jsonl` and `night-2026-12-11-switches.jsonl`.

| Tag | What | Folders | Frames | Size |
| --- | --- | --- | --- | --- |
| `N-control` | 30 probes, rows with `phase`, `probe`, `arm` | 60 | 240 | 12.64 GB |
| `N-furnace` | 30 probes, `phase` H1 / R / H2 | 60 | 240 | 12.59 GB |
| `N-stack` | `stack-1796982961906-8919`: 55760..56780 step 23, 46 planes, 1 s ISO 100 f/8, no ladder, plan kind | 1 | 184 | 8.28 GB |
| `N-stack-2` | `stack-1796984585152-8919`: the same | 1 | 184 | 8.28 GB |

**Total: 848 frames, 41.79 GB** (cap 45). Every frame count is complete. Each capture was moved off D:
as it finished. D: free space stayed between 54.7 and 56 GB; nothing of tonight is left on D:.

## The stacks

- **Stack 1 is not what was asked.** Right after `start`, the host state still carried the last probe's
  `completed 1 / total 1`. My driver read that as a third of the run done and released the heater at plane 1
  (01:56:02). The furnace ran from then to the end of the stack (329 s released), so the stack runs through
  a furnace start at its first plane. I then held the heater off by hand at 02:02:07. That was 365.5 s after
  the release command: **the furnace was forced 5.5 s longer than the six-minute limit.** The driver's cap
  (350 s) did not fire because the stack ended first, and my manual switch came late. The bug is fixed in
  `session.py`: the driver now counts only planes of the new sequence id, with a total above 1.
- **Stack 2 is the requested design.** The heater was held off from 02:02:07, so the stand was quiet for
  18 min, and the room read 20.5 C. It was released at plane 16 of 46 (02:25:04). **The furnace started
  between 02:26:07 and 02:26:17, about plane 25 to 26, and ran to the end** (02:28:35). The thermostat
  called about a minute after the release, once the room dipped. So the run is held for planes 1 to 25 and
  running for planes 26 to 46: the start falls at about half the stack, not a third. The heater was not
  held off afterwards: the restore at 02:28:46 put back Heat, as found. It was in Heat for 3 m 42 s before
  that.
- Taking a second stack was my choice; it stayed inside the 45 GB cap. No stack has been rendered, and no
  trace has been made: that needs a render's per-group record and the GPU.

## The readings

### Which build

The c8b worktree's `target\release\strehl.exe` was built at 23:23, before the review's fix commit
2787e6e41 (23:44). It does not contain S1 or S2. I built 2787e6e41 in this worktree:
`cargo build --locked --release -p strehl-cli`, with NASM on PATH, exit 0, 37 crates **Compiling**,
including strehl-cli. The readings below are from that build. The stale build gives the same numbers. It
differs only in the settle line: on the furnace series it offers "settles in about 70 s", which is wrong
(`results/tool-rework-build/`).

`an.py tool` ran 133 commands, all exit 0 (`results/tool/tool.txt`, `compare-*.json`). B2 is the kept
fraction and the error is the tool's own. "Smallest" is the loss the run could have seen (two errors).

### Furnace series (MEASURED)

| Reading | 1 s (long) | 1/8 s (short) | Words |
| --- | --- | --- | --- |
| R against H1 (against a settled stand) | **0.935 +- 0.004, helps** | **0.953 +- 0.009, helps** | "the short exposure loses as much: the disturbance is fast" |
| The measure's A-B-A: H1, R, all of H2 | 0.957 +- 0.018, helps | 0.974 +- 0.018, no difference | "only the long exposure loses: slow"; "**had not settled** ... kept 0.96 ... no settle time is offered" |
| H1, R, H2's last 7 min | 0.952 +- 0.015, helps | 0.970 +- 0.017, no difference | "slow"; "had not settled ... 0.97" |
| H2's last 7 min against H1 | 0.964 +- 0.009 | 0.963 +- 0.010 | the stand still 4 % down |

**Against the expectation:**

- The tool reads "helps" and "fast", as expected.
- The loss is smaller than expected: **0.935 kept, not 0.89 to 0.90.** The review's 0.89 to 0.90 came from
  the afternoon's series at 3.2 s.
- R against H1 could see a loss of 0.7 % (long) and 1.9 % (short).

### Control (MEASURED)

| Reading | 1 s | 1/8 s | Smallest it could see |
| --- | --- | --- | --- |
| Probes 10-14 against 0-9 | 1.014 +- 0.009, no difference | 1.012 +- 0.008, no difference | **3.3 %** (1 s), 2.9 % (1/8 s) |
| The furnace series' layout: 0-9, 10-14, 15-29 | 1.03 +- 0.03, no difference | 1.08 +- 0.11 | 8.6 %, 29.7 % |
| The same without probes 15-19: 0-9, 10-14, 20-29 | 1.016 +- 0.009, no difference | 1.023 +- 0.008, **worse** | 3.4 %, 4.0 % |

The short arm of the clean layout reads "worse" on a null (released 2.3 % *more* detail, beyond its band).
The headline line printed only the 1 s arm's "no measurable difference". A one-arm false "worse" is
possible at this band.

**The control reads "no measurable difference", as expected.** Its band is honest: a loss planted at
1.02 times the stated smallest reads "helps", and one at half of it reads "no difference". That held for
all three layouts.

**The control is not clean throughout.** Between 01:09:30 and 01:13:30 (probes 15 to 19) the heater was
Off and the furnace never ran. Even so, the plain measure lost up to 24 % at 1 s and up to 54 % at 1/8 s,
in single groups. Something else shook the stand: a person moving in the house, say. The cause is
UNVERIFIED. That window is why the full-layout control's band is 8.6 %.

### The plain same-shutter comparison (my own, `an.py plain`; MEASURED)

This is my own code, not the tool's. Each RAW is restored with the receiver's archive tool and decoded
with rawpy. The two green lattices' cross-spectrum is de-phased and taken over 0.10-0.22 cycles per
photosite, divided by the tile level squared, on 350 tiles chosen from H1 before any comparison. A group
is the mean of its four members.

Controls first, on the afternoon's series C (`results/an_check.out`):

- Furnace phase against phase 0: 0.929 (3.2 s) and 0.917 (0.4 s). The review's tool read 0.898 and 0.88 on
  the same frames.
- Phase 3's last three: 1.01.
- A planted 3-tap blur ([0.025, 0.95, 0.025] along x) reads 0.927 in this band.

So the measure sees the furnace and a planted loss. It reads somewhat smaller losses than the tool's band.

Tonight:

- **R against H1: 0.953 +- 0.001 (1 s) and 0.961 +- 0.005 (1/8 s).** H2's last 7 min: 0.970 and 0.969.
- Control probes 10-14 against 0-9: 1.013 and 1.014.

**Tool against plain:**

- **On every verdict, they agree.** Both say the furnace costs detail at both shutters, both say the
  control shows none, and both say the stand had not recovered by the end of H2.
- **They differ in size.** The tool reads 0.935 and the plain measure 0.953. The same offset (about 0.02 to
  0.03 in the tool's direction) appears on the afternoon's frames, so I put it down to the band and the tiles
  (ARGUED). At 1 s only 27 to 35 of the tool's tiles pass its signal floor (16 to 20 for the short arm); the
  afternoon had 44 at 3.2 s.
- **They disagree on one word, and that is a finding.** In R against H1 the short arm loses as much as the
  long arm, so the tool says "fast". In the measure's own A-B-A order the reference includes the H2 that had
  not recovered, which shrinks the loss. The short arm's loss (0.974 +- 0.018) then falls inside its band,
  and the tool says "only the long exposure loses: the disturbance is slow". The plain measure gives the
  short arm 0.961 +- 0.005 against a settled H1. The disturbance is fast. So the "slow" word comes from the
  reference, not from the furnace.

### Recovery after the furnace stopped (`results/tool/settle.txt`)

The furnace was last read running at 01:39:20. It was held off at 01:39:31 and read idle at 01:39:37.
After that, group by group (1 s arm, tool / plain):

- The first group, inside the fan's run-on: 0.90 / 0.92.
- 1 to 10 min after the stop: 0.955 to 0.97, flat.
- 11 to 14 min: 0.97 to 0.99 (tool), 0.965 to 0.98 (plain).

The rule was: back when the mean of three groups is within two standard errors of H1's scatter, and stays
there. **By that rule the detail had not come back by the end of H2, 14 min after the stop, in either
measure or either arm.** At 14 min the long arm reads 0.998 (tool) and 0.981 (plain), so it may have been
just returning.

The afternoon's single stop recovered in about 8 min. Tonight's took more than 11 min, and possibly more
than 14. Both are one stop each (MEASURED once each).

Something other than shaking could produce the same picture: a focus or thermal change from the furnace's
heat. B1, the lower band, fell only 0.8 %. The control drifted by less than 0.5 % in 30 min. Neither
separates the two causes (UNVERIFIED). The review's suggested settle of 600 s is short for this night.

## As left (read back 02:28:46 to 02:29:08; `results/as-left.json`, `results/finish.out`)

`session.py finish` (exit 0), then a fresh state read and thermostat read:

- Lamp off 0.0 W. Camera off 0.0 W, "Camera shut down, supply off". Managed power **on**.
- Plan start **55760**, end **56780**, step **8**, settle 500, approach 128, timeout 120. Highlight ladder,
  subject, ROI, error correction (on, max 2), the schedule's stage and the warm-up program all equal what
  was found.
- The camera's own settings were restored before power-off: f/8, ISO 100, 3.2 s, four-shot, lens 23055.
- `start_set` and `end_set` read True while connected and False after power-off, as found.
- **Thermostat: Heat, target 21 C**, as found. The furnace was running and indoor read 21 C.
- Dead-man pid 80048 stopped. No process of mine is running (`Win32_Process` query, 02:29:14).

## Host errors

There was one 409 at 00:30:33, "Wait for the active camera operation". My `up` sent the camera's power-on
twice: once itself, then again through `day.up` before the host reported the camera on. The cause is
explained, and `session.py up` now leaves the power command to `day.up` alone. There were no other host
errors, and no run failed.

## Not done, and why

- **Stack 1 does not follow the design** (bug above). Stack 2 does, except that the furnace started at
  about half the stack, not a third.
- No trace and no render of the stacks: out of scope tonight, and it needs the GPU.
- The furnace was forced 5.5 s over the six-minute limit once (stack 1).

Scratch `C:\strehl-scratch\impl\rig-night` is deleted after this commit. So is the empty
`C:\strehl-scratch\frontier\rig` that the drivers' import created. This worktree's `target` (1.2 GB,
strehl-cli release) is left for the root.
