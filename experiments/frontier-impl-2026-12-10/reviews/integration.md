# Review of the integration's own code (2026-12-10, night)

Reviewer: independent; I wrote none of the integration. Worktree `C:\strehl-scratch\impl\wt\rr-integ`,
branch `impl/rr-integ`, started at fbfcb2912 (the head of `impl/integration`). Scope: the integration's
non-merge commits (29b12e672, 24a7517e4, 8d0a5dd51 and the records) and the hand-made part of each merge
(`git show --remerge-diff`: 9d20abd67, c94ae688f, e4da5817b; the other merges had no conflicts). Scripts,
renders and logs cited are in [integration/](integration/).

## Verdict

**ACCEPT WITH FIXES**, with one item for the root that is not the integration's own (finding 3).

The conflict resolutions are right, the camera profile carries every number of the two lane files
unchanged, the master is byte-identical on both folds, and every Capture settings file follows
`--capture-settings`. I fixed two defects in the integration's code, each with a test that failed first,
and added tests where the integration's new behaviour had none.

## Fixes I made

| Commit | What | Control |
| --- | --- | --- |
| efc5d9bcf | **The lamp's automatic check and the stillness probe now wait for guide frames**; Check lamp is refused while they run. With guide frames on, the stack's Start is sent later, by the guide frames' own poll. In that same poll the lamp check began (its guard read a state taken before the send), so `lamp.running()`, and with it `not_a_stack()`, stayed true through the whole stack: the desktop would not follow, check or deck that stack. The probe, in the same poll, had its request refused and was lost. `capture-workspace.rs` (lamp guard, probe guard, `check_lamp`). | `the_lamp_check_and_the_probe_wait_for_the_guide_frames` failed before the fix (exit 101, "the lamp check waits for the guide frames"), passes after. |
| efc5d9bcf | Test for round 2's "Start, the lamp check and the probe take the camera in turn", which had none: probe running refuses Start and Check lamp and holds the lamp's own check back; lamp running holds the probe back; a failed probe holds nothing. | With Start's probe check removed, `start_the_lamp_check_and_the_probe_take_the_camera_in_turn` fails (exit 101); the 8 other own-run tests, the integration's probe test among them, still pass. |
| 5816ffe55 | **The wrapped strip's rows start under the first chip.** Rows after the first began 14 px to the left: `ui.add_space(label_w)` adds no item spacing, so the gap after "Pre-flight" was lost ("Receiver" left of "Rig" at 1060 px, [strip-1060-before-fix-crop.png](integration/strip-1060-before-fix-crop.png); fixed, [strip-1060-crop.png](integration/strip-1060-crop.png)). The layout function already counted the gap. | `the_wrapped_rows_start_under_the_first_chip` draws the strip at 640 px: failed before ("row 1 starts at 98.06 px, the first row's first chip at 112.06 px"), passes after. |
| a39cf93f8 | Test: a user's `capture-camera.toml` that does not read is said ("not used") and never used. Cases: TOML that does not parse, an unknown key (cadence table and exposure table), a wrong type, a float ISO, `nan`, no cadence, no exposure table; for the A7CR (shipped profile holds), another camera and no model (conservative default). | With `deny_unknown_fields` removed from the profile types the test fails on the unknown key (exit 101); the 21 other exposure-rule tests pass. |
| 0090b7938 | Clippy in my own test. | |

## The three pieces I broke (and a fourth for question 7)

| Broken | Caught by | Exit |
| --- | --- | --- |
| Start's "stillness probe is running" check removed | my new test only | 101 |
| `factors_at` boundary `<=` made `<` (ISO 400 takes the ISO 100 factors) | the integration's `the_filled_rows_variance_is_read_by_iso` | 101 |
| `deny_unknown_fields` removed from the exposure profile | my new test only | 101 |
| c6's refused-run check moved into `OwnRun::observe_guessed` removed (question 7) | the adapted `a_refused_proof_plane_fails_at_once` and `a_refused_test_shot_fails_at_once_with_the_reason` | 101 |

