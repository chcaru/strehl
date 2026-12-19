# Installing candidate 20 on the PC, with the pairing key renewal (steps for a rig agent; not run)

Written by the integration lane on 2026-12-19, in the form of candidate 19's install
(`experiments/frontier-impl-2026-12-10/integration.md`, "Installed (2026-12-18, 00:29, PC only)"). Nothing here has
been run. Run it only on the owner's word passed on by the root, with the root's quiet flag, the owner away by the idle
probe, and the rig idle.

- **PC only.** The Pi's programs are candidate 16's byte for byte (the cross-build of this candidate gives
  `strehl-capture-headless` `ed5946aa...cf58f` and `strehl-sony-ptp` `fa00af42...4501`): **no Pi deploy.**
- **The package:** `C:\strehl-scratch\impl\integration\c20\package\`, build `desktop-0af176782e80c7dc`; `Strehl.exe`
  `4c5f4fc622a8359367702429bda40bf37fcbdb0e4f720a81aaf912a507fe06b0`; `strehl-cli.exe` `5083d503142c08eb898e1af9a6f4c9d2c5c9037a819d730aa70428850e12b794`. Its receipt is `desktop-package.json` beside them.
- **The key renewal rides on the install** because the owner's desktop is closed for both. The renewal script is
  `experiments/quality-fixes-2026-12-18/qf-key/renew-pairing-key.py` (reviewed in `reviews/qf-key.md`, never run on
  the real Pi). It restarts the Pi's capture service, which forgets the owner's marks, plan and subject outline,
  so the host's plan is recorded before and put back after, as the rig lanes do.
- **This round's rule on the owner's files** holds throughout: under `%LOCALAPPDATA%\strehl` only
  `develop-presets.json`, `export-presets.json` and `projects.json` may be opened; `capture.json`, `holds.json`,
  `hold-programs` and `%LOCALAPPDATA%\StrehlCaptureReceiver` by names, sizes and times only. Candidate 19's
  `owner-files19.py` hashes `capture.json` and `holds.json`: run it with those entries reduced to name, size and
  time, or not at all. The renewal script reads and rewrites `capture.json` itself; it never prints a key or an
  address, and nothing else may.
- The camera is never left on. Every end, failed or not, leaves the lamp off and the camera's plug cut, as rig day
  12 did; start a dead-man watcher before anything powers the camera and stop it by its id at the end.

## A. As found (read only)

1. `powershell -NoProfile -ExecutionPolicy Bypass -File C:\strehl-scratch\impl\root\idle.ps1`: idle_s 300 or more,
   wow 0, and the root's quiet flag present.
2. The install folder `%LOCALAPPDATA%\Programs\Strehl`: every file against candidate 19's receipt
   (`C:\strehl-scratch\impl\integration\c19\package\desktop-package.json`); `Strehl.exe` must be
   `795f8f95bcfbf4173b4b3539c5784f2968c534d2ac9423b4b51a21587d8699f8`. If not, stop and report.
3. Processes from the install folder: only the receiver (`Strehl.exe --capture-receiver --config ...`). A desktop
   window open: stop and ask the root (the owner closes it; never close it yourself).
4. The receiver: its process id, command line and port; `/api/status` ok
   (`experiments/frontier-impl-2026-12-10/integration/c19/receiver-status.py`).
5. The camera host, one `GET /api/state` (`experiments/frontier-impl-2026-12-10/integration/c17/host-holds.py`, no
   command): phase disconnected or ready, not busy, no hold active or standing, no alert, both plugs off.
6. **The host's plan as found**: rig day 12's `d12.py found` (`experiments/quality-fixes-2026-12-18/rig-day12/d12.py`,
   with this session's own `STREHL_RIG_SCR`) writes `as-found.json`: the plan (Start, End and whether they are set,
   step, settle, approach, timeout, the highlight ladder, the subject, error correction, retakes, managed power, ROI),
   the exposure, the lens position, the holds, the plugs, the thermostat (read only) and the Pi's state. Keep it.
7. The owner's files, shortcuts and the firewall rule, as candidate 19's install read them (`links-before.txt`),
   under the rule above; `%LOCALAPPDATA%\Strehl\holds\` listed (must be empty).

## B. The PC install (about a minute; the receiver is down about 3 s)

1. **Backup:** `robocopy "%LOCALAPPDATA%\Programs\Strehl" "%LOCALAPPDATA%\Programs\Strehl-backup-<date>-c19-desktop-ba170de2daa14c26" /E`
   (exit 1 is a copy). Check it file for file by hash against the install folder.
2. **Stop the receiver** by its process id from A.4 (`Stop-Process -Id <pid>`), after reading the holds once more
   (none).
3. `robocopy C:\strehl-scratch\impl\integration\c20\package "%LOCALAPPDATA%\Programs\Strehl" /E /XD source`.
4. **Start the receiver** with the Startup shortcut's own script, `Start receiver automatically.ps1` (the same
   program path, arguments and working folder as found). Check its process, port and `/api/status`.
5. **Read back:** the install folder against this package's receipt (every file equal); `strehl-cli.exe --version`
   and `Strehl.exe --engine-worker --version` both print `desktop-0af176782e80c7dc`; the shortcuts and the firewall rule as found.
   Do not open the desktop.

## C. The pairing key renewal (the desktop stays closed)

1. **On the Pi, read only:** `sudo grep -rs log_input /etc/sudoers /etc/sudoers.d`. If anything is printed (sudo
   input logging on), **stop**: the script sends the key on sudo's standard input. Report to the root.
2. **Check:** `python -I experiments/quality-fixes-2026-12-18/qf-key/renew-pairing-key.py check --host <the Pi> [ssh
   options as tools/sony-control/deploy-pi.py takes them]`. It changes nothing. Anything but a pass: stop.
3. **Renew:** `python -I ...\renew-pairing-key.py renew --host <the Pi> [ssh options] --provision
   C:\dev\blog\death-of-software\projects\strehl\outputs\pi-capture-2026-11-11\private` (the main checkout's private
   provisioning folder, git-ignored). **Keep the printed stamp** in the session's notes (it is not a secret). Exit
   0: pass. Exit 2: refused, nothing changed (read why). Exit 3: failed and put back. Exit 4: run `status`, then
   `rollback --stamp <stamp>`, and report.
4. **The host's plan back** (the service restart forgot it): as rig day 12's `d12.py restore` did, send the plan
   recorded in A.6 and read it back until nothing differs (`plan_diff` empty: Start, End, their set flags, step,
   settle, approach, timeout, ladder, subject, error correction, retakes, managed power, ROI, lens travel); return the
   lens to its position as found; the exposure as found. If the camera must be powered for that, power it through
   the host, and at the end power it off through the host and check its plug reads off (cut it if not). Lamp off.
5. **Copies of the old key:** `python -I ...\renew-pairing-key.py copies --under C:\strehl-scratch`. Delete each file
   it lists, one explicit path each, after looking at its name (never print its contents).
6. **Read back:** the host answers the PC's settings (a `GET /api/state` through `host-holds.py`, which reads the key
   from `capture.json` at run time): idle, no hold, plugs off, the plan equal to A.6.

## D. As left

- The same readings as A, written beside A's: the install folder equal to the package's receipt; the receiver up;
  the host idle with its plan as found; plugs off; the owner's files equal (but `capture.json`, which the renewal
  rewrote with one string changed: its size and time only); the shortcuts and firewall rule equal;
  `%LOCALAPPDATA%\Strehl\holds\` empty.
- Tell the root: the owner's phone page must be paired again (the desktop's "Phone control · QR code" link), and
  the Pi forgot its marks and outline as after any update (the plan was put back).

## E. Roll-back

- **The PC:** if a hold is on, release it; `Stop receiver.ps1`; `robocopy
  "%LOCALAPPDATA%\Programs\Strehl-backup-<date>-c19-desktop-ba170de2daa14c26" "%LOCALAPPDATA%\Programs\Strehl" /E`;
  `Start receiver automatically.ps1`. Candidate 19 reads everything candidate 20 writes: no saved file, field or
  format changed, and its group journal records (made with the gain term, at their own version) are never read
  by candidate 19, which measures again (section 12 of `integration.md`).
- **The key:** `renew-pairing-key.py rollback --host <the Pi> [ssh options] --stamp <stamp>` puts both sides back on
  the old key from the backups the renewal made (`capture.json.key-renewal-<stamp>.bak` beside the PC's settings,
  `/etc/strehl-capture/headless.json.key-renewal-<stamp>.bak` on the Pi; the provisioning copies' backups beside
  them); it ends with exit 3 by design. Then the plan back as in C.4. The backups hold the old key: once the owner
  is content, they are deleted (the root's call).
