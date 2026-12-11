# Lane integrate: one branch that holds every reviewed lane

Brief: `briefs/integrate.md`. Worktree `C:\strehl-scratch\impl\wt\integration`, branch `impl/integration`,
started at `main` 113960e50. The scripts used are kept beside this file in `integration/`: `checks2.sh` (every
build, test, clippy and fmt run, exit code captured before any filter), `lints.py` (turns the logs into the
lists compared below), `render.py` (the off-is-identical render), `shots.py` (the offscreen Capture renders).
All cargo runs: `--locked`, `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, debug info `line-tables-only`, NASM on
`PATH` (the desktop and the CLI need it for the AVIF encoder). The desktop and CLI suites ran under the GPU lock.

## The base line on `main` (113960e50), recorded before the first merge

Logs normalised by `lints.py`; the exact lists are in `integration/base-line/`. MEASURED.

| Check | Exit | Result |
| --- | --- | --- |
| `cargo test -p strehl-core --no-fail-fast` | 0 | 1082 passed, 6 ignored |
| `cargo test -p strehl-raw` | 0 | 56 passed, 4 ignored |
| `cargo test -p strehl-capture` and `--no-default-features` | 0, 0 | 127 passed each |
| `cargo test -p strehl-ui` | 0 | 1704 passed, 57 ignored |
| `cargo test -p strehl-cli` (no target selection) | 101 | **does not compile**: example `native-cfa-develop`, `missing field body in initializer of image_out::Tone` (E0063) |
| `cargo test -p strehl-cli --lib --bins --tests` | 101 | 520 passed, **13 failed**, 26 ignored; `tests/byte-freeze.rs` 5 passed (577 s) |
| `cargo test -p strehl-cli --doc` | 101 | 1 failed: `lib.rs - Command::Stack (line 278)` (a doc comment that is not Rust) |
| `cargo build -p strehl-capture --no-default-features --bins` (the Pi's configuration, built for Windows) | 0 | |
| clippy `--all-targets --no-deps -D warnings`: strehl-raw, strehl-capture (both feature sets), strehl-ui | 0 | clean |
| clippy strehl-core | 101 | 47 locations, 44 distinct (`base-line/clippy-core.txt`): edgeaware.rs 8, pyramid.rs 9, merge.rs 6, restore.rs 6, softgate.rs 4, pyramid-observer-tests.rs 3, align.rs 2, defect_map.rs 1, experiments sources 5 |
| clippy strehl-cli | 101 | 36 locations, 32 distinct (`base-line/clippy-cli.txt`), plus the example's compile error: native-adapter.rs 11, image_out.rs 6, merge_cmd.rs 3, measured-assembly.rs 2, gatefloor.rs 2, sensor-master-tests.rs 2, one each in focus-step-cmd.rs, fold-trace.rs, known-scene-benchmark.rs and three experiments sources |
| `cargo fmt --check`: strehl-capture, strehl-ui | 0 | clean |
| fmt strehl-core | 1 | 11 files (`base-line/fmt-core.txt`) |
| fmt strehl-raw | 1 | `experiments/a7cr-calibration-2026-11-14/dark-analysis.rs` |
| fmt strehl-cli | 1 | 11 files: guide-tone.rs, image_out.rs, lib.rs, merge-ui-observer-tests.rs, merge_cmd.rs, session-align.rs, session-alpha-output.rs, session-consumer.rs, session-sampling.rs, survey-cmd.rs, and one experiments source (`base-line/fmt-cli.txt`) |

The 13 failing CLI tests (all private-corpus): `merge_cmd::gatefloor::native_green_probe_independent_tests::independent_green_probe_controls`,
`merge_cmd::gatefloor::native_parallel_writeback_independent_tests::independent_parallel_writeback_controls`,
five `merge_cmd::known_scene_benchmark::joint_pupil_bridge::m194f_independent_tests::m194f_independent_*`
(gate_and_child_semantics, manifest_semantics, plan_and_actual_confidence_reread,
relocated_chain_and_live_corruption, source_observer_and_second_file_read) and six
`merge_cmd::known_scene_benchmark::noise_pupil_bridge::private_controls::m194g_private_*` (actual_plan_controls,
bounded_json_paths_aliases, ledger_changed_input, manifest_schema_tuple_controls, settings_geometry,
source_rails_and_fault).

No desktop test failed at the base line in this run (the known wall-clock tests passed under this load).

## Round 1 (2026-12-10)

### Merges

| Merge commit | Branch, head | Conflicts | Tests after the merge (crates it touched) |
| --- | --- | --- | --- |
| 13e768a03 | `impl/c6` dc364b155 | none | capture 136 + nd 136 passed; ui 1707 passed, exit 0 each |
| 37016e2e3 | `impl/c5` f2a031db1 | none | raw 56; capture 138 + nd 138; ui 1714; cli `--lib --bins` 525 passed, the same 13 failed |
| 9d20abd67 | `impl/c8a` bd50bd33b | 3 files, below | capture 170 + nd 170; ui 1717, exit 0 each |
| 4c0e95c9d | `impl/p6` 1a0dc6162 | none (`strehl-cli/src/lib.rs` auto-merged with c5's module) | core 1089; cli `--lib --bins` 527 passed, the same 13 failed |
| cb52c3fbb | `impl/rig` 8208094be | none; records only, all under `experiments/frontier-impl-2026-12-10/` | none needed |
| 29b12e672 | (this lane) fixtures `plan+all`, `flight+all` and the renders | | in the round's checks |

The c8a conflicts were all two lanes inserting at the same place. Resolved by keeping both (obvious; both
records and reviews read first):

- `strehl-capture/src/session.rs`: c6's `Session::storage_admits` and c8a's `dispatch_hold`, `is_hold`,
  `fresh_request`, adjacent methods. Both kept, c6's first.
- `strehl-capture/src/worker.rs`: the run context `Run` gains c5's `rig` (the lamp record in each group's event)
  and c8a's `holds`; both initialisers kept in `capture_program` and in `followup`.
- `strehl-ui/src/capture-workspace.rs`: both module declarations (`holds`, `lamp`).

Checked across lanes, not conflicts in text: the lamp check is a survey-kind run, so it takes no holds
(`not_a_stack()`, VERIFIED by reading `capture_program`); a Start refused by C6 at dispatch (409) is refused
before any hold is applied (holds go on after the warm-ups, inside the run).

### The round's checks (head 29b12e672), against the base line

Logs normalised into `integration/round-1/`. MEASURED.

| Check | Exit (base) | Result |
| --- | --- | --- |
| test strehl-core | 0 (0) | 1089 passed |
| test strehl-raw | 0 (0) | 56 passed |
| test strehl-capture, and `--no-default-features` | 0 (0) | 170 passed each (127 + c6 9 + c5 2 + c8a 32) |
| test strehl-ui | 0 (0) | 1717 passed, 58 ignored (c5's ignored data-loss reproduction is the 58th) |
| test strehl-cli `--lib --bins --tests` | 101 (101) | 532 passed; **the same 13 failed, no other**; byte-freeze 5 passed (431 s) |
| test strehl-cli `--doc`; `cargo test -p strehl-cli` with every target | 101 (101) | the same doc failure; the same example compile error |
| build strehl-capture `--no-default-features --bins` | 0 (0) | |
| clippy raw, capture (both feature sets), ui | 0 (0) | clean |
| clippy core, cli | 101 (101) | the same 44 and 32 distinct findings (compared without line numbers); none new |
| fmt capture, ui | 0 (0) | clean |
| fmt core, raw, cli | 1 (1) | the same files, less `survey-cmd.rs` (c5 formatted it) |

Nothing fails that is not in the base line.

### Off is identical (the engine: only p6 touched it)

`render.py` (p6's render, the desktop's render settings, `stack --merge pyramid --srgb --linear-master`,
`STREHL_PIXEL_SHIFT=remosaic`, a fresh `STREHL_CACHE_DIR` per arm, which is where `stack` keeps its solved
warp map; every new switch at its default, `STREHL_FILLED_SITES` unset) on
`C:\strehl-scratch\frontier\caps\stack-1796903300319-8919`. Release build of 29b12e672's engine,
`strehl.exe` sha256 `8a7ba1b7...`. The capture folder's listing (names, sizes, mtimes) was the same before
and after each render.

| Arm | Exit | master.tiff SHA-256 |
| --- | --- | --- |
| GPU fold (`auto`; log: "gpu fold : ON ... bit-identical to the CPU fold") | 0 | `8a3fde3a14b047e74e51125bc4e36cda9d4965636a3961db4250a59dfa6a2c78` |
| CPU fold (`STREHL_GPU_FOLD=off`) | 0 | the same |

`main`'s hash: `8a3fde3a...`, measured by p6 on e7b7bd752 with the same script, GPU and CPU fold (p6.md,
"The renders"). `git diff e7b7bd752 main -- crates` is empty, so that is `main`'s engine (DERIVED; I did not
render `main` myself). **Off is identical: VERIFIED** for this stack, both folds. result.tiff is `bca70bf8...`;
it differs from p6's base `a4f480c3...` only as expected from the TIFF `Software` tag, which carries the build's
commit (p6 showed equal pixels for the same difference); not compared pixel by pixel here.

### The Capture step with everything present

New fixtures (commit 29b12e672, `capture-fixture.rs` `add_crowd`): `plan+all` and `flight+all` = c8a's holds
(a host command hold with a cap, a desktop hold, an ask hold), the lamp check (steady) with the host's "lamp on
for 12 min", and 20 GB free on the PC against the 24 GB plan. Rendered offscreen from this build with
`shots.py` (strehl-control `screenshot`, `--capture-settings` and `LOCALAPPDATA` in my scratch), exit 0 each:
`integration/plan-all-1440.png`, `plan-all-1060.png`, `flight-all-1440.png`, `flight-all-1060.png`, and
`plan-all-1440-tall.png`, `plan-all-1060-tall.png` (2000 px high, to show the whole plan column).

What I see (VERIFIED by inspection):

- **1440x940, plan.** Pre-flight strip: ten chips with the Lamp chip, then the Disk blocker's sentence,
  elided with "..." before the column edge. Nothing overlaps. Plan column: "Lamp on for 12 min · Check lamp"
  and the steadiness line under Calibrate; the holds rows ("Holds", the ask tick, "Heating, Fan held for the
  capture; first exposure after 120 s", the cap warning) above "While it runs, and after"; the footer's two
  disk rows ("20 GB free · needs up to 24.0 GB · does not fit", "Compact older stacks or choose another
  disk") between "Ends about" and Start. Nothing overlaps or leaves its panel. Holds are not in the strip, so
  they need no row of their own there.
- **1060x720, plan.** Plan column and footer fit. **The pre-flight strip runs off its panel**: chips after
  "Receiver" ("Subject") and the Disk sentence are cut at the column edge. This is not new: c6's review render
  at 1060 (`reviews/c6/footer-does-not-fit-1060.png`, no Lamp chip) already cut "Subject" in half and lost the
  summary; the Lamp chip pushes one more chip out. Also pre-existing at 1060 and not this round's: the top
  bar's breadcrumb runs into "01 LIBRARY", and the depth rail's header overlaps ("37,556" over "SCALE").
- **1440x940, flight.** In flight: "Heating held until ..." with Release now, the failed release with Retry,
  "Fridge: you can put it back now" with Done, between the health rows and "When it finishes". Fits.
- **1060x720, flight.** Fits, with no margin: the last paragraph ("You can leave this page ...") ends at the
  footer's rule. The flight inspector's body is not a scroll area (`capture-flight.rs` `inspector`, a fixed
  rect above a 53 px footer), so one more hold row or alert at this size would draw over Pause and Stop
  (ARGUED from the code; this fixture has two active holds, one alert, one reminder). Also pre-existing at
  1060 and not this round's: the header's "272 RAWs taken" and "6 retakes" overlap.

Not fixed here (each changes what the owner sees; questions for the root): a layout rule for the pre-flight
strip at narrow widths; a scroll area (or a cap on rows) for the flight inspector's body.

### Settings, switches and files added this round

| Name | Kind | Default | Lane | Where it is stored / read |
| --- | --- | --- | --- | --- |
| `receiver.stored-sizes.json` (`cameras`, `uncompressed`) | receiver file | absent = no history | c6 | PC, beside `receiver.json` |
| `x-strehl-camera-model`, `x-strehl-iso` | request headers, host to receiver | not sent by old hosts | c6 | wire |
| `camera_model`, `iso` in each queued RAW's intent file | host queue fields | absent in old intents | c6 | Pi transfer queue |
| `stored_sizes`, `stored_sizes_uncompressed`, `compress_raw` | receiver status / run answer fields | | c6 | API |
| `storage_frame_bytes`, `storage_frame_basis` | host state fields | | c6 | API |
| `capture-lamp.json`: `check_in_calibration`, `rung_rule`, `ripple_hz` | desktop settings | false, false, 120 | c5 | beside `capture.json` (follows `--capture-settings`) |
| "Short groups off the lamp's ripple", "Lamp ripple 100 / 120 Hz", "Check the lamp in each calibration" | desktop rig settings (the file above) | off, 120, off | c5 | as above |
| `strehl survey --ripple-hz <HZ>` | CLI flag | absent = the rung rule off | c5 | |
| `strehl lamp-check <folder>` | CLI command | | c5 | reads only; refuses `--json` inside the folder |
| `data.lamp` in group events; `power.light.on_for_s`, `voltage` | journal / host state fields | absent without outlets | c5 | |
| `STREHL_C5_RPC_LOG` | env | unset | c5 | test code only (`worker.rs` tests) |
| `holds.json` (`watchdog`, `holds: [HoldEntry]`); `holds` path in `headless.json` | host settings, read only by the service | absent = no holds | c8a | beside `headless.json` (Pi: `/etc/strehl-capture/`) |
| `holds-state.json` (`order`, `enabled`) | host state changed over the network | | c8a | `<state_directory>` |
| `holds/<id>.json` + `.lock` | hold records | | c8a | `<state_directory>/holds` |
| desktop `holds.json` and `holds\` | desktop settings and records | absent = none | c8a | `%LOCALAPPDATA%\Strehl\` always |
| `--hold-watchdog <dir> [--once]` | flag of `strehl-capture-headless` and of the desktop exe | | c8a | |
| `strehl-hold-watchdog.service` + `.timer` | systemd units (provision-pi.py) | every 20 s | c8a | Pi |
| `STREHL_HOLD_TOKEN` | env given to a hold's `release` | | c8a | |
| `STREHL_HOLD_WATCHDOG_EVERY_MS` | env | 5000 | c8a | read by the product's watchdog loop (`hold.rs`) |
| `STREHL_FILLED_SITES` = `off` / `noise` (`assemble` refused) | engine env | off | p6 | |
| `strehl-core/profiles/ilce-7cr.json`, `filled_sites` | camera data profile, compiled in | | p6 | crate |

What does not fit:

1. **Two homes for this desktop's settings.** c5's `capture-lamp.json` sits beside `capture.json` and follows
   `--capture-settings`; c8a's desktop `holds.json` and its records are always under
   `%LOCALAPPDATA%\Strehl\` (`capture-client.rs`, `AgentConfig::in_folder(&local_data().join("Strehl"))`).
   On the default install these are the same folder. Under `--capture-settings` (every test instance) the
   holds still read and write the owner's folder unless `LOCALAPPDATA` is redirected, as I did. Suggest: the
   folder of the capture settings for both. Not changed: it moves a file.
2. **A runtime env that is a test hook.** `STREHL_HOLD_WATCHDOG_EVERY_MS` changes the shipped watchdog's period
   and is not documented. Harmless; say so in `docs/pi-capture.md` or read it only in tests.
3. **"frontier"** appears in no string a user sees (string literals of the merged UI, host, phone page and
   commands searched). It appears in comments, in `docs/desktop-control.md` ("check_lamp (frontier C5)") and in
   the ILCE-7CR data profile's `rule` text (a path to the measurement). Developer-facing only.
4. **Camera data in two places**: p6 put the ILCE-7CR's filled rows in a data profile file in `strehl-core`;
   the rest of the camera profile is still the compiled table in `profile.rs`. The brief schedules one home
   for a later round.

No setting found that duplicates what an existing setting already allows.

### The host's Linux-only code (never compiled for Linux)

No Linux target is installed here (no installs allowed), so none of this has been compiled. The merged host's
platform-gated code, for the check on the Pi:

- **New this round (c8a), `crates/strehl-capture/src/hold-sys.rs`:** `boot_ms` (`/proc/uptime`);
  `spawn_contained` (`CommandExt::pre_exec` calling `prctl(PR_SET_PDEATHSIG, SIGKILL)` and `getppid`); the
  `mod linux` `extern "C"` declarations (variadic `prctl`); `Contained::contained` (true on Linux); the
  `cfg(not(windows))` branch of `in_job`.
- **New this round (c8a), `crates/strehl-capture/src/hold.rs`:** `WatchdogMode::platform_default`
  (`cfg!(target_os = "linux")`: the systemd timer); `private_file` (`OpenOptionsExt::mode(0o600)`);
  `records_dir` (`PermissionsExt::from_mode(0o700)`); the watchdog's spawn (`CommandExt::process_group(0)`).
  Not gated but OS-specific: `File::try_lock` / `unlock` (flock on Linux) for the record leases and
  `watchdog.lock`.
- **New this round (c8a), `tools/sony-control/provision-pi.py`:** the watchdog's systemd units
  (`ReadWritePaths=/var/lib/strehl-capture`, a hard-coded `/var/lib/strehl-capture/holds` that must match
  `state_directory`, its own `PrivateTmp`).
- **Unchanged from `main`:** `backend.rs` (2 gates), `ptp.rs` (8), `receiver.rs` (3), `receiver-service.rs`
  (5), `remote.rs` (1), `theme.rs` (1), `transfer.rs` (2). c6 and c5 added no platform-gated code.

### Left running, scratch

No process from this worktree or my scratch is running after the round (checked with `Get-CimInstance
Win32_Process`). The five c8a-review processes were left alone. My scratch is
`C:\strehl-scratch\impl\integration\` (logs, renders, the copied `strehl-r1.exe`); kept for the next round.
