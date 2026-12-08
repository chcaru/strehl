# Pi deploy lane: the warm-up host on the studio Pi (2026-12-08)

The fixes lane's item 1 ([fixes.md](fixes.md#1-warm-up-rule), `f90c9ee24`) changed host code in
`crates/strehl-capture`: a lower-bound camera age offers the warm-up instead of imposing it, stored
program rules are checked on load, and there is a new `warm_up_wait` command. This lane installed
that host on the studio Pi (10.0.0.178) at 02:06 local. The camera and lamp stayed off; nothing was
captured; the desktop install, the receiver and the owner's window were not touched. Scripts and
records are in [pi-deploy/](pi-deploy/).

## Build

- **Source (VERIFIED):** a clean `git archive` of origin/main `a4d868cf2` (`Cargo.toml`,
  `Cargo.lock`, `rust-toolchain.toml`, `crates`, `tools`, `third-party` and
  `experiments/native-gpu-gather`, which the workspace needs to resolve) in scratch, not the main
  checkout. `git fetch` showed origin/main still at `a4d868cf2`.
- **Windows tests (VERIFIED):** from that export, with a scratch `CARGO_TARGET_DIR`,
  `cargo test --locked -p strehl-capture --no-default-features` exited 0; **Compiling
  strehl-capture** was in the log; the library's 124 tests passed (the four binaries have none).
- **Cross-build (VERIFIED):** in WSL as root (Rust 1.98.0, the `aarch64-unknown-linux-gnu` target
  and `/usr/bin/aarch64-linux-gnu-gcc`, already installed), the route of
  `experiments/capture-implementation-2026-11-20/build-pi.sh`:

  ```
  cargo build --locked -p strehl-capture --no-default-features --release \
    --bin strehl-capture-headless --bin strehl-sony-ptp --target aarch64-unknown-linux-gnu
  ```

  with `CARGO_TARGET_AARCH64_UNKNOWN_LINUX_GNU_LINKER=aarch64-linux-gnu-gcc` and a private
  `CARGO_TARGET_DIR`; exit 0, **Compiling strehl-capture**, `readelf`: ELF64, AArch64. The Sony
  SDK bridge (`tools/sony-control/build-pi.sh`) is not part of this install: the Pi's bridge is the
  Rust `strehl-sony-ptp`, and the SDK is not needed for it.

| Binary | sha256 installed | Before (backup) |
| --- | --- | --- |
| `strehl-capture-headless` | `42416bab01ac7fe245915faafb4a6da12e47bec828259e7e46ee774587fc1540` | `17c1b9ce9ada85c6a307a1b33058485f5ca11377f8f593617c539c4a09d3e723` |
| `strehl-sony-ptp` | `adfa3d529ab92e69a7107149e9000762fc4f38de1bc8a1b91c5c0d4da2d8e898` | the same |

**The bridge is unchanged (VERIFIED).** `git log 2369444b6..a4d868cf2 -- tools/sony-control
crates/strehl-sony*` is empty, and the rebuilt `strehl-sony-ptp` hashes the same as the one the
night of 2026-12-07 installed (byte-identical, so the bridge carries none of `strehl-capture`'s
changes). Host commits since that deploy: `c36b6ecf2` (installed then), `26a092250` and `f90c9ee24`.

## Install

`python pi-deploy/deploy.py install <arm64 folder>` (the night lane's script, copied unchanged in
logic; it refuses unless the controller is idle with nothing pending or scheduled, backs up the two
binaries, swaps them atomically, restarts `strehl-capture`, waits for readiness and rolls back on
failure). Exit 0. Receipts: [install-1796724370.json](pi-deploy/install-1796724370.json) and the
state as found, [install-input-1796724370.json](pi-deploy/install-input-1796724370.json).

- **Backup:** `/root/strehl-before-night-capture-1796724370` (holds the previous controller
  `17c1b9ce...` and the bridge).
- **Rollback:** from `experiments/software-round-2026-12-07/pi-deploy/`,
  `python deploy.py rollback /root/strehl-before-night-capture-1796724370` (call it from
  PowerShell, or prefix `MSYS_NO_PATHCONV=1` in Git Bash, which otherwise rewrites `/root/...`).
- The receipt's `mount` field is the mount point, not the size (the script reads the wrong
  column); the size is below.

## Verification (VERIFIED, read on the Pi and from `/api/state`, 02:06)

- `systemctl is-active strehl-capture`: `active`, started 10:06:12 UTC, `NRestarts=0`; journal:
  "Strehl Capture listening on port 8787 (local network only)". The staging folder was removed.
