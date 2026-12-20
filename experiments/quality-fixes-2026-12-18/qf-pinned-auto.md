# qf-pinned-auto: the engine chooses the lift itself

Lane `qf-pinned-auto` of the quality fixes of 2026-12-18, ledger row `quality-fixes-qf-pinned-auto-2026-12-19`.
Brief: the root's message of the evening of 2026-12-19. Worktree `C:\strehl-scratch\impl\wt\qf-pinned-auto`, branch
`impl/qf-pinned-auto`, base main `4f644638a`. Work from about 20:50 on 2026-12-19. Evidence labels as in `AGENTS.md`.

## Why

Candidate 21 carries `STREHL_HIGHLIGHT_PINNED_HUE=lift`, off by default. The desktop removes every inherited
`STREHL_*` variable before a render (`strehl-ui` `jobs.rs`, `configure_render_environment`), so the owner cannot
choose lift from the desktop. Lift everywhere is not free: on the device it adds three level-0 planes (five where
off needs two) and per-photosite kernels on every fused frame, pinned or not.

## What was built (commit `7a3b39cb3`, test fix `2cfda2b2a`; the default stays off)

`STREHL_HIGHLIGHT_PINNED_HUE=auto`:

- **What the decision reads.** Each decoded companion counts its photosites at the companion's own pin
  (`clipped_photosites`), only when the setting is `auto`: the active area of member 1, every colour, samples at or
  over 0.98 of the container's room above black. That is the level the blend already counts as near the
  companion's pin (`ramp_levels(full).2`), and the lift's trigger. With an exposure ladder the count is the shortest
  rung fused into the companion, read before the ladder rescales the samples. The count is made once per companion
  decode, on the decoder threads, from the decoded samples: a pure function of the companion's files. No extra file
  is read; the cost is one pass over a decoded frame (about 60 M samples) per companion decode.
- **The rule** (the threshold is 1 since the ruling of 2026-12-20, the last section; this paragraph describes the
  first build). A fused frame takes the lift path when its companion holds 256 or more such photosites
  (`AUTO_MIN_CLIPPED`); otherwise it takes the off path exactly: no maxima, no extra device planes, the old
  dispatches. The threshold is the Checks sentence's 256 samples a plane, taken in photosites (about 64 quads, the
  capture's own reaction threshold, log Q8). On the captures in hand it separates by wide margins: the 12-05
  companions hold 7 105 to 15 019 such photosites, the ladder capture of 12-06 1 or 2 in eight companions, every
  other capture 0 (below).
- **Per frame, not per run.** The brief asked for one decision per run. A per-run decision needs every companion's
  clipping before the first fused frame folds, and the run learns that only as it decodes them (the preview decodes
  a seventeenth of them; reading them all first would be the extra read the brief rules out). Per frame gives the
  two properties the brief asks of the run:
  - a stack with no clipped companion takes the off path on every frame (the same allocations, kernels and bytes);
  - a stack whose companions all clip takes lift on every frame (the lift master).

  A stack with some clipped planes lifts only those. Lift on a frame without a clipped photosite changes no
  pixel, so a per-frame choice differs from `lift` only on frames holding 1 to 255 such photosites. The root's
  decision.
- **Pure, so both folds and both caches decide alike.** `auto_choice` is a function of the count alone. Since
  `2751b26d4` the frame's whole choice is one function, `frame_choice(setting, preview, clipped)`: no fold mode,
  cache or journal is an input. `plan_for` calls it for the CPU fold, the device's fold and the CPU consumers of a
  device run (the restoration's reference frames), on the preview pass (which blends as off, as for lift) and the
  main pass. The count does not depend on any cache: no journal, stored fit or
  earlier render enters it (the trap of hunt log Q60). One caveat, ARGUED: with a ladder, which rung is the shortest
  fused depends on the ladder's pair measurements, which the plan journal may supply. No ladder capture in hand
  pins.
- **The report.** The highlights line says "STREHL_HIGHLIGHT_PINNED_HUE=auto: the lift path on N of M fused planes
  (... the most on a plane K)". The per-frame report records `pinned_hue_auto: {lift, companion_clipped_photosites}`.
  With the switch set, the render logs the device fusion scratch's most level-0 planes ("2 off path, 5 lift path";
  `GpuFold::fusion_planes`).