Each restored afterwards; the suites below ran on the restored tree.

## Answers to the root's questions

### 1. Conflict resolutions (session.rs, worker.rs, capture-workspace.rs)

VERIFIED by reading the remerge diffs and the merged code.

- `session.rs`: c6's `storage_admits` and c8a's `dispatch_hold`/`is_hold`/`fresh_request` are separate
  methods; the conflict was only their neighbouring text. `capabilities` keeps `holds` and `run_request`;
  `capture_requests` is set after `holds`. Nothing reordered.
- `worker.rs`: `Run` carries `rig` (c5) and `holds` (c8a); both initialisers in `capture_program` and
  `followup` set both. `rig` differs between the two (`rig.or(managed..)` against `managed..`) exactly as on
  c5's branch.
- Order on the host: Start and `capture_positions` call `storage_admits` in `dispatch`, before an action
  exists (session.rs 960, 1024), so a refused start applies no hold. Holds begin inside the run's closure
  after the warm-ups (worker.rs 2082) and `h.end` runs after the closure whatever it returned (2325): every
  exit path, the hold refusal and the new admission refusal included, releases. Test and survey runs take
  no holds (`not_a_stack`, 1865); the lamp check is a survey or positions run of single RAWs, so it takes
  none. Every frame of a stack, its highlight groups, sentinels and the retakes after it (`followup`,
  3697) is taken between begin and end.
- `capture-workspace.rs` (round 1): module declarations only.

### 2. One mechanism for "which run is mine"

The interleavings (desktop, one thread, `poll_tools` order: test shot, proof picture, guide frames, lamp
poll, ..., proof plane, lamp auto-start, probe):

| Interleaving | Before my fix | Now |
| --- | --- | --- |
| Probe running; Start, Check lamp | refused | refused (tested) |
| Probe running; lamp wanted | waits | waits (tested) |
| Lamp running; probe wanted | not sent, stays wanted | the same (tested) |
| Both wanted in one poll | the lamp starts first (earlier in the poll), the probe waits | the same |
| Guide frames send the stack's Start; lamp or probe wanted | **both start in that poll** (defect above) | wait for the guide frames to end (tested) |
| Probe's request refused (409 storage, or any error) | named host: not listed, answered: Lost with the reason; old host: `run_refused`: Lost. Plan shutter put back, Failed; nothing holds Start | the same (tested, named host) |
| Host restarts during the probe | named host: `capture_requests` empty, answered: Lost at once. Old host: Waiting until the 300 s limit (Start refused meanwhile); while the host is offline the probe is not polled | the same |
| Desktop restarts | every state back to Idle; nothing blocks Start | the same |

No deadlock: each waits only before it starts, never while running, and one thread decides in a fixed
order (VERIFIED by reading; the "both wanted" row by the second half of my turn-taking test). Open (not
changed; each changes behaviour the owner sees):

- **The Measuring stages hold Start with no limit and no cancel.** The probe's `Measuring` (an engine job)
  and the lamp's (a task) count as running; a hung engine leaves Start refused until the desktop restarts.
  Neither holds the camera then. ARGUED.
- **A probe or lamp check wanted when Start is pressed runs after the stack.** The probe asks
  `keep_power_on: true`, so a stack that was to power the rig down leaves it on after the probe. ARGUED.
- A helper reads or deletes only a folder judged its own (`Asked::judge`: kind, positions, RAWs a plane,
  written after the request) and never a stack (`own_run::remove`). Against an old host nothing is read or
  removed on the sequence guess alone. VERIFIED by reading; g1's tests and the integration's probe test
  pass. The g1 review's residual stands: on an old host, another client's identical helper run written in
  the same seconds can be adopted.
- Old host only: `run_refused` takes any `command_error` while the host has not reached the predicted
  sequence, also one from a later command of another flow; the caller then fails and leaves its run alone
  (the safe direction). Low.

### 3. The camera profile

