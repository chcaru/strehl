# Lane qf-gate: a gain term in the four-shot group check (log entry Q13)

Status: built behind a switch, off by default. Worktree `C:\strehl-scratch\impl\wt\qf-gate`, branch
`impl/qf-gate`, base main `f145d884d`. Commits: `5fac1990f` (the change and its tests), `99dca2151` (a print in
the real-frame test), then this record.

## What was built

The group check fitted each member's shift with no gain term: the residual was `e = kk - c` (`kk` the member's
block luma at the read position, `c` member 1's). A change of light of a few per cent between members leaves
`(g - 1) c` in every residual; the fit reads it as noise, its structure falls to zero, and the gate refuses a
good group as "offsets unmeasurable" (or misreads its offset as a slip, below). With the switch on the residual
is `e = kk / g - c`, `g = sum kk / sum c` from the same sums at the same read position (`Fit::gain`'s ratio).

**The in-loop form.** A per-position division cannot use the same pass's `g`: it is known only once the pass
has summed every position. The log's literal form would need a second pass, or the previous Gauss-Newton
step's gain (a gain-blind first step, and the last step's gain taken at another read position). `e` is linear
in `kk`, so the sums are formed without a division instead and finished with the gain of the same pass:

- `sum gx e = (sum gx kk) / g - sum gx c`, `sum gy e` likewise;
- `sum e e = (sum kk kk) / g^2 - 2 (sum kk c) / g + sum c c`.

Per position the member's pass forms four products and five sums (`gx kk`, `gy kk`, `kk`, `kk kk`, `kk c`)
where it formed one difference, three products and four sums: no division, no extra read. The reference's
three new sums (`gx c`, `gy c`, `c c`) are formed once per reference from the terms it keeps
(`Terms::with_gain_sums`). The finish (`pixel_shift::gain_normal`) divides the totals: five divisions per
normal-equation solve, not per position. A gain that is not positive and finite (no signal) is taken as 1.
ARGUED: algebraically the log's `e = kk / g - c`; numerically the subtractions lose about `c / gx` (10 to 100)
in relative precision of f64 sums whose rounding is near 1e-13, against the 1e-6 the structure needs.

Files:

- `crates/strehl-core/src/pixel-shift.rs`: `GAIN_ROW` (13), `gain_normal`, `normal_gain` and
  `Terms::normal_gain`, `Terms::with_gain_sums`; `Reference::with_gain_term(bool)` and `Reference::gain_term()`;
  `normal_from_rows` is generic over the row width (callers unchanged). `register` (the free function) and every
  `Reference` made without `with_gain_term(true)` are unchanged.
- `crates/strehl-core/src/pixel-shift-windows.rs`: `Settings::gain_term` (false in `settings()` and
  `settings_before_review()`); the block start's reference takes it.
- `crates/strehl-gpu/src/group-check.wgsl`, `group-check.rs`: a uniform word (92, `q.x`) selects the form;
  `ref_terms` adds the three reference sums per row after its five, `normal` writes 13 sums a row. New public
  functions: `group_check_gain_term(.., gain_term)`, `cpu_group_check_gain(.., gain_term)`, `self_test_gain()`
  (run once per process, only by a process that asks for the gain term), and the hidden
  `group_check_with_control_gain`. `group_check`, `cpu_group_check` and `group_check_with_control` keep their
  signatures and behaviour. The uniform grows from 92 to 96 words.
- `crates/strehl-cli/src/pixel-shift-cmd.rs`: the switch, the versions, the CPU and device callers;
  `pixel-shift-offsets.rs`: `window_settings` sets `gain_term`; `highlight-plan-journal.rs`: its fingerprint reads
  `group_check_version()` (4 when off, as before).