- **Unchanged:** unset and `off` (the default stays off in the code commits; only the last commit makes unset
  `auto`); `lift`; the Checks sentence (it says "(clipped colours lifted)" when auto lifted at least one plane).
- `scripts/check-defaults.py`: the declaration names `auto`.

## What is measured so far

- **The first render of `auto`** (build of `7a3b39cb3`, f32 count; GPU fold, the 12-05 green-gold scarab, a fresh
  cache, candidate 20's map; MEASURED, `C:\strehl-scratch\impl\qf-pinned-auto\b1.out` and
  `work\ggs-auto-cold\stack.log`): master `704a43aa6ca5333775b399f5989e60e9fdccb371ff949db455d1c2cc7840c87f`. That is
  the lift master of candidate 21 bit for bit.
  - The log says the lift path on 0 of 17 planes in the preview (which blends as off) and on 135 of 135 in the main
    pass.
  - The device fusion scratch held 2 level-0 planes in the preview and 5 in the main pass.
  - The companions hold 7 105 to 15 019 photosites at their own pin (the per-frame report), 28 to 59 times the
    threshold.
- **Unit tests** (`cargo test -p strehl-cli --lib highlight_fusion`, exit 0, 29 passed): `auto` parses; the choice
  turns on at exactly 256; a planted frame counts the active area at the pin, not 2 codes under it, not in the
  padding.
- **Checks on `7a3b39cb3`** (`scripts/checks.sh`, MEASURED, `tables/checks1/exits.txt`):
  - `strehl-gpu` tests 0, clippy 0, fmt 0.
  - `strehl-cli` lib 704 passed and 13 failed, only the base's private controls; the two new tests pass. Clippy 38
    errors, one a needless `mut` in my test, fixed in `2cfda2b2a` (re-run: 37, the base's, none in
    `highlight-fusion.rs`). Fmt: the base's hunks only.
  - `strehl-ui` 2043 passed, clippy 0, fmt 0; `strehl-edit` 139 + 14 passed.
- `804938a59` makes the count one integer comparison a photosite, with the same admitted codes. The unit test
  covers the boundary: at the pin and 2 codes under. It is built into build D but not rendered on its own.

## State at the stop of 2026-12-19 (about 22:15, the root's stop for a restart)

**Commits on `impl/qf-pinned-auto`:**
- `7a3b39cb3`: auto, the count, the per-frame choice, the report, the device plane count, the declaration.
- `2cfda2b2a`: clippy, a test `mut`.
- `804938a59`: the integer count.
- This record.
- The separate default commit, last ("STREHL_HIGHLIGHT_PINNED_HUE defaults to auto"), made by
  `scripts/make-default.py`. It changes `PinnedHue`'s default and the parse (unset or empty is `auto`, `off` the
  render of before), two test assertions, and `scripts/check-defaults.py`'s default and note.

**Build D** (the default change applied), `C:\strehl-scratch\impl\wt\qf-pinned-auto\target\release\strehl.exe`, SHA-256
`f1de89309ebc6150...`, built from the tree of `804938a59` plus the default change before it was committed (version
line dirty). It equals the head's code. Nothing has been rendered with it.

**Interrupted:**
- Batch 1 (build of `7a3b39cb3`) was stopped by me after its first render, to rebuild with the integer count. Its
  runner process was stopped and its ticket removed.
- Batch 2 (`scripts\b2.txt`, build D) was never started.
- No render ran when the stop came. Nothing of mine is running, queued or holding the lock.

