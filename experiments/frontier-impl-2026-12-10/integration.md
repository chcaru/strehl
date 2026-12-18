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

## Round 2 (2026-12-10, evening)

The root accepted round 1 and answered its two questions: the strip wraps onto ruled rows and the flight
rows scroll with Pause and Stop pinned; every Capture settings file follows `--capture-settings`.

### Merges

| Merge commit | Branch, head | Conflicts | Tests after the merge |
| --- | --- | --- | --- |
| 52ca22ac9 | `impl/d1` 7dfa11d6c | none | strehl-edit 222 passed; cli `--lib --bins` 528 passed, the same 13 failed |
| c94ae688f | `impl/g1` d0444b072 | 6 files, below | capture 172 + nd 172; ui 1729 passed |
| e4da5817b | `impl/c1` c460a7740 (contains `impl/c3c2`) | 2 files, below | ui 1757 passed; cli 544 passed, the same 13 failed |

**g1** (`git checkout --conflict=diff3`, resolved by `integration/resolve_g1.py`, then by hand):

- Host `session.rs`, `worker.rs`: c8a's holds and g1's `capture_requests` side by side (state fields,
  `Snapshot` fields). Kept both.
- Desktop guide frames, proof picture, test shot, calibration survey and proof plane: g1 replaced the guessed
  sequence these flows waited on with `OwnRun`; c6 had added, in the same places, a check that fails a run the
  host refused (409) at once with the host's reason (`Snapshot::run_refused`). One behaviour, in one place:
  g1's side taken in each caller, and c6's check moved into `OwnRun::observe_guessed` (a host that does not
  name its runs). A host that names its runs already did the same (`observe_named`: a request answered and not
  listed is Lost, with the command's error). The proof plane's failure now carries that reason (it said only
  "did not finish"). c6's two tests (a refused test shot, a refused proof plane) build their run with
  `OwnRun::at`. Control, MEASURED: with the `run_refused` check removed from `observe_guessed` both fail (exit
  101); restored, both pass.

**c1** (`integration/resolve_c1.py`): `survey-cmd.rs` gains both flags (`--coherent-width`, `--ripple-hz`);
`capture-workspace.rs` loads the lamp's and the planner's settings side by side (both errors shown), starts
the lamp's automatic check and the stillness probe in the same poll, and the calibration survey's arguments
carry both the coherent width (behind `plan.step`) and the rung rule (behind the lamp setting).

Across lanes, in the c1 merge commit (each is "one behaviour where two lanes touched the same thing"):

- **The stillness probe is a helper capture** (c3c2), built before g1, so it still guessed its run as
  `sequence_id + 1` and read the last receipt. It now goes through `OwnRun` (asked: two four-shot test groups
  at the busiest position) and puts the plan's shutter back however the run ends. Its removal already went
  through `own_run::remove` (never a stack). Test `the_stillness_probe_reads_only_its_own_run` (old host: a
  stack at its number; named host: another desktop's identical probe; control: its own run reaches the engine
  step): passes. That it fails on c1's code is ARGUED (c1's code took the last receipt, the stack, and failed
  only at the missing engine), not run.
- **The probe, the lamp check and Start take the camera in turn.** Start and Check lamp refuse while the
  probe runs; the probe and the lamp's automatic check wait for each other (g1's review had added Start
  waiting for the lamp check).

### The root's answers, built (commit 24a7517e4)

- **The pre-flight strip wraps** (`capture-preflight.rs`: `strip_layout`, `strip_layout_for`,
  `strip_height`, `STRIP_ROW`). Chips that do not fit start another 36 px row, aligned under the first chip,
  with a hairline between rows. The summary or the first blocker goes at the right of the last row when its
  full width (a blocker: at least 200 px, then cut to whole words as before) is left there, else on a row of
  its own. While everything fits it is one row, drawn as before. The studio shell asks the Capture station for
  the strip's height (`station_strip_height`); other stations keep 36 px. Test
  `the_strip_wraps_rather_than_run_off`; `a_long_blocker_keeps_off_the_chips` still passes.
- **The flight inspector's rows scroll** (`capture-flight.rs` `inspector`: a `ScrollArea` over the body, as
  the plan column has); Pause, Stop and Glance stay in the 53 px foot below it.
- **Settings follow `--capture-settings`.** The desktop's holds (`holds.json` and `holds\`) now live in the
  Capture settings' folder (`capture_client::settings_folder`, `holds_agent_config`); without the option that
  is `%LOCALAPPDATA%\Strehl`, as before. Every other Capture settings file already lived there: the focus
  offsets, `capture-lamp.json`, `capture-plan.json`, the user's camera profile and `capture-lens-memory.json`.
  **The lens memory write the root named already followed the option** (`lens_memory_path` is beside the
  settings path): VERIFIED twice: round 1's renders, with `LOCALAPPDATA` redirected to an empty folder, wrote
  `capture-lens-memory.json` beside their `--capture-settings` and nothing into that folder; and the test
  below sees the light's switch-on time written beside the option's path. A test instance that writes the
  owner's file is one started without the option. Test
  `every_capture_settings_file_follows_the_capture_settings_path`: every file and record path under the
  option's folder and none under the default one; the light seen on writes the lens memory there. Control,
  MEASURED: with the holds back in `%LOCALAPPDATA%\Strehl` it fails on `...\Strehl\holds.json` (exit 101).
  A process-level look (`integration/proc_check.py`: a headless instance with `--capture`, the option, and
  `LOCALAPPDATA` an empty folder; launch, snapshot, shutdown) left that folder empty with the build before
  and the build after: it cannot see reads (the holds agent only reads), so the unit test is the evidence.

Renders, offscreen, my own instances, `--capture-settings` and `LOCALAPPDATA` in scratch, exit 0 each, in
`integration/round-2/`: `before-*` from e4da5817b (the c1 merge) and `after-*` from this commit; `plan` and
`flight` are `plan+all` / `flight+all`, `ready` is `plan+lamp` (the "Ready" summary). VERIFIED by inspection:

- 1060, plan: before, the strip ran off after "Disk" (Receiver cut, Subject and the blocker lost); after, two
  ruled rows: "Pre-flight Rig ... Disk" and "Receiver Subject" with the Disk blocker at the right, cut to
  whole words with the sentence on hover. Nothing off the panel or overlapping.
- 1440, plan and ready: one row, as before (the same picture apart from the clock).
- 1060, flight: the last paragraph, which ended on the foot's rule before, scrolls inside the body; Pause and
  Stop untouched.
- Still there, not this round's: at 1060 the top bar's breadcrumb runs into "01 LIBRARY", the depth rail's
  header overlaps ("37,556" over "SCALE"), and the flight header's "272 RAWs taken" overlaps "6 retakes".

Smoothness is not measured (contract rule 6: no timings outside `accept`). Added per frame: the strip's chips
and blockers are worked out twice (once for the height, once to draw) and each label is measured once more;
no file or host is read for it. The `accept` lane should time the Capture step before and after.

### One camera data profile (commit 8d0a5dd51)

The decision record prescribes TOML (`SYNTHESIS.md` line 668: "camera profiles are a TOML table"). `toml`
0.8.23 is already in the build of strehl-core's dependents: rawler (strehl-raw's decoder) builds it with its
default features. strehl-core now depends on the same version: `Cargo.lock` gains one dependency edge and no
package (VERIFIED: `git diff Cargo.lock` is that one line).

- **One file per camera model:** `crates/strehl-core/profiles/ilce-7cr.toml`, written by
  `integration/make_toml.py` from p6's `strehl-core/profiles/ilce-7cr.json` (`filled_sites`) and c1's
  `strehl-ui/profiles/ilce-7cr.json` (`exposure`); both JSON files are removed. VERIFIED: the TOML reads back
  (Python `tomllib`) equal to the two JSON documents' values, plus `filled_sites.by_iso`.
- **Read in one place:** `strehl_core::profile::data_document(text)` (TOML to JSON values),
  `shipped_data_profile(model)`, `parse_filled_sites` (now TOML) and `parse_filled_sites_value`. The engine
  reads the filled rows through them; the desktop's exposure rule reads `exposure` through them. `profile.rs`'s
  compiled table is unchanged (it still carries the text, `CameraProfile.data`, now `include_str!` of the TOML).
- **The user's own profile** is now `capture-camera.toml` beside `capture.json`, in the same form (it was c1's
  `capture-camera.json`). Not shipped before, so no one has such a file. A question below.
- Tests: `the_data_profile_is_one_toml_document` (and JSON is refused), the shifted-map test on the parsed
  document, c1's profile tests on TOML text.

### The filled rows' variance by ISO

`[[filled_sites.by_iso]]` in the profile: from ISO 400, 0.537 for the photon factor (the mean of the review's
0.541, 0.534 and 0.535 at ISO 400, 1600 and 6400), the read factor taken equal to it (the review: the high-ISO
frames do not support 0.79; it gives no separate number). ISO 100 to 320 keep 0.59 and 0.79.
`FilledSitesMap.by_iso`, `factors_at(iso)`, `for_active_at(area, iso)`; `STREHL_FILLED_SITES=noise` attaches
the factors of the noise model's ISO. Tests `the_filled_rows_variance_is_read_by_iso` (core; also refuses an
unordered or non-positive entry) and `the_attached_map_has_the_factors_of_the_frames_iso` (cli).

### The round's checks (head 8d0a5dd51), against the base line

Lists in `integration/round-2-lists/`. MEASURED.

| Check | Exit (base) | Result |
| --- | --- | --- |
| test strehl-core | 0 (0) | 1091 passed |
| test strehl-raw | 0 (0) | 56 passed |
| test strehl-edit (first touched this round; no base line recorded) | 0 | 222 passed, 2 ignored |
| test strehl-capture, and `--no-default-features` | 0 (0) | 172 passed each |
| test strehl-ui | 0 (0) | 1760 passed, 57 ignored |
| test strehl-cli `--lib --bins --tests` | 101 (101) | 550 passed; **the same 13 failed, no other**; byte-freeze 5 passed (407 s) |
| test strehl-cli `--doc`; `cargo test -p strehl-cli` with every target | 101 (101) | the same doc failure and example compile error |
| build strehl-capture `--no-default-features --bins` | 0 (0) | |
| clippy raw, edit, capture (both feature sets), ui | 0 (0) | clean |
| clippy core, cli | 101 (101) | the same 44 and 32 distinct findings |
| fmt capture, ui, edit | 0 (0) | clean |
| fmt core, raw, cli | 1 (1) | the same files, less `survey-cmd.rs` |

Nothing fails that is not in the base line. One slip, corrected before any commit: a `cargo fmt -p strehl-cli`
(which writes) reformatted the nine strehl-cli files of the base line's fmt list; they were restored from the
index, and `profile.rs`'s three unrelated reformatted test lines put back by hand. Only `rustfmt` on the files
changed is used for those crates now.

### Off is identical, and what D1 moved

`render.py` as in round 1, same stack, release builds `strehl-r1.exe` (29b12e672) and `strehl-r2.exe`
(8d0a5dd51, sha256 `2b8af248...`); `compare_tiff.py` compares pixels. The capture folder's listing was the
same before and after every render.

| Arm | Exit | master.tiff | result.tiff |
| --- | --- | --- | --- |
| round 1, GPU fold | 0 | `8a3fde3a...` | `bca70bf8...` |
| round 2, GPU fold | 0 | `8a3fde3a...` (the same) | `9c30e653...` |
| round 2, CPU fold | 0 | `8a3fde3a...` (the same) | `9c30e653...`; pixels equal to the GPU's |

- **The master is unchanged** (VERIFIED, both folds): D1 changes how a master is developed, not the master,
  as the d1 record says. p6's switch off and the profile's move to TOML change nothing in it.
- **What moved, the sRGB result (D1, a bug fix that changes pixels): 1096 of 60,217,344 pixels (18.2 per
  million)**, inside x 5886..9224, y 774..6081. All 1096 have a negative channel in the master (1.70 million
  pixels do). 921 of them were pure black before and none is after; the result's pure-black count goes from
  9,847,017 to 9,846,096. Largest channel change 63,978 codes, median 21,332: holes filled with colour, not a
  shift of the picture. MEASURED.

### Settings, switches and files: the table, updated

Round 1's table stands, with these changes and additions:

| Name | Kind | Default | Lane | Where it is stored / read |
| --- | --- | --- | --- | --- |
| desktop `holds.json` and `holds\` | desktop settings and records | absent = none | c8a, moved here | **the Capture settings' folder** (`%LOCALAPPDATA%\Strehl\` without `--capture-settings`) |
| `capture-plan.json`: `plan.step` (`as-today` / `coherent-width`), `plan.exposure` (`as-today` / `by-capture-time`), `plan.stillness_probe` | desktop settings | all off | c1 (replaces c3c2's `capture-frontier.json`) | beside `capture.json` |
| `capture-camera.toml` | the user's own camera data profile | absent | c1, renamed here | beside `capture.json` |
| `crates/strehl-core/profiles/<model>.toml` (`model`, `filled_sites`, `filled_sites.by_iso`, `exposure`) | camera data profile, compiled in | | p6, c1, merged here | crate; replaces both `ilce-7cr.json` |
| `stand` in `capture-lens-memory.json` | the stand's stillness record | | c1 | beside `capture.json` |
| `strehl stillness`, `strehl coherent-width`, `strehl survey --coherent-width` | CLI commands and flag | flag absent = off | c3c2 | |
| `p25` in `strehl survey`'s body levels | report field | | c1 | |
| `capture_requests`, `capabilities.run_request` | host state fields | | g1 | API |
| `STREHL_D1_MASTER`, `STREHL_D1_OUT` | env | unset | d1 | an ignored by-hand test only (`d1-census-tests.rs`) |

What still does not fit:

1. `STREHL_HOLD_WATCHDOG_EVERY_MS` (round 1) is still a test hook read by the shipped watchdog.
2. "frontier" in no user-visible string (searched again: comments and the profile's provenance text only).
3. p6's own scripts (`experiments/frontier-impl-2026-12-10/p6/filled_sites.py check ...`) read the removed
   `ilce-7cr.json`; they are records of a finished lane and were not changed.
4. The receiver's settings (`receiver_config`, default `%LOCALAPPDATA%\StrehlCaptureReceiver\receiver.json`)
   are the receiver program's, set in `capture.json`; they do not move with `--capture-settings`, by design.

### The host's Linux-only code

Unchanged from round 1's list: g1, d1 and c1 add no platform-gated host code.

### Left running, scratch

No process from my builds or scratch is running (checked). My scratch keeps the round's logs and copied
binaries; the render outputs are deleted after this record.

## Round 3, first part (2026-12-10, night): `impl/x1`

### Merge

| Merge commit | Branch, head | Conflicts |
| --- | --- | --- |
| 056d6cf9f | `impl/x1` 1bff45d3c | none. `studio-shell.rs` auto-merged beside round 2's strip height (checked: `station_strip_height` still asked for the Capture strip) |

### The round's checks (head 056d6cf9f)

Lists in `integration/round-3-lists/`. MEASURED. Against the base line and round 2:

| Check | Exit | Result |
| --- | --- | --- |
| test strehl-core / raw / edit | 0 / 0 / 0 | 1091 / 56 / 222 passed |
| test strehl-gpu (first touched this round; no base line recorded) | 0 | 7 passed, 28 ignored (GPU tests are opt-in) |
| test strehl-gpu `-- --ignored` (GPU lock held) | 101 | 26 passed, 2 failed: `group-check-faults`'s `idle_slots_are_released_and_rebuilt` and `released_slots_are_rebuilt_with_the_same_result`. With that file's three tests run one at a time (`--test-threads=1`) they pass, three runs of three (exit 0 each): the parallel failure is the tests sharing one process's slot counters and idle-release setting. **Not x1's: a base-line item** (below) |
| test strehl-capture and `--no-default-features` | 0 | 172 passed each |
| test strehl-ui | 0 | 1765 passed |
| test strehl-cli `--lib --bins --tests` | 101 | 562 passed, **the same 13 failed**; byte-freeze 5 passed (508 s) |
| strehl-cli `--doc`, every target | 101 | as the base line |
| build strehl-capture `--no-default-features --bins` | 0 | |
| clippy raw, edit, gpu, capture (both), ui | 0 | clean |
| clippy core, cli | 101 | the same 44 and 32 distinct findings |
| fmt capture, ui, edit, gpu | 0 | clean |
| fmt core, raw, cli | 1 | the same files as round 2 |

### Renders (release build of 056d6cf9f, `strehl-r3.exe` sha256 `c35b168e...`; `render.py`, GPU lock)

| Arm | Input | Fold | Exit | master.tiff | result.tiff |
| --- | --- | --- | --- | --- | --- |
| r3-gpu | `stack-1796903300319-8919` | GPU | 0 | `8a3fde3a...` | `034cc257...` |
| r3-cpu | the same | CPU (`STREHL_GPU_FOLD=off`) | 0 | `8a3fde3a...` | `034cc257...` |
| r3-lose20 | the same, `STREHL_GPU_LOSE_AT=20` | GPU | 0 | `8a3fde3a...` | `034cc257...` |
| r3-one-gpu | a genuine one-plane capture | GPU | 0 | `2082ade8...` | `f5edd6b9...` |
| r3-one-cpu | the same | CPU | 0 | `2082ade8...` | `f5edd6b9...` |

- **Off is identical (VERIFIED):** the master equals `main`'s `8a3fde3a...` on both folds. The result's hash
  differs from round 2's only by the build stamp in the TIFF `Software` tag (round 2's D1 pixels stand; not
  compared pixel by pixel this round).
- **An in-pass loss with the retry (VERIFIED):** the log reads `gpu test : destroying the device after the
  fold's frame 20`, then `gpu lost : ... the pass stopped 2.1 s after the loss (16.6 s into it); loss 1 of this
  render, STREHL_GPU_LOST=retry` and `waiting 10 s, then a fresh device and this pass again from its start`;
  the progress line `event=gpu-lost count=1 action=retry`. Its master equals the undisturbed one.
- **A genuine one-plane render on the GPU fold completes (VERIFIED):** exit 0, its log reads `gpu fold : ON`.
  The capture was made in scratch by `integration/make_one_plane.py` (the x1 review's construction; its own
  script was not committed): ordinal 26's base and highlight frames (157 to 164), the run's own events and that
  ordinal's, a manifest naming plane 56280, receipts re-hashed for the two edited files. Its master equals the
  CPU fold's and the x1 review's one-plane master (`2082ade8...`). The capture folder's listing was the same
  before and after every render. `render.py` now kills a render after `RENDER_TIMEOUT_S` (300 s for this arm),
  so a hang could not hold the GPU lock; none was needed.

### Settings table, additions

| Name | Kind | Default | Lane | Where |
| --- | --- | --- | --- | --- |
| `STREHL_GPU_LOST` = `retry` / `cpu` / `fail` | engine env | `retry` (a bug fix, on) | x1 | |
| `STREHL_GPU_ROOM_WAIT` | engine env, seconds to wait for device memory | 30 | x1 | |
| `STREHL_GPU_LOSE_AT=N[,M...]` | engine env, test hook (destroys the device after a fold's N-th frame) | unset | x1 | read by the shipped engine, like `STREHL_HOLD_WATCHDOG_EVERY_MS` |
| `event=gpu-lost count action cause reason` | `STREHL_UI_PROGRESS` line | | x1 | |

### Base-line item: `group-check-faults` run together (the root's follow-up)

The two failures are not new with x1. `integration/gfaults2.sh` checked out 59527213e (the head before x1)
detached in this worktree, built the test ("Compiling" seen), and under the GPU lock ran the file's three
ignored tests together (`cargo test --locked -p strehl-gpu --test group-check-faults -- --ignored`) three
times, then returned to `impl/integration` (63fe3ed41). MEASURED: exit 101 each run, the same two failing,
the same lines as on 63fe3ed41:

```
released_slots_are_rebuilt_with_the_same_result ... FAILED
  panicked at crates\strehl-gpu\tests\group-check-faults.rs:57:5: assertion `left == right` failed  left: 1  right: 0
idle_slots_are_released_and_rebuilt ... FAILED
  panicked at crates\strehl-gpu\tests\group-check-faults.rs:77:9: the idle slots were never released
an_injected_device_fault_is_an_error_and_the_next_check_recovers ... ok
```

Why (ARGUED from the test file): the three tests share the process's group-check slots and its idle-release
time (`set_idle_release` is process-wide), and two of them count slots (`slots_held`, `release_slots`) while
another test's checks take and free slots beside them. The file says to run them one at a time: its header
gives the command with `--test-threads 1`, and run that way they pass (three runs of three on 63fe3ed41,
above). Nothing here bears on a render: a render runs one stack's checks in one process and never calls the
test-only counters. From now on these tests are run as the file says.

## Round 3, part 1 (2026-12-11, night)

### Merges

| Merge commit | Branch, head | Conflicts | Tests after the merge |
| --- | --- | --- | --- |
| 50fb6853d | `impl/rr-integ` abdaaba94 (the independent review of this lane's own code) | none | ui 1769 passed |
| 7f619b5dd | `impl/c8b` 2787e6e41 | `capture-workspace.rs`, the stillness probe's start condition: both kept (not while guide frames run, from the review; not while standing holds settle, from c8b) | capture 178 + nd 178; ui 1776; cli `--lib --bins` 584 passed, the same 13 failed |
| c2dd82664 | `impl/p4b` 73ff187f5 (with `impl/p4a`, `impl/p4-proto`) | none | core 1115; ui 1778; cli: **16 failed** (below) |
| a6fb69c7e | (this lane) the exact assembly's tests at an index no other test renders | | cli `--lib --bins`, three full runs under the GPU lock: 595 passed, the base line's 13 failed, no other |
| ac05c99cb | `impl/p4b` again at d6945b5d5 (the guard's re-check, one commit) | none | in the round's checks |
| c34e22053 | (this lane) Tab focus in the flight inspector | | in the round's checks |

**Three failures after the p4b merge, and their cause.** In the full CLI lib suite (one process, tests in
parallel) `m194c ... independent_actual_writer_layout_and_power`, `m194d ...
independent_candidate_layout_and_source_power` and `placement_check::tests::placement_check_through_the_render`
failed ("equivalent active layout changes candidate TIFF", "a plant in the check's gather changed the render");
alone they passed (two runs, exit 0). The exact assembly records each frame's colour scales in a process-wide
map (`measured_assembly::record_colour_scales`), read by frame index when the fold builds a frame's noise model
(`demoted_noise::frame_model`); p4b's tests assembled at frame index 0, so another test's render of frame 0 in
the same process took that noise model. Fixed in the tests (a6fb69c7e: they assemble at `TEST_INDEX = 1 << 20`):
three full runs afterwards show the base line's 13 and no other (MEASURED). **For the root (not fixed: p4b's
design):** in a real process the map is never cleared between renders. With `exact` off nothing is recorded
(nothing can leak). With `exact` on, a process that renders more than once (`strehl follow`, a session) keeps the
previous render's scales for a frame index whose group falls back in the next render; ARGUED from the code, not
reproduced. A render-scoped map (or clearing it when a stack's groups are discovered) would close it.

**p4b, a sentence corrected at the root's request:** for B6 plane 7, today's default path folds the group as one
shot; it is not "rebuilt".

### The calibration's member offsets on the engine's measurement: stopped, for the root

The root's rule: show what changes; if the stillness readings move beyond their stated errors, stop. They do, so
the change is **not committed**. Built and measured (the patch is `integration/round-3/group-placement-engine.patch`):
`stillness::group_placement` calls `strehl_core::pixel_shift_windows::measure` with the plan's settings (green
only, iterated, a stated sigma, every quarter of a window lit: c3c2's rule is already the engine's
`quarters_lit`), the level floor from the camera profile's noise model, else c3c2's 40 DN; a member's position is
reported whether or not the engine accepts it for the exact assembly (new fields `sigma`, `accepted`, `reason`);
`finish_placement` shared. `strehl stillness` tests passed with it (38, exit 0).

Before and after on stillD (`stack-1796906514061-8919`, 30 four-shot groups at 3.2 s, the frames the c3c2 review
names), `strehl stillness series`, `integration/round-3/compare.txt` (MEASURED):

| Member, axis | Offset difference, after minus before: rms / largest / mean | Stated error, before (spread over sqrt windows) / after (sigma), medians | Groups whose difference is over twice the combined error |
| --- | --- | --- | --- |
| 2 x | 0.0045 / 0.0090 / +0.0037 | 0.0013 / 0.0010 | 15 of 30 |
| 2 y | 0.0093 / 0.0191 / +0.0058 | 0.0025 / 0.0013 | 18 of 30 |
| 3 x | 0.0204 / 0.0275 / **+0.0202** | 0.0018 / 0.0014 | **30 of 30** |
| 3 y | 0.0105 / 0.0236 / +0.0060 | 0.0037 / 0.0014 | 16 of 30 |
| 4 x | 0.0188 / 0.0279 / **+0.0185** | 0.0016 / 0.0019 | **30 of 30** |
| 4 y | 0.0111 / 0.0213 / +0.0029 | 0.0021 / 0.0018 | 17 of 30 |

- **The member offsets move beyond their stated errors**: members 3 and 4 by a steady +0.02 photosite in x (the
  members whose nominal place is odd in x), 30 groups of 30 beyond twice the combined error; the rest by about
  0.01. Both estimators state errors of 0.001 to 0.004, so each claims a precision the other contradicts by 5 to
  10 times. Which is right is not settled here (the p4a review measured the old one-step block estimator
  over-reading sub-photosite positions on fine detail; the engine's iterated one was calibrated on planted
  groups), but one of the two stated errors is wrong by that much.
- The stillness readings built on them barely move: groups with a member past a quarter photosite 18 -> 17 of 30
  (60 % -> 57 %; group 12's worst 0.275 -> 0.247), past half 2 -> 2 (7 %), median worst 0.317 -> 0.308, median
  drift rms x 0.062 -> 0.058, y 0.133 -> 0.132; the engine accepts all 90 members. These readings carry no stated
  error of their own.

Question for the root: take the engine's measurement anyway (the offsets the stillness reports then agree with
what the exact assembly uses, and move by up to 0.03 photosite), or first settle which estimator's error is
honest on these frames.

### Tab focus in the flight inspector (c34e22053)

`style::keep_focus_in_view`: when keyboard focus moves onto a control drawn in the flight body's scroll content
(Release now, Retry, Done, the switches), the scroll area brings it into view; egui 0.33 does not. Called once,
after the content; it acts only when the focused control changes, so it does not fight the wheel. Test
`a_focused_control_below_the_fold_is_scrolled_into_view` (and its control in the same test: without the call the
control stays out of sight): passes. The plan column has the same egui behaviour and was not changed (the root
named the flight inspector).

### The round's checks (head c34e22053, then a commit of format and one lint), against the base line

Lists in `integration/round-3-part1-lists/`. MEASURED.

| Check | Exit | Result |
| --- | --- | --- |
| test core / raw / edit / gpu | 0 | 1116 / 56 / 222 / 7 passed |
| test strehl-capture | 101 | 177 passed, 1 failed: `hold::tests::the_desktop_releases_a_hold_its_host_no_longer_asks_for` ("unreachable: 4.34 s" against a 4 s wall-clock limit). Alone, three runs: passed each (exit 0, 10.7 s). A load-sensitive timing test (c8a's), not a failure of the merged code |
| test strehl-capture `--no-default-features` | 0 | 178 passed (the same test passed there in the same round) |
| test strehl-ui | 0 | 1779 passed |
| test strehl-cli `--lib --bins --tests` | 101 | 600 passed, **the base line's 13 failed, no other**; byte-freeze 5 passed |
| clippy core | 101 | 45 distinct: the base line's 44 and one in p4a's `pixel-shift-windows-tests.rs`; fixed (needless range loop), then the base line's 44 again |
| clippy others | as before | |
| fmt cli | 1 | three files beyond the base line: this lane's TEST_INDEX line, one c8b statement in `stillness-cmd.rs`, p4a's `red-probe.rs`; formatted, then the base line's list (less `survey-cmd.rs`) |

### Renders (release build of c34e22053, `strehl-r4.exe` sha256 `82e9dbe3...`, the round's `render.py`)

| Arm | Fold | Exit | master.tiff |
| --- | --- | --- | --- |
| every switch off | GPU | 0 | `8a3fde3a...` |
| every switch off | CPU | 0 | `8a3fde3a...` |
| `STREHL_PIXEL_SHIFT_ASSEMBLY=exact` | GPU | 0 | `1d26361e...` |
| `STREHL_PIXEL_SHIFT_ASSEMBLY=exact` | CPU | 0 | `1d26361e...` |

Off is identical on both folds (VERIFIED). With `exact` the GPU and CPU folds agree to the byte, and equal the
p4b lane's own master for this stack (`1d26361e...`, its record's "The stacks again"; VERIFIED). The capture
folder's listing was the same before and after each render.

### c8b's process tests

- `c8b/e2e-c8b.py --bin target/debug` (the demo host, the hold fixture, Windows jobs): exit 0, four scenarios
  passed (a host killed while `hold` runs: released 4.4 s after; the watchdog-in-a-job notice; holds made over the
  network, never a program; standing holds kept, taken over, released, and released 0.6 s after a kill).
- `c8b/e2e-measure.py`: exit 1, as its header expects before `impl/rr-lanes`: the host refuses
  `capture_positions {positions: [at, at], kind: test}` ("A test shot is one focus position").
- No process of mine left afterwards (checked).

## Round 3, part 2 (2026-12-11, night)

### Merges

| Merge commit | Branch, head | Conflicts | Tests after the merge |
| --- | --- | --- | --- |
| 2212fef81 | `impl/rr-lanes` d8f9d4dfb | `capture-workspace.rs`, the probe's engine arguments: rr-lanes' two runs (`probe_pair_args`) with c8b's `--powers` for Measure this hold | capture 178 + nd 178; cli the base line's 13; ui 1792 passed, 1 failed: `frame_trace::tests::a_run_injects_due_events_at_their_targets_and_writes_once`, three runs alone passed (exit 0): load-sensitive (named by c6's record in round 1 already) |
| 8f6cede72 | `impl/linux` 9c3b6fc84 (contains `impl/c8b` at an earlier head) | none | capture 180 + nd 180; ui 1794 |
| f7775a67f | `impl/rr-lanes` again at 86eb3f406 (a probe cancelled before its run starts leaves nothing) | none | ui 1796 |
| b296feb0f | (this lane) Measure this hold and the probe on one path; `e2e-measure.py` on the fixed request | | in the round's checks |

The root asked that one rr-lanes wall-clock test that failed once under load be named here: the one that failed
in this lane's runs is `frame_trace::tests::a_run_injects_due_events_at_their_targets_and_writes_once` (above);
rr-lanes' own record names theirs.

### "Measure this hold" and the probe: one path

Measure this hold asks the workspace for a probe (`hold_measure_do`, `Do::Probe`), which goes through
`measure_stillness` and the probe's own poll and `send_probe_run`: there was no second copy to remove. Test
`a_measure_takes_its_frames_through_the_probes_one_path` pins it: the measure's probe sends a test run of one focus
position at one shutter (the long first), with its `--powers` file. rr-lanes' test
`the_stillness_probe_runs_against_the_hosts_own_simulator` runs the probe against the host's own simulator in
four-shot: two runs, each judged the desktop's own, `capture_kind: test`, four shots.

### `c8b/e2e-measure.py` with the probe's request fixed

The script sent the old request (one run of two positions); it now sends the probe's fixed requests and keeps the
old one as a control. `e2e-measure.py --bin target/debug`, against the real `strehl-capture-headless --demo`:
**exit 0, passed** (`integration/round-3/e2e-measure.txt`). How far it gets (MEASURED): the control is refused ("A
test shot is one focus position"); each of the two runs (`capture_positions {positions: [at], kind: test,
shutters: [s]}`, the plan's shutter then a shorter one) is accepted, completes, writes one journal with
`capture_kind: test`, `focus_positions: [at]` and one group. What it does not reach: the demo host takes single
shots (`pixel_shift_shots: 1`) onto its simulated card (`raw_destination: camera-sd-card`, no file in the events),
so no RAW reaches a PC and nothing is read. **Only a rig run can show:** four-shot groups arriving on the PC, the
desktop judging both runs its own on real files, `strehl stillness probe --long --short` on them, and a hold
measured end to end.

### The Linux cross-build of the host

The deploy's command (`impl/linux`'s `linux/cross-build.sh`: WSL Debian as root, the toolchain already there,
`cargo build --locked -p strehl-capture --no-default-features --release --bin strehl-capture-headless --bin
strehl-sony-ptp --target aarch64-unknown-linux-gnu`, target folder `target/wsl-cross`), on b296feb0f: **exit 0,
"Compiling strehl-capture", no warning, no error**. `strehl-capture-headless` `d92cbfd0...`, `strehl-sony-ptp`
`cdafa908...`. Nothing deployed, nothing installed.

### The round's checks (head b296feb0f), against the base line

Lists in `integration/round-3-part2-lists/`. MEASURED. **Nothing fails outside the base line.**

| Check | Exit | Result |
| --- | --- | --- |
| test core / raw / edit / gpu | 0 | 1116 / 56 / 222 / 7 passed |
| test strehl-capture, and `--no-default-features` | 0, 0 | 180 passed each |
| test strehl-ui (the desktop's full suite) | 0 | 1797 passed, 57 ignored |
| test strehl-cli `--lib --bins --tests` | 101 | 600 passed, **the base line's 13 failed, no other**; byte-freeze 5 passed (412 s) |
| strehl-cli `--doc`, every target | 101 | the base line's doc failure and example compile error |
| build strehl-capture `--no-default-features --bins` (Windows) | 0 | |
| the Linux cross-build of the host (the deploy's command, above) | 0 | |
| clippy raw, edit, gpu, capture (both feature sets), ui | 0 | clean |
| clippy core, cli | 101 | the base line's 44 and 32 distinct findings |
| fmt capture, ui, edit, gpu | 0 | clean |
| fmt core, raw, cli | 1 | the base line's files (less `survey-cmd.rs`) |

### Renders (release build of b296feb0f, `strehl-r5.exe` sha256 `9e2388f9...`)

| Arm | Fold | Exit | master.tiff |
| --- | --- | --- | --- |
| every switch off | GPU | 0 | `8a3fde3a...` |
| every switch off | CPU | 0 | `8a3fde3a...` |
| `STREHL_PIXEL_SHIFT_ASSEMBLY=exact` | GPU | 0 | `1d26361e...` |
| `STREHL_PIXEL_SHIFT_ASSEMBLY=exact` | CPU | 0 | `1d26361e...` |

Off is identical on both folds; `exact` agrees between folds and with p4b's own master (VERIFIED). The capture
folder's listing was unchanged by every render.

## Settings, switches and files: the whole table (rounds 1 to 3)

| Name | Kind | Default | Lane | Where it is stored / read |
| --- | --- | --- | --- | --- |
| `receiver.stored-sizes.json` (`cameras`, `uncompressed`) | receiver file | absent = no history | c6 | PC, beside `receiver.json` |
| `x-strehl-camera-model`, `x-strehl-iso` | request headers, host to receiver | | c6 | wire |
| `camera_model`, `iso` in each queued RAW's intent | host queue fields | | c6 | Pi transfer queue |
| `stored_sizes`, `stored_sizes_uncompressed`, `compress_raw`; `storage_frame_bytes`, `storage_frame_basis` | API fields | | c6 | receiver / host state |
| `capture-lamp.json`: `check_in_calibration`, `rung_rule`, `ripple_hz` | desktop settings | false, false, 120 | c5 | beside `capture.json` |
| `strehl survey --ripple-hz`; `strehl lamp-check` | CLI | flag absent = off | c5 | |
| `data.lamp`, `power.light.on_for_s`, `voltage` | journal / state fields | | c5 | |
| `STREHL_C5_RPC_LOG` | env | unset | c5 | test code only |
| `holds.json` (`watchdog`, `holds`), `holds` path in `headless.json` | host settings, read only | absent = no holds | c8a | beside `headless.json` (Pi `/etc/strehl-capture/`) |
| `holds-state.json` (`order`, `enabled`) | host state set over the network | | c8a | `<state_directory>` |
| `holds-ui.json` (`ask` and `outlet` holds made in the UI; never a program) | host state set over the network | absent | c8b | `<state_directory>` |
| `holds/<id>.json` + `.lock`, `watchdog.heartbeat` | hold records; the watchdog's heartbeat | | c8a, linux | `<state_directory>/holds` (Pi `/var/lib/strehl-capture/holds`) |
| `/usr/local/lib/strehl-capture/holds` (`hold::HOLD_PROGRAMS_DIR`) | the only folder a Linux host runs `command` hold programs from (root-owned) | | linux | Pi |
| desktop `holds.json` and `holds\` | desktop settings and records | absent | c8a; moved in round 2 | the Capture settings' folder (`%LOCALAPPDATA%\Strehl\` without `--capture-settings`) |
| commands `hold_enable`, `hold_order`, `hold_test`, `hold_release_now`, `hold_retry`, `hold_dismiss`, `hold_confirm`, `hold_desktop`, `hold_result`; `hold_define`, `hold_remove`, `hold_stand`, `hold_release_standing` | host commands | | c8a; c8b | API |
| `holds`, `capabilities.holds`, `holds.watchdog_warning` | host state fields | | c8a, c8b, linux | API |
| `--hold-watchdog <dir> [--once]` | flag of the host and of the desktop exe | | c8a | |
| `strehl-hold-watchdog.service` + `.timer` | systemd units (installed by `deploy-pi.py`, backup and rollback) | every 20 s | c8a, linux | Pi |
| `STREHL_HOLD_TOKEN` | env given to a hold's `release` | | c8a | |
| `STREHL_HOLD_WATCHDOG_EVERY_MS` | env | 5000 | c8a | read by the shipped watchdog (a test hook) |
| `STREHL_HOLD_TEST_REFUSE_WMI` | env | unset | c8b | read by the shipped host on Windows (a test hook) |
| `capture_requests`, `capabilities.run_request` | host state fields | | g1 | API |
| `capture-plan.json`: `plan.step`, `plan.exposure`, `plan.stillness_probe` | desktop settings | all off | c1 (replaces c3c2's `capture-frontier.json`) | beside `capture.json` |
| `capture-camera.toml` | the user's own camera data profile | absent | c1; TOML since round 2 | beside `capture.json` |
| `stand` in `capture-lens-memory.json` | the stand's stillness record (valid only for its lens, aperture and focus position since rr-lanes) | | c1, rr-lanes | beside `capture.json` |
| `crates/strehl-core/profiles/<model>.toml` (`model`, `filled_sites`, `filled_sites.by_iso`, `exposure`) | camera data profile, compiled in | | p6, c1; merged in round 2 | crate |
| `STREHL_FILLED_SITES` = `off` / `noise` (`assemble` refused) | engine env | off | p6 | |
| `STREHL_GPU_LOST` = `retry` / `cpu` / `fail` | engine env | retry | x1 | |
| `STREHL_GPU_ROOM_WAIT` | engine env, seconds | 30 | x1 | |
| `STREHL_GPU_LOSE_AT` | engine env | unset | x1 | read by the shipped engine (a test hook) |
| `STREHL_PIXEL_SHIFT_OFFSETS` = `witness` / `windows` | engine env | witness (2026-12-13 correction, docs lane: `windows-first` is the default since candidate 4, 47650b6d8; `witness` is the off value) | p4a; gate-windows | |
| `STREHL_PIXEL_SHIFT_ASSEMBLY` = `refused` / `gated` / `measured` / `negate` / `measured-unscaled` / `exact` / `exact-unscaled` | engine env (`exact`, `exact-unscaled` new) | refused | p4b | |
| `*.four-shot-groups.json` record, version 2 (`groups[].exact`, member `sigma`, member times) | render output | | p4a, p4b | beside the render's output |
| `strehl stillness probe/series/compare/powers/hold/trace`, `strehl coherent-width`, `strehl survey --coherent-width` | CLI | | c3c2, c8b | |
| `STREHL_D1_MASTER`, `STREHL_D1_OUT` | env | unset | d1 | an ignored by-hand test only |
| `event=gpu-lost ...` | `STREHL_UI_PROGRESS` line | | x1 | |

What still does not fit:

1. Three test hooks are read by shipped code: `STREHL_HOLD_WATCHDOG_EVERY_MS`, `STREHL_HOLD_TEST_REFUSE_WMI`,
   `STREHL_GPU_LOSE_AT`. Harmless unset; undocumented for users.
2. Holds keep three files on the host by design (commands `holds.json`, network-set `holds-state.json`, UI-made
   `holds-ui.json`: the c8a review's ruling), plus the desktop's own `holds.json`.
3. "frontier" in no user-visible string (comments, developer docs and the profile's provenance text only).
4. The receiver's own settings (`receiver_config`) stay where the receiver keeps them, by design.
5. p6's scripts read the removed `ilce-7cr.json` (records of a finished lane).
6. The exact assembly's colour scales are process-wide and never cleared (part 1, for the root).

## What is proven where

- **Only on Windows:** the whole desktop (strehl-ui); the engine's renders and every master hash here; the hold
  process tests that kill hosts and desktops (`c8a/e2e-holds.py`, `c8b/e2e-c8b.py`: Windows jobs, the WMI route);
  the desktop's hold agent and its watchdog helper; every screenshot.
- **On Linux:** the host's cross-build (here, round 3) and its test binary on the Pi itself, 179 of 179 (the
  linux lane, aarch64); clippy for aarch64 and x86_64 Linux; the deploy's install, backup and rollback in a fake
  root under WSL (no systemd there). Not yet: the units running under systemd on the Pi, a real `command` hold
  (thermostat) through the timer watchdog, a service killed mid-stack or mid-`hold`, a reboot sweep.
- **Only against the demo host or the host's simulator:** holds end to end (apply, settle, release, watchdog,
  standing holds), the probe's two runs (`e2e-measure.py`, single shots; rr-lanes' simulator test, four-shot),
  g1's run naming and refusals, C6's refusal at dispatch (unit tests over HTTP), the lamp check's capture. The
  demo host saves nothing to a PC.
- **Only on kept frames (no new capture):** C5's steadiness readings (the rig's lamp series), C3's stillness
  probe and series (stillD and the round's captures), C1's exposure rule (kept surveys and synthetic probes), P6's
  filled rows (kept flats), P4's offsets and exact assembly (kept stacks), D1 (kept masters), the stillness trace
  (kept records), the member-offsets comparison above.
- **Injected, never real:** a lost graphics device (`STREHL_GPU_LOSE_AT`), storage running out mid-run (C6's
  simulation), a dead hold owner (killed processes).
- **Not run at all:** C6's headers and history file with the real camera and Pi; Measure this hold on the rig;
  the stillness probe's frames from the real camera; any desktop smoothness timing (the `accept` lane's).

## Round 3, after acceptance: the member offsets settled with truth in hand

The root asked which estimator is right on stillD's own frames. Planted groups built as the second review of p4a
built them (`review2`'s `scene` and resampler in `pixel-shift-offsets.rs`): stillD's real member 1 (frames 1, 41
and 81 of `stack-1796906514061-8919`), demosaiced, softened by 0.7 photosite, its real content, level and
lateral colour kept, resampled through the CFA at known positions with the noise model's noise, and a grey
control with the colour removed. Three position sets: stillD's own (the median of its 30 groups: members at
(0.011, -0.959), (1.092, -0.840), (1.162, 0.215)) and the review's two. 54 member placements. Ignored test
`review2::integ_stilld_plant` (needs the RAWs; the command is in its comment), release, exit 0. Lines in
`integration/round-3/plant-lines.txt`, summary in `plant-summary.txt` (MEASURED):

| Plant | Member, axis | Engine (`pixel_shift_windows::measure`): mean error, largest, within 2 sigma | Calibration before (`group_placement_in`): mean error, largest, within 2 stated |
| --- | --- | --- | --- |
| colour | 2 x / y | +0.0003, 0.0012, 9 of 9 / -0.0004, 0.0023, 6 of 9 | -0.0033, 0.0043, 2 of 9 / +0.0050, 0.0114, 3 of 9 |
| colour | 3 x / y | +0.0005, 0.0009, 9 of 9 / -0.0001, 0.0006, 9 of 9 | **-0.0112, 0.0152, 0 of 9** / -0.0048, 0.0120, 5 of 9 |
| colour | 4 x / y | -0.0002, 0.0010, 9 of 9 / -0.0000, 0.0005, 9 of 9 | **-0.0071, 0.0091, 0 of 9** / -0.0021, 0.0045, 6 of 9 |
| grey | 2 x / y | +0.0001, 0.0004, 9 of 9 / -0.0004, 0.0015, 9 of 9 | -0.0000, 0.0009, 9 of 9 / +0.0011, 0.0053, 6 of 9 |
| grey | 3 x / y | -0.0006, 0.0008, 9 of 9 / -0.0002, 0.0021, 6 of 9 | -0.0011, 0.0049, 3 of 9 / -0.0029, 0.0075, 3 of 9 |
| grey | 4 x / y | -0.0001, 0.0014, 7 of 9 / -0.0002, 0.0014, 9 of 9 | +0.0017, 0.0040, 5 of 9 / +0.0011, 0.0042, 0 of 9 |

- **The engine returns the truth within its stated error**: largest error 0.0023 photosite on every plant, 101 of
  108 axis values within two sigmas, all within three (VERIFIED, asserted).
- **The calibration's fit is biased by lateral colour on the members displaced by an odd number of photosites
  in x**: with the frame's colour, members 3 and 4 read low across by 0.007 to 0.015 (0.009 at stillD's own
  positions), outside twice its stated error on 18 of 18; with the colour removed that bias goes (members 3, 4 x
  within 0.005). The direction is the real disagreement's (the calibration read lower than the engine on stillD,
  by 0.02). The size is about half of it: the plant's colour detail is softer than the real frame's (bilinear
  demosaic and a 0.7 photosite blur), the same shortfall the p4a review reported for its plants (up to 0.015 of
  the 0.01 to 0.055 seen on real groups).
- **The calibration's stated errors were statistical only** (the spread over its windows over the square root of
  their count, 0.001 to 0.004): they did not cover this bias, which is several times larger.

So the patch is committed: `stillness::group_placement` calls the engine's `pixel_shift_windows::measure` for a
four-shot group (the plan's settings; level floor from the camera profile's noise model, else 40 DN); a
member's position is reported whether or not the engine accepts it for the exact assembly (`MemberPlacement`
gains `sigma`, `accepted`, `reason`); the old fit stays for other member counts and as the test's control
(`group_placement_in`). The plant is the test (`integ_stilld_plant`, ignored: it needs the RAWs): the engine
within three sigmas (or 0.003), the calibration's placement equal to the engine's, and the control that the
old fit reads member 3 low with colour and not without. On stillD itself (above, part 1): member offsets move
by up to 0.03 photosite; the readings built on them barely (past a quarter 60 % -> 57 %, past half 7 % -> 7 %).
`strehl stillness` tests: 38 passed; clippy and fmt of the CLI unchanged from the base line.

The plants explain about half of the 0.02 seen on stillD (0.009 at stillD's own positions, up to 0.015); the
rest is unexplained.

## Round 3, the last merge: `impl/p4b` at 049163938 (c5b715cb6)

The colour scales travel with the frame's group; the process-wide map is gone; exact plans are per run. The
lane's tests (frame 0) are taken as they are and this lane's renumbering (a6fb69c7e) is dropped, at the root's
request. MEASURED on c5b715cb6:

- Renders (release `strehl-r6.exe` `a144af52...`): every switch off `8a3fde3a...` on the GPU and the CPU fold;
  `exact` `1d26361e...` on both. VERIFIED, unchanged.
- Desktop suite: 1797 passed, exit 0. Clippy and fmt: the base line's.
- **CLI suite: not yet the base line.** `m194c ... independent_actual_writer_layout_and_power` failed in 4 of 4
  full runs (the round's run and three `--lib --bins` runs under the GPU lock), `m194d ...
  independent_candidate_layout_and_source_power` in 2 of 3; byte-freeze passed. Diagnostic (not committed): the
  same tree with the exact tests moved off frame index 0 (`1 << 20`) gives the base line's 13 and no other in 2 of
  2 runs. So state keyed by frame index still outlives a test's run in one process. Candidates, from the code and
  not tested: `measured_assembly`'s N11 scale map (`record_scale`, process-wide by frame index), `demoted_noise`'s
  fold map (`record_folded`), and `pixel_shift_cmd`'s process-wide `measured_groups` cache. For the p4b lane.

### Open list (noted by the p4b lane, not fixed here)

- **N11's per-frame scale** (`measured_assembly::record_scale` / `recorded_scale`, keyed by frame index,
  process-wide, read only under `STREHL_PIXEL_SHIFT_ASSEMBLY=measured`) has the pattern the colour scales had.
- **The stillness line reads every group the process measured**, not the run's.
- **Does a shipped path run two stacks in one process? No** (VERIFIED by reading): the CLI's `stack` renders once
  per process; the desktop runs each render as its own child process (`engine.rs`: "invokes it in an owned child
  process"; `jobs.rs` spawns `stack`); `strehl follow` starts its closing stack as a child process. The only path
  that renders several stacks in one process is `strehl session` (`session_cmd`, behind the `multi-stack`
  feature, not in default builds). The test process is the other place it shows.

### The frame-keyed state, closed (`impl/p4b` at 7d72cc605, merge 121e9313a)

The leftover was the older refused-group rebuild's scale map (`measured_assembly::record_scale` /
`recorded_scale`, process-wide, keyed by frame index); the scale now travels on the parked group
(`StackGroups::n11_scales`). MEASURED on 121e9313a, p4b's tests on frame 0: CLI `--lib --bins` 598 passed, the base
line's 13 failed, no other (one run under the GPU lock; the lane reports four). Earlier in this round: `impl/ctl` at
2c28b944e (merge 13b85b432): desktop suite 1802 passed.

Open list, from the p4b lane, left unchanged: `demoted_noise::folded` is keyed by frame index and never cleared,
written only with `STREHL_DEMOTED_MEMBERS=fold` (off by default); `pixel_shift_cmd`'s `measured_groups` and
`pixel_shift_offsets`' `windowed` are never cleared but keyed by member files. No shipped path renders two stacks
in one process (above).

## Round 3, the last merges and the final checks

| Merge commit | Branch, head | Conflicts |
| --- | --- | --- |
| 6b522470b | `impl/ctl` 30dce1533 (the audit) | none; desktop 1804 passed |
| dedcd26e5 | `impl/c8c` f37f66222 (the hold measurement held first; the record's final name; the reminder) | none in text. The control lane's operations meet held first: the operations are unchanged (they press the button's own code); the agent test and `stopping_cancels_the_probe_it_asked_for` now expect the `ask` hold asked for by hand after Start, Done, then the held phase's probe; `ctl/e2e-ctl.py` waits for `by_hand`, sends `done`, expects the held phase: against the demo host exit 0, 26 of 26 checks (`integration/round-3/e2e-ctl-result.json`) |
| b00f14432 | `impl/ctl` 85a0acbd5 (the raw command refuses the hold runner's messages) | none; desktop 1809 passed |
| 951ef6072 | `impl/p4c` 3c23a275b (one count of four-shot groups) | `StackGroups` gains p4b's `n11_scales` and p4c's `said`: both kept |

### The final checks on 951ef6072 (MEASURED; lists in `integration/final-lists/`)

| Check | Result |
| --- | --- |
| CLI `--lib --bins --tests` (p4b's tests on frame 0) | **pass**: 606 passed, the base line's 13 failed, no other; byte-freeze 5 passed |
| CLI `--doc`, every target | the base line's failure and example error |
| desktop suite | **pass**: 1811 passed |
| host, default features | **pass**: 181 passed |
| host, `--no-default-features` | **pass**: 181 passed on a rerun; the first run failed only `hold::tests::the_desktop_releases_a_hold_its_host_no_longer_asks_for` (4.28 s against a 4 s wall-clock limit), which passed alone three times: the load-sensitive test named in part 1 |
| core / raw / edit / gpu tests | **pass**: 1116 / 56 / 222 / 7 |
| clippy | **pass**: the base line's (core 44, cli 32; the rest clean) |
| fmt | **pass**: the base line's files (less `survey-cmd.rs`) |
| off-is-identical, `strehl-r8.exe` `37607b98...` | **pass**: `8a3fde3a...` GPU and CPU fold |
| `exact` | **pass**: `1d26361e...` GPU and CPU fold |
| Pi build (Windows, `--no-default-features --bins`) and the Linux cross-build (the deploy's command) | **pass**: exit 0, no warning; `strehl-capture-headless` `30336988...` |

The capture folder's listing was unchanged by every render. No process of mine is left running.

## Closing: the merges after acceptance and the closing checks (2026-12-11)

Merged without cargo (the machine was running timings), in order: `origin/main` 0b0756843 (12da64634),
`impl/rr-final` 0f25865c9 (4cb2a0113), `impl/rig-night` be8bb52d8 (c8f6aa30c), `impl/accept` 5fc9596dd
(d35c07a5d), `impl/pair` 07ddeaac2 (325eed90b), `impl/docs` 4b4efc1b4 (b861f17b8); then `impl/rr-final` at
b70d8e2ec (10f68361e) and `impl/accept` at 14e42d1e5 (5f2e63495). One conflict: `docs/agents/milestone-ledger.md`,
the frontier-impl rows: docs' block kept (all 16 earlier rows and 10 new, every ID present); for the x1 row docs'
DONE state with this branch's "built:" description appended. All 21 Markdown files that came in end with exactly
one newline; two files over 1 MB came in (`pair/crops/default-far.png` 1.25 MB, `pair/crops/nr-far.png` 1.22 MB).

**Scope, VERIFIED by the diff stat.** `git diff --stat 80907831b..5f2e63495 -- crates tools scripts`: only
`strehl-capture` (`hold.rs`, `hold-tests.rs`) and `strehl-ui` (`agent-interface.rs`, `capture-hold-measure.rs`
and its tests): the three rr-final fixes (9ace379d4, ae710d75a, 51fdee482) and the tests-only 010452a63
(`git diff --stat b861f17b8..HEAD -- crates tools scripts`: `hold-tests.rs` only). The checks are scoped to those
two crates, plus one render tying the engine to this head.

**Head 5f2e63495. Results (MEASURED; `--locked`, no `-q`, exit codes before any filter, "Compiling" or
"Checking" seen in each):**

| Check | Exit | Result |
| --- | --- | --- |
| `cargo test -p strehl-capture` | 0 | 184 passed (181 at 80907831b; +3 from the fixes) |
| `cargo test -p strehl-capture --no-default-features` | 0 | 184 passed |
| `cargo test -p strehl-ui` (under the GPU lock) | 0 | 1813 passed, 58 ignored (1811 at 80907831b) |
| clippy `-D warnings` strehl-capture, both feature sets; strehl-ui | 0, 0, 0 | clean (the base line's) |
| `cargo fmt --check` strehl-capture, strehl-ui | 0, 0 | clean |
| the Pi configuration (`--no-default-features --bins`, Windows) | 0 | no warning |
| the Linux cross-build (the deploy's command) | 0 | no warning; `strehl-capture-headless` `bf3c2fb1...`, `strehl-sony-ptp` `cdafa908...` |
| the product stack at defaults, GPU fold, fresh cache (release `strehl.exe` `7ebdb51c...`) | 0 | master **`8a3fde3a...`**; "gpu fold : ON"; the capture folder's listing unchanged |

## Day 2: the two rig fixes (2026-12-11, afternoon)

| Merge commit | Branch, head | Conflicts |
| --- | --- | --- |
| 7786a6ac9 | `impl/hold-state` 8f697ba89 (rig failure d3; with the review's fix 76ed45c4a) | none |
| 625fc01b4 | `impl/camera-safe` 29246395d (rig failure d2; with `impl/review-camera` to its first review) | `hold.rs`, two hunks: the start-up alert takes hold-state's structure (`Alert::failed`) with camera-safe's words (`restart_alert`); the hold tick runs both hold-state's `confirm_unknown` and camera-safe's power debt. The rest of `hold.rs` merged without conflict; every test function of both lanes is present (`#[test]` names in `strehl-capture`: hold-state 180, camera-safe 198, their union 201, the merge 201, none missing) |

