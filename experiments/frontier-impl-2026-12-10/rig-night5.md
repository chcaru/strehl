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