**The switch: `STREHL_GROUP_CHECK_GAIN`** (`GROUP_CHECK_GAIN_ENV`): `on` or `1`; unset, empty, `off` or `0` is
off (the default); anything else is an error where the group journal opens (a render's and `follow`'s start)
and in `strehl pixel-shift`. It reaches the group check on the CPU (`group_fits`) and on the device
(`device_check`), and the windows' per-window start (`window_settings`). It does not reach the other users of
the fit: measured assembly's field and row-term tiles, the stillness probe, the subject check, highlight fusion's
companion registration (see "Not done").

**Versions and caches.** `GROUP_CHECK_VERSION` stays 4. A process with the switch on measures and journals at
`group_check_version()` = `4 | GAIN_TERM_VERSION_BIT` (`1 << 16`, 65540): the group journal, its fields records
and its windows records are written and read at the process's version, so neither form reads the other's
records, and a build that predates the switch reads none of the gain term's (it reads only `v == 4`). The bit
sits far above any version number, so a later bump of `GROUP_CHECK_VERSION` cannot meet it. Off writes and reads
exactly what the base does. The windows records' identity also carries the estimator settings' `Debug`, which
now names `gain_term`; those records are keyed on the build's hash as well, so no build reads another's anyway.
The highlight plan journal's fingerprint includes every `STREHL_*` variable, so the switch separates it too. The
in-process caches (`measured_groups`, `windowed`) live within one process, whose switch is fixed.

## Commands and checks

Builds: `--locked`, `CARGO_BUILD_JOBS=4`, `CARGO_INCREMENTAL=0`, line-tables-only debug, NASM from
`%LOCALAPPDATA%\bin\NASM` on `PATH`; "Compiling strehl-core / strehl-gpu / strehl-cli" seen for each run.

| Check | Command | Exit | Result |
| --- | --- | --- | --- |
| Core tests | `cargo test --locked -p strehl-core` | 0 | lib 902 passed, 13 ignored; every other target passed |
| Windows gain step | `cargo test --locked --release -p strehl-core --lib a_ten_per_cent_step -- --nocapture` | 0 | see control 4 |
| GPU crate tests | `cargo test --locked -p strehl-gpu` | 0 | 7 passed; device tests ignored (run below) |
| CLI library tests | `cargo test --locked -p strehl-cli --lib` | 101 | 674 passed, 13 failed, 34 ignored |
| The 13 failures alone | `cargo test --locked -p strehl-cli --lib -- merge_cmd::gatefloor merge_cmd::known_scene_benchmark` | 101 | the same 13: they need `STREHL_GREEN_PROBE_OUTPUT` and `STREHL_M194G_BRIDGE_PRIVATE_OUTPUT` from a harness (experiments m194f, m194g, native green probe); no file of this change |
| Clippy | `cargo clippy --locked -p <crate> --all-targets --no-deps -- -D warnings` | core 101, gpu 0, cli 101 | core 48 and cli 37 findings, none in a file this lane touched (VERIFIED by location); ARGUED pre-existing |
| Format | `cargo fmt -p <crate> -- --check` | 1 each | diffs only in files this lane did not touch (`color.rs`, `image_out.rs`, ...); `rustfmt --edition 2024 --check` on each touched file: 0 |
| Device equality | `cargo test --locked -p strehl-gpu --test group-check -- --ignored` (five named tests, not the timing one) | 0 | 5 passed |
| Device pins | `cargo test --locked -p strehl-cli --lib -- --ignored device_measurement_bits_are_pinned_to_the_check_version device_gain_term_measurement_bits_are_pinned` | 0 | 2 passed |

