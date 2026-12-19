# Candidate 20 installed on the PC, and the pairing key renewed (2026-12-19, 01:41 to 01:51)

The owner's word, through the root: "yes, please install 20", to "Install candidate 20 on the PC and renew the
camera host's pairing key on the Pi and the PC?". Steps:
[integration/c20/install-candidate-20.md](integration/c20/install-candidate-20.md), sections A to D, with the root's
gates. Install agent: lane `rig-day12` (worktree `C:\strehl-scratch\impl\wt\rig-day12`, fast-forwarded to main
`df7bb231d`). Scratch `C:\strehl-scratch\impl\rig-day12\inst\`. Read-only helper:
[rig-day12/inst20.py](rig-day12/inst20.py) (receipt, folder hashes, the owner's files with `capture.json`,
`holds.json`, `hold-programs` and the receiver's folder by name, size and time only, the Strehl processes). The host's
plan: rig day 12's `d12.py found` and `restore`. All readings MEASURED.

## Result

- **Installed:** candidate 20, `desktop-0af176782e80c7dc`, read back from the installed files: 9 of 9 equal to the
  package's receipt; `strehl-cli.exe --version` and `Strehl.exe --engine-worker --version` both print
  `strehl 0.1.0-alpha.6 (desktop-0af176782e80c7dc)`.
- **Receiver:** running from the new files, pid 62344, started 01:51:11, the as-found command line (the installed
  `Strehl.exe --capture-receiver --config` the receiver's own `receiver.json`), listening on 0.0.0.0:8789,
  `/api/status` ok. It was restarted twice (section B, and once more: see "Differences").
- **Key renewal: done.** Stamp `20261219-014807`. Both sides on the new key, the old key refused, the PC's settings
  open the host.
- **The host's plan:** put back and read back equal (`plan_diff` empty).
- **C.5:** 220 scratch copies deleted, all under `C:\strehl-scratch\impl\integration\c19\` and `c20\`.

## A. As found (01:41 to 01:43)

| Step | Reading |
| --- | --- |
| A.1 | `idle_s` 58,281, `wow` 0. **The root's quiet flag was absent** (see "Differences") |
| A.2 | `%LOCALAPPDATA%\Programs\Strehl`: 9 of 9 equal to candidate 19's receipt, its `desktop-package.json` equal, no other file or folder; `Strehl.exe` `795f8f95…d8699f8` |
| A.3 | From the install folder only the receiver, pid 109400, started 12-18 00:29:31, `--capture-receiver --config`. No desktop. The other Strehl process was another lane's `strehl-cli.exe --json` from the c20 package (left alone) |
| A.4 | Receiver: 0.0.0.0:8789 pid 109400; `/api/status` HTTP 200, `ok` true, nothing arriving |
| A.5 | Host (`host-holds.py`, one GET): disconnected, not busy, no hold active or standing, Heating defined, no alert |
| A.6 | `d12.py found` 01:42:37: plan Start 23,850, End 25,206, neither set, step 8, 500 / 128 / 120, the ladder every 2 at 1/20 s with a reactive 1/200 s, subject outline at 22,642, error correction on (2), managed power on, ROI 0.1 / 0.1 / 0.8 / 0.8, lens travel 1,509 to 63,487, `lens_restored` to 59,523; holds none; both plugs off, 0 W; thermostat (read) Heat 21, idle, 21 C; D: 156 entries, 59.6 GB free; Pi: MainPID 115392, binaries `ed5946aafd4a` and `fa00af42953c`, `holds.json` `886447b0…` |
| A.7 | The owner's files (`inst20.py owner`, `inst\owner-before.tsv`): 12 settings and state files (SHA-256, but `capture.json` and `holds.json` by size and time), `hold-programs` and the receiver's folder by name, size and time; `Strehl\holds` empty; `Strehl\logs` absent. Shortcuts and the firewall rule (`inst\links-before.txt`): `Strehl Capture.lnk`, the Startup `Strehl RAW Receiver.lnk`, the two receiver scripts, "Strehl RAW receiver (installed desktop) - home LAN only"; equal to candidate 19's record |

## B. The PC install (01:42 to 01:43)

Before B: no desktop of the owner's open (only the receiver from the install folder); the host's holds none.

1. **Backup** `%LOCALAPPDATA%\Programs\Strehl-backup-20261219-c19-desktop-ba170de2daa14c26`: robocopy /E exit 1;
   10 files, equal to the install folder file for file by SHA-256 (01:43:06).
2. **Receiver stopped** 01:43:06.9, `Stop-Process -Id 109400` (checked first to be the receiver by its path and
   command line); gone at once.
3. `robocopy C:\strehl-scratch\impl\integration\c20\package "%LOCALAPPDATA%\Programs\Strehl" /E /XD source`: exit
   1 (6 newer files copied).
4. **Receiver started** by `Start receiver automatically.ps1` (exit 0) at 01:43:09.9: pid 50052, listening at
   01:43:10.3; down about 3.4 s.
5. **Read back:** 9 of 9 equal to candidate 20's receipt (`Strehl.exe` `4c5f4fc6…`, `strehl-cli.exe` `5083d503…`),
   its `desktop-package.json` equal, no other file; both version lines `desktop-0af176782e80c7dc`; `/api/status`
   ok; shortcuts and firewall rule equal to A.7. The desktop was not opened.

## C. The pairing key renewal (01:47 to 01:50)

1. **sudo input logging** (on the Pi, read only, `grep -rs log_input /etc/sudoers /etc/sudoers.d` as root): grep
   exit 1, 0 lines. Nothing printed: go on.
2. **`check`** (01:47:57, exit 0): Strehl processes: the receiver only; the PC key opens the host: pass; host idle:
   pass; Pi `same_key` true, `idle` true.
3. **`renew --provision <the main checkout's private provisioning folder>`** (01:48:07 to 01:48:08, exit 0):
   backups `capture.json.key-renewal-20261219-014807.bak` (PC), `headless.json.key-renewal-20261219-014807.bak`
   (Pi, and in the provisioning folder), `open-pi.url.key-renewal-20261219-014807.bak` (provisioning folder);
   the Pi changed, the new key accepted and the old refused; the PC's settings written; the key in force opens the
   host; the other refused; plugs off after; `headless.json` and `open-pi.url` in the provisioning folder renewed.
   "RESULT pass". **Stamp `20261219-014807`** (not a secret; for `rollback --stamp`). The service restart: Pi
   MainPID 150415 from 09:48:08 GMT, NRestarts 0, active; binaries unchanged (`ed5946aafd4a`, `fa00af42953c`).
   The script's output was written to a file and shown only through a filter that withholds any line with a
   string of 32 or more letters and digits or an address; none was withheld.
