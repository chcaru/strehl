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

## What tonight's deploy needs (questions for the root)

- **The watchdog units are not part of any deploy.** `deploy.py` swaps the two binaries only, and
  `provision-pi.py` writes only into a mounted image (it asserts a loop device; it must not be run on the
  live Pi). On the Pi the host's default is the timer, so until `strehl-hold-watchdog.service` and `.timer`
  are copied to `/etc/systemd/system`, `daemon-reload`ed and the timer enabled, a hold whose host died is
  released only by the host's next start-up sweep. Someone has to do that step on purpose.
- **`ProtectHome=yes`** in both the host's unit and the watchdog's: a `hold`/`release`/`check` program kept
  under `/home` cannot be run by either; only `/var/lib/strehl-capture` is writable to them (the host also
  has `/run/strehl-raw`), and each unit has its own private `/tmp`. Worth a line beside the thermostat
  script's install.

## Not proven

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

## Left on this PC

The worktree's `target/wsl-cross`, `target/wsl-native`, `target/wsl-clippy` and the Windows `target` stay
for the root. WSL's `/tmp/strehl-lane-linux` (Linux-native targets, the c8b copy) and
`C:\strehl-scratch\impl\linux\` are deleted after this record. No process of mine is running.