New tests (not ignored unless said): core
`a_change_of_light_between_members_keeps_its_structure_with_the_gain_term`,
`gain_normal_reduces_to_the_nine_sum_form`, the bit-for-bit terms test extended to both forms; windows
`a_ten_per_cent_step_of_light_keeps_the_windows_with_the_gain_term`; CLI
`the_gain_term_switch_reads_on_and_off`, `gain_term_measurements_are_journaled_apart`,
`gain_term_measurement_bits_are_pinned` (digest `5c176a3c...`; the base's `cfb79cf1...` still pins off),
`the_gate_passes_a_dimmed_member_with_the_gain_term_only`; ignored: `device_gain_term_measurement_bits_are_pinned`,
GPU `the_device_gain_term_group_check_is_the_cpus`, and two real-frame tests: `qf_gain_fallback` (the review's
`qhr_gain_fallback` running the fix in the loop, no pre-division) and `qf_device_matches_cpu_on_captures`.

The real-frame runs used the release test harness of `99dca2151`'s source (the same code as `5fac1990f` but for
the print), `STREHL_GPU_FOLD=off` (group checks on the CPU), a private `STREHL_CACHE_DIR`, `RAYON_NUM_THREADS=8`,
each arm a separate process with the switch unset or `on`. Inputs read only. Outputs in `qf-gate/results/`.

## Controls

**1. Failing input first: PASS (MEASURED).** Today's code (switch unset), member 3 of clean groups 2, 8 and 13 of
set `C` (8 s) scaled: refused at 0.95 on group 8 (1 of 3) and at 0.90 on groups 8 and 13 (2 of 3), "offsets
unmeasurable"; witness structure of member 3 at 0.90: 0.0 on all three. The review's numbers reproduced to the
third decimal (`results/clean-off.txt`). Synthetic failing inputs in each layer: core (structure under 0.8 at
0.95, 0.90 and 1.08 on a lit pedestal), windows (member 3 loses all 8 windows at 0.90), gate (a member at 0.85
reads structure 0 and its offset as (-2, 1), refused as a slipped shot: today's refusal can name the wrong cause).

**2. Switch on: PASS (MEASURED).** All 12 scaled arms pass, witness structure of member 3 0.990 to 0.999, windows
10 of 10 (`results/clean-on.txt`). Night 11's two real fall-backs keep four members: group 9 (gains 0.961, 0.918,
0.922) witness structure 0.998 / 0.996 / 0.996, group 10 (0.898, 0.880, 0.946) 0.994 / 0.991 / 0.998, both pass on
the windows and on the witness alone. The four near misses (groups 5, 11, 14, 15, 4 to 6 % off), whose witness
alone was unmeasurable or misread (group 14: offsets (1, -2) and (0, 0)), now pass on the witness too at 0.997 to
0.999 and read group 14's offsets as (1, -1) and (1, 0) (`results/real-*.txt`).

**3. Planted moves: PASS for every move of 0.6 photosite or more; FAIL as specified for 0.5 at a 10 % gain
(MEASURED, `results/plant2-*.txt`).** A group planted from a real member 1 at measured places, member 3's
subject patch (a ninth of the frame round the best window) moved across, at gains 1, 0.95 and 0.90:

| Move | Local test p99, gain 1 / 0.95 / 0.90 (witness; the same in both arms) | Today | Switch on |
| --- | --- | --- | --- |
| none | 0.189 / 0.184 / 0.177 | pass, pass, pass | pass, pass, pass |
| 0.5 | 0.513 / 0.511 / 0.508 | refused (local), refused (local), refused (**unmeasurable**) | refused, refused, **pass** |
| 0.6 | 0.609 / 0.608 / 0.607 | refused, refused, refused | refused, refused, refused |
| 0.75 | 0.755 / 0.753 / 0.751 | refused, refused, refused | refused, refused, refused |
| 1 | 0.984 / 0.983 / 0.983 | refused, refused, refused | refused, refused, refused |
| 2 | 1.932 / 1.931 / 1.931 | refused, refused, refused | refused, refused, refused |

The 0.5-photosite move with a 10 % change of light passes with the switch on. Its local reading is 0.508 in
both arms, under the limit of 0.51; today the group never reaches the local test, because the gain-blind fit
fails first. The fix leaves the motion test's readings unchanged (the witness's p99 is the same to four places
in both arms); it removes a refusal whose stated reason was wrong. The 0.5 control sits at the local test's own
limit (0.513 at full light): that test, not the gain term, decides moves near 0.5 photosite. One more
observation for the reviewer: a dimmer member lowers the local reading slightly (0.513 to 0.508 at 0.5;
regression dilution from the noisier member, ARGUED), so near the limit a change of light makes the motion test a
little more lenient in either arm.

