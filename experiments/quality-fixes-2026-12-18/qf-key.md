# Lane qf-key: a plan to renew the camera host's pairing key

Status: phase 1 (the plan) done. Nothing was run against the rig. Phase 2 waits for the root's word.

Worktree `C:\strehl-scratch\impl\wt\qf-key`, branch `impl/qf-key`, base main `f145d884d`. The script is
`experiments/quality-fixes-2026-12-18/qf-key/renew-pairing-key.py`, written and not run.

Every answer below is read from the source in this worktree and from records in the repository. No file
of the owner's was opened. No key, address or credential is in this record or in the script.

## 1. Where the key is created

- **The Pi's key is not created by any code in the repository.** The host takes it from its settings
  file (`crates/strehl-capture/src/bin/headless.rs:33`, passed in at `:141-146`). That file was written
  once, at provisioning, from a private copy (`tools/sony-control/provision-pi.py:46`). The private copy
  was made by hand on 2026-11-11 (file time only). The tests make such a key with Python's
  `secrets.token_hex(24)` (`tools/sony-control/verify-pi-ui.py:19-21`). DERIVED.
- **A random key is made only when none is given** (`crates/strehl-capture/src/remote.rs:65-72`, the OS
  random source through `getrandom`). That path serves the Windows laptop app, which makes a new key for
  each web remote session (`crates/strehl-capture/README.md:133-136`). The Pi always passes its own.
- **The host checks the form:** exactly 48 hex digits, or it will not start (`remote.rs:73-76`).
- **On the PC** the owner pasted the key, or a pairing link `…/#key=…`, into the desktop's Connection
  settings and pressed Save connection (`crates/strehl-ui/src/capture-client.rs:118-126`, `:1553-1559`).

## 2. Where it is stored

| Side | File | Field | Read when |
| --- | --- | --- | --- |
| PC | `%LOCALAPPDATA%\Strehl\capture.json` (`capture-client.rs:63-65`) | `pairing_key` | Once, when the desktop starts (`crates/strehl-ui/src/capture-workspace.rs:338`) |
| Pi | `/etc/strehl-capture/headless.json`, owner `strehl`, mode 0600 (`provision-pi.py:46-47`; `tools/sony-control/pi-install.py:43`) | `pairing_key` | Once, when the service starts (`headless.rs:56-58`) |
| PC, provisioning copy | `outputs/pi-capture-2026-11-11/private/` in the main checkout (git-ignored; named in `experiments/sony-edup-2026-11-12/remote.py:7-10`) | `headless.json` field `pairing_key`; `open-pi.url` (102 bytes, by its name and size the pairing link; not opened, UNVERIFIED) | Only when an image is provisioned again |

**Other programs.**
- **The receiver has its own key and does not share this one.** Field `key` in
  `%LOCALAPPDATA%\StrehlCaptureReceiver\receiver.json` (`crates/strehl-capture/src/receiver.rs:33-40`,
  checked at `:166-171`). The Pi holds a copy of it as `transfer.key` (`transfer.rs:25-34`, `:91`,
  `:169`). The receiver process reads only its own settings. It reads the capture settings' path to
  find hold records, never the pairing key (`crates/strehl-ui/src/main.rs:298-337`).
- **The holds agent has no key of its own.** It runs inside the desktop and posts its answers with the
  desktop's pairing key (`crates/strehl-capture/src/hold-desktop.rs:137-142`, `:280-311`;
  `capture-client.rs:1653`). The hold "token" is the first line a hold program prints. It is not a
  network key (`crates/strehl-capture/src/hold.rs:43-46`).

**Secret fields, by name only.**
- `capture.json` has four fields and refuses others (`capture-client.rs:34-41`): `pairing_key` is the
  secret. `controller` is a private address, not a credential. `lan` and `receiver_config` are not
  secret.
- `receiver.json`: `key`.
- `headless.json`: `pairing_key` and `transfer.key`. `bind`, `transfer.receiver`, `transfer.lan` and the
  plugs' `ip` fields are private addresses.
- The holds files and hold programs may carry an appliance's own credentials
  (`experiments/frontier-impl-2026-12-10/rig-handover.md:8`). This plan does not touch them.

## 3. How each program checks it