**Not yet proven** (the next steps, in this order, each with `run.py` under the queue and the lock):
1. `cd C:\strehl-scratch\impl\qf-pinned-auto\scripts` and `python -I run.py b2.txt`, build D. Expected:
   - 12-05, unset (the desktop's way), cold then warm cache: `704a43aa...`, the log "lift path on 135 of 135",
     5 planes;
   - 12-05, CPU preparation: `704a43aa...`;
   - 12-05 `off`: `3e15e96f0d2c5e6d...`;
   - 12-05 `lift`: `704a43aa...`;
   - dragonfly unset: `754588422a1482eb...`, "lift path on 0", 2 planes, and the GPU profile (`STREHL_GPU_PROFILE=1`)
     listing no `hl_pin_max`; the warm 12-05 arm's profile is the control that lists it;
   - green scarab unset and `off`: `af2f8af5f5405132...`, 0 lifted, 2 planes, profiles without `hl_pin_max`;
   - weevil unset (no highlight groups): `20206763fa66fb21...`, no fusion, no planes line beyond 0;
   - the ladder capture of 12-06 unset: candidate 20's `6816d8d2b1a51015...` (1 photosite at the pin in one
     companion: under the threshold, the off path).

   Every master in `work\<tag>\out\master.tiff`, the ledger in `ledger.txt`, logs in `work\<tag>\stack.log`, the
   per-frame choice in `work\<tag>\highlight-report.jsonl` (`pinned_hue_auto`).
2. Checks on the head (`bash scripts/checks.sh <out dir>`, with the quiet flag gone): `strehl-gpu`, `strehl-cli` (lib,
   bins, tests; the byte-freeze rows render coffee-bean, which has no highlight groups, so the default cannot move
   them: ARGUED until run), `strehl-ui`, `strehl-edit`; clippy and fmt. `python -I scripts/check-defaults.py`: 14
   undeclared, as the base (MEASURED with the default change in the tree).
