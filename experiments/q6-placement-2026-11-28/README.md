# Q6 placement check, 2026-11-28

Survey item Q6 (`docs/proposals/2026-11-improvement-opportunities.md`, section 4.2):
score placement where the merge consumes it, per frame, on every render. Allocation:
`q6-placement-2026-11-28` in `docs/agents/milestone-ledger.md`. Author-run; not
independently reviewed.

## Summary

- Built an instrument behind `STREHL_PLACEMENT_CHECK` (off by default) in
  `crates/strehl-cli/src/merge_cmd/placement-check.rs`, called once from
  `run_pyramid_prepared_with_sensor` after the finish. It gathers every frame again
  through the render's own map and resampler (`load_frame`, as the fold and the
  confidence pass do), registers it tile by tile against the merged green luma, and
  writes `<stem>.placement.json` beside the output with a one-line summary.
- The estimator works. Through the real render on a synthetic stack, a plant in the
  check's own gather reads back as (0.2966, -0.1880) for (0.3, -0.2) px and
  (2.9997, 1.0000) for (3, 1) px. The null reads 0 exactly (MEASURED, below).
- **The quantity Q6 names does not measure what Q6 wants.** Registering a frame
  against the merged result on the tiles where it is the in-focus frame barely sees
  that frame's own misplacement. With the misplacement written into the map the
  render folds with, the in-focus reading was 0.011 to 0.215 of the true shift,
  depending on depth of field. The merge took those tiles' detail from that same
  frame, so the reference moved with it (MEASURED on the fixture; the size on a real
  stack is UNVERIFIED). So this number cannot replace the corner figure in its
  present form.
- Near-focus tiles (the frame was a candidate there but another frame was sharper)
  responded 0.70 to 0.97. They read the frame's placement minus the placement of the
  frames the merge took there. Next to a frame misplaced by (3, 1) px, one
  misplaced by (0.3, -0.2) px read (-0.40, -0.38): a response of -0.33. That is a
  relative quantity: the local disagreement between a frame and what the output
  holds. It is useful for ghosting, but it is not an absolute per-frame placement
  (ARGUED from the fixture readings).
- **The real stacks were not run.** The permission system denied both attempts to
  render the 2026-11-26 dragonfly (`D:\StrehlCaptures\stack-1795713444768-14989`),
  once with a copy of the baseline binary and once with the new build. I did not
  try to get around the denial. There is therefore no dragonfly result, and no
  comparison with its 6.5 px held-out corner figure. The commands to run are below.

## Prior art (searched before building)

`python scripts/research.py search per-frame placement residual merged` and
`python experiments/ORCH-drift-check/prior_art.py placement residual merged per-frame`.

- BUILD-SHARP section 3 (`experiments/BUILD-SHARP/src/bs_residual.rs`): a span-1
  pair residual. It gathers two frames through their own placements and re-runs
  `align_pair` on them. Self-control 0.0014 px. That is relative to a neighbour,
  not to the output, and it covers every tile rather than in-focus tiles.
- M6 (`docs/research/M6-residual-halo-measured.md`): the alignment residual is
  dominated by defocus. That is why only in-focus tiles are used here.
- `merge_cmd/frame-refine.rs` (`STREHL_REFINE_FRAMES`) measures gathered frames 2
  to 4 planes apart. MEASURED harmful as a correction; it is relative too.
- Engineering ledger rule 6 and its M103 amendment: the merge consumes per-frame
  placement, and every number needs its gauge. This check states its gauge, which
  is the merged result.

## What was built

| Piece | Where |
| --- | --- |
| Switch, modes | `STREHL_PLACEMENT_CHECK=off\|on\|self` (`parse_mode`); anything else is an error |
| Plant | `STREHL_PLACEMENT_CHECK_PLANT=k:dx:dy[,...]` (`parse_plants`, `planted_map`): moves frame `k`'s content in the check's gather only. Refused while the check is off |
| Call site | `merge_cmd.rs`, after the confidence map and before the write. Borrows `&planes` immutably. Not run for a lateral-colour preview |
| Registry | two rows in `scripts/check-defaults.py` (0 undeclared; the script still fails only on `STREHL_RESTORE`) |
| Tests | `cargo test --locked -p strehl-cli --lib placement_check`: 7 tests |

