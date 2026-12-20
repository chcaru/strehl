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
- **The rule.** A fused frame takes the lift path when its companion holds 256 or more such photosites
  (`AUTO_MIN_CLIPPED`); otherwise it takes the off path exactly: no maxima, no extra device planes, the old
  dispatches. The threshold is the Checks sentence's 256 samples a plane, taken in photosites (about 64 quads, the
  capture's own reaction threshold, log Q8). On the captures in hand it separates by wide margins: the 12-05
  companions hold 7 105 to 15 019 such photosites, the ladder capture 1 in one frame, every other capture 0
  (below).
- **Per frame, not per run.** The brief asked for one decision per run. A per-run decision needs every companion's
  clipping before the first fused frame folds, and the run learns that only as it decodes them (the preview decodes
  a seventeenth of them; reading them all first would be the extra read the brief rules out). Per frame gives the
  two properties the brief asks of the run:
  - a stack with no clipped companion takes the off path on every frame (the same allocations, kernels and bytes);
  - a stack whose companions all clip takes lift on every frame (the lift master).

  A stack with some clipped planes lifts only those. Lift on a frame without a clipped photosite changes no
  pixel, so a per-frame choice differs from `lift` only on frames holding 1 to 255 such photosites. The root's
  decision.
- **Pure, so both folds and both caches decide alike.** `auto_choice` is a function of the count alone. It is
  reached through the same plan (`plan_for`) for the CPU preparation and the device's, on the preview pass (which
  blends as off, as for lift) and the main pass. The count does not depend on any cache: no journal, stored fit or
  earlier render enters it (the trap of hunt log Q60). One caveat, ARGUED: with a ladder, which rung is the shortest
  fused depends on the ladder's pair measurements, which the plan journal may supply. No ladder capture in hand
  pins.
- **The report.** The highlights line says "STREHL_HIGHLIGHT_PINNED_HUE=auto: the lift path on N of M fused planes
  (... the most on a plane K)". The per-frame report records `pinned_hue_auto: {lift, companion_clipped_photosites}`.
  With the switch set, the render logs the device fusion scratch's most level-0 planes ("2 off path, 5 lift path";
  `GpuFold::fusion_planes`).
- **Unchanged:** unset and `off` (the default stays off in these commits); `lift`; the Checks sentence (it says
  "(clipped colours lifted)" when auto lifted at least one plane).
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