**4. A 10 % gain step in the windows estimator's sweep: PASS (MEASURED).** On the plan's planted group (band
texture, photon and read noise) with member 3 at 0.9: without the gain term member 3 registers in none of 8
windows and is not placed; with it every member is placed on all 8 windows within 0.001 photosite of the plant
(member 3: 1.0805, -1.2108 for 1.08, -1.21; gain read 0.9001). Member 3's left half also moved 0.3 photosite,
at the same gain, with the gain term on: refused for its spread (0.173 photosite). Test
`a_ten_per_cent_step_of_light_keeps_the_windows_with_the_gain_term`.

**5. Verdicts over whole captures (MEASURED; `strehl pixel-shift`, the default gate: witness, windows first,
judge; `results/verdicts-*.txt`).**

| Capture | Groups | Off | On | Changed |
| --- | --- | --- | --- | --- |
| Night 11 `C`, 8 s | 16 | 11 pass, 3 parities, 2 unmeasurable | 13 pass, 3 parities | 2: groups 9, 10 unmeasurable -> pass |
| Night 11 `C`, 1 s | 8 | 6 pass, 2 parities | the same | 0 |
| Butterfly `D:\StrehlCaptures\stack-1796648455445-2293` | 99 | 63 pass, 3 parities, 33 local motion | the same | 0 |

No group changed from pass to refused. The butterfly is lane gate-windows' capture with known motion refusals
(33 under windows-first): all 33 stay refused for local motion. The structure the report prints for a group the
windows place is the windows' placeholder (1.0), so the witness's own structure is compared in control 6's run
(`results/device-vs-cpu-summary.txt`, the group check alone, without the windows):

- Set `C` 8 s: the witness alone changes on 6 groups (5, 9, 10, 11, 15 unmeasurable -> pass; 14, its offsets
  misread as a slip, -> pass at (1, -1), (1, 0)). The default gate already placed 5, 11, 14 and 15 on the
  windows, so its verdict changes only on 9 and 10. On the 7 groups the witness passes in both arms, members'
  structure rises by +0.000 to +0.185 (median +0.013).
- Set `C` 1 s: no verdict changes; structure +0.000 to +0.025 (median +0.001).
- Butterfly: no verdict changes (64 pass, 4 parities, 31 local motion on the witness alone); structure +0.000 to
  +0.003.
- In no group of the three captures did the gain term lower a member's structure.

The rebuilt path (N11 rebuilds a refused group from its measured positions; a member is placed above structure
0.8, `measured_assembly::MEASURED`). Groups refused in both arms: set `C` 8 s 3, 1 s 2, butterfly 35. One changes:
set `C`'s group 16, a real slip (offsets (0, -1), (0, -1), (0, 0) in both arms; the windows place m3 at +0.397,
-1.269), whose witness members go from 0.941 / 0.568 / 0.731 (two unplaceable) to 0.999 / 0.998 / 0.998. Under
windows-first the windows place that group in both arms, so its rebuild reads the windows' positions either way
(VERIFIED: both renders' logs place frame 15 at m2 (-0.11, -0.95), m3 (+0.40, -1.27), m4 (+0.08, -0.15),
`results/render-group-lines.txt`). Where the windows do not place a refused group, the gain term can now let the
witness place members it could not: placement from a fit that is now right, not a relaxed test.

