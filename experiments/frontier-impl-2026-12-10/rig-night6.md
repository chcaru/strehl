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
