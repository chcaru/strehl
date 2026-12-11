# Lane rig, session 2: the on-rig acceptance, checklist (prepared 2026-12-11 02:40, before "go")

The tree is `impl/rig-night`, with `impl/integration` (c5b715cb6) merged in as 07f26301a. Scratch is
`C:\strehl-scratch\impl\rig-night2`, and scripts are in [rig-night/](./). Every line below gives what I
expect to see, then what counts as a failure. "Stop" means: put everything back as found, then report.

## Prepared (nothing switched)

- **Host cross-build at 07f26301a.** WSL, `linux/cross-build.sh` with CR stripped: exit 0, "Compiling
  strehl-capture". `strehl-capture-headless` d92cbfd037e2…, `strehl-sony-ptp` cdafa90821cc…
- **Deploy dry run.** `deploy-pi.py 10.0.0.178 install <build> --dry-run`: exit 0. The nine "would"
  actions are those of reviews/linux.md section 7:
  - verify the units (passed);
  - make a backup in `/root/strehl-before-deploy-…`;
  - install both watchdog units, then `daemon-reload`;
  - create `/usr/local/lib/strehl-capture/holds` (root:root, 0755);
  - stop the host;
  - replace both binaries (26ec5d13 → d92cbfd0, adfa3d52 → cdafa908);
  - start and wait;
  - `enable --now` the timer.

  `rollback --latest --dry-run` exits 2, "no complete strehl-before-deploy-* folder", which is correct
  before any deploy. **On "go" the build is redone at the commit the root names, and the dry run is run
  again.**
- **The Pi as read at 02:38 (`pi.py look`, read only).** Host MainPID 8919, started 2026-12-09
  22:15:33, NRestarts 0. No watchdog timer, no programs folder, no `holds.json`. Binaries 26ec5d13 and
  adfa3d52. Uptime 6 days.
- **The installed desktop as read.** `desktop-83f6ca522ea01536`. The receiver is pid 72016, `Strehl.exe
  --capture-receiver`, started 2026-12-10 00:10. No interactive window is open. Backups present:
  `-20261209-pre-handover` and `-20261210-pre-reportfix`.
- **Test hold, host side** (`pi.py place` / `unplace`). The program is
  `/usr/local/lib/strehl-capture/holds/strehl-test-hold` (sh, root:root 0755). Each call appends one
  line to `/var/lib/strehl-capture/test-hold.log`; `hold` prints its token. `/etc/strehl-capture/holds.json`
  (root:root 0644) holds two entries:
  - "Test line": command, on the host, settle 30 s, cap 60 min;
  - "Heating": command, on the desktop, settle 120 s, cap 60 min.

  Both settle times are short only to keep the session bounded. They are not a recommendation: the night's
  settle was over 11 min.
- **Heating hold, desktop side.** `heating_hold.py hold|release|check` wraps the owner's thermostat
  script, which prints readings only. `hold` prints the mode it found, as the token, then sets Off.
  `release` puts the token's mode back, or Heat if the token is empty. The desktop's `holds.json` in the
  session's settings folder names it with the absolute python path. `check` was tried read only: exit 1
  (Heat).
- **Dead-man.** `deadman.py` as in session 1, with `STREHL_RIG_SCR=…\rig-night2`. The dry run (02:41) fired
  at 10.2 s on a test heartbeat, read the thermostat (Heat 21) and the host (disconnected, off), and sent
  nothing. On "go": a live trial with everything as found, then armed (stale after 360 s, deadline 07:00).
  It restores the thermostat mode, the host settings as found (`night.restore` puts back step, error
  correction, managed power, subject and ROI: exactly what a host restart loses), lamp and camera off, and
  managed power.
- **Rollback commands** (each puts the previous version back in one command):
  - host: `python tools/sony-control/deploy-pi.py 10.0.0.178 rollback --latest --identity … --known-hosts …
    --host-key-alias 10.0.0.187`;
  - desktop and receiver: `pwsh -File experiments/frontier-impl-2026-12-10/rig-night/desktop-rollback.ps1`.
    It stops the receiver by path, mirrors the backup back, restores the archive tool and starts the
    receiver. Its dry run against an existing backup: exit 0, "receiver processes to stop: 72016".

## Questions for the root before "go"

