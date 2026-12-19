# Review qf-review-key: the pairing key renewal (lane qf-key)

Status: done. Verdict: **ready to run once the root has done the three checks in "Before the
renewal runs"**. The lane's script had five defects that could leave the host down or the two sides
on different keys, and four smaller ones. All are fixed on this branch and tested against a
stand-in. Nothing was run against the owner's files, the Pi, the camera, the plugs or the
thermostat.

Branch `impl/qf-review-key`, based on the lane's head `5b57c8d56`. Commits: `0dfc18bdc` (a test seam,
nothing else), `6645f6bea` (the fixes), then this record and the stand-in. The script is
`experiments/quality-fixes-2026-12-18/qf-key/renew-pairing-key.py`. No key, address or credential is
in this record, the stand-in or the logs quoted here. Every key in the runs was made up per scenario
with `secrets.token_hex(24)` and never printed.

## Verdicts

| Point | Verdict |
| --- | --- |
| 1. Leaks | **Corrected.** No key, part of a key or address reached any output in 82 scenario runs. Two small paths fixed. One Pi setting to check by hand (sudo input logging). |
| 2. Consistency | **Corrected.** Three failure points ended badly: a failed restart left the host down while the script said "nothing changed"; a kill during the Pi run left the Pi on a key nobody else had, and `rollback` could not undo it; a failed PC write ended in exit 4 with both sides fine. All fixed and shown. |
| 3. Refusals | **Corrected.** The owner's desktop was let through when its settings path was written another way. A recovering host was let through. Both fixed. The receiver never reads the pairing key: confirmed. |
| 4. The files | **Confirmed, with two fixes**: a deploy could lock the new settings file during the renewal; a temporary file holding a key was left behind when a replace failed. |
| 5. Claims of sections 1 to 4 | **Confirmed, with corrections**: the host test is now run, not only read; the plugs can be switched by anyone on the LAN without the key; plug states with no reading were counted as off. |
| 6. Camera-off rule | **Confirmed.** A restart cannot power the camera or the lamp. The script sends no command. A plug switched on by someone else during the run is reported, not cut; an unread plug is now reported too. |

## The stand-in, so that it can be run again

Files in `reviews/qf-key-standin/`. Copy them to `C:\strehl-scratch\impl\qf-review-key\standin\` (the
paths are fixed there), make an empty `knobs\` folder beside them, then run from that folder's parent
with `MSYS_NO_PATHCONV=1` in Git Bash. `bin/systemctl` and `host.py` run in WSL: keep their line
endings LF (a checkout with `core.autocrlf` turns them to CRLF and breaks the shebang).

- **PC side:** a scratch `LOCALAPPDATA` (`...\qf-review-key\pc`) with a `Strehl\capture.json` that
  `harness.py` writes with a made-up key, controller `http://127.0.0.1:18787`.
- **Pi side:** the owner's WSL distribution (Debian), the Pi part run as root by
  `wsl.exe -d Debian -u root -- env PATH=<standin>/bin:... python3 -`, in place of `ssh ... sudo python3
  -`. Its settings file is `/tmp/qf-review-key/etc/headless.json`, owner 1000, mode 0600, folder 0750,
  as `provision-pi.py:46-47` makes them (uid 1001 there).
- **`bin/systemctl`:** `is-active` and `restart` for the stand-in host. A planted slow restart runs
  detached and goes on after its client is killed, as a systemd job does.
- **`host.py`:** the host, on 127.0.0.1 inside WSL (reached from Windows by WSL's localhost
  forwarding). It reads the key once at start, answers `/api/state` with 200 and an idle state for the
  key and 401 with the product's words for any other.
- **Knobs** plant each failure: `state.json` (merged into the state), `busy-after N`, `restart-fail`,
  `restart-slow S`, `keep-key` (the host ignores the new file), `power-unknown`,
  `fail-localhost-unless`.
- **The seam:** `STREHL_KEY_RENEWAL_TEST` (commit `0dfc18bdc`) gives the transport, a "dropped"
  transport for chosen operations, the Pi's scratch paths and restart timeout, and a list of command lines in
  place of the real `Strehl.exe` list. Unset, the script is the lane's. Set, its first line says
  `TEST SEAM ACTIVE`.

`python standin/harness.py SCRIPT LABEL [SCENARIO ...]`. The "before" script is
`git show 0dfc18bdc:experiments/quality-fixes-2026-12-18/qf-key/renew-pairing-key.py`. Each scenario
prints the exit, which key each side's file holds and which key the host accepts ("old", "new",
"other"), file owners and modes, and a leak check of the full output for both keys, the first 16
digits of each, and the stand-in's address and host name.

Two more checks, run on their own:

