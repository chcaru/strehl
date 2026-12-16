# Lane rig, day 7 (2026-12-15, from 13:37): the lamp's first minutes and the Start's ring-down

Brief: [briefs/rig-day7.md](briefs/rig-day7.md) (main 68720a6d2). Procedure: [rig-handover.md](rig-handover.md).

The owner's word (2026-12-15): "I'm at work, so you can go ahead with any rig use as you normally would at night."
That covers the brief's two sessions on the beetle as loaded. No install, no Pi software change, nothing moved on the
stage, no other capture.

Worktree `C:\strehl-scratch\impl\wt\rig-day2` (`impl/rig-day2`, brought up to main 68720a6d2), scripts in
[rig-night/](rig-night/) (new today: `d7lamp.py`, `d7start.py`, `d7look.py`), scratch `C:\strehl-scratch\impl\rig-day7\s`,
captures `C:\strehl-scratch\impl\rig\caps\day7\`.

## Part 0: as found (13:37 to 13:42) and safety

- **13:37:** `idle.ps1` gave `idle_s=14,068 wow=0 cpu_load=2`. The owner has been away from the PC for hours.
- Camera plug off, lamp plug off (13:41:15, read from the plugs). **Thermostat Heat, 21 C, idle**, indoor 21 C
  (13:41:10).
- Host bc2bffff56ac (MainPID 52011, bridge fa00af42953c), idle, disconnected, no hold, no alert. Holds file: Heating.
  The owner's settings: marks 55760 / 56780 (not set while disconnected), step 8, ladder, subject 22642, error
  correction 2, managed power.
- **PC:** candidate 14 installed (`desktop-d8ec74bdbf584e08`); the only Strehl process was the owner's receiver
  (pid 78676). No python, cargo or Wow process. No quiet flag, no GPU lock. C: 196.2 GB free.
- **Worktree:** two files from night 4 were already there and are left alone: `rig-night/run_series.sh` (staged) and
  `rig-night/launch.ps1` (untracked).
- **Hashes** (backed up to `C:\strehl-scratch\impl\rig-day7\backup-owner\` at 13:41:23), the same as nights 5 and 6:

  | File | SHA-256 |
  | --- | --- |
  | `capture.json` | `71d24ac36f880444…` |
  | `capture-lens-memory.json` | `f2441b35b775d9b5…` |
  | `holds.json` | `77ad0fba61a94369…` |
  | `optical-cutoffs.json` | `e5fb843603eee9d1…` |
  | `optical-restore-choices.json` | `c67b6a05ea3015dd…` |

  The Pi's `holds.json` (`886447b0698d0119…`) is copied to `/root/holds.json.owner-before-day7`.
- **Dead-man** `deadman2.py watch 360 16:45`, pid 100128, armed 13:41:35, before anything was powered. It can cut the
  camera's plug.
- **Loggers:** thermostat every 30 s (pid 78792); host and hold transitions (`d3log.py`, pid 94668).
- **Test desktop** S (pid 93204, 13:41:5x) on scratch Capture settings, with a copy of the owner's `holds.json`. The
  owner's desktop was not opened.

## Session 1: the lamp, one stand (13:42 to 14:54)

**The stand** (VERIFIED, `results/day7/d3log.txt`, `thermostat.jsonl`): applied through test desktop S at 13:42:06. The
hold program found Heat 21 and read back Heat 15. Host settle to 13:57:00, cap 15:12:00. Indoor 21 C at the stand,
22 C at 13:45, 20 to 21 C through the blocks, 20 C at the release.

**The furnace** (MEASURED, 181 reads): idle at every read from 13:41:15 until the release. The first read running was the
hold program's read-back at the release, 14:54:01. Whether it ran before 13:41 is not known. So every block started at least
21 minutes after the last time the furnace could have run (the brief asks 20).

**Blocks** (`rig-night/d7lamp.py`): 8 four-shot groups at 62 739, f/8, ISO 100, 1 s, lamp on, survey kind under the
stand, 32 RAWs each, about 62 s each. Thermostat Heat 15, idle, before and after every block. Smear figures are from
the installed checker's replay (`STREHL_FOLLOW_SMEAR=on`, the frame-blur lane's `r5_replay.py`, capture listings
unchanged), `results/day7/replay-<tag>/`, summed by `n6look.py`.

**Switches** (MEASURED, the host's state and `switches.jsonl`):
- Camera powered 14:02:12 (host `on_for_s` 8 at 14:02:20, connected 14:02:20). Exposure at that first connect: ISO
  100, 1 s (655370), f/8, four-shot (as night 6 left it).
- Lamp lit 14:02:21 (cold since 03:06).
- Lamp off 14:17:32 with the camera left on; lamp on 14:29:32 (12 min off).
- Camera off 14:36:43 (standby, then its plug; plug read off at 14:36:44), lamp left on; camera powered again 14:48:45
  (connected 14:48:52).

| Block | Start | After | Folder (`caps\day7\`) | RAWs, GB | Smear report | Flagged members | Score median / p10 | Witness shift rms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| L1-1 | 14:02:23 | lamp 0 min, camera 0 min | `stack-1797372143232-52011` | 32, 1.646 | nothing to report | 1 of 32 | 0.985 / 0.963 | 0.205 px |
| L1-2 | 14:04:23 | lamp 2 min | `stack-1797372263005-52011` | 32, 1.631 | nothing to report | 0 | 0.988 / 0.966 | 0.162 px |
| L1-3 | 14:06:23 | lamp 4 min | `stack-1797372382984-52011` | 32, 1.628 | nothing to report | 1 | 0.985 / 0.953 | 0.130 px |
| L1-4 | 14:08:23 | lamp 6 min | `stack-1797372503463-52011` | 32, 1.632 | nothing to report | 1 | 0.981 / 0.954 | 0.113 px |
| L1-5 | 14:10:23 | lamp 8 min | `stack-1797372623017-52011` | 32, 1.632 | nothing to report | 6 | 0.978 / 0.930 | 0.134 px |
| L1-6 | 14:12:23 | lamp 10 min | `stack-1797372743003-52011` | 32, 1.638 | nothing to report | 0 | 0.981 / 0.958 | 0.140 px |
| L1-7 (the null) | 14:16:23 | lamp 14 min | `stack-1797372983179-52011` | 32, 1.636 | nothing to report | 3 | 0.982 / 0.953 | 0.148 px |
| L2-1 | 14:29:34 | lamp re-lit 0 min, camera 27 min | `stack-1797373774430-52011` | 32, 1.666 | nothing to report | 5 | 0.977 / 0.923 | 0.135 px |
| L2-2 | 14:31:34 | lamp re-lit 2 min | `stack-1797373894130-52011` | 32, 1.643 | **"Moved while shooting: 8 of the 32 frames in 8 planes are smeared along one direction."** | 8 | 0.977 / 0.910 | 0.147 px |
| L2-3 | 14:33:34 | lamp re-lit 4 min | `stack-1797374014169-52011` | 32, 1.645 | nothing to report | 4 | 0.983 / 0.941 | 0.162 px |
| L2-4 | 14:35:34 | lamp re-lit 6 min | `stack-1797374133997-52011` | 32, 1.644 | nothing to report | 4 | 0.983 / 0.935 | 0.130 px |
| L3-1 | 14:48:53 | camera 0 min, lamp on 19 min | `stack-1797374933928-52011` | 32, 1.635 | nothing to report | 1 (one group `demote`) | 0.985 / 0.951 | 0.259 px |
| L3-2 | 14:50:46 | camera 2 min | `stack-1797375046951-52011` | 32, 1.641 | nothing to report | 1 | 0.988 / 0.959 | 0.237 px |
| L3-3 | 14:52:47 | camera 4 min | `stack-1797375167389-52011` | 32, 1.641 | nothing to report | 4 (one group `demote`) | 0.985 / 0.934 | 0.220 px |

L3 ended at 14:53:49, 18 minutes before the cap. Per-group member scores are in
[results/day7/firstlook.txt](rig-night/results/day7/firstlook.txt).

### The still null against night 6 (MEASURED figures; the comparison is UNVERIFIED and unreviewed)

| Run | Flagged members | Score median / p10 |
| --- | --- | --- |
| Today, L1-7 (the null) | 3 of 32 | 0.982 / 0.953 |
| Today, L1-6 | 0 of 32 | 0.981 / 0.958 |
| Night 6, P3 / P4 / P5 (fan off) | 0 of 96 | 0.990 / 0.989 / 0.987 ; p10 0.980 / 0.976 / 0.972 |
| Night 5, A1 / A2 / A3 (fan on) | 0.062 / 0.031 / 0.094 of members | 0.983 / 0.986 / 0.982 ; p10 0.946 / 0.963 / 0.941 |

**The null is not still by night 6's measure.** The smear report is silent on it, as on P3 to P5. But it has 3 flagged
members against night 6's none, and its 10th percentile is 0.953 against 0.972 to 0.980. It sits with night 5's fan-on
arms. The bathroom fan's state today is not known.

### First look (UNVERIFIED, not reviewed)

- **No block shows night 6's furnace signature** (P1 and P2: a third of members flagged, median 0.954 to 0.957).
- **The day's background is soft at random.** Single soft members (0.81 to 0.93) appear in all three phases, in every
  member position, and not at the start of a block. Flagged members: L1 12 of 224, L2 21 of 128, L3 6 of 96.
- **L1 (lamp and camera cold together) was not softer in its first minutes.** Its blocks at 0 to 4 minutes have 2 of
  96 members flagged; its blocks at 8 to 14 minutes have 9 of 96.
- **L2 (lamp re-lit, camera warm) was the softest phase**, and the only report of the day (L2-2). That does not fit a
  lamp-onset effect on its own, since L1's cold lamp started quiet. It may be the time of day (14:29 to 14:37). Today's
  data cannot separate the two.
- **L3 (camera cold, lamp warm) has a larger four-shot witness shift**, 0.22 to 0.26 px rms against 0.11 to 0.16 px in
  L1-3 to L2-4. L1-1 (camera 0 min) also read 0.205 px. This fits the camera's known warm-up walk
  (`camera_warmth`, tau 6.7 min). Its smear scores are like L1's.

### Session 2 not run

By the root's rule ("if the first session shows the day is not quiet enough to be useful (the still null is clearly
worse than night 6's), stop after session 1, restore, and say so"), session 2 was not run.
- Night 5's ring was member 1 at 0.959 and member 2 at 0.983. Today the 10th percentile of members in a still block
  was 0.91 to 0.96. A ring of that size would not stand out from the day's background. (ARGUED)
- Everything was restored at the end of session 1 (below).

### Notes for whoever runs session 2 (from the code and night 5's journal; ARGUED, not run)

- **A Start needs a connected camera** (`run_stack`: "Connect a camera first"). "From rest" therefore means: power and
  connect (as the owner's Connect does), set the marks (they are cleared on every connection change,
  `Controls::sync_connection`), then Start. The marks' focus moves fall just before the Start.
- **Every Start with its own hold leaves the camera idle** through its 900 s settle before plane 1 (night 5's ordinary
  Start: `hold_applied` at +10 s, `holds_settled` at +910 s, the approach 62 662 -> 62 471 -> 62 599 at +910 to +913 s,
  the first exposure at +913 s). So S1 and S2 already have the camera idle for 15 minutes; a literal S3 adds a second
  15 minutes. A stand taken first, then a Start that adopts it ("settling 0 s"), gives the brief's S3 without that.
- **The retake of plane 1 at the end falls after the release.** The host refuses a stand while a capture's hold is
  applied ("A capture's holds are applied"), and the stack's end sets Heat 21. Today the house read 20 C at the
  release and the hold program's own read-back (14:54:01) already showed the furnace running. Read the furnace state around each retake.
- `rig-night/d7start.py` (wake, plan, start TAG) is written for this and compiles. It has not been run.

## Restore and read-back (14:53 to 14:55)

- **14:54:01:** the stand was released through test desktop S. The hold program read back Heat 21; the host read the
  hold `released`. Test desktop S closed (`shutdown_accepted`; pid 93204 gone).
- **14:54:20:** the camera's exposure was as found, **ISO 100, 1 s, f/8, four-shot**, and read back. **14:54:22:** the
  owner's settings were sent and read back equal: marks 55760 / 56780, step 8, ladder, subject 22642, error correction
  2, managed power.
- **Camera off, lamp off:** the lamp off and the camera off through the host (standby, then its plug). **Both plugs
  read off, 0 W, at 14:54:23**, and again at 14:54:32 with the host disconnected ("Camera shut down · supply off").
- **Thermostat read at 14:54:24 and 14:54:32: Heat, 21 C**, as found. The furnace was running on its own call (indoor
  20 C, below the owner's set-point). Read from the thermostat, not from the command's reply.
- **Host:** nothing held (the stand's record reads `released`, ended `by_hand`), alerts [].
- **Byte-equal to as found (14:55:20):** `capture.json`, `holds.json`, `capture-lens-memory.json`,
  `optical-cutoffs.json`, `optical-restore-choices.json` (same SHA-256 prefixes as above, modification times unchanged),
  and the Pi's `/etc/strehl-capture/holds.json` (`filecmp` equal, `886447b0698d0119…`, 14:55:28). The backups and the
  scratch copies of the owner's settings were then deleted.
- **Stopped, all mine:** dead-man pid 100128 (14:54:39, after the read-back; it never fired), the thermostat and
  transition loggers (14:54:41), the three drivers (ended by themselves), test desktop S.
- **Running at 14:55, not mine:** the owner's receiver (pid 78676), and another lane's work started from 14:46
  (`session-hold`: a python driver, a PC-side `strehl-capture-headless.exe` on its own scratch config, cargo and clippy).
  They were left alone. No quiet flag.
- **Captures** in `caps\day7\`, every frame kept: 14 blocks, 448 RAWs, 22.96 GB (list in
  [results/day7/captures.txt](rig-night/results/day7/captures.txt)). C: 126.2 GB free at 14:55 (196.2 GB at 13:41;
  about 23 GB of the drop is these captures).

## What went wrong

- `d7end.py`'s last line (the host's settings) printed nothing: a key clash in its print. The same read was taken by
  hand at 14:54:32 and is above. The script is fixed.
- Nothing else. The dead-man never fired.

## 2026-12-15 20:23 to 20:25: install of candidate 15 on the PC (install only)

The owner's word, through the root: yes to installing candidate 15 on the PC. Candidate 15 is candidate 14 plus
Relief, an optional control in Develop that is off by default. Steps: the "Candidate 15" section of
[integration.md](integration.md) (main d54de24be). PC only: no Pi, rig, camera, lamp or heating action.

- **20:23:38, nothing in progress (VERIFIED):**
  - `idle.ps1` gave `idle_s=1,024 wow=0 cpu_load=5`. The owner was at the PC recently.
  - The only Strehl process was the receiver (pid 78676, started 01:06, no window). It used 0.00 s of CPU in 10 s.
  - The newest file in `D:\StrehlCaptures` is from 12-09. No render and no `strehl-cli` was running.
  - Another lane's scratch test host (`session-hold`, `strehl-capture-headless.exe` on its own config) was running.
    It was left alone. No quiet flag.
- **Package** `C:\strehl-scratch\impl\integration\c15\package\`, receipt `desktop-package.json`,
  build `desktop-5a08dae8bbe8f782`. All 9 receipt files matched (0 mismatches). Hashes as named:
  - `Strehl.exe` `1f0bb7b069b8c4f71339cd9e34b297a207b0b8981ba47202b825f7ffe5ef2df9`
  - `strehl-cli.exe` `090fa6fcf91b8d87039c71725f57322102d68de44dcb1e7153ad5ec036c67132`

  Checked with `python C:\strehl-scratch\impl\rig-day7\c15check.py <folder>`, which hashes every receipt file.
- **The owner's files before (20:24:20)**, SHA-256 prefix, with size and write time kept in
  `C:\strehl-scratch\impl\rig-day7\owner-before-c15.tsv`. Script:
  `pwsh -NoProfile -ExecutionPolicy Bypass -File C:\strehl-scratch\impl\rig-day7\ownerhash.ps1 <out>`.
  - `capture.json` `71d24ac36f880444`, `holds.json` `77ad0fba61a94369`, `capture-lens-memory.json` `f2441b35b775d9b5`
  - `projects.json` (the library) `371d6ec9bd60aaff`, `activities.json` `6eced2afdab59d74`, `studio.json`
    `ae0ae19c88a394e8`, `workspace.json` `e783ec2459526395`
  - `export-presets.json` `6f547d35f2d4e971`, `develop-presets.json` `6f83d4b2e28a828c`, `depth-signatures.json`
    `2edbfe484a7d317a`, and the four older `projects.*.json` copies
  - the hold programs (`heating-hold.py` `f455c662b6b667a3`, `t6-heat-target.py` `f12f0dbc3a6c0bf4`) and
    `heating-hold.log` `45c7fa9115951e38`
  - `optical-cutoffs.json` `e5fb843603eee9d1`, `optical-restore-choices.json` `c67b6a05ea3015dd`
  - `receiver.json` `6251d567ef82c581`
  - `D:\StrehlCaptures`: 17 470 files, 674 571 414 885 bytes, newest 2026-12-09 22:35:15 UTC. Nothing writes to D:
    in this install.
- **Backup:** `robocopy "%LOCALAPPDATA%\Programs\Strehl" "%LOCALAPPDATA%\Programs\Strehl-backup-20261215-pre-c15" /E`
  (exit 1: files copied, none failed). It holds 10 files and 110 137 486 bytes, equal to the installed folder.
  `Strehl.exe` `e55a92508662b7db…64c6c3` (candidate 14), `strehl-cli.exe` `7842bc6b9a2ecda6…`. Every earlier backup
  is kept (the root's word).
- **Receiver stopped 20:24:43** by `pwsh -NoProfile -File "%LOCALAPPDATA%\StrehlCaptureReceiver\Stop receiver.ps1"`
  (exit 0). Pid 78676 was gone and port 8789 was free. Nothing else was stopped.
- **The `source` subfolder:** the install folder had none (candidate 14's install left none), so nothing was deleted.
  The package was copied without its `source` snapshot, to keep candidate 14's layout:
  `robocopy C:\strehl-scratch\impl\integration\c15\package "%LOCALAPPDATA%\Programs\Strehl" /E /XD source` (exit 1,
  20:24:53). The firewall rule and the shortcuts were not touched.
- **Installed (VERIFIED):** 9 of 9 receipt files match (0 mismatches). `Strehl.exe` `1f0bb7b0…2ef9`, `strehl-cli.exe`
  `090fa6fc…c132`. `strehl-cli.exe --version` gives `strehl 0.1.0-alpha.6 (desktop-5a08dae8bbe8f782)` (exit 0).
- **Receiver started 20:25:01** by
  `pwsh -NoProfile -File "%LOCALAPPDATA%\StrehlCaptureReceiver\Start receiver automatically.ps1"` (exit 0), from the
  installed copy with the same config. **Pid 73368**, listening on 0.0.0.0:8789. `/api/status` with the receiver's own
  key (not printed) answered HTTP 200, `ok: true`, at 20:25:18. **The receiver was down for 18 s.**
- **The owner's files after (20:25:24): all 21 lines equal** (hash, size and write time, and the D: count, bytes and
  newest time).
- **Shortcuts:** `Desktop\Strehl Capture.lnk` still targets the installed `Strehl.exe --capture`. The Startup
  `Strehl RAW Receiver.lnk` still runs `Start receiver automatically.ps1`.
- The installed desktop was not opened. Nothing ran from the installed folder except the version line and the
  receiver's start script.
- **Rollback to candidate 14:**
  `pwsh -NoProfile -File "%LOCALAPPDATA%\StrehlCaptureReceiver\Stop receiver.ps1"`, then
  `robocopy "%LOCALAPPDATA%\Programs\Strehl-backup-20261215-pre-c15" "%LOCALAPPDATA%\Programs\Strehl" /E`, then
  `pwsh -NoProfile -File "%LOCALAPPDATA%\StrehlCaptureReceiver\Start receiver automatically.ps1"`.