Checks (MEASURED; lean env, `--locked`, exit codes before filters, "Compiling"/"Checking" seen):

| Check | After hold-state (7786a6ac9) | After camera-safe (625fc01b4) |
| --- | --- | --- |
| host tests, default features | 187 passed (lane 187) | **208 passed**: base 184 + hold-state 3 + camera-safe 21, the union |
| host tests, `--no-default-features` | 187 | **208** |
| desktop tests | 1815 passed | **1816 passed**, 58 ignored (the `frame_trace` timing test passed in the run) |
| clippy `-D warnings` host (both), desktop; fmt both | clean | clean |
| the Pi configuration (`--no-default-features --bins`, Windows) | | exit 0, no warning |
| the Linux cross-build (the deploy's command) | | exit 0, no warning |
| the product stack, defaults, GPU fold (release `strehl.exe` `9e6a268c...`, GPU lock) | | master **`8a3fde3a...`**, "gpu fold : ON", the capture folder unchanged |

**Which Pi binaries changed from e74f4a401's** (the closing build: `strehl-capture-headless` `bf3c2fb1...`,
`strehl-sony-ptp` `cdafa908...`): **both**. `strehl-capture-headless` `e75b3918...`: the host's code changed in
both lanes. `strehl-sony-ptp` `fa00af42...`: the bridge is `strehl_capture::ptp::serve()` from the same library,
and camera-safe changed `ptp.rs` (`check_host_ram`, the bridge's own check of its RAM folder, now also run by the
host before it starts the bridge, b0fddeab8). Whether the bridge's own path changed or only the library it links
is not separated here (ARGUED from the diff).

### Camera-safe's last commit (13d818396) and the second review (c93b80307)

