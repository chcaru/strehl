# Lane linux: the merged host compiled and tested for the Pi

Brief: the root's message of 2026-12-10 (no file in `briefs/`). Worktree `C:\strehl-scratch\impl\wt\linux`,
branch `impl/linux`, started at 63fe3ed41 (head of `impl/integration`). Scripts and small results are kept
beside this file in `linux/`. Every cargo run: `--locked`, never `-q`, `CARGO_BUILD_JOBS=8`,
`CARGO_INCREMENTAL=0`, debug info `line-tables-only` for dev and test; exit codes written before any filter.

## How a real deploy builds the host

VERIFIED by reading `experiments/software-round-2026-12-07/pi-deploy.md` (the last install) and
`experiments/capture-implementation-2026-11-20/build-pi.sh`: the host is **cross-compiled on this PC**, in
WSL (Debian, as root, Rust 1.98.0 with the `aarch64-unknown-linux-gnu` target and `aarch64-linux-gnu-gcc`,
all already installed), with

```
cargo build --locked -p strehl-capture --no-default-features --release \
  --bin strehl-capture-headless --bin strehl-sony-ptp --target aarch64-unknown-linux-gnu
```

and `deploy.py` copies the two binaries to the Pi. The Pi has no Rust toolchain (VERIFIED: no `cargo` or
`rustc` on it). So nothing was built on the Pi, and nothing was installed in WSL or on the Pi.

## 1. The cross-build: it compiles

