# Review of lane linux: the deploy, the watchdog units, the heartbeat and the hold folder (2026-12-11, night)

Reviewer: independent; I wrote none of the lane. Worktree `C:\strehl-scratch\impl\wt\linux`, branch
`impl/linux`, from 334b71915. Scope: 928b134d4, 95e9e139b, ee511a0ae, 502ee07a9 and the record's "Deploy and
watchdog". Scripts and logs in [linux/](linux/).

## Verdict

**ACCEPT WITH FIXES** (2cf65a3bc). **Safe to run on the owner's Pi tonight: yes, at the fixed head and with
the checks below.** Before my fix it was not. A full disk or a dropped SSH link part-way through could leave
the host stopped or half replaced, and after a failed backup `rollback --latest` would have installed a
truncated binary. I reproduced each of these in an alternate root before fixing it.

## The root's ruling on hold programs, built (see "Hold programs: the ruling" below)

## Fixes I made (2cf65a3bc, `tools/sony-control/pi-install.py`)

Test: [linux/review-tests.sh](linux/review-tests.sh) (WSL, as root, alternate roots under
`/tmp/strehl-rr-linux`, removed at its end). Before the fix: 2 passed, 5 failed
([before](linux/review-tests-before-fix.log)). After it: 8 of 8 passed ([after](linux/review-tests-after-fix.log)).
MEASURED.