Estimator. A difference-of-Gaussians band-pass (sigma 1 and 3 plane px) is applied
to both images. Tiles are 64 px. An integer ZNCC search over +-8 px is followed by
Gauss-Newton refinement of translation, gain and offset, with the frame sampled by
a Catmull-Rom cubic.

- **Accept:** converged, final ZNCC >= 0.6, structure-tensor isotropy >= 0.05,
  nominal standard error <= 0.2 px. The nominal standard error assumes independent
  residuals. The band-pass correlates neighbouring pixels, so it understates the
  true error.
- **In-focus frame of a tile:** the frame with the greatest band energy there.
- **Candidates:** frames whose band energy is at least 0.25 of the merged tile's.
- **Per frame:** tiles used, mean, rms, rms about the mean, worst tile and its
  location, and a similarity fit of the residual field (scale in ppm, rotation in
  mrad, translation in px). This is given for in-focus tiles and separately for
  near-focus tiles.
- **Gauge:** reference = the merged band planes after the finish, before
  restoration and the output transform.
- **Units:** plane px. Tile centres are given in full-plane px.
- **Sign:** content at `x` in the reference sits at `x + d` in the frame.

A first structure gate (merged tile energy at least 4 times the 10th percentile)
rejected every tile of a scene with no flat ground: 0 of 18 tiles on the fixture
(MEASURED). It was removed. Flat tiles now fail the correlation threshold instead.

## Controls (MEASURED)

Command: `cargo test --locked -p strehl-cli --lib placement_check -- --nocapture`.
Rust 1.98.0, worktree at `1b065720f` plus this change, 32 hardware threads. Full
output is in [fixture-run.txt](fixture-run.txt).

The fixture is six frames, 448 x 288 plane px with a 16 px crop. Each frame is a
smooth random texture, sharp about its own 64 px tile column and blended towards a
sigma-3 blur away from it: `exp(-(x-c)^2/width^2)`. It has a grey CFA and noise
sigma 0.4. Placements are exact identities. The render is the real
`run_pyramid_prepared` path: gather, fold, finish and write.

| Control | Result |
| --- | --- |
| Off against on, same input | output bytes identical; no report while off |
| Plant in the check's gather, against off | output bytes identical |
| Exact placements (floor, gauge = merged) | per-frame means within 0.0003 px, 3 tiles each |
| Self null (frame against itself) | 0 to 1e-9 px, every frame |
| Plant in the check's gather, (0.3, -0.2) / (3, 1) | read (0.2966, -0.1880) / (2.9997, 1.0000) |
| Same plants under the self null | (0.2967, -0.1880) / (3.0000, 1.0000) |
| Synthetic textures, unit level, with noise | (0.3, -0.2), (3, 2), (-5.25, 0.5) recovered within 0.02 px |
| Failing input: noise against independent noise | 0 tiles accepted |
| Failing input: 14 px shift, beyond the search | never read as within 1 px of 14 |
| Mutation: plant sign reversed | 2 tests fail (plant composition; through-the-render) |
| Mutation: no sub-pixel refinement | 2 tests fail (planted shifts; through-the-render) |

The 0.012 px shortfall on the 0.2 px plant appears in both the merged and self
arms. It is in the gather, not in the reference: the planted frame is resampled at
a fractional phase through Catmull-Rom. This agrees with the resampler's measured
loss of sub-pixel displacement (`warpmap.rs` `set_resampler` docs). It is not
separated further here.

### The response to a real misplacement (map edited for the render and the check)

The same two displacements were written into the map the render folds with. The
response is the reading less the unedited render's reading, projected on the
planted shift.

| Sharp-zone width (64 px between focus centres) | Frame 2, (0.3, -0.2): in focus / near focus | Frame 4, (3, 1): in focus / near focus |
| --- | --- | --- |
| 50 px | 0.011 / no near tiles | 0.026 / 0.972 (1 tile) |
| 90 px | 0.035 / 0.701 (6 tiles) | 0.105 / 0.937 (6 tiles) |
| 140 px | 0.017 / -0.331 (12 tiles) | 0.215 / 0.892 (9 tiles) |

How to read it (ARGUED from these numbers):

- The in-focus residual against the merged result is close to blind to the frame's
  own error. The merge's fine bands take that frame's coefficients at those tiles,
  so the merged result moves with it.
