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