- `classify-test.py SCRIPT`: `classify` against 15 command lines taken from the code.
- `realhost-test.py SCRIPT EXE`: the script's own HTTP reads against the real host. The host is
  `strehl-capture-headless` built from this worktree, in `--demo` on 127.0.0.1:18788 with a scratch
  settings file.

## Commands run

| Command | Exit | Result |
| --- | --- | --- |
| `cargo test --locked -p strehl-capture --lib remote::` | 0 | "Compiling strehl-capture"; 3 passed, among them `actual_http_requires_pairing_and_same_origin` |
| `cargo build --locked -p strehl-capture --bin strehl-capture-headless` | 0 | "Compiling strehl-capture" |
| `realhost-test.py` (fixed script, real demo host) | 0 | Right key 200 with an integer `camera_revision` and no busy reason; wrong key 401; `verify` true; "plugs not configured"; no key in the host's log |
| `python -m pyflakes` on the script and on its Pi part joined as sent | 0, 0 | No warnings; the Pi part compiles |
| `classify-test.py` before / after | 0, 0 | 3 of 15 wrong before, 0 after |
| `harness.py` before: `check renew` | 0 | Both pass |
| `harness.py` before: 13 failure scenarios | 1 | All ran; the harness's own clean-up then failed on a read-only backup (fixed in the harness) |
| `harness.py` before: `power-unknown`; `refusals` again | 0, 0 | The second run because a first `recovering` run hit a harness race (host not yet listening) |
| `harness.py` after: every scenario but `unreachable` | 0 | Table below |
| `harness.py` before and after: `lock-during second-idle` | 0, 0 | `busy-after` raised to 3: the harness's own readiness probe counts as one request |
| `harness.py` after: `unreachable` | 0 | exit 4 after 12 tries over 6 minutes, with a clear line (table above) |

## 2. Consistency: every failure point, before and after

"Both old" and "both new" mean the PC's file, the Pi's file and the running host agree. MEASURED on
the stand-in.

