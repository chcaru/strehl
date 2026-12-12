# Lane rig, day 3 (2026-12-12, from 11:31): candidate 3 installed, the hold fix on the rig

Brief: [briefs/rig-day3.md](briefs/rig-day3.md) (main 329bda483). The root ran Parts 0, 1, 2 and 4, not Part 3 (that is
tonight). Owner's word: "sure" to "Deploy the hold fix to the Pi and the PC today and run a 25-minute capture check on
the rig?". Worktree `C:\strehl-scratch\impl\wt\rig-day2` (`impl/rig-day2`). Scripts are in [rig-night/](rig-night/);
the scratch is `C:\strehl-scratch\impl\rig-day3\s`. Labels: MEASURED, VERIFIED, ARGUED.

**Item 4 was not run today**, by the root's ruling. A seam can only be judged on a sharp subject, which means focusing
on the beetle, and today forbids that. It moves to tonight, after Part 3.

**Disk.** C: had 117 GB free at the start (not this lane's), so the root set today's floor to 100 GB. The host sends
every RAW to the owner's receiver, which writes to `D:\StrehlCaptures`, and a test desktop cannot change that target.
So each check's stack lands there first. I delete it by its exact id once its result is written down.

## Part 0: as found (11:31, reads only) and safety

- Camera plug off, lamp plug off. Thermostat **Heat, 21 C, idle**, indoor 21 C (11:31:45).
- Host 543d1130, MainPID 12054, idle, disconnected. The owner's settings: marks 55760 / 56780, step 8, ladder,
  subject 22642, error correction 2, managed power, Heating hold.
- On the PC: only the owner's receiver (pid 82100, `desktop-cff2da3d9855bc28`). No Strehl window, no render, no Wow.
- Backups:
  - `capture.json`, `capture-lens-memory.json`, `holds.json` and `hold-programs\` in
    `C:\strehl-scratch\impl\rig-day3\backup-owner\`;
  - the Pi's holds file in `/root/holds.json.owner-before-day3`.
- **Dead-man:** pid 66620, stale 360 s, deadline 13:45, armed 11:32:19, before anything was powered.
- **Thermostat logger:** pid 85756 reads every 30 s into `thermostat.jsonl` in the scratch, from 11:33. It reads only
  and does not feed the heartbeat.
- **Test desktop:** started on scratch settings, `--capture-settings C:\strehl-scratch\impl\rig-day3\s\settings\capture.json`.
  That folder holds copies of the owner's `capture.json`, `holds.json` and lens memory. `holds.json` names the
  owner's `heating-hold.py` by absolute path, so the house's Heating hold is the one tested.
- **Transition logger:** `rig-night/d3log.py`, pid 4400, writes `d3log.txt`. It logs the host's phase, message, holds,
  alerts and `retakes.off`, the plugs, and each new hold-program line.

## Part 1: candidate 3 installed (VERIFIED)

- **Pi** (11:32:43): `deploy-pi.py install C:\strehl-scratch\impl\integration\c3\pi`. The host went 543d1130a7de ->
  **2636d0d309ab**; the bridge is unchanged (fa00af42953c). Backup `/root/strehl-before-deploy-1797103943`. ok,
  watchdog heartbeat live.
- **Desktop and receiver** (11:33):
  - Checked first: no Strehl window, render or capture of the owner's running, and the receiver idle.
  - The install was backed up to `Strehl-backup-20261212-pre-c3` (`desktop-cff2da3d9855bc28`); the earlier backups
    are kept.
  - Receiver stopped, files copied, hashes equal to the package: `Strehl.exe` `e0b88469beea…`, `strehl-cli.exe`
    `111123877996…`.
  - The install reads **`desktop-5f7425b3e16f974a`**; `strehl-cli --version` agrees. Receiver restarted from the
    install (pid 58096, `/api/status` ok).
  - The receiver's archive tool is unchanged: c3 changes nothing in `strehl-raw-codec`.
- **Smoke: pass.**
  - Connect 11:33:42, ready in 9 s. One four-shot group at 1/4 s with the lamp: 4 RAWs received in
    `D:\StrehlCaptures\stack-1797104031939-21769`, started 11:33:51 this session, `raws_downloaded` true.
  - That stack was then **deleted by its exact id**.
  - The owner's settings were sent again (the restarted host had forgotten them) and read back equal. Thermostat
    11:34:16: Heat 21, idle.