`linux/cross-build.sh` (the deploy's command, target folder `target/wsl-cross` in this worktree), on
63fe3ed41. MEASURED: **exit 0, "Compiling strehl-capture", no error and no warning** (1 min 24 s).

So the Linux-only code compiles as written: `hold-sys.rs` (`/proc/uptime`, `pre_exec` with the variadic
`prctl` and `getppid`), `hold.rs` (`OpenOptionsExt::mode`, `PermissionsExt::from_mode`,
`CommandExt::process_group`, `File::try_lock`/`unlock`), and the older gated code in `ptp.rs`,
`transfer.rs`, `receiver.rs`. **No compile fix was needed; no product code was changed.**

clippy with `-D warnings`, `--no-default-features --all-targets --no-deps`, for both Linux targets
(`linux/clippy-linux.sh`): aarch64 exit 0, x86_64 exit 0, "Checking strehl-capture" in each (run again after
the commit below: exit 0 both).

## 2. What the Linux code must do, read against the reviews

Read against `c8a.md` and `reviews/c8a.md` (ARGUED from the code unless marked):

- **Release after a crash (R1).** `spawn_contained` sets `PR_SET_PDEATHSIG = SIGKILL` between fork and exec and
  refuses to run the program if the parent already died (`getppid` check). The signal follows the *thread*
  that forked. `run_program` waits for the program on the thread that started it, so that thread outlives the
  program in every path (exit, timeout kill, error kill). VERIFIED on Linux by the new test below.
- **Lock exclusion.** Rust's `File::try_lock` on Linux is `flock`: per open file description, so a second
  descriptor opened in the same process conflicts with the owner's (the in-process sweep sees a live owner),
  and every file is opened close-on-exec, so a started program does not keep a lease. VERIFIED by the hold
  tests passing on the Pi (below). One Linux property the tests met (section 4): between `fork` and `exec` a
  child briefly shares every descriptor of the process, so a lease dropped at that moment stays locked until
  the child execs. In the product that can only make a sweep see an owner as alive for one more pass; it
  cannot make a live owner look gone.
- **The watchdog outside the host's process group.** On Linux the host's default is the systemd timer
  (`WatchdogMode::platform_default`), so no helper is started there. The helper path (`process_group(0)`) is
  for a Linux desktop only. Under systemd the timer's service is its own unit, outside `strehl-capture`'s
  control group. Not run on the Pi (see "Not proven").

## 3. The new test (commit d26a0993a)

`hold::sys::tests::a_contained_program_dies_with_the_thread_that_started_it` (`#[cfg(target_os = "linux")]`):
starts `sleep 30` through `spawn_contained` on a thread that then ends; asserts the program ends by SIGKILL
within 10 s. Nothing tested the Linux half of R1 before.

- MEASURED on Linux (WSL): passes.
- **Control, MEASURED:** with the death signal cleared (`prctl(PR_SET_PDEATHSIG, 0)`, a temporary edit,
  restored before the commit) it fails after 10 s ("the program outlived the thread that started it").
- MEASURED on the Pi: passes (in the 171 below).

## 4. Tests on Linux

### On the Pi (the real target): all pass

`linux/cross-test-build.sh` built the library's test binary and the `hold-fixture` example for aarch64
(tree = d26a0993a; test binary sha256 `9cb794aa...2834`, fixture `0d8fd5cb...fd46e`). `linux/pi_tests.py`
ran it on the Pi. MEASURED:

| Run | Exit | Result |
| --- | --- | --- |
| parallel (4 threads, `nice -n 19`) | 0 | **171 passed, 0 failed, 0 ignored** (50.2 s) |
| `--test-threads=1` | 0 | **171 passed, 0 failed, 0 ignored** (191.6 s) |

171 = Windows' 172, less the two Windows-only tests (`backend.rs`, `receiver.rs`), plus the new Linux test.

Isolation (VERIFIED by reading the tests' set-up, then by measurement):

- Every test writes under `tempfile` folders (`TMPDIR`), binds `127.0.0.1:0` only (never 8787 or 22, the
  installed host's ports), and reaches plugs only through a loopback fixture at made-up `10.42.17.x`
  addresses with made-up plug ids. No test names `/var/lib/strehl-capture`, `/etc/strehl-capture` or
  `/run/strehl-raw` (searched).
- The run used a new folder, **`/home/strehl/lane-linux-1796972543`**, with a clean environment: `HOME`,
  `TMPDIR` and the five `XDG_*` folders inside it, `PATH=/usr/bin:/bin`.
- Before and after: the listing (name, size, mtime) of `/var/lib/strehl-capture`, `/etc/strehl-capture` and
  `/run/strehl-raw` was the same (39,422 entries, same SHA-256 of the listing).
- No process from the folder was left (`pgrep -af`, none). The folder was deleted and confirmed gone.

### In WSL (x86_64): the code passes; two test assumptions do not hold there

`linux/native-test.sh`, target folder on WSL's own ext4 (`/tmp/strehl-lane-linux/target`) so that `flock`
and `exec` behave as on a Linux disk. MEASURED at d26a0993a: parallel exit 101, 168 passed, 3 failed;
`--test-threads=1` exit 0, 171 passed. Earlier parallel runs (the whole suite, or the hold tests alone) failed 1 to 6 tests, a different set each time,
all from two causes. (The very first run, with the target folder on `/mnt/c`, also failed two session tests
that wait for a capture with a time limit, `a_run_the_pc_cannot_hold_...` and `an_outline_from_another_...`;
none failed once the target was on ext4: cause 2 below, slowed further by reading the binary over drvfs.) Neither is a code defect; neither test was changed (c8a's and the warm-up lane's tests;
the root's call):

1. **Hold tests that sweep right after dropping a lease** (`the_sweep_releases_...`,
   `a_start_up_alert_is_cleared_by_retry`, `a_watchdog_waits_for_...`, `the_start_up_sweep_...`,
   `a_start_during_a_test_...`). MEASURED with a temporary diagnostic (not committed) that lists who holds
   the lock when the sweep finds nothing: a child of the test process in state R with an empty command line
   (forked by another test's thread, not yet exec'd) held the dropped lease's `.lock` and `.json`
   descriptors. That is the fork-to-exec window of section 2. Serially, and on the Pi (4 threads), it was not
   hit.
2. **The warm-up tests** (`a_lower_bound_age_is_not_held`, `the_warm_up_waits_out_...`,
   `a_wait_asked_for_...`), which assume the run reaches the warm-up within about 0.5 s. Every journal hashes
   the running executable (`journal.rs`, `executable_sha256`). The Linux debug test binary is 63.7 MB (the
   Windows one is 17.5 MB; its debug information is in the PDB), hashed by an unoptimised `sha2`: about 2 s
   before the warm-up. **Control, MEASURED:** the same tests with `--config
   'profile.dev.package.sha2.opt-level=3'`: 7 of 7 passed serially (without it: 2 failed). On the Pi the
   aarch64 build passed them (DERIVED: hardware SHA-256). The shipped release binary is optimised.

## 5. Windows checks after the commit

`linux/win-checks.sh`, MEASURED: `cargo test -p strehl-capture` exit 0, 172 passed; `--no-default-features`
exit 0, 172 passed; clippy (both feature sets, `--all-targets --no-deps -D warnings`) exit 0 each; `cargo fmt
-p strehl-capture -- --check` exit 0. "Compiling" / "Checking strehl-capture" seen in each.

## 6. The systemd units

`linux/pi_units.py` takes the five units' text from `tools/sony-control/provision-pi.py` (read with `ast`,
written as its `write()` writes them), copies them into a temporary folder on the Pi
(`/home/strehl/lane-linux-units-1796972381`, then `...-1796972390` for the control run), runs
`systemd-analyze verify --man=no` there (systemd 257.13 on the Pi), deletes the folder and confirms it gone.
Nothing installed or enabled. MEASURED:

| Unit | verify exit |
| --- | --- |
| `run-strehl\x2draw.mount`, `strehl-radio.service`, `strehl-capture.service` | 0, 0, 0 |
| `strehl-hold-watchdog.service`, `strehl-hold-watchdog.timer`, and the two together | 0, 0, 0 |
| **Control:** the watchdog service with a missing program and a misspelt key | 1 ("Unknown key 'ProtectSystm'", "Command ... is not executable") |

Also read on the Pi (VERIFIED): the three older units are byte-identical to those installed; **the two
watchdog units are not installed**; `headless.json`'s `state_directory` is `/var/lib/strehl-capture`, so the
unit's hard-coded `/var/lib/strehl-capture/holds` matches; `headless.json` has no `holds` key, so the host
will read `/etc/strehl-capture/holds.json` (absent there today: no holds).

## 7. `impl/c8b`, as a check only

`git archive` of 74525335f (its committed head) on Windows, extracted and built in WSL's `/tmp`
(`linux/c8b-build.sh`); no change to that tree or branch. MEASURED: the deploy's cross-build exit 0
("Compiling strehl-capture"); clippy `-D warnings` for aarch64 and x86_64 Linux exit 0 each. **No Linux
error.** Its tests were not run on Linux.

## What tonight's deploy needs (questions for the root; answered, see "Deploy and watchdog")

- **The watchdog units are not part of any deploy.** `deploy.py` swaps the two binaries only, and
  `provision-pi.py` writes only into a mounted image (it asserts a loop device; it must not be run on the
  live Pi). On the Pi the host's default is the timer, so until `strehl-hold-watchdog.service` and `.timer`
  are copied to `/etc/systemd/system`, `daemon-reload`ed and the timer enabled, a hold whose host died is
  released only by the host's next start-up sweep. Someone has to do that step on purpose.
- **`ProtectHome=yes`** in both the host's unit and the watchdog's: a `hold`/`release`/`check` program kept
  under `/home` cannot be run by either; only `/var/lib/strehl-capture` is writable to them (the host also
  has `/run/strehl-raw`), and each unit has its own private `/tmp`. Worth a line beside the thermostat
  script's install.

## Second round (the root's four items, later on 2026-12-10)

### 1. `impl/c8b` merged, and run on Linux

`git merge --no-ff` of 74525335f: merge 36ffca507. One conflict, `hold-sys.rs`, both lanes adding a test at the
same place; both kept (git's split had dropped one closing brace; put back, fmt clean).

Run on Linux (WSL, serial), **c8b's `a_program_that_ended_is_gone_and_a_running_one_is_not` failed**:
its live control was this test's own process id, but on Unix `program_gone` asks about a *process group*
and the test process leads none, so the control read "gone" (MEASURED). The product only asks about ids
`spawn_contained` started as group leaders, so this was the test. Fixed in 928b134d4: on Unix the control is
a running program started by `spawn_contained`, alive while it runs and gone once killed. Windows unchanged.

The merged tree (928b134d4) on the Pi, aarch64 test binary in `/home/strehl/lane-linux-1796973561`
(`linux/pi_tests.py`, isolated as before), MEASURED: **parallel 177 passed, 0 failed; serial 177 passed, 0
failed.** So c8b's Linux code (`program_gone` with `kill(-pgid, 0)`, `process_group(0)` in `spawn_contained`)
has been run, not only compiled.

### 2. Deploy and watchdog

The deploy is now in the product: **`tools/sony-control/deploy-pi.py`** (local side, SSH) and
**`tools/sony-control/pi-install.py`** (runs on the Pi as root; or locally into another root). The unit text
has one source, **`tools/sony-control/systemd/strehl-hold-watchdog.service` and `.timer`**, which
`provision-pi.py` now reads (VERIFIED byte-identical to its former inline text; `.gitattributes` keeps them
LF). What an install does, in order:

1. Refuses unless idle: no RAW in the RAM folder or the transfer queue, the host not busy, capturing,
   paused or scanning, no stack armed, **the camera not connected** (disconnect it first), no pending frame.
2. Refuses unless the watchdog's unit sweeps this host's `<state_directory>/holds` (read from
   `headless.json`).
3. `systemd-analyze verify` on copies of the units, before anything is placed.
4. If nothing differs (binaries by SHA-256, unit text, the programs folder's owner and mode, the timer
   enabled and active): prints "nothing to change" and stops. **Idempotent.**
5. Keeps the previous binaries, the units that existed and a `manifest.json` (hashes, which units existed,
   the timer's state) in **`/root/strehl-before-deploy-<unix time>`**, mode 0700.
6. Installs or updates the units, `daemon-reload`, creates `/usr/local/lib/strehl-capture/holds`
   (root:root, 0755), and only if a binary changed: stops `strehl-capture`, checks idle again, swaps the
   binaries atomically, starts it and waits for its API to answer. Then `systemctl enable --now
   strehl-hold-watchdog.timer`, and waits up to 45 s for the watchdog's first heartbeat (exit 3 if none).
7. If any step fails: puts back the binaries and units, disables the timer if it was not running before,
   `daemon-reload`, restarts the host (MEASURED below).

`--dry-run` prints every action with "would" and changes nothing; on a Pi it runs as the SSH user, without
sudo, so it cannot change anything root owns. **`rollback --latest`** (or `rollback <backup folder>`) puts
the newest backup's binaries and units back and removes what that deploy added (the timer disabled, the new
units removed; the empty programs folder is left and said so). An older deploy's backup with only binaries
(`/root/strehl-before-night-capture-*`) puts back the binaries. The previous host binary is therefore kept
by every deploy and put back with one command.

**Tests of the script, MEASURED** (`linux/placement.sh` and `linux/placement-fail.sh`, logs `linux/placement.log` and
`linux/placement-fail.log`; WSL as root, a fake root holding `etc/strehl-capture/headless.json` and two dummy binaries; the real aarch64 release
binaries of this branch as the build):

| Run | Exit | Result |
| --- | --- | --- |
| dry run | 0 | nine "would" actions; the root's listing (names, sizes, modes, owners) unchanged |
| install | 0 | units 0644 root:root and identical to the source; timer link in `timers.target.wants`; `usr/local/lib/strehl-capture{,/holds}` 0755 root:root; binaries = the build's hashes; backup folder 0700 with both old binaries and the manifest |
| install again | 0 | "nothing to change"; listing unchanged |
| rollback `--latest`, dry | 0 | the six actions; listing unchanged |
| rollback `--latest` | 0 | old binaries back, both units and the timer link removed |
| control: a unit with a misspelt key | 2 | refused by `systemd-analyze verify` ("Unknown key 'ProtectSystm'"); listing unchanged |
| control: a RAW in the RAM folder | 2 | refused |
| control: `state_directory` elsewhere than the unit's | 2 | refused, naming the folder |
| control: the package folder made immutable (`chattr +i`) so the binary swap fails | 2 | units, `daemon-reload`, programs folder done, swap fails; then the timer disabled, both units removed, `daemon-reload`: the old binaries and no unit, as before |

In another root, `systemd-analyze verify --root` needs a whole system's units (it failed even for
`sysinit.target`), so there the copies name the root's binary path; on a live system the units are verified
as they are.

**Against the Pi, dry runs only** (MEASURED; logs `linux/pi-dry-*.log`):

- `install <build> --dry-run`: "verify units with systemd-analyze: passed" (on the Pi, systemd 257.13, as
  the SSH user), then the plan: keep the previous binaries and units in `/root/strehl-before-deploy-…`,
  install both units, `daemon-reload`, create the programs folder, stop `strehl-capture`, replace
  `strehl-capture-headless` (26ec5d13… → d10e8f34…, this branch's HEAD) and `strehl-sony-ptp` (adfa3d52… → 2a99da52…; the
  bridge from this tree differs from the installed one), start and wait, enable the timer. Exit 0.
- `rollback --latest --dry-run` (as root): refused, "no strehl-before-deploy-* folder in /root" (none
  exists yet). Exit 2, as it should.
- `rollback /root/strehl-before-night-capture-1796724370 --dry-run` (an older binaries-only backup): stop,
  put back `strehl-capture-headless`, `daemon-reload`, start and wait. Exit 0.

**Not run:** a real deploy (later tonight, in the rig session); whether `enable --now` fires the timer at
once on a system booted long ago (systemd elapses a boot-relative timer whose time has passed when it is
first started: ARGUED; WSL here has no systemd to try it). The deploy's 45 s heartbeat wait will say.

### The commands for the rig session

From the repository root on this PC, in PowerShell (in Git Bash, `rollback <folder>` needs
`MSYS_NO_PATHCONV=1`; `--latest` does not). First disconnect the camera (the deploy refuses while it is
connected). A restart clears what the host keeps only in memory (as on 2026-12-07: plan step, subject
outline, highlight groups, managed power); `experiments/software-round-2026-12-07/pi-deploy/restore.py rig`
put those back then.

```powershell
# build, as every deploy has (WSL, as root)
wsl -u root bash experiments/frontier-impl-2026-12-10/linux/cross-build.sh /mnt/c/<tree> /mnt/c/<log>
$B = '<tree>/target/wsl-cross/aarch64-unknown-linux-gnu/release'
$K = '--identity', 'C:/dev/blog/death-of-software/projects/strehl/outputs/pi-capture-2026-11-11/private/pi-admin-ed25519',
     '--known-hosts', 'C:/dev/blog/death-of-software/projects/strehl/outputs/pi-capture-2026-11-11/private/pi-known-hosts',
     '--host-key-alias', '10.0.0.187'
python tools/sony-control/deploy-pi.py 10.0.0.178 install $B --dry-run @K   # read the plan
python tools/sony-control/deploy-pi.py 10.0.0.178 install $B @K             # deploy; exit 0, or 3 if no heartbeat in 45 s
python tools/sony-control/deploy-pi.py 10.0.0.178 rollback --latest @K      # put the previous host back
```

After the deploy, `systemctl list-timers strehl-hold-watchdog.timer` and the file
`/var/lib/strehl-capture/holds/watchdog.heartbeat` show the timer running; the host's state has no
`holds.watchdog_warning` once a hold is configured.

### 3. The host says so when the watchdog is absent

**Evidence: a heartbeat the watchdog leaves**, not the timer's state. Each `--hold-watchdog <dir> --once`
pass writes `watchdog.heartbeat` (its boot-clock time, 0600) in the records folder. Chosen because it proves
what matters: a pass actually ran, as a user that can write this host's records folder, from a unit whose
hard-coded path is this host's; and the host reads a file instead of asking systemd over D-Bus from inside
its sandbox. A timer reported "active" would also be active with a wrong path or a failing service. The cost:
one small write every 20 s.

With the timer as its watchdog (`HoldsConfig.timer_checks`, true in the host's configuration), the host looks
for a heartbeat younger than 65 s (three missed passes and a margin) **at start-up, every 5 s (the clock
thread) and at the start of applying any hold but `ask`**. Without one, while a hold it would have to
release (a host `command` or an `outlet`) is ticked or applied, `holds.watchdog_warning` (the field of
c8b's standing notice, shown by the desktop's `capture-holds.rs` and the phone page's `app.js`) carries
`WATCHDOG_TIMER_ABSENT`: "The hold watchdog has not run recently on this machine (its timer,
strehl-hold-watchdog.timer, is missing or stopped): if this program stops unexpectedly while a hold is
applied, ...". It clears at the next look after a pass. A heartbeat from before a reboot (a boot-clock time
above now) counts as none.

c8b did not cover Linux: its notice comes only from a helper started in a job (Windows); on Linux the timer
mode starts no helper.

Tests (commits 95e9e139b, 502ee07a9), MEASURED on Windows, WSL and the Pi:
`the_host_says_when_its_timer_watchdog_has_not_run` (no pass: notice; one real `--once` pass: none; stale
and pre-reboot heartbeats: notice; a fresh one seen at the start of an apply: none; a start-up after a pass:
none; only an `ask` hold: none; a helper as watchdog: none) and the desktop's
`the_hosts_timer_watchdog_notice_is_shown` (strehl-ui: 5 holds tests passed; clippy and fmt clean).
**Controls, MEASURED:** with the heartbeat write removed from `--once` the host test fails; with the look at
the start of `apply` removed it fails at that step.

Truthful both ways, and its limits: a heartbeat proves the last pass ran, not that the next will; the notice
appears at most 65 s after the timer stops. After a reboot the host shows it until the timer's first pass
(20 s after boot), which is true: no pass has run yet.

### 4. Where hold programs may live

**`/usr/local/lib/strehl-capture/holds`** (`hold::HOLD_PROGRAMS_DIR`): generic, outside every folder the
units hide, read-only to both services under `ProtectSystem=strict`. The deploy and `provision-pi.py` create
it and its parent root:root, 0755 (a hold program can then not be rewritten by the service's user).

With the timer as its watchdog, the host refuses a holds file with a host `command` hold any of whose
`hold`/`release`/`check` arguments names a path (or `name=/path`) under `/home`, `/root`, `/run/user`,
`/tmp` or `/var/tmp`, read as written (`..` resolved) and, where it exists, with links resolved. The error
(shown as the holds file's error, no hold loaded): "Heating: `release` uses a file under /home, which the
hold watchdog cannot reach (its service does not see /home, /root, /run/user or this host's /tmp). Put hold
programs and the files they read in /usr/local/lib/strehl-capture/holds, and keep what they write in the
host's state folder." It names the hidden folder, never the argument (an argument may carry a secret).
The units' protections are unchanged. Documented in `docs/pi-capture.md` under "Optional holds during
capture" (and its example now uses that folder).

Test `a_command_hold_the_timer_cannot_reach_is_refused_with_the_folder_to_use` (four refused forms
including `--state=/tmp/...` and a `..` path; reachable ones accepted, including `/homework/x`; the host
loading such a file shows the sentence and no hold). Controls: the same programs with a helper as watchdog
are accepted; with the check skipped in the host's load, the test fails (MEASURED).

### Checks of this round (HEAD 502ee07a9), MEASURED

| Check | Exit | Result |
| --- | --- | --- |
| Windows `cargo test -p strehl-capture`, and `--no-default-features` | 0, 0 | 180 passed each |
| Windows clippy strehl-capture, both feature sets; fmt | 0, 0; 0 | clean |
| Windows strehl-ui holds tests; clippy `--all-targets -D warnings`; fmt | 0; 0; 0 | 5 passed; clean |
| Linux clippy strehl-capture `--no-default-features`, aarch64 and x86_64 | 0, 0 | clean |
| cross-build (the deploy's command) | 0 | `strehl-capture-headless` d10e8f34…, `strehl-sony-ptp` 2a99da52…; rebuilt at HEAD: the same hashes |
| Pi, aarch64 tests at HEAD (`/home/strehl/lane-linux-1796975550`), parallel and serial | 0, 0 | **179 passed, 0 failed** each (52.5 s, 197.5 s). The run before 502ee07a9 (`-1796974901`) had 178 passed, 1 failed: this round's own notice test, fixed there |
| WSL serial (x86_64, ext4 target) | 101 | 178 passed, 1 failed: `a_lower_bound_age_is_not_held`, the known hash-time cause (section 4); not seen on the Pi |

On Windows, one full `--no-default-features` run failed c8a's `the_boot_clock_moves_forward` once (30 ms read
as under 20: `GetTickCount64` steps by 10 to 16 ms); the rerun passed. Now 60 ms and at least 40
(502ee07a9).

## Not proven

- A real `deploy-pi.py install` and `rollback` on the Pi (only dry runs there; the placement test ran the
  real steps in another root, without systemd): tonight's rig session. In particular whether
  `enable --now` fires the timer at once and the first heartbeat lands within the deploy's 45 s wait.
- The timer notice on the real host page and desktop: shown by tests of the host state and of the
  desktop's view; no screenshot taken.
- R1 end to end on the Pi (kill the service mid-`hold`; no late apply), the timer's release within about
  20 s, and a reboot's start-up sweep: these need the units installed and the rig (the rig lane's list).
- Locks between two processes on the Pi (the host and the timer's pass): only in-process tests ran there;
  cross-process `flock` is standard Linux, ARGUED.
- The desktop feature set was not built for Linux (it is not the Pi's).
- WSL's parallel failures are explained by the two causes above with a diagnostic and a control each; that no
  third cause hides among them is ARGUED from every failure seen falling into one of the two.

## The Pi, as found and as left

Read-only look at 22:5x and at the end (`linux/pi_probe.py`; no key, password or pairing file printed):
`strehl-capture` active, MainPID 8919, `ExecMainStartTimestamp` Wed 2026-12-09 22:15:33 GMT, NRestarts 0,
phase disconnected, not busy, no pending RAW, schedule complete; 117.75 GB free in `/home/strehl`. **The same
PID and start time at the end**, same state. No command was sent to the host, the camera, the lamp, the
plugs or the thermostat. My three folders on the Pi (`lane-linux-units-1796972381`,
`lane-linux-units-1796972390`, `lane-linux-1796972543`) were deleted and confirmed gone; none is listed in
`/home/strehl` at the end.

Second round: the same rules. Four more test folders (`lane-linux-1796973561`, `-1796974901`,
`-1796975264`, `-1796975550`), each deleted and confirmed gone by `pi_tests.py`, which also found no leftover
process and the host's folders' listing unchanged each time. The deploy's dry runs: `install --dry-run` as
`strehl` without sudo (twice), `rollback ... --dry-run` as root (twice), each reading only; their unit copies
went to a `tempfile` folder in `/tmp`, removed on exit. Nothing installed, replaced, restarted or enabled;
no command to the host's API other than reading `/api/state`. At the end (`linux/pi_probe.py`): `strehl-capture` active, **MainPID 8919, started Wed 2026-12-09 22:15:33 GMT, NRestarts 0: unchanged**; disconnected, idle; no `lane-linux*` or `strehl-deploy-*` folder in `/home/strehl`; the watchdog units still not installed.

## Left on this PC

The worktree's `target/wsl-cross`, `target/wsl-native`, `target/wsl-clippy` and the Windows `target` stay
for the root. WSL's `/tmp/strehl-lane-linux` (Linux-native targets, the c8b copy) and
`C:\strehl-scratch\impl\linux\` are deleted after this record. No process of mine is running.