- **Camera host** (`remote.rs:237-307`). A caller outside the configured LAN gets 403 for everything
  (`:242-248`). Inside the LAN, every path under `/api/` needs `Authorization: Bearer <key>`, compared
  in constant time (`:229-236`, `:249-277`). Cross-site requests get 403 (`:260-272`). The requests
  behind the key: `/api/state`, `/api/preview`, `/api/command`, `/api/camera-properties`
  (`:120-123`).
- **What an unauthenticated LAN caller can do today:** load the pairing page's three files (`/`,
  `/app.js`, `/style.css`), get 404 elsewhere, and read the `x-strehl-remote-session` header, a public
  random identity. Nothing else. VERIFIED by the existing test `remote.rs:473-516`, read, not run.
- **What the key gives:** everything the desktop can do: the live view, every command (connect, which
  powers the camera plug; the lamp; Start; the holds, which switch the heating) and the camera
  properties. The LAN link is plain HTTP, so the key crosses the LAN in clear with each request
  (`crates/strehl-capture/README.md:168`).
- **Receiver** (`receiver.rs:242-285`): the same pattern with its own key. Folder changes and group
  verdicts are refused unless they come from this PC (`:304-306`, `:334-336`).
- **Desktop** sends the key with each state read, preview and command (`capture-client.rs:1534-1540`,
  `:1637-1642`, `:1677-1681`). The holds agent sends it with each answer (`hold-desktop.rs:299-301`).

## 4. The product's own way to renew, and what must restart

- **There is none on the Pi.** No request changes the key. The host reads it once at start and keeps it
  in memory (`headless.rs:56-58`, `remote.rs:85-91`). Renewal means a new value in `headless.json` and
  a restart of `strehl-capture.service`.
- **On the desktop** the product has a way: Connection settings, field "Pairing key" (or paste a link),
  then Save connection (`capture-workspace.rs:4275-4288`). It takes effect in the running desktop at once
  and writes `capture.json` (`capture-client.rs:1553-1559`). The QR code for the phone is drawn from the
  same in-memory settings (`capture-workspace.rs:4088-4094`).

| Program | Restart needed? |
| --- | --- |
| Host service on the Pi | Yes (the key is read only at start) |
| Receiver on the PC | **No.** It never reads the pairing key. The renewal does not touch it. |
| Owner's desktop | Yes, or a paste into Connection settings. It read the key at its start. |

**Plainly: the renewal needs no receiver restart.** It does need the owner's desktop closed (or restarted
after), and it restarts the Pi's host, which forgets the A/B marks and plan settings held in memory
(`rig-handover.md:290-292`). An install already does both: the desktop is closed, and the Pi deploy
restarts the host when a binary changes (`pi-install.py:347-366`). **Recommendation: run the renewal
with the next install, right after the Pi deploy and before the owner opens the desktop again.** It can
also run on its own at any time the owner's desktop is closed and the rig is idle.

## 5. The procedure: `qf-key/renew-pairing-key.py`

Run on the PC with Python. Subcommands: `check` (reads only), `renew`, `status`, `rollback --stamp`,
`copies --under DIR`. SSH options as `tools/sony-control/deploy-pi.py` takes them. For the method of
reaching the Pi, see `experiments/sony-edup-2026-11-12/remote.py:7-21`; do not copy its values.

**Steps of `renew`:**
1. **Refuses, changing nothing**, when:
   - the owner's desktop is open (a `Strehl.exe` that is not the receiver, a helper or a test desktop on
     its own settings). The receiver may run.
   - a desktop hold watchdog helper runs, or the desktop's `holds\` records folder holds a record;
   - the PC's current key does not open the host (the sides already differ);
   - the host's own state shows a capture, a pause, a survey, the camera connected, a scheduled stack,
     pending RAWs, any hold held, releasing, failing, unknown or being applied, or a camera or lamp plug
     on. This is the same reading the deploy uses (`pi-install.py:145-167`, `:482-492`), read from the
     PC and again on the Pi, with the Pi's RAM folder and transfer queue;
   - a deploy holds the Pi's settings lock (`pi-install.py:459-463`).
2. Makes the new key on the PC with `secrets.token_hex(24)`: the OS random source, 48 hex digits.
3. Backs up `capture.json` beside itself as `capture.json.key-renewal-<STAMP>.bak`.
4. On the Pi, in one run sent over SSH on standard input to `sudo python3 -` (no key on any command
   line): checks that the Pi's key equals the PC's; backs up `headless.json` as
   `headless.json.key-renewal-<STAMP>.bak` (owner `strehl`, 0600); replaces the one occurrence of the
   key; checks idle once more; restarts the service; checks that the new key opens it and the old key gets
   401. On any failure it writes the old file back and restarts on it. It ignores a dropped SSH session
   and finishes either way.