4. **The host's plan back.** After the restart the host held Start 0, End 0, step 1, no ladder, no subject, error
   correction off. A disconnected host takes no settings, so the camera was powered through the host
   (`d12.py restore`: the dead-man pid 35204, armed 01:48:33 first; **no lamp, no capture, no live view**). Sent
   01:48:40 to 01:48:51: step, settle, approach, timeout, ladder, subject outline, error correction (2), the marks
   at 23,850 and 25,206, managed power. The camera set to ISO 100, 1 s, f/8, four-shot (the owner's as found on rig
   day 12; not read at a connect in this session) and the lens to 59,523, read back equal (01:48:52); the camera
   powered off through the host 01:48:53, its plug read off, 0 W; the lamp's plug never on. **Camera on about 13
   s.** Read back at 01:49:00: `plan_diff` empty (Start, End, both read not set as found after power-off, step,
   settle, approach, timeout, ladder, subject 22,642, error correction, retakes 2, managed power on, ROI, lens
   travel, the warm-up law).
   **What the restart made the host forget that cannot be put back:** its run counter (sequence back to 0) and
   the history it keeps in memory: the runs it named and the retake run it pointed at. The marks themselves are
   back at their values; as found they were not set, and they read not set again.
5. **Copies of the old key** (`copies --under C:\strehl-scratch`): 220 files listed, by name only, never opened:
   `capture.json` (204) and `headless.json` (16) under `C:\strehl-scratch\impl\integration\c19\` (cross builds,
   stand-ins, screenshots, hold views, part 2 rounds) and `c20\` (cross, r56, step 2), written 12-17 19:45 to
   12-19 00:22 by the integration lanes; sizes 222 to 603 bytes. None outside those two folders, none of the
   owner's. Each deleted by its own `Remove-Item -LiteralPath` line (script generated from the list after a check
   that every path lies under those folders and is named `capture.json` or `headless.json`); none left; `copies`
   again lists nothing. Path list kept in scratch (`inst\copies-listed.tsv`) until the root's word. **Not deleted:**
   the renewal's own backups (they hold the old key, for a roll-back): `capture.json.key-renewal-20261219-014807.bak`
   beside the owner's `capture.json`, its Pi and provisioning-folder twins. The root's call once the owner is content.
6. **Read back** (01:50:25): `host-holds.py`, with the key from the PC's renewed `capture.json` at run time:
   disconnected, not busy, no hold, Heating defined, no alert. `status`: the Pi holds the PC's key, service active,
   answers its own key, no plug on, nothing busy, `ok`.

## D. As left (01:49 to 01:51)

| Item | As left | Against as found |
| --- | --- | --- |
| Install folder | 9 of 9 equal to candidate 20's receipt, its receipt equal, no other file | the new build |
| Version lines | `desktop-0af176782e80c7dc` (CLI and engine worker) | |
| Receiver | pid 62344, started 01:51:11, the as-found command line, 0.0.0.0:8789, `/api/status` ok | restarted |
| Host | disconnected, idle, no hold, no alert; plan equal (`plan_diff` empty) | equal (sequence reset) |
| Pi | `strehl-capture` active, MainPID 150415, NRestarts 0; binaries as found (candidate 16's; no deploy); `holds.json` `886447b0…` equal | service restarted once |
| The host and the PC's key | the host answers the PC's settings with the new key; the old refused | renewed |
| Plugs | camera off 0 W, lamp off 0 W (01:48:53, 01:50:37) | equal |
| Thermostat (read) | Heat 21, idle, 21 C (01:50:37) | equal |
| The owner's files | all equal by hash, but `capture.json`: 239 bytes as before, a new write time (the renewal); its `.key-renewal-…bak` beside it | as the steps expect |
| Receiver folder | by name, size and time: `receiver.log`, `receiver-error.log` (both empty) and `receiver.pid` rewritten by the starts; everything else equal | as at every start |
| `hold-programs` | by name, size and time: equal | equal |
| `Strehl\holds`, `Strehl\logs` | empty; absent | equal |
| Shortcuts, start scripts, firewall rule | equal | equal |
| `D:\StrehlCaptures` | 156 entries, listing equal; 59.6 GB free | equal |
| Backups in `%LOCALAPPDATA%\Programs` | new `Strehl-backup-20261219-c19-desktop-ba170de2daa14c26` (candidate 19, the roll-back); the older ones untouched | one added |
| Processes of this agent | dead-man 35204 stopped last after the read-back (it never fired); none left | |

## Differences from the steps

- **A.1, the quiet flag:** absent. The root's message said another lane renders with the package's CLI and is to
  be left alone, which a quiet flag would forbid; the install went on with that render running (it reads the
  package, the install only copied from it). Recorded for the root.
- **C.4 powered the camera** for about 13 s, as the steps allow ("If the camera must be powered for that"), with
  no lamp, no capture and no live view. The root's gate said the plugs stay off throughout; the host takes no plan
  while no camera is connected, so the plan could not be put back otherwise.
- **The receiver was started a second time (01:51:09 to 01:51:12, down 3.2 s).** The start in B.4 ran from this
  agent's PowerShell tool, and the receiver it started (pid 50052) was inside that tool's job object
  (`IsProcessInJob` true) and held the tool's call open. A job's end could have taken the owner's receiver with it.
  It was stopped by its id and started again by the same start script from a shell outside any job: pid 62344,
  `IsProcessInJob` false, the same command line, `/api/status` ok. The held tool call then ended.
- The steps' A.7 names candidate 19's `owner-files19.py`; `inst20.py owner` was used instead, which reads
  `capture.json`, `holds.json`, `hold-programs` and the receiver's folder by name, size and time only.

## What the owner must do

- **Pair the phone again:** the desktop's "Phone control · QR code" link (the old phone link holds the old key).
- Open Strehl as usual; it reads the new key at its start. No other step: the plan and the subject outline are
  back on the host, the receiver runs from the new build.
- When content: the renewal's backups (old key) may be deleted (the root's call): the `.key-renewal-20261219-014807.bak`
  files beside the PC's `capture.json`, on the Pi beside `headless.json`, and in the provisioning folder.

## Roll-back

Section E of the steps, with the backup `Strehl-backup-20261219-c19-desktop-ba170de2daa14c26` and the stamp
`20261219-014807`.