- The near-focus residual measures the frame against whichever frames the merge
  took there. At width 140, frame 2's near-focus tiles include frame 4's in-focus
  column, so frame 2 reads frame 4's (3, 1) px reversed.
- On a real deep stack the depth of field spans several planes and the soft
  selection blends them, so the in-focus response should be higher than at width
  50. How much higher is UNVERIFIED. The fixture is not a defocus model and its
  numbers do not transfer.

## What the instrument can and cannot claim

- It can report, per frame and per tile, the local disagreement between a frame and
  what the output holds where that frame was nearly or fully in focus. That is the
  geometric incoherence that election boundaries inherit: ghosting and doubled
  edges.
- It cannot report absolute per-frame placement error, which Q6 and U23 need. It
  does not replace the corner figure.
- A reference that excludes the frame would remove the self-inclusion:
  - The render already folds even and odd half-stacks when the optical restoration
    runs (`fusion_calibrated::route_halves`). An odd frame registered against the
    even half-stack's merge excludes itself.
  - A leave-one-out merge is the general form.
  - Either one remains relative to the frames that fill in. Combining relative
    readings into per-frame placements would be a solve, and rule 6 applies to it
    (no chaining; check the cycle rank first).

## Not done, and why

- **Real stack, the dragonfly result, and the comparison with its held-out corner
  figure.** The permission system denied the renders (twice, as "destructive or
  unwanted actions"). Nothing was written under `D:\StrehlCaptures`. To run it from
  the repository root, with the outputs, map and cache kept out of the corpus:

  ```powershell
  $env:STREHL_PIXEL_SHIFT='remosaic'; $env:STREHL_CACHE_DIR='C:\strehl-scratch\q6\cache'
  # 1. solve once into the scratch cache, check off (also the "off" arm for the byte check)
  target\release\strehl.exe stack D:\StrehlCaptures\stack-1795713444768-14989 --merge pyramid --srgb --out C:\strehl-scratch\q6\off\render.tif
  # copy C:\strehl-scratch\q6\cache\*.warpmap.txt to C:\strehl-scratch\q6\base.warpmap.txt, then:
  $env:STREHL_WARPMAP='C:\strehl-scratch\q6\base.warpmap.txt'
  $env:STREHL_PLACEMENT_CHECK='on'; target\release\strehl.exe stack ... --out C:\strehl-scratch\q6\on\render.tif
  $env:STREHL_PLACEMENT_CHECK_PLANT='40:0.3:-0.2,100:3:1'; target\release\strehl.exe stack ... --out C:\strehl-scratch\q6\plant\render.tif
  # the response: edit frames 40 and 100 in a copy of base.warpmap.txt (b -= a d, hex floats), name it in STREHL_WARPMAP, check on, no plant
  ```

  Compare `off` and `on` by decoded pixels, not file hashes (rule 50).
- **Default-render byte identity on a real stack, before and after.** Not run, for
  the same reason. What stands in its place:
  1. The code path. With the switch unset, `run_if_requested` returns after
     parsing two environment variables. When it does run, it holds `&planes`
     immutably and writes only its JSON.
  2. The through-the-render fixture test asserts output bytes are identical with
     the check off, on, and planted in its own gather.
- **Timings.** None are reported. They are not allowed while the owner uses the
  machine. Rule 51 requires them before this could be on by default or reachable
  from the desktop. The pass costs one extra decode and gather per frame, like the
  confidence pass. The `seconds` field in the report is not evidence.
- **The half-stack or leave-one-out reference** is not built. It is the next step,
  described above.

## Rule discharge

- **Score placement where the merge consumes it.** Frames go through `load_frame`
  with the render's map and resampler. The gauge is stated, and so is the response
  measured against a known real misplacement.
- **Gate exercised with a failing input:** the noise and out-of-range tests, and
  two mutations.
- **Placebo/null:** the self mode, and placements set exactly.
- **Known-real positive control:** the edited map on the fixture.
- **Non-perturbation:** proven by output bytes on the render path (fixture).
- **Capture corpora read-only:** nothing was run against them.
- **Cargo hygiene:** "Compiling strehl-cli" on every test run, and "Checking
  strehl-cli" on clippy. No `-q`.
- **Rustfmt** was run on `placement-check.rs` only. `merge_cmd.rs` has existing
  rustfmt diffs elsewhere, and none at the added lines.
