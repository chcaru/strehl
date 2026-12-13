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

## Part 1: candidate 7 installed (VERIFIED)

- **Pi** (02:26): `c7\pi\` checked against its `SHA256SUMS.txt` (all OK).
  - **The first install was refused**: "holds are applied: release them first". The host listed only day 3's leftover
    standing record, already `released`. `pi-install.py` refuses on any entry of `holds.active`, released or not
    (line 165), and only a new stand removes such a record.
  - With the camera off and nothing held, I restarted the idle host (`systemctl restart strehl-capture`, 02:26:3x).
    The list read empty, the startup sweep empty, the thermostat Heat 21.
  - Then `deploy-pi.py install` (c7's own copy): host 2636d0d309ab -> **dd3dceab09f3**, bridge fa00af42953c
    unchanged, hold watchdog timer installed and active. Backup `/root/strehl-before-deploy-1797157601`. ok,
    heartbeat live (MainPID 33580).
- **PC** (02:27):
  - Payload matched `desktop-package.json` (0 mismatches). Rollback copy `Strehl-backup-20261213-pre-c7`
    (`desktop-2293450d9d4ed076`).
  - Receiver stopped by its script, files copied, installed files match the manifest. Install reads
    **`desktop-fcd97557e3ccd700`** (`strehl-cli --version` agrees).
  - Receiver restarted with the same config: **pid 76964**, status ok.
  - The receiver's `strehl-raw-archive.exe` was left as installed (`1d10f8e3…`, built from the same codec source;
    candidate 7 lists its own build `aab57bf8…` as unchanged).
- **First connect** (02:27:25): ready in 8 s. **The Pi reached the new receiver**: a smoke group of 4 RAWs at the
  camera's found exposure arrived ("RAW verified and saved on PC", `host-pc`). The stack
  (`D:\StrehlCaptures\stack-1797157652871-33580`, started 02:27:32 this session) was deleted by its exact id.
  The owner's settings were sent again (the restarted host had lost them).

## Part 2, item 1 recheck: **pass** (MEASURED; `d3log.txt`, `thermostat.jsonl`)

Test desktops A, B and C on scratch Capture settings, with a copy of the owner's `holds.json` naming his
`heating-hold.py`. Test plan 55760..55784 (4 planes), the camera's found exposure (ISO 100, 1/4 s, f/8).

| Time | Step | Host | Heater |
| --- | --- | --- | --- |
| 02:29:06 | Desktop A stands Heating | `held`, standing | found Heat 21, read back **Heat 15** |
| 02:29:19 | A closed (graceful) | `unknown`, `desktop_lost` | A ran its release: **Heat 21** (02:29:41) |
| 02:30:1x | Desktop B launched | B shows "Heating: its desktop was lost, state unknown" | |
| 02:30:29 | **B stands Heating over the lost standing hold** | **`held`, a new record (B)**. Plus a notice: "Heating: the desktop that applied it was lost, so its state is unknown … This clears when that desktop reports it released, or when you dismiss it." | found Heat 21, read back **Heat 15** (02:30:39) |
| 02:41:13 | **Start over B's healthy standing hold** (warm camera; host API, keep_power_on) | taken over; `hold_applied` +12.0 s; `hold_marked` from plane 1, reason `over_unsettled` | stays Heat 15 |
| | | **first shot +15.1 s** after Start; the lamp's 10 s warm-up is in that | |
| 02:41:56 | 4 planes, released at the end; the A notice cleared too | alerts [] | **Heat 21** (02:42:10) |
| 02:42:27 | B stands again; desktop C launched (same folder) | `held` (B) | Heat 15 (02:42:34) |
| 02:42:43.0 | **B killed** (`taskkill /F`) | | B's watchdog released 02:42:46: **Heat 21** |
| 02:42:44.0 | **Start, 1.0 s after the kill** | accepted (0.03 s); **a fresh hold by C**: check 02:42:47-49, hold 02:42:53 (Heat 15); `hold_applied` +11.3 s; `hold_marked` from plane 1, `over_unsettled`; **settled 120 s**; first shot +134.5 s | Heat 15 |
| 02:45:41 | 4 planes, released at the end | alerts [] | **Heat 21**, furnace running (02:45:43) |

- **Stand over a lost standing hold:** the hold goes on again. No silent no-op and no dead-end notice: the day-3 gap
  is closed.
- **Start within 3 s of the holder's kill:** a fresh hold is applied and fully settled before the first frame. The
  journal's first `exposure_intent` is 7.5 s after `holds_settled`, so no plane was shot unheld.
- **Start over a healthy standing hold:** first shot 15.1 s after Start. The hold was confirmed at +12.0 s, and
  about 10 s of that is the lamp's warm-up (`warmup_seconds` 10), so the take-over costs about 2 s with this
  check (DERIVED).
- **The real check's answer time**, six runs of the owner's `heating-hold.py check` (a thermostat read only): 1.60,
  1.44, 1.65, 2.43, 1.60, 1.42 s. That is far from the hold's limits (the check's 20 s in the reviewer's record;
  `timeout_s` 60 in `holds.json`).
- **Every notice met is true and names a button that exists.** The only notice was "…its desktop was lost, so its
  state is unknown…", with Dismiss, which the desktop offers. It cleared by itself when the next stack released
  (alerts [] at 02:41:56 and 02:45:41). No refusal was met.
- Thermostat Heat 21 after each release. The item-1 stacks
  (`stack-1797158473132-33580`, `stack-1797158564015-33580`) were deleted from D: by id; their manifests and
  journals are kept in `caps\night4\item1-records\`.
