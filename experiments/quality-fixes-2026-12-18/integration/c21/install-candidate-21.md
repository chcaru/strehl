# Installing candidate 21 on the PC (steps for an agent; not run)

Written by the integration lane on 2026-12-19, in the form of candidate 20's install steps
(`../c20/install-candidate-20.md`), without the key renewal (done with candidate 20's install). Nothing here has
been run. Run it only on the owner's word passed on by the root, with the owner away by the idle probe and the
rig idle.

- **PC only.** No crate the Pi's programs are built from changed since candidate 20 (`strehl-capture` depends on
  `strehl-raw-codec` alone; neither changed): the Pi keeps candidate 16's programs. **No Pi deploy.**
- **The package (final, the second cut):** `C:\strehl-scratch\impl\integration\c21b\package\`, build
  `desktop-b03534778d92b0f1`; `Strehl.exe` `088348b7118d72fd963c4e1f70408da2b9b51f2c0c542a45e29c048f09dc4cd5`;
  `strehl-cli.exe` `6c7608ea35da9cb2e25d768b1897fce62aa201f6a28e40b1a57ca6e78b5452c8`. Its receipt is
  `desktop-package.json`. The first cut (`c21\package`, `desktop-98884af0f3aab0a9`) is not to be installed: its
  Checks row kept a green mark with the still-clipped sentence.
- **This round's rule on the owner's files** holds throughout: under `%LOCALAPPDATA%\strehl` only
  `develop-presets.json`, `export-presets.json` and `projects.json` may be opened; `capture.json`, `holds.json`,
  `hold-programs` and `%LOCALAPPDATA%\StrehlCaptureReceiver` by names, sizes and times only.

## What changes for the owner

- When a capture's highlights stay clipped even in the shortest exposure, the Stack station's highlights check
  now says so, with the planes: "highlights still clipped in the shortest exposure on N planes (a to b); colour
  there is not true", and the row is marked for a look (the warning tone already used for rows the owner should
  look at), as the Capture station's "Highlight groups:" line is. Report only: the picture does not change.
- Nothing else. The colour lift for such highlights (`STREHL_HIGHLIGHT_PINNED_HUE=lift`) is in the engine but off
  and not offered in the desktop; with it off every picture is byte for byte candidate 20's. If it is used (the
  root's re-stack of the 12-05 scarab), one known small cost: a small green spot in a gap on the pronotum (about
  16 x 10 px near 4652, 2088) comes back at about half of off's strength, faint at 1:1 (the review).

## What is not proven

See `integration.md`, "Candidate 21", section 22. In short: the Checks sentence on a live render in the desktop (shown
on reopened renders); the lift on a second capture with the defect (none in hand); the four-shot CPU fold and the
rule 51 timings until the night session has run; the rig (not involved: no capture code changed).

## A. As found (read only)

1. `powershell -NoProfile -ExecutionPolicy Bypass -File C:\strehl-scratch\impl\root\idle.ps1`: idle_s 300 or more,
   wow 0, and the root's quiet flag present.
2. The install folder `%LOCALAPPDATA%\Programs\Strehl`: every file against candidate 20's receipt
   (`C:\strehl-scratch\impl\integration\c20\package\desktop-package.json`); `Strehl.exe` must be
   `4c5f4fc622a8359367702429bda40bf37fcbdb0e4f720a81aaf912a507fe06b0`. If not, stop and report.
3. Processes from the install folder: only the receiver (`Strehl.exe --capture-receiver --config ...`). A desktop
   window open: stop and ask the root (the owner closes it; never close it yourself).
4. The receiver: its process id, command line and port; `/api/status` ok
   (`experiments/frontier-impl-2026-12-10/integration/c19/receiver-status.py`).
5. The camera host, one `GET /api/state` (`experiments/frontier-impl-2026-12-10/integration/c17/host-holds.py`, no
   command): not busy, no hold active or standing, no alert, both plugs off. No plan change is needed: the host is
   not restarted.
6. The owner's files (names, sizes and times; the three allowed ones may be hashed), the shortcuts and the firewall
   rule, as candidate 20's install read them; `%LOCALAPPDATA%\Strehl\holds\` listed (must be empty).

## B. The PC install (about a minute; the receiver is down about 3 s)

1. **Backup:** `robocopy "%LOCALAPPDATA%\Programs\Strehl" "%LOCALAPPDATA%\Programs\Strehl-backup-<date>-c20-desktop-0af176782e80c7dc" /E`
   (exit 1 is a copy). Check it file for file by hash against the install folder.
2. **Stop the receiver** by its process id from A.4 (`Stop-Process -Id <pid>`), after reading the holds once more
   (none).
3. `robocopy C:\strehl-scratch\impl\integration\c21b\package "%LOCALAPPDATA%\Programs\Strehl" /E /XD source`.
4. **Start the receiver** with the Startup shortcut's own script, `Start receiver automatically.ps1` (the same
   program path, arguments and working folder as found). Check its process, port and `/api/status`.
5. **Read back:** the install folder against this package's receipt (every file equal); `strehl-cli.exe --version`
   and `Strehl.exe --engine-worker --version` both print `desktop-b03534778d92b0f1`; the shortcuts and the firewall
   rule as found. Do not open the desktop.

## C. As left

The same readings as A, written beside A's: the install folder equal to the package's receipt; the receiver up;
the host idle; plugs off; the owner's files unchanged; the shortcuts and firewall rule equal; `holds\` empty.

## D. Roll-back to candidate 20

If a hold is on, release it; `Stop receiver.ps1`; `robocopy
"%LOCALAPPDATA%\Programs\Strehl-backup-<date>-c20-desktop-0af176782e80c7dc" "%LOCALAPPDATA%\Programs\Strehl" /E`;
`Start receiver automatically.ps1`. Candidate 20 reads everything candidate 21 writes: no saved file, field or
format changed (rule 56 round trip in `integration.md`, "Candidate 21"); the engine's new progress fields
(`clipped_planes`, `clipped_first`, `clipped_last`, `clipped_hue`) are ignored by candidate 20's desktop.