3. Fill this record's results (the table of the expected rows above) and the default's account: which captures
   change (only those whose companions hold 256 or more photosites at their pin: of the captures in hand the
   12-05 green-gold scarab alone; the review's corpus found no other) and which stay byte-identical (every other).
4. Report to the root: hashes, the head, the default commit's hash.

**Owed to the root's session, not this lane:**
- the four-shot CPU fold: unset equal to the GPU fold on 12-05 at the lean settings, and `off` equal to candidate
  20;
- rule 51 timings of auto against off on a stack without clipping (the clipped count's cost: one pass of integer
  comparisons over each companion's member 1 on the decoder threads; DERIVED small, not timed);
- the desktop check through its own render path. A desktop render passes no `STREHL_HIGHLIGHT_PINNED_HUE`, so it takes
  the default; batch 2's unset arms render the same way through the CLI.

**Paths in scratch that matter** (`C:\strehl-scratch\impl\qf-pinned-auto\`):
- `scripts\`: `run.py` (the queue and lock runner; `CACHE=<dir>` keeps a cache across jobs), `b1.txt`, `b2.txt`,
  `build.sh`, `checks.sh`, `make-default.py`;
- `work\ggs-auto-cold\` (its master, log and report);
- `warmcache\` (batch 1's cache, build of `7a3b39cb3`; batch 2 uses `warmcache2`);
- `checks1\`, `build-1.log`, `build-2.log`, `ledger.txt`, `b1.out`, `test-hf.log`.

## After the restart of 2026-12-19 (a second agent, from about 22:25)

The agent above was ended by the PC's restart at 22:21. A second agent took the lane over from its notes. The stop
section above is kept as it was written.

### Commits after the restart

- `b6ea4863e`: takes `a7a438bdd`'s default change out again, so that a code commit can come before it.
- `2751b26d4`: the frame's choice becomes one pure function, `frame_choice(setting, preview, clipped)`, with a test
  over every setting, both passes and the threshold. It replaces a test loop that compared `auto_choice` with itself
  and so could not fail. Behaviour unchanged (the renders below).
- `2fde1a3ae`: the same default change as `a7a438bdd` (unset or empty is `auto`, `off` the render of before;
  `PinnedHue::default`; two test assertions; `scripts/check-defaults.py`). Every render and check below ran on
  this commit's code.
- To keep the default change last, the record went in the same way: a commit takes `2fde1a3ae`'s change out
  again, then this record's commit, then the same default change once more as the branch's last commit
  ("DEFAULT CHANGE: STREHL_HIGHLIGHT_PINNED_HUE defaults to auto"). Its tree's code is `2fde1a3ae`'s, which is the
  head build below. The root takes everything before that last commit and decides on it alone; each default
  commit before it is cancelled by the next commit.

### Builds

Release builds of the CLI and desktop in the worktree's `target` (`scripts/build-both.sh`, both exit 0, each with
"Compiling strehl-cli" in its log):

| Build | Code | Copy | SHA-256 (first 16) |
| --- | --- | --- | --- |
| head | `2fde1a3ae` (auto the default), version line `2fde1a3ae79b` | `exe-head\strehl.exe` | `44cac70591fe58de` |
| pre | `2751b26d4`'s `highlight-fusion.rs` in the head's tree (unset is off), version line also `2fde1a3ae79b` | `exe-pre\strehl.exe` | `ef604336eb937409` |

The pre build's version line does not say "dirty" although the tree was dirty when it was built. The two files
differ and the log shows the recompile. Build D of the stop section was not used.

### Renders (batch 3)

GPU fold, one render at a time under the queue and the lock, `scripts/run.py` with `b3-head.txt` and `b3-pre.txt`.
Every inherited `STREHL_*` is removed first, as the desktop does. The memory switches are those of the rules sheet.
Candidate 20's maps are pinned through `STREHL_WARPMAP`, with private caches, and every capture's listing was unchanged
after its render. "Unset" means no `STREHL_HIGHLIGHT_PINNED_HUE` in the environment, which is how the desktop renders.
The summary columns come from `scripts/summarize.py`: the auto line, the device's fusion planes (the three lines a run
prints, the last after the main pass) and whether the GPU profile lists the lift's kernel `hl_pin_max`. MEASURED, `tables/ledger.txt`, `tables/b3-summary.txt`.

| Arm | Build, setting | Master (first 16) | Expected | Auto: lift on / most clipped a plane | Device planes | `hl_pin_max` |
| --- | --- | --- | --- | --- | --- | --- |
| ggs-unset-cold | head, unset, fresh cache | `704a43aa6ca53337` | candidate 21's lift master: **equal** | 135 of 135 / 15 019 | 2, 2, 5 | (not profiled) |
| ggs-unset-warm | head, unset, the same cache warm | `704a43aa6ca53337` | **equal** | 135 of 135 / 15 019 | 2, 2, 5 | listed (control) |
| ggs-unset-cpuprep | head, unset, `STREHL_GPU_PREP=off` | `704a43aa6ca53337` | **equal** | 135 of 135 / 15 019 | 0, 0, 0 (the CPU prepares) | (not profiled) |
| ggs-off | head, `off` | `3e15e96f0d2c5e6d` | candidate 20's off master: **equal** | (not auto) | (not printed for off) | not listed |
| ggs-lift | head, `lift` | `704a43aa6ca53337` | **equal** | (not auto) | 2, 2, 5 | (not profiled) |
| dfly-unset | head, unset | `754588422a1482eb` | the dragonfly's off master: **equal** | 0 of 151 / 0 | 2, 2, 2 | **not listed** |
| dfly-lift | head, `lift` | `754588422a1482eb` | **equal** (lift changes nothing here) | (not auto) | 2, 2, 5 | listed |
| gs-unset | head, unset | `af2f8af5f5405132` | the green scarab's off master: **equal** | 0 of 182 / 0 | 2, 2, 2 | **not listed** |
| gs-off | head, `off` | `af2f8af5f5405132` | **equal** | (not auto) | (not printed) | not listed |
| gw-unset | head, unset | `20206763fa66fb21` | the weevil's off master (no highlight groups): **equal** | no fused plane | 0, 0, 0 | not listed |
| ladder-unset | head, unset | `6816d8d2b1a51015` | candidate 20's ladder master: **equal** | 0 of 135 / 2 | 2, 2, 2 | (not profiled) |
| ggs-pre-unset | pre, unset | `3e15e96f0d2c5e6d` | `3e15e96f` (main's off): **equal** | (not auto: no `pinned_hue_auto` record) | (not printed) | (not profiled) |
| dfly-pre-unset | pre, unset | `754588422a1482eb` | `75458842` (main's off): **equal** | (not auto: no `pinned_hue_auto` record) | (not printed) | (not profiled) |

What the rows show:

- **Auto lifts where every rung pins.** On the 12-05 green-gold scarab, unset (the desktop's way) gives candidate 21's
  lift master bit for bit: with a cold cache and then the same cache warm, and with the CPU preparation as well as the
  device's. The log says the lift path on 135 of 135 main-pass planes and on 0 of 17 preview planes (the preview
  blends as off). The three restoration reference frames, a CPU consumer of the device run, lift too. The per-frame
  report gives 138 lift and 17 off (159 lift with the CPU preparation, which plans more partial consumers; the
  master is the same).
- **Auto takes the off path where nothing pins (proof 1).** On the dragonfly and the green scarab the bytes equal
  off. The trace says 0 planes lifted, the companions' largest count is 0, and the device's fusion scratch never
  grows past 2 level-0 planes. The GPU profile does not list `hl_pin_max`. The controls show that both probes can
  fail: on the same dragonfly, `lift` gives the same bytes but 5 planes and lists `hl_pin_max`, and the warm 12-05 arm
  lists it too. So auto saves the lift's work where it changes nothing, and the bytes alone could not show that.
- **Under the threshold.** The ladder capture of 12-06 holds 1 or 2 photosites at the pin in eight companions. Auto
  takes the off path there and gives candidate 20's master.
- **No fusion.** The weevil has no highlight groups. Nothing is counted and its master is unchanged.

### Checks on the head `2fde1a3ae`

MEASURED, exit codes written before any filter (`tables/checks2/`):

- `cargo test --locked -p strehl-gpu`: exit 0, 9 passed, 30 ignored. Run under the lock (`scripts/checks-locked.py`).
- `cargo test --locked --no-fail-fast -p strehl-cli --lib --bins --tests`: exit 101. The lib has 705 passed and 13
  failed. The 13 are the base's private controls (`m194f`, `m194g`, `native-green-probe`,
  `native-parallel-writeback`), as the review of qf-pinned lists them. Every other target passes, and `byte-freeze`
  passes 5 of 5 with `auto` the default. That is now MEASURED, where the stop section called it ARGUED.
- `strehl-ui` 2043 passed, 0 failed; `strehl-edit` 255 passed, 0 failed.
- The test binaries were built without the lock first (`scripts/tests-nolock-build.sh`, each `--no-run` exit 0).
  A wider `--no-run` over every target stopped on the base's example `blend-render`: it names
  `highlight_fusion::StillClipped`, which the example's module tree cannot see. The lane did not touch it.
- Clippy `-D warnings`: `strehl-gpu` exit 0 (cached; `lib.rs` has not changed since `checks1`, which ran it
  fresh); `strehl-cli` exit 101 with 37 errors, all in files this lane did not touch (`image_out.rs`,
  `measured-assembly.rs`, `merge_cmd.rs` at lines 2367, 3839 and 5140, `gatefloor.rs`, experiment sources), the
  base's count; `strehl-ui` exit 0 ("Checking strehl-ui").
- Fmt `--check`: `strehl-gpu` 0, `strehl-ui` 0; `strehl-cli` exit 1 with the base's 327 hunks. None is in
  `highlight-fusion.rs`, and none is in `merge_cmd.rs` near the lane's lines.
- `python -I scripts/check-defaults.py`: exit 1 with 14 undeclared and the partition FAIL, the same as the base
  `4f644638a` run from a `git archive` copy (exit 1, 14, the same list; one "seen at" line moves by the lane's 14
  lines in `merge_cmd.rs`).
- **Mutation control** (`checks2/mutation.log`): with the threshold moved to 257 and the preview arm removed, the
  three new tests fail (exit 101, 27 passed, 3 failed). The file was then restored from `HEAD`.

### What the default changes

With `2fde1a3ae`, a render changes only where a fused frame's companion holds 256 or more photosites at its own pin
in the shortest rung fused into it. Of the captures in hand only the 12-05 green-gold scarab does (all 135 planes; it
becomes candidate 21's lift master `704a43aa`). The dragonfly, the green scarab, the 12-06 ladder, the weevil and
the freeze's coffee bean stay byte-identical (above). Other captures in the owner's library were not rendered: by the
rule, any capture whose shortest rung holds a highlight of 256 or more pinned photosites will change, and only on
those planes. UNVERIFIED for the rest of the library.

### Proofs, one by one

1. No pinned site: auto equals off and takes the off path, by the trace, the plane count and the profile, on the
   dragonfly, the green scarab and the weevil. **Done.**
2. Started the desktop's way (unset, the default commit): lift on the 12-05 scarab, the off path on the others.
   **Done, through the CLI.** A render started from the desktop's own window was not run (see below).
3. A planted input turns the decision on and off at the threshold
   (`clipped_photosites_count_the_active_area_at_the_companions_pin`). `frame_choice` takes no fold input and is
   tested (`a_frames_choice_is_the_setting_the_pass_and_the_count_alone`). The mutation control fails all three.
   **Done.** Both folds deciding alike rests on that test and on the CPU preparation's equal master. The four-shot
   CPU fold was not run (rules sheet).
4. Unset before the default commit and `off`: `off` equals candidate 20 on 12-05 and on the green scarab (head
   build). Unset before the default (the pre build): `3e15e96f` on 12-05 and `75458842` on the dragonfly, main's off masters, with no auto record in the report. `lift` is unchanged: `704a43aa` on 12-05, `75458842` on the
   dragonfly. **Done.**
5. Tests, clippy and fmt: above. **Done**; the failures are the base's.

### Owed to the root's session

- The four-shot CPU fold (`STREHL_GPU_FOLD=off`) at the lean settings: unset at the head equal to `704a43aa` on
  12-05, and `off` equal to candidate 20.
- Rule 51 timings of auto against off on a stack without clipping, GPU and CPU fold. The extra work is one pass of
  integer comparisons over each companion's member 1 (and over each ladder rung) on the decoder threads (DERIVED
  small, not timed). On a stack that lifts, auto costs what `lift` costs; the profile of `ggs-unset-warm` shows
  `hl_pin_max` at 13.6 % of the main pass's device time (a profile, not a rule 51 timing).
- A render from the desktop's own window with the default commit installed. The desktop passes no
  `STREHL_HIGHLIGHT_PINNED_HUE`, so it takes the default, as the unset arms here do through the CLI.

### Not verified

- The ladder caveat above: which rung is the shortest fused can come from the plan journal. No capture in hand both
  has a ladder and pins (ARGUED).
- The per-frame choice differs from a per-run one only on a stack that mixes planes with 256 or more pinned
  photosites and planes with 1 to 255. No such capture is in hand.
- No finished picture (rule 57) was made in this lane. The 12-05 master is candidate 21's lift master, whose HDR and
  Web exports the qf-pinned lane and its review already judged.

### Paths in scratch (`C:\strehl-scratch\impl\qf-pinned-auto\`)

- `exe-head\`, `exe-pre\` (the two builds); `work\<arm>\` (master, log, report, `stack.json`); `warmcache3\` (the
  12-05 cache of the cold and warm arms);
- `checks2\` (lint, tests, mutation, prebuild logs); `ledger.txt`; `b3.out`;
- `scripts\`: `build-both.sh`, `b3-head.txt`, `b3-pre.txt`, `run-b3.sh`, `summarize.py`, `lint.sh`, `tests.sh`,
  `tests-nolock-build.sh`, `checks-locked.py`, `test-hf.sh` (copies in `qf-pinned-auto/scripts/`).

## The threshold ruling of 2026-12-20: one photosite

The review of this lane (`qf-review-pinned-auto`) ruled, and the root accepted it, early on 2026-12-20:

- **Per frame stands.** A per-run decision would gain no pixel and would cost an extra read.
- **The threshold goes from 256 to 1.** Any photosite at the companion's own pin in its shortest fused rung makes
  its frame take the lift path. A count of 0 keeps the off path exactly.

The reviewer's numbers (MEASURED by the reviewer, GPU fold; quoted from the root's message, not re-measured here):

- Partial lift is local: at a test threshold of 12 000, the planes left unlifted kept off's colour on 75 % of their
  flame pixels.
- 98.9 % of the 3406 flame regions on the 12-05 scarab are under 256 px. A small glint whose frames each stay under
  256 pinned photosites would keep its violet at the old threshold.
- At threshold 1 the 12-06 ladder lifts 8 planes (5 device planes on those) and its master is still `6816d8d2`. Its
  1 or 2 sites move across planes 103 to 116, so they are a real glint, not hot photosites.

### What changed

- `61de4d866`: `AUTO_MIN_CLIPPED` is 1, in the one pure choice (`auto_choice`, reached through `frame_choice`). The
  tests move to the new boundary: 0 photosites off, 1 lift, 1000 samples 2 codes under the pin off. The Checks
  sentence keeps its own 256 (`STILL_CLIPPED_PLANE_MIN`). That threshold decides when the desktop warns that a
  plane stayed clipped, which is a warning about the picture, not this choice; comments on both constants say so.
  The auto line now says "at least 1 photosite(s)". `scripts/check-defaults.py`'s evidence names the new threshold.
- The default commit stays last, as before: `9eace3b2d` takes `d26bc9e19`'s default out, `61de4d866` changes the
  threshold, this record follows, and the same default change comes last.

### What changes for the owner's captures

With the default commit, a frame lifts wherever its companion holds any photosite at its pin in its shortest fused
rung.

- The 12-05 green-gold scarab: unchanged from the 256 build, all 135 planes lift (7 105 to 15 019 photosites each),
  master `704a43aa`.
- The 12-06 ladder: now lifts the 8 planes with 1 or 2 such photosites. Its master stays `6816d8d2` (the
  reviewer's render), so those 8 planes now cost the lift's device work (5 planes) for no change in bytes.
- The dragonfly, the green scarab, the weevil and the freeze's coffee bean: 0 such photosites, so the off path and
  the same bytes as before (the counts are in the batch 3 table above, which used 256; 0 is under either threshold).
- Other captures in the library: any plane with a pinned photosite now lifts. UNVERIFIED beyond the captures named.

No render was run for this change (the root's instruction: the integrator's session re-proves every identity on the
package). The checks below ran on the final tree.

### Checks on the final tree (threshold 1 plus the default)

MEASURED, exit codes written before any filter (`qf-pinned-auto/tables/checks3/`, script `scripts/checks3.sh`),
run under the root's quiet flag on the root's word:

- `cargo test --locked --no-fail-fast -p strehl-cli --lib --bins --tests`: exit 101 ("Compiling strehl-cli"). The lib
  has 705 passed and 13 failed, the same 13 base private controls as before. The three lane tests pass under their
  new names and boundaries (`auto_takes_lift_from_one_clipped_photosite`,
  `a_frames_choice_is_the_setting_the_pass_and_the_count_alone`,
  `clipped_photosites_count_the_active_area_at_the_companions_pin`). `byte-freeze` passes 5 of 5.
- `strehl-ui` 2043 passed, 0 failed (exit 0); `strehl-edit` 255 passed, 0 failed (exit 0).
- Clippy `-D warnings`: `strehl-cli` exit 101 with the base's 37 errors, none in `highlight-fusion.rs`; `strehl-ui`
  exit 0 ("Checking strehl-ui").
- Fmt `--check`: `strehl-cli` exit 1 with the base's 327 hunks, none in `highlight-fusion.rs`; `strehl-ui` exit 0.
- `python -I scripts/check-defaults.py`: exit 1, 14 undeclared and the partition FAIL, as the base.
- `strehl-gpu` was not re-run. This change does not touch it and it does not depend on `strehl-cli`; its tests,
  clippy and fmt passed on the lane's device change (`checks2`).
- **Mutation control** (`checks3/mutation.txt`): with the threshold moved to 2 and the preview arm removed, the three
  tests fail (exit 101, 27 passed, 3 failed). The file was restored from a copy and its diff against `61de4d866` is
  the default change alone.