| Failure planted | Before (lane's script) | After |
| --- | --- | --- |
| Pi refuses at its first look (plug, hold, schedule, RAM RAW, key twice, deploy lock) | exit 2, both old | exit 2, both old |
| Host busy at the second look, after the write | exit 3, both old | exit 3, both old |
| `systemctl restart` exits 1 after stopping the host | **exit 3, "nothing changed", host service inactive** | exit 3, both old, host up |
| Host comes back on the old key | exit 3, both old | exit 3, both old |
| Restart hangs past its timeout (the job goes on) | exit 3 with `restored` not checked; host down at exit, up on old 14 s later | exit 3, restart again and `ready(old)` checked; host up at exit |
| SSH session drops during the Pi run | exit 0 late, both new (the Pi run printed its RESULT to no one) | same |
| PC settings cannot be replaced | **exit 4** ("run status"), both old, a temporary file with the new key left in the owner's folder | exit 3, both old, no temporary file |
| PC check fails after the PC write | exit 3, both old | exit 3, both old |
| Script killed during the Pi run | PC old, Pi new. `status` says "neither"; **`rollback --stamp` exit 4, "Look by hand"**: the new key is lost | same state; `rollback --stamp` exit 3, both old |
| `--provision` copy cannot be written | **exit 4** after a good renewal; a temporary file with the live new key left beside the copies | exit 0, an explicit "NOT all renewed" line, no temporary file |
| Pi unreadable for `status` after a drop | not run | exit 4, "the Pi cannot be read ... run status by hand"; PC old, Pi new, as after a kill: `status`, then `rollback --stamp` |

How each was fixed (`6645f6bea`):

- **Restart failure, and a write that fails after its rename.** `op_renew` set `written` and
  `restarted` only after their steps had returned. A `CalledProcessError` or `TimeoutExpired` from
  `systemctl restart` therefore skipped the second restart. A failure in `write_like` after `os.replace`
  (the folder `fsync`) left the new key in the file while the host still ran the old one, and the
  next restart of any kind would have locked the PC out. Both flags are now set before their steps.
  Putting back is harmless when the step did nothing.
- **A kill during the Pi run.** `op_restore` needed the new key, and only the killed process had it.
  It now puts back the backup of the given stamp when the Pi's settings differ from that backup in
  `pairing_key` alone, after the idle check on the Pi's own key. `cmd_rollback` sends no new key when
  the PC still holds the backup's key. The Pi scrubs its own current key from its messages.
- **A failed PC write.** `put_back` wrote the backup over a file that still held the old key. The
  same replace then failed again, and the exception gave exit 4. It now writes only when the key
  differs. `write_atomic` tries a refused replace for 5 s (a scanner holding the file) and removes
  its temporary file if the replace never succeeds.
- **`--provision`.** A failure there is reported and the exit stays 0. The rig is renewed by then, and
  an exit 4 invites a needless rollback.
- **Ctrl-C** ends with a RESULT line that names `status` and `rollback --stamp`. It printed a traceback
  before: no key in it, but no instructions either. Not run: Python on Windows gets no Ctrl-C from a
  harness. ARGUED.

## 1. Leaks

- **MEASURED:** across all 82 scenario runs (before and after) and 4 `status` runs, the output
  never held either key, the first 16 digits of either, the stand-in's address or the host alias. During a slow restart, no
  command line or environment of any WSL or Windows process held the old key. That was checked once,
  6 s into the run.
- **Fixed:** `pi()` cut the SSH error text to its last 300 characters and then scrubbed it. A key
  straddling the cut would have left up to 47 digits unscrubbed. It now scrubs first. The two
  temporary-file leftovers are in the table above.
- **Confirmed by reading:** the keys reach the Pi only on standard input. The command lines are
  `ssh ... strehl@<host> sudo python3 -` and `systemctl ...`, with no key. ssh with a command writes
  no shell history. sudo's own log line names `python3 -` only. The host never prints its key
  (`headless.rs:148-152`), and the real demo host's log had none (MEASURED). The PC's address goes into
  the scrub list from the PC settings (`load_settings`). The product requires a numeric address
  there (`capture-client.rs:135-139`), so an ssh error naming the resolved address is scrubbed too.
  ARGUED.
- **To check by hand (UNVERIFIED):** if the Pi's sudo had input logging on (`log_input` in sudoers),
  the whole Pi part would be recorded, with both keys. Raspberry Pi OS does not set it by default.
  Reading the sudoers files on the Pi is the one look this review could not take.
- **Backups:** the Pi's backup and new file are mode 0600 with the original's owner (MEASURED). The
  PC's backup and rewritten file carry the same ACL as the original (MEASURED with `icacls`). The
  product itself writes `capture.json` by temporary file and rename (`receiver.rs:122-131`), so the
  inherited ACL is what it always had. Backups hold the old key, which is dead after a pass.

## 3. Refusals

- **The owner's desktop.** The installed desktop starts as `Strehl.exe --capture`
  (`experiments/native-capture-2026-11-13/install-native.ps1:59`, `:91`). The receiver starts as
  `--capture-receiver --config ...` (`:51`), or with `--capture-settings <default>` when the desktop
  starts it (`capture-client.rs:1443-1447`). The hold helper is `<exe> --hold-watchdog <dir>`
  (`hold-desktop.rs:118-124`, `hold.rs:1653-1655`). Test desktops get an absolute path
  (`scripts/strehl-control.py:108-109`). `classify` matched the default path as text. With forward
  slashes, a `..` or a relative value, the owner's settings read as a test desktop: 3 wrong of 15
  before, MEASURED. In the stand-in that renewal passed while "the owner's desktop" was open. The value
  is now compared as a path (`realpath`, `normcase`); a relative one counts as the owner's. 0 wrong
  of 15. A development build (`strehl-ui.exe`) is now listed as well. A desktop run under any other
  executable name is still not seen.
- **Host phases.** The busy check took the deploy's three phases. `Phase::active()` (`model.rs:441-452`)
  also names connecting, moving, disconnecting and recovering. A recovery may run with no command
  pending and may switch the camera's plug. Before: renewed (exit 0) with `phase: recovering`.
  After: refused.
- **Holds, captures, schedules, RAWs, a deploy:** refused before and after (table above). A capture or
  survey started from the desktop is refused by the desktop check. The phase a survey shows on the
  host was not traced. UNVERIFIED.
- **Who else holds or writes the key.** The receiver never reads it, confirmed:
  - its start (`main.rs:298-337`) reads its own `receiver.json`;
  - `receiver_sweep_records` (`capture-client.rs:82-99`) computes folder paths only;
  - the sweep releases hold records by their own programs (`receiver-service.rs:61-92`);
  - `strehl-capture` has no other reader of `pairing_key` or sender of `Bearer`.

  The PC hold helper carries no key (its arguments are the records folder). The holds agent runs
  inside the desktop with the desktop's key (`capture-client.rs:1653`). Only the desktop's "Save
  connection" writes `capture.json` (`capture-client.rs:1553-1555`, the only call for that file). The
  away relay never reads the key (`crates/strehl-capture/README.md:212-215`).

## 4. The files

- **PC.** One string replaced, checked as JSON with every other field equal, then a rename over the
  file. A reader at the wrong moment sees the old file or the new one, never a part. The product's
  readers open files with delete sharing (Rust's default on Windows), so they do not block the rename.
  ARGUED. A scanner can block it, hence the retry.
- **Pi.** The new file keeps the original's owner and mode, and the backup is 0600 with the same
  owner (MEASURED, above). A key that appears twice in `headless.json` (for example `transfer.key`
  equal to it) is refused before any change, exit 2, MEASURED. A file that does not hold the PC's key
  is refused: the PC's first look already gets 401, exit 2, MEASURED.
- **The deploy lock.** The lock the renewal takes is on the settings file it then replaces. A deploy
  starting during the restart locks the new file and runs. MEASURED: "free" at every poll from 2 s to
  18 s before; "locked" until the run ended after. The new file is now locked before it is renamed into
  place.

## 5. The record's claims, sections 1 to 4

- The line references checked hold: `headless.rs:33`, `:56-58`, `:141-146`; `remote.rs:65-76`,
  `:120-123`, `:229-307`; `capture-client.rs:34-41`, `:63-65`, `:118-126`, `:1553-1559`;
  `provision-pi.py:46-47`; `pi-install.py:43`, `:145-167`, `:347-366`, `:459-463`, `:482-492`; `capture-workspace.rs:338`,
  `:4088-4094`, `:4275-4288`; `hold-desktop.rs:107-110`; `README.md:133-136`, `:168`, `:212-215`.
- **"VERIFIED by the existing test, read, not run"** was mislabelled. The test is now run and passes
  (above).
- **What an unauthenticated caller on the LAN can do: corrected.** Against the host, only the three
  page files, 404s and the public session header: confirmed. The rig is wider than the host, though.
  The plugs are driven by plain HTTP RPC with no credentials (`power.rs:248-262`). Anyone on the LAN
  can switch the camera and lamp plugs without any key, and the renewal does not change that. The key
  also crosses the LAN in clear with each request (as the record says), so the renewal ends the
  transcript exposure, not LAN exposure.
- **What else must be renewed: confirmed.** The phone must pair again. The provisioning copies need
  `--provision` (otherwise a re-flashed Pi returns to the old key). Scratch copies of `capture.json`
  are found with `copies`. The receiver's key (`receiver.json` `key`, the Pi's `transfer.key`) is a
  different key and this script leaves it. If the transcript also showed it, it needs its own renewal.
- **"The script refuses while a plug reads on": corrected.** A plug with no fresh reading has no `on`
  field (`power.rs:228-233`, "Waiting for outlet status"), and the host has none in its first seconds
  after a restart. The final check said "plugs off: pass" on no reading (MEASURED, before). It now waits
  up to 30 s and says UNKNOWN with an ALERT. The first look still lets an unread plug through. That is
  sound, because a restart cannot switch one on.

## 6. The camera-off rule

- **Restart.** The unit stops with SIGINT and `TimeoutStopSec=240` (`provision-pi.py:137-141`). The
  clean stop powers the camera off or leaves it as it is (`worker.rs:837-856`); it never powers
  anything on. On start (`headless.rs:90-147`):
  - holds are swept and released;
  - managed power is restored as a record, after only reading the camera plug (`worker.rs:797-836`);
  - the schedule marks a running job interrupted and a due armed job missed (`schedule.rs:153-155`).

  Nothing on that path switches a plug on. Confirmed by reading.
- **The script** sends only `GET /api/state`, on both sides. It refuses while a plug reads on. If the
  restart fails, the service is restarted again (after the fix). Meanwhile the hold watchdog timer still
  cuts a managed record. A plug that someone else switches on during the run (the phone) is reported
  as FAIL or UNKNOWN with an ALERT, and the root cuts it. The script cannot cut it, because it has no
  plug command.

## Before the renewal runs (the root)

1. On the Pi, read-only: `sudo grep -rs log_input /etc/sudoers /etc/sudoers.d`. If input logging is on,
   do not run the script as it is.
2. The owner's desktop closed, no hold on, the rig idle. Run `check` first. Then `renew` with
   `--provision` pointing at the main checkout's private provisioning folder. Keep the printed stamp:
   after a kill, `status` says "neither" and `rollback --stamp <stamp>` puts the Pi back.
3. Decide about the receiver key. This script does not touch it.

## What is not done, and the risks

- The Pi part ran under Debian in WSL with a stand-in `systemctl` and host, not on Raspberry Pi OS
  with systemd, sudo over ssh and the real host. Real `systemctl restart` timing and exit codes, real
  ssh drop signals, and the real host's start time are UNVERIFIED. The real host's HTTP answers were
  checked on Windows in demo mode only.
- The `--allow-open-desktop` path was not exercised. With it, a desktop that is open keeps the old key,
  and its "Save connection" can write the old key back.
- A reviewer should attack: the `op_restore` rule (settings equal to the backup but for the key); the
  `classify` path comparison when `LOCALAPPDATA` is a junction; and the 30 s plug wait against a real
  host's outlet polling.