**6. Device and CPU equal with the switch on: PASS (MEASURED).** `qf_device_matches_cpu_on_captures` on night 11
`C` 8 s (16 groups) and 1 s (8) and the butterfly (99): 246 measurements (each group off and on), device equal to
the CPU in every number, bit for bit, and the command line's own CPU path equal to both (exit 0;
`results/device-vs-cpu-captures.txt`). Run under the queue ticket and `gpu.lock` (10:36 to 10:38), the owner away.
Synthetic: GPU test on five synthetic groups, one with a member 10 % dimmer, every number bit for bit in both
forms; order controls 1 to 3 caught in the gain form; `self_test_gain` passes; device pins equal the CPU's digests
in both forms. The renders with the switch on ran with `STREHL_GROUP_CHECK_VERIFY=1` (below).

**7. Rule 57 pair: done (MEASURED renders; the look VERIFIED by eye on two windows a group).** Groups 9 and 10
of set `C`, each alone as a one-plane stack (copies of its four RAWs, the hunt's `arm.py planes=9|10 mode=copy`),
at the desktop's four-shot defaults, GPU fold. Off: "refused: offsets unmeasurable", "no member could be placed",
folded as one shot. On: assembled from four shots, the device's measurements equal to the CPU's (2 of 2). Native
crops of 384 px, one transform per pair, in `qf-gate/owner-pairs/` with `captions.txt`. What shows: the one-shot
plane's grain and colour speckle in the gaps and on the scales, and hard, partly false-coloured glint edges, go;
the four-shot plane is cleaner. The fine-band energy of the chosen windows is 0.31 to 0.44 of the one shot's, and
that is mostly noise and demosaic error. Whether more real fine detail comes back is not judged by eye here; the
hunt measured it (one shot keeps 0.68 to 0.87 of a four-shot neighbour's at 0.15 to 0.35 cycles/px). The windows
were chosen where the arms differ most, not as typical places. On the whole repeat set (16 planes at one focus,
render `on-c8-gpu`): 13 assembled, 3 rebuilt, 0 one shot (off: 11, 3, 2).

**Off is byte-identical to the base: PASS on both folds (VERIFIED, `results/renders.txt`).** Base binary:
candidate 19's `strehl-cli.exe` (SHA-256 `461a76b2...`), whose packaged source equals `f145d884d` in every file of
`crates/`, `Cargo.toml`, `Cargo.lock`, `rust-toolchain.toml` and the 267 experiment sources it includes (VERIFIED:
`diff -rq` and `git show` per file, 0 differences); the same compiler (1.98.0). It was built with the
`temporal-energy` feature as well, which the renders switch off (`STREHL_TEMPORAL_ENERGY=off`). This lane's
binary: `strehl-cli` at `99dca2151` (`strehl 0.1.0-alpha.6 (99dca21511c6)`, SHA-256 `37b2a81f...`), release.
Renders with `scripts/render.py` (the desktop's four-shot environment at its defaults, a private cache and
`LOCALAPPDATA`, the round's memory switches, ticket and `gpu.lock`, the owner away; every input listing unchanged):

| Stack | Fold | Base | Off |
| --- | --- | --- | --- |
| Set `C` 8 s (16 planes) | GPU | `06dd5007...` | `06dd5007...` |
| Set `C` 1 s (8 planes) | CPU | `5d96dd27...` | `5d96dd27...` |
| Group 9 alone (the base folds it as one shot) | CPU | `25dc361b...` | `25dc361b...`, and off on the GPU fold also `25dc361b...` |

The base's CPU-fold render of set `C` 8 s was stopped by the watchdog at 9.2 GB available (the round's rule),
so the CPU fold is shown on the 8-plane run and on group 9 instead. Off writes its journal records at `"v":4`
and the gain term at 65540 (`gain_term_measurements_are_journaled_apart`); the renders' private caches were
deleted after each render, so this was not checked on them.

## What the root should time (rule 51)

- The group check per group, switch off against on, on the CPU (`STREHL_GPU_FOLD=off`, or
  `STREHL_GROUP_CHECK_DEVICE=off`) and on the device: per member pass, one more product and sum per position
  (four products, five sums, against three products, four sums and a difference); per reference, one extra
  pass over the kept terms (three products a position); per solve, five divisions.
- The device's normal kernel and its read-back: 13 values a row instead of 9.
- The process's first gain-term group check: `self_test_gain` (synthetic groups, once).
- The windows' block start, the same per-window fit: `STREHL_FOLD_TRACE=1` step `WindowsMeasure`.
- Off: nothing new runs; the uniform buffer is 16 bytes larger. The number of Gauss-Newton passes per member can
  change with the switch on (today a step misled by a change of light can wander): worth counting with the times.
- A typical stack (the product close-up, night 11 `product`) and one that triggers the feature (set `C`, 8 s),
  both folds, off against on, `STREHL_FOLD_TRACE=1`.

## Not done, and why

- The other users of the fit stay gain-blind: measured assembly's field and row-term tiles
  (`field_fits`, `row_terms_of`, structure over 0.9 per tile), the stillness probe, the subject check, and
  highlight fusion's companion registration (`highlight_fusion.rs` near line 2197), which pre-scales the
  companion by the nominal exposure ratio and so carries any error of that ratio into the same `(g - 1) c`. Out of
  this lane's scope; `Reference::with_gain_term` makes each a one-line change for whoever takes it.
- No change to the retake policy or to the refusal's words. Groups whose light changed now pass, so no new verdict
  value was needed.

## Risks

- No bound on the gain: a member at half the light that still registers now passes, where today it is refused
  as unmeasurable. The witness and the assembly take the measured gain into account; whether a large change of
  light (a lamp fault, a misfire) should still refuse the group, under its own reason, is the architect's call.
- `structure` moves on groups that pass in both arms: up only, by +0.000 to +0.185 on the three captures (control
  5). `measured_assembly` places a member above 0.8 and `member_placements` (the stillness line) asks over 0.9, so
  the gain term can only add members to those; N11's field tiles fit without it and are unchanged.
- The device form adds a branch in `ref_terms` and `normal` on a uniform; the off branch's arithmetic is
  unchanged and the self-test and pins hold, but a driver could compile the two differently (no evidence of it).

## What a reviewer should attack

- The in-loop algebra: that the totals-form equals `e = kk / g - c` with the same pass's `g`, and that its
  cancellation is harmless at the A7CR's full scale (bright, near-clipped luma over large flat areas is the worst
  case; the planted and real tests are mid-tone).
- The 0.5-photosite plant that passes at a 10 % gain: whether the local test's limit (0.51) and its slight
  leniency for a dimmer member are acceptable now that such groups reach it.
- Whether a gain bound is needed (Risks), and whether the gain-blind users listed above should follow.
- The version scheme: an off process must never read a gain-term record, and an installed build must never read
  one; the journal test covers the main, fields and windows records at the record level, not end to end through
  a render with a shared cache.
- The choice of the near-miss and clean groups (the review's) and of the plant (one content, one patch place).

## Rule and incident notes

- The lane's first `strehl pixel-shift` counts run initialised the device (the witness at the windows' offsets runs
  there by default) without the GPU lock, for about a minute, while no one held it; stopped and rerun with
  `STREHL_GPU_FOLD=off`. The CLI library's unit tests may also touch the device briefly (`measure` uses it when
  present), as they do for every lane.
- The 13 harness-dependent CLI tests left folders in `%TEMP%`; this lane's (pids 109660, 100744) were removed.

## Kept

In git: this record, `qf-gate/results/` (the runs' outputs, verdict summaries, the render ledger and the renders'
group lines), `qf-gate/scripts/`, `qf-gate/owner-pairs/` (12 crops, 2.7 MB, and `captions.txt`).
On disk: `C:\strehl-scratch\impl\qf-gate\` keeps the two binaries (`bin\`, 83 MB) and the four rule 57 masters
(`render\off-g9`, `on-g9`, `off-g10`, `on-g10`, about 0.7 GB each) for the reviewer; the other renders, caches,
copies of the arms and comparison sources are deleted. The worktree's `target` folder is left for the root.