| Case | Before | Now |
| --- | --- | --- |
| A. The disk fills during the binary swap (5 MB tmpfs) | Putting back stopped at its first failed copy. Left behind: a new `strehl-capture-headless` beside the old bridge, a 2.2 MB `strehl-sony-ptp.strehl-new` and an empty `.strehl-new`. On the Pi the host would have stayed **stopped**: the start comes after the put-back, which raised. | A failed copy leaves no partial file. Every put-back step is tried and a failure recorded, and the host is started at the end whatever failed. Result: both old binaries in place, no `.strehl-new` left. |
| B. The disk fills while the backup is made, then `rollback --latest` | The backup folder held a truncated 1.3 MB binary and no manifest. `rollback --latest` took it as an older binaries-only backup and **put the truncated binary in place** (exit 0). | The backup is written to `<name>.partial` and renamed only when complete. `--latest` takes only backups that have a manifest, and any backup is refused if its binaries' hashes differ from the manifest. Here: "no complete strehl-before-deploy-* folder" (exit 2), and the binaries are untouched. |
| C. The SSH session ends mid-run (SIGHUP, output closed, during the swap) | The installer died (exit -1) with the units, `daemon-reload` and the hold programs' folder done, no put-back, and no record of what it did. On the Pi this lands **after `systemctl stop`**. | It ignores the hang-up and finishes, or puts back. Lines it can no longer print go to its log, which starts at its first change: `/root/strehl-deploy-<time>.log`. Here the run completed (`"ok": true` in its log) and the root holds the whole new deploy. |
| D. Two runs at once | Nothing kept them apart: both back up, stop, swap and use the same `.strehl-new` names. | `flock` on `headless.json`, which creates no file. The second run is refused: "another deploy or rollback is running" (control: with the lock free, the run goes ahead). |
| E. RAWs waiting (written as the missing assertion for the lane's own control 7) | refused | refused, root unchanged |

Also in 2cf65a3bc, ARGUED (these paths run only on a live system):
- The idle check runs again just before `systemctl stop`, so a capture started since the first check is not cut.
- A hold applied outside a capture (`holds.active`) refuses the deploy.
- The staged copies in `/home/strehl/strehl-deploy-*` are removed after every run. Before, they were left after a refusal, a failure, and a run that changed nothing.

The lane's own placement tests pass unchanged, including "tree unchanged" after the dry run, the second run
and a refusal ([placement-after-fix.txt](linux/placement-after-fix.txt),
[placement-fail-after-fix.txt](linux/placement-fail-after-fix.txt)).

**The two pieces I broke:**

| Broken | Caught by | Exit |
| --- | --- | --- |
| `h.idle(cfg)` removed from `install` | my case E (the lane's control 7 only prints an exit code; nothing asserts it) | 1 ([break-idle.log](linux/break-idle.log)) |
| Heartbeat freshness without its 65 s bound (`at <= now` only) | the lane's `the_host_says_when_its_timer_watchdog_has_not_run`, at the stale heartbeat | 101 ([break-heartbeat.log](linux/break-heartbeat.log)) |

Both restored; case E is kept in the script.

## Answers

### 1. Can the deploy leave the Pi without a working host?

Order of an install: idle check, then `systemd-analyze verify`, then the backup. Next the units are written and
`daemon-reload` runs, the programs' folder is made, the host is stopped (after a second idle check), the binaries
are swapped and the host is started and waited for, and the timer is enabled. The script then waits for the
heartbeat. What a failure at each step leaves now:

- **Before or during the backup:** nothing changed. At most a `.partial` folder, which is cleaned up.
- **Units, reload or programs' folder:** the units are put back or removed, the timer is disabled if it was not running before, and `daemon-reload` runs. The host was never stopped. The programs' folder is left, and the run says so.
- **Stop:** put back; the host is started again if it is not active.
- **Swap or start (new binary will not answer within 30 s):** the old binaries are put back and the host is started. `Restart=on-failure` restarts a crashing new binary every 5 s, and the 30 s wait then fails, so the old one comes back.
- **Timer enable:** everything above is put back.
- **No heartbeat within 45 s:** exit 3. Nothing is undone, and the host runs. This is the one outcome the operator must act on.

Other cases:

- **Backup completeness:** the two binaries, both watchdog units if they existed, and a manifest (hashes, which units existed, the timer's state, whether the programs' folder existed). It does not cover the Sony SDK libraries or `strehl-sony-control` in `/opt/strehl-capture`, but the deploy never touches those.
- **Rollback:** `rollback --latest` restores exactly what the manifest records. Units that did not exist before are removed, and the timer is disabled if it was off. The empty programs' folder is left, and the run says so. VERIFIED in the lane's placement run 5 and in the control above.
- **A capture running:** refused by the idle check (busy, capturing/paused/scanning, camera connected, scheduled stack armed or running, RAWs in RAM, queued or pending). The check is repeated before the stop.
- **Host unreachable half-way:** the program is read whole before it runs (`python3 -`). A connection lost after that no longer stops the run (case C). If the link is lost, the local `deploy-pi.py` exits with an SSH error or no result. Read `/root/strehl-deploy-*.log` on the Pi.
- **Disk full:** cases A and B. The Pi has 110 GB free on `/`, so this does not apply tonight.
- **Run twice at once:** case D.

### 2. What a restart loses

- **Lost** (the host keeps it only in memory, as the 2026-12-07 deploy recorded in `experiments/software-round-2026-12-07/pi-deploy.md`):
  - the plan step, marks, subject outline and highlight groups;
  - error correction (comes back off);
  - managed power (comes back off);
  - the sequence number. It is 151 now and comes back as 0. Run folders are named by time, so nothing collides; desktops of this branch find runs by request id.
- **Kept** (files in `/var/lib/strehl-capture`): the program settings (warm-up, sentinels), `lens-position.json`, `lens-travel.json`, the schedule, journals, receipts and the transfer queue. The deploy refuses while that queue is non-empty.
- **Holds:** the Pi has no `holds.json`, so no hold can be applied tonight. In general:
  - The host stops on SIGINT (`KillSignal=SIGINT`, `TimeoutStopSec=240`) but does not release holds when it exits.
  - A hold left applied would be released by the new host's start-up sweep, or by the timer's next pass once the owner process is gone.
  - The deploy now refuses while any hold is applied, so the operator releases it on purpose first.

### 3. The units (read as text, and the installed host's unit read on the Pi)

- **Who runs and what it can reach:** the watchdog runs as `strehl`, the host's own user, with no more access than the host. It has `NoNewPrivileges`, `ProtectSystem=strict`, `ProtectHome`, `PrivateTmp` and `UMask=0077`, and can write only `/var/lib/strehl-capture`. It keeps network access, which outlet releases need.
- **Possible tightening (not needed tonight):** `PrivateDevices`, `RestrictSUIDSGID`, an empty `CapabilityBoundingSet`. It cannot be narrowed to `.../holds` because the docs tell release programs to write in the state folder.
- **Timer period:** `OnBootSec=20s`, `OnUnitActiveSec=20s`, `AccuracySec=1s`. That is a pass about every 20 s (counted from each start), so 65 s is three missed passes plus margin.
- **At boot:** if a hold that needs release is ticked or applied, the notice shows until the first pass at about 20 s. That notice is true: no pass has run yet. No false notice otherwise.
- **After a reboot with a hold applied:** the records persist. The host's start-up sweep and the timer's pass both release the hold, and c8a's leases keep them from releasing it twice (ARGUED, reviewed in c8a).
- **A pass that hangs:** the timer does not start another while the service is still active, the heartbeat goes stale, and the notice appears after 65 s. True.

### 4. The hold programs' folder

- **Ownership:** `/usr/local/lib/strehl-capture/holds` and its parent are created root:root 0755 (VERIFIED in the placement run). `/usr/local` and `/usr/local/lib` on the Pi are root:root 0755 (read on the Pi). Both services see `/usr` read-only (`ProtectSystem=strict`). So the host process cannot add or change a program there.
- **Sudo is no way round it:** `strehl` has `NOPASSWD: ALL` sudo on the Pi, but `NoNewPrivileges=yes` in both units stops the service process from using it.
- **The refusal is not an allowlist.** It turns away paths under `/home`, `/root`, `/run/user`, `/tmp` and `/var/tmp`, as written, with `..` worked out, and with links resolved where the path exists. It can be got round:
  - a program in `/var/lib/strehl-capture`, which the host's user can write and both units can reach: accepted;
  - a relative path, or a path inside a `sh -c` string that is not at its start: not checked.
- **Does that give network code execution?** Not by itself. Hold programs run as the host's user, so this is no escalation. The network API writes only JSON settings, and a UI-made hold can never be a `command` (`UiHold::validate`). ARGUED.
- **Recommendation for the root:** refuse programs in folders the service's user can write (the state and RAM folders), or accept only `HOLD_PROGRAMS_DIR` and system folders. The owner has no holds file yet, so tightening now costs nothing.
- **Programs placed in the folder are not checked.** Their owner and mode are never looked at; the docs should say root:root 0755.
- **Pre-existing, not this lane's:** `/opt/strehl-capture` and its SDK libraries are mode 0777 on the Pi. Any local account can replace them, though the services see `/opt` read-only. Worth a `chmod 755` in a later deploy.

### 5. The heartbeat

- **Clock steps:** it stores the boot clock (`/proc/uptime`), so a wall-clock step cannot make it look fresh. VERIFIED by reading.
- **Remaining wrong-fresh case:** a heartbeat from the previous boot whose boot-clock time is at or below now reads as fresh. That needs the previous boot to have ended within about 65 s of the same uptime, for example a boot loop, and it lasts only until the first pass at 20 s. Low.
  - Fix for later: compare the stored `unix_ms` difference with the boot-clock difference. Not changed.
- **A watchdog that runs but cannot release:** it still writes its heartbeat, so the notice stays clear while releases fail. Its failures reach only the journal. The heartbeat proves passes run, not that releases succeed; the record says as much. Low.

### 6. Secrets

- **What the output contains:** a dry run or a failure prints action lines, paths, the first 12 characters of hashes, and the installer's error text.
  - The pairing key is used only in a request header and never printed. Exception text (urllib, JSON, systemctl) does not carry it. VERIFIED by reading and by the dry-run outputs.
  - Tracebacks show code lines, not values.
- **What can appear locally:** on an `scp` failure, the local traceback shows the command line: the key file's path (not the key), the user and the Pi's LAN address. These are already in the lane's record.

### 7. Dry runs against the Pi (read only; 23:59 and 00:06, before the 00:30 rig session)

- **`install --dry-run`:** exit 0, at 334b71915 ([before-fix](linux/pi-dry-install-before-fix.log)) and at 2cf65a3bc ([pi-dry-install.log](linux/pi-dry-install.log)). Every action:
  - verify the units: passed;
  - keep the previous binaries and units in `/root/strehl-before-deploy-<time>`;
  - install both watchdog units;
  - `daemon-reload`;
  - create the programs' folder;
  - stop `strehl-capture`;
  - replace `strehl-capture-headless` 26ec5d13… → d10e8f34…;
  - replace `strehl-sony-ptp` adfa3d52… → 2a99da52…;
  - start and wait;
  - `enable --now` the timer.
- **Note:** the camera bridge is replaced as well. Its build from this tree differs from the installed one, so the deploy brings every host and bridge change since 26ec5d13, not only the holds.
- **`rollback --latest --dry-run`:** exit 2, "no complete strehl-before-deploy-* folder in /root". Correct: none exists yet.
- **Read-only looks** (`systemctl cat/show`, `stat`, `sudo -n -l`, `df`, and one `GET /api/state` with the key read on the Pi and not printed):
  - host active, MainPID 8919 since 2026-12-09 22:15:33, NRestarts 0;
  - disconnected, idle, sequence 151;
  - `power` present as an object, which the deploy's readiness wait needs;
  - no `holds` in the state (the installed host predates them).
- Nothing was installed, enabled, restarted or replaced, and no camera, lamp, plug or thermostat command was sent.

## For the operator tonight

**Before:**
1. Run at 2cf65a3bc or later.
2. Disconnect the camera.
3. Check that no stack is armed and no RAW is queued.
4. Read the dry run's actions. They should match section 7: two replaces, two units, the folder, the timer.

**After:**
1. Exit 0. Exit 3 means no heartbeat in 45 s: check `systemctl list-timers strehl-hold-watchdog.timer` and `journalctl -u strehl-hold-watchdog`.
2. `systemctl show strehl-capture -p MainPID,NRestarts` should show a new PID and 0 restarts.
3. `/var/lib/strehl-capture/holds/watchdog.heartbeat` updates every 20 s.
4. `/root/strehl-before-deploy-<time>/manifest.json` exists.
5. Read `/root/strehl-deploy-<time>.log` if the SSH link dropped.
6. Then put back what the restart cleared: error correction, managed power, step and subject (`experiments/software-round-2026-12-07/pi-deploy/restore.py rig` with the camera on, or by hand).
7. To undo: `deploy-pi.py 10.0.0.178 rollback --latest` with the same SSH options.

## Hold programs: the ruling (after the first report)

The root ruled on the open point in answer 4. On a Linux host, a `command` hold's program is accepted only
from the holds folder, by its resolved real path, and only when neither the file nor that folder is writable by
the host's own user. Anything else is refused when the hold is loaded, with a sentence naming the folder.
Windows desktop holds are unchanged.

**Built** (`crates/strehl-capture/src/hold.rs`, `hold-sys.rs`):
- `HoldFile::check_programs(programs)` takes the program, which is the first word of each of `hold`,
  `release` and `check` of a host `command` hold. The program must be absolute, and inside `programs` both by
  its path as written (`..` worked out) and by its real path (links resolved). That refuses a link from outside
  into the folder, which the host's user could later repoint.
- It must be a file, and neither the file nor any folder from it up to `programs` may be writable by this
  process's user. Writability is judged from the mode bits against the effective uid and its groups
  (`geteuid`, `getegid`, `getgroups`).
- `HoldsConfig::programs` defaults to `HOLD_PROGRAMS_DIR`. The check runs where the lane's reach check runs:
  when the host loads its holds file (`timer_checks`, true in the host's configuration), first. On other
  platforms it is a no-op.
- The sentence names the folder and never an argument.
- `docs/pi-capture.md` now says so, including that `sh` or `python3` with a script as an argument is
  refused: name the executable script itself.
- **The deploy's folder passes:** `deploy-pi.py` and `provision-pi.py` create it and its parent root:root
  0755, which the service's user `strehl` cannot write. The test models this as root: a folder and program owned
  by another uid at 0755 are accepted, and the same folder at 0757 is refused. ARGUED for the Pi itself, where
  the test's non-root run skips that branch.

**Test:** `a_command_hold_runs_only_a_program_from_the_holds_folder_the_host_cannot_change` (Linux only).
- **Refused:** a holds folder the user can write (even its own program); the state folder; a link from the
  state folder into the holds folder; a `..` out of it; `/bin/sh`; a writable program file. Also the host
  loading such a file: the sentence, and no hold.
- **Control (accepted):** a read-only program in a read-only folder.
- **Fails first, MEASURED in WSL as root:**
  - with `check_programs` disabled: exit 101, "a writable holds folder: accepted";
  - with only the as-written check removed: exit 101, "a link from outside into the holds folder: accepted";
  - with the folders' writability ignored: exit 101, "a writable holds folder: accepted".
- With the check: exit 0, as is the lane's `a_command_hold_the_timer_cannot_reach_...`.

**Checks** (see the commit for the full runs):
- Windows `cargo test -p strehl-capture` and `--no-default-features`: exit 0, 180 passed each (the new test is
  Linux-only).
- clippy both feature sets: exit 0.
- fmt: exit 0.
- **WSL native (x86_64, as root, serial, `--no-default-features`):** 179 passed, 1 failed, exit 101. The
  failure is `a_lower_bound_age_is_not_held`, the lane's known WSL-only case ("Checks of this round"; it passes
  on the Pi).
- **Linux clippy `-D warnings`:** aarch64 and x86_64, exit 0 each.
- **Not run on the Pi:** a rig session was using it.

## Not checked

- A real deploy or rollback on systemd. The alternate roots have no services, so the stop, start and readiness paths and the put-back's final start are ARGUED from the code.
- Whether `enable --now` fires the timer at once on a long-running system. The 45 s wait will show it.
- `sudo` with `use_pty` relaying the hang-up to a program that ignores it: ARGUED (the program ignores SIGHUP and survives losing its output).

## Left behind

No process of mine running; nothing on the Pi created or left. Scratch `C:\strehl-scratch\impl\rr-linux\` deleted after this
record. The lane's placement scripts leave `/tmp/strehl-lane-linux/altroot` and `badrepo` in WSL. I did not
remove them: the harness refused the removal command. Remove by hand if wanted.