- **Values:** `crates/strehl-core/profiles/ilce-7cr.toml` read with `tomllib` against `impl/p6`
  (1a0dc6162) `strehl-core/profiles/ilce-7cr.json` and `impl/c1` (c460a7740)
  `strehl-ui/profiles/ilce-7cr.json`, comparing value and type (int against float) at every key: identical;
  the one addition is `filled_sites.by_iso`. VERIFIED.
- **No file** (any model but the ILCE-7CR): engine "has no map; model unchanged" with the switch on,
  nothing with it off; desktop: the conservative default. **Malformed, unknown key, wrong type, missing key**
  in the user's file: said, not used, no panic (my test above). `data_document` returns errors, never
  panics; TOML `nan` becomes JSON null and is refused. VERIFIED by the test.
- A malformed *shipped* profile would make the desktop's rule fall to the conservative default silently
  (`profile_for`, `.ok()??`) and the engine fail with the switch on. Guarded by
  `the_data_profile_is_one_toml_document`. Low.
- The user's file is described as "the same form" as the shipped one, but only its `exposure` table is
  read; a `filled_sites` table there is ignored by the engine without a word. A file naming another model
  is passed over without a word (c1's choice). Say so in `docs/desktop-control.md`. Low.
- **Cargo.lock:** one line, `"toml"` added to `strehl-core`'s dependency list; no new package. `toml`
  0.8.23, `toml_edit` 0.22.27, `toml_datetime` 0.6.11, `serde_spanned` 0.6.9, `toml_write` 0.1.2: MIT OR
  Apache-2.0; `winnow` 0.7.15: MIT. All compatible with MIT OR Apache-2.0. `strehl-capture` (the Pi) does
  not depend on strehl-core: unchanged. VERIFIED (registry `Cargo.toml` licence fields, `cargo tree`).

### 4. The filled rows' variance by ISO

- Between and beyond the stored ISOs (`factors_at`): a step, not an interpolation. Below ISO 400 (ISO 50
  to 320 included) the base pair 0.59 / 0.79; from ISO 400 up, with no upper end, 0.537 for both (an entry
  without `read_variance_factor` takes its photon factor). An unknown or NaN ISO takes the base pair. This
  matches two conversion-gain regimes; note that the same flats read 0.574 at ISO 100 (the profile's own
  note) and the base pair was kept. VERIFIED by reading and the boundary break above.
- **Off is identical, MEASURED:** release build of fbfcb2912's engine (`strehl.exe` sha256 `5bc203bf...`),
  [integration/render.py](integration/render.py) (the integration's environment), fresh `STREHL_CACHE_DIR`
  per arm, `STREHL_FILLED_SITES` unset, on `stack-1796903300319-8919`:

  | Arm | Log | Exit | master.tiff | result.tiff |
  | --- | --- | --- | --- | --- |
  | GPU fold | "gpu fold : ON ... bit-identical to the CPU fold" | 0 | `8a3fde3a14b047e74e51125bc4e36cda9d4965636a3961db4250a59dfa6a2c78` | `54d26ab4...` |
  | CPU fold (`STREHL_GPU_FOLD=off`) | "gpu fold : off (CPU fold ...)" | 0 | the same | the same |

  The capture folder's listing (names, sizes, mtimes) was the same before and after each arm.
  `STREHL_WARPMAP` only loads an existing sidecar (`merge_cmd.rs` 2530: a missing file is an error), so a
  first solve cannot be isolated with it; the solved map went to the arm's cache (listed in
  [renders.txt](integration/renders.txt)) and nothing into the capture folder. The result differs from
  round 3's only by the build stamp (not compared pixel by pixel).

### 5. Layout

Rendered offscreen with `strehl-control.py screenshot` from my builds, `--capture-settings` and
`LOCALAPPDATA` in scratch, GPU lock held, exit 0 each: `plan+all` and `flight+all` at 1440x940, 1200x800,
1060x720, and `plan+readout` at 1060x720. VERIFIED by inspection:

- 1440: one strip row; nothing clipped ([plan-1440.png](integration/plan-1440.png),
  [flight-1440.png](integration/flight-1440.png)).
- 1200: the strip wraps; the Disk blocker takes a row of its own, cut with the sentence on hover
  ([plan-1200.png](integration/plan-1200.png)). Flight fits ([flight-1200.png](integration/flight-1200.png)).
- 1060: two ruled rows, "Receiver" and "Subject" now under "Rig" (fixed above), the blocker at the right
  ([plan-1060.png](integration/plan-1060.png)). The flight body scrolls inside the inspector; Pause, Stop and
  Glance stay pinned ([flight-1060.png](integration/flight-1060.png)). Square, ruled, no rounded pieces.
- **Keyboard:** Pause, Stop and Glance are always visible. egui 0.33.3 does not scroll a widget that takes
  keyboard focus into view (no such call in its source), so at 1060 x 720 a Release now, Retry or Done row
  below the fold can take Tab focus out of sight; nothing in the inspector calls `scroll_to_me`. The
  scroll bar is egui's floating one, shown on hover, so the cut last paragraph carries no hint. Low; the
  plan column has the same behaviour.
- **Cost per frame** (no timings: contract rule 6). The scroll area, when nothing scrolls: one stored
  state, one clip and one child `Ui`; it asks for no repaint (ARGUED from egui's behaviour). The strip is
  worked out twice a frame now (`station_strip_height`, then `station_strip`), each a clone of the capture
  snapshot, the blockers, the chips, the plan's step rows and a text measure per chip. UNVERIFIED in time;
  the `accept` lane should time the Capture step before and after. Caching the parts once a frame would
  halve it.
- Still there, not the integration's: at 1060 the top bar's breadcrumb runs into "01 LIBRARY", the depth
  rail's "37,556" over "SCALE", the flight header's "272 RAWs taken" over "6 retakes", and in
  `plan+readout` the viewer's tool row is cut at "Subject b" ([readout-1060.png](integration/readout-1060.png)).

### 6. Settings paths

MEASURED, two runs, names, sizes and mtimes only (no contents read), nothing edited under
`%LOCALAPPDATA%\Strehl`:

1. [settings_run.py](integration/settings_run.py): a host simulator (`strehl-capture-headless --demo`,
   127.0.0.1:47931, my build), a desktop instance (my debug build) launched headless with `--capture`,
   `--capture-settings` in scratch, `STREHL_CACHE_DIR` in scratch, the real `LOCALAPPDATA`. Open Capture,
   connect, both marks, Check lamp, Measure stillness (refused: no calibration), Start (refused: no
   subject), shutdown. A 150 s control wait first changed nothing (the owner's window wrote nothing then);
   the 71 s exercise changed nothing ([settings-run-demo.txt](integration/settings-run-demo.txt)). But the
   scratch folder gained nothing either, so this run alone proves little.
2. [settings_run2.py](integration/settings_run2.py) with a stand-in host whose light is on
   ([fake_host.py](integration/fake_host.py)), so the desktop writes its lens memory at once. **Control:**
   no option, `LOCALAPPDATA` redirected to scratch: `capture-lens-memory.json` appeared in
   `<scratch>\Strehl` (the check can fail). **Main:** the real `LOCALAPPDATA` and the option: the file
   appeared beside the option's `capture.json`; under `%LOCALAPPDATA%\Strehl` nothing changed in a 45 s
   control wait nor in the 31 s exercise ([settings-run-light.txt](integration/settings-run-light.txt)).

The holds agent only reads unless a hold runs, so it is covered by the integration's unit test
(`every_capture_settings_file_follows_the_capture_settings_path`), not by these runs.

### 7. Tests the integration adapted

- c6's `a_refused_test_shot_fails_at_once_with_the_reason` and `a_refused_proof_plane_fails_at_once`
  (moved onto `OwnRun::at`): both fail with the moved check removed (table above). Good.
- p6's `a_map_shifted_by_one_row_is_refused` (now on the parsed document) still asserts the row check.
- c1's `the_profile_is_data_with_a_by_hand_file_and_a_default` (now TOML text) still distinguishes by
  hand, shipped and default; its only bad-file case was a negative overhead, hence my new test.
- The integration's own `the_stillness_probe_reads_only_its_own_run` fabricates a host that accepted the
  probe's request: see finding 3.

## Findings, by weight

1. **Fixed:** lamp check and probe began in the poll that sent a guide-frames stack's Start (efc5d9bcf).
2. **Fixed:** wrapped strip rows 14 px left of the first chip (5816ffe55).
3. **For the root, not the integration's:** the stillness probe's request cannot succeed on any host.
   It sends `capture_positions` with `kind: test` and two positions (`[at, at]`, shutters `[long, short]`);
   the host refuses a test with more than one position ("A test shot is one focus position",
   `session.rs` 1000 in `dispatch` and `worker.rs` 1874; the host test
   `a_test_shot_is_one_position_marked_test_in_its_manifest` asserts the refusal, run here: exit 0). This
   is lane c3c2's request, kept by c1 and the integration; the c3c2 review recorded that the probe's
   capture path was never run against a host. With `plan.stillness_probe` on, or `measure_stillness`, the
   probe always fails with that reason; nothing is captured. Fix needs a choice: two one-position test runs
   (as the proof plane takes base and highlight), the survey kind, or a host that accepts a multi-position
   test with `shutters`. Then a test against the real `Session`, not a fabricated state.
4. Low: the probe puts the plan's shutter back with a fire-and-forget command; it is lost if another request
   is in flight. Harmless on every host since beb1009df: the host itself leaves the camera at the shutter it
   found after any run with `shutters`. The comment "The camera keeps the short group's shutter" is stale.
   `not_a_stack` does not list the probe (it relies on the manifest's test kind). Not changed.
5. Low, open: Measuring stages hold Start with no limit or cancel; a wanted probe after a stack keeps the
   rig on (question 2).
6. Low: user profile documentation (question 3); Tab focus below the fold and the hidden scroll bar
   (question 5); the strip's double work per frame, untimed.

## What I ran

All cargo runs `--locked`, `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, debug info `line-tables-only`, NASM
on `PATH`; "Compiling"/"Checking" of the edited crate seen in each log; exit codes captured before any
filter.

| Command (head) | Exit | Result |
| --- | --- | --- |
| `cargo build --release -p strehl-cli` (fbfcb2912) | 0 | the render binary |
| renders, GPU and CPU fold | 0, 0 | table in question 4 |
| `cargo test -p strehl-ui` (0090b7938, GPU lock held) | 0 | 1769 passed, 57 ignored (round 3: 1765; four new tests) |
| `cargo clippy -p strehl-ui --all-targets --no-deps -- -D warnings` (0090b7938) | 0 | clean |
| `cargo fmt -p strehl-ui -- --check` | 0 | clean |
| `cargo test -p strehl-core --lib -- profile filled_sites` (restored tree) | 0 | 34 passed |
| `cargo test -p strehl-capture --lib -- a_test_shot_is_one_position_marked_test_in_its_manifest` | 0 | 1 passed |
| the four breaks | 101 each | table above |
| screenshots (7 before, 3 after the strip fix) | 0 each | question 5 |
| settings runs 1 and 2 | 0, 0 | question 6 |

Not run: strehl-cli's suites and byte-freeze (I changed no engine code; the integration ran them at
round 3), strehl-gpu's ignored tests, any rig work. strehl-core, strehl-cli, strehl-capture: no code of
mine.

## Left behind

No process of mine is running (checked with `Get-CimInstance Win32_Process`); the five c8a-review
`strehl-capture-headless.exe` processes were left alone and my host simulators used ports 47931 and 47932.
Scratch `C:\strehl-scratch\impl\rr-integ\` deleted after this record. The worktree's `target` is left.