1. **Two acceptance lines have no scripted route in the product.**
   - **Cancel** in (b) is `PlanIntent::CancelStillnessProbe`.
   - **"Measure this hold"** in (f) is `HoldMeasureIntent`.

   Both are UI-only: the control interface (`AgentCommand`) has `measure_stillness`, `check_lamp`,
   `calibrate`, `stop_calibration`, `start_capture` and `capture_command` (holds), but no cancel and no
   hold measure. AGENTS.md forbids driving the app with Computer Use. Either an agent operation is added
   (a code change and a new payload), or the owner clicks, or those two lines are recorded "not run".
2. **The rule "every frame kept"** meets the product deleting its own probe, lamp-check, calibration-survey
   and proof frames by design (it is part of what is under test). I read the rule as covering frames I
   take; I will let the product delete its own and count them from the journals.
3. **The settle times** in `holds.json` (30 s and 120 s) are set for time. Say if you want the heating
   hold's settle longer.
4. **Backups.** The owner's note says keep two install backups and delete the oldest. I will add a third
   (`-20261211-pre-acceptance`) and delete none unless you say so.

## On "go", in order

| # | Step | Expect | Failure |
| --- | --- | --- | --- |
| 1 | As found (reads): rig, thermostat, every host setting (`found.json`), desktop `build_id`, receiver pid, Pi `look` (MainPID, binaries) | The same as above, or recorded as it is | none (whatever is found is "as found") |
| 1b | Dead-man live trial, then armed | Every step OK, nothing changes | any step FAILED: stop |
| 2 | Desktop update: copy the install to `Strehl-backup-20261211-pre-acceptance` (and the receiver's `strehl-raw-archive.exe` beside it); stop the receiver by path; delete `source`; copy the payload over; update `strehl-raw-archive.exe` from the payload if it has one; `Start receiver automatically.ps1` | `desktop-package.json` names the payload's build; the receiver answers on 8789; one Strehl.exe receiver from the install | stopping is refused by the system: **stop and tell the root**; the receiver does not answer: roll the desktop back |
| 2b | A frame to the new receiver: camera on, one single test RAW at the lens's position, kept and moved | the RAW arrives on D:, "saved on PC", sha matches | not received: roll back the desktop, stop |
| 3 | Camera disconnected; build at the named commit; dry run read; `install` | exit 0; new MainPID, NRestarts 0; timer active; `watchdog.heartbeat` updating every 20 s; `/root/strehl-before-deploy-*/manifest.json` present | exit 2: read the refusal, fix the precondition only; exit 3 (no heartbeat): `list-timers` and `journalctl`, and stop if it is not explained; anything else: `rollback --latest` |
| 3b | Restore what the restart lost: connect, then `night.restore` (step, error correction on and max 2, managed power, subject, ROI, highlight, shots, lens) | every row OK | a row DIFFERS that cannot be set: stop |
| 3c | `pi.py place`; the host loads `holds.json` | `holds` in the state with "Test line" and "Heating", no file error, no `watchdog_warning` | a file error or a refusal sentence: fix the file only |
| 4 | Desktop session: `scripts/strehl-control.py --exe <installed Strehl.exe> launch --capture --capture-settings <scratch>\settings\capture.json` (a copy of the owner's settings, never printed), `open_capture`, connected | the snapshot shows connected, check during capture on, `holds_desktop` names "Heating" | not connected: stop |

## Acceptance (each line pass or fail, with what was seen)

| Line | How | Pass | Fail |
| --- | --- | --- | --- |
| a1 | A plan that fits: marks 55760..56780 at the stack's step | The admission shows its footprint and disk rows; the stack starts | refused while it fits |
| a2 | A plan far too large: marks over the lens's whole travel, step 1 (tens of thousands of planes) | Refused with its reason before any frame; the sequence id unchanged; no new folder | a frame taken, or no reason given |
| b1 | `measure_stillness` at the busiest position | Two runs of four shots arrive (8 RAWs), a conclusive Stillness row, both folders deleted, the host's shutter back at the plan's, the lamp as found | fewer frames, inconclusive at 1 s, a folder left, shutter or lamp changed |
| b2 | Null: two test runs at the same short shutter one after the other, then `strehl stillness probe --long A --short B` | B1 and B2 kept 1.00 within the stated error, conclusive | a loss read |
| b3 | Cancel during the long run's exposure, then a two-plane stack | The host idle, transfer not failed, the run folder removed, the stack completes | **no scripted route (question 1)** |
| c1 | `check_lamp` on a lamp lit under 1 min | Twenty RAWs read; "not steady" expected (session 1: 1.4 to 2.7 % rms) | not run, or "steady" with rms over 0.5 % |
| c2 | `check_lamp` again after at least 15 min | "Lamp steady to …" (session 1: 0.13 to 0.41 %) | |
| c3 | The rung rule (`capture-lamp.json` `rung_rule: true`), one calibration | The plan's line names the short group moved off the ripple, or says nothing moved | no line, or a banded short group kept with no reason |
| c4 | `start_capture` while `check_lamp` runs | Refused | a stack starts |
| d1 | Both holds ticked (`hold_enable`); a stack of about 10 planes | The journal shows hold, then the settle (≥120 s), then the first frame; release at the end; the test log has hold and then release; the thermostat is Off during the stack and back to Heat after; the report has a "Holds:" line | any frame before the settle ends; no release; the thermostat not back |
| d2 | Kill the host (`pi.py kill-host`) mid-stack with both holds applied | systemd restarts it; the timer's pass or the start-up sweep releases the test hold within about 20 to 65 s; the desktop releases the heating (R2, about 30 s); the camera reconnects | no release within 2 min (then release by hand); the host does not come back |
| d3 | Kill my desktop instance mid-stack | Its detached watchdog releases the heating; the host marks the stack and releases the test hold at its end; a new desktop starts and connects | the heating stays Off over 2 min |
| d4 | Reboot the Pi mid-stack | After boot the start-up sweep and timer release the test hold; the desktop releases the heating on lost contact (30 s); host, camera and lamp come back | no release; the host is not back in 5 min (then stop and roll back) |
| e | `calibrate` with both holds ticked | Holds applied at its start (journal and test log), standing through its review, released on Start or leaving Capture | a frame of the survey with the holds not applied |
| f | "Measure this hold" on Heating: held 5 min, released 5 min with the furnace called (the only forced run, at most 6 min, target untouched at 21 C), held 5 min | Frames arrive, a verdict with numbers | **no scripted route (question 1)**; by script the same three phases as session 1 can be read with `strehl stillness compare` instead |
| g | One stack of about 20 planes at 1 s, holds on, error correction on (no `error_correction_off` in its events) | Completes; the new desktop develops it (GPU lock); the report has the group report, the "Holds:" line and the stillness trace | not complete, error correction off, a line missing |
| g2 | No stack is removed by a lamp check or a probe | Every stack folder of the session is still there after b1/c1/c2 | a stack folder gone |

## Afterwards

- Restore and read back:
  - lamp and camera off;
  - the host's settings as found (EC, managed power, step, marks);
  - thermostat Heat 21 C;
  - `pi.py unplace` (no `holds.json`, as found). The programs folder and timer stay with the new host.
- Move my captures to `C:\strehl-scratch\impl\rig\caps`, at most 25 GB. D: never under 20 GB.
- Leave the new desktop and host in place, unless the host or receiver was unstable, a capture could not
  complete, or frames were lost. In those cases run both rollbacks and say so.
- Stop my desktop instance and the dead-man. Delete the scratch, including the copy of the owner's
  capture settings.

## The root's answers (02:5x)

1. A lane is adding the missing control operations (start, follow, read, cancel and close for "Measure this
   hold"; Cancel for the probe and the lamp check). They come in the payload named at "go", spelled as the
   helper spells them. If they are not ready, b3 and f are recorded "not run" and f's three phases are taken
   by script and read with `strehl stillness compare`.
2. The product removes its own helper frames by design: let it, and count them from the journals. Copy a
   helper run's frames into the captures folder before removal where that does not get in the product's
   way, the probe's and the measurement's above all. Every frame my own scripts take is kept.
3. 30 s and 120 s are accepted for tonight because this session proves function. **The record must say that
   tonight's evidence (session 1) puts the real settle of a heating hold above eleven minutes, so 120 s is
   not a recommendation.**
4. Add the new backup and delete none.
5. At (f), re-read session 1's two series with the final build and put both readings side by side in the
   record. Session 1's figures were read with my build of 2787e6e41, which has the settle fix. The "slow"
   word came from the held, released, held order itself, not from the build.
