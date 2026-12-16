# Lane rig, night 6 (2026-12-15, from 02:23): the settle probe and a fan-off comparison

Brief: [briefs/rig-night6.md](briefs/rig-night6.md) (main 0482bbfcc). Run: part 1, the settle probe, plus the root's
fan-off addition. Not run: part 2, the step pair, and any install or Pi change.

The owner's words:
- On 2026-12-14, "sure" to: "Run a 40-minute settle probe on the rig tonight after 02:30 on the beetle as loaded,
  with camera and lamp off and the heater back to 21 °C at the end?"
- About 01:45 today: he turned off a bathroom fan across the hall from the macro studio room, which is usually always
  on. **Every earlier rig night had it on; tonight it was off. That is the owner's statement, not measured.**

Worktree `C:\strehl-scratch\impl\wt\rig-day2` (`impl/rig-day2`), scripts in [rig-night/](rig-night/), scratch
`C:\strehl-scratch\impl\rig-night6\s`, captures `C:\strehl-scratch\impl\rig\caps\night6\`.

## Part 0: as found (02:23) and safety

- Camera plug off, lamp plug off. **Thermostat Heat, 21 C, idle**, indoor 21 C (02:23:58).
- Host bc2bffff56ac (MainPID 52011), idle, disconnected, no hold, no alert. Holds file: Heating, `settle_s` 900,
  `max_minutes` 90. The owner's settings: marks 55760 / 56780, step 8, ladder, subject 22642, error correction 2,
  managed power.
- **Camera** at connect (02:30:14): **ISO 100, 1 s (655370), f/8, four-shot**. ISO 100 was set and read back
  before anything was shot.
- **PC:**
  - Candidate 14 installed (`desktop-d8ec74bdbf584e08`); only the owner's receiver runs (pid 78676).
  - No other lane, no quiet flag, no GPU lock. C: 202 GB free.
- **Hashes** (backed up to `C:\strehl-scratch\impl\rig-night6\backup-owner\`):

  | File | SHA-256 |
  | --- | --- |
  | `capture.json` | `71d24ac36f880444…` |
  | `capture-lens-memory.json` | `f2441b35b775d9b5…` |
  | `holds.json` | `77ad0fba61a94369…` |
  | `optical-cutoffs.json` | `e5fb843603eee9d1…` |
  | `optical-restore-choices.json` | `c67b6a05ea3015dd…` |

  The Pi's `holds.json` (`886447b0698d0119…`) is copied to `/root/holds.json.owner-before-night6`.
- **Dead-man** `deadman2.py watch 360 04:45`, pid 89704, armed 02:24:06, before the camera was powered. It can cut
  the camera's plug.
- **Loggers:** thermostat every 30 s (pid 552); host and hold transitions (`d3log.py`, pid 94992).
- **Test desktop** S (pid 101300) on scratch Capture settings, with a copy of the owner's `holds.json`. It runs the
  Heating hold as the owner's desktop would. The owner's desktop was not opened.
- **The brief's lamp check** belongs to part 2's capture list, so it was not run.

## Part 1: the settle probe (MEASURED; `rig-night/n6probe.py`, `rig-night/results/night6/probe.jsonl`)

**Furnace.** Camera on from 02:30:14; the probe began at 02:36, after 6 minutes of camera warm-up.
- **Forced on at 02:36:06:** Heat 23 through the owner's thermostat script. The furnace read running at 02:36:07,
  having read idle at 02:36:03.
- **Stopped by the owner's heating hold**, stood through test desktop S at 02:41:08 (Heat 15). The furnace read
  running at 02:41:15 and **idle at 02:41:22**.
- **Stop time: 02:41:22, within 7 s.** Forced for 315 s. The 30 s log does not separate the blower from the burner.
- The furnace read idle, Heat 15, before and after every block and arm (the stand held throughout, `held`,
  standing).

**Blocks:** 8 four-shot groups each at focus 62 739, f/8, ISO 100, 1 s, lamp on. Survey kind, under the stand.

| Block | Start (after the stop) | Folder (`caps\night6\`) | RAWs, GB | Smear report (`STREHL_FOLLOW_SMEAR=on`, replay) | Flagged members | Member score median / p10 | Four-shot witness shift rms |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P1 | 02:48:24 (7.0 min) | `stack-1797331704885-52011` | 32, 1.67 | **"Moved while shooting: 11 of the 32 frames in 8 planes are smeared along one direction."** | 0.344 | 0.954 / 0.899 | 0.155 px |
| P2 | 02:50:25 (9.0 min) | `stack-1797331825682-52011` | 32, 1.64 | **"Moved while shooting: 13 of the 32 frames in 8 planes are smeared along one direction."** | 0.406 | 0.957 / 0.882 | 0.154 px |
| P3 | 02:52:25 (11.0 min) | `stack-1797331945229-52011` | 32, 1.65 | nothing to report | 0.000 | 0.990 / 0.980 | 0.172 px |
| P4 | 02:54:24 (13.0 min) | `stack-1797332064637-52011` | 32, 1.65 | nothing to report | 0.000 | 0.989 / 0.976 | 0.155 px |
| P5 | 02:56:26 (15.1 min) | `stack-1797332186112-52011` | 32, 1.65 | nothing to report | 0.000 | 0.987 / 0.972 | 0.168 px |

First look (UNVERIFIED, not reviewed): soft at 7 and 9 minutes, still from 11 minutes, on the checker's own smear
measure. That matches night 4's decay (still from about 10 min). It is one probe, with the fan off.

## The fan-off addition (02:57 to 03:06)

Night 5's still arms are the comparison: A1, B1 (and their repeats) under one stand, 15 and 19 minutes after a furnace
stop. They are the smear report's null and the four-shot position check. Tonight's two arms were shot like for like:
the same plan, exposure and cadence, survey kind under the stand, the subject as loaded.

| Arm | Start (after the stop) | Plan | Folder | RAWs, GB | Smear report |
| --- | --- | --- | --- | --- | --- |
| fan-off A | 02:57:31 (16.1 min; night 5's A1 was 15 min) | 32 planes 62 599..62 878, step 9, 1 s | `stack-1797332251494-52011` | 128, 6.55 | nothing to report |
| fan-off B | 03:01:30 (20.1 min; night 5's B1 19.4) | 15 planes 62 599..62 879, step 20, 3.2 s | `stack-1797332491436-52011` | 60, 3.76 | nothing to report |

First look against night 5 (UNVERIFIED, not reviewed; [results/night6/firstlook.txt](rig-night/results/night6/firstlook.txt),
`rig-night/n6look.py` over the checker's replay journals):

| Run | Flagged members | Score median / p10 | Witness shift rms / p90 (px) |
| --- | --- | --- | --- |
| fan-off A (tonight) | **0.008** | 0.988 / **0.973** | 0.207 / 0.337 |
| A1 / A2 / A3 (night 5, fan on) | 0.062 / 0.031 / 0.094 | 0.983 / 0.986 / 0.982 ; p10 0.946 / 0.963 / 0.941 | 0.183 / 0.203 / 0.198 ; p90 0.272 / 0.302 / 0.290 |
| fan-off B (tonight) | 0.000 | 0.993 / 0.985 | 0.269 / 0.375 |
| B1 / B2 / B3 (night 5, fan on) | 0.000 / 0.000 / 0.000 | 0.990 / 0.990 / 0.988 ; p10 0.975 / 0.974 / 0.968 | 0.222 / 0.290 / 0.317 |

- The smear measure reads tonight's A a little stiller than each of night 5's three A arms: fewer flagged members,
  and a higher 10th percentile.
- The four-shot witness shift is not smaller tonight; it is within night 5's range for B and at its top for A.
- One night against one, the fan the only stated difference, and other house conditions not measured. This is not
  evidence either way until the analysis and its review.

## Restore and read-back (03:05 to 03:07)

- **03:05:4x:** the stand was released through test desktop S. The hold program put the heater back, and the host read
  the hold `released`. Test desktop S closed.
- **03:06:02:** the camera's exposure was put back as found, **ISO 100, 1 s, f/8, four-shot**, and read back. The
  owner's settings were sent and read back equal.
- **Camera off, lamp off:** disconnected; both plugs cut and **read off at 03:06:10**.
- **Thermostat read at 03:06:11: Heat, 21 C, idle**, indoor 21 C. Read from the thermostat, not from the command's
  reply.
- **Host:** nothing held (the stand's record reads `released`), alerts [].
- **Byte-equal to as found:** `capture.json`, `holds.json`, `capture-lens-memory.json`, `optical-cutoffs.json`,
  `optical-restore-choices.json`, and the Pi's `/etc/strehl-capture/holds.json`.
- **Stopped:** dead-man pid 89704 (03:07:21, after the read-back), my thermostat and transition loggers. **Running:**
  only the owner's receiver (pid 78676). The owner's desktop was not opened.
- **Captures** in `caps\night6\`, every frame kept, 18.6 GB:

  | Folder | Size |
  | --- | --- |
  | P1 `stack-1797331704885-52011` | 1.67 GB |
  | P2 `stack-1797331825682-52011` | 1.64 GB |
  | P3 `stack-1797331945229-52011` | 1.65 GB |
  | P4 `stack-1797332064637-52011` | 1.65 GB |
  | P5 `stack-1797332186112-52011` | 1.65 GB |
  | fan-off A `stack-1797332251494-52011` | 6.55 GB |
  | fan-off B `stack-1797332491436-52011` | 3.76 GB |

- **C: 186.2 GB free.** Nothing went wrong.
