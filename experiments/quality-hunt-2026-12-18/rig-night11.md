# Lane rig-night11 (2026-12-18, from 01:34): candidate 19 on the rig, and captures for the quality hunt

Brief: the root's message of about 01:30 (blocks A to G, limits) and the round's
[README.md](README.md). The owner's words at 01:25, through the root: "you can use the rig tonight as usual".
Procedure: `experiments/frontier-impl-2026-12-10/rig-handover.md`. Worktree
`C:\strehl-scratch\impl\wt\rig-night11` (`impl/rig-night11`, from main a9f1e46c7). Scratch
`C:\strehl-scratch\impl\rig-night11\`; captures `C:\strehl-scratch\impl\rig\caps\night11\<block>\`; small
results in [rig-night11/](rig-night11/). Scripts in `experiments/frontier-impl-2026-12-10/rig-night/` on this
branch (new: `d11deadman.py`, `d11sets.py`).

## Programme (written 01:35; times move with the night)

| Time | Block | What | Heating |
| --- | --- | --- | --- |
| 01:35 to 01:45 | 0 | Safety order; dead-man `d11deadman.py` (deadman2's end state plus the camera's exposure, aperture and shots as found and the lens to 59,523), deadline 06:50; loggers; camera on; live view at 59,523 to check the stage | none |
| 01:36 to 01:45 | A1, A2, A4 | A pass at once after launch; close, reopen within 15 s, pass; the request log's place | stands under about 2 min |
| 02:30 to 02:50 | A5, A3 | Full pass at the close-up, Accept; the cap line on Accept's long plan, read with the stand held | about 15 min |
| 02:50 to 04:15 | B | The product close-up stack under one hold: settle 15 min, the slab sized so settle plus capture ends about 80 min after hold-on | about 85 min |
| 04:15 to 04:40 | D | Darks, lamp off, while the house heats (at least 20 min) | none |
| 04:40 to 05:30 | C, C2, E, F | A stand (15 min settle), then survey runs at one plane: repeats, settle check, ISO set, flicker set; requests fitted | about 45 min |
| 05:30 to 05:45 | G | qh-capture R5 (furnace running, after the release) | none |
| 06:00 to 06:30 | | Restore and read-back (limit 06:45) | |

Heating off in all: about 150 min of the 170 allowed. Indoor under 19.0 C: release and no more hold work.

## Part 0: as found and safety (01:34 to 01:36)

All MEASURED, read from the devices.
- **01:34:** `idle.ps1` `idle_s=466 wow=0`. Among Strehl processes only the owner's receiver (pid 109400); the
  owner's desktop closed; **no desktop connected to the host**. No quiet flag. C: 434 GB free, D: 56 GB.
- **Host** ed5946aafd4a (MainPID 115392): disconnected; holds active [], alerts []; `lens_travel` near 1509, far
  63487; the owner's plan as day 10 left it (Start 23850, End 25206, `start_set`/`end_set` false, step 8, the
  ladder every 2 at 1/20 s with reactive 1/200 s, subject 22642, error correction 2, managed power on).
- Camera plug off, lamp plug off, 0 W. **Thermostat Heat 21, furnace idle, indoor 21 C.**
- The owner's five files hashed as on day 10 (`71d24ac3…`, `6bd1cfe9…`, `77ad0fba…`, `e5fb8436…`, `c67b6a05…`),
  backed up; listing 1 249 files (`owner-before.tsv`); D: 156 entries; `%LOCALAPPDATA%\Strehl\holds` 0 files;
  **`%LOCALAPPDATA%\Strehl\logs` absent**. The Pi's `holds.json` `886447b0…` copied to
  `/root/holds.json.owner-before-night11`.
- **Candidate 19** copied from `C:\strehl-scratch\impl\integration\c19\package` to
  `C:\strehl-scratch\impl\rig-night11\c19\`: `Strehl.exe` `795f8f95bcfbf4173b4b3539c5784f2968c534d2ac9423b4b51a21587d8699f8`,
  equal to the package's and to the installed copy's (build `desktop-ba170de2daa14c26`); `strehl-cli.exe`
  `461a76b2…`.
- **Dead-man** `d11deadman.py watch 360 06:50`, pid 48292, armed 01:35:57, before any plug. Loggers: thermostat
  (pid 65436), transitions (pid 105308).
- **Camera** powered through the host 01:36:17, connected 01:36:26: **as found ISO 100, 1 s (655370), f/8,
  four-shot**; "lens returned to 59523 (it woke at 55306)". Lamp lit 01:36:26.
- **The stage** (an offscreen live-view shot at 59,523, [liveview-59523.png](rig-night11/liveview-59523.png)):
  the weevil as on day 10, framed the same (antenna and club above, the scaled body below; peaking on the antenna
  shaft and body). Unchanged.

## Part 1: block A, candidate 19 (01:36 onwards)

| Step | Result | Evidence |
| --- | --- | --- |
| **A1**: a pass at once after launch | **the first move reached the host; the pass did not hold** | Desktop started 01:36:48.2 (lens at 62,000 before it started); `calibrate` 0.72 s after. The desktop's request log (`desk\S.json.log`): 01:36:48.648 "this desktop runs its holds as desktop c5d523c4"; 01:36:48.793 "sent hold_stand"; 01:36:48.823 "queued focus {"target":21400} … behind 1 waiting and one sent"; 01:36:48.943 "accepted hold_stand"; **01:36:48.946 "hold request 42 from the host: hold Heating (to desktop 59b432b5)"**. The host moved at once (`d3log`: 01:36:56 "Moving to 22465", the marks' middle first), the sweep finished (65 positions, window 51,487 to 63,487, range 55,593 to 62,047), stopped at stage `light` (01:38:46). **59b432b5 was this lane's offscreen screenshot instance**, which had registered at 01:36:36.259 ("this desktop runs its holds as desktop 59b432b5" in its log) and exited about 10 s before. The host's row: `failed`, "the desktop did not answer in time", `ended: desktop_lost`, with the lost-desktop alert. **The heating never changed** (Heat 21 throughout). Cause (ARGUED from these lines): the host addressed the hold to the last desktop it had seen, one that had just exited. Dismissed at 01:39:5x after Heat 21 was read. |
| **A2**: clean close, reopen within 15 s, pass | **pass** | Closed (`shutdown`, accepted) 01:39:58.1 to 01:39:58.6; a new desktop started 01:39:58.9 ("this desktop runs its holds as desktop 78362483" at 01:39:59.375); `calibrate` 0.93 s after; "hold request 43 from the host: hold Heating (to desktop 78362483)" at 01:39:59.723: **to the new desktop**. Row `held` at +8.5 s (`held_at` 01:39:59.7); the program's `hold` at 01:40:06.6 (Heat 15). No alert. The sweep ran (65 positions, range 56,313 to 62,090), stopped at the test stage 01:42:03; released by hand, the program's `release` at 01:42:14 (Heat 21). **Heating off 2 min 8 s**, a few seconds over the 2 minutes allowed before 02:30. |
| **A4**: where the request log goes | **pass** | `capture-requests.log` under the test desktop's scratch `LOCALAPPDATA` (`rig-night11\local\Strehl\logs\`, 28 kB at 01:42) and under the screenshot instance's (`shotlocal\Strehl\logs\`); **`%LOCALAPPDATA%\Strehl\logs` does not exist** (checked 01:36, 01:43; again at the restore). |

**Lesson kept for the night:** no offscreen screenshot in the minute before any hold request (a pass, a Start or
a stand); the cap line (A3) is read as words from the running desktop.

## Part 2: darks before the night's holds (01:44 to 01:58)

- **First try, not dark (01:44 to 01:51):** the lamp's plug was cut and read 0 W (01:44:24), but **managed power
  lit the lamp for every survey run** ("Studio light on · warming for 10 s"; `d3log` PLUGS light on at 01:45:03).
  Six runs at 59,523 (8 s, 1 s, 1/100 s, 2.5 s, 4 s, 5 s) are lit repeats, kept in
  `caps\night11\D-early-LIT-not-dark\` and marked so in the index. `d11sets.py` now switches managed power off for a
  dark set (and back after), and reads the lamp's plug before and after every run.
- **Darks, early (01:52 to 01:58), MEASURED:** managed power off, lamp plug 0 W before and after each run. ISO 100,
  four-shot, at 59,523: 4 groups at 8 s, 4 at 1 s, 4 at 1/100 s, 2 at 2.5 s, 2 at 4 s, 2 at 5 s
  (`caps\night11\D-early\`). Managed power back on at the end.
- **How dark the room is:** `strehl-cli lamp-check` (candidate 19) over the 8 s set: frame levels 0.25 to 0.48 DN
  above black, against 858 to 916 DN for the lit 8 s frames at the same plane. About 1/2 600 of the lit level
  (MEASURED; results in `rig-night11/lamp-check-*.json`).

<!-- BODY -->