5. Writes `capture.json` with the new key: one string replaced, every other byte unchanged, then an
   atomic rename.
6. From the PC: the new key opens the host, the old one gets 401, and both plugs read off. It prints
   pass or fail only.
7. On a failure after step 4 it puts the Pi back, then the PC, and checks the old key again.
8. With `--provision DIR` it also renews the provisioning copies (`headless.json`, `open-pi.url`), each
   with a backup beside it. Otherwise a re-flashed Pi would come back on the old key.

**What it never does.** It never prints a key or the Pi's address: every line passes through a filter
that blanks both. It never switches a plug, the lamp or the heating. The only thing it restarts is
the host service. A restart turns nothing on. The host's clean stop can only power the camera off
(`headless.rs:171-177`), and the script refuses while a plug reads on.

**Exit codes:** 0 pass; 2 refused, nothing changed; 3 failed and put back; 4 failed and not put back
(run `status`).

## 6. What could go wrong, and how it is noticed

- **The two sides left with different keys.** The Pi's own file decides. After an unclear Pi run (a
  timeout, a lost result), the script asks `status`, which says only "old", "new" or "neither". It then
  puts the PC on the same key (exit 0 or 3), or stops with exit 4. The desktop also shows "Pair using the
  link shown in Strehl Capture" (`remote.rs:276`). The root recovers with `status`, then `rollback
  --stamp` or a hand copy of the backups.
- **The owner's desktop open during the change.** It keeps the old key in memory and gets 401. Its
  holds agent releases its holds after 30 s without the host (`hold-desktop.rs:107-110`, `:127`); none
  are held, as the script refused otherwise. Worse, Save connection would write the old key back
  (`capture-client.rs:1555`). So the script refuses by default. With `--allow-open-desktop` the owner
  must restart the desktop before touching Connection settings.
- **A phone page or another client.** The browser keeps its saved pairing. It is refused, keeps the
  last progress, and offers Retry and a field for the new link
  (`crates/strehl-capture/README.md:138-154`).
  The away relay never holds the key (`README.md:212-215`). Rig scripts read `capture.json` when they
  run (`rig-handover.md:21-23`), so they follow. Copies of `capture.json` that rig sessions made in
  scratch folders (`rig-handover.md:108-110`, `:211-212`, `:257-260`) hold the old key. After the
  renewal that key is dead. `copies --under C:\strehl-scratch` lists their names so that the root can
  delete them.
- **A deploy started during the renewal.** The renewal replaces the settings file, so the deploy's lock
  may not hold across the change. The root starts no deploy while the script runs.
- **A Start in the gap.** The host is checked just before the restart, as the deploy does. A short gap
  remains, as it does for the deploy. With the desktop closed only the phone could press Start.
- **The script itself has not run** (UNVERIFIED). Phase 2 begins with `check`, which changes nothing.
- **The old key also lives outside the repository:** in last night's agent transcript and in the
  scratch copies. The renewal makes all of them useless.

## 7. What the owner would notice

The phone page asks to be paired again: open the new link from the desktop's "Phone control · QR code".
The Pi forgets its A/B marks and the subject outline, as it does after any update.

## Commands run in phase 1

| Command | Exit | Result |
| --- | --- | --- |
| Python `ast.parse` and `compile` of the script, and of its Pi part joined as sent | 0 | Both compile |
| `python -m pyflakes` on the script, and on its Pi part in a scratch file (deleted) | 0, 0 | No warnings |
| `ls -la` of the provisioning private folder | 0 | Names, sizes and times only |

## Side note for the root (not acted on)

Some files already on main name the house network: `tools/sony-control/provision-pi.py:57` and `:66`,
`experiments/sony-edup-2026-11-12/remote.py:14-18`, and
`experiments/frontier-impl-2026-12-10/rig-night/pi.py:24`. None holds a key. The repository is public.

## What a reviewer should attack

- `classify` in the script: does any owner desktop start with arguments that read as a helper?
- The Pi run's failure paths: a restart that hangs; the second idle check refusing after the write.
- `follow_pi`: does every path leave the two sides on the same key, or exit 4 with a clear line?
- Whether the scrub filter misses a path (an exception text carrying the settings' contents).
