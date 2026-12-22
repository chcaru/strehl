# Rig hand-over: how to run a session on the owner's rig safely

Written on 2026-12-15 by the rig lane after nights 1 to 6 and days 2 and 3. It is meant to be enough on
its own.
The session records (`rig-night.md`, `rig-session2.md`, `rig-day2.md`, `rig-night3.md`, `rig-day3.md`,
`rig-night4.md`, `rig-night5.md`, `rig-night6.md` in this folder) hold the detail and the evidence.

Never print a key, the pairing link, the thermostat's pairing data, the hold's commands or the rig's
network
addresses. Never commit them. Read them only through the scripts named below.

## 1. What the rig is

- **Camera:** a Sony A7CR on a macro stand, a 100 mm macro lens with a 2x converter. Focus is moved by
  the lens's
  focus motor, in units from 1509 (one end) to 63 487 (the near end). The subject is a pinned insect on
  the stage.
  Do not ask for it to be moved unless the root's message says so.
- **Capture host:** a Raspberry Pi runs `strehl-capture-headless` (systemd unit `strehl-capture`) and
  the camera
  bridge `strehl-sony-ptp`. It answers an HTTP API. The address and the pairing key are in the owner's
  `%LOCALAPPDATA%\Strehl\capture.json` (fields `controller` and `pairing_key`). Scripts read them from
  there.
- **Receiver:** the installed desktop, run as `Strehl.exe --capture-receiver`, from
  `%LOCALAPPDATA%\Programs\Strehl`. It listens on port 8789 and writes every RAW to `D:\StrehlCaptures`,
  the
  owner's library drive. The host sends to it; a test desktop cannot change that target.
- **Plugs:** two Shelly smart plugs, one for the camera and one for the lamp. The host switches them
  (managed
  power). Scripts can also read and switch them directly (`day2.py plug`, below). The owner approved
  direct cuts.