- Installed sha256s as in the table; the backup's as in its column.
- RAW tmpfs `/run/strehl-raw`: `size=2097152k` (2 GiB), `noswap`; statvfs 2,147,483,648 bytes.
- `/api/state` carries `program` (warm-up `rate`, 0.2 px/min, the rig's law of 2026-12-07,
  `max_wait_min` 20, sentinels off, `warm_up_wait_s` 0; kept across the restart from the store,
  which the new host now checks on load) and the `camera_warmth` key, which is `null` with the
  camera plug off, as before the install. The capabilities gained **`warm_up_wait`**; nothing else
  changed in the capability list or the state's keys.
- **Not exercised on the rig (UNVERIFIED here):** the offered wait itself needs a camera switched
  on with a lower-bound age; the fixes lane tested it on the host's simulator
  ([fixes.md](fixes.md#1-warm-up-rule)). With the managed plug switched on by the host the age is
  exact (counted from the plug), so the owner's normal path still imposes the wait; a plug already
  on when the host restarts gives a lower bound, and then the wait is offered.

## The controller's state, found and after

The restart clears what the host keeps only in memory (as on 2026-12-07). Found (02:05,
[found.json](pi-deploy/found.json)) against after the install:

| | Found | After the restart | Now |
| --- | --- | --- | --- |
| Phase, camera plug, lamp | disconnected, off, off | the same | the same |
| Plan step / settle / approach / timeout | 8 / 500 ms / 128 / 120 s | **1** / 500 / 128 / 120 | 1 (needs the camera) |
| Marks | unset (22275 and 23055 stored) | unset (0 and 0) | unset |
| Subject outline, highlight groups | set (auto, raw survey); 4 shots every 2nd plane | **none** | none (needs the camera) |
| Subject box | 0.1, 0.1, 0.8 x 0.8 | the same | the same |
| Shots per plane | 1 | 1 | 1 |
| Error correction | on, 2 retakes | **off**, 2 | **on, 2** (restored) |
| Managed power | on | **off** | off (needs the camera) |
| Program (warm-up, sentinels) | defaults | the same (stored) | the same |

Error correction was put back with `python pi-deploy/restore.py ec` (the host accepts it with the
camera off). The host refuses the plan, subject, box, highlight and managed-power commands without a
connected camera, and this lane was not to switch the camera on.

## Left for the owner

- **Before the next stack**, with the camera on and connected: `python
  experiments/software-round-2026-12-07/pi-deploy/restore.py rig` puts back step 8, the subject
  outline, the box, the highlight groups and **managed power** (then prints a check). Or set them in
  Capture: managed power is in Rig settings; the desktop may resend the subject's last outline itself
  once the camera is ready. Without managed power on, a stack does not switch the camera and lamp
  for itself.
- The desktop half of item 1 (the **Camera warm?** chip) needs an installed desktop from
  `f90c9ee24` or later; an older desktop still works against this host and simply shows no offer.
- Not removed: the 35 `strehl-*` backup folders under `/root` on the Pi (kept at the root's
  request).

## Cleanup

This lane's scratch export, Windows and WSL build outputs and the staged binaries were deleted after
the install; only this record and `pi-deploy/` remain. At the root's request, `/tmp/strehl-pi-build`
in WSL (332 MB, a Pi build cache from 2026-12-05 the root's earlier lane left) was deleted too
(VERIFIED: gone).

## The rig restore: asked for, not run (02:25)

The root asked this lane to restore the rig state at once (camera plug on, connect,
`restore.py rig`, check, then camera and lamp off). The harness's permission check refused the
command that would have switched the camera plug on, so **nothing on the rig was touched**. A read
of `/api/state` afterwards (VERIFIED) gave the state of the table above: disconnected, camera plug
and lamp off, error correction on, and step, subject outline, highlight groups and managed power
still to restore.

The script is ready: `python experiments/software-round-2026-12-07/pi-deploy/rig.py` (from
PowerShell). It asserts the host is idle, disconnected, with camera and lamp off. It switches the
camera plug on through the host (`power camera on`, which wakes and connects the camera), runs
`restore.py rig`, then switches the camera off through the host (standby, then the plug) and the
lamp off if it is on. Last it prints the check against `found.json`. A watcher logs every phase
and message to `pi-deploy/rig-series.jsonl` and stops the run if a capturing or scanning phase
appears. What connecting does on this host (from the code, ARGUED, not observed):
- No exposure: `wake_camera` and `connect_camera` configure the camera and read its status.
- The lens moves: `restore_lens` moves focus back to the position kept in `lens-position.json` when
  the camera was last switched off.
- Live preview: while the camera is connected and idle, the host's worker fetches live-view frames
  on every 120 ms idle tick. These are electronic, with no shutter actuation, but they are live
  view, which the root's instruction excluded. A connect cannot avoid them.

Running it needs the owner's (or a permission rule's) leave to switch the camera plug.
