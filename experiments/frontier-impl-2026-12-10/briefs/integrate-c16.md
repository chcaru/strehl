# Brief: candidate 16 (candidate 15 and the session hold)

Written by the root on 2026-12-15. One fresh agent. Read this, then the contract
(`../README.md`), then in `../integration.md` only the sections "Candidate 15" and
"Candidate 8 at the hold lane's final head: payloads". Do not read the whole file.

## Goal

Build, check and package candidate 16 for the PC and the Pi. Install nothing.

Candidate 16 is:

- candidate 15 (`impl/integration` at 7af50a54d, installed on the PC), and
- `main` at 6e5535ce4 (documentation, the SYNTHESIS fold, `scripts/check-defaults.py`), and
- `impl/session-hold` at the head the root names in the dispatch (the hold kept between stacks,
  three rounds, reviewed), and
- `impl/review-hold2` (the review's records and its scenario scripts).

The PC payload changes (`Strehl.exe` runs as desktop, receiver and helper). The Pi payload
changes (`strehl-capture-headless`). The two must be installed together, so package both.

## Where to work

- Worktree `C:\strehl-scratch\impl\wt\integration`, branch `impl/integration`. Merge with
  `git merge --no-ff -F <msgfile> <branch>`; test each merge first with
  `git merge-tree --write-tree --name-only`.
- Scratch under `C:\strehl-scratch\impl\integration\c16\`. Package to `c16\package\` (PC) and
  `c16\pi\` (Pi), laid out as `c15\package\` and `c8\pi\` are.
- Scripts: start from `integration/c15/` in the record folder; copy what is reused to
  `integration/c16/`.
- The lane's record: `session-hold.md` in the record folder, sections 6 and 9, and `round3/`.
  The review: `reviews/session-hold/` on `impl/review-hold2`.

## Checks, in this order

1. **Merges.** Clean or not, and which files each brings. State which crates the diff from
   candidate 15 touches. If the engine (`strehl-core`, `strehl-raw`, `strehl-cli` render path,
   `strehl-gpu`, `strehl-edit`) is untouched, say so from the diff and render one witness master
   to show the picture equals candidate 15 byte for byte. If it is touched, stop and report.
2. **Suites** against the base lists of candidate 15: host with default features and with
   `--no-default-features`, `strehl-edit`, `strehl-ui`, `strehl-cli` (13 known failures, exit
   101), clippy and fmt base lists. Never `-q`; exit codes captured before any filter; look for
   "Compiling". Timed tests that fail under load: run each alone and say so.
3. **The hold on the packaged binaries, not the lane's frozen ones.** Run the lane's scenarios
   (round 2 and 3: eleven; the lane's nine) and the review's three against the packaged
   `Strehl.exe`. Every process uses a scratch `--capture-settings`, scratch library, cache and
   state, a scratch `LOCALAPPDATA` for receivers, and scratch ports. A fake hold program only.
   Power and session-end messages go to your own test windows only.
4. **Mixed versions and rollback.** New desktop with the installed Pi host (candidate 8
   behaviour) and candidate 15 desktop with the new host, as the lane's mixed-version runs do;
   then a hold record left by candidate 16 read by candidate 15 (the roll-back case).
5. **The Pi payload.** Cross-build as in the candidate 8 section. Give SHA-256 of each file. The
   lane's build gave `strehl-capture-headless` 06400428a423... and `strehl-sony-ptp`
   fa00af42953c... (unchanged). Say whether yours match and, if not, why (the merge changes the
   build identity). Linux tests under WSL, serial.
6. **The desktop.** With `scripts/strehl-control.py` on a test desktop (scratch settings):
   screenshots of the Capture step with a kept hold showing its row, the count-down and
   Release now, at 1680, 1440 and 1060 wide. Read the row's words against record section 9.
   The phone page: render it once (headless browser or the lane's method) and attach the image;
   the lane did not.
7. **Smoothness (rule 51, desktop).** Interaction with no hold configured: candidate 16 against
   candidate 15, with an A/A pair. Only when the idle probe
   (`powershell -NoProfile -ExecutionPolicy Bypass -File C:\strehl-scratch\impl\root\idle.ps1`)
   shows `wow=0` and `idle_s` above 600. Peak memory with it.
8. **`scripts/check-defaults.py`**: exit code and undeclared count (base: exit 1, 14 undeclared).
   A new switch or setting from the session hold must be declared; add it if missing.

## Record and report

- Add a section "Candidate 16" to `integration.md`: what it holds, each check with its label
  (MEASURED and so on), payload hashes, install steps and rollback steps for the PC and the Pi
  (the PC steps as in the candidate 15 install record in `rig-day7.md`; the Pi steps as in the
  candidate 8 install), and what is not proven.
- Commit on `impl/integration` with `git commit -F <msgfile> -- <paths>`. No push. No `-A`.
- Report to the root: verdict first (fit to install or not), then what the owner gets, then the
  checks as a short table, then the hashes, then the open list.

## Limits

- Install nothing. Do not touch the installed build, the owner's receiver (port 8789), the
  owner's settings or records, the Pi, or the rig.
- `C:\strehl-scratch\impl\locks\quiet.flag`: while it exists, start no build, test or render.
  The rig runs tonight from about 02:15; the root sets the flag then and removes it after. Wait
  with a background loop that ends when the flag is gone; use the wait for the record.
- GPU renders take `locks\gpu.lock` and need 35 GB of memory free. No CPU-fold render of a full
  stack without 45 GB available.
- Never put the PC to sleep, lock it, log off, restart or shut down.
- Stop only processes you started, by their ids.
- Disk: delete your build output and scratch when done; keep the package and the Pi payload.
  One `Remove-Item -LiteralPath` per target, never at the `C:\strehl-scratch` root.
- Sources under GPL, LGPL or AGPL are not to be opened (list in `AGENTS.md`).
- Documents: plain words, short sentences, no em dashes, British spelling, one final newline.