- **Thermostat:** a Honeywell T6 reached over HomeKit by the owner's script `t6_local.py` in
  `C:\Users\chris\Documents\Codex\2026-11-25\ar\work\`, run with that folder's `homekit-venv` python.
  HomeKit gives
  the mode (Off, Heat, Cool), the set-point (10 to 32 C), the indoor temperature and the equipment state
  (1 means
  the furnace is running). There is no timed hold on the thermostat.
- **The heating hold:** the owner's hold named `Heating`. The Pi's `/etc/strehl-capture/holds.json`
  defines it
  (`settle_s` 900, `max_minutes` 90, `on_fail` stop, run by a desktop). The PC's
  `%LOCALAPPDATA%\Strehl\holds.json`
  names the hold program `%LOCALAPPDATA%\Strehl\hold-programs\heating-hold.py`, which the desktop runs
  with the
  word hold (Heat 15 C), release (the setting found at the hold, never a fixed value) or check. Never
  print either file's commands.
- **The product path:** a stack started with Start, through the host, with the owner's error correction,
  the
  holds and managed power. The desktop runs the hold program and the checker (error correction's
  verdicts).
- **The owner's desktop window:** never open, close or drive it. A session uses its own headless test
  desktop.

### Scripts

All under `experiments/frontier-impl-2026-12-10/rig-night/` on branch `impl/rig-day2` (worktree
`C:\strehl-scratch\impl\wt\rig-day2`). They import the frontier helpers in
`experiments/frontier-2026-12-10/rig/` (`rigx.py`, `fr.py`, `night.py`) and the owner's read-only
`bench.py` in the
main checkout (`outputs/shelly-power-2026-11-18/`). Every script needs `STREHL_RIG_SCR` (the session's
scratch) and,
for captures, `STREHL_RIG_KEEP` (the session's capture folder).

| Script | What it does |
| --- | --- |
| `session.py found` | Saves the host's state as found to `<scratch>\found.json` |
| `session.py beat [note]` | Feeds the dead-man's heartbeat (`<scratch>\heartbeat.txt`) |
| `day2.py read` | One line each: host settings, thermostat, camera plug, lamp plug |
| `day2.py plug camera\|light [on\|off\|read]` | The plug directly, checked by its device id |
| `day2.py settings` (or `day2.settings()`) | Sends the owner's settings back (needs the camera connected) |
| `deadman2.py watch STALE_S HH:MM` | The timed restore: fires on a stale heartbeat or at the deadline |
| `thermolog.py` | Reads the thermostat every 30 s into `<scratch>\thermostat.jsonl` until `STOP-THERMO` |
| `d3log.py` | Logs host phase, holds, alerts, plugs and hold-program lines to `<scratch>\d3log.txt` until `STOP-D3LOG` |
| `launch.py NAME --scratch-local DIR [--source CAPTURE]` | Starts a headless test desktop on scratch everything: Capture settings, library, output, and `LOCALAPPDATA=DIR` for its cache, restoration store and warp maps (seeded with a copy of the owner's store). Refuses (exit 2) without `--scratch-local` or when any location is not scratch (`scratchguard.py`); session file `<scratch>\desk\NAME.json` |
| `desk.py snap PATH...`, `desk.py op OP JSON`, `desk.py cmd JSON`, `desk.py helper ARGS` | Drive that desktop (set `DESK_SESSION` to its session file) |
| `detach.py LOG script.py ARGS` | Starts a script detached; output to `<scratch>\LOG.log` and `.err`; prints its pid |
| `wait.py proc PID S`, `wait.py host S`, `wait.py search S` | Blocks in the foreground up to S seconds (keep S under 170) |
| `n6probe.py MIN` | Night 6's settle probe: furnace forced MIN minutes, stand, blocks at 7 to 15 min, two arms |
| `n5arms.py ARM...` | Night 5's arms (A1 B1 C1 D1 C2 B2 A2 D3 A3 B3) as survey runs, with a groups manifest |
| `n5smear.py TAG` | One 16-plane 1 s block for the smear report |
| `n5d1.py` | A product Start of D1 (5 s base, 1.6 s rung on every plane) |
| `n4start.py LIMIT [kill PID]` | A host Start; prints Start to first shot and the hold events |
| `n6look.py NAME=journal.jsonl ...` | First look at checker replay journals (smear share, scores, four-shot shift) |
| `s2.py adopt FOLDER TAG WHAT` | Registers a product stack in `captures.json` and moves it to `STREHL_RIG_KEEP` |
| `pi.py look` | The Pi's unit, timer, heartbeat and installed binary hashes |
| `delblocks.ps1 -Ids @('stack-...')` | Deletes block folders under `caps\night4`, one `Remove-Item -LiteralPath` each |

Write scripts with the Write tool, not shell heredocs: apostrophes break them here.

## 2. The safety order (a checklist)

The camera is never left on: not idle, not faulted, not between parts of a session. Every exit and every
failure path ends with camera plug off, lamp plug off, the heater at the setting found, no hold held, no
alert.

1. **Scratch and capture folders.** For session `nightN`: `mkdir C:\strehl-scratch\impl\rig-nightN\s`,
   and
   `C:\strehl-scratch\impl\rig\caps\nightN`. Then, in Git Bash:
   `export STREHL_RIG_SCR=C:/strehl-scratch/impl/rig-nightN/s
   STREHL_RIG_KEEP=C:/strehl-scratch/impl/rig/caps/nightN`.
2. **State as found, reads only:**
   - `python session.py found` saves the host's settings and holds to `found.json`, including the
     subject outline.
   - `python day2.py read` gives the host settings, the thermostat, and both plugs.
   - `python pi.py look` gives the host's unit, PID and binary hashes.
   - List the PC's Strehl, python, cargo and Wow processes (`Get-CimInstance Win32_Process`). Note the
     receiver's
     pid. Check `C:\strehl-scratch\impl\locks` for `quiet.flag` and `gpu.lock`.
   - Note C: free space. Stop capturing below the floor the root names (110 or 100 GB).
3. **Back up and hash the owner's files** to `<scratch>\..\backup-owner\` with `cp -p`, and record their
   SHA-256
   (section 5).
4. **Arm the dead-man before anything is powered:**
   `python session.py beat arm` then `python detach.py deadman deadman2.py watch 360 HH:MM`, with the
   deadline
   about an hour after the planned end. Read `<scratch>\deadman2.log` for `armed: pid N stale after
   360.0 s`.
   - Use `detach.py`, never a PowerShell `Start-Process` piped to `tee`: the pipe hangs the shell.
   - It fires when the heartbeat is older than 360 s, or at the deadline (a deadline already past today
     means
     tomorrow). Feed the heartbeat (`session.py beat`) in every waiting loop. Every driver script beats
     through `nl.beat`.
   - **Its end state, in order:**
     1. waits for the host to be idle;
     2. sets the thermostat to Heat;
     3. puts the owner's settings back, powering the camera only if they differ;
     4. turns the lamp and the camera off through the host, then cuts both plugs directly;
     5. releases any standing hold;
     6. reads everything back into `deadman2.log`.
   - It does not change the holds files.
   - **By hand:** `python deadman2.py now` runs the same end state. Check `deadman2.py`'s usage line
     first.
   - **At the end**, after your own read-back, stop it by its pid (`taskkill /PID N /F`). Stop only the
     pid you
     started.
5. **Loggers:** `python detach.py thermolog thermolog.py` and `python detach.py d3log d3log.py`.
6. **Read-backs** at every step and at the end:
   - **Camera and lamp plugs:** `python day2.py plug camera` and `python day2.py plug light`; expect
     `"output": false, "watts": 0.0`.
   - **To cut a plug:** `python day2.py plug camera off`. In Python, `day2.plug('camera', 'off')`.
     Passing `False`
     instead of `'off'` only reads it: that mistake left the plugs on for 15 s on night 3.
   - **Thermostat**, from the thermostat itself: `python -c "import nl; r=nl.tread('note'); print(r)"`.
     It reads
     mode 1 = Heat, `target_c`, `state` (1 = furnace running) and `indoor_c`. Never trust a command's
     reply alone.
   - **Holds and alerts:** `python -c "import nl; print(nl.rigx.state()['holds'])"`. Read `active`
     (name, state,
     standing) and `alerts`. A record reading `released` is not a hold.
   - **The camera's settings:** read `rigx.state()['exposure']` (`iso`, `shutter`, `f_number`) and
     `shots_per_plane` at the first connect, and put them back at the end with `rigx.set_exposure(iso,
     shutter)`
     and `rigx.set_shots(4)`.
7. **End of session:**
   1. Release the stand. Close the test desktop with `desk.py helper shutdown`.
   2. Put the camera's exposure back as found. Run `day2.settings()` (camera connected).
   3. `rigx.cmd('disconnect')`, then cut and read both plugs.
   4. Read the thermostat (the setting found) and the holds (nothing held, no alert).
   5. Touch `STOP-THERMO` and `STOP-D3LOG`, then stop the dead-man by pid.
   6. Compare the owner's files (section 5). Delete the scratch copies of the owner's settings.

## 3. The heating hold

- **How the owner uses it:** a Start applies it (Heat 15). The host waits the settle (900 s) before the
  first
  exposure. The stack's end releases it (back to the setting found at the
  hold). The cap is 90 minutes from hold-on; at the cap the
  host
  releases it even mid-capture, and the stack is marked from that shot with the reason `cap`.
- **What a hold does not touch:** a hold lowers the Heat target only, and relies on the thermostat's fan
  being set to Auto.
- **A standing hold** (a stand) is taken without a capture:
  `DESK_SESSION=<scratch>\desk\S.json python desk.py cmd '{"op":"hold_stand","names":["Heating"]}'`. The
  host shows
  `settle_until_unix_ms` counting down and the cap (`until_unix_ms`).
- **Survey-kind runs take no holds**, so a stand stays through them. That is how one stand covers many
  runs (nights
  4 to 6).
- **A Start takes a stand over** (`adopt`: it stops being standing and belongs to the run). The stack's
  end
  releases it. So a second Start pays the full settle again.
- **Release a stand:** `desk.py helper hold release-standing`. Then read the thermostat for the setting
  found at the hold.
- **Forcing the furnace** (probes only, at most 6 minutes, never above 23 C): run
  `%LOCALAPPDATA%\Strehl\hold-programs\t6-heat-target.py 23` with the T6 folder's `homekit-venv` python
  and `-I -B`.
  Watch `state` go to 1. It prints one line of mode, target, state and indoor only.
  - Stop the furnace by standing the hold (Heat 15). Giving back the setting found does not stop it
    when the house reads below that setting.
  - Read the stop time from the thermostat (`state` 0) at a few seconds' interval, as `n6probe.py` does.
- **Settle facts (unreviewed):** frames smear while the furnace runs and for about 8 to 9 minutes after
  it stops.
  They read still from about 10 to 11 minutes (nights 4 and 6). The settle stays 900 s until the review
  decides.

## 4. How to shoot

Common settings (the beetle, nights 3 to 6): f/8 (`aperture` 800), ISO 100, four shots a group, lamp on,
`settle_ms` 500, approach 128. Shutter codes come from `fr.code_for(seconds)`: 1 s is 655370, 3.2 s is
2097162,
0.4 s 262154, 1.6 s 1048586 and 5 s 3276810.

- **Connect:** `rigx.cmd('connect')`, then wait for `connected` and not `busy` (about 8 s). Connecting
  powers the
  camera through its plug. The camera warms with a drift rule (`camera_warmth.wait_s`); a plan-kind
  Start waits
  for it, but a survey run does not. Let the camera warm 6 to 20 minutes before measured blocks.
- **A fixed-focus block of N groups:** `fr.repeat(tag, 62739, 800, 100, N, [1.0], shots=4, lamp=True,
  what=...)`.
  Then `fr.move(tag)` and `nl.complete_rows(tag)`. `n4series.py`, `n6probe.py` and `n5smear.py` wrap
  this.
- **An arm like night 5's** (survey kind, every frame kept): `python n5arms.py A1 B1`. A is 32 planes
  62 599..62 878 at step 9, 1 s. B is 15 planes 62 599..62 879 at step 20, 3.2 s. C and D add rungs as
  extra
  groups at their planes. Each group gets a row in `<scratch>\groups-manifest.tsv`.
- **A product Start, headless:**
  1. Copy the owner's `capture.json`, `holds.json` and `capture-lens-memory.json` into
     `<scratch>\settings\`.
  2. Make `<scratch>\..\local` and run `python launch.py S --scratch-local <scratch>\..\local`. The test desktop
     runs the owner's hold program, by the absolute path in `holds.json` (the program finds its own files from its
     own path, so the scratch `LOCALAPPDATA` does not touch it), and the checker.
  3. Set the plan with `rigx.cmd('settings', step=..., settle_ms=500, approach=128,
     capture_timeout_s=120)`,
     `rigx.cmd('highlight', highlight=None or {...})`, then `rigx.cmd('focus', target=T)` and
     `rigx.cmd('mark', start=True or False)` for each end.
  4. Start with `rigx.cmd('start', keep_power_on=True)`, as the phone page does, or
     `desk.py op start_capture '{"subject":"..."}'`, which uses the owner's managed power. See `n5d1.py`
     and
     `n4item4.py`.
- **Where captures land:** in `D:\StrehlCaptures\stack-<id>`. Move each of your runs to
  `C:\strehl-scratch\impl\rig\caps\<session>\` at once: `fr.move(tag)` for scripted runs, `s2.py adopt`
  for a
  product stack. Never touch any other folder in `D:\StrehlCaptures`.
  - A smoke plane is deleted by its exact id after checking that its manifest's start time is this
    session's.
- **The smear checker on short blocks:** replay the capture through the installed checker with
  `python <impl\wt\frame-blur>\experiments\frontier-impl-2026-12-10\frame-blur\scripts\r5_replay.py
  "%LOCALAPPDATA%\Programs\Strehl\strehl-cli.exe" <out dir> on TAG=<capture folder> ...`.
  - It sets `STREHL_FOLLOW_SMEAR=on` and a scratch cache, and checks that the capture's listing is
    unchanged.
  - The line is in `<out dir>\TAG\stdout.txt` (`moved :`). The per-group journal is `<out
    dir>\TAG\journal.jsonl`:
    `offsets`, `witness_pair_shift_px`, `smear.members[].score`, `verdict`.
  - Candidate 10 and later report from 8 planes.

## 5. What must be byte-equal before and after

On the PC:
- `%LOCALAPPDATA%\Strehl\capture.json`
- `%LOCALAPPDATA%\Strehl\holds.json`
- `%LOCALAPPDATA%\Strehl\capture-lens-memory.json`
- `%LOCALAPPDATA%\strehl\warpmaps\optical-cutoffs.json` (the restoration store)
- `%LOCALAPPDATA%\strehl\warpmaps\optical-restore-choices.json`

For an install, also `projects.json`, `studio.json`, `workspace.json`, the presets files and
`%LOCALAPPDATA%\StrehlCaptureReceiver\receiver.json`.

On the Pi: `/etc/strehl-capture/holds.json`. Copy it once with
`pi.run('import
shutil\nshutil.copy2("/etc/strehl-capture/holds.json","/root/holds.json.owner-before-<session>")',
root=True)`, and compare at the end with `filecmp.cmp(..., shallow=False)`.

How: `cp -p` the PC files to `backup-owner\` and hash them (`sha256sum`). At the end compare with
`Get-FileHash` in PowerShell. Record the hash prefixes and times in the record. Delete the backups
afterwards: they
hold the pairing key.

## 6. Traps met, with the cure

- The camera keeps its last capture's exposure. Read it at the first connect, and put it back at the
  end.
- Managed power lights the lamp and powers the camera for every product capture, and turns them off at
  the end.
  Disconnect alone turns neither off: cut and read both plugs.
- A Stop pressed during a settle released the stand (night 5). Stand again, and pay a new settle.
- A Start adopts a stand, and its end releases it. Use survey runs under one stand for many arms.
- During Pause the settle keeps counting (wall clock).
- On a capture's own hold the host's message stays at "settling 900 s" and does not count down.
- The lamp was first lit about 7 minutes after the furnace stop on night 6. The lamp's warm-up and the
  furnace's
  aftermath overlapped. Light the lamp before the furnace runs.
- The furnace runs whenever the house reads below the thermostat's setting. A release can
  start the furnace. Read `state`
  after
  every release.
- A deadline already past today fired the dead-man at once (night 3). `deadman2.py` now takes it as
  tomorrow.
- A heartbeat gap of over 6 minutes fired the dead-man (night 3, 00:24). Beat in every wait.
- A half-written heartbeat file read as stale. The write is now atomic, and the read retries.
- A PowerShell `Start-Process` whose output was piped to `tee` hung the call. Use `detach.py`.
- A bash call longer than about 175 s moves to the background. Keep each wait under 170 s, and call it
  again.
- Ending the turn while waiting on a Monitor got the run cut off twice. Wait in the foreground.
- Night 4's stale `released` stand blocked `deploy-pi.py` in candidate 7. Candidate 8 and later fixed
  it.
- `deploy-pi.py` refuses while the camera is connected. Disconnect first.
- A host restart (deploy) loses the marks, step, subject outline, ladder and error correction. Send them
  again with
  `day2.settings()`.
- `day2.settings()` read the subject outline from a manifest that was later deleted. It now falls back
  to the
  session's `found.json`, so run `session.py found` first.
- The live-view stillness recorder registered no frames on the beetle (night 4). Do not rely on it.
- The absolute blur measure against night 3's still stack moves 0.90 to 0.95 with focus offset alone.
  Score blocks
  against a reference of the same night.
- The desktop strips `STREHL_*` from its renders. Smear and other switches are tested by replay or by
  the CLI,
  never by the desktop's environment.
- The product skips a manual retake of a plane whose newest try passed. A late-retake seam cannot be
  forced that
  way.
- `queue_retakes` and other `desk.py cmd` calls need fresh revisions; `desk.py` reads them from a
  snapshot.
- PowerShell 5 refuses `.ps1` files by policy. Use pwsh with `-ExecutionPolicy Bypass`, or python.
- JSON in a PowerShell argument loses its quotes. Call `desk.py` from Git Bash.
- The receiver's `Stop receiver.ps1` and `Start receiver automatically.ps1` are the only way to restart
  it for an
  install.
- The host's state includes the controller address in some fields. Never commit raw state dumps. Grep
  the results
  for the address prefix before every commit.
- **A test desktop's renders and checker wrote into the owner's cache and restoration store** (nights 3, 5 and 7;
  **closed 2026-12-16**). `launch.py` gave the test desktop scratch Capture settings, catalog and output folder,
  but the desktop finds its cache, restoration store, warp maps and source previews from its own `LOCALAPPDATA`
  (`strehl_cli::default_cache_root`; it removes inherited `STREHL_*` and sets `STREHL_CACHE_DIR` itself, so
  `STREHL_CACHE_DIR` cannot redirect it). On night 7 that changed the owner's `optical-cutoffs.json` (put back from
  the session backup; 13 added files moved to scratch).
  - **Now:** `launch.py NAME --scratch-local DIR` starts the desktop with `LOCALAPPDATA=DIR`, its cache seeded
    with a copy of the owner's store and choices. `scratchguard.py` refuses (exit 2, nothing started) when
    `--scratch-local` is missing, or any location (scratch folder, settings, desk, output, `DIR`, the cache) does
    not exist, is not under `C:\strehl-scratch`, or overlaps the owner's `Strehl` / `strehl` folder, the
    receiver's folder, `D:\StrehlCaptures` or a folder the owner's library lists. `n7render.py` (CLI renders, which
    honour `STREHL_CACHE_DIR`) checks its cache and output the same way and refuses an arm word that sets
    `STREHL_CACHE_DIR` or `LOCALAPPDATA`.
  - **Proof (2026-12-16, 06:19 to 06:20, MEASURED):** a listing with SHA-256 of the owner's `Strehl` folder
    (cache and store included), the receiver's folder and the source capture (1 438 files), then a test desktop
    from the installed candidate 16 through the fixed launcher. Scratch everything; its Capture settings pointed
    at no host, and no holds file. It imported and stacked night 5's 8-plane `stack-1797248726810-52011` ("Stack
    saved"; 18 files written in the scratch cache). It was closed and the listing taken again: **equal**, by path,
    size, modification time and hash. Left out, the owner's `LOCALAPPDATA` given, or a missing folder given,
    `launch.py` printed "REFUSED: …" and exited 2. `n7render.py` with `STREHL_CACHE_DIR` as an arm word was
    refused too. Scripts: `ownerlist.py` (the listing), `scratchguard.py`, `launch.py`.
  - CLI renders with a scratch `STREHL_CACHE_DIR` wrote nothing to the owner's folder on night 7 (checked).
- **Left in the owner's `warpmaps` by nights 3 and 5** (not moved or deleted; the root asks the owner), 43 files:

  | File | Bytes | Written |
  | --- | --- | --- |
  | `warpmaps\follow\stack-1797077710177-12054-21b9f285f1ed6aef.lock` | 0 | 2026-12-12 04:15 |
  | `warpmaps\verified\stack-1797077710177-12054-dc66cdfb7eec2cda.tsv` | 14508 | 2026-12-12 04:24 |
  | `warpmaps\edges\stack-1797077710177-12054-df37000b24c7b3ad.jsonl` | 50439 | 2026-12-12 04:24 |
  | `warpmaps\groups\stack-1797077710177-12054-df37000b24c7b3ad.jsonl` | 32966 | 2026-12-12 04:24 |
  | `warpmaps\follow\stack-1797077710177-12054-21b9f285f1ed6aef.jsonl` | 21638 | 2026-12-12 04:24 |
  | `warpmaps\follow\stack-1797077710177-12054-21b9f285f1ed6aef.log` | 2841 | 2026-12-12 04:24 |
  | `warpmaps\stack-1797077710177-12054-b8842f1008c3585a.warpmap.txt` | 4817 | 2026-12-12 04:24 |
  | `warpmaps\stack-1797077710177-12054-efb4b1b5e7764768.warpmap.txt` | 4929 | 2026-12-12 04:24 |
  | `warpmaps\groups\stack-1797077710177-12054-df37000b24c7b3ad.fields.jsonl` | 586 | 2026-12-12 04:24 |
  | `warpmaps\follow\stack-1797078314399-12054-d17acdf4d002bcd4.lock` | 0 | 2026-12-12 04:25 |
  | `warpmaps\verified\stack-1797078314399-12054-ad2bbde0c08cfc69.tsv` | 14508 | 2026-12-12 04:35 |
  | `warpmaps\edges\stack-1797078314399-12054-e808965ecf4c5d34.jsonl` | 50439 | 2026-12-12 04:35 |
  | `warpmaps\groups\stack-1797078314399-12054-e808965ecf4c5d34.jsonl` | 33165 | 2026-12-12 04:35 |
  | `warpmaps\follow\stack-1797078314399-12054-d17acdf4d002bcd4.jsonl` | 21646 | 2026-12-12 04:35 |
  | `warpmaps\follow\stack-1797078314399-12054-d17acdf4d002bcd4.log` | 2687 | 2026-12-12 04:35 |
  | `warpmaps\follow\stack-1797078967033-12054-d5954ebc7ad22a75.lock` | 0 | 2026-12-12 04:36 |
  | `warpmaps\verified\stack-1797078967033-12054-8b43ddd3205ad310.tsv` | 14976 | 2026-12-12 04:42 |
  | `warpmaps\edges\stack-1797078967033-12054-f0bc1f46e2c3fa29.jsonl` | 52785 | 2026-12-12 04:42 |
  | `warpmaps\groups\stack-1797078967033-12054-f0bc1f46e2c3fa29.jsonl` | 34409 | 2026-12-12 04:42 |
  | `warpmaps\follow\stack-1797078967033-12054-d5954ebc7ad22a75.jsonl` | 22406 | 2026-12-12 04:42 |
  | `warpmaps\follow\stack-1797078967033-12054-d5954ebc7ad22a75.log` | 2760 | 2026-12-12 04:42 |
  | `warpmaps\follow\stack-1797079348439-12054-40d43bf481ed6da2.lock` | 0 | 2026-12-12 04:42 |
  | `warpmaps\verified\stack-1797079348439-12054-77258ac31258659a.tsv` | 14976 | 2026-12-12 04:53 |
  | `warpmaps\edges\stack-1797079348439-12054-6b483cb3a4f8d875.jsonl` | 52785 | 2026-12-12 04:53 |
  | `warpmaps\groups\stack-1797079348439-12054-6b483cb3a4f8d875.jsonl` | 33605 | 2026-12-12 04:53 |
  | `warpmaps\follow\stack-1797079348439-12054-40d43bf481ed6da2.jsonl` | 22407 | 2026-12-12 04:53 |
  | `warpmaps\follow\stack-1797079348439-12054-40d43bf481ed6da2.log` | 3367 | 2026-12-12 04:53 |
  | `warpmaps\follow\stack-1797247677323-52011-ac0ab6a57ab407f6.lock` | 0 | 2026-12-14 03:27 |
  | `warpmaps\edges\stack-1797247677323-52011-dcc39c454d43606b.jsonl` | 6647 | 2026-12-14 03:32 |
  | `warpmaps\verified\stack-1797247677323-52011-c5d3831c1c784ac7.tsv` | 7020 | 2026-12-14 03:32 |
  | `warpmaps\groups\stack-1797247677323-52011-dcc39c454d43606b.jsonl` | 16273 | 2026-12-14 03:32 |
  | `warpmaps\follow\stack-1797247677323-52011-ac0ab6a57ab407f6.jsonl` | 10545 | 2026-12-14 03:32 |
  | `warpmaps\follow\stack-1797247677323-52011-ac0ab6a57ab407f6.log` | 1974 | 2026-12-14 03:32 |
  | `warpmaps\stack-1797247677323-52011-44b6baf9eadf01f9.warpmap.txt` | 1596 | 2026-12-14 03:32 |
  | `warpmaps\stack-1797247677323-52011-cde305780620807c.warpmap.txt` | 1708 | 2026-12-14 03:32 |
  | `warpmaps\groups\stack-1797247677323-52011-dcc39c454d43606b.windows.jsonl` | 47636 | 2026-12-14 03:32 |
  | `warpmaps\highlight-plans\stack-1797247677323-52011-dcc39c454d43606b.jsonl` | 3568 | 2026-12-14 03:32 |
  | `warpmaps\follow\stack-1797248726810-52011-2d31809076060a13.lock` | 0 | 2026-12-14 03:45 |
  | `warpmaps\verified\stack-1797248726810-52011-48649644f1375e3e.tsv` | 3744 | 2026-12-14 04:01 |
  | `warpmaps\edges\stack-1797248726810-52011-63183abd5b943c77.jsonl` | 8211 | 2026-12-14 04:01 |
  | `warpmaps\groups\stack-1797248726810-52011-63183abd5b943c77.jsonl` | 9378 | 2026-12-14 04:01 |
  | `warpmaps\follow\stack-1797248726810-52011-2d31809076060a13.jsonl` | 6188 | 2026-12-14 04:01 |
  | `warpmaps\follow\stack-1797248726810-52011-2d31809076060a13.log` | 1509 | 2026-12-14 04:01 |

## 7. The record and the hand-back

**Record:** `experiments/frontier-impl-2026-12-10/rig-<session>.md` on `impl/rig-day2`. Commit it with
`git commit -F <msg file> -- <paths>`, with the trailers the root gives. Never push. Its sections:

1. Header: brief, owner's words quoted, worktree, scratch and capture folders.
2. Part 0: as found, with the hash table, the dead-man pid and deadline, and the loggers.
3. Install, if any: payload checks, backups, versions, smoke plane and its deletion.
4. Each part: a table per block or arm (time, time after the furnace stop, folder, RAWs and GB,
   thermostat before
   and after, the smear line). Labels MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED.
5. Restore and read-back with times.

Keep the small results (`thermostat.jsonl`, `d3log.txt`, replay journals, the groups manifest, crops
with
`git add -f`) under `rig-night/results/<session>/`. Check them for addresses first.

**Hand-back to the root** (SendMessage to main as well if asked), restore evidence first:

1. Camera plug off, lamp plug off, the setting found read from the thermostat, no hold, no alert, with
   times.
2. What was shot: folders, plane counts, sizes, times after the furnace stop.
3. A first look, marked unreviewed.
4. Anything that went wrong.
5. The record's commit id.