Merged: f87ba127e (`impl/camera-safe` at 13d818396: 545366094, the host cuts only what it is answerable for, and
its record), 36fbde28a (`impl/review-camera` at c93b80307, the review's second pass). No conflicts. `git diff
--stat 850be425b..36fbde28a -- crates tools scripts`: `strehl-capture` only (`headless.rs`, `hold.rs`,
`worker.rs`, `power-fixture.rs`, two test files); the desktop and the engine unchanged, so the desktop suite
(1816) and the render (`8a3fde3a...`) of 625fc01b4 stand (VERIFIED by the diff stat). At 36fbde28a (MEASURED):

| Check | Result |
| --- | --- |
| host tests, default features / `--no-default-features` | **210 / 210 passed** (camera-safe alone 207, hold-state alone 187, base 184: the union is 184 + 3 + 23 = 210); `#[test]` names: the union of both lanes 203, the merge 203, none missing |
| clippy `-D warnings` host, both feature sets; fmt | clean |
| the Pi configuration (Windows) | exit 0, no warning |
| the Linux cross-build | exit 0, no warning; `strehl-capture-headless` `27de0035...` (changed again: 545366094 is host code), `strehl-sony-ptp` `fa00af42...` (unchanged from 625fc01b4; changed from e74f4a401's `cdafa908...` by `ptp.rs`'s `check_host_ram`, above) |

### Camera-safe b383f1604 (d52aa046d) and the review's third pass (d0878d38d)

Merged 04a9dd9ae and e75a0adfb, no conflicts; `git diff --stat a25d194d0..e75a0adfb -- crates tools scripts`:
`strehl-capture/src/worker.rs` and its camera-safe tests only. MEASURED at e75a0adfb: host tests **211 / 211**
(default / `--no-default-features`; the lane alone 208, plus hold-state's 3), clippy (both) and fmt clean, the Pi
configuration exit 0 with no warning, the Linux cross-build exit 0 with no warning: `strehl-capture-headless`
`9521f8a7...`, `strehl-sony-ptp` `fa00af42...` (unchanged), in
`target/wsl-cross/aarch64-unknown-linux-gnu/release/` of this worktree.

### The rig re-test's two fixes and the hold reviewer's fix

Merged df5e64da4 (`impl/camera-safe` b6bf79b5d: 7264bca04, the plug-on-by-hand line clears when the plug reads
off), 40620e83e (`impl/hold-state` faa993d55: Release now and Dismiss for a hold whose desktop was lost) and
9f312011b (`impl/review-day2` 7cee34836: a6453a463, a desktop that wakes does not undo another's hold, and the
review). No conflicts (camera-safe touched `worker.rs`, hold-state `hold.rs` and the desktop). Outside
`strehl-capture` and `strehl-ui` only `docs/desktop-control.md` and `scripts/strehl-control.py` changed, so no
render (the engine did not change). MEASURED at 9f312011b:

| Check | Result |
| --- | --- |
| host tests, default features | 214 passed (camera-safe alone 212, hold-state alone 213: the union) |
| host tests, `--no-default-features` | first run 213 passed, 1 failed: `hold::tests::the_desktop_releases_a_hold_its_host_no_longer_asks_for` ("unreachable: 4.05 s" against its 4 s wall-clock limit: the load-sensitive test named before); alone three runs passed (11-12 s); the whole suite twice more: **214 passed** each |
| desktop tests | 1817 passed |
| clippy host (both) and desktop; fmt both | clean |
| the Pi configuration; the Linux cross-build | exit 0, no warning each |
| Pi binaries (`target/wsl-cross/aarch64-unknown-linux-gnu/release/`) | `strehl-capture-headless` `e899e438...`, `strehl-sony-ptp` `fa00af42...` (unchanged) |

## Day 2, closing: what lands on main (2026-12-11)

**Merged today, by round.**
- Morning (the rig's two failures, d3 and d2): `impl/hold-state` 8f697ba89 (7786a6ac9); `impl/camera-safe`
  29246395d (625fc01b4, the `hold.rs` conflict settled as above), then 13d818396 (f87ba127e) and b383f1604
  (04a9dd9ae); the reviews `impl/review-camera` c93b80307 and d0878d38d (36fbde28a, e75a0adfb).
- Afternoon (the rig's re-test of 696f7c774): `impl/camera-safe` b6bf79b5d (df5e64da4), `impl/hold-state`
  faa993d55 (40620e83e), `impl/review-day2` 7cee34836 with the reviewer's fix a6453a463 (9f312011b); record 9b60eddc4.
- Closing (records only, no code): `origin/main` 3436cc2e6; `impl/rig-day2` 636daf3ab (it also edits three of its
  own `rig-night/` scripts); `impl/hold-picture` 7e7716094; `impl/step-gap` 20077dd99; `impl/review-day2`
  f57e2cab0 (its last review text); and, by path from lanes still open (not merged: `impl/restore-bright`,
  `impl/gate-windows`, `impl/matched-fusion`, `impl/hold-state` after faa993d55), the records
  `restore-bright.md` and `restore-bright/`, `reviews/restore-bright.md` and `reviews/restore-bright/`,
  `reviews/gate-windows.md`, `reviews/matched-fusion.md` and `reviews/matched-fusion/` (ce79cf662).
  `impl/review-camera` had nothing new.

**The checks at 9b60eddc4 (code 9f312011b)**, the build installed on the owner's PC and Pi: host tests 214 in both
configurations (the `--no-default-features` run once failed the known wall-clock test
`the_desktop_releases_a_hold_its_host_no_longer_asks_for` at 4.05 s against 4 s, passed alone three times and on
two full reruns), desktop 1817, clippy and fmt clean on both crates, the Pi configuration and the Linux
cross-build without warnings (`strehl-capture-headless` `e899e438...`, `strehl-sony-ptp` `fa00af42...`). The
engine did not change from the round-3 head (master `8a3fde3a...` on the GPU fold at 625fc01b4).

**The rig's result** ([rig-day2.md](rig-day2.md), "Build 9b60eddc4 (code 9f312011b), re-test"): every step passed:
a connect and a four-shot group; the plug-on-by-hand line cleared when the plug read off; a desktop killed
with a hold standing, then **Release now** and **Dismiss** on the lost hold; a 5-plane stack with both holds
applied, settled and released. The build stays installed.

**Confirmations for main (MEASURED on the commit after this section's parent):** `git diff --stat
9b60eddc4..HEAD -- crates tools scripts` is empty: the installed build's code is this head's code; `origin/main`
(3436cc2e6) is an ancestor of the head; every merged Markdown file (14) ends with exactly one newline; 451 files
came in after 9b60eddc4, 14.5 MB in all, one over 1 MB (`hold-picture/crops/overview.png`, 1.18 MB).

## Day 2, evening: the candidate for the next install (2026-12-11)

Not for main until the rig has checked it. Merged on 8eb96da28: `origin/main` b488b85cd (48fe6bc65, records only),
`impl/hold-state` e775511f2 (02dbb41ad: the lane's tail after faa993d55, a woken desktop no longer undoes a
takeover, also across a host restart; "release run", not "released", without a check; holds come off in reverse
order, or the owner is told), `impl/review-day2` 5e3abb4fe (54c350457, the sixth reading), `impl/capture-fixes`
58de44949 (1c2ec60e9: error correction stopped only by a checker silent for 60 s; base groups checked first;
`Holds::admit_start` at Start, retake, pass and schedule) and `impl/review-capture` 9cbc5cd98 (5b61589a1).

**No textual conflict.** Both lanes edit `hold.rs` and `hold-tests.rs`, in different hunks. Where they meet
(DERIVED, read on the merged file): `admit_start` refuses a hold when any alert names it, which is the same
test `begin` applies through `Inner::release_pending`, so hold-state's new alerts (state unknown after a
restart, "may not be as it was" for a hold stacked over an unsettled one) refuse the same start in both places,
with the same words. `admit_start` skips a hold standing and held, which is the same predicate as `begin`'s
`adopt`, so a lost standing hold still held is taken over in both. An unsettled hold (hold-state's new
record) refuses nothing in `begin` (a later hold goes on and is marked stacked), so `admit_start` needs no
change. In `end`, capture-fixes' reset of the kept ticks and hold-state's release order sit in separate
statements. Nothing was edited.

**Tests: the union is present.** Names after `#[test]` (`testnames.py`): strehl-capture 227 (base b488b85cd 207;
hold-state adds 6 and lacks camera-safe's `the_by_hand_line_follows_the_plug`, which it was not based on;
capture-fixes adds 14), strehl-ui 1885, strehl-cli 809, none missing from the union.

Outside `strehl-capture`, `strehl-ui`, scripts and docs only `strehl-cli/src/follow-cmd.rs` changed (the
checker's order, with its tests), so one render on the GPU fold. MEASURED at 5b61589a1:

| Check | Result |
| --- | --- |
| host tests, default / `--no-default-features` | **234 / 234** passed (alone: hold-state 219, capture-fixes 228; union 214 + 6 + 14) |
| desktop tests | **1820** passed (alone 1818 and 1819 on 1817) |
| CLI `follow_cmd::order_tests` | 2 passed |
| clippy host (both) and desktop; fmt both | clean |
| the Pi configuration; the Linux cross-build | exit 0, no warning each |
| Pi binaries (`target/wsl-cross/aarch64-unknown-linux-gnu/release/`) | `strehl-capture-headless` `543d1130...`, `strehl-sony-ptp` `fa00af42...` (unchanged) |
| render, product stack, GPU fold, release `strehl-r9.exe` `1eb0df69...` | master `8a3fde3a...`, capture listing unchanged |

The build output stays in this worktree's `target` for the rig lane.

## Candidate 2 (night of 2026-12-11/12): restore-gear, the short-stack default

Not for main until the rig has checked it. On 64f78fd68 (candidate 1, installed at midnight):
`impl/restore-gear` 785649051 (2c9605a6a), then its docs-only correction 883a319ed (4dd3e2a28) and
`impl/review-gear` ef0028ba8, the reviewer's fourth pass (b5477bb87). The lane carries lane gate-windows
through 3ef3d7d31 (`STREHL_PIXEL_SHIFT_OFFSETS` windows-first, default off) with `impl/review-gate`
1e8219640 already merged, and adds `STREHL_RESTORE_STORED_WHEN_SHORT`, on by default (e2598b0d2).
Nothing newer from `impl/gate-windows` (928dfcf70) is merged. `git diff 2c9605a6a b5477bb87 -- crates` is empty.

**Conflicts.** Two add/add records only: `gate-windows.md` and `reviews/gate-windows.md` were on main as
copies of the lane's own files at ed89edf5c and 14776554e. I took the lane's later versions. The code merged
without conflict. The desktop's Checks words, where the lanes meet (DERIVED, read on the merged files):
- gate-windows (8221a9900) changed the planes-refused words in the health line and the activity status
  ("N refused, rebuilt where the shots can be placed, else one shot").
- capture-fixes' "Error correction off since plane N ..." prefix wraps that same line's text, so both show.
- restore-gear's cutoff check line (4044d051e, 5b14031b0) is in `pipeline.rs` and `run-record.rs`, which
  no other lane touched.

Nothing was edited. The plane view and the rail still say "one shot" and "to come" as before (gate-windows
changed only the Checks line).

**Tests: the union is present** (`testnames.py`, candidate 1 and 883a319ed against b5477bb87), none missing:

| Crate | Union of test names |
| --- | --- |
| strehl-core | 899 |
| strehl-cli | 832 |
| strehl-gpu | 35 |
| strehl-ui | 1887 |
| strehl-capture | 227 |

**Checks** (MEASURED at b5477bb87, code 2c9605a6a, each showing **Compiling** of the edited crates):

| Check | Result |
| --- | --- |
| strehl-core | 1117 passed |
| host, default / `--no-default-features` | 234 / 234 |
| desktop | **1822** (candidate 1 1820, plus restore-gear's 2) |
| strehl-gpu (GPU lock) | 7 passed, 28 ignored |
| strehl-cli `--lib --bins --tests` (GPU lock) | 630 passed, 13 failed: the base line's private-corpus set (gatefloor, m194f, m194g), the same names as `final-lists/tests-cli.txt`; doc 1 failed as in the base line |
| clippy | raw, edit, gpu, capture (both), ui clean; core 44 and cli 32 findings, the base line's lists (`final-lists/`) exactly |
| fmt | edit, gpu, capture, ui clean; core, raw and cli the base line's files |
| the Pi configuration; the Linux cross-build | exit 0, no warning, nothing to compile: `strehl-capture` and what it builds from did not change |
| Pi binaries | `strehl-capture-headless` `543d1130...` and `strehl-sony-ptp` `fa00af42...`, both unchanged from candidate 1: no Pi redeploy |

**Masters** (the packaged `strehl-cli.exe` below; the lane's `render.py` copied to the scratch folder as
`render-gear.py`, writing under `C:\strehl-scratch\impl\integration\c2\out`; a fresh private cache per
render, never the owner's; the GPU lock; every capture listing unchanged; Wow not running; 00:36 to 00:52):

| Stack | Arms | GPU fold | CPU fold |
| --- | --- | --- | --- |
| product | new defaults, nothing set | `8a3fde3a` | `8a3fde3a` |
| butterfly | new defaults, nothing set | `3b5c42fe` | `3b5c42fe` |
| scarab | new defaults, nothing set | `7b7dcaf4` | `7b7dcaf4` |
| B7 | the store `restore-gear/results/round5/store-product-screened.json` copied into the isolated cache, switch unset (on) | `a13e6baf` (log: STORED fit of the product, focus 56 270 against 56 360) | |
| B7 | the same store, `STREHL_RESTORE_STORED_WHEN_SHORT=off` | `03505c09` | |

These are the lane's flip results to the byte.

**The install payload**, kept for the rig lane:
- **Desktop package:** `C:\strehl-scratch\impl\integration\c2\package\`, from `scripts/package-desktop.ps1`
  at 2c9605a6a with `-TargetDirectory` this worktree's `target`. The source snapshot equals the head's
  `crates`. The receipt is `desktop-package.json`.
  - Build `desktop-cff2da3d9855bc28`. The version line of both binaries is
    `strehl 0.1.0-alpha.6 (desktop-cff2da3d9855bc28)`.
  - `Strehl.exe` `1d680d8328a45eae...`, `strehl-cli.exe` `e92c2b6471556585...`.
- **strehl-raw-archive:** `C:\strehl-scratch\impl\integration\c2\strehl-raw-archive.exe` `aab57bf8c58b4620...`,
  built from the package's source with the same build ID.
- **Pi:** `C:\strehl-scratch\impl\wt\integration\target\wsl-cross\aarch64-unknown-linux-gnu\release\`
  (unchanged from candidate 1).

## Candidate 3 (2026-12-12, morning): the hold fix from rig night 3

Not for main until the rig has checked it. On 9796d168d (candidate 2, installed on the PC since 03:15):
`impl/hold-state` 892e2a1fc (99e2f1cf4; it carries the reviewer's bf758514f and f26eb505f) and `impl/review-day2`
9323171f4 (5bc0211a6, the ninth reading). Nothing more from `impl/gate-windows`. Neither merge conflicted (the
lane had merged this branch at 64f78fd68). Outside `strehl-capture` and `strehl-ui` only `docs/pi-capture.md`
changed, so no render and no core or CLI suite.

**Where it meets capture-fixes' `Holds::admit_start`** (DERIVED, read on the merged file): the defect was an
unknown-state notice counted as a release still owed, which blocked every later hold. The lane fixed this in
`Inner::release_pending`: only an alert that is not `unknown` counts. It also made `admit_start` call
`release_pending` instead of its own alert test. So the start check and `begin` now refuse on the same test,
which also includes a hold still failing or retrying. I kept the lane's change and edited nothing.

**Test names present** (`testnames.py`; candidate 2 and 892e2a1fc against 5bc0211a6): strehl-capture 235,
strehl-ui 1888, none missing from the union.

**Checks** (MEASURED at 5bc0211a6, **Compiling** each time):

| Check | Result |
| --- | --- |
| host, default / `--no-default-features` | **242 / 242** (the lane alone 242 / 242) |
| desktop | **1823** (candidate 2 1822; the lane alone 1821) |
| clippy host (both) and desktop; fmt both | clean |
| `hold-state/rule.py` on debug builds of `strehl-capture-headless` and the `hold-fixture` and `hold-desktop-agent` examples | **20 of 20 passed**, exit 0. `two-pcs-kill` ends held and told; every other case ends running. Scratch deleted |
| the Pi configuration | exit 0, no warning. The first attempt failed only at the final copy (`Access is denied`): `rule.py` was running the debug `strehl-capture-headless.exe`. Rerun after it finished |
| the Linux cross-build | exit 0, no warning, **Compiling strehl-capture** |

**The payloads**, kept for the rig lane:
- **Pi:** `C:\strehl-scratch\impl\integration\c3\pi\`, copied from
  `target\wsl-cross\aarch64-unknown-linux-gnu\release\`.
  - `strehl-capture-headless` `2636d0d309ab2edc09f1e599f53adf407c3e4231d03f63daea3b36bf52badd85`
    (candidate 2 `543d1130...`; changed by the hold fix).
  - `strehl-sony-ptp` `fa00af42953cf4ee024e7fd434154712fb8ab5fa6056ea0b91b316a69b944501` (unchanged).
- **Desktop:** `C:\strehl-scratch\impl\integration\c3\package\`, from `scripts/package-desktop.ps1` at
  5bc0211a6 with this worktree's `target`. The source snapshot equals the head's `crates`. The receipt is
  `desktop-package.json`.
  - Build `desktop-5f7425b3e16f974a`. The version line of both binaries is
    `strehl 0.1.0-alpha.6 (desktop-5f7425b3e16f974a)`.
  - `Strehl.exe` `e0b88469beea0a1bfaa90ec3fd0b84411d959915b8925a05753509a8c2d10e40`.
  - `strehl-cli.exe` `1111238779969007d05a91f3c98c0a7fd6a15ff6f46b234fa8d6ce281d165cbb`.
- **strehl-raw-archive:** `C:\strehl-scratch\impl\integration\c3\strehl-raw-archive.exe` `aab57bf8...`,
  the same bytes as candidate 2's.

**Deleted:** candidate 2's payload (`c2\package`, `c2\strehl-raw-archive.exe`; the PC install keeps its own
rollback) and the release `strehl-r9.exe`. Candidate 1 had no separate payload folder. Its Pi binaries were
replaced in `target` by candidate 2's and now candidate 3's, and the Pi keeps its own pre-deploy backups.

## Candidate 4 (2026-12-12, midday): windows-first the default four-shot gate

Not for main until the rig has checked it. On 91344ff1d (candidate 3):
- `impl/gate-windows` 6d62bff77 (86ef3ab75): the flip 47650b6d8 plus one commit to the lane's timing script.
  The lane had merged 91344ff1d, so a fast-forward was possible. I merged with `--no-ff`, as for every lane
  here; it was clean.
- `impl/review-gate` 88481bf50 (634ac8023): the sixth pass, fit to install.
- 6672aff47: the one correction the review asked for in `scripts/check-defaults.py`. Windows-first's note now
  says "On by default since the owner's yes of 2026-12-12" instead of "Owner's yes required before this default
  merges". Nothing else in that script changed.

`git diff 6d62bff77 634ac8023 -- crates scripts docs` is empty: the merged code is the lane's tip.

**Checks** (MEASURED at 6672aff47, **Compiling** of the edited crates):

| Check | Result |
| --- | --- |
| strehl-core | 1117 passed |
| strehl-cli `--lib --bins --tests` (GPU lock) | lib 633 passed, 13 failed (the base line's private-corpus set, the same names as `final-lists/tests-cli.txt`), 30 ignored; the test targets 7 passed (`build-identity-at-start` 1, `byte-freeze` 5, `windows-first-default` 1); doc 1 failed as in the base line |
| strehl-gpu (GPU lock) | 7 passed, 29 ignored. `--ignored`: 27 passed, 2 failed in `group-check-faults` (`idle_slots_are_released_and_rebuilt`, `released_slots_are_rebuilt_with_the_same_result`). That is the known race on the shared idle-release setting; with `--test-threads=1` all 3 passed. All 36 pass |
| host, default / `--no-default-features` | 242 / 242 |
| desktop | 1823 |
| clippy | raw, edit, gpu, capture (both), ui clean; core 44 and cli 32 findings, the base line's lists exactly |
| fmt | edit, gpu, capture, ui clean; core, raw and cli the base line's files |
| the Pi configuration; the Linux cross-build | exit 0, no warning, nothing to compile |
| Pi binaries | `strehl-capture-headless` **`2636d0d3...`** and `strehl-sony-ptp` `fa00af42...`, unchanged from candidate 3. The Pi payload is still `c3\pi\` |

**Masters**:
- Engine: the packaged `strehl-cli.exe` below.
- Script: `render-gear4.py`, the lane restore-gear's `render.py` writing under `C:\strehl-scratch\impl\integration\c4\out`.
- Fresh private cache per render, never the owner's. For B7, a copy of
  `restore-gear/results/round5/store-product-screened.json` was put in the cache.
- GPU lock per render, below-normal priority, quiet flag honoured, every capture listing unchanged.
- 12:14 to 13:07.

| Stack | Default (windows-first, nothing set), GPU / CPU fold | `STREHL_PIXEL_SHIFT_OFFSETS=witness`, GPU / CPU fold |
| --- | --- | --- |
| product | `dbbd6f27` / `dbbd6f27` | `8a3fde3a` / `8a3fde3a` |
| butterfly | `128a5203` / `128a5203` | `3b5c42fe` / `3b5c42fe` |
| scarab | `964ea7c6` / `964ea7c6` | `7b7dcaf4` / `7b7dcaf4` |
| B7, seeded store | `58876af3` / `58876af3` | `a13e6baf` / `a13e6baf` |

Every hash is the lane's re-baselined table ([gate-windows.md](gate-windows.md), "The re-baselined masters"):
the default column is its "after", the `witness` column its "before".

**The desktop payload**, kept for the rig lane: `C:\strehl-scratch\impl\integration\c4\package\`, from
`scripts/package-desktop.ps1` at 6672aff47 with this worktree's `target`. The source snapshot equals the head's
`crates`. The receipt is `desktop-package.json`.
- Build `desktop-abc8fc3650c6e625`. The version line of both binaries is
  `strehl 0.1.0-alpha.6 (desktop-abc8fc3650c6e625)`.
- `Strehl.exe` `a654944188622a720ff033b0c45f09400074c48a60c5d5112f04adba90cbbcc2`.
- `strehl-cli.exe` `9c25caf65bf2df208fbe38e0d71ba06c198cf541783c91497e90fd3bcd0be6c1`.
- `strehl-raw-archive`: `C:\strehl-scratch\impl\integration\c4\strehl-raw-archive.exe` `aab57bf8...`, the same
  bytes as candidates 2 and 3.
- The Pi payload is unchanged: `C:\strehl-scratch\impl\integration\c3\pi\` (not touched).

## Candidate 5 (2026-12-12, afternoon): the frame-blur report behind its switch

Not for main until the rig has checked it. On 5959d2f99 (candidate 4): `impl/frame-blur` 40ad3a92d (9088350b9;
the lane branched from candidate 3) and `impl/review-blur` 4acb6d9f5 (dfbdd19c0, the fifth pass: merge behind
the switch). `STREHL_FOLLOW_SMEAR` is off by default. Neither merge conflicted. The diff reaches `strehl-cli`
and `strehl-ui` only, so no core or GPU suite.

**Where it meets the other lanes** (DERIVED, read on the merged files; nothing edited):
- **The follower** (`follow-cmd.rs`): `check_plane` takes one more argument and measures base groups only.
  The stack's line is written after the loop, which with capture-fixes' base-first passes ends only once
  every group is checked.
- **The desktop's Checks:** gate-windows' "refused" words go into the follower's detail line. Frame-blur's
  words are appended to the summary of a finished follow (`activity.rs`), so both show. In
  `capture-follow.rs` the smear words live on `Progress` and the refused words on `Tally`.
- **The render's report:** the "moved" line is printed after the stillness line in `merge_cmd.rs`, and the
  summary row is added in `pipeline.rs`. Neither touches restore-gear's cutoff check line.
- **Tests:** one name of the lane's base is gone. It is `pixel-shift-offsets.rs::the_switch_parses_and_defaults_to_witness`,
  which candidate 4's flip (47650b6d8) replaced with `..._defaults_to_windows_first`. Every other name of
  both sides is present (strehl-cli 858, strehl-ui 1893).

**Checks** (MEASURED at dfbdd19c0, **Compiling** of the edited crates):

| Check | Result |
| --- | --- |
| strehl-cli `--lib --bins --tests` (GPU lock) | lib **648** passed (candidate 4 633, plus the lane's 15), 13 failed (the base line's set exactly), 31 ignored; the test targets 7 passed; doc 1 failed as in the base line |
| desktop | **1828** (candidate 4 1823, plus 5) |
| host, default / `--no-default-features` | 242 / 242; no hold test timed out |
| clippy | raw, edit, gpu, capture (both), ui clean; core 44 and cli 32 findings, the base line's lists exactly |
| fmt | edit, gpu, capture, ui clean; core, raw and cli the base line's files |
| the Pi configuration; the Linux cross-build | exit 0, no warning, nothing to compile |
| Pi binaries | `strehl-capture-headless` `2636d0d3...`, `strehl-sony-ptp` `fa00af42...`: unchanged; the Pi payload is still `c3\pi\` |

**Off is nothing** (MEASURED with the packaged engine below; `render-gear5.py` and the lane's `r5_replay.py`,
copied to the scratch folder as `replay.py`; isolated caches, the GPU lock, every capture listing unchanged):
- **The four default masters**, switch unset, GPU fold: product `dbbd6f27`, butterfly `128a5203`, scarab
  `964ea7c6`, B7 seeded `58876af3`. All equal candidate 4's.
- **Beetle stack n2** (`C:\strehl-scratch\impl\rig\caps\night3\stack-1797078314399-12054`) replayed through
  `strehl follow` with the switch unset, by candidate 4's engine and by this one. The plane journals (32 lines
  each) are equal line by line once `seconds`, `align_seconds` and `survey_seconds` are masked, with no `smear`
  field. The other 35 files the checker wrote in its cache are identical in name, size and SHA-256. The
  outputs differ only in the scratch path and the timings.
- **Switch on** (`STREHL_FOLLOW_SMEAR=on`), the same stack: 32 groups measured, and the line is
  "Moved while shooting: 29 of 32 planes have a frame smeared along one direction. Fine detail is likely
  reduced." That is the lane's count.

**The desktop payload**, kept for the rig lane: `C:\strehl-scratch\impl\integration\c5\package\`, from
`scripts/package-desktop.ps1` at dfbdd19c0 with this worktree's `target`. The source snapshot equals the head's
`crates`. The receipt is `desktop-package.json`.
- Build `desktop-2293450d9d4ed076`. The version line of both binaries is
  `strehl 0.1.0-alpha.6 (desktop-2293450d9d4ed076)`.
- `Strehl.exe` `18ee44fe28190eb31e4303382ba8bd310f23b74130512a8181826793b8c0646c`.
- `strehl-cli.exe` `48f5f34092be80e97203123774aa54763bdd1b902f9f0b1d0b10687b89c0f99f`.
- `strehl-raw-archive`: `C:\strehl-scratch\impl\integration\c5\strehl-raw-archive.exe` `aab57bf8...`, unchanged.
- `c3` and `c4` are kept as they were.

## Candidate 6 (2026-12-12, evening): the hold rework

Not for main until the rig has checked it. On ea02c5bf1 (candidate 5): `impl/hold-state` 32d3885bb (f7330363e)
and `impl/review-day2` 8b112fe7d (bdfe7f602, the eleventh and twelfth readings: fit for tonight). Neither merge
conflicted. The code diff is `strehl-capture` only: `hold.rs`, `hold-desktop.rs`, `hold-tests.rs`, `worker.rs` and
the `hold-fixture` example.

**Where it meets capture-fixes' `Holds::admit_start`** (DERIVED; the lane's change, nothing edited here): the
tenth reading no longer skips a standing hold in `admit_start`. Every enabled `stop` hold the capture takes is
judged through `Inner::release_pending`, and `begin` confirms a standing hold with its holder. `adopt` now
excludes a lost standing hold (`!a.lost`). So the start check stays at least as strict as `begin`.

**Test names present** (`testnames.py`): strehl-capture 243 (candidate 5 235, the lane 243), none missing.

**Checks** (MEASURED at bdfe7f602, **Compiling** of the edited crates):

| Check | Result |
| --- | --- |
| host, default / `--no-default-features` | **250 / 250** (the lane 250 / 250) |
| desktop (GPU lock) | first run 1827 passed, 1 failed: `frame_trace::tests::a_run_injects_due_events_at_their_targets_and_writes_once` ("the scrub is not due yet", the load-sensitive test named before). Alone three times: passed. The whole suite again: **1828 passed** (candidate 5's count; the lane's 1823 is on its own base) |
| strehl-cli `--lib --bins --tests` (GPU lock) | lib 648 passed, 13 failed (the base line's set exactly), 31 ignored; the test targets 7 passed; doc 1 failed as in the base line |
| strehl-core | 1117 passed |
| clippy | raw, edit, gpu, capture (both), ui clean; core 44 and cli 32 findings, the base line's lists exactly |
| fmt | edit, gpu, capture, ui clean; core, raw and cli the base line's files |
| `hold-state/rule.py`, debug builds of `strehl-capture-headless` and the two examples, demo host, scratch settings | **56 of 56 passed**, exit 0. `two-pcs-kill` (with and without a check) ends held and told; the other 54 end running, 14 of them with a notice. Scratch deleted |
| the Pi configuration; the Linux cross-build | exit 0, no warning, **Compiling strehl-capture** |

**Engine unchanged** (GPU fold only, one render at a time, a fresh private cache, the packaged engine below,
`render-gear6.py`): the product stack, default `dbbd6f27`, `STREHL_PIXEL_SHIFT_OFFSETS=witness` `8a3fde3a`. Both
equal candidate 5's. No CPU-fold render was run.

**The payloads**, kept for the rig lane (not installed):
- **Pi:** `C:\strehl-scratch\impl\integration\c6\pi\`, with its hashes in `SHA256SUMS.txt`.
  - `strehl-capture-headless` `bc2e51174cfc82801a1f6452e90820bab58ea5f6603ff8602d63e7c33b6e0e4d`. This
    **changed** from candidate 3's `2636d0d309ab...`, through the hold rework.
  - `strehl-sony-ptp` (the bridge) `fa00af42953cf4ee024e7fd434154712fb8ab5fa6056ea0b91b316a69b944501`,
    unchanged.
  - `deploy\` copies of `tools/sony-control/deploy-pi.py`, `pi-install.py` and `systemd/` (the hold watchdog
    units), unchanged since 2cf65a3bc. Install with `python deploy\deploy-pi.py HOST install <c6\pi>`.
- **Desktop:** `C:\strehl-scratch\impl\integration\c6\package\`, from `scripts/package-desktop.ps1` at bdfe7f602
  with this worktree's `target`. The source snapshot equals the head's `crates`. The receipt is
  `desktop-package.json`.
  - Build **`desktop-0b994cbae959d072`**. The version line of both binaries is
    `strehl 0.1.0-alpha.6 (desktop-0b994cbae959d072)`.
  - `Strehl.exe` `c541c2160a0e6c7ac4f0a3760219ff5e9c5a9d521fc4ce347fdbd1544b43fd3c`.
  - `strehl-cli.exe` `85f12bc649e6ded7a516c51d1c923230ff15f3d675e734421a63dcac5b689ad5`.
  - `strehl-raw-archive`: `C:\strehl-scratch\impl\integration\c6\strehl-raw-archive.exe` `aab57bf8...`,
    unchanged.

## Candidate 7 (2026-12-12, night): the hold rework's twelfth reading

Not for main until the rig has checked it. On af36fbc88 (candidate 6, pushed):
- `impl/hold-state` at exactly ef3d8a050 (27e2c9227), not the branch tip.
- `impl/review-day2` 79205455e (3d9a3d5e2): the reviewer's record and two small host fixes in `hold.rs`, with
  tests.
- `impl/review-day2` 131763f3a (4b0a09596): the thirteenth reading, review records only.

No merge conflicted; nothing was edited. `git diff --stat af36fbc88..HEAD` touches only
`crates/strehl-capture` (`hold.rs`, `hold-desktop.rs`, `hold-tests.rs`, `web/app.js`), `crates/strehl-ui`
(`capture-holds.rs` and its tests, `run-events.rs`) and `experiments/`. So, as the root asked, **no core or CLI
suite and no render**: the engine did not change.

**Checks** (MEASURED at 3d9a3d5e2; 4b0a09596 adds no code, **Compiling** of the edited crates):

| Check | Result |
| --- | --- |
| host, `--no-default-features` | **254** passed (the reviewer 254) |
| host, default | first run 253 passed, 1 failed: `worker::program_tests::a_lower_bound_age_is_not_held`, its 1.5 s wall-clock limit under load (a 2026-12-07 test this round did not touch). Alone three times: passed (0.4 s). The whole suite again: **254 passed**. `hold::tests::a_stalled_holder_is_told_truly` passed in all three suite runs |
| desktop (GPU lock) | **1829** passed |
| clippy host (both) and desktop; fmt both | clean |
| `hold-state/rule.py`, debug builds of `strehl-capture-headless` and the two examples, scratch settings | **56 of 56 passed**, exit 0. `two-pcs-kill` (with and without a check) ends held and told; the other 54 end running, 13 of them with a notice. The run shared the PC with the package build and with the hold lane's own rule run. Scratch deleted |
| the Pi configuration; the Linux cross-build | exit 0, no warning, **Compiling strehl-capture** |

**The payloads**, kept for the rig lane (not installed). They were built at 3d9a3d5e2; 4b0a09596 changes no code.
- **Pi:** `C:\strehl-scratch\impl\integration\c7\pi\`, with its hashes in `SHA256SUMS.txt`.
  - `strehl-capture-headless` `dd3dceab09f3790f4d462149e428a54e2ac98aa252ed205660fc4e6e298286f7`. This
    **changed** from candidate 6's `bc2e5117...`.
  - `strehl-sony-ptp` (the bridge) `fa00af42953cf4ee024e7fd434154712fb8ab5fa6056ea0b91b316a69b944501`,
    unchanged.
  - `deploy\` holds `deploy-pi.py`, `pi-install.py` and `systemd/`, unchanged since candidate 6.
- **Desktop:** `C:\strehl-scratch\impl\integration\c7\package\`, from `scripts/package-desktop.ps1` with this
  worktree's `target`. The source snapshot equals the head's `crates`. The receipt is `desktop-package.json`.
  - Build **`desktop-fcd97557e3ccd700`**. The version line of both binaries is
    `strehl 0.1.0-alpha.6 (desktop-fcd97557e3ccd700)`.
  - `Strehl.exe` `0ca9c8cfa6ce96c458beb7dd5016e1ae03189ea3625a6af765cbe2fb589e67ba`.
  - `strehl-cli.exe` `a25a492891da8aee08861d8a84d606359cd70828ad2a6f986f0621771f04d2ed`.
  - `strehl-raw-archive`: `C:\strehl-scratch\impl\integration\c7\strehl-raw-archive.exe` `aab57bf8...`,
    unchanged.

## Candidate 7 for main (2026-12-13)

Candidate 7 (2be42c75f) is installed on the Pi and the PC and passed the rig's checks. These merges bring records only:
- `main` 329bda483 (9a548cd92): briefs and ledger rows (`experiments/`, `docs/agents/milestone-ledger.md`).
- `impl/rig-day2` 2f0375b28 (e0bb8d490): `rig-night3`, `rig-day3`, `rig-night4`. All 65 files are under
  `experiments/frontier-impl-2026-12-10/`.
- `impl/gate-windows` 6b93fa99a (809d464c9): the owner's pictures, B5 and B6 as shipped against round 3. All 9
  files are under `experiments/frontier-impl-2026-12-10/`.

Already in the head, so nothing to merge: `impl/review-blur` 4acb6d9f5, `impl/review-gate` 88481bf50 and
`impl/review-gear` 327727684.

**Left out:** `impl/restore-gear` a9954a254. Round 7 changes code: c184ffb1d adds an experiment arm
`STREHL_RESTORE_JOINT_CHANNELS`, default off, in `merge_cmd/optical-restore.rs` (+33/-2) and
`merge_cmd/restore-gear.rs` (+76), and 13 lines in `scripts/check-defaults.py`. The root decides on it.

**No rebuild and no suites:** `git diff --stat 2be42c75f..HEAD -- crates` is empty, so the code is the code of
the installed candidate. Outside `experiments/` only `docs/agents/milestone-ledger.md` changed (+4, from main).

**Doc checks** on the 79 files the merges brought: no merge markers, and every Markdown file (8) ends with
exactly one newline.

## Candidate 8 (2026-12-13): the hold rework at b14a5c479 and frame-blur rounds 9 to 13 (payloads held)

These merges were made on `impl/integration`, fast-forwarded to main be54380fd, in this order. None conflicted and nothing was edited:
- `impl/hold-state` b14a5c479 (8b6ccf967; code head 0eb8f937c, with `impl/review-day2` to 542854f66).
- `impl/frame-blur` 53b14a481 (ee2341eab).
- `impl/review-day2` 2ad2b2d7f (c09a646bb).
- `impl/review-blur` 256f4b936 (257030257).
- `impl/review-day2` 339515344 (5858b4e8e, records only).

The code against be54380fd:
- **hold-state:** `strehl-capture` (`hold*.rs`, `worker.rs`, `web/app.js`, the fixture), `strehl-ui`
  (`capture-holds*`, `run-events*`) and `tools/sony-control/pi-install.py` with `test-pi-install-holds.py`.
- **frame-blur:** `strehl-cli` (`follow-cmd.rs`, `follow-smear*.rs`) and `strehl-ui` (`capture-checks*`,
  `capture-follow.rs`, `app.rs`, `jobs.rs`, `main.rs`, `run-record-tests.rs`).

No file is touched by both lanes. `strehl-core` is not touched, so no core suite.

**Test names** (`testnames.py`, against be54380fd and both lanes). Every name is present except six that a lane
removed on purpose:
- The hold lane removed `a_hold_whose_check_did_not_answer_is_not_called_held`.
- Frame-blur reworked three `capture-follow.rs` desktop tests and `the_stack_speaks_only_over_sixteen_planes_and_half_flagged`.
- `the_switch_parses_and_defaults_to_witness` is only on the hold lane's older base; candidate 4's flip replaced it.

**Checks** (MEASURED at 257030257, the code of 5858b4e8e). Load: the hold reviewer's suites and the picture
lanes' builds ran alongside; the CPU read 94 % at one point.

| Check | Result |
| --- | --- |
| host, `--no-default-features` | **264** |
| host, default | three full runs: 263 (`a_stalled_holder_is_told_truly` failed), 263 (`a_hold_whose_check_did_not_answer_is_held_again`, 10.3 s), 262 (that one and `the_desktop_releases_a_hold_its_host_no_longer_asks_for`, CPU 94 %). Each passed alone every time: 5 of 5, 5 of 5, 3 of 3 and 3 of 3 |
| desktop (GPU lock) | **1835**: candidate 7's 1829, plus 3 from the hold lane, plus frame-blur's 6 new, minus the 3 it replaced |
| strehl-cli `--lib --bins --tests` (GPU lock) | lib **657** passed, 13 failed (the base line's set exactly), 31 ignored; the test targets 7 passed; doc 1 failed as in the base line |
| clippy | raw, edit, gpu, capture (both), ui clean; core 44 and cli 32 findings, the base line's lists exactly |
| fmt | edit, gpu, capture, ui clean; core, raw and cli the base line's files |
| `hold-state/rule.py` | **62 of 62**, exit 0. `two-pcs-kill` (both) ends held and told |
| `tools/sony-control/test-pi-install-holds.py` | 5 tests OK |
| `scripts/check-defaults.py` | exit 1 as on main. Main's own tree, run the same way, has 30 undeclared switches; this one has 31. The new one is `STREHL_CAPTURE_CHECKS` (frame-blur round 10, `follow-smear.rs` `LIBRARY_ENV`) |

**Smoke masters** (release `strehl` built at 5858b4e8e, `0.1.0-alpha.6 (5858b4e8e644)`, sha256 `a9acfd4e...`;
`render-gear8.py`; a fresh private cache; GPU fold; the GPU lock; 37 and 41 GB of free memory at the start):
- `STREHL_FOLLOW_SMEAR` unset, default: `dbbd6f27`.
- With `STREHL_PIXEL_SHIFT_OFFSETS=witness`: `8a3fde3a`.

Both equal candidate 7's. Neither render log has a "moved" line.

**Checker replays** (`replay.py`, isolated caches, the GPU lock, the capture listings unchanged):
- **C7** (`night4\stack-1797160264562-33580`, still, 8 planes), switch on: silent. The line was "nothing to
  report (fewer than 8 judged four-shot planes; under one member in 4 smeared below 16 planes; under half the
  planes from 16; a smear alike in every frame is not seen)".
- **F-on 2** (`night4\stack-1797164725806-33580`, furnace on, 24 planes), switch on: "Moved while shooting: 20
  of 24 planes have a frame smeared along one direction. Fine detail is likely reduced." That is the lane's
  "20 of 24".
- **F-on 2, switch unset**, by this engine and by candidate 7's:
  - no "moved" line and no `smear` field;
  - the plane journals (24 lines) are equal once the timing fields are masked;
  - the other 26 cache files are identical in name, size and SHA-256.

The Pi and desktop payloads are not built yet, as the root asked.

### Candidate 8 at the hold lane's final head: payloads (2026-12-13)

These merges sit on f5a934219: `impl/hold-state` ba9b7af95 (4671ceb23; product change 576b37ee2 in `hold.rs`, plus
tests, the fixture and the record) and `impl/review-day2` 77c3147b0 (cf11531fb, records only: the hold review's
final verdict, fit to install). Neither conflicted. The payloads were built at cf11531fb, whose code is the code
of 4671ceb23.

**Checks** (MEASURED at 4671ceb23; the hold reviewer's and the picture lanes' work ran alongside, and so did the
package build):

| Check | Result |
| --- | --- |
| host, default | **266** passed |
| host, `--no-default-features` | The first run did not build: `Access is denied` on `examples\hold-desktop-agent.exe`, which `rule.py` was running. Two runs after the rule: 265 passed, 1 failed, `the_desktop_releases_a_hold_its_host_no_longer_asks_for` ("unreachable: 4.54 s", then 4.12 s, against its 4 s bound). Alone it passed 3 of 3. This is the load-sensitive test the root named |
| desktop (GPU lock) | first run 1834 passed, 1 failed: `frame_trace::...writes_once` (the package build ran alongside). Alone it passed 3 of 3. The whole suite again: **1835** |
| clippy host (both) and desktop; fmt both | clean |
| `hold-state/rule.py` | **62 of 62**, exit 0; `two-pcs-kill` (both) ends held and told |
| the Pi configuration; the Linux cross-build | exit 0, no warning, **Compiling strehl-capture** |
| `scripts/check-defaults.py` | not rerun. The one more undeclared switch, `STREHL_CAPTURE_CHECKS`, is recorded above |

**Masters from the packaged `strehl-cli.exe`** (GPU fold, `STREHL_FOLLOW_SMEAR` unset, a fresh private cache, the
GPU lock, 40 GB of free memory at the start): default `dbbd6f27`, `STREHL_PIXEL_SHIFT_OFFSETS=witness`
`8a3fde3a`. Neither log has a "moved" line.

**The payloads**, kept for the rig lane (not installed):
- **Pi:** `C:\strehl-scratch\impl\integration\c8\pi\`, with its hashes in `SHA256SUMS.txt`.
  - `strehl-capture-headless` `bc2bffff56ac52845ea972e5e9daf0bba8c5ae0b48667030b927d80e17f86daf`. This
    **changed** from candidate 7's `dd3dceab...`.
  - `strehl-sony-ptp` (the bridge) `fa00af42953cf4ee024e7fd434154712fb8ab5fa6056ea0b91b316a69b944501`,
    unchanged.
  - `deploy\` holds `deploy-pi.py`, `pi-install.py` and `systemd/`.
- **What differs in the install:** `pi-install.py` changed (`e2a14bc4...`, was `9dafd7b3...`). The deploy now
  refuses while any hold may be on: held, releasing, failing, unknown, or a stand being applied. Before, it
  refused only while any active hold record existed, and the refusal now names the holds. The command is
  unchanged: `python deploy\deploy-pi.py HOST install <c8\pi>`. `deploy-pi.py` and the units are unchanged.
- **Desktop:** `C:\strehl-scratch\impl\integration\c8\package\`, from `scripts/package-desktop.ps1` at cf11531fb.
  The source snapshot equals the head's `crates`. The receipt is `desktop-package.json`.
  - Build **`desktop-969ad5691e3f69f9`**. The version line of both binaries is
    `strehl 0.1.0-alpha.6 (desktop-969ad5691e3f69f9)`.
  - `Strehl.exe` `0a17e2996caac3fff447aa525831886b9e7d356f2f5019b78619bb9a64bbc14d`.
  - `strehl-cli.exe` `c1289bd1d017cfa539e8b3502ce682f616fc7d39103080da9fbe36c13b53897c`.
  - `strehl-raw-archive`: `C:\strehl-scratch\impl\integration\c8\strehl-raw-archive.exe` `aab57bf8...`,
    unchanged.

## Candidate 9 (2026-12-13, evening): candidate 8 and the restoration's member-1 fallback

On bacaf2e9c (candidate 8): `impl/restore-plan` d3fc5c885 (edbbf5f41; code 741fca247) and its review
`impl/review-plan` 2cf52b74d (0c7610aa3: fit to install as part of candidate 9). `impl/review-day2` 77c3147b0 was
already in. Neither merge conflicted. `git diff --stat bacaf2e9c..HEAD` outside `experiments/`:
- `crates/strehl-cli/src/merge_cmd/optical-restore.rs` (+203/-6): `STREHL_RESTORE_MEMBER_FALLBACK`, on by
  default, where `off` is candidate 8.
- `scripts/check-defaults.py` (+14): its declaration.
- `docs/agents/milestone-ledger.md` (+5).

`strehl-capture`, `strehl-ui` and `tools/` are untouched, so their suites were not rerun.

**Checks** (MEASURED at 0c7610aa3, after the quiet window):
- **strehl-cli `--lib --bins --tests`** (GPU lock): lib **659** passed, 13 failed (the base line's set
  exactly), 31 ignored. That is candidate 8's 657 plus the lane's 2. The lane's 650 is on its own base, without
  frame-blur's rounds 9 to 13. The test targets passed 7, and doc failed 1 as in the base line.
- **clippy and fmt** on strehl-cli: 32 findings, the base line's list exactly; fmt shows the base line's files.
- **`scripts/check-defaults.py`**: exit 1 as on main. 31 undeclared, the same as candidate 8, because
  `STREHL_RESTORE_MEMBER_FALLBACK` is declared.
- **Pi:** the Linux cross-build had nothing to compile and no warning. `strehl-capture-headless` is still
  `bc2bffff56ac...` and the bridge `fa00af42953c...`, so **candidate 8's Pi payload (`c8\pi\`) serves for both**.

**Masters from the packaged `strehl-cli.exe` below** (GPU fold, one render at a time, a fresh private cache each,
39 to 41 GB of free memory before each, `STREHL_FOLLOW_SMEAR` unset; no log has a "moved" line):
- product, default: `dbbd6f27`;
- product, `STREHL_PIXEL_SHIFT_OFFSETS=witness`: `8a3fde3a`;
- E1 (`D:\StrehlCaptures\stack-1796817766087-6379`), default: **`dcc1f031`**. The log reads "only 0 cool in
  member 1, fewer than the 8 the cutoff fit needs, and 83 in the merged planes: judged on the merged planes
  instead";
- E1 with `STREHL_RESTORE_MEMBER_FALLBACK=off`: **`8cb6bcf1`**.

All four are as expected.

**The desktop payload**, kept for the rig lane: `C:\strehl-scratch\impl\integration\c9\package\`, from
`scripts/package-desktop.ps1` at 0c7610aa3. The source snapshot equals the head's `crates`. The receipt is
`desktop-package.json`.
- Build **`desktop-95725114ca9a2236`**. The version line of both binaries is
  `strehl 0.1.0-alpha.6 (desktop-95725114ca9a2236)`.
- `Strehl.exe` `d0be5797989c112f56e9978968f4177f9d51202ce3dda077ebeb8cc2eff46d9e`.
- `strehl-cli.exe` `a8df4c2876281c5066ca4c44d8a8bd4b5ab876a31179456f18f3ee62fd86be43`.
- `strehl-raw-archive`: `C:\strehl-scratch\impl\integration\c9\strehl-raw-archive.exe` `aab57bf8...`, unchanged.
- The Pi payload is `C:\strehl-scratch\impl\integration\c8\pi\`, with the same install step as candidate 8.

## Candidate 10 (2026-12-13, evening): candidate 9 and the dust spot tool

On 0bb0ddede (candidate 9) these merges went in; none conflicted and nothing was edited:
- `impl/spot-tool` b85dd01e8 (7369ff7b0).
- `impl/review-spot` 097794a85 (010b50dab).
- `impl/review-spot` 02a49a935 (d3ac2903f, records only: the last read, fit to install).

The payload was built at d3ac2903f, whose code is the code of 010b50dab. Outside `experiments/`, the change against
0bb0ddede is:
- `crates/strehl-edit`: 6 files (`ground-spots.rs` and its tests, `neighbourhood.rs`, `recipe.rs`, `lib.rs`, the
  `spot-export` example);
- `crates/strehl-ui`: 17 files;
- `scripts/strehl-control.py`, `scripts/check-smoothness.py`, `docs/desktop-control.md` and the ledger.

`strehl-capture`, `strehl-cli`, `strehl-core` and `tools/` are untouched, so no capture suite. `strehl-cli`
depends on `strehl-edit`, though, so the CLI suite was run.

**Where it meets frame-blur and hold-state in `strehl-ui`:** the spot tool edits `app.rs`, `jobs.rs` and
`main.rs`, which frame-blur also touched, in other hunks. It edits no hold file. Every test name of both sides is
present except frame-blur's three replaced `capture-follow.rs` tests, which were still on the spot lane's base.

**Checks** (MEASURED at 010b50dab, **Compiling** each crate):

| Check | Result |
| --- | --- |
| strehl-edit | **229** passed, 2 ignored; the library **116**, as the lane says |
| strehl-ui (GPU lock) | **1840**: candidate 9's 1835 plus 5 net (the lane's 1834 is on its own base, before frame-blur's and the hold lane's desktop tests). The viewport test the reviewer saw fail once did not fail |
| strehl-cli `--lib --bins --tests` (GPU lock) | lib 659 passed, 13 failed (the base line's set exactly), 31 ignored; the test targets 7 passed; doc 1 failed as in the base line |
| clippy | raw, edit, gpu, capture (both), ui clean; core 44 and cli 32 findings, the base line's lists exactly |
| fmt | edit, gpu, capture, ui clean; core, raw and cli the base line's files |
| Pi | the cross-build had nothing to compile and no warning. `strehl-capture-headless` is still `bc2bffff56ac...`, so **`c8\pi\` serves** |

**Masters from the packaged `strehl-cli.exe` below** (GPU fold, one at a time, a fresh private cache, 40 GB of
free memory each): product default `dbbd6f27`, `witness` `8a3fde3a`, E1 `dcc1f031`. All as candidate 9.

**Exports without dots, byte-identical to candidate 9's.** `exp.py` in the scratch folder drove each packaged
desktop, candidate 9's and this one, headless:
- Setup: its own scratch `LOCALAPPDATA`, catalog, output folder and dead-end `--capture-settings`, and a fresh
  copy of the owner's run `strehl-1796517716087-30520-0` with his edits (read only at the source, no dots).
- Exports through the control interface: JPEG, PNG, TIFF, AVIF HDR and AVIF SDR. Then an orderly shutdown,
  with the process checked gone.
- Result: the 5 files are equal by SHA-256 (`c10x/c9/exports.json`, `c10x/c10/exports.json`).
- The run's `result.strehl-edits.json` is the same as the owner's after both sessions.
- Candidate 10 reported `ground_spots` 0 and wrote no `.strehl-ground-spots.json`.

The run copies and the exports were deleted afterwards.

**The desktop payload:** `C:\strehl-scratch\impl\integration\c10\package\`, from `scripts/package-desktop.ps1` at
d3ac2903f. The source snapshot equals the head's `crates`. The receipt is `desktop-package.json`.
- Build **`desktop-4d02a6766be6b4b2`**. The version line of both binaries is
  `strehl 0.1.0-alpha.6 (desktop-4d02a6766be6b4b2)`.
- `Strehl.exe` `04b27bf65330294e349700ddab579ce77027e52064fb254caa326913a176878c`.
- `strehl-cli.exe` `8cb96750786ef8d25b7d2dea003a9e0e4207e281a981defbb4f4627d15f2f9f3`.
- `strehl-raw-archive`: `C:\strehl-scratch\impl\integration\c10\strehl-raw-archive.exe` `aab57bf8...`,
  unchanged.
- The Pi payload is `c8\pi\`, unchanged.

**For the install notes:** cleared dots are stored in `<name>.strehl-ground-spots.json` beside a photograph's
edits, never inside them. So after a rollback an older build keeps every edit, and only the dots are not shown.

## Candidate 11 (2026-12-14): the "Moved while shooting" report on by default (not to be installed yet)

Not to be installed until the owner says yes to the report's default. **With `STREHL_FOLLOW_SMEAR=off` it behaves
as candidate 10:** the checker writes no record, renders print no line, and the masters below are equal.

`impl/integration` was fast-forwarded to main 28e5c599d (candidate 10's code plus records; nothing else was on
it). These merges followed:
- `impl/frame-blur` 752789444 (d6b890b10).
- `impl/review-blur` 4f29d757c (e0e5e40a6).
- The records-only lanes `impl/screen-rest` eca345691 (2cf6cd26b) and `impl/review-screen` 31dfa7a77 (69b7afe17).
- `impl/review-expose` f5dd330a2 (4365eb73c, records only). It met main's copies of three expose-long files:
  - `expose-long.md`: main has the lane's newer copy (c7d1263f7), so I kept it.
  - `reviews/expose-long.md` and its `scripts/render.py`: main held the review's copies at 8c6a7cfa7 and
    d3d418998, so I took the review's newer versions.

**Not merged:**
- `impl/expose-long` feeed50c4, on the root's word.
- `impl/review-expose` abf22d92c: it carries code. Its a7a01174b merges `impl/expose-long` feeed50c4
  (`capture-exposure-rule.rs` +418, its tests +313, `capture-workspace.rs`).

Outside `experiments/`, the change against main is frame-blur's: `strehl-cli` (`follow-cmd.rs`, `follow-smear*.rs`),
`strehl-ui` (`capture-checks*.rs`, `capture-follow.rs`, `jobs.rs`) and `scripts/check-defaults.py`. `strehl-capture`,
`strehl-edit`, `strehl-core` and `tools/` are untouched. So: no capture or edit suite, and the Pi payload stays
`c8\pi\` (`strehl-capture-headless` `bc2bffff56ac...`).

**Checks** (MEASURED at 4365eb73c, **Compiling** of the edited crates):

| Check | Result |
| --- | --- |
| strehl-cli `--lib --bins --tests` (GPU lock) | lib **661** passed (candidate 10's 659 plus the lane's 2: `by_default_only_a_stack_of_sixteen_planes_or_more_speaks`, `the_hold_sentence_names_a_hold_that_was_not_held_and_settled`), 13 failed (the base line's set exactly), 31 ignored; doc 1 failed as in the base line |
| strehl-ui (GPU lock) | **1841** passed, 59 ignored (candidate 10's 1840 and 58). Added: `by_default_only_a_stack_of_sixteen_planes_or_more_speaks`, and `a_render_is_given_the_mode_and_the_library_only_when_not_off`, which replaces `..._the_switch_..._only_when_on`. Also added: `the_checkers_end_timed`, an ignored timing test |
| clippy | raw, edit, gpu, capture (both), ui clean; core 44 and cli 32 findings, the base line's lists exactly |
| fmt | edit, gpu, capture, ui clean; core, raw and cli the base line's files |
| `scripts/check-defaults.py` | exit 1, as on main (main's own tree: 31 undeclared). Here 32. `STREHL_FOLLOW_SMEAR` (default `auto`, from 16 judged planes) and `STREHL_CAPTURE_CHECKS` are now declared and listed, but the timing test adds three undeclared test-only variables: `STREHL_SMEAR_TIMING_RUN`, `_CACHE` and `_STORE` (`capture-checks-tests.rs`) |

**Masters from the packaged `strehl-cli.exe` below** (GPU fold, one at a time, a fresh private cache each, 37 to
39 GB of free memory before each):
- product default `dbbd6f27`;
- product with `witness` `8a3fde3a`;
- E1 `dcc1f031`.

**Night 5** (`c11-night5.py`; `night5\stack-1797245186087-52011` is A1, `night5\stack-1797247975739-52011` is S-on;
read only). For each arm the checker was replayed (`strehl follow`) into a fresh private cache under the GPU lock,
then a render was made with a copy of that cache (`render-gear11.py`, GPU lock, 35 GB free first). Every capture
listing was unchanged.

| Stack | `STREHL_FOLLOW_SMEAR` | Master | Checker's line | Render's line |
| --- | --- | --- | --- | --- |
| A1 | unset | `4a6aeac4` | "nothing to report (fewer than 16 judged four-shot planes, or under half of them ...)" | none |
| A1 | `off` | `4a6aeac4` | none | none |
| A1 | `on` | `4a6aeac4` | "nothing to report (...)" | none |
| S-on | unset | `ea7e9cea` | "Moved while shooting: 14 of 16 planes have a frame smeared along one direction. Fine detail is likely reduced." | the same line |
| S-on | `off` | `ea7e9cea` | none | none |
| S-on | `on` | `ea7e9cea` | the same line | the same line |

**Exports without dots** (`exp.py`, as for candidate 10): the packaged candidates 10 and 11, headless, each on a
fresh scratch copy of the owner's run `strehl-1796517716087-30520-0` (his edits, no dots). JPEG, PNG, TIFF, AVIF HDR
and AVIF SDR are 5 of 5 equal by SHA-256. The edits file is unchanged and no ground-spots file was written. The
copies and exports were deleted.

**Doc checks** on the 6 Markdown files the merges brought: one final newline each, no merge markers.

**The desktop payload:** `C:\strehl-scratch\impl\integration\c11\package\`, from `scripts/package-desktop.ps1` at
4365eb73c. The source snapshot equals the head's `crates`. The receipt is `desktop-package.json`.
- Build **`desktop-364fb3b4180b258b`**. The version line of both binaries is
  `strehl 0.1.0-alpha.6 (desktop-364fb3b4180b258b)`.
- `Strehl.exe` `e8a9674c214e3346369d99fc7af4a22a107f497d243f88a40c16e653fb7ab188`.
- `strehl-cli.exe` `d0608370edd1943630976b0d943ab28fdf73456c3813261fda3a887fcac0052f`.
- `strehl-raw-archive`: unchanged (`c10\strehl-raw-archive.exe`, `aab57bf8...`).
- The Pi payload is `c8\pi\`.

## Candidate 12 (2026-12-14): candidate 11 and the measured step behind `plan.step` (not to be installed yet)

It replaces candidate 11 as the build offered to the owner; candidate 11's package stays as a fallback. It is not
to be installed until the owner says yes.

**What changes for the owner at install:**
- **The "Moved while shooting" report is on by default** from 16 judged planes (candidate 11's change).
  `STREHL_FOLLOW_SMEAR=off` restores candidate 10's behaviour.
- **The desktop's capture minutes are corrected** (plan summary, guide, schedule end). A highlight group now counts
  4.1 s, not 6.0 s, and every group of a ladder is counted. This is not behind a switch.
- `plan.step` (the measured step) is **off by default**. Off, plans and journals are unchanged.

**Merges** on 68eced109:
- main 74aba436b (788a86c77): records, briefs and one ledger row. One conflict, `reviews/expose-long.md`: main
  holds the review's copy merged here at f5dd330a2 plus the delta review (392 lines added), so I took main's.
- `impl/step-thin` e04b70bad (b5ecb2f0e).
- `impl/review-step` 5cc490175 (2672df976): beyond the lane's own commits it merges (to 309ae0d64, contained in
  e04b70bad), it adds three record files only.

`impl/expose-long` and `impl/d6-gainmap` were not merged.

Outside `experiments/`, the change against candidate 11:
- `crates/strehl-capture/src/timing.rs` (ad1ac8d9c, +64: the 4.1 s constant and a test);
- `strehl-ui` (`capture-step-plan*.rs` new, `capture-measure.rs`, `capture-plan*.rs`, `capture-workspace.rs`,
  `capture-station.rs`, `capture-exposure-rule-tests.rs`);
- the ledger.

**The Pi:**
- **Call graph** (DERIVED): `strehl_capture::timing::highlight_group` is called only from `strehl-ui`
  (`capture-plan.rs`, `capture-step-plan.rs`, and a test). In `strehl-capture`, `worker.rs` has its own private
  `highlight_group`, a different function. No host or bridge code calls the changed one.
- **Binaries** (MEASURED): the Linux cross-build compiled `strehl-capture`, exit 0, no warning.
  `strehl-capture-headless` is `bc2bffff56ac52845ea972e5e9daf0bba8c5ae0b48667030b927d80e17f86daf` and
  `strehl-sony-ptp` is `fa00af42...`, **byte-identical to `c8\pi\`**. So no Pi redeploy; `c8\pi\` serves and
  there is no `c12\pi\`.

**Checks** (MEASURED at 2672df976, **Compiling** of the edited crates):

| Check | Result |
| --- | --- |
| host, default | first run 266 passed, 1 failed: `a_living_holder_with_a_slow_check_is_not_taken_as_lost` (6.74 s against its bound, under load). Alone it passed 3 of 3. The whole suite again: **267** passed (candidate 11's 266 plus the lane's `a_whole_capture_is_modelled_within_ten_percent_of_its_journal`) |
| host, `--no-default-features` | **267**. The first attempt did not build: `Access is denied` on `examples\hold-fixture.exe`, because an orphaned `hold-fixture.exe check` was left by the first default run's failed test (its parent test process was gone). I stopped it (my own test's child), and the run then built and passed |
| desktop (GPU lock) | **1854** passed, 59 ignored: candidate 11's 1841 plus the lane's 13 new tests, none removed |
| strehl-cli (GPU lock) | lib **661** passed, 13 failed (the base line's set exactly), 31 ignored; unchanged from candidate 11 (strehl-cli untouched) |
| clippy | raw, edit, gpu, capture (both), ui clean; core 44 and cli 32 findings, the base line's lists exactly |
| fmt | edit, gpu, capture, ui clean; core, raw and cli the base line's files |
| `scripts/check-defaults.py` | exit 1, as candidate 11: 32 undeclared, the same list. `plan.step` is a capture-plan file key, not a `STREHL_*` switch |

**Masters from the packaged `strehl-cli.exe` below** (GPU fold, one at a time, a fresh private cache each, 39 to
40 GB of free memory before each, every capture listing unchanged):
- product `dbbd6f27` default, `8a3fde3a` witness;
- E1 `dcc1f031`;
- night 5 A1 `4a6aeac4`;
- night 5 S-on `ea7e9cea`.

**The plan with `plan.step` off** (`planfix.py`). Each packaged desktop, candidate 11's and this one, was run
headless with the lane's fixture `--capture-fixture plan+readout` (the fixture of `capture-step-plan-tests.rs`),
and with `plan+survey`. Each run had a scratch `LOCALAPPDATA`, catalog, output folder and dead-end
`--capture-settings`, and no `capture-plan.json` (switch off). The whole `capture` snapshot was read through the
control helper and compared field by field:
- **plan+readout:** 59,988 fields; 3 differ, all of them clocks: the footer's end time (10:20 against 10:52) and two
  elapsed light/pass seconds.
- **plan+survey:** 1,158 fields; 2 differ, the same clocks.
- The plan itself is identical: step, bounds, 96 planes, 384 RAWs, "7 min", 25.0 GB, rows and chips.
- Neither fixture's plan holds highlight groups, so the corrected group time does not show in its minutes. The
  lane's `the_plans_minutes_match_the_owners_journals` covers that.

**Exports without dots** (`exp.py`): candidate 12's packaged desktop on a fresh scratch copy of the owner's run
`strehl-1796517716087-30520-0`. JPEG, PNG, TIFF, AVIF HDR and AVIF SDR are 5 of 5 equal by SHA-256 to candidate
10's (`c11x/c10/exports.json`, the same package and run). The edits file is unchanged and no ground-spots file
was written. The copies were deleted.

**The desktop payload:** `C:\strehl-scratch\impl\integration\c12\package\`, from `scripts/package-desktop.ps1` at
2672df976. The source snapshot equals the head's `crates`. The receipt is `desktop-package.json`.
- Build **`desktop-870d6e7518f37665`**. The version line of both binaries is
  `strehl 0.1.0-alpha.6 (desktop-870d6e7518f37665)`.
- `Strehl.exe` `442ecdc451d549cb299febac6ad543189249cb69f285ea873dc0f0082b73a7fc`.
- `strehl-cli.exe` `a74409daec329d360a7d03428bdb5d8a75ed91ae4e61c310236db6f02c9013e9`.
- `strehl-raw-archive`: unchanged (`c10\strehl-raw-archive.exe`, `aab57bf8...`).
- The Pi payload is `c8\pi\`.

## Candidate 13, first pass (2026-12-14): three reviewed lanes merged, suites only (not packaged)

The spot-tool's round 6 joins when its re-read passes. Masters, off identities, export identities, the Pi hash and
packaging wait for that final pass. Merged on de46301ac (candidate 12) with `--no-ff`, each on a clean tree; **no
conflicts**, nothing edited:

| Merge | Branch at | What |
| --- | --- | --- |
| 3db40d3c6 | `impl/step-thin` 432c753d3 | the planner's final round; `plan.step` stays off (`strehl-ui` only) |
| 0883a6d11 | `impl/restore-short` f35d26bf6 | code to 3fee5fa7e (`strehl-cli` `merge_cmd` restoration, `axial-colour.rs`, `depth-guide.rs`, `restore-short.rs`, `ui-progress.rs`; `strehl-ui` `pipeline.rs`; `check-defaults.py`). Default on: the plain "Not restored" line; `STREHL_RESTORE_SAY_WHY=off` gives candidate 10's text. Off: `STREHL_RESTORE_SHORT_STAND_IN`, `STREHL_DEPTH_PEAK_FOCUS` |
| f666f743b | `impl/d6-gainmap` a329a1994 | code 743e5660b (`strehl-edit` AVIF gain map, `export.rs`; `strehl-ui` Develop and Export, `gain-map-marks.rs`; `strehl-cli` `develop_cmd.rs`; `strehl-control.py`, `desktop-control.md`, `check-defaults.py`). `STREHL_GAIN_MAP` is off |
| 66428771c, ad5afa1f5, e6589f896 | `impl/review-step` 2317f87dc, `impl/review-short` 528c1c515, `impl/review-screen` b273d4de1 | records only. Each merged tree differs from its parent only under `experiments/.../reviews/`; none carries code or tests the lanes had not taken |

`scripts/check-defaults.py` and the milestone ledger were edited by both restore-short and d6-gainmap; both merged
automatically. `strehl-capture` is untouched (`git diff de46301ac..HEAD -- crates/strehl-capture` is empty).

**Suites, once** (MEASURED at e6589f896; the owner at the PC, no timings):

| Suite | Exit | Result | Against candidate 12 |
| --- | --- | --- | --- |
| strehl-capture, default | 0 | 267 passed | the same. Nothing to compile: the crate's code is candidate 12's |
| strehl-capture, `--no-default-features` | 0 | 267 passed | the same (**Compiling strehl-capture**) |
| strehl-edit | 0 | 239 passed, 4 ignored; lib 126 | +10 passed, +2 ignored: d6-gainmap's 12 `avif-gainmap-tests.rs` tests |
| strehl-ui (GPU lock) | 0 | 1875 passed, 59 ignored | +21. Added: gain-map 12 + 2, step-thin 7, restore-short 1 (`pipeline.rs`). Removed: step-thin's `a_coarser_step_keeps_at_least_twenty_base_planes` (the lane's fifth round, fbcb860a6) |
| strehl-cli `--lib --bins --tests` (GPU lock) | 101 | lib 670 passed, 13 failed (the base line's set exactly), 31 ignored | lib +9, all restore-short's (`restore-short.rs` 4, `depth-guide.rs` 2, `axial-colour.rs` 1, `optical-restore.rs` 1, `ui-progress.rs` 1) |
| strehl-cli doc | 101 | 1 failed | as in the base line |

The build compiled `strehl-edit`, `strehl-cli` and `strehl-ui` fresh. C: had 221 GB free.

## Candidate 13, final pass (2026-12-14): the spot tool's round 6, acceptance and package (not installed)

On 2b38e9b60 (the first pass) these merges went in with `--no-ff`, each on a clean tree; **no conflicts**, nothing
edited:
- `impl/spot-tool` 2dfa74b60 (54281e1c8; code af4171ded). `--region-recipe` is sent only for an enabled
  source-range repair; `STREHL_REGION_RECIPE=always` gives the old argument list. The dust tool through round 6.
  All in `strehl-ui` (`activity-queue.rs`, `app-activities.rs`, `app-station-develop.rs`, `edit-workspace.rs`,
  `jobs.rs` and tests) and `check-defaults.py`.
- `impl/review-spot` b1789c588 (2984278c4). The merged tree differs from its parent only in 37 files under
  `experiments/frontier-impl-2026-12-10/reviews/spot-tool*`. Nothing else came in.

The scripts used below are copied to [integration/c13/](integration/c13/). Everything ran headless, with scratch
`LOCALAPPDATA`, catalogs, caches, capture settings and run copies; the owner's files were read only as sources to
copy. The owner was at the PC, so no timings were taken.

**Suites** (MEASURED at 2984278c4, with exit codes; **Compiling** of `strehl-capture`, `strehl-cli` and
`strehl-ui`, **Checking** of `strehl-core`, `strehl-edit` and `strehl-ui`):

| Suite | Exit | Result | Against candidate 12 |
| --- | --- | --- | --- |
| host, default | 101 | 266 passed, 1 failed: `worker::program_tests::a_lower_bound_age_is_not_held` (its 1.5 s wall-clock bound). Alone it passed 3 of 3, each exit 0 | 267, the same tests |
| host, `--no-default-features` | 0 | 267 | the same |
| strehl-edit | 0 | 239 passed, 4 ignored (lib 126) | +10 passed, +2 ignored: d6-gainmap's 12 |
| strehl-ui (GPU lock) | 0 | 1887 passed, 61 ignored | +33 passed, +2 ignored: the first pass's 21 and spot-tool round 6's 14 test names (12 run, 2 ignored) |
| strehl-cli lib (GPU lock) | 101 | 670 passed, 13 failed (the base line's set exactly), 31 ignored | +9, restore-short's |
| strehl-cli doc | 101 | 1 failed | as in the base line |
| clippy | core 101, cli 101, others 0 | core 44 and cli 32 findings, the base line's lists exactly; raw, edit, gpu, capture (both), ui clean | same |
| fmt | core, raw, cli 1; others 0 | the base line's files | same |
| `scripts/check-defaults.py` | 1 | 37 undeclared (candidate 12: 32) | +5, all test-only variables in `avif-gainmap-tests.rs`: `STREHL_GAINMAP_CHECK`, `_FIXTURE`, `_FIXTURE_BITS`, `_FIXTURE_GAMMA`, `_FIXTURE_OFFSET`. The new switches are declared: `STREHL_RESTORE_SAY_WHY`, `STREHL_RESTORE_SHORT_STAND_IN`, `STREHL_DEPTH_PEAK_FOCUS`, `STREHL_GAIN_MAP`, `STREHL_REGION_RECIPE` |

**Masters from the packaged `strehl-cli.exe`** (GPU fold, one at a time, 35 to 37 GB of free memory before each,
GPU lock per render, a fresh private cache, every capture listing unchanged). All equal candidate 12's:
- product default `dbbd6f27`, `witness` `8a3fde3a`;
- E1 `dcc1f031`;
- A1 `4a6aeac4`;
- S-on `ea7e9cea`.

`STREHL_RESTORE_SHORT_STAND_IN` and `STREHL_DEPTH_PEAK_FOCUS` were unset in every render, so they change no master.

**Off values give candidate 10's output (MEASURED):**
- **`STREHL_RESTORE_SAY_WHY=off`.** Tested on B7 (`impl\rig\caps\stack-1796952883206-8919`, fresh cache, not
  restored), rendered by candidate 10 and by this build with the switch off.
  - The six `optical restore` and `reference tiles` lines are identical bar the decode-time figures in one
    parenthesis.
  - The masters are equal, `65991461`.
  - By default this build adds the plain line: "optical restore : NOT RESTORED -- of 7 areas sharp enough to
    measure the lens, 5 were too bright (near clipping), leaving 2 of the 8 it needs, and no checked lens value is
    saved for this lens and aperture near this focus. Fine detail is softer than in a restored picture."
- **`STREHL_REGION_RECIPE=always`** (`restack13.py`, the reviewer's driver plus a decoded-pixel hash). The desktop's
  engine `Arguments:` line for a Start from Develop with the photograph edited equals candidate 10's once run paths
  are normalised. It includes `"--region-recipe", ".../region-recipe.json"`, and the render is candidate 10's,
  pixels `cc59b53748235bb7`.
- **`STREHL_FOLLOW_SMEAR=off`.** S-on replayed through `strehl follow` by candidate 10 (unset) and by this build
  (`off`). The 16 journal lines are equal with timings masked, there is no `smear` field and no "moved" line, and
  the other 18 cache files are identical.

**Switched off costs nothing (MEASURED):**
- **`plan.step` off** (`planfix.py`, the lane's fixtures `plan+readout` and `plan+survey`, candidates 12 and 13):
  2 and 1 fields differ of 59,988 and 1,158, all elapsed light/pass seconds. The plan is identical.
- **`STREHL_GAIN_MAP` unset:**
  - The Export station offers HDR and SDR only (screenshot `station-switch-off.png`). With it on, "Both in one
    file" appears.
  - A one-file request is refused: "One file for SDR and HDR is behind STREHL_GAIN_MAP=on".
  - The no-dot photograph (`exp.py`, scratch copy of the owner's run `strehl-1796517716087-30520-0`) exports
    JPEG, PNG, TIFF, AVIF HDR and AVIF SDR, 5 of 5 equal by SHA-256 to candidate 10's.

**The re-stack fix** (`restack13.py` on the kept product capture `stack-1796903300319-8919`, read in place, GPU lock,
36 GB free before each session). Pixels are compared decoded, since the TIFF `Software` tag differs between builds:

| Build | Run | `--region-recipe` | Colour carry, restoration | Pixels |
| --- | --- | --- | --- | --- |
| candidate 13 | first stack | no | ON; restoration ON, target sigma 0.70 px | `c844000a39a4903a` |
| candidate 13 | Start from Develop: crop, heal, look (written beside it) | no | ON; ON | `c844000a39a4903a` |
| candidate 13, `always` | first stack | no | ON; ON | `c844000a39a4903a` |
| candidate 13, `always` | Start from Develop, edited | yes | off; off | `cc59b53748235bb7` |
| candidate 10 | first stack | no | ON; ON | `c844000a39a4903a` |
| candidate 10 | Start from Develop, edited | yes | off; off | `cc59b53748235bb7` |

These are the reviewer's values.

**Rule 56** (candidates 7 and 10 open, change and save what candidate 13 wrote; candidate 13 reads it back):
- **History, queue and extras.** Candidate 13's demonstration test wrote a library: one history entry, two queued
  Starts, the edited one with crop, heal, look and a dot in `activities.ground-spots`.
  - Candidate 7 listed both queued Starts, reordered them and saved (`queue-old.py`). Candidate 10 then listed,
    moved and saved.
  - The extras file stayed byte-identical through both.
  - Candidate 13's `demo_check_the_queued_start`: history 1, order [2, 1], the edited Start with its photograph,
    crop, 1 heal, contrast 20 and 1 dot. Passed.
- **Gain-map marks, presets and export history** (`rdesk.py` on a scratch copy of the owner's run):
  - Candidate 13 with the switch on exported one file with both ranges, an SDR file and an HDR file; the catalog
    marks hold the one-file export.
  - Candidate 13 unset refused the one-file request and exported HDR and TIFF.
  - Candidates 10 and 7 each opened the photograph, raised exposure 0.1 and exported. Both marks files and the
    presets file stayed byte-identical and the earlier exports were untouched.
  - Candidate 13 then read 9 history entries, the marks (the one-file export's id) and exposure 0.2.
- **A photograph's dots file** (`r56dots.py`):
  - Candidate 13 cleared 5 dots, which went to `result.strehl-ground-spots.json`.
  - Candidates 10 and 7 each changed exposure and saved: the edits file changed and the dots file stayed
    byte-identical.
  - Candidate 13 read 5 dots and exposure 0.4.

Nothing was lost.

**Pi:** the Linux cross-build compiled `strehl-capture`, exit 0, no warning. `strehl-capture-headless` and
`strehl-sony-ptp` are **byte-identical to `c8\pi\`** (`bc2bffff56ac...`, `fa00af42...`; `cmp`), so no Pi redeploy.

**The desktop payload:** `C:\strehl-scratch\impl\integration\c13\package\`, the same layout as `c12\package\`, from
`scripts/package-desktop.ps1` at 2984278c4. The source snapshot equals the head's `crates`. The receipt is
`desktop-package.json`.
- Build **`desktop-9a32c7ee14a2ed8f`**. The version line of both binaries is
  `strehl 0.1.0-alpha.6 (desktop-9a32c7ee14a2ed8f)`.
- `Strehl.exe` `7838009941d3ee8c61d29dab210e7b52d01c2754b51079464f448a3c71b57457`.
- `strehl-cli.exe` `083a1af1e5175db34764e51cee4cbc6df1dc3bc36a3f33a944f4b1b18939511c`.
- `strehl-raw-archive` is unchanged (`c10\strehl-raw-archive.exe`, `aab57bf8...`); the Pi payload is `c8\pi\`.

**What changes for the owner at install:**
- Carried over from candidate 12: the "Moved while shooting" report from 16 planes (`STREHL_FOLLOW_SMEAR=off`
  restores candidate 10's) and the corrected capture minutes.
- From the restore-short lane: a plain "Not restored" line (`STREHL_RESTORE_SAY_WHY=off` for the old text).
- From the spot tool:
  - the recipe goes to the engine only for a source-range repair, so a re-stack from Develop keeps colour carry
    and restoration (`STREHL_REGION_RECIPE=always` restores the old behaviour);
  - round 6's dust tool (dots in their own file; "discard these dots").
- Off and unchanged: `plan.step`, `STREHL_GAIN_MAP`, `STREHL_RESTORE_SHORT_STAND_IN`, `STREHL_DEPTH_PEAK_FOCUS`.

## Candidate 14 (2026-12-14, night): candidate 13 and AVIF exports that ffmpeg can open (not installed)

`impl/integration` was fast-forwarded to main 3627c269e (candidate 13, installed on the PC at 18:59, and a brief).
Then, with `--no-ff` and no conflicts:
- `impl/avif-exif` 8af1967c1 (cb450a552; code 690303a3c). `export_avif_job` writes the Exif item in one extent.
  On by default; `STREHL_AVIF_EXIF=off` gives candidate 13's bytes.
- `impl/review-avif` 613f38f82 (b0a457c0d). The merged tree differs from its parent only under `reviews/avif-exif*`.

`git diff --stat bade4be9c HEAD -- crates Cargo.lock Cargo.toml scripts` lists only these, so the engine,
`strehl-ui`, `strehl-capture`, `Cargo.lock` and `Cargo.toml` are untouched:
- `crates/strehl-edit` (`avif.rs`, `finish-switches.rs` and three test files);
- `scripts/check-defaults.py`.

The scripts used are under [integration/c14/](integration/c14/). Everything ran in scratch; the owner's run
`strehl-1796517716087-30520-0` was read only, as a source to copy. The owner's receiver was not touched.

**Suites** (MEASURED at b0a457c0d, a fresh `target`, **Compiling** of every crate):

| Suite | Exit | Result | Against candidate 13 |
| --- | --- | --- | --- |
| host, default | 101, then 0 | first 266 passed, 1 failed: `hold::tests::a_silent_check_once_and_a_release_that_did_nothing_are_told_at_the_end`, a hold timing test, while my candidate 13 export batches ran beside it. Alone 3 of 3, exit 0. The whole suite again: **267**, exit 0 | the same |
| host, `--no-default-features` | 0 | 267 | the same |
| strehl-edit | 0 | 242 passed, 4 ignored (lib 126) | +3: the lane's `avif-container.rs` and `avif-exif-off.rs` |
| strehl-ui (GPU lock) | 101, then 0 | first 1886 passed, 1 failed: **`app::activities::tests::a_queued_start_across_a_restart_keeps_the_photographs_edits_and_dots`** (spot-tool round 5; the queued Start rendered exposure 0.0, not the saved 0.75). Alone: 2 of 3 with the package build running, then 4 of 5 at low load. The whole suite again: **1887**, exit 0 | the same count. **This test is intermittent in candidate 13's code too**: `strehl-ui` is untouched here and the test came in with candidate 13 |
| strehl-cli lib (GPU lock) | 101 | 670 passed, 13 failed (the base line's set exactly), 31 ignored | the same |
| strehl-cli doc | 101 | 1 failed | as in the base line |
| clippy | core 101, cli 101, others 0 | core 44 and cli 32 findings, the base line's lists exactly | same |
| fmt | core, raw, cli 1; others 0 | the base line's files | same |
| `scripts/check-defaults.py` | 1 | 37 undeclared, the same as candidate 13; `STREHL_AVIF_EXIF` is declared (default `one-extent`) | same count |

**The intermittent queued-Start test, a reading** (ARGUED, from the test and `app-activities.rs`; not changed
here). In the test the first render, with a deliberately invalid engine, can end while the pre-restart queue is
still live. That queue can then launch its item with the editor's recipe (exposure 0.0) before the test swaps in
the restored queue. `rendering_recipe` would then read that job. This looks like a race in the test rather than in
the product, but that is not shown. It is for the spot-tool lane.

**Masters:** product default **`dbbd6f27`** from the packaged `strehl-cli.exe` (GPU fold, GPU lock, 36 GB free; I
waited until free memory reached 35 GB). The other masters are **DERIVED**: the engine crates are byte-identical to
candidate 13's.

**Exports through `export-ticked`** (`desk14.py`, the reviewer's `desk.py` with a TIFF preset and a one-file
SDR+HDR preset marked for the gain map; `cmp14.py` uses the reviewer's `heif.py compare` and ffmpeg 8.1.1). Each run
was a headless desktop on a scratch copy of the owner's run, with scratch state, catalog, presets and capture
settings, and 12 presets. Against candidate 13's batch:
- **`STREHL_AVIF_EXIF=off`:** all 12 files equal.
  - The 10 AVIFs are equal once the old file takes the new file's 19-character DateTime.
  - JPEG, PNG and TIFF are the same size with the same pixels. Their 14 to 15 differing bytes are only the Exif
    DateTime and the XMP CreateDate/ModifyDate (and the PNG chunk's CRC).
- **Default:**
  - Each of the 10 AVIFs is candidate 13's with the Exif item merged into one extent: only `iloc` differs,
    8 bytes smaller, and `heif.py compare --date-from-new` gives ALL true.
  - ffmpeg 8.1.1 opens every new AVIF (exit 0) and refuses every candidate 13 AVIF ("Not yet implemented in
    FFmpeg, patches welcome").
  - JPEG, PNG and TIFF are identical bar the export time, as above.
- **`STREHL_GAIN_MAP=on`:** the one-file gain-map AVIF (1,659,296 bytes) is identical to candidate 13's bar the
  export time. ffmpeg opens both.

**Rule 56** (`rdesk14.py` on a scratch copy of the owner's run):
- Candidate 14, with the gain map on, wrote three exports, including the one-file one.
- Candidates 10, 7 and 13 in turn opened the photograph, each raised exposure 0.1 and exported. Both marks files
  and the presets file stayed byte-identical and the earlier exports were untouched.
- Candidate 14 then read the library: 10 history entries, every file still where it was written, the gain-map mark
  kept, exposure 0.3.

**Pi:** the Linux cross-build compiled `strehl-capture`, exit 0, no warning. Both binaries are **byte-identical to
`c8\pi\`** (`cmp`; host `bc2bffff56ac...`), so there is no redeploy.

**The desktop payload:** `C:\strehl-scratch\impl\integration\c14\package\`, the same layout as candidate 13's, from
`scripts/package-desktop.ps1` at b0a457c0d. The source snapshot equals the head's `crates`.
- Build **`desktop-d8ec74bdbf584e08`**. The version line of both binaries is
  `strehl 0.1.0-alpha.6 (desktop-d8ec74bdbf584e08)`.
- `Strehl.exe` `e55a92508662b7db7b30d7c8830da817935643b76804e5ee620306fc9264c6c3`.
- `strehl-cli.exe` `7842bc6b9a2ecda60ef7da3e2ef9a0404e2f263b76016252e4de3acd88fc09ff`.

## Candidate 15 (2026-12-15, evening): candidate 14, main's test fix and Relief (not installed)

Candidate 15 adds one optional control, **Relief**, in Develop. It is **off by default**: with no Relief file
beside a photograph, or a file at 0, every export is candidate 14's byte for byte, the export time aside.

**Merges** on 7efb41aa0 (candidate 14), each with `--no-ff` after a dry run (`git merge-tree --write-tree
--name-only`, exit 0, no conflict listed). **No conflicts**; nothing was edited:

| Merge | Branch at | What |
| --- | --- | --- |
| 73c441448 | main f80dbdd37 | the restart test's race fixed, test only (74d1e89bb, `app-activities-tests.rs`); the rig hand-over, night 6, site-sdr and frame-blur records; the ledger rows for relief and session-hold |
| 300202847 | `impl/relief` 1a5433009 | Relief (plan item D4), round 3 and the row's warning fix (1a5433009, read by the reviewer by diff) |
| 7af861377 | `impl/review-relief` 6559dd833 | the review, rounds 1 to 3 and the last note on 1a5433009 (fit to merge and package). Beyond records and pictures under `reviews/relief*` it brings one evidence tool, `crates/strehl-edit/examples/review-relief-dump.rs` |

`git diff --stat 7efb41aa0 7af861377 -- crates Cargo.lock Cargo.toml scripts tools` lists `strehl-cli` (only
`develop_cmd.rs`: `develop --relief`, default 0), `strehl-edit` and `strehl-ui` (Relief, its tests and evidence
examples; the dots' file save), and `scripts/check-display-performance.py`. `Cargo.lock`, `Cargo.toml`,
`tools/`, `strehl-core`, `strehl-raw`, `strehl-gpu`, `strehl-plugin`, `strehl-capture` and `strehl-raw-codec`
are untouched.

The scripts are under [integration/c15/](integration/c15/), with their results in `results/` and the screenshots
in `pictures/`. Everything ran in scratch (`C:\strehl-scratch\impl\integration\c15\`): scratch `LOCALAPPDATA`,
catalogs, presets and dead-end capture settings for every desktop; the owner's runs, catalog and presets were read
only, as sources to copy; the lane's master copies (`C:\strehl-scratch\impl\relief\photos`) were read only. Every
desktop was driven through `scripts/strehl-control.py`, shut down through it and seen gone. The owner's installed
copy and receiver (pid 78676) were not touched.

**The Pi** (DERIVED from the dependency tree, so no cross-build): `cargo tree --locked -p strehl-capture
--no-default-features -e normal,build` (exit 0) lists `strehl-capture` and `strehl-raw-codec` only, and with
default features the same two plus `third-party/egui-wgpu`. None is in the diff, and neither are `Cargo.lock` or
`tools/` (the bridge). **The Pi payload stays `c8\pi\`.** `strehl-raw-archive` (`strehl-raw-codec`) is unchanged
too.

**Suites** (MEASURED at 7af861377; a fresh `target`, **Compiling** of `strehl-edit`, `strehl-capture`,
`strehl-ui` and `strehl-cli` in the build logs, **Checking** in clippy):

| Suite | Exit | Result | Against candidate 14 |
| --- | --- | --- | --- |
| host, default | 0 | 267 passed | the same |
| host, `--no-default-features` | 0 | 267 passed | the same |
| strehl-edit | 0 | **255** passed, 4 ignored (lib 139) | +13; the lane's 255 |
| strehl-ui (GPU lock) | 0 | **1898** passed, 61 ignored | +11; the lane's 1898. No wall-clock test tripped, so none was rerun |
| strehl-cli `--lib --bins --tests` (GPU lock) | 101 | lib 670 passed, 13 failed (the base line's set exactly), 31 ignored; the test targets 7 passed | the same |
| strehl-cli doc | 101 | 1 failed | as in the base line |
| strehl-cli `--no-run` (all targets) | 101 | the example `native-cfa-develop` (under `experiments/raw-quality-2026-10-27`) does not compile: `missing field body in image_out::Tone` | not in Relief's diff; the suite targets above build |
| clippy `-D warnings` | edit, ui, raw, gpu, capture (both) 0; core, cli 101 | core 44 and cli 32 findings, the base line's lists (line numbers aside) | same |
| fmt | edit, ui, gpu, capture 0; core, raw, cli 1 | the base line's files (cli: one fewer, `survey-cmd.rs`; `develop_cmd.rs` clean) | same |

**`scripts/check-defaults.py`**: exit 1, **37 undeclared**, the same list as candidate 14's tree (run on a
`git archive` of 7efb41aa0: the UNDECLARED blocks are equal). Both trees print the script's own "the partition
does not sum to the total found" line. **Relief adds no switch**: no `STREHL_*` variable; `develop --relief` is a
CLI flag, which the script lists as unaudited; `RELIEF_EVIDENCE_HOLD_FROM` is read only by evidence examples.

**Settings and files Relief adds** (for the table above):

| Name | Default | Where |
| --- | --- | --- |
| `<name>.strehl-relief.json` (`{"format": 1, "relief": 0..1.25}`) | absent: off | beside a photograph's edits; never in a recipe, version payload, preset or the activity file |
| `<id>.relief` | absent | beside a version payload or a recovery record (`catalog.recovered-edits\`) |
| `strehl develop --relief` | 0 | CLI |
| `<name>.strehl-ground-spots.json` | unchanged format | now keeps unknown fields, and is planned with Relief's file before either is written |

**Masters.** Product default from the packaged `strehl-cli.exe` (GPU fold, GPU lock, a fresh private cache, 36 GB
free at the start, capture listing unchanged): **`dbbd6f27`**, candidate 14's. Only this witness was rendered. The
others (`witness` `8a3fde3a`, E1 `dcc1f031`, A1 `4a6aeac4`, S-on `ea7e9cea`) are **DERIVED**: the engine crates
are byte-identical to candidate 14's, and in `strehl-cli` only `develop_cmd.rs` changed, which a stack does not
run.

**Off is free and identical** (MEASURED, `exports15.sh`, `desk15.py`, `cmp15.py`). One ticked batch per arm
through `export-ticked`, headless, on a fresh scratch copy of the owner's run `strehl-1796517716087-30520-0`:
candidate 14's 12 presets (JPEG, PNG, TIFF sRGB, AVIF SDR and HDR in three spaces and five sizes, the one-file
preset) plus the owner's three image presets copied from his `export-presets.json` (Web, HDR and Print, the
full-size TIFF Display P3, ticked here). 15 files per batch.
- **The control first:** Relief 0.05 in the file changes **15 of 15** files against candidate 14 (pixels, not only
  bytes).
- **With `STREHL_GAIN_MAP=on`** (the one-file preset writes the gain-map AVIF): candidate 15 with no Relief file,
  and with a file at 0, against candidate 14: **15 of 15 the same**. The 11 AVIFs are identical once the old file
  takes the new export time; JPEG, PNG and both TIFFs have the same size and decoded pixels, and differ in 9 bytes
  (10 for the PNG, its CRC), the export date and time.
- **Unset** (the one-file preset writes a plain HDR AVIF): the same, 15 of 15, both arms.
- ffmpeg 8.1.1 opens every AVIF of every batch (exit 0).
- In every session the edits file stayed byte for byte, and the Relief file at 0 (or 0.05) was read and left as it
  was. The batch folders were deleted after hashing; the reports are kept.

**Relief on in the packaged desktop** (MEASURED, `relief15.py`, `relief15_cmp.py`). One desktop, a scratch catalog
holding copies of the scarab (measured ground key) and the weevil (dark key) made from the lane's master copies:

| Check | Result |
| --- | --- |
| `set_relief 1.0` | Relief's file written: `{"format": 1, "relief": 1.0}`; the snapshot reads 1.0 |
| The 100 % view against the export, scarab, a 1000 px native region across the silhouette (x7770 y2590; 53 % ground) | Relief off: **0 codes**, 0 of 1,000,000 pixels. At 1.00: **0 codes**, 0 pixels. A planted one-code change is counted (1). Relief changes 342,511 pixels of the region (the control) |
| The ground at full size (the off and 1.00 full-size TIFF exports) | 41,280,334 pixels at 8-bit code 0 with Relief off: **0 lit** at 1.00 (16 bits: 41,160,646, 0 lit). A planted +1 patch of 2,500 ground pixels is counted in full. 16,077,466 pixels change in all (the subject) |
| Undo | Relief 0, its file removed, the preview **equal** to the one before Relief (0 codes). Redo: equal to the one at 1.00 |
| A look edit after the redo (exposure +0.3) | the preview against a fresh offline render (`relief-dump view`, built from the merged tree, a new process): **0 codes**. The edit changed 463,579 pixels |
| The weevil: Relief 1.00, then contrast +10 | the preview against a fresh offline render: **0 codes** (region x6410 y3090, 37 % at code 0) |

The row's "SET 1.00" tick itself was not pressed: the helper drives no pointer outside its scripted phases, so
Relief was set with `set_relief`. The tick is covered by the lane's desktop tests, which passed in the suite.

**The row in Develop** (`shots15.py`, offscreen through the helper, scratch scarab copy, GPU lock), at 0 and at
1.00, at 1680x1050, 1440x900 and 1060x720. At 1060x720 the row lies below the panel's fold (the panel scrolls, as
before), so 1060x1050 shows it at the window's minimum width. The row sits under Glints, drawn as Glints is: the
square slider, "0.00 off SET 1.00", or "1.00 the look you were shown" in the accent colour. Nothing clips or
overlaps at any width; the panel keeps the same width at every window size. Kept: `pictures/develop-relief0.00-`
and `develop-relief1.00-` at `1680x1050` and `1060x1050`.

**Rule 56** (MEASURED, `r56_15.py`, `r56sum.py`). One scratch copy of the scarab's run and **one shared scratch
library** for every session (catalog with its export history, presets with a gain-map mark). Relief's file was
seeded at 1.00 and the dots' file with two dots, each with a field a later build wrote (`"later_field": "kept"`).
Then candidate 15, 14, 15, 13, 15, 10, 15, 7, 15:
- **Candidate 15 (n1)**, gain map on: a contrast edit left both side files byte for byte; a third dot cleared
  ("cleared 9 px") rewrote the dots' file with the later field kept; Relief 0.70 rewrote Relief's file with the
  later field kept; a one-file gain-map export and a TIFF went into the history.
- **Each older build** opened the photograph **without a warning**, edited contrast, saved a version and exported
  a JPEG. **Relief's file was untouched by all four**. The catalog's gain-map mark, the presets, their mark and
  every earlier export stayed byte for byte, and the history grew by one row each, all files present.
- **The dots' file:** **candidates 14, 13 and 10 each rewrote it without the later field** (their own save code,
  unchanged; confirmed, not fixed). Candidate 7 has no dust tool and left it as it was. Before candidates 13, 10
  and 7 the field was given back between sessions.
- **Candidate 15 after each** read every earlier contrast edit (10, 20, 30 and 40 after candidates 14, 13, 10
  and 7), its own Relief (0.70, 1.25, 1.00, 0.85) and 3 dots. Its contrast edit left both side files byte for
  byte, and each new strength (1.25, 1.00, 0.85, 1.10) kept Relief's later field. Where the dots' file still had its field
  (after candidate 7) it was kept.
- **The queue, its history and the extras file** (`queue15.sh`): candidate 15's demonstration test wrote a library
  (one history entry, two queued Starts, the edited one with a dot). Candidates 14, 13, 10 and 7 in turn listed
  it, moved a Start and saved: the extras file `activities.ground-spots` stayed byte for byte throughout;
  `activities.json` and `projects.json` changed once, at candidate 14's move, and not again. Candidate 15's
  `demo_check_the_queued_start` then passed: history 1, order [2, 1], the edited Start with its photograph, crop,
  1 heal, contrast 20 and 1 dot.

Nothing was lost.

**A refused save writes nothing** (MEASURED, `refuse15.py`; the scarab with Relief 1.00 and one dot, and the
weevil in the same catalog; a fresh desktop per case):

| Case | The next edit (exposure) | Words | Files |
| --- | --- | --- | --- |
| the dots' file changed from outside (two dots) | refused | "Saving edits: The dust dots were not saved: their file on disk is not the one this photograph opened with, and it is kept as it is" | edits, Relief and dots **byte for byte**; a recovery record holds the edits, `.relief` and `.ground-spots` |
| Relief's file changed from outside (1.00 to 0.50) | refused | "Saving edits: Relief's file beside this photograph was changed by another program after the photograph was opened. Nothing was saved and that file is kept as it is; your edits are kept for recovery. Open another photograph and then this one again: your edits come back and are saved, with your Relief, over the other program's file." | the same: **byte for byte**, recovery complete |

**The remedy** Relief's words state (open the weevil, then the scarab): in both cases the edits came back and
were saved (exposure 0.10), and the next edit saved (0.15). Relief's file was written over the other program's
at 1.00, as the words say. In the dots case the editor's one dot was written over the other program's two.
Two remarks, neither blocking:
- The dots' words (candidate 14's, unchanged) name the cause but state no remedy. The same remedy works.
- The snapshot's `error` keeps the last refusal, now prefixed "Saving previous photo edits:", after the remedy
  and after the next edit has saved. The files show the saves.

**Smoothness** (MEASURED; the machine quiet: `idle.ps1` read `idle_s` 36,065 to 36,200, `wow=0`, `cpu_load` 0 to
16 % before each run, 19:44 to 19:46; no compiler running; the GPU lock held per run).
`scripts/check-smoothness.py run`, offscreen, 1680x1050, `--route develop`, the default script, the owner's
harlequin run copied by the harness. B is candidate 14's package, N0 candidate 15's with no Relief file. Order
B B N0 N0 B N0, then N0 B B N0. p95 / p99 in ms, the median of five runs per arm, with the five runs' range:

| Phase, metric | B | N0 |
| --- | --- | --- |
| scrub, frame time | 0.93 / 1.08 (0.85 to 1.06 / 0.98 to 1.23) | 0.89 / 1.12 (0.83 to 1.07 / 1.02 to 1.24) |
| zoom, frame time | 1.23 / 1.89 (1.08 to 1.55 / 1.60 to 2.49) | 1.43 / 2.03 (1.15 to 1.79 / 1.90 to 2.58) |
| pan, frame time | 0.98 / 1.19 (0.91 to 0.99 / 1.15 to 1.36) | 1.08 / 1.33 (0.93 to 1.11 / 1.21 to 1.40) |
| pan, interval | 17.16 / 17.43 | 17.25 / 17.52 |
| zoom, latency | 15.20 / 15.83 (p99 15.00 to 16.98) | 15.45 / 16.43 (p99 14.74 to 18.06) |

The A/A gates (`compare`, B against B) passed twice (exit 0). B against N0 passed in five of six pairs (exit 0)
and failed in one (exit 1): the zoom phase's latency p99, 15.25 to 18.06 ms against a limit of 17.78, from 25
samples (so its maximum). Every frame stays under 2.6 ms. **Within the A/A noise** (ARGUED): the N0 medians
differ from B's by -0.04 to +0.2 ms, inside or at the edge of the ranges B's own runs span, and the one failed
gate is a single sample.

**The desktop payload:** `C:\strehl-scratch\impl\integration\c15\package\`, the same layout as candidate 14's,
from `scripts/package-desktop.ps1` at 7af861377 (exit 0; its own version probes passed). The source snapshot
equals the head's `crates` (`git diff --no-index`, exit 0). The receipt is `desktop-package.json`.
- Build **`desktop-5a08dae8bbe8f782`**. The version line of both binaries is
  `strehl 0.1.0-alpha.6 (desktop-5a08dae8bbe8f782)` (`Strehl.exe --engine-worker --version`, `strehl-cli.exe
  --version`, exit 0 each).
- `Strehl.exe` `1f0bb7b069b8c4f71339cd9e34b297a207b0b8981ba47202b825f7ffe5ef2df9`.
- `strehl-cli.exe` `090fa6fcf91b8d87039c71725f57322102d68de44dcb1e7153ad5ec036c67132`.
- `strehl-raw-archive`: unchanged (`c10\strehl-raw-archive.exe`, `aab57bf8...`). The Pi payload is `c8\pi\`.

**What changes at install:** `Strehl.exe` (the desktop, and the receiver, which runs from it) and
`strehl-cli.exe` in `%LOCALAPPDATA%\Programs\Strehl`, with the package's notices and source. Not
`strehl-raw-archive.exe` in `%LOCALAPPDATA%\StrehlCaptureReceiver\`, not the Pi. For the owner: a Relief row
under Glints in Develop, off until he sets it, per photograph. Nothing else he sees changes.

**Install on the PC** (for the rig agent, on the owner's word; the same steps as candidates 13 and 14):
1. Nothing in progress: `idle.ps1`, the receiver idle, no desktop window open (never close the owner's).
2. Check the package against its receipt (0 mismatches; `Strehl.exe` `1f0bb7b0...`).
3. Back up: `robocopy "%LOCALAPPDATA%\Programs\Strehl" "%LOCALAPPDATA%\Programs\Strehl-backup-<yyyymmdd>-pre-c15"
   /E` (it holds candidate 14, `desktop-d8ec74bdbf584e08`). Keep two backups and delete the oldest.
4. Hash the owner's files (`%LOCALAPPDATA%\Strehl\*.json`, `optical-cutoffs.json`,
   `optical-restore-choices.json`, `receiver.json`, the `D:\StrehlCaptures` listing).
5. `pwsh -NoProfile -File "%LOCALAPPDATA%\StrehlCaptureReceiver\Stop receiver.ps1"`.
6. Delete the install folder's `source` snapshot, then `robocopy C:\strehl-scratch\impl\integration\c15\package
   "%LOCALAPPDATA%\Programs\Strehl" /E`. The firewall rule and the shortcuts stay as they are.
7. Check the installed files against the receipt, and `strehl-cli --version` gives `desktop-5a08dae8bbe8f782`.
8. `pwsh -NoProfile -File "%LOCALAPPDATA%\StrehlCaptureReceiver\Start receiver automatically.ps1"`; port 8789
   answers `/api/status`.
9. Hash the owner's files again: equal.

**Rollback to candidate 14:** the Stop script, then `robocopy
"%LOCALAPPDATA%\Programs\Strehl-backup-<yyyymmdd>-pre-c15" "%LOCALAPPDATA%\Programs\Strehl" /E`, then the Start
script. After a rollback a photograph with Relief opens without it and without a warning, and its Relief file
stays; candidate 15 shows it again. Candidate 14 drops a later field from a dots' file when it saves (no such
field exists today).

**Owed and unshown:**
- The "SET 1.00" tick pressed with a pointer (covered by tests only).
- The other masters rendered (DERIVED from the diff).
- The lane's and review's open items stand: the overview's rate while Relief itself is dragged, Develop's peak
  memory with Relief on against off, a re-stack from the captures with Relief on.

**Scratch kept:** `C:\strehl-scratch\impl\integration\c15\` (the package, the scripts, small reports, previews and
the queue demonstration library) and `c15chk\` (the render's log and hash). Deleted after hashing: every batch,
run copy, export and the smoothness copies, and the `target` folders once this record was written.

## Candidate 16 (2026-12-15, night): candidate 15 and the session hold (not installed)

Candidate 16 adds the **session hold**: a heating hold is kept between the stacks of a session, so only the
first stack waits the settle. It changes the desktop (`Strehl.exe` as desktop, receiver and watchdog helper)
and the Pi's host (`strehl-capture-headless`, which also serves the phone page). **Install the PC and the Pi
together.** Nothing was installed. Every check below ran in scratch (`C:\strehl-scratch\impl\integration\c16\`):
scratch Capture settings, catalogs, `LOCALAPPDATA`, ports and hold fixtures for every desktop, receiver and
host. Notices went only by handle to the windows of this agent's own test processes. The owner's settings,
records, library, receiver (pid 73368, port 8789) and install folder were not touched, nor the Pi or the rig.
The PC was never put to sleep, locked, logged off or shut down. Scripts are under
[integration/c16/](integration/c16/), results in `results/`, pictures in `pictures/`.

**Merges** on 7af50a54d (candidate 15), each with `--no-ff` after a dry run (`git merge-tree --write-tree
--name-only`, exit 0, no conflict listed). **No conflicts**; nothing was edited in a merge:

| Commit | Branch at | What |
| --- | --- | --- |
| 428c1fd9a | main 1269fed07 | documentation since candidate 15: the SYNTHESIS fold (facts 1996 to 2011) and its review, docs round 6, `scripts/check-defaults.py`, rig day 7, the candidate 16 brief, ledger rows. Under `crates/` only `crates/strehl-ui/README.md` |
| ffd8f777e | `impl/session-hold` bbb8a4645 | the session hold, rounds one to three (code to 67e416e3d), its record and scripts |
| 6994c39a5 | `impl/review-hold2` b34f97bc2 | the review, three rounds (round 3: fit to merge and package), and its scenario scripts under `reviews/session-hold/`. Records and scripts only |
| 08840c436 | (this agent) | the kept row's words, below |

**The words, changed by this agent** (08840c436), from the round 3 review's suggestion: the desktop's kept row
for a hold run on a desktop said "A shut-down waits until it is given back"; it now says **"A shut-down waits
(up to its time limit) until it is given back"** (`capture-holds.rs`, and the test that quotes it,
`capture-holds-tests.rs`). The phone page (`web/app.js`) says the same of "the PC that runs it".
`docs/pi-capture.md` already stated the limit ("at most the hold's own `timeout_s`"); `docs/native-capture.md`
does not quote the row. The records (`session-hold.md` section 9, `reviews/session-hold.md` round 3) keep the
words as they were then. **This change was written by this agent and has been read by nobody else yet.**

**Which crates the diff touches** (`git diff --stat 7af50a54d 08840c436 -- crates Cargo.lock Cargo.toml scripts
tools third-party`): `strehl-capture` (host, desktop agent, notice window, receiver, phone page; 12 files),
`strehl-ui` (the Capture client, holds rows, fixture, run events, `main.rs`; 10 files and `README.md`) and
`scripts/check-defaults.py` (new, from main). **The engine is untouched:** no file of `strehl-core`,
`strehl-raw`, `strehl-cli`, `strehl-gpu`, `strehl-edit`, `strehl-plugin` or `strehl-raw-codec`, and neither
`Cargo.lock`, `Cargo.toml`, `tools/` nor `third-party/` (VERIFIED from the diff). `node --check` on `app.js`:
exit 0.

**The witness master** (MEASURED, `c16-renders.sh`, `render-gear16.py`): the product stack from the packaged
`strehl-cli.exe`, GPU fold, default settings, a fresh private cache, the GPU lock, 35 GB free at the start:
**`dbbd6f27`** (`dbbd6f276db58b78...`), candidate 15's, exit 0, the capture's listing unchanged. The other masters (`witness` `8a3fde3a`, E1 `dcc1f031`, A1 `4a6aeac4`, S-on `ea7e9cea`) are **DERIVED**: no
engine file changed.

**Suites** (MEASURED at 08840c436 on Windows; a fresh `target`; **Compiling** of `strehl-edit`,
`strehl-capture`, `strehl-ui` and `strehl-cli` in the build logs, **Checking** in clippy; never `-q`; each exit
code written before any filter; `checks16.sh`):

| Suite | Exit | Result | Against candidate 15 |
| --- | --- | --- | --- |
| host (`strehl-capture`), default | 0 | **297** passed | +30, the lane's 297 |
| host, `--no-default-features` | 0 | **297** passed | +30, the lane's 297 |
| `strehl-edit` | 101, then 0 | first run 254 passed, 1 failed: `relief::tests::a_look_edit_keeps_the_field` ("a look edit rebuilt the field"), beside the scenario runs and a WSL build. Alone 5 of 5 passed; the whole suite again **255** passed, 4 ignored, exit 0 | the same 255. Not in this diff (no `strehl-edit` file changed); a new name for the open list's load-sensitive tests |
| `strehl-ui` (GPU lock) | 0 | **1903** passed, 61 ignored | +5, the lane's new desktop tests |
| `strehl-cli` `--lib --bins --tests` (GPU lock) | 101 | lib 670 passed, 13 failed (candidate 15's set exactly), 31 ignored; the test targets 7 passed | the same |
| `strehl-cli` doc | 101 | 1 failed (`Command::Stack`, line 297) | as in the base line |
| `strehl-cli` `--no-run` (all targets) | 101 | the example `native-cfa-develop` does not compile (`missing field body in image_out::Tone`) | the same |
| clippy `-D warnings` | edit, ui, raw, gpu, capture (both) 0; core, cli 101 | core 44 and cli 32 findings, candidate 15's lists exactly (line numbers aside) | the same |
| fmt | edit, ui, gpu, capture 0; core, raw, cli 1 | candidate 15's files (11, 1 and 9) | the same |

**Linux** (MEASURED, `linux16.sh`, `linux-test.sh`): WSL Debian, the Pi's feature set, a `git archive` of
08840c436 on WSL's own disk, **serially**: **297 passed, exit 0**, "Compiling strehl-capture", 702 s of tests.
The WSL copy is deleted. Not run in parallel (the lane and the review record the parallel `flock` class of
failures, on the base as on the branch).

**`scripts/check-defaults.py`** (MEASURED on the merged tree): **exit 1, 14 undeclared**, the base's count, and
the same list as main 1269fed07's tree (run on a `git archive` of main: the UNDECLARED blocks are equal). **The
session hold adds no switch:** no `STREHL_*` read in the diff's code. It adds two command-line arguments, which the script does not audit: `--capture-settings PATH` after
`Strehl --capture-receiver --config R` (which records the receiver sweeps), and `--hold-records DIR` on the
standalone `strehl-capture-receiver`. The owner's start script passes neither. The script still prints its own
"the partition does not sum to the total found" line, as on main.

### The hold on the packaged binaries (MEASURED)

`scen16.sh`. The desktop, the receiver and the watchdog helper are the **packaged** `c16\package\Strehl.exe`
(release). The host, the hold fixture and the desktop-agent example are not in the package; they are debug
builds of 08840c436 (`bins16`, `bins.sh`: "Compiling strehl-capture"; `strehl-capture-headless.exe`
`867edc74...`). Every process used scratch Capture settings, catalog, state and `LOCALAPPDATA`, and its own
port; the owner's receiver was never contacted. The lane's figures are from its frozen `bins-r4`; these are
from the packaged binaries.

| Set | Result | Notes |
| --- | --- | --- |
| The lane's eleven of rounds 2 and 3 (`e2e-round2.py`, `--exe` and `--receiver-exe` the package) | **11 of 11 pass**, exit 0 | sleep notice: released 68 ms after it, host row `by_hand`; sleep during a capture: marked `by_hand` from plane 4, `held: false`, no secret in the journals; session end: query held 2,157 ms for a 2,001 ms release; hanging release: held 3,005 ms (its limit), the record left, the receiver released it 91 ms after its start with the token; wake: released 68 ms after it; the receiver at start: left-over released 121 ms after, a living holder left held; warm-up 14.6 s taken over, settle 2 ms, `hold` once; switched off: released 232 ms after, `by_hand`; a Start during the kept release: waited, settle 5,016 ms; the desktop itself: one notice window, the new words; the receiver cases: scratch config and copied config sweep nothing, the default config under a scratch `LOCALAPPDATA` releases, `--capture-settings` releases its own, no config gives usage |
| The lane's nine (`e2e-session.py`; host, agent, fixture only, no desktop exe) | **9 of 9 pass**, exit 0 | three stacks: settles 8,026, 2 and 1 ms, `hold` once; the pause released at the kept time (8,073 ms after the end), `between_stacks`; the cap released 60.3 s after the hold-on, marked from plane 254; host killed: released 4,034 ms after; host restart: released 80 ms after its start; a desktop hold released at its time 6,591 ms after the stack; desktop killed: released 4,020 ms after (control: held 20 s without its watchdog); host killed with a desktop hold: 31,251 ms; desktop asleep past the kept time: released 66 ms after waking; desktop lost at its time: told, released 603 ms after waking |
| The review's round 3 cases (`attacks2.py`, `--exe` the package) | **5 of 6 pass**, exit 1 | the desktop itself, a session end to all its windows (release 3 s): `StrehlHoldNotice` held the query 3,145 ms, the release done 85 ms before the last end returned, the process still alive after it; a session end 0.5 s into a release the host asked for: held 2,602 ms, the release done 2,482 ms after the notice (120 ms inside the block); a sleep notice 0.5 s into Release now: held 1,503 ms, released once, `by_hand`; a scratch config: "no hold records swept", the record stayed held; the receiver and a desktop starting together over a left-over record: one release. **"Two receivers" fails as in the review's own round 3:** the second exits on the port and neither sweeps, which is the rule as built; the script still expects a sweep from a scratch config |

### Mixed versions and roll-back (MEASURED)

| Desktop | Host | Result |
| --- | --- | --- |
| candidate 16 (package) | candidate 15 (7af50a54d; candidate 8's host code, `bins15`) | the old host does not keep: `hold_applied`, `holds_settled` after 20 s, `hold_released` at the stack's end, no `hold_kept`; the new desktop shows no standing row, and Release now answers "That hold is not held for a capture now". Candidate 8's behaviour, as expected. (`desk-session.py` reports this as a failure because it expects a kept hold; read from the fixture's log and the journal) |
| candidate 16's agent | candidate 15 | a sleep notice during a capture: released, the old host took `hold_release_now` and marked the stack `by_hand` from plane 4, `held: false` (pass) |
| candidate 15 (package) | candidate 16 | the kept host hold reads "Heating held until 01:50 (90 min left); the next capture keeps it, and leaving Capture releases it" (held to its cap, not true at every instant: install together); Release now released it, `by_hand`, no alert (pass) |
| candidate 16 | candidate 16 | "Heating held for the next stack until 00:21 (1 min left): a Start before then begins without its settle; after that it is released"; Release now released it, `by_hand` (pass) |

**Roll-back:**
- **The host** (`attacks.py --only rollback`, `--base bins15`): candidate 16's host keeps a hold and is killed;
  candidate 15's host started on the same folders released the host hold **364 ms** after its start (its
  start-up sweep) and the desktop hold **551 ms** after, with the existing alert "this host restarted while a
  desktop held it, so its state is unknown" (pass; no secret in any log, journal or state).
- **The desktop's records** (`rollback16.py`): candidate 16's packaged desktop keeps a desktop hold; the
  desktop and its helpers are killed (the record stays, the fixture held); candidate 15's packaged desktop is
  started on the same scratch Capture settings and `LOCALAPPDATA`. The hold was still held 3 s after the kill;
  it was released **126 ms** after the old desktop's launch, once (one release in the fixture's log), and the record was
  removed (pass). That candidate 15's start-up sweep ran it, and not a request from the host on connecting, is
  ARGUED (the host cannot run a desktop's programs; either way candidate 15 read and released candidate 16's
  record). The first attempt failed on this agent's script, not
  the product: both desktops were given one catalog, and the killed desktop's `.headless-lock` made the second
  refuse to start ("Headless catalog is already leased"); each desktop now has its own catalog
  (`rollback-desk-first-attempt.jsonl`).
- No saved file's format changes (the lane's 8.4, rule 56): hold records, `holds.json`, `holds-ui.json`,
  `holds-state.json`, `holds-desktop.json` and the Capture settings are written as before.

### The Pi payload (MEASURED)

The deploy's cross-build (`cross-build.sh`, WSL Debian, `cargo build --locked -p strehl-capture
--no-default-features --release --bin strehl-capture-headless --bin strehl-sony-ptp --target
aarch64-unknown-linux-gnu`) at 08840c436: exit 0, "Compiling strehl-capture", no warning. In
`C:\strehl-scratch\impl\integration\c16\pi\` with `SHA256SUMS.txt`, laid out as `c8\pi\`:

| File | SHA-256 | Against |
| --- | --- | --- |
| `strehl-capture-headless` | `ed5946aafd4a43d46503a909f1b7a3a86a500ce016f779f86445caac726cf58f` | **changed**: installed `bc2bffff...6daf` (candidate 8); the lane's 5039c5f38 build `06400428...f8c1` |
| `strehl-sony-ptp` | `fa00af42953cf4ee024e7fd434154712fb8ab5fa6056ea0b91b316a69b944501` | unchanged |
| `deploy\deploy-pi.py` | `59d50ef6...` | unchanged since candidate 8 |
| `deploy\pi-install.py` | `e2a14bc4...` | unchanged since candidate 8 |
| `deploy\systemd\strehl-hold-watchdog.service`, `.timer` | `44d8755c...`, `2595bcf3...` | unchanged |

**Why the host differs from the lane's build:** only the words. The phone page is built into the host
(`include_bytes!("../web/app.js")`). A control cross-build of 6994c39a5 (the three merges, without this agent's
word change), in a worktree of its own, gave `strehl-capture-headless` **`06400428a423...f8c1`, the lane's hash
byte for byte**, and the same bridge. So the merges add nothing to the host, the build does not depend on the
worktree's path, and the only change from the lane's binary is `app.js`'s new words (MEASURED).

### The desktop and the phone page (MEASURED; pictures)

`shots16.py` (GPU lock): the c16 demo host with one hold, Fan, `on: desktop`, settle 300 s; the holder the
packaged desktop launched through `scripts/strehl-control.py` with scratch settings; one 3-plane stack; then,
while the hold was kept, separate packaged instances (each its own settings folder with no hold definition and
its own `LOCALAPPDATA`, so none could apply or release Fan) took offscreen screenshots of the Capture step at
1680, 1440 and 1060 wide, 1050/900/720 and 1600 high. Then Release now through the holder: the fixture
released, host row `by_hand`, no alert. The row stayed `held` through all six screenshots.

- **The row** (kept: `pictures/capture-kept-1680x1600.png`, `-1440x1600`, `-1060x1600`): under Holds, "Fan held
  for the next stack until 00:34 (5 min left): a Start before then begins without its settle; after that it is
  released. A shut-down waits (up to its time limit) until it is given back; a sleep starts giving it back and,
  if Windows does not leave it the time, finishes when the PC wakes; a power cut leaves Fan held until the PC
  starts again and Strehl or its receiver runs: press Release now and wait until it reads released before you
  switch off", its own **Release now** on the line below, then the plan's line "Fan held for the capture; Fan
  kept from the stack before, so no settle". These are section 9's words with the change above. The count-down
  is the "(5 min left)" in the row; the row is drawn as the other plan rows, square and ruled, and wraps inside
  the column at every width; nothing clips. At 1050, 900 and 720 high the Holds step lies below the plan
  column's fold (the column scrolls), as before.
- **Not from this change:** at 1060 wide the depth rail's "SCALE" label overlaps its +1 and +16 buttons. The
  diff does not touch the rail (`capture-station.rs` gains only the `holds-kept` fixture hook), so this predates
  candidate 16 (ARGUED from the diff; candidate 15 not rendered at that width here).
- **The phone page, rendered for the first time** (headless Edge with its own scratch profile, from the demo
  host's own address; `pictures/phone-kept-430.png`, `-800.png`; `phone16.py` also rendered 390): the kept row
  shows the full words and a **Release now** button. **Finding:** the row's text sits in a narrow column
  beside the button (about 80 px wide at 430 px, about 125 px at 800 px), so the sentence runs to about 30
  short lines. Readable, but cramped. The cause looks like the row's grid, shared with the hold's other rows,
  which the longer words of rounds 2 and 3 make show (ARGUED, not traced). Not blocking; not fixed here. At 390 and 430 px the page itself is wider
  than the window (the jog buttons and "Select subject" run off the right edge); that layout is not in this diff
  (ARGUED), and headless Edge does not emulate a phone's viewport, so a real phone may differ (UNVERIFIED).

### Smoothness (MEASURED, rule 51, desktop)

`smooth16.py` (`scripts/check-smoothness.py run`, offscreen, 1680x1050, the built-in scrub, zoom and pan, the
GPU lock per run), no hold configured. B is candidate 15's package, N candidate 16's. Two cells: **capture**
(`--capture-fixture flight`: Capture's plane strip and plane picture) and **develop** (`--route develop` on a
scratch copy of the owner's harlequin run, as candidate 15's check). Order B B N N B N, then N B B N per cell.
The machine quiet before every run: `idle.ps1` `idle_s` 3,126 to 3,399, `wow=0`, `cpu_load` 0 to 6 %, 23:54 to
23:58; nothing else of this agent running. (A first try of the capture cell with `--capture-fixture plan` was
stopped after four runs: the plan fixture has no plane strip, so the harness marked every phase invalid; those
runs were deleted.) p95 / p99 in ms, the median of five runs per arm, the five runs' range in brackets:

| Cell, phase, metric | B (candidate 15) | N (candidate 16) |
| --- | --- | --- |
| capture, scrub, frame time | 3.07 / 3.34 (2.87 to 3.27 / 3.03 to 3.84) | 2.92 / 3.21 (2.89 to 3.08 / 3.14 to 3.44) |
| capture, scrub, latency | 18.55 / 19.55 | 18.52 / 19.29 |
| capture, zoom, frame time | 1.42 / 1.84 | 1.55 / 1.82 |
| capture, pan, frame time | 1.51 / 1.76 | 1.43 / 1.57 |
| capture, pan, interval | 17.32 / 17.68 | 17.31 / 17.49 |
| develop, scrub, frame time | 0.92 / 1.14 (0.89 to 1.08 / 1.05 to 1.27) | 1.01 / 1.13 (0.87 to 1.09 / 1.10 to 1.21) |
| develop, zoom, frame time | 1.38 / 2.19 (1.26 to 1.71 / 1.92 to 3.41) | 1.44 / 2.13 (1.12 to 1.50 / 1.92 to 2.49) |
| develop, zoom, latency | 15.69 / 15.77 (p99 14.82 to 18.00) | 15.74 / 16.32 (p99 14.60 to 18.37) |
| develop, pan, frame time | 0.90 / 1.05 (0.82 to 1.14 / 1.01 to 1.42) | 1.08 / 1.23 (0.89 to 1.14 / 1.01 to 1.33) |
| develop, pan, interval | 17.14 / 17.25 | 17.19 / 17.48 |

All rows in `results/smooth-table.txt`. The gate (`compare`): capture, 7 of 7 pairs pass (two A/A, five B
against N). Develop: the five B against N pairs pass; one A/A pair (B 07 against B 08) **fails**, zoom latency
p99 15.41 to 18.00 ms against a limit of 17.95, a single sample of 25, as candidate 15's one failed pair. **No
regression** (ARGUED): every N median lies inside or at the edge of B's own range, and the only failed gate is
B against B. **Peak memory** (one extra run per arm and cell, a psutil sampler every 100 ms on the arm's
`Strehl.exe`; these runs not timed): capture B 874.8 MB working set / 1,292.9 MB private, N 875.3 / 1,292.0;
develop B 1,806.2 / 2,388.9, N 1,831.1 / 2,452.8 (one run each, so +25 and +64 MB on develop are within what a
single run can vary: UNVERIFIED as a difference).

### The payloads

- **PC:** `C:\strehl-scratch\impl\integration\c16\package\`, from `scripts/package-desktop.ps1` at 08840c436
  (exit 0, 8 min 5 s, its own version probes passed). The source snapshot equals the head's `crates`
  (`git diff --no-index`, exit 0). Receipt `desktop-package.json`, 9 files, 0 mismatches.
  - Build **`desktop-273690463d57a228`**. `Strehl.exe --engine-worker --version` and `strehl-cli.exe --version`
    each give `strehl 0.1.0-alpha.6 (desktop-273690463d57a228)`, exit 0.
  - `Strehl.exe` `86dd48a3310f6624f5f30cea71b3c60056cfdb55633e20d9f88197b863729a06`.
  - `strehl-cli.exe` `1c7888632a2decdab01167a4a396fb3a267dff21a5954bb673496b6da7faf94f`.
  - `strehl-raw-archive`: unchanged (`c10\strehl-raw-archive.exe`, `aab57bf8...`): `strehl-raw-codec` is not in
    the diff.
- **Pi:** `C:\strehl-scratch\impl\integration\c16\pi\` (above).

**What changes at install:** on the PC, `Strehl.exe` (desktop, receiver and watchdog helper) and
`strehl-cli.exe` in `%LOCALAPPDATA%\Programs\Strehl`; on the Pi, `strehl-capture-headless` (and the phone page in
it). Not the bridge, not `strehl-raw-archive.exe`, not the receiver's start script, not `holds.json`. For the
owner: after a stack the Heating hold stays on for up to its settle (15 minutes) for the next stack, and a
Start in that time begins without the settle; the kept row shows the time left, the words above and Release
now; leaving Capture no longer releases a kept hold (the host's clock does); a sleep or a shut-down gives the
desktop's holds back first; the receiver gives back at log-on any hold a stopped desktop left.

### Install (for the rig agent, on the owner's word)

**Together, in one sitting, with no capture between:** the Pi first, then the PC, as candidate 10 was. Either
order is safe for a few minutes: candidate 15's desktop with the new host shows a kept hold as held to its cap,
and the new desktop with the old host behaves as candidate 8 (MEASURED above).

**Before either:** no hold on, kept or standing. A kept hold is on for up to 15 minutes after each stack, and
`deploy-pi.py` refuses while any hold may be on: press Release now on the kept row, or wait out its time, and
read the thermostat back at 21 C.

**The Pi** (the candidate 8 / 10 install):
1. Check `c16\pi\` against its `SHA256SUMS.txt` (all OK; host `ed5946aa...`).
2. `python C:\strehl-scratch\impl\integration\c16\pi\deploy\deploy-pi.py HOST install
   C:\strehl-scratch\impl\integration\c16\pi` (the same SSH options as before). Expect host `bc2bffff56ac` ->
   **`ed5946aafd4a`**, bridge `fa00af42953c` unchanged, a backup `/root/strehl-before-deploy-<time>`, and the host
   restarted. The watchdog units are unchanged.
3. The host answers; its `holds.json` (`settle_s` 900) is byte-equal to before.

**The PC** (as candidate 15's install in `rig-day7.md`):
1. Nothing in progress: `idle.ps1`, the receiver idle, no desktop window open (never close the owner's).
2. Check the package against its receipt (0 mismatches; `Strehl.exe` `86dd48a3...`).
3. Back up: `robocopy "%LOCALAPPDATA%\Programs\Strehl" "%LOCALAPPDATA%\Programs\Strehl-backup-<yyyymmdd>-pre-c16"
   /E` (it holds candidate 15, `desktop-5a08dae8bbe8f782`).
4. Hash the owner's files (the list in `rig-day7.md`), and list `%LOCALAPPDATA%\Strehl\holds\`: expected
   empty of hold records. The new receiver sweeps that folder at its start and releases any record whose owner
   is gone.
5. `pwsh -NoProfile -File "%LOCALAPPDATA%\StrehlCaptureReceiver\Stop receiver.ps1"`.
6. `robocopy C:\strehl-scratch\impl\integration\c16\package "%LOCALAPPDATA%\Programs\Strehl" /E /XD source`.
   The firewall rule and the shortcuts stay as they are; the start script needs no change.
7. Check the installed files against the receipt; `strehl-cli --version` gives `desktop-273690463d57a228`.
8. `pwsh -NoProfile -File "%LOCALAPPDATA%\StrehlCaptureReceiver\Start receiver automatically.ps1"`; port 8789
   answers `/api/status`. Its log shows the sweep ("hold sweep: ..." or nothing when there is no record).
9. Hash the owner's files again: equal.
10. Then the rig acceptance night (`session-hold.md` section 6, steps 1 to 17) and the owner's short acceptance
    (a real sleep, a real shut-down, Release now then shut-down at once).

**Roll-back to candidate 15 and candidate 8's host, together:** first no hold on (Release now; deploys refuse
otherwise). Pi: `python ...\c16\pi\deploy\deploy-pi.py HOST rollback --latest` (the newest
`/root/strehl-before-deploy-*`, candidate 8's host). PC: the Stop script, then `robocopy
"%LOCALAPPDATA%\Programs\Strehl-backup-<yyyymmdd>-pre-c16" "%LOCALAPPDATA%\Programs\Strehl" /E`, then the Start
script. A hold left by candidate 16 is released by candidate 15 at its start: the host's start-up sweep (364
ms) and the desktop's (126 ms), MEASURED above. After a roll-back, a stack's hold is released at its end
again.

### Not proven

- **A real sleep, shut-down, restart or log-off** with a kept hold: not run (notices by handle to test windows
  only). The owner's short acceptance shows it, and whether the owner's real main window ends the process
  before the hidden window's release is done.
- **The rig acceptance** (section 6, steps 1 to 17, with the R1 case at step 17), and the host's aarch64 test
  binary on the Pi (step 8). Linux was run on x86_64 WSL, serially only.
- **This agent's word change** has had no second reader.
- `rule.py` (62 runs) and the lane's mutation controls (17 of 17) were not rerun on candidate 16's binaries;
  the lane ran them on its frozen binaries of the same host code (the merge adds nothing to the host binary but
  the words, MEASURED by the control cross-build).
- The phone page on a real phone; its cramped kept row (above).
- The other masters (DERIVED from the diff); smoothness with a hold kept (the cells have no hold).
- The scenarios ran the debug host, agent and fixture of 08840c436 beside the release desktop; the release host
  is the Pi's.
- Open from the lane and the review, unchanged: a hold program left suspended if its owner is killed between
  its start and its job (harmless to the heating, `session-hold.md` 9.4); a forced update restart does not
  wait; put back by hand and held again by hand during the kept time is taken over with no settle (8.6); the
  installed risk that a PC put to sleep or shut down while a hold is applied leaves the heating held is what
  this candidate reduces, not removes (a power cut still leaves it held until the PC starts again).

**Processes:** every host, desktop, receiver, helper, fixture and browser this agent started was stopped by its
script or seen gone (checked by image path at the end); none was left. The owner's receiver (pid 73368) and
browser were not touched.

**Scratch kept** (154 MB): `C:\strehl-scratch\impl\integration\c16\package\` and `c16\pi\` (the payloads), the
scripts' logs and small reports, the suite logs (`c16\checks\`), the pictures (`c16\pictures\`), and
`c16chk\out\c16-prod\` (the render's log and hash; the master and cache deleted by the script). Deleted: the
build folders (`c16\target-ui`, the worktree's `target`, including `wsl-cross`), the host programs (`bins15`,
`bins16`), the `wt-c15` and `wt-pre` worktrees, every scenario and smoothness scratch folder, a `git archive`
of main, and the WSL copy.

## Candidate 17 (2026-12-16, evening): the measured step offered, one file on (not installed)

(Second pass, the same evening: on the root's word `impl/hold-close` joined, and the package was rebuilt as
`desktop-fc8611a18cf28ab6`. Checks A to E below are the first pass, on `desktop-c23b062ec84cecd3`; the
section "Second pass" repeats what the new package needed. G and the install steps are the second pass's.
The owner said yes to the one-file switch-on at 22:20, after looking at the check page.)

Candidate 17 is candidate 16 (installed on the PC and the Pi at 05:10 on 2026-12-16, `rig-night7.md`) and on
main, plus three lanes. **The measured step offered in Capture**, off by default (`impl/step-offer`, three review
rounds). **"Both in one file" on by default** in the Export station (`impl/gain-map-on`; not reviewed
independently; check D below is that review). **Desktop only: no Pi payload.** Nothing was installed. Every
desktop ran headless through `scripts/strehl-control.py` with scratch Capture settings (a dead-end controller,
127.0.0.1:9), catalog, presets and `LOCALAPPDATA`; no host, receiver, camera, thermostat or owner's file was
reached. The owner's presets file and two of the owner's runs (harlequin, scarab) were read once and copied to
scratch. Scripts are under [integration/c17/](integration/c17/), results in `results/`, pictures in
`pictures/`; scratch in `C:\strehl-scratch\impl\integration\c17\`.

**Merges** on main 86e2194aa (`impl/integration` fast-forwarded from ec7055d69, candidate 16's record), each
`--no-ff` after a dry run (`git merge-tree --write-tree --name-only`, exit 0, no conflict listed):

| Commit | Branch at | What |
| --- | --- | --- |
| edeadd6d2 | `impl/step-offer` 3258e92a7 | the offer, its tests, record and scripts |
| cb1846a70 | `impl/review-step-offer` f55ac2874 | the review's record, scripts and round 3 tests |
| 4a18c9c56 | `impl/gain-map-on` 3bc0cf371 | 202c5c944 the switch-on alone; 329237be0 and dfc80195b the cost words at the choice; 0715c343f and 3bc0cf371 the record |

**No conflict, so nothing was resolved by hand.** The review branch had merged the lane's head itself
(769c754a9), so git kept the lane's code and the lane's copies of the reviewer's round 1 and 2 tests. The
review's own copy of the round 2 tests (4f5174ae0, 268 lines) gave way to the lane's (266 lines), as on the
review branch. New from the review branch: its records and the round 3 tests on 3258e92a7
(`capture-step-offer-review3-tests.rs` and its five-line `mod` hook in `capture-workspace.rs`), which the lane
never had. They run in the suite below.

**202c5c944 is its own commit but not the last code commit:** 329237be0 and dfc80195b follow it on the lane's
branch, and only `commit -F` and `merge --no-ff` were allowed here, so it could not be moved. **A revert of it
alone applies cleanly** (VERIFIED: `git merge-tree --write-tree --merge-base=202c5c944 HEAD 202c5c944^`, exit
0; the result differs from the head in exactly 202c5c944's 10 files, `--stat` equal to `git diff 202c5c944
202c5c944^`).

### A. The diff and the engine (VERIFIED, MEASURED)

`git diff --stat ec7055d69 4a18c9c56 -- crates Cargo.lock Cargo.toml scripts tools third-party`: 27 files.
`strehl-ui` 22 (the offer and its tests; the switch's words and one test), `strehl-edit` 2 (main's new example
`step-pair-develop.rs`; the switch's default in `finish-switches.rs`), `strehl-cli` 1 (`develop_cmd.rs`: the
refusal's words), `scripts/check-defaults.py`, `scripts/strehl-control.py`. **Nothing under
`crates/strehl-capture`** (`git diff --stat ec7055d69 HEAD -- crates/strehl-capture`: empty), nor
`strehl-core`, `strehl-raw`, `strehl-gpu`, `Cargo.lock`, `Cargo.toml`, `tools/` or `third-party/`. The
`strehl-edit` and `strehl-cli` changes reach exports only, never a render.

**The witness master** (`render-gear17.py`, a copy of c16's with a 33 GB start rule, the owner away and a
watchdog of its own at 10 GB): the packaged `strehl-cli.exe` (`desktop-c23b062ec84cecd3`), the product stack
`stack-1796903300319-8919`, GPU fold, default settings, a fresh private cache, the GPU lock,
`STREHL_DECODE_THREADS=4 STREHL_READ_AHEAD_MB=1024 STREHL_PYRAMID_WORKERS=2`. 34.1 GB available at the start,
`idle_s=32,413 wow=0`. Exit 0, 53.1 s, least available 20.2 GB, the capture's listing unchanged: **master
`dbbd6f276db58b78aba96fac9b71fd86086e8837677df3a23ca37862e0023d60`, candidate 16's byte for byte.**

### B. Suites (MEASURED at 4a18c9c56)

`checks17.sh`: one target folder (`c17\target`, shared with the package), `CARGO_BUILD_JOBS=8` (owner away),
`CARGO_INCREMENTAL=0`, every `STREHL_*` unset, never `-q`, each exit code written before any filter;
"Compiling" of `strehl-edit`, `strehl-capture`, `strehl-ui` and `strehl-cli` in the build logs, "Checking" in
clippy.

| Suite | Exit | Result | Against candidate 16 |
| --- | --- | --- | --- |
| `strehl-ui` (GPU lock) | 0 | **1937** passed, 62 ignored | +34 passed, +1 ignored: the offer's tests and the reviewer's (one kept `#[ignore]`: main's own hole, "found, not fixed") |
| `strehl-edit` | 0 | **255** passed, 4 ignored | the same |
| `strehl-cli` `--lib --bins --tests` (GPU lock) | 101 | lib **670** passed, **13** failed, 31 ignored; test targets 7 passed | **the same 13 names** as candidate 16's list, no other |
| `strehl-cli` `--no-run` (all targets) | 101 | the example `native-cfa-develop` (`missing field body`) | the same |
| host (`strehl-capture`), source unchanged | 101, then 0 | first run 295 passed, 2 failed (`hold::tests::the_desktop_releases_a_hold_its_host_no_longer_asks_for`; `worker::program_tests::a_lower_bound_age_is_not_held`, "elapsed < 1500 ms"), beside this agent's desktop exports and another lane's tests (`cpu_load` 42 to 62 %). Each alone: pass. The whole suite again, quiet (`cpu_load=2`): **297** passed, exit 0 | candidate 16's 297 |
| clippy `-D warnings` | edit 0, ui 0, cli 101 | cli: the same 32 findings as candidate 16's list (paths and line numbers aside) | the same |
| fmt `--check` | edit 0, ui 0, cli 1 | cli: the same 9 files | the same |

Two load-sensitive host tests join the open list's names; the host's code is not in this diff.

**`scripts/check-defaults.py`** (MEASURED): **exit 1, 14 undeclared**, as candidate 16; the same partition
line. The diff adds no `STREHL_*` read. The one change in its output is `STREHL_GAIN_MAP`'s declared default
("on (since lane gain-map-on ...)"). The offer adds a settings file, `capture-step-offer.json`, not a switch.

### C. The measured step on the packaged desktop (MEASURED; VERIFIED by test where said)

- **Off against candidate 16** (the lane's `step-offer/shots.py`, `--base` candidate 16's `Strehl.exe`, a
  scratch copy, `86dd48a3...`; `--lane` the package; fixtures `plan`, `plan+calibrated`, `plan+readout`; no
  option file). **The rule:** outside the inspector body every pixel is equal; inside it, candidate 17's rows
  are candidate 16's moved down by the option's row, with a channel difference of at most 3 of 255 (text drawn
  at another sub-pixel phase); the scroll bar's thumb is shorter; nothing else. At **1680, 1440 and 1060 wide,
  1800 high** (`results/so-shots-off-1800.log`): 9 of 9 equal outside the body box; inside, moved down **35
  rows**, at most 2 or 3 of 255, in 8 of 9. The ninth (`plan+readout`, 1060) also differs in "Ends about 20:01"
  against "20:02": the two pictures were taken a minute apart (seen in the crop). At the window heights the
  lane used (1050, 940, 900; `results/so-shots-1050.log`): 8 of 9 differ only in the scroll bar's 20 to 65
  pixels; in `plan` at 1680x1050 the option's row is on screen and the window's foot cuts the moved rows, and
  "Ends about" again shows the minute
  ([picture](integration/c17/pictures/off-plan-1680x1050-c16-left-c17-right.png)).
- **On** (option file `{"offer": true}`; fixtures `plan+step-offer`, `-used`, `-marked`; 1680, 1440 and 1060
  wide, 1700 high; `so-crops.py`): all nine render, exit 0. Each 1680 crop (the rightmost 350 columns, as the
  lane cropped) against the lane's after-review picture of the same state: **every row above 1083 is equal**;
  the 3,139 to 3,224 differing pixels lie in rows 1083 to 1589, the fixture's clock times ("Calibrated 17:00"
  against "19:40", the test shot's time, "Ends about") and the scroll bar. The offered block reads, at 1060
  wide, "MEASURED STEP · OFFERED / Step 12 still covers the measured depth: 65 planes instead of 96, Start 47
  and End 53 units further out so the subject's ends are seen in focus, about 2 minutes less. It is coarser
  than the steps that keep all the detail (up to 9 here) and can cost a little fine detail, most in the
  brightest areas. / Use step 12 · KEEP MINE": the record's words, wrapped inside the column, nothing clipped
  ([offered 1680](integration/c17/pictures/c17-plan-step-offer-1680x1700-inspector.png),
  [in use](integration/c17/pictures/c17-plan-step-offer-used-1680x1700-inspector.png),
  [hand marks](integration/c17/pictures/c17-plan-step-offer-marked-1680x1700-inspector.png),
  [offered 1060](integration/c17/pictures/c17-plan-step-offer-1060x1700-inspector.png)).
- **Use, then Accept all** (VERIFIED by test on the candidate's source, `results/ui-use-accept.log`): 7 passed,
  1 ignored (main's hole): `accept_all_takes_the_calibrations_values_and_the_line_is_offered_again`, the
  review's `r1_`, `r6_`, `r7_`, `ending_a_use_leaves_an_exposure_hold_the_owner_set_before_it`,
  `use_is_held_through_a_later_calibration_groups_included`, and
  `the_measured_step_is_offered_used_and_kept_through_the_interface`.
- **The plan after Use against the same values typed** (VERIFIED by test, in process): the review's
  `review_probe` (`results/ui-review-probe.log`) drives the camera host's own session code (the simulator) once
  with Use and once with the plan intents a hand edit sends: both leave the host's plan
  `{"approach":128,"capture_timeout_s":120,"end":37817,"settle_ms":500,"start":37053,"step":12}`,
  `plans_equal=true`. Use holds the bounds (as "Mark start here" does); the hand path's `UseSubjectBounds`
  does not. **Not shown on the packaged desktop against a host process:** a fixture sends nothing to a host,
  and the demo host's camera writes no RAWs, so no calibration can finish and no offer can be reached there
  (`backend.rs`, `Demo::capture`: `"files": []`). UNVERIFIED in that form.

### D. The gain map: the independent check of `impl/gain-map-on`

**The read, line by line** (202c5c944, 329237be0, dfc80195b):
- **The code is right.** `switch!(gain_map_offered, GAIN_MAP, "on", true)`: unset, empty or `on` is on; `off`
  is off; any other value is reported once and read as on (`read()`, unchanged). The desktop (`offered()`), the
  agent export (`with_gain_map`) and the command line (`develop_cmd.rs`) all read that one function; their
  refusals now name `STREHL_GAIN_MAP=off`. The test override is thread-local, and the one test that sets it off
  now clears it after its last assertion. The cost line is a constant shown only under the chosen choice; no
  widget or layout change. I found no fault in the code.
- **Words, small:** `docs/export-formats.md` says "at full size it needs about 1.5 to 1.8 GB more memory". The
  timing's table gives 1.53 to 1.99 GB more private bytes against either plain file (the moth: 6.53 against
  4.62 GB is 1.91); the sentence comes from the timing record's own plain reading. It also calls "12 to 25 %
  less" MEASURED where the timing record calls it DERIVED (separate runs).
- **The lane's record, small:** "the station's time estimate counts a one-file export as an SDR plus an HDR
  export. That is 12 to 25 % above the measured time". With the one file at 0.75 to 0.88 of the pair, the
  estimate is 14 to 33 % above it. Record only; no code.
- **For the root:** 202c5c944 removes from `docs/export-formats.md` the sentence that the choice "waits on a
  look at a real HDR screen". The lane records the owner's look ("it looked good", a recheck promised). The
  switch-on stands or falls on the owner's yes, which this candidate does not have.

**The identity, rerun on the packages** (`gm/ident.py`, the lane's script with paths changed;
`results/gm-ident.txt`, MEASURED): the owner's presets copied (Web, HDR, Print and an sRGB twin of Web,
ticked), the station's batch. **B (candidate 17, unset) against A (candidate 16)** on the harlequin and the
scarab, **D (candidate 17, `STREHL_GAIN_MAP=off`, Web marked) against C (candidate 16, marked)** and D against A:
16 pairs, the same names and sizes (harlequin HDR 40,123,378, Print 361,310,458, Web SDR 4,533,595, Web
4,095,305; scarab 30,411,297, 361,310,458, 2,550,523, 2,572,689 bytes, as the lane's), **equal byte for byte
apart from the date of writing**: 2 to 4 bytes in each AVIF, 6 to 12 in each TIFF, all inside the date
strings. The ticked summaries and result lines are equal; `one_file` hidden in candidate 16, offered in B; no
marks file made, no `gain_map` in catalog or presets, the run copies unchanged. **The comparison catches one
byte** (`gm/control.py` on a Web AVIF and a Print TIFF of B): one byte flipped outside the dates fails; one date
digit changed passes; the file against itself passes (CONTROL PASS, both).
- A first attempt lost arm B: one helper `snapshot` returned exit 1 with nothing on stderr after the batch had
  written all four files, under the suites' load; the desktop then shut down by the script's `finally`. No
  crash was logged (Windows Application log). `lane.py`'s `snapshot` now tries three times and prints the
  helper's reply; the rerun needed no retry. Cause UNVERIFIED (`results/gm-ident-first-attempt.log`).

**The command line** (`gm/cli.py`, `results/gm-cli.txt`, MEASURED): HDR AVIF, SDR AVIF and TIFF of the
harlequin from candidate 16's and 17's `strehl-cli.exe`: identical SHA-256 (`b0c73861...`, `860a8aad...`,
`4e786803...`, the lane's). `--gain-map`: candidate 16 exits 1 ("behind STREHL_GAIN_MAP=on"); candidate 17
unset exits 0 with a `tmap` file; **candidate 17 with `STREHL_GAIN_MAP=off` exits 1** ("--gain-map is switched
off here (STREHL_GAIN_MAP=off; lane d6-gainmap)"), no file.

**The choice and its cost words** (`gm/shots.py`, `results/gm-shots.txt`): candidate 16, marked or not, and
candidate 17 with `off`, marked: **0 pixels differ** in the whole window. Candidate 17 unset against candidate
16: 2,575 pixels, all in the Range row (the third choice). Marked: the Range row reads "HDR · SDR · Both in one
file", and under it "One AVIF: SDR screens show the SDR picture, HDR screens the HDR one. Takes about 1.6 to
1.8 times as long to write as one SDR file, less than writing the SDR and HDR files separately. Up to 1.7 times
the size of the HDR file." ([crop](integration/c17/pictures/station-on-marked-x1340-y560-s340x400.png)).

**One "Both in one file" export at the Web size** (from E's step 1, 6,415,452 bytes; `gm/decode17.py`,
`results/gm-decode.txt`): brands `avif mif1 miaf tmap`. **As SDR:** libavif 1.4.0 (in imagecodecs) decodes
its primary image to arrays equal to the plain SDR Web export of the same photograph and preset (B's "Web SDR"),
1697 x 2546 (MEASURED). The lane d6-gainmap's own parser lists the `tmap` item, the `altr` group [2, 1] and an
alternate headroom of 0.13 (the harlequin's, as d6 recorded). **As HDR: not shown.** It needs libavif's
`avifgainmaputil tonemap`, as d6 used. The tool (libavif 1.4.2 `windows-artifacts.zip`, SHA-256 `cb2d9fea...`,
d6's) was fetched into scratch, but running it was refused to this agent by the permission system; it was not
worked round, and the download was deleted. The HDR side rests on d6's record (MEASURED there on the same
writer) and is UNVERIFIED here.

### E. Rule 56 round trips and the roll-back (MEASURED)

- **`capture-step-offer.json`** (the lane's `step-offer/roundtrip.py`, `--lane` the package, `--installed`
  candidate 16's copy; `results/e-roundtrip-rollback.log`): candidate 17 turned the option on (`{"offer":
  true}`), a later field was added by hand; **candidate 16 started on that folder**, read its own planner file
  as before (`stillness_probe` true), had no `step_offer` key, no notice, and **left both files byte for
  byte**; candidate 17 read the option back on and, turning it off, kept the later field (`{"offer": false,
  "later": {"kept": 1}}`). Passed.
- **A preset that chose "Both in one file"** (the lane's `rt.py`; `results/gm-rt.json`): candidate 17 wrote a
  one-file Web export (6,415,452 bytes, `tmap`) and both marks files; candidate 16 opened with no error, showed
  Web as "AVIF · Rec.2020 PQ" and the choice hidden, wrote an HDR file with its note, saved presets and catalog
  and left both marks files byte for byte; candidate 17 then showed the choice and the one-file history again;
  with `off` it showed what candidate 16 showed and wrote nothing. **16 of 16 checks pass.**
- **Roll-back** (`gm/rollback17.py`; `results/rollback.json`): candidate 17's package copied into a scratch
  install folder; it turned the option on, exported Web as one file, and shut down. **Candidate 16's package
  copied over that folder** (its programs `86dd48a3...` and `1c788863...` read back): it **started**, opened the
  photograph with no error, showed Web as HDR with the choice hidden and the one-file export in its history,
  and left the presets, both marks files, the Capture settings and the option's file byte for byte (the
  catalog too). Candidate 17 copied back read the option on and Web as one file. 8 of 8 checks pass.

### Second pass: `impl/hold-close` joins (the root's word, 21:36)

**Merges** on 953a2edec, each `--no-ff` after `git merge-tree` (exit 0, no conflict): **de7a335d9**
`impl/hold-close` cb0c81652 (code 04b2c714d, 2fd6b0141, 736f00f26; records e58a1e8d9, cb0c81652), and
**174d9054a** `impl/review-hold-close` 861d6bc43 (records only; nothing under `crates` or `scripts`). Then
164d24ee4 (this agent: words, the switch's declaration, the gain-map doc slips; below). The diff adds
`hold-desktop.rs` and `hold-session-tests.rs` in `strehl-capture`, and six `strehl-ui` files.

**The Pi (VERIFIED).** `hold-desktop.rs` is `pub mod desktop` of `hold.rs` with no `cfg`, so it is compiled
into the library the host links. Its `Agent` has no non-test caller in `strehl-capture` (ARGUED by reading, as
the lane said). The deploy's cross-build of the merged head (`cross17.sh`, WSL Debian, `--locked
--no-default-features --release --target aarch64-unknown-linux-gnu`, "Compiling strehl-capture", exit 0;
`results2/cross17.log`) gives `strehl-capture-headless` **`ed5946aafd4a43d46503a909f1b7a3a86a500ce016f779f86445caac726cf58f`**
and `strehl-sony-ptp` `fa00af42953c...4501`: **the installed candidate 16 Pi payload byte for byte. No Pi
payload.**

**Saved state (VERIFIED from the diff):** the close adds no file, field or serialised type; it reads one
switch, `STREHL_HOLD_CLOSE` (only `off`, trimmed, any case, turns it off). Rule 56 is not engaged by it.
`scripts/check-defaults.py` listed it undeclared (15); it is now declared (164d24ee4), so **exit 1, 14
undeclared**, as candidate 16.

**Suites on 164d24ee4** (MEASURED; `checks17.sh` with the host's two feature sets added; `CARGO_BUILD_JOBS` 4
while the owner was at the PC, 8 once away; `results2/checks-progress.log`). The first independent full run
of hold-close's code (the review ran its own tests only):

| Suite | Exit | Result |
| --- | --- | --- |
| host, default features | 0 | **309** passed (297 + 12 new) |
| host, `--no-default-features` | 0 | **309** passed |
| `strehl-ui` | 0 | **1945** passed, 62 ignored (1937 + 8 new) |
| `strehl-edit` | 0 | **255** passed, 4 ignored |
| `strehl-cli` `--lib --bins --tests` | 101 | lib 670 passed, the same 13 failures by name; 7 test-target tests pass |
| clippy `-D warnings` | edit, ui, capture (both) 0; cli 101 | cli: the same 32 findings |
| fmt | edit, ui, capture 0; cli 1 | cli: the same 9 files |

No timed test failed this time.

**The package** was replaced (the first, `desktop-c23b062ec84cecd3`, looked at and deleted; nothing ran from
it): G below.

**The close on the packaged `Strehl.exe`** (MEASURED; `results2/hc.log`). The lane's `hold-close/e2e-close.py`
and the review's `attacks.py`, with `--exe` the package and `--bin` debug host programs of 164d24ee4
(`bins17.sh`: the demo host, receiver, hold fixture and desktop agent). Each run had a scratch port, Capture
settings, catalog, `LOCALAPPDATA` and a fixture state file for the hold (never an appliance). Messages went only
to the test desktop's own windows, found by process id and image path:
- `e2e-close.py`: **5 of 5 pass, exit 0.** Window close: gone 684 ms after it, released 65 ms after it, the
  host's row `released` `by_hand` from the first read, log "Heating: given back; the host has it", the next
  stack unmarked, held afresh and kept (settle 90.08 s). `shutdown`: 806 ms, 317 ms, the same. Release fails:
  `held`, then `unknown` from 12.9 s, the alert, the next stack marked `over_unsettled`. Killed: released by
  the helper after 2,010 ms, `unknown`, marked. `STREHL_HOLD_CLOSE=off`: released by the helper after 2,025
  ms, `unknown` from 13.2 s, the alert, marked `over_unsettled`, released at `capture_end`.
- **The off value is candidate 16's close:** the same window scenario on candidate 16's `Strehl.exe` (a scratch
  copy) fails the script's clean-close check, as on main, with the same outcome as `off`: released by the
  helper after 1,994 ms, `unknown` from 13.0 s, the alert, the next stack marked `over_unsettled`, released at
  `capture_end`, settle 90.10 s.
- `attacks.py`: **11 of 11 pass, exit 0** (the lane's copy holds eleven: the review's nine and two added). A
  session end 0.5 s into the close's release: the query held 2,563 ms, the release done 82 ms inside the
  block. A sleep: held 1,513 ms. A session end first, then the close: one release, done 94 ms before the end
  returned. Closed twice: gone 170 ms after the second. Minimised: gone 719 ms, `by_hand`. Host down: gone
  5,389 ms after (Unconfirmed; the 3 s wait for a fresh read). Release now, then close: waited, `by_hand`.
  300 ms before the kept end and 400 ms after it, and the sweep: `between_stacks`, one release, next stack
  kept. During a capture: left as before (`desktop_lost` mark, the helper's release).
- No journal carried the fixture's token or arguments (`journal_leaks` empty).

**C, D and E again on the new package** (MEASURED; `results2/cde.log`):
- C, off at 1680, 1440 and 1060 wide by 1800: **9 of 9** equal outside the inspector body; inside, moved down
  35 rows, at most 3 of 255. On states: all nine render; at 1680 every row above 1083 equals the lane's
  pictures (the rest is the fixtures' clock times and the scroll bar).
- D, reduced: arms A and B on the harlequin (Web, HDR, Print, Web SDR): **4 pairs** equal apart from the date
  (`results2/gm-ident-small.txt`); the control catches one byte; the command line as in the first pass
  (identical HDR, SDR, TIFF; `off` refuses `--gain-map`).
- E: the option file's round trip with candidate 16 passed; the preset round trip 16 of 16; the roll-back 8
  of 8.

**A on the new package: DERIVED.** No engine file changed in the second pass; `strehl-cli.exe`'s bytes differ
from the first package's because the build id is built in. The witness was not rendered again.

**Words** (164d24ee4): `crates/strehl-ui/README.md` describes the close (on by default, `off` for before, what
a close now does, the 3 s wait with the host out of reach). Its Holds paragraph no longer says a closed desktop
puts the appliance back "on its way out": before this change the watchdog helper did that after the process
had gone (`hold-close.md`, section 1). The README's state section and the proposal's C8 row carry the close.
The gain-map slips found in D are fixed in `docs/export-formats.md`: 1.53 to 1.99 GB, "12 to 25 % less"
DERIVED, the shadows measured with libavif and not on a screen, and the owner's one look at the check page with
a second look on a real HDR screen owed. In `gain-map-on.md` the station's estimate now reads 14 to 33 % long.
After the owner's yes (22:20), the README and the proposal's D6 row say so.

### F. Smoothness (rule 51, desktop; MEASURED on the second package)

`smooth17.py` (c16's `smooth16.py` with the arms moved on: B candidate 16's `Strehl.exe`, a scratch copy,
`86dd48a3...`; N the package, `a9487916...`), through `scripts/check-smoothness.py run`, offscreen, 1680x1050,
the built-in scrub, zoom and pan, the GPU lock per run. Cells: **capture** (`--capture-fixture flight`) and
**develop** (`--route develop` on a scratch copy of the owner's harlequin run; the catalog a scratch copy).
Order per cell B B N N B N, then N B B N; seven compared pairs (two A/A). The idle probe read before and
after every run; a run with the owner back after it was discarded and the cell stopped (`smooth17-wait.sh`
waits for `idle_s` 300 or more and `wow=0`, one cell at a time). Logs in `results2/smooth/`.

- **Attempts 1 and 2 were discarded** (22:52 and 23:28): the owner came back during the sixth and the tenth
  capture run (`idle_s=0` after it). Their timings are not used.
- **Attempts 3 (capture, 23:44 to 23:46) and 4 (develop, 23:46 to 23:49):** every run had `idle_s` 349 to 616
  before and after, `wow=0`, `cpu_load` 0 to 10 %; nothing else of this agent ran. Capture: **7 of 7 pairs
  pass**. Develop: 5 of 7; **two B against N pairs fail**, each on one sample of one N run: scrub latency p99
  48.29 ms against 17.56 (limit 20.31) in run 06, and zoom frame time p99 3.94 ms against 2.27 (limit 3.50) in
  run 09. B's own runs reach a zoom frame time p99 of 4.41 ms.
- **Attempts 5 (develop, 23:49 to 23:52) and 6 (capture, 23:52 to 23:55)**, the same conditions (`idle_s` 679
  to 956, `wow=0`, `cpu_load` 0 to 16 %): **14 of 14 pairs pass**, both cells.

Medians of five runs per arm, p95 / p99 in ms (attempts 5 and 6; `table-attempts-5-6.txt`; attempts 3 and 4
in `table-attempts-3-4.txt`):

| Cell, phase, metric | B (candidate 16) | N (candidate 17) |
| --- | --- | --- |
| capture, scrub, frame time | 2.97 / 3.84 | 2.90 / 3.68 |
| capture, scrub, latency | 18.75 / 19.19 | 18.55 / 19.37 |
| capture, zoom, frame time | 1.86 / 2.34 | 1.59 / 2.36 |
| capture, pan, interval | 17.46 / 18.22 | 17.47 / 17.99 |
| develop, scrub, frame time | 1.23 / 1.71 | 1.43 / 1.71 |
| develop, scrub, latency | 17.20 / 17.78 | 17.20 / 17.76 |
| develop, zoom, frame time | 1.74 / 2.32 | 1.53 / 2.39 |
| develop, zoom, latency | 15.45 / 16.43 | 15.49 / 16.32 |
| develop, pan, frame time | 1.35 / 1.83 | 1.35 / 1.73 |

**No regression shown** (ARGUED): the repeat passes every pair; the first develop failures were single
samples in single runs, of a size B shows too; and the change adds no per-frame work (the option row and the
offer's block are built from state the plan view already has; the close does nothing until a close). In
attempts 3 and 4 one median sat just outside B's range: capture scrub interval p95, N 18.16 against B 17.82
to 17.97; in attempts 5 and 6 it is 17.93 against 17.73 to 18.06. **Peak memory** (one extra run per arm and
cell, not timed): capture B 878.7 MB working set / 1,283.2 MB private, N 875.1 / 1,291.4; develop B 1,806.4 /
2,393.5, N 1,806.9 / 2,387.0 (attempts 5 and 6; attempts 3 and 4 alike).

The gain map's export cost is not re-timed: `d6-gainmap-timing.md` (36 runs, 1.57 to 1.81 times one SDR
export; 6.27 to 6.53 GB peak private at full size).

### G. The package (MEASURED)

`C:\strehl-scratch\impl\integration\c17\package\`, from `scripts/package-desktop.ps1` at **164d24ee4**
(`integration/c17/package.ps1`: `--release --locked` inside, the same features and layout as candidate 16;
exit 0, release build 7 min 57 s, `CARGO_BUILD_JOBS=4`). The source snapshot equals 164d24ee4's `crates`
(`git diff --no-index`, exit 0). Receipt `desktop-package.json` (`results2/desktop-package.json`): **9 files,
0 mismatches** of size and SHA-256.
- Build **`desktop-fc8611a18cf28ab6`**. `Strehl.exe --engine-worker --version` and `strehl-cli.exe --version`
  each give `strehl 0.1.0-alpha.6 (desktop-fc8611a18cf28ab6)`, exit 0.
- `Strehl.exe` `a94879163404c3c908051eeede183f767d4f6de5626acf580c892cea678acb00` (68,119,552 bytes).
- `strehl-cli.exe` `80cdec7490dcde606a85577436623c20b2f412e7ca208475306627cb9b5450f1` (34,438,656 bytes).
- `strehl-source.zip` `1db70d1e...`; README, REBUILD, notices and licences equal to candidate 16's.
- `strehl-raw-archive.exe`: unchanged (`strehl-raw-codec` is not in the diff). **No Pi payload** (the
  cross-build above).

**What changes at install:** `Strehl.exe` (desktop, receiver, helper) and `strehl-cli.exe` in
`%LOCALAPPDATA%\Programs\Strehl`. For the owner: a new last row in Capture's Depth step, "Offer the measured
step after a calibration", off; in Export an AVIF preset's Range row gains "Both in one file" with its cost
line; and closing Strehl in a hold's kept time gives the hold back through the host, so the next stack starts
with no lost-desktop alert or mark. An export that does not choose the new range writes the same file.

### Install (for the rig agent, on the owner's word)

PC only. The Pi is not touched.
1. Nothing in progress: `idle.ps1`, the receiver idle, no desktop window open (never close the owner's).
   **No hold on, kept or standing:** a kept Heating hold stays on for up to 15 minutes after a stack; press
   Release now on the kept row and read it released (and the thermostat back at 21 C) before the receiver
   restart.
   The desktop closing at install time is the installed candidate 16, so the new close does not apply to
   that close: a kept hold closed then is still given back by candidate 16's helper, with the host's row
   `unknown` and the alert. Releasing first avoids that.
2. Check the package against its receipt (9 files, 0 mismatches; `Strehl.exe` `a9487916...`).
3. Back up: `robocopy "%LOCALAPPDATA%\Programs\Strehl" "%LOCALAPPDATA%\Programs\Strehl-backup-<yyyymmdd>-pre-c17"
   /E` (it holds candidate 16, `desktop-273690463d57a228`, `Strehl.exe` `86dd48a3...`).
4. Hash the owner's files (the 21 entries of the candidate 15 and 16 installs); list
   `%LOCALAPPDATA%\Strehl\holds\`: expected empty.
5. `pwsh -NoProfile -File "%LOCALAPPDATA%\StrehlCaptureReceiver\Stop receiver.ps1"`.
6. `robocopy C:\strehl-scratch\impl\integration\c17\package "%LOCALAPPDATA%\Programs\Strehl" /E /XD source`.
   The firewall rule, the shortcuts and the start script stay as they are.
7. Check the installed files against the receipt; `strehl-cli --version` gives `desktop-fc8611a18cf28ab6`.
8. `pwsh -NoProfile -File "%LOCALAPPDATA%\StrehlCaptureReceiver\Start receiver automatically.ps1"`; port 8789
   answers `/api/status`.
9. Hash the owner's files again: equal.

**Roll-back to candidate 16:** first no hold on (as step 1). The Stop script; `robocopy
"%LOCALAPPDATA%\Programs\Strehl-backup-<yyyymmdd>-pre-c17" "%LOCALAPPDATA%\Programs\Strehl" /E`; the Start
script. Candidate 16 reads what candidate 17 wrote (E above): the option's file is ignored and kept; a preset
marked "Both in one file" writes its HDR file and says so; the marks are kept for a build that offers it.

**The way back from the one-file switch-on** (the owner said yes at 22:20, so this is not needed now): on
`impl/integration`, `git revert 202c5c944` with a message file. Since 164d24ee4 the revert stops on one
conflict, `docs/export-formats.md` (the paragraph this agent corrected); every code file reverts cleanly
(dry run: `git merge-tree --write-tree --merge-base=202c5c944 HEAD 202c5c944^`, exit 1, that one file
listed). Resolve it by keeping the corrected figures and saying the choice is behind `STREHL_GAIN_MAP=on`,
off by default; then rebuild the package into a new folder (`c17b`), and rerun what reads the desktop or
command line: B (`strehl-ui`, `strehl-edit`, `strehl-cli` suites, clippy and fmt, `check-defaults.py`), C's
off screenshots, D's identity and command line (the choice hidden, `--gain-map` refused unset), E, F, and G's
receipt. The README state and the proposal's D6 row then need "on by default" turned to "off".

### Installed (2026-12-17, 06:23, PC only)

The owner's word, through the root: "yep" (about 02:15 on 2026-12-17) to "install candidate 17 on the PC once
tonight's clean-close check passes". The root reported that check passed on the real thermostat in rig night 9.
The Pi stays on candidate 16's payload, which this candidate's cross-build equals byte for byte. Times are from
`idle.ps1`.

**Pre-check: the control helper's `shutdown`** (MEASURED, `shutdown-precheck.py`,
`results2/shutdown-precheck.log`). The rig lane twice saw a first `shutdown` on the candidate 17 test desktop
return exit 1, and a later one accepted. Both packages, each launched headless by `scripts/strehl-control.py
launch --capture` with scratch Capture settings (a dead-end controller), catalog and `LOCALAPPDATA`, no host:

| Case | Candidate 16 | Candidate 17 |
| --- | --- | --- |
| a: plain `shutdown`, idle desktop | exit 0, `shutdown_accepted`, process ended | the same |
| b: `call` shutdown at the revision read before a `create_project` (revision 1, then 3) | exit 1, "Workspace changed; read a fresh snapshot and reconsider the command", process alive | the same |
| c: then the helper's own `shutdown` (a fresh snapshot) | exit 0, `shutdown_accepted`, process ended | the same |

The refusal is the control interface's revision rule (VERIFIED by reading): the desktop checks every request
with `AgentRequest::check_revision` (`app-agent.rs`, line 158) before it runs it, and the message is
`agent-interface.rs`, line 1096; the helper's `shutdown` reads one snapshot and then sends its revision
(`scripts/strehl-control.py`, lines 565 to 572). The close code is not on that path: it changed only the
headless loop's exit, after `shutdown_accepted` is sent (`app-headless.rs`: `app.headless_shutdown &&
!app.hold_close_pending()`). The revision also moves when the desktop sees its workspace change by itself (a
host state after a command, a stack's end), so a `shutdown` sent one second after such a change can meet a
stale snapshot on either build (ARGUED). **Pass.** The pre-check's scratch is deleted.

**Guards (VERIFIED, 06:20 to 06:23):** `idle_s=15,530 wow=0`. The only Strehl process was the receiver (pid
32716, `--capture-receiver`, no window); no desktop was open. The host, read once with a GET of `/api/state`
(`host-holds.py`; no command sent): phase disconnected, holds active `[]`, alerts `[]`.
`%LOCALAPPDATA%\Strehl\holds\` empty. Both packages matched their receipts before and after (9 files, 0
mismatches each).

**The install (VERIFIED):**
1. The owner's files hashed (`owner-files.py`: the 19 settings and state files of the candidate 15 and 16
   installs, `receiver.json`, a digest of the `D:\StrehlCaptures` listing, 17,470 files, and the holds folder).
2. **Backup** `%LOCALAPPDATA%\Programs\Strehl-backup-20261217-pre-c17` (robocopy exit 1, files copied): 10
   files, 110,925,448 bytes, equal by hash to the installed folder; its `Strehl.exe` is candidate 16's
   `86dd48a3...`. Every earlier backup is kept (sixteen, 20261209 to 20261216).
3. **Receiver stopped 06:23:14** by `Stop receiver.ps1` (exit 0; pid 32716 gone, port 8789 free).
4. `robocopy C:\strehl-scratch\impl\integration\c17\package "%LOCALAPPDATA%\Programs\Strehl" /E /XD source`
   (exit 1, 06:23:19). **Installed: 9 of 9 receipt files match**; `desktop-package.json` equal to the
   package's; `Strehl.exe` `a94879163404c3c9...acb00`, `strehl-cli.exe` `80cdec7490dcde60...50f1`;
   `strehl-cli --version` gives `strehl 0.1.0-alpha.6 (desktop-fc8611a18cf28ab6)`, exit 0.
5. **Receiver started 06:23:27** by `Start receiver automatically.ps1` (exit 0): pid 89180, the installed
   `Strehl.exe --capture-receiver --config ...receiver.json`, listening on 0.0.0.0:8789; `/api/status` with its
   own key (not printed): HTTP 200, `ok: true`. Its logs are empty (no hold record to sweep). **Down about
   13 s.**
6. **After:** the owner's files, the listing digest and the holds folder: all 22 lines equal. The shortcuts
   (`Strehl Capture.lnk`, `Strehl RAW Receiver.lnk`: targets, arguments and file hashes) and the firewall rule
   ("Strehl RAW receiver (installed desktop) - home LAN only", inbound allow, the installed `Strehl.exe`):
   equal. The host read again: no hold active, no alert.

The installed desktop was not opened, and no instance read the owner's settings. Nothing was rendered or
timed.

**Roll-back to candidate 16:** first no hold on (Release now, read it released). `Stop receiver.ps1`; `robocopy
"%LOCALAPPDATA%\Programs\Strehl-backup-20261217-pre-c17" "%LOCALAPPDATA%\Programs\Strehl" /E`; `Start receiver
automatically.ps1`. Candidate 16 reads what candidate 17 writes (E above). The Pi needs nothing.

### Not proven

- F: smoothness with a hold kept, or with the measured step's block on screen (the cells have neither).
- The installed desktop opened by the owner: not done here.
- The close on a real window by the owner's hand, a real sleep or shut-down, and on the rig: the scenarios
  sent messages to test windows only. The rig session planned for 02:30 uses this package as its test
  desktop.
- The witness on the second package (DERIVED, above).
- The gain-map file's HDR side on the candidate's own export (the tool refused, above); d6's record stands.
- Use on the packaged desktop against a host process (C, above); in process only.
- The first identity attempt's lost snapshot: cause not found.
- Nothing ran on the rig; the first real offer is the owner's first calibration with the option on.
- `docs/native-capture.md`'s numbered steps do not mention the new option (`crates/strehl-ui/README.md` does).

**Processes:** every desktop, host, fixture and helper this agent started was shut down by its script and
seen gone by pid; none was left (checked by image path under the scratch folder). The owner's receiver (pid
32716) and the owner's own windows were not touched.

**Scratch kept** (about 136 MB): `C:\strehl-scratch\impl\integration\c17\package\` (the payload), the suite
logs (`c17\checks\`, `c17\checks2\`), the message files and the small logs. Deleted, each looked at first: the
one target folder (`c17\target`, 17 GB, with the WSL cross-build), the first package, the run copies and
exports, the screenshot folders, the scenario folders, the host programs (`bins17`), candidate 16's scratch
copies, the smoothness folders and the libavif download.

## Candidate 18, first cut (2026-12-17): candidate 17 and the close-up calibration (not installed)

Candidate 18 is candidate 17 (installed on the PC) plus the reviewed close-up calibration lane: the calibration
sweep may grow by up to three windows to find a close-up's ends (`STREHL_SWEEP_EXTEND`), and the plan's expected
size counts every RAW, priced from stored sizes by exposure (`STREHL_PLAN_BYTES`). Both are on by default as bug
fixes; `off` gives candidate 17. Records: `closeup-cal.md`, `closeup-cal-review.md` (two passes, "fit to
integrate at 9fd9f93df"). Nothing was installed. Scripts are in [integration/c18/](integration/c18/), results in
`results/`; scratch in `C:\strehl-scratch\impl\integration\c18\`. Every test desktop and host used scratch
settings, registry, catalog and `LOCALAPPDATA` and loopback ports; the real host, camera, plugs and thermostat
were not touched.

**This is the first cut, and it will be replaced.** After these checks the root reported that rig day 10 found the
expected size wrong on the real registry (235.6 GB and 472.5 GB for a plan that would store about 100 GB: it was
priced from a calibration proof plane, then from an old run). The lane is fixing it. Part 2 (rule 51) was not run.

**Merges** on `impl/integration` 2f359f109 (candidate 17's install record), each `--no-ff` after `git merge-tree`
(exit 0, no conflict): **f93dbbad0**, main 96b1d3c26 (records only since candidate 17; main already held
2f359f109), and **1a55c98d7**, `impl/review-closeup-cal` 673bc7267 (the lane's head 9fd9f93df and the review).
The diff from candidate 17's source (164d24ee4): 11 files, all in `crates/strehl-ui`, and
`scripts/check-defaults.py`.

**Two doc sentences tightened** (the review's note; this agent's words, read by nobody else yet):
- `docs/desktop-control.md`, the calibration pass. Before: "the lens's travel nothing is added, and that end is
  named only when the kept range / itself reaches it (`STREHL_SWEEP_EXTEND=off`: the window moved half its width
  once,". After: "the lens's travel nothing is added, and that end is named only when the kept range / comes
  within 375 units of it, two sweep spacings of 187.5 (`STREHL_SWEEP_EXTEND=off`: / the window moved half its
  width once,".
- `docs/native-capture.md`, the expected size. Before: "... Out / of sample the figure was within -0.5 % to +8.3 %
  on stacks exposed alike, and / -16 % to +21 % where a stack's base was exposed differently by hand." After: the
  same, then "These figures / were measured before the final rule, each stack priced from one other stack; the /
  final rule gives the same figure when one stack stored every exposure." (`closeup-cal/predict.py` prices one
  stack from one other, so a rerun would not measure the final rule; the sentence says so instead.)

### The package (MEASURED)

`C:\strehl-scratch\impl\integration\c18\package\`, `scripts/package-desktop.ps1` at 1a55c98d7
(`integration/c18/package.ps1`; `--release --locked` inside, as candidate 17; exit 0, 7 min 54 s, 8 jobs). The
source snapshot equals the head's `crates` (`git diff --no-index`, exit 0). Receipt: **9 files, 0 mismatches**.
Build **`desktop-c8e5e28925ffaa62`** (`--version` of both programs, exit 0). `Strehl.exe`
`5ede2d7035bb446757a447fc55006c26f782294b17a8f27707e9650e7e0b27d9` (68,181,504 bytes); `strehl-cli.exe`
`15d306f4d1200c3b394fb164c631f2cfcf8497727273a1d60d2d725ef7dfa446`. The root was told at once; the rig lane
uses this package as its scratch test desktop.

**The Pi (VERIFIED from the diff):** the Pi's two programs are built from `strehl-capture` and its one workspace
dependency `strehl-raw-codec`, with `Cargo.lock` and `Cargo.toml`. `git diff --stat 164d24ee4 HEAD -- crates/
strehl-capture crates/strehl-raw-codec Cargo.lock Cargo.toml`: empty. No Pi payload; the Pi keeps candidate 16's
host `ed5946aafd4a`, which candidate 17's cross-build matched.

### Suites (MEASURED at 1a55c98d7)

`checks18.sh` (one target folder, `c18\target`; 8 jobs; every `STREHL_*` unset; exit codes before any filter):

| Suite | Exit | Result |
| --- | --- | --- |
| host, default and `--no-default-features` | 0, 0 | **309** passed each |
| `strehl-ui` | 0 | **1964** passed, 63 ignored (candidate 17: 1945, 62) |
| `strehl-edit` | 0 | **255** passed, 4 ignored |
| `strehl-cli` `--lib --bins --tests` | 101 | lib 670 passed, the same 13 failures by name |
| clippy `-D warnings` | edit, ui, capture (both) 0; cli 101 | cli: the same 32 findings |
| fmt | edit, ui, capture 0; cli 1 | cli: the same 9 files |

No test failed outside the known 13. `scripts/check-defaults.py`: exit 1, **14 undeclared**, 363 found; both
new switches declared.

### Checks on the package (MEASURED)

**C, the screenshots** (`shots18.py`: the lane step-offer's script with a `--lane-env`; candidate 17's package
against candidate 18's, offscreen, scratch settings, no host):
- Switches `off`: the fixtures `plan`, `plan+calibrated`, `plan+readout` at 1680, 1440 and 1060 by 1800, and the
  three step-offer states at 1680 by 1700: **12 of 12 identical, every pixel**.
- Switches on: the same 12: **identical** too. The fixtures have no registry and no sweep, so neither change can
  show there.
- **Where it does show, against the review's stand-in host** (`closeup-cal-review/drive.py` and `fakehost.py`,
  the `strip` scenario: the night 9 tile's plan, four-shot, 2.5 s, a two-rung ladder every second plane, and the
  tile's own records as the only registered run): candidate 18 with both switches `off` is **0 pixels** from
  candidate 17; with them on, 1,100 pixels differ, all in the step table's DISK column (five rows: 14.9 against
  29.8 GB at step 17, 50.5 against 100.9 GB at step 5; `results/strip-c17-left-c18on-right.png`). The plan
  strip's words: candidate 17 and `off` "120 planes · 480 RAWs · 37 min · 14.9 GB"; on "120 planes · 960 RAWs ·
  37 min · 29.8 GB".

**The sweep on the package** (the same stand-in, night 9's input, `calibrate` through the control helper):
- On: the pass leaves the sweep for the test pair, 2 windows, 65 positions in 18 s, "In focus 56,240 - 60,633",
  no lens end named; 67 focus requests and one `pixel_shift` reached the stand-in, no capture.
- Off: "The subject is still in focus at the sweep's far end, 60,487: move the lens past it and calibrate again",
  33 positions, "In focus 56,239 - 60,176"; 68 focus requests.
These are the review's figures; the package carries the fix.

**E, saved state** (VERIFIED from the diff): no file, field or saved type is added. The one new serialised type,
`LensEnd`, is written only into the snapshot (`capture-measure.rs`, `public()`, line 1559). The size figure reads
the receiver's existing records (manifest, receipts, journal, `result.json`) read only. **Round trip and
roll-back to candidate 17** (`gm/rollback18.py`): candidate 18 wrote the step option and a one-file export;
candidate 17's package copied over the scratch install started, showed them, and left every settings file byte
for byte; candidate 18 read them back. **8 of 8 pass.**

**Smoke runs of what the change cannot touch:** exports (`gm/ident.py --small`: Web, HDR, Print and Web SDR of the
harlequin, candidate 17 against 18): 4 pairs equal apart from the date; the hold close (`hold-close/e2e-close.py
--only window` on the package): pass, released 70 ms after the close, the host's row `released` `by_hand`. HDR
decoding and the CLI were not rerun (no engine or export file changed).

### What the stand-in run can and cannot catch

The stand-in's `strip` registry holds one run, the night 9 tile, with its records. With one source, a wrong choice
of source cannot show: there is nothing else to choose. It would not have caught pricing from a calibration proof
plane or an old run. A functional dry run of part 2's ladder cell (not timed) used a scratch registry of eight
stacks (records only, read only: night 9's two, night 5's two, two of 2026-12-10 in the rig lane's `caps`, two
of 2026-12-09 from `D:\StrehlCaptures`). With the same tile plan the step table read **72.5 GB at step 17**
where the tile itself stored 29.8 GB, so a mixed registry shows a wrong figure. It is not analysed here
(`results/part2-dry-ladder-depth-x1340-y400.png`); the second cut's checks should run against such a registry.

### Part 2 (rule 51), prepared and not run

`smooth18.py`: candidate 17 (B) against candidate 18 (N); `capture` (flight) and `develop` cells as candidate
17's; a **ladder** cell (the Depth step with the two-rung ladder plan and the eight-stack registry; a traced
offscreen screenshot recording every redraw for 20 s, including the first read of the stored runs; update time,
frame cost and interval, p50/p95/p99), and a **sweep** cell (the headless desktop's CPU per sweep position
against a stand-in subject that grows the sweep by three windows; a headless desktop draws nothing, so this is
the pass's work, not paint). The ladder cell's dry run worked (1,229 frames in 20 s). Expected length: about
45 minutes of quiet PC (capture and develop about 3 minutes each, ladder about 10, sweep about 15, plus memory
runs).

**The sweep cell, fixed after part 1** (dry runs only; no timing figure kept):
- The first dry run started no pass: `rig-night/launch.py` refused (exit 2) because the cell gave it the scratch
  `LOCALAPPDATA`, and its guard refuses a scratch folder that overlaps the `LOCALAPPDATA` it is given. The cell
  now passes the caller's own (the launcher sets the scratch one itself, as `drive.py` does), stops at once when
  the launcher refuses, and always ends its own test desktop and stand-in.
- The stand-in's first `wide` subject (ten bands 2,450 apart) left gaps at the window's ends: 33 positions, no
  growth. It is now one depth per live tile, 41,000 + 110 x tile. Dry runs on the first cut: candidate 18 grew
  the sweep by three windows (53,000 to 59,000, then to 63,487, 47,000 and 41,000; 121 positions) and ended
  "The sweep found no busiest position" (the stand-in's subject is uniform; the sweep's work is what the cell
  measures); candidate 17 moved its window once (33 positions) and failed "still in focus at the sweep's far end,
  62,000". 125 and 68 focus requests reached the stand-in; nothing else.
- **For the second cut's record (rig day 10, 12:03:30):** a hold request was lost at a seam between sweep windows
  on the first cut ("the desktop did not answer in time", no stop sent); the lane is reproducing it. The sweep
  cell now records every request the stand-in host received, by operation, and every alert, notice and error
  the desktop showed during the pass, with the window it was in. In the dry runs: no `hold_*` request, no alert,
  no error; the only notice was "Request accepted". The stand-in defines no hold, so it cannot raise a hold
  request at a seam: the cell shows that none appears, not that a lost one would be caught.

**The eight-stack registry, kept** for the second cut's reviewer: `C:\strehl-scratch\impl\integration\c18\
registry8\` (`registry8.py`): `runs\<stack>\` holds copies of each stack's `manifest.json`,
`transfer-receipts.jsonl`, `events.jsonl` and `result.json` (no RAW), and `receiver.runs.json` names each copy
with `compress_raw` true. The eight, read only: night 9's two (`stack-1797507535283-91147`,
`stack-1797504313105-91147`), night 5's two (`stack-1797248726810-52011`, `stack-1797244174154-52011`), two of
2026-12-10 in `C:\strehl-scratch\impl\rig\caps` (`stack-1796951453426-8919`, `stack-1796951208187-8919`), and two
of 2026-12-09 in `D:\StrehlCaptures` (`stack-1796854665711-8919`, `stack-1796817766087-6379`).

### Not checked

Part 2. The second cut's size fix. The rig (the root's rig day 10 used this package). The sweep with three added
windows on the package. HDR decoding and CLI exports (unchanged code).

## Candidate 18, second cut (2026-12-17, afternoon): the size priced from one stack (not installed)

Rig day 10 found the first cut's expected size wrong on the real registry (235.6 GB and 472.5 GB for a plan that
would store about 100 GB; it was priced from a calibration proof plane, then from an old run). The lane's round 3
(`impl/closeup-cal` acd54dfe8) prices the plan from one finished stack at the plan's ISO, clamped to the host's
bound, with no worst-case fallback, and reads the registry on a thread of its own. Its review's third pass (5c0d39be3)
reads it "fit to integrate". The root built this cut in parallel with that review. Nothing was installed. Scratch:
`C:\strehl-scratch\impl\integration\c18\` (`package2\`, `cut2\`, `registry8\`).

**Merges on `impl/integration`:**
- **81d909eaa**: `impl/closeup-cal` acd54dfe8. One conflict, in `docs/native-capture.md`'s paragraph on the
  expected size: round 3 rewrote it for the new rule, and the first cut had added a sentence about figures
  measured before the final rule. Resolved by taking round 3's paragraph whole (the sentence no longer applied).
- **ffba55784**: `impl/review-closeup-cal` 5c0d39be3 (which merges round 3 as ac0acdde5): records only. `git diff
  --stat 81d909eaa HEAD -- crates scripts/check-defaults.py Cargo.lock Cargo.toml` is empty, and the package's
  source snapshot equals the head's `crates` (`git diff --no-index`, exit 0).

**The package** (MEASURED): `C:\strehl-scratch\impl\integration\c18\package2\`, beside the first cut's (kept for
the rig's comparison), from `package2.ps1` at 81d909eaa (`--release --locked`, exit 0). Receipt: 9 files, 0
mismatches. Build **`desktop-4cb376ae6fe46497`**. `Strehl.exe`
`876946e81fffcc0d417a3672de3f1e082df91b77ff7d291c85f63544d974c9bc`, `strehl-cli.exe`
`8c8abb1a4f7938c3e78f4f949ccb61d5f2fcacbdb97d069bd7f6aa87ad3791a3`. Sent to the root before any other check.
**No Pi payload** (VERIFIED): since candidate 17's source, `strehl-capture`, `strehl-raw-codec`, `Cargo.lock` and
`Cargo.toml` are unchanged; the diff is 11 files of `strehl-ui`.

### The quick checks (MEASURED)

- `strehl-ui`: exit 0, **1964** passed, 63 ignored ("Compiling strehl-ui" seen).
- **Switches off against candidate 17, fixtures:** the nine plan fixtures (three at each of 1680, 1440 and 1060 by
  1800) and the three step-offer states: **12 of 12 identical, every pixel**.
- **Switches off against candidate 17, the stand-in strip** (night 9's tile as the only registered run): the
  words are equal ("120 planes · 480 RAWs · 37 min · 14.9 GB", the step table's DISK column the same). The
  pixels are not a fixed reference here: two screenshots of the same build differ (candidate 17 against itself:
  11,138 and then 54 pixels in the inspector, about 2,400 in the window; the live view, the rail's scale and the
  clock move with timing). Candidate 17 against this cut with the switches off differs by 54 pixels in the
  inspector and 2,437 in the window, the same as the A/A pair (43 and 2,478). So **no difference beyond a
  build's own**; the first cut's "0 px" there was a quiet pair.
- **The strip and the DISK column, first cut against second, with what each registry stored**
  (`results/cut2-disk-columns.png`):

| Registry | Truth (what the plan's own stack stored) | First cut, step 17 | Second cut, step 17 | The second cut's sample |
| --- | --- | --- | --- | --- |
| night 9's tile only | 29.83 GB (the tile, 960 RAWs) | 29.8 GB | 29.8 GB | the tile itself, ISO 100 (in sample) |
| `registry8` (8 stacks, true times) | 29.83 GB | 35.6 GB | 35.6 GB | `stack-1797507535283-91147`, ISO 100, 83 RAWs at three exposures: +19 % |
| `registry8`, copies with fresh times (the first build) | 29.83 GB | 72.5 GB | 50.8 GB | first cut: the newest by copy time, an ISO 3200 stack; second cut: `stack-1797248726810-52011`, ISO 100, 36 RAWs at one exposure: +70 % |

  The third row is a test artefact, kept because it shows two of the ways the rules miss. The desktop orders
  registered runs by the run folder's and its two records' modification times (`capture-client.rs`,
  `registered_runs` and `last_activity`). The first build of `registry8` copied the files with fresh times, so
  the last copied run read as the newest. On it, the first cut priced from a stack at another ISO (fixed in this
  cut), and the second cut priced a ladder plan from a single-exposure sample, which reads high (one of the
  review's notes below). The 72.5 GB reported to the root after the first cut came from that build; with the
  runs' true times both cuts give 35.6 GB. `registry8.py` now keeps file and folder times.
- **The review card:** not shown. It appears only after a finished calibration, which needs RAWs; the stand-in
  takes none. The fixtures that show a card have no registry. Not checked.
- **A fresh start with the stand-in receiver refused** (`FAKE_RECEIVER_DOWN=1`, the tile registered): this cut
  shows **no figure anywhere**: the strip reads "120 planes · 960 RAWs · 37 min", every DISK cell "—", and the
  only warning is "Start the receiver on this PC". The first cut showed the worst case, 161.7 GB at step 17 and
  545.7 GB at step 5.

### Notes left open by the review (third pass), and one finding not explained

The reviewed error, on the owner's 13 finished ISO 100 stacks, each priced from the one before: median 1.04 times
what it stored, 10 of the 12 with a figure within 25 %, range -43 % to +73 %, one stack with no figure; main's rule
read 12 % to 71 % low. The four notes left open:
1. A plan base brighter or longer than the sample's reads low: the 1.05 margin covers only exposures the sample
   never stored, not the base.
2. A single-exposure sample pricing a ladder plan reads high (seen above: +70 %).
3. A plan stack stopped early that wrote `result.json` can become the sample.
4. The figure is never shown above the host's "needs up to", and the clamp is silent; "needs up to" decides
   whether a stack fits.

**The hold request lost at a seam between sweep windows on rig day 10** (12:03:30, "the desktop did not answer in
time", no stop sent): **cause UNVERIFIED**. The reviewer measured the first cut's client-thread stall on a slow
registry at about 2.3 s, against 0.42 s for this cut: real, and fixed by reading the registry on its own thread,
but too short to explain 41 s.

**The rig's block C** (as the root reported it; the rig lane's record holds the detail): six fresh-desktop passes
(the first cut, candidate 17 and the second cut; the pass started about 1 s and 61 s after the launch) all got
their hold row within 7.3 to 7.7 s, with no alert. The loss of 12:03 did not reproduce, and its cause stays
UNVERIFIED. On the real rig the second cut read, plan strip / DISK / "needs up to": the close-up plan 124.8 /
124.8 / 124.8 GB (the clamp, silent), the owner's plan 60.7 / 60.7 / 61.4 GB, a short plan 2.8 / 2.8 / 3.8 GB,
the same after a restart. The first cut on the same close-up plan: 235.6 / 472.5 / 147.77 GB. One first-cut pass
started 0.9 s after the launch failed with "The lens did not reach its position" at +40 s (no focus move reached
the host). One second-cut sweep found its low end at 55,477 where five others found 56,241 to 56,412.

**Docs** (this agent's words): `docs/native-capture.md`'s paragraph on the expected size states the reviewed error,
the three ways the figure misses, and that the figure is never above "needs up to" and is cut to it silently.
`docs/desktop-control.md` gives no error figures and is unchanged.

### Part 2: rule 51 smoothness and memory, candidate 17 (B) against the second cut (N) (MEASURED)

Run on the root's word after the rig was restored (14:40), under a `quiet.flag` the root set for this run alone
(14:42); `withlock18.sh` takes the GPU lock without waiting for that flag. `smooth18.py` with the second cut's
package2 and `registry8` with its runs' true times. Every run used scratch settings, registry, catalog and
`LOCALAPPDATA`, and the stand-in host only (`fakehost18.py`; the start cell the lane's `fakehost.py`, which logs
state reads). The idle probe before and after every run read `idle_s` 15,981 to 17,328, `wow=0`, `cpu_load` 0 to
7 % (14:43 to 15:06); no run was discarded. Results: `results/part2/`.

| Cell | B, candidate 17 | N, the second cut | Verdict |
| --- | --- | --- | --- |
| **Ladder**: the Depth step, two-rung ladder, eight stored stacks, 20 s of redraws (1,229 frames each run), median of five; ms p50 / p95 / p99 | update 0.415 / 0.844 / 1.521; frame cost 0.916 / 1.953 / 2.531; interval 16.654 / 17.083 / 17.305 | update 0.454 / 0.938 / 1.596; cost 0.900 / 1.893 / 2.595; interval 16.655 / 17.068 / 17.356 | the update is 0.04 to 0.1 ms longer (the pricing of every row); frame cost and interval unchanged; interval p99 under 17.4 ms in every run |
| Ladder, peak memory (one run) | 258.5 MB working set, 673.8 MB private | 259.1, 685.4 | +11.6 MB private |
| **Sweep**: headless desktop, the stand-in's wide subject, order B N N B | 33 positions, one window moved, failed "still in focus at the sweep's far end, 62,000"; CPU 0.64 and 0.80 s (19.4 and 24.2 ms a position); 68 focus requests | 121 positions, three windows added (53,000 to 59,000, then to 63,487, 47,000, 41,000); CPU 1.25 and 1.28 s (10.3 and 10.6 ms a position); 125 focus requests; one run ended "no busiest position", one went on to the light stage | the work grows with the positions, not faster; no stall |
| Sweep, the seam watch | no `hold_*` request, no alert, no error; the only notice "Request accepted" | the same, in every window | nothing at any seam (the stand-in defines no hold: it shows none appears, not that a lost one would be caught) |
| **Start** (the second cut, switches on against off, three each): launch to the first DISK figure | off: 0.88 to 0.96 s (17.7 GB, the old rule) | on: 0.87 to 0.95 s (35.6 GB) | equal |
| Start: longest gap between the client thread's state reads, first 30 s | off: 0.229 to 0.246 s (139 to 140 reads) | on: 0.227 to 0.238 s (139 to 140 reads) | equal: the registry read does not hold up the host's polling |
| Start, peak memory of the headless desktop | off: 54.0 to 55.2 MB private | on: 71.8 to 81.7 MB private | +17 to +27 MB (the eight stacks' records, read and kept) |
| **Capture** (flight fixture), seven pairs, run 1 / run 2 | | | run 1: one B-N pair fails (scrub frame time p99 3.24 to 5.06, one run) and one A/A pair fails; run 2: all five B-N pairs pass, one A/A fails |
| **Develop** (the harlequin), run 1 / run 2 | | | run 1: one B-N pair fails (zoom frame time p99 1.77 to 4.87, one run); run 2: all five B-N pairs pass, one A/A fails (B's own 1.97 to 4.63) |
| Capture and develop, peak memory | capture 875.6 / 1,292.8 and 878.5 / 1,279.9 MB; develop 1,798.9 / 2,394.9 and 1,806.3 / 2,370.6 MB | capture 874.8 / 1,290.8 and 875.6 / 1,291.8; develop 1,800.9 / 2,411.7 and 1,806.6 / 2,389.4 | within a run's spread (develop private +17 to +19 MB, inside B's own spread of 24 MB) |

Medians of capture and develop are in `results/part2/run1-table-capture-develop.txt` and `run2-...`; in run 1 the
second cut's develop scrub latency p99 median was 19.91 ms against 17.67 (one run of 21.39 ms), in run 2 18.03
against 17.41 with every pair passing.

**Verdict against rule 51: no regression shown** (ARGUED from the figures). Every pair that failed once passed on
the repeat, and the same gate fails candidate 17 against itself in both runs. The second cut's own costs are small
and proportional: the Depth step's update about 0.04 ms longer a frame, a headless desktop about 20 MB larger with
eight stacks' records held, the sweep's CPU in step with its positions, the start and the host polling unchanged.

**Not measured:** paint during a live sweep (only a headless desktop can run a pass; an offscreen screenshot
cannot be driven); the review card; the native window (offscreen only); timings on the real registry (the rig's
registry holds more and larger journals than `registry8`).

### Not checked

The rig with this cut beyond block C (the root's). The review card with a registry. The other suites on this cut
(only `strehl-ui` was run; no other crate changed).

## Candidate 19 (2026-12-17, evening): lanes cap-words and no-drop, step 1 (trial merge, no package)

Ledger row `frontier-impl-candidate-19-2026-12-17` (main fc01d44fc). PC only. Installed on the PC: candidate 17.
Candidate 18 (`c18\package2`, `desktop-4cb376ae6fe46497`) is the comparison build. No-drop's second review was
running during this step, so the no-drop merge is a trial. Scratch: `C:\strehl-scratch\impl\integration\c19\`.
Scripts and results: [integration/c19/](integration/c19/).

**Merges on `impl/integration`** (from a70961461, plain `git merge --no-ff -F`):
- **41ad655b5**: main fc01d44fc (records and the ledger; no crate, script or lock file changed).
- **5faba6617**: `impl/cap-words` 1412ead6e. Clean. That head already contains `impl/review-cap-words` 50c232a58
  (merged in 11b69cffe), so that branch added nothing more (`git merge-base --is-ancestor`, exit 0).
- **96f3ad656**: `impl/no-drop` d5138c1c6, which contains `impl/review-no-drop` 5dcdb8721. One conflict.

**No Pi payload** (VERIFIED): `git diff --name-only a70961461 HEAD -- crates/strehl-capture crates/strehl-raw-codec
Cargo.lock Cargo.toml` is empty. Since candidate 18, 22 files changed under `crates/`, all in `strehl-ui`, plus
`scripts/check-defaults.py`.

### Hunks resolved by hand (for the reader)

One hunk, in `crates/strehl-ui/src/capture-client.rs`, at the end of `pub(crate) struct Snapshot` (merged file
lines 580 to 588). Both lanes appended a field as the struct's last line:
- cap-words: `pub cap_marks: Vec<CapMark>,` with its doc comment, then the closing brace and its new items after
  the struct (`CapMark`, `cap_marks_of`, `cap_mark_folders`, `cap_marks_complete`, `CapMarkCache`, `FINGERPRINT`,
  `journal_fingerprint`, `read_cap_marks`).
- no-drop: `pub(crate) outbox: outbox::Outbox<Work>,` with its doc comment.
- Kept: both fields, cap-words' first and then no-drop's, inside the struct, then cap-words' items unchanged after
  it. Git had put no-drop's field after cap-words' last function (`read_cap_marks`, before its closing brace);
  it was moved into the struct. No line of either lane was changed. `git show 96f3ad656 --cc` shows exactly this.

### Clean textual merges where both lanes changed the same item

- `capture-client.rs`, `fn run(` (the client thread). cap-words: `let mut cap_cache = CapMarkCache::new();`
  (merged line 1476) and the cap-mark read in the receiver round (1729 to 1739), after `in_progress` is set and
  before the receiver's `/api/status`. no-drop: the `link_out` argument, the poster and hold link set-up, the
  request loop's `got` (takes a waiting request first, 1508 to 1515), `described`, `caused` and the answer's log
  line. The two parts do not touch: the receiver round runs after each request or wake, as before. One
  interaction, ARGUED: a waiting request is sent after the round in progress, so a cap-mark read adds to its wait
  (cap-words measured 68 ms for a first read of three journals of 5.4 MB, 4 ms for a re-read).
- `capture-client.rs`, `struct Snapshot` (the hunk above).
- `scripts/check-defaults.py`, `REGISTRY`: each lane added its entries at their alphabetical places.
- `capture-holds.rs`: both lanes changed the file, never the same function (cap-words: `View`, `clock_at`,
  `public`, `plan_rows`, `flight_rows`; no-drop: the release gate in `refusal`).

### Checks (MEASURED; `checks19.sh`, one target folder, 8 jobs, owner away; head 96f3ad656)

| Check | Exit | Result |
| --- | --- | --- |
| `cargo test --locked -p strehl-ui` (the three switches on, the default) | 0 | **2015 passed**, 64 ignored ("Compiling strehl-ui" seen) |
| the same, `STREHL_CAP_WORDS=off STREHL_REQUEST_QUEUE=off STREHL_HOLD_LEAVING=off` | 0 | **2015 passed**, 64 ignored |
| the same, `--features multi-stack` | 0 | **2021 passed**, 64 ignored |
| clippy `--all-targets --no-deps -D warnings`, default and `--features multi-stack` | 0, 0 | clean |
| `cargo fmt -p strehl-ui -- --check` | 0 | clean |
| `python scripts/check-defaults.py` | 1 | **14 undeclared**, as on main; 366 found; the three new switches declared, default on |

The counts (DERIVED from the diffs against a70961461): candidate 18 had 1964 passed and 63 ignored. cap-words
adds 23 tests, one of them ignored (`review_time_read_cap_marks`, needs `REVIEW_JOURNALS`): +22 run, so 1986 as
the lane reported. no-drop adds 29: 1993 as the lane reported. Together 1964 + 22 + 29 = 2015, and 64 ignored. The
multi-stack run adds the same 6 as no-drop's (1999 - 1993). No test was removed. strehl-edit, strehl-cli,
strehl-capture and the host suites were not run: no file outside `strehl-ui` changed.

### Off = candidate 18 (MEASURED, a test build: `c19\build\Strehl.exe`, `--release --locked`, SHA-256 `fa1ad4a7...`)

- **Fixtures** (`c18/shots18.py`, candidate 18's `package2` against this build with the three switches `off`):
  `plan`, `plan+calibrated`, `plan+readout` at 1680, 1440 and 1060 by 1800, and the three step-offer states at
  1680 by 1700: **12 of 12 identical, every pixel**.
- **The calibration's request trace** (`c19/drive19.py`, a copy of `closeup-cal-review/drive.py` with a `c19off`
  switch; the stand-in host, night 9's input): `package2` twice, this build off twice, this build on once. Each
  sent 68 requests (67 focus moves and one `pixel_shift`); **all five traces are equal line for line**, and each
  ended "In focus 56,240 - 60,633, live sweep, 65 positions in 18 s", as candidate 18's record. The stand-in
  defines no hold, so the queue's hold request is not in this trace.

### Cross cells (MEASURED; `cross19.py`; real `strehl-capture-headless --demo` built here, scratch port; test
desktops through `rig-night/launch.py` with scratch settings, registry and LOCALAPPDATA; Heating is the hold
fixture; the desktop reaches the host through a logging proxy; host load 0 to 10 %, owner away)

| Cell | Runs | Result |
| --- | --- | --- |
| **(a)** cap words while requests wait: a host hold kept after a stack (cap 1 minute), a 1,500-plane plan, a desktop launched and `calibrate` at once (0.4 s) | 2 on, 1 off | On: the pass's hold request went first and the first move waited behind it (`queued_requests` listed it); 35 and 33 moves, none lost. The cap line was shown while the move waited: "Heating will be released at 19:48, about plane 7 of 1500: it has been held 0 of its 1 minute, and held afresh it would reach its limit too; split the stack, or raise this hold's limit (max_minutes, now 1, in the holds file on the camera host), then release it now so Start holds it afresh". The row stayed held until its cap; then "Heating released by its 1-minute cap at 19:48" (no plane: between stacks) and the line for a fresh hold. Off: the host's line ("will be released after plane 6 of 1500 ..."), "Heating released" at the cap, 0 moves, "The lens did not reach its position": main's lost move. |
| **(b)** at the cap during a capture, queue on: 1,500 planes, Heating capped at 1 minute; at the cap two lens moves through the desktop, the proxy holding each 1.5 s (3 s in the first two runs), then Stop | 4 | Row `ended: cap` at 61.6 to 62.2 s. The hold line read "Heating released by its 1-minute cap at 20:06" and, 1.4 s later, "... : planes from 267 on were shot after the release"; the plane equals the journal's `hold_marked` (273, 273, 267, 275). With a move in flight and one waiting, Stop was queued ahead: the log reads "not sent focus ...: Stop was asked for first", the waiting move never reached the host (the proxy saw one move, then the stop), and the host left `capturing` 1.9 s after the Stop call (3.4 s when the move was held 3 s). The move in flight was refused by the host with main's words ("State changed on another controller"), or, held 3 s, timed out on the client's 3 s limit ("No acknowledgement; request was not retried"). |
| **(c)** clean close with a kept hold, reopen, calibrate: a desktop hold kept after a 3-plane stack (settle 30 s, cap 1 minute) | 2 on, 1 off | On: the close gave the hold back ("Heating: given back; the host has it"), then "leaving: desktop ... lists no holds now"; the second desktop opened 1.3 s after the close and calibrated; the host sent its hold request to the new desktop and the row read held **2.2 and 2.3 s** after `calibrate`: no 41 s wait; 7 moves in the watched 10 s. Its cap line was the fresh hold's, then the kept hold's once held ("... about plane 17 of 1500 ..."). Off: the request went to the closed desktop, no move, "The lens did not reach its position", and the row `unknown` "its desktop was lost" at 43 s: main's failure. |

"Stop still offered" (the flight view's buttons with requests waiting) cannot be seen on a headless desktop; it is
no-drop's unit test `stop_and_pause_work_while_a_request_waits`, which passes in all three suites above.

Notes for the reader, none from the merge:
- "held 0 of its 1 minute" (cells a and c): the minutes held are whole minutes, so a 1-minute test cap reads 0.
  Cap-words' rounding; with real caps (90 minutes) it reads as the lane's table.
- During a capture the plan view's cap line still shows the line for the next Start ("Heating will be released at
  about 20:07, about plane 34 of 1500 ..."), also after the release. The same code as the lane; the plan's
  estimate (plane 34) is far from the demo host's pace (267 to 275) because the demo host shoots much faster than
  its plan says.
- The waiting move in cell (b) left about 1 s after the answer before it. Lane no-drop measured why (no-drop.md
  §11 D, under review): the receiver round's 1 s connect limit when the receiver's port refuses connections, as
  on main (the third look VERIFIED main does the same); 29 ms with a receiver running. See step 2 below.
- The calibration pass in the demo host ends "The test pair: The survey's folder was not reported" (no receiver).

### Rule 56 and the owner's files (VERIFIED)

Nothing new is saved per photograph (no saved type, field or sidecar in either diff). The one new file is
no-drop's log. In the scratch LOCALAPPDATA of every run with the queue on: `Strehl\logs\capture-requests.log`
(0.7 to 9 KB); with the three switches off (two cells, two trace runs) and on candidate 18: no `logs` folder. Every
desktop here had a scratch LOCALAPPDATA. The owner's `%LOCALAPPDATA%\Strehl\logs` did not exist before or after
(checked at 19:42 and after the last run); nothing was deleted.

### Documents

- `docs/desktop-control.md`: the queue paragraph now says the log is at most about 2 MB and absent with the switch
  off, that the calibration change goes with `STREHL_REQUEST_QUEUE` (off: as before), `STREHL_HOLD_LEAVING`'s
  off value, and that a killed, crashed, sleeping or unpowered desktop sends no leaving heartbeat, so a hold
  request within 15 s of its last call can still go to it and fail (41 s on rig day 10) until a later host change.
  A new paragraph after `capture.plan_view`'s list gives `STREHL_CAP_WORDS`, its off value and the cap's words.
- `crates/strehl-ui/README.md`: three paragraphs after the hold close: closing and opening again quickly (the
  leaving message and its limit), requests waiting in line (with the calibration change and the log file), and a
  hold's time limit (the words).
- `docs/native-capture.md`: two paragraphs after "Connect and capture": the queue (switch, behaviour, the
  calibration change, the log and its limit) and holds and closing (cap words, the leaving message and its limit).
- `docs/pi-capture.md`: the desktop hold paragraph says the leaving message and its limit; the kept hold paragraph
  says the desktop's cap words and that the phone page's words are unchanged.

### Part 2 (rule 51), planned and not run

Only on the root's word, with the quiet flag, the owner away or asleep. B = candidate 18 (`c18\package2`), N =
candidate 19's package. Order B B N N B N, then N B B N where the cell has pairs, as candidate 18.
- **Candidate 18's cells, unchanged:** capture (flight fixture) and develop (the harlequin) through
  `scripts/check-smoothness.py`; the ladder cell (Depth step, `c18\registry8`, 20 s of redraws); the sweep cell
  (headless desktop CPU per position, stand-in `wide` subject); the start cell (launch to the first DISK figure,
  the client thread's state-read gaps, peak memory). Peak memory per arm (rule 53).
- **Queue cells (new):**
  - *A burst of jog keys:* a traced offscreen desktop (`screenshot --input-script --frame-trace`) connected to the
    demo host, twenty jog presses at 50 ms. Frame cost and interval p50/p95/p99, and from the host's proxy log
    how many moves were sent and in what order (B refuses the ones made while one is pending).
  - *Stop while requests wait:* cell (b)'s set-up without the cap, five runs each: Stop call to the host leaving
    `capturing`, with the proxy holding moves 1.5 s.
  - *A calibration pass started at launch:* cell (a)'s start: `calibrate` to the first move and to the pass's
    end of sweep, and the desktop's CPU during the sweep.
  - *The log thread on and off:* N with `STREHL_REQUEST_QUEUE` on and off in the capture and jog cells: frame
    times and the desktop's CPU; the log's size after each run.
- Kept for it: `c18\package2`, `c18\registry8`, `c17`. Deleted in this step: `c18\package` (the withdrawn first
  cut, `desktop-c8e5e28925ffaa62`, 134 MB).

### Not checked

The package (step 2). The smoothness timings. The native window (headless and offscreen only). The flight view's
Stop with requests waiting on a live desktop (unit test only). The phone page. The rig. No-drop's second review
was still running: its fixes, if any, are not in this head.

### Step 2 (2026-12-17, 20:30 to 21:40): no-drop's last two commits, the package, part 2 made ready

**Merges** (plain `git merge --no-ff -F`):
- **7f53eb8c8**: `impl/no-drop` 945f2580b. It merges `impl/review-no-drop` eee375b44 (the second review's pass) and
  then adds the fix: a release is never dropped at a pass's end. Clean.
- **4b4f5c9cb**: `impl/no-drop` a3feea6c3. It merges `impl/review-no-drop` 7aef74085 (the third look) and then adds
  the words that end a refused hold request, plus one test. Clean.
- **No hand-resolved hunk** in either merge: `git show --cc` shows no hunk. The fix's changes to
  `capture-client.rs` are in `impl Connection` (`send_in_order`, `drop_owned`), which cap-words does not touch.
  The third look read the step 1 hunk and the order in the merged `run()` as right (VERIFIED by the reviewer).
- Since d5138c1c6 the code changed in `capture-client.rs`, `capture-outbox.rs`, `capture-pass-requests.rs` and
  their tests. No Pi payload: `git diff a70961461 HEAD -- crates/strehl-capture crates/strehl-raw-codec Cargo.lock
  Cargo.toml` is empty.

**Checks on the final head 4b4f5c9cb** (MEASURED, `checks19.sh`, 8 jobs, owner away):

| Check | Exit | Result |
| --- | --- | --- |
| strehl-ui, switches on | 0 | **2019 passed**, 64 ignored |
| the same, all three `off` | 0 | **2019 passed**, 64 ignored |
| the same, `--features multi-stack` | 0 | **2025 passed**, 64 ignored |
| clippy (default and multi-stack), fmt | 0, 0, 0 | clean |
| `check-defaults.py` | 1 | 14 undeclared, as on main; 366 found |

Step 1's 2015, plus the fix's 3 new tests (2018 at 945f2580b, measured), plus a3feea6c3's 1. Since candidate 18:
+56 `#[test]`, one of them ignored (DERIVED from the diffs).

**Pages.**
- They now say that when a calibration ends or is stopped, a Stop, Pause or hold release still waiting is always
  sent. Anything else still waiting is not, and the workspace's line says so.
- They quote the final words that end a calibration stopped by a refused hold request: "Put the hold right, or set
  on_fail to continue (now stop, in the holds file on the camera host), then calibrate again" for a hold from the
  holds file, and the tick "If it fails, shoot and mark the stack" for a hold made on a desktop.
- `desktop-control.md` says that with the queue on, `capture_command` can answer "applied" for a request that is
  later not sent (the third look's T2). A driver must read the state or the log. This record's drivers judge by
  the proxy and the host's state.
- No page repeated the withdrawn proof-plane claim. "the settings file on the machine that runs it" appears nowhere.

**The wait between queued requests** (replaces step 1's UNVERIFIED line).
- Lane no-drop measured the wait (no-drop.md §11 D, under review): about 1.02 s, and only when the receiver's port
  refuses connections (the receiver round's 1 s connect limit, as on main); 29 ms with a receiver running; none
  with no receiver configured.
- The third look confirmed that main does the same rounds after each request (VERIFIED from `run()`).
- Step 2's own cells: with a scratch receiver running, cell (a)'s first move went 15 ms after the hold request's
  answer (log lines 20:54:23.138 to 23.153).
- Open note from the third look (DERIVED, not timed): the first receiver round after a cap may read the new bytes
  of up to 7 journals, each capped at 64 MiB. That is tens of ms at the owner's sizes, and possibly seconds on a
  cold spinning disk with very large journals. Part 2's `capround` cell times that round on registry8's journals
  (up to 1.7 MB; the largest journal in `D:\StrehlCaptures` is 2.6 MB).
  - In the dry run the round after the cap was not longer than the rounds before it: 1.26 to 1.28 s against
    1.26 to 1.28 s on both builds. Those rounds include the 1 s connect limit, because no receiver runs in that
    cell (its registry is a fixed file). A few tens of ms would not show there.

**Cells on the package's code** (MEASURED; `live19b.sh`; scratch receiver running, `C19_RECEIVER=run`):

| Cell | Result |
| --- | --- |
| (a) cap words while requests wait | Pass. The hold request went first, the first move was queued behind it and then sent; 14 moves (36 on the dry run: the demo sweep varies). While the move waited the cap line read "Heating will be released at 21:16, about plane 7 of 1500: it has been held 0 of its 1 minute, and held afresh it would reach its limit too; ..."; at the cap "Heating released by its 1-minute cap at 21:16". |
| (c) clean close with a kept hold, reopen, calibrate | Pass. The close gave the hold back, then "leaving: desktop ... lists no holds now"; the second desktop opened 1.27 s after the close; the host sent hold request 4 to it, and the row read held 2.21 s after `calibrate` (2.27 s on the dry run). No 41 s wait. |
| **(d)** a release pressed during a pass and still waiting when the pass ends | **Pass, 2 of 2 on the package and 2 of 2 on the dry run.** With a lens move in flight (held 1.5 s by the proxy), Release standing and a Mark start both waited (`queued_requests` listed them); then `stop_calibration`. The release reached the host (the proxy saw the move, then `hold_release_standing`) and the row read released, `by_hand`, 0.61 to 0.82 s after the stop. The mark was not sent ("not sent mark ...: the calibration ended") and never reached the host. |
| (a) and (c) with the three switches off | As main: the host's own cap line ("will be released after plane 6 of 1500 ...") and "Heating released" at the cap; no log file; in (c) the hold request went to the closed desktop and the row read `unknown`, `desktop_lost`. |

- In (d) the workspace's line ("Not sent, as the calibration ended: ...") was not read: it is not in the snapshot.
  The log line "not sent mark ...: the calibration ended" was read. The line itself is the lane's unit test.
- With a receiver running, the off runs no longer lose the first move as step 1's did: main's lost move needs a
  request made while one is pending, and that needs the 1 s round.
- The demo subject's sweep takes different paths run to run (sweep, then test; or sweep, then search), so move
  counts differ between runs.

**Off = candidate 18** (MEASURED on the package):
- Fixtures: **12 of 12 identical**, every pixel (as on the dry run).
- Request traces (night 9, the stand-in): package2, the package off twice and on once: **all equal line for line**, 68 requests each, "In focus 56,240 - 60,633, 65 positions".
- Strip with night 9's tile: the same words on all four ("120 planes · 960 RAWs · 37 min · 29.8 GB") and the same DISK figures (56 and 81.10 GB rows).
- a3feea6c3 changes only the words of a refused hold request (the stand-in defines no hold) and a test accessor,
  so those results cover it. They were rerun on the final package anyway.

### The package (MEASURED)

- `C:\strehl-scratch\impl\integration\c19\package\`, from `package19.ps1` at 4773eec8e (the final head's code
  plus the pages), `--release --locked`, exit 0.
- Build **`desktop-ba170de2daa14c26`**.
  - `Strehl.exe` `795f8f95bcfbf4173b4b3539c5784f2968c534d2ac9423b4b51a21587d8699f8`.
  - `strehl-cli.exe` `461a76b2f3021772ba3d63d3218c3c4f30d8589ec7f595b5e94375af9d3996cc`.
- Receipt: 9 files, 0 mismatches. `strehl-cli --version` prints the build. The source snapshot equals the head's
  `crates` (`git diff --no-index`, exit 0). PC only, not installed.
- A dry run of the packaging script at 3774f0866 (no-drop 945f2580b) gave `desktop-517e73aca486e2d5`. It was used
  for the step 2 cells above, is kept as `c19\package-prev`, and is not the package that counts.

### Part 2, ready (not run)

- One command, under the root's quiet.flag and go: `bash
  experiments/frontier-impl-2026-12-10/integration/c19/run-part2.sh`. It refuses to start without the flag.
- `smooth19.py` runs candidate 18's cells (capture, develop, ladder, sweep, start) through `c18/smooth18.py`, with
  candidate 19's builds, flag and switches. It then runs the new cells:
  - `jog`: twenty lens moves as keys, with moves held 1 s.
  - `stopq`: Stop while requests wait.
  - `calstart`: a calibration at launch.
  - `logthread`: the queue on and off.
  - `capround`: the first round after a cap.
- Every cell has a scratch receiver, except `capround`, which needs a fixed registry. Each cell writes its own
  `summary.json`, with `complete` false if it stops early, the stop's reason, and the desktop's own peak memory
  with every run.
- Expected length: about 90 minutes of quiet PC. Candidate 18's cells took about 45, `start` about 5; each new cell
  is six runs of 1 to 2 minutes.
- Dry run (`C19_DRY=1`, two runs a cell, the dry-run package as N, nothing kept as a figure): every new cell ran
  and wrote its summary.
- **One observation from the dry run, for the root and the lane** (MEASURED, one run each, moves held 1 s by the
  proxy):
  - In a burst of jog moves made at the desktop's own revisions, N sent all 20 to the host, which accepted 3. It
    refused the rest with "State changed on another controller" because the lens's own move changes the host's
    revisions before the waiting move goes.
  - B refused 10 of 20 at the desktop ("Wait for the previous control request"); the host accepted 4 of the 10 it
    sent.
  - Nothing is lost silently on either build. But with the queue the owner's burst ends on words that name
    another controller when there is none.
  - Not checked against the real camera host's answer time.

### Not checked (step 2)

The smoothness timings. The native window. The flight view's Stop with requests waiting on a live desktop, and
the workspace line in (d), as unit tests only. A host that refuses a stand. The phone page. The rig. Whether the
jog observation above occurs on the rig.

### Part 2 (rule 51), 2026-12-17, 21:26 to 22:07, under the root's quiet.flag

B = candidate 18's second cut (`c18\package2`, `desktop-4cb376ae6fe46497`). N = candidate 19
(`c19\package`, `desktop-ba170de2daa14c26`).

- Scripts: `smooth19.py` (with `c18/smooth18.py` for candidate 18's cells), `extra19.py` and `table19.py`.
- Raw outputs are kept in `C:\strehl-scratch\impl\integration\c19\part2\` (all cells), `part2b\` (develop
  repeated), `part2c\` (`capround2`) and `part2d\` (owed). Logs are `part2*.log`; tables are in
  [integration/c19/results-part2/](integration/c19/results-part2/).
- Host load: every run's idle line, with cpu, is in the logs. It was 0 to 10 % before and after each run. The idle
  probe before and after each cell is in its `summary.json`.
- Orders: B B N N B N N B B N for the harness and ladder cells (seven compared pairs); B N N B for sweep; B N N B B N
  for the new cells.
- **The owner came to the PC at about 22:07** (idle_s 14). `capround2` lost its sixth run, and the follow-up cells
  did not start (see "Incomplete").

Figures are the median over each arm's runs, with the range in brackets. Times are in ms unless marked s, and
memory is peak working set / peak private in MB (MEASURED).

| Cell | B | N | Reading |
| --- | --- | --- | --- |
| **Capture** (flight fixture), frame time p50 / p95 / p99, scrub | 1.45 / 3.06 (3.02..3.11) / 3.61 (3.22..4.04) | 1.33 / 3.08 (2.96..3.11) / 3.95 (3.09..4.21) | all 7 pairs pass; ranges overlap |
| capture, interval p50 / p95 / p99, scrub | 16.68 / 17.93 / 18.72 (18.62..19.04) | 16.69 / 18.02 / 18.63 (18.34..19.17) | equal |
| capture, zoom frame time p99; pan frame time p99 | 2.54 (1.93..2.83); 2.56 (2.18..3.34) | 2.94 (2.76..3.43); 2.63 (2.40..3.85) | zoom p99 +0.4 ms, ranges overlap, the pairs' gate passes |
| capture, memory | 874.7 / 1,279.5 | 878.6 / 1,280.2 | equal |
| **Develop** (harlequin), run 1 | scrub latency p99 17.46 (17.38..18.17) | 20.18 (17.63..20.34) | 2 of 5 pairs fail (scrub latency p99 20.34 against 17.38; zoom frame time p99 5.37 in one run) |
| develop, run 2 (repeat) | scrub latency p99 18.60 (17.55..21.27) | 18.04 (17.10..18.49) | **all 5 B-N pairs pass**; one A/A pair fails (B's own 21.27); run 1's excess was not repeated |
| develop, frame time p95 scrub / zoom / pan (run 2) | 1.61 / 1.84 / 1.56 | 1.43 / 1.63 / 1.57 | equal or lower |
| develop, memory, run 1 / run 2 | 1,804.2 / 2,391.0; 1,804.9 / 2,363.5 | 1,800.1 / 2,421.7; 1,805.5 / 2,391.8 | working set equal; private +31 and +28 MB, about B's own spread between the two runs (27.5 MB); one memory run per arm per session |
| **Ladder** (Depth step, registry8), update p50 / p95 / p99 | 0.485 / 1.119 / 1.672 | 0.483 / 1.240 / 1.706 | p95 +0.12, ranges overlap (B 1.10..1.23, N 1.10..1.30) |
| ladder, frame cost p50 / p95 / p99 | 1.002 / 2.049 (1.95..2.17) / 2.866 | 1.021 / 2.476 (1.89..2.62) / 3.052 | p95 median +0.43, N's range spans B's; did not repeat in the owed runs |
| ladder, interval p50 / p95 / p99 | 16.652 / 17.081 / 17.356 | 16.650 / 17.088 / 17.401 | equal; p99 under 17.5 in every run |
| ladder, memory | 256.7 / 685.3 | 264.6 / 697.4 | +12 MB private |
| **Sweep** (headless, stand-in wide subject), CPU per position, s per sweep | 11.4 ms (11.23..11.62); 32.9 s | 13.6 ms (13.30..13.95); 33.1 s | +2.2 ms a position (+19 %), n = 2 each; **did not repeat in the owed runs (n = 3, inside the noise)**; the same 121 positions and 125 moves; wall time equal |
| sweep, memory | 28.4 / 57.0 | 28.2 / 61.0 | +4 MB private |
| **Start**, N with the three switches on and off: launch to the first DISK figure; state reads in 30 s | off 0.89 s (0.89..0.95); 139 | on 0.90 s (0.88..0.94); 139 to 140 | equal |
| start, memory | off 33.5 / 72.0 | on 33.5 / 71.8 | equal |
| **Calibration at launch** (calstart): hold held; first move; moves in 30 s | 0.62 s (0.54..0.64); 0.53 s; 35 | 0.54 s (0.50..0.56); 0.54 s (0.50..0.78); 35 | equal |
| calstart, desktop CPU over 30 s; memory | 1.06 s; 51.5 / 65.8 | 0.98 s (0.91..1.34); 54.3 / 66.4 | equal |
| **Stop while requests wait** (stopq): Stop to the host leaving capturing; presses | 1.99 s (1.87..2.04); 3 (B refuses while one is pending) | 1.33 s (1.24..1.38); 1 | N faster; the move in flight reaches the host on both, nothing after it |
| stopq, memory | 46.3 / 59.4 | 47.4 / 63.8 | +4 MB private |
| **Jog burst** (20 moves sent as keys, each held 1 s by the proxy, scratch receiver): moves that reached the host; accepted | 10; 4 (in all three runs) | 20; 3 (in all three runs) | see below |
| jog, desktop CPU; wall; memory | 0.25 s; 12.1 s; 46.5 / 65.2 | 0.48 s; 21.7 s; 49.2 / 65.7 | CPU follows the requests sent (twice as many) |
| **Log thread**, N, queue on against off (the jog burst): CPU; peak private; log file | off 0.17 s (0.13..0.34); 62.4; none | on 0.48 s (0.44..0.53); 64.8; 4.5 KB | on sends 20, off 10 |
| **capround2** (scratch receiver running; the owner's six largest journals, 12.3 MB with the live run): longest state-read gap in the 30 s before the cap, and in the 10 s after it | 0.260 s; 0.270 s (n = 3) | 0.278 s; 0.255 s (n = 2, **incomplete**) | no gap after the cap longer than before, on either; N's words named the plane ("planes from 273 on ..."), so its read ran |
| capround2, memory | 58.2 / 81.7 | 64.0 / 91.0 (84.0..97.9) | +9 MB private |

**The jog burst** (the root asked for counts and words):
- B sent 10 moves; the other 10 were refused at the desktop with "Wait for the previous control request". The
  host accepted 4 of the 10 and refused 6 with "State changed on another controller".
- N sent all 20; the host accepted 3 and refused 17 with the same words. The lens's own move changes the host's
  revisions before the next waiting move goes.
- So in this driver's burst slightly fewer moves reached the lens on N (3 against 4, the same in all six runs).
  Nothing was lost silently on either build.
- In the desktop itself the jog controls are greyed while a request waits (no-drop §10's table), so only a driver
  can make such a burst. Nothing in the traces shows the owner's own controls producing it. Not checked on the rig.

**Verdict against rule 51** (ARGUED from the figures above and the owed runs below):
- **No regression shown in what already ships.**
  - Capture: all seven pairs pass.
  - Develop: the repeat passes every B-N pair, and B fails its own A/A pair.
  - The ladder (frame cost and interval) and the start are unchanged; the owed runs confirm the ladder.
- **Develop's peak private memory, found noise in the last cells (below):** at first it read higher on candidate 19,
  with the switches on or off.
  - N exceeds B by +28, +31 and +49 MB in three sessions; peak working set is equal (1,800 to 1,808 MB).
  - N with all three switches off (2,412.6 MB) equals N on (2,416.3 MB), so it does not come from the switched
    code.
  - B's three runs range 2,363.5 to 2,391.0 MB; N's four range 2,391.8 to 2,421.7. The ranges touch but do not
    overlap.
  - Resolved in "Part 2, the last two cells": with n = 9 per arm the ranges overlap; the difference is the height
    of a one-second loading spike, and the steady state is equal.
- **Switched off costs nothing:** the start cell is equal off and on; sweep and ladder with N off equal B.
- **Switched on:**
  - The sweep's CPU per position is inside the noise (the part 2 run's +19 % with n = 2 did not repeat).
  - `STREHL_REQUEST_QUEUE` adds a fixed 4.5 MB of private memory (below).
  - The ladder is unchanged.
- **The queue's own work:** Stop is faster with requests waiting (1.33 against 1.99 s). A calibration at launch is
  equal. The log is 4.5 KB for a burst.

### Part 2, the owed runs (2026-12-17, 22:58 to 23:19, under the root's second quiet.flag)

`extra19.py`, arms B (candidate 18), on (candidate 19), off (all three switches off), and one switch off at a time.
- Raw outputs: `C:\strehl-scratch\impl\integration\c19\owed1\` (sweep, ladder) and `owed2\` (develop memory,
  capround2, the sweep split by switch). Logs `owed1.log` and `owed2.log`; tables in `results-part2/owed-*.txt`.
- Every cell is complete. The idle probes before and after each cell read idle_s 981 to 2,239 with wow 0, and host
  load was 0 to 6 % around every run.

Figures are medians, with the range in brackets and n = 3 per arm unless marked (MEASURED).

| Item | B | N on | N off | One switch off (q-off / cw-off / hl-off) |
| --- | --- | --- | --- | --- |
| **1. Sweep** CPU per position, ms | 10.07 (9.94..11.11) | 10.98 (9.94..12.01); split run 11.49 (10.85..12.27) | 10.46 (10.20..11.75) | 11.11 (9.68..12.14) / 10.98 (10.33..12.40) / 10.46 (10.20..12.78) |
| sweep CPU per request sent (125), ms | 9.75 | 10.62; 11.13 | 10.13 | 10.75 / 10.62 / 10.13 |
| sweep wall, s | 33.16 | 32.99; 33.35 | 32.73 | 33.08 / 33.11 / 32.80 |
| sweep peak working set / private, MB | 28.3 / 57.1 | 28.9 / 61.4; 28.6 / 60.8 | 28.5 / 56.4 | q-off 27.9 / **56.3**; cw-off 29.2 / 60.9; hl-off 29.2 / 60.6 |
| **2. Ladder** frame cost p50 / p95 / p99, ms | 0.951 / 2.286 (1.78..2.35) / 2.668 | 0.901 / 1.868 (1.74..2.11) / 2.452 | 0.871 / 1.709 (1.65..2.22) / 2.465 | not run (no difference to split) |
| ladder update p50 / p95 / p99 | 0.424 / 0.872 / 1.531 | 0.429 / 0.848 / 1.469 | 0.432 / 0.953 / 1.560 | |
| ladder interval p50 / p95 / p99 | 16.655 / 17.057 / 17.264 | 16.652 / 17.067 / 17.295 | 16.651 / 17.054 / 17.289 | |
| ladder memory | 259.5 / 684.4 | 257.9 / 685.7 | 258.7 / 685.5 | |
| **3. Develop memory** (one run per arm) | 1,807.7 / 2,367.7 | 1,801.1 / 2,416.3 | 1,800.6 / 2,412.6 | |
| **4. capround2**, sixth run (N): longest read gap before / after the cap | | 0.276 / 0.268 s; words "planes from 272 on ..."; 67.9 / 97.7 MB | | |

What the owed runs show:
- **1. The sweep's CPU.**
  - The part 2 run's +2.2 ms a position (n = 2) did not repeat. With n = 3 per arm, interleaved, all six arms'
    ranges overlap (about 9.7 to 12.8 ms a position), so no switch's share can be resolved. It is inside the noise.
  - Per request sent: about 10 ms of desktop CPU on every arm, B included. The wall time is equal.
  - The one resolvable difference is memory. **`STREHL_REQUEST_QUEUE` adds about 4.5 MB of peak private memory**:
    q-off 56.3 MB, the same as all-off 56.4 and B 57.1, while every arm with the queue on reads 60.6 to 61.4. The
    working set is unchanged.
  - It is the same size over a 125-request sweep and over the 20-request jog burst (62.4 off against 64.8 on), so
    it is a fixed cost of the queue being on, not per request. Which part (the log thread, the outbox, the hold
    link) is not separated: no switch turns the log off with the queue on. That share cannot be split without new
    code.
- **2. The ladder's frame cost.**
  - The part 2 run's +0.43 ms p95 did not repeat: N on 1.87, N off 1.71, B 2.29, all overlapping. The interval
    and memory are equal.
  - What runs per frame in the plan view (VERIFIED from code):
    - `View::plan_cap_words` (`capture-holds.rs` line 430) is called on every redraw of the hold rows (line 1630)
      and in the control snapshot (line 1233). It runs only when the host defines holds; with none, `View::read`
      gives no view.
    - With holds, it reads `STREHL_CAP_WORDS` from the environment, builds `stack_times`: a `Vec` of one `f64` per
      plane (`capture-hold-cap.rs` lines 107 to 151). It then walks it once per enabled hold (`cap_fall`) and
      formats one line per hold whose cap falls inside the plan.
    - That work is proportional to the plan's planes times its enabled holds: about 1,500 additions and one
      allocation for a 1,500-plane plan. It is recomputed every frame, not cached.
  - The ladder cell's stand-in defines no hold, so it does not run there. No cell timed a plan view with holds
    and a long plan; at that size it is ARGUED to be microseconds. Nothing in it is unbounded or independent of
    the work, so nothing needs fixing before shipping; caching it per snapshot would remove it.
- **3. Develop memory.** See the verdict: not from the switches. The source is not found.
- **4. capround2.** Now complete (6 of 6: B 3, N 3). The first round after the cap read the owner-sized journals
  (12.3 MB in all) with no longer state-read gap than before it (N 0.268 s after against 0.276 s before). N's
  peak private memory is 91 to 98 MB against B's 80 to 82, while it holds the read marks and fingerprints.

### Incomplete and owed (rules 54 and 55)

- Part 2's cells are complete: the nine main cells, `capround2` (6 of 6 after the owed run), and the owed
  attribution runs.
- Still open: the log thread's share of the queue's fixed 4.5 MB (needs code to separate). The develop memory
  question and the plan view with a hold defined are answered in "Part 2, the last two cells".

### Part 2, the last two cells (2026-12-17, 23:23 to 23:46, under the root's quiet.flag)

**1. The plan view with a hold defined** (`holdview19.py`; MEASURED).
- Setup:
  - Host: the real `strehl-capture-headless --demo` with one host hold, Heating (the hold fixture; settle 900 s).
  - Plan: 350 or 1,500 planes, with a highlight ladder (4 RAWs every second plane at 1/5 s and a shorter rung at
    1/10 s; the demo camera lists three shutters).
  - Cap: "in" is max_minutes 16, so the cap falls inside the plan and a line is formatted. A headless desktop
    read it first, for example "Heating will be released at about 23:54, about plane 9 of 1500: its 16 minutes
    count from when it goes on, its 900 s settle included; split the stack, or raise this hold's limit ...".
    "Out" is max_minutes 1440: no line.
- Renders: per case, nine traced offscreen renders of Capture at 1680 by 1050, 20 s of redraws, 1,229 frames
  each.
- Arms, interleaved on, cw-off, B, B, cw-off, on, on, cw-off, B:
  - on: candidate 19.
  - cw-off: candidate 19 with `STREHL_CAP_WORDS=off`.
  - B: candidate 18.
- The hold rows sit below the visible part of the plan column, but the column is one `ScrollArea::show`, which
  lays out its whole content every frame. So `plan_rows` and `View::plan_cap_words` (`capture-holds.rs` lines 1530
  and 1630) ran on every one of these frames (VERIFIED from code).
- Each case's idle probe read idle_s 2,827 to 3,867 with wow 0; host load was 0 to 4 %.
- `plan_cap_words` was not timed on its own: no trace point reaches it without new code in the crate, and a bench
  in the test tree would need a rebuild of the crate.

Medians, range in brackets, n = 3 per arm (ms; memory MB):

| Case | Arm | Update p50 / p95 / p99 | Frame cost p50 / p95 / p99 | Interval p99 | Peak WS / private |
| --- | --- | --- | --- | --- | --- |
| 350, cap in | on | 0.480 (0.468..0.480) / 1.273 / 1.677 | 0.907 / 2.012 (1.94..2.02) / 3.004 | 17.41 | 260.3 / 654.5 |
| | cw-off | 0.483 (0.482..0.485) / 1.288 / 1.653 | 0.918 / 2.048 (2.00..2.06) / 2.819 | 17.30 | 255.8 / 650.5 |
| | B | 0.477 (0.472..0.482) / 1.285 / 1.637 | 0.899 / 1.979 (1.96..2.01) / 2.866 | 17.41 | 255.1 / 648.9 |
| 350, cap out | on | 0.482 (0.471..0.488) / 1.274 / 1.572 | 0.909 / 2.023 / 3.010 | 17.31 | 256.9 / 651.4 |
| | cw-off | 0.475 (0.474..0.475) / 1.308 / 1.649 | 0.897 / 2.025 / 2.750 | 17.33 | 264.6 / 657.2 |
| | B | 0.460 (0.456..0.485) / 1.226 / 1.632 | 0.891 / 1.981 / 3.122 | 17.36 | 258.2 / 654.2 |
| 1,500, cap in | on | 0.522 (0.514..0.524) / 1.350 / 1.713 | 0.949 / 2.043 / 2.906 | 17.37 | 257.6 / 649.9 |
| | cw-off | 0.513 (0.510..0.519) / 1.312 / 1.623 | 0.959 / 2.057 / 3.264 | 17.26 | 264.2 / 656.3 |
| | B | 0.505 (0.497..0.506) / 1.332 / 1.603 | 0.931 / 2.052 / 3.138 | 17.45 | 256.6 / 650.5 |
| 1,500, cap out | on | 0.511 (0.507..0.523) / 1.312 / 1.683 | 0.932 / 2.022 / 2.708 | 17.32 | 263.9 / 655.4 |
| | cw-off | 0.505 (0.504..0.516) / 1.342 / 1.611 | 0.933 / 2.049 / 2.795 | 17.39 | 260.4 / 655.0 |
| | B | 0.505 (0.494..0.517) / 1.334 / 1.684 | 0.938 / 2.084 / 2.941 | 17.29 | 263.6 / 651.5 |

**Verdict: on against `STREHL_CAP_WORDS=off` is inside the noise at both sizes, cap in or out.**
- The ranges of every percentile overlap between on and cw-off. The interval p99 stays at 17.26 to 17.45 ms on
  every arm, and memory is within ±8 MB with no order.
- The largest difference is the 1,500-plane case with the cap in. Update p50 is 0.522 ms on against 0.513 cw-off
  (ranges overlap) and 0.505 B (ranges do not). That puts an upper bound of about 10 to 17 µs a frame on the cap
  line's estimate at 1,500 planes: about 0.1 % of a 16.7 ms frame. The p95 and p99 do not move with it.
- Nothing to cache before landing on this evidence (ARGUED from the figures). Caching per snapshot remains a
  cheap option if a larger plan or many holds ever show it.

**2. Develop's peak private memory, noise or real** (`devmem19.py`; MEASURED).
- Develop harness runs (the harlequin), interleaved B N B2 N B B2 N B N B2 B N B N B N N.
- B2 is a second copy of `c18\package2` in scratch, as an A/A control (same SHA-256, `876946e8...`); it is
  deleted afterwards.
- Private bytes were sampled every 0.1 s through every run. The cell's idle probe read idle_s 2,469 to 2,756 with
  wow 0; host load was 0 to 6 %.

| Arm | Runs | Peak private, MB, each run | Median (range) | Peak working set median (range) |
| --- | --- | --- | --- | --- |
| B (candidate 18) | 6 here, 3 earlier | 2367.4, 2420.1, 2412.4, 2358.8, 2392.2, 2392.4; earlier 2391.0, 2363.5, 2367.7 | 2391.0 (2358.8..2420.1), n = 9 | 1802.2 (1798.2..1808.4) |
| N off (candidate 19, three switches off) | 8 here, 1 earlier | 2408.7, 2399.4, 2399.3, 2417.2, 2421.5, 2423.7, 2416.5, 2392.0; earlier 2412.6 | 2412.6 (2392.0..2423.7), n = 9 | 1805.1 (1798.6..1819.3) |
| B2 (A/A copy of B) | 3 | 2380.3, 2388.7, 2390.0 | 2388.7 (2380.3..2390.0) | 1761.6 (1743.4..1844.8) |

**Verdict: noise in a load-time peak; the steady state is equal.**
- The ranges overlap. B's 2,420.1 is above seven of N off's nine runs; N off's lowest, 2,392.0, is below four of
  B's.
- Do B and B2 differ by as much as B and N off? No: the A/A medians differ by 2 MB (B2's three runs fall inside
  B's range), while B and N off differ by 22 MB. But B's own spread between runs is 61 MB.
- Where they part: every run's peak is a transient about 0.9 to 1.0 s after the process starts (the run loading).
  Medians at the 1 s sample: B 2,375, N off 2,390, B2 2,342 MB. After it, private bytes are the same on all three
  arms: 1,416 MB at 3 to 5 s, 1,378 MB from 7 s.
- So the difference is the height of a one-second loading spike sampled at its top, and it varies between runs of
  the same build as much as between builds. Neither lane changed develop code, and the switched code is not
  involved (off equals on).
- Not counted as a regression (ARGUED).

### Still not measured after part 2

- `plan_cap_words` on its own (no timer without new crate code). The bound above comes from whole frames.
- A plan with several holds. The owner's rig defines one hold.
- Paint during a live burst.
- The native window.
- A cold disk for the cap read.
- The log thread's share of the queue's 4.5 MB.
- The rig.

### Not measured in part 2

Paint during a live burst (the input script has no keys; the jog cell is headless). The native window. A cold
disk for the journal read (the copies were warm). The rig.

### Installed (2026-12-18, 00:29, PC only)

The owner's word, through the root (about 00:05 on 2026-12-18): "Install candidate 19 on the PC, replacing the
Strehl install folder after a backup and restarting your receiver once". PC only: no Pi, rig, camera or settings
change. Times are from `idle.ps1`.

**As found** (VERIFIED, 00:28; read only):
- Installed: candidate 17, `Strehl.exe` `a94879163404c3c9...acb00`, `strehl-cli.exe` `80cdec7490dcde60...50f1`.
- Package: `c19\package`, `Strehl.exe` `795f8f95...d8699f8`, `strehl-cli.exe` `461a76b2...d3996cc`, equal to the
  receipt.
- PC state: idle_s 6,353, wow 0, no quiet flag.
- Processes from the install folder: only the receiver, pid 89180, `"...\Programs\Strehl\Strehl.exe"
  --capture-receiver --config "...\StrehlCaptureReceiver\receiver.json"`, started 12-17 06:23:27, listening on
  0.0.0.0:8789. No desktop window was open, so none was closed; the owner opens Strehl as usual.
- The camera host, read with one GET of `/api/state` (`c17/host-holds.py`, no command): phase disconnected, not
  busy, no hold active or standing, Heating defined, no alert.
- The receiver's `/api/status` (`c19/receiver-status.py`, its own key, not printed): ok. Its latest saved RAW is
  rig day 10's (12-17, 14:18); nothing was arriving.
- `%LOCALAPPDATA%\Strehl\holds\` was empty.

**The owner's files** (`c19/owner-files19.py`, `c19\install\owner-before.tsv`): 25 lines, read before and after.
- Candidate 17's set: the 19 settings and state files, `receiver.json`, a digest of the `D:\StrehlCaptures`
  listing (17,470 files) and the holds folder.
- Plus the receiver's run lists (`receiver.runs.json`, `receiver.stored-sizes.json`) and `native-desktop.json`.
- Shortcuts and the firewall rule were recorded too (`links-before.txt`):
  - `Strehl Capture.lnk` (the installed `Strehl.exe --capture`).
  - `Strehl RAW Receiver.lnk` (Startup; PowerShell running `Start receiver automatically.ps1`).
  - "Strehl RAW receiver (installed desktop) - home LAN only" (inbound allow, the installed `Strehl.exe`).

**The install** (VERIFIED):
1. **Backup** `%LOCALAPPDATA%\Programs\Strehl-backup-20261218-c17-desktop-fc8611a18cf28ab6` (robocopy /E exit 1).
   It has 10 files, the same count as the install, all equal by hash; its `Strehl.exe` is `a9487916...acb00`.
   Every file in the install folder is in candidate 17's receipt (9) or is the receipt itself, so nothing of the
   owner's lived there.
2. **Receiver stopped at 00:29:28.7**, `Stop-Process -Id 89180`; it was gone at once. The holds were read again
   just before: none.
3. `robocopy C:\strehl-scratch\impl\integration\c19\package "%LOCALAPPDATA%\Programs\Strehl" /E /XD source`
   (exit 1: 6 copied, 4 equal).
4. **Receiver started at 00:29:31.2** by `Start receiver automatically.ps1`, the Startup shortcut's own script
   (exit 0). It is the same program path, the same arguments and the exe's folder as working folder. Pid 109400,
   listening on 0.0.0.0:8789, `/api/status` ok. **Down 2.6 s.**

**Read back** (VERIFIED):

| Check | Result |
| --- | --- |
| Installed files against the package's receipt | 9 of 9 equal; `desktop-package.json` equal; 10 files in the folder |
| `Strehl.exe` / `strehl-cli.exe` | `795f8f95bcfbf4173b4b3539c5784f2968c534d2ac9423b4b51a21587d8699f8` / `461a76b2f3021772ba3d63d3218c3c4f30d8589ec7f595b5e94375af9d3996cc` |
| Version lines | `strehl-cli.exe --version` and `Strehl.exe --engine-worker --version` (the engine path, which runs before any desktop code) both give `strehl 0.1.0-alpha.6 (desktop-ba170de2daa14c26)`. The desktop has no `--version` of its own and was not launched. |
| Receiver | pid 109400, the as-found command line, listening on 0.0.0.0:8789, `/api/status` ok |
| Shortcuts and firewall rule | equal to before (targets, arguments, working folders, file hashes; the rule's program path) |
| The owner's 25 lines, including the `D:\StrehlCaptures` listing digest and the receiver's run lists | all equal |
| Files the receiver wrote on start (outside the set) | `receiver.pid`, `receiver.log` and `receiver-error.log` (both empty), as at every start |
| Camera host | read again: disconnected, no hold, no alert. No command was sent to it; the Pi stays on candidate 16's payload. |
| `%LOCALAPPDATA%\Strehl\logs` | does not exist yet. It appears when the owner opens the desktop and the first control request is logged. |

**Backups beside the install folder** (`%LOCALAPPDATA%\Programs`):
- Kept:
  - `Strehl-backup-20261218-c17-desktop-fc8611a18cf28ab6`: made now; candidate 17; the roll-back.
  - `Strehl-backup-20261217-pre-c17`: candidate 16, `desktop-273690463d57a228`; the backup before it.
- Kept because their names do not name a candidate (fix-round installs, 1,191 files each, about 122 MB each):
  - `Strehl-backup-20261209-pre-handover`: `desktop-bb08ab2446905786`.
  - `Strehl-backup-20261210-pre-reportfix`: `desktop-da60f49e222aea45`.
  - `Strehl-backup-20261211-pre-acceptance`: `desktop-83f6ca522ea01536`.
- Deleted (name and `Strehl.exe` both identify an earlier candidate install's backup; each `Strehl.exe` matched
  its own receipt and the build recorded in this file):
  - `Strehl-backup-20261215-pre-c15`: candidate 14, `desktop-d8ec74bdbf584e08`, 10 files, 105.0 MB.
  - `Strehl-backup-20261216-pre-c16`: candidate 15, `desktop-5a08dae8bbe8f782`, 10 files, 105.6 MB.

**Roll-back to candidate 17:**
1. If a hold is on, Release now, and read it released.
2. `Stop receiver.ps1`.
3. `robocopy "%LOCALAPPDATA%\Programs\Strehl-backup-20261218-c17-desktop-fc8611a18cf28ab6"
   "%LOCALAPPDATA%\Programs\Strehl" /E`.
4. `Start receiver automatically.ps1`.

Candidate 17 reads everything candidate 19 writes, because nothing new is saved per photograph. The request log
is a new file candidate 17 ignores.

The installed desktop was not opened and nothing read the owner's settings. Scratch kept: `c19\package`,
`c18\package2`, `c17`, `c16` and the part 2 traces.
