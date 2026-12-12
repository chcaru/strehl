# Lane step-gap: does a coarser focus step leave thin structures soft in a gap?

Worktree `C:\strehl-scratch\impl\wt\step-gap`, branch `impl/step-gap`, from 696f7c774. Scripts, logs, measurements and
pictures are in [step-gap/](step-gap/). A measurement lane: no product code changed. Not independently reviewed.

## The answer

- **Worst-phase loss of thin structures against the dense reference** (11 structures, every phase or five evenly
  spaced phases, restoration off; loss = 1 - min(amplitude ratio, 1 / width ratio) of the fitted line):

  | Step (units) | Overlap W / step (W = 109) | Largest worst-phase loss | Median | Over 5 % |
  | --- | --- | --- | --- | --- |
  | 8 (the 1 s arm's, about 9) | 13.6 | 1.8 % | 0.2 % | 0 of 11 |
  | 20 (the 3.2 s arm's) | 5.5 | 3.4 % | 0.7 % | 0 of 11 |
  | 40 | 2.7 | 5.5 % | 2.4 % | 1 of 10 |
  | 60 | 1.8 | 9.0 % | 3.9 % | 3 of 10 |
  | 80 | 1.4 | 11.4 % | 6.7 % | 7 of 10 |

  The null (two disjoint dense halves, the even and the odd planes, against each other) reads 0.2 to 1.9 %, median
  0.7 %. MEASURED.
- **The 5 % line is crossed between step 20 and step 40.** Step 40 is at the line (one structure at 5.5 %, against a
  null of up to 1.9 %). Step 20 passes with margin. MEASURED.
- **What the fold does in a gap: it blends.** It does not drop the structure, and it does not take the nearer plane
  alone. MEASURED (the pattern); ARGUED (the reading):
  - Widths stay within a few percent while the peak falls. A structure off focus taken from one plane would widen.
    Here the nearer plane's sharp core is kept and defocused neighbours add a low, broad pedestal.
  - At equal distance from the nearest plane, the loss grows with the step: within 5 units of a plane it is 0.3 % at
    step 40 and 2.3 % at step 80. A pure nearest-plane pick would depend on the distance alone. The neighbours that
    are blended in lie farther away on a coarser step.
- **For the calibrated step rule:** the rule picks the coarsest step that keeps 99 % on the worst tenth of detail tiles
  (`guide::detail_kept`, step 15 here). Thin structures follow about the same curve: 5.4 % at overlap 3.5 on the rule's
  tiles, 5.5 % at overlap 2.7 here. Nothing found here asks for a finer step than the rule's. At the 5 % level the
  rule's 99 % target is conservative by a factor of about 2 in step. DERIVED from the table and the rule's constants.

## 1. Data and identities

- **Dense stack** (rig lane `rig-day2.md`, part 3): 151 planes, 59524..60124 at step 4, f/8, ISO 100, 1 s, four-shot,
  no ladder, heater held. Four consecutive survey runs in `C:\strehl-scratch\impl\rig\caps\day2\`:
  `stack-1797018102476-643`, `stack-1797018380337-643`, `stack-1797018658269-643`, `stack-1797018940501-643`. The
  calibration's sharp depth there is 109 units and its step 15.
- **CLI:** `C:\strehl-scratch\impl\wt\integration\target\release\strehl.exe`, used read only.
  - Identity: `strehl 0.1.0-alpha.6 (625fc01b419f)`, SHA-256 `9e6a268c...` (`results/logs/binaries.sha256`).
  - The integration head is 696f7c774. Between 625fc01b4 and it, only `crates/strehl-capture` and records changed
    (`git diff --name-only`), so the stacking engine is the head's. ARGUED from the diff.
- **Archive tool for single frames:** the `strehl-raw-archive` I built from a1774976f for the restore-bright review
  (SHA-256 `26c71b77...`). Used only to restore archived RAWs into scratch for decoding.

## 2. The arms

`scripts/make_arm.py` builds each arm as a folder in scratch, `C:\strehl-scratch\impl\step-gap\arms\<arm>\`:

- the selected groups' `.straw` files, **hard-linked** under new ordinal names in focus order;
- their `capture_buffered` events, verbatim except each file's name and plane;
- receipts that bind the new names to the recorded SHA-256;
- run 1's manifest with kind `plan` and the arm's start, end, step and focus positions.

Nothing was written into a capture folder. Every capture file kept its name, size and modification time
(`results/logs/caps-run1-before.txt`, `-after.txt`); hard links raise only the files' link count. Every render's arm
folder listing was unchanged (`results/renders.txt`). VERIFIED.

| Arm | Step | Phases rendered | Planes |
| --- | --- | --- | --- |
| dense | 4 | - | 151 |
| k2 | 8 | 0, 1 (the two disjoint halves: the null) | 76, 75 |
| k5 | 20 | all five | 30-31 |
| k10 | 40 | all ten | 15-16 |
| k15 | 60 | 0, 3, 6, 9, 12 (12-unit spacing) | 10-11 |
| k20 | 80 | 0, 4, 8, 12, 16 (16-unit spacing) | 7-8 |

At steps 60 and 80 the five phases leave every depth within 6 and 8 units of a phase that puts it mid-gap.

**Renders** (`scripts/render.py`, `scripts/queue.sh`):

- the pair lane's environment (the desktop's defaults for a four-shot capture);
- **restoration off** on every arm and on the reference (`STREHL_OPTICAL_RESTORE=off`), so the step is not confounded
  with a restoration that measures itself differently on each arm;
- a fresh private `STREHL_CACHE_DIR` per render, which is where the warp map is cached (`align_cmd` `cache_root`).
  Alignment is isolated per arm. `STREHL_WARPMAP` names an existing sidecar to read, and pointing it at a new path
  failed the first dense render (exit 1, recorded);
- the GPU queue and lock as agreed.

28 renders with restoration off (the dense reference and 27 arm phases), all exit 0, after that failed first attempt.
Plus `dense-rs` (restoration on, `STREHL_DEPTH_MAP=on`), rendered only for its depth map.

**Geometry** (`scripts/geomfit.py`): every arm mapped onto the dense render by an affine field of tile shifts. Shifts
are under 0.8 px, residual 0.24-0.41 px rms over 207-308 textured tiles. Magnification is within 0.13 % of the dense
render's: no width correction needed. Exposure ratios 0.998-1.002. MEASURED (`results/logs/*.geom.json`).

## 3. The structures, chosen before any arm was measured

- **Candidates.** Twelve segments picked on the dense render only, from gridded native crops (`results/candidates.json`).
  Seven are setae lying across the dark floor of the suture (isolated against the ground). Five are thin cracks over the
  body's scale texture (dark lines, measured with inverted sign). The frame has no hairs against open background: this
  framing is the pronotum and elytra.
- **Depth.** For each, its focus depth comes from the dense render's own depth map (`dense-rs`, `result.depth.tif`): the
  contrast-weighted median over the cells under the segment (`scripts/depth_at.py`). My quarter-resolution
  single-plane curves (`scripts/tfseg.py`, `results/tf-cands2.json`) agree on T02, T03 and T11. They were too noisy
  elsewhere to use.
- **Rule, set before measuring.** Keep a structure with at least three confident cells. T08 had none and was dropped.
- **The 11 kept** (`results/structures.json`) lie at 59600-60080, spread over the slab. Each is bracketed by planes in
  every phase of steps 8 to 40. At steps 60 and 80 some phases end before T06 and T12. Those are slab ends, not gaps,
  and are reported apart.

| Structure | Kind | Over | Depth z* (10-90 % of cells) |
| --- | --- | --- | --- |
| T01, T02, T03 | seta | ground | 59633, 59632, 59621 |
| T04 | seta | ground | 60041 |
| T05 | seta | ground | 59992 |
| T11 | seta | ground | 59771 |
| T12 | seta | ground | 60080 (60070-60083) |
| T06 | crack | body | 60069 |
| T07 | crack | body | 59600 |
| T09 | crack | body | 59685 |
| T10 | crack | body | 59611 |

## 4. The measurement

`scripts/seg.py`. Profiles are taken across each segment at every pixel along it (cubic sampling, ±14 px), placed in
each arm by its affine field and a local phase correlation.

- **Fits.** On every profile, the review's Gaussian plus linear background gives width (FWHM) and peak. Ratios are
  taken against the dense render profile by profile, with a 95 % bootstrap over profiles.
- **Averaged line-spread transfer.** The profiles are averaged along the segment about the dense render's centre line,
  and the DFT amplitude of the average is read at 0.05-0.30 cycles/px, as a ratio to the reference.
  - Its noise floor is the even against the odd profiles of the reference. That floor is about 3 % on most setae and
    up to 15 % on T01 and T03.
  - On the cracks the body's texture leaks into it: T10 reads 0.82-0.91 at 0.10 cycles/px in every arm, step 8 included.
  - So it is reported as secondary ("T loss" in `results/analysis.log`) and does not decide anything.

**Why not the review's noise-free cross-power transfer.** That needs an independent capture of the same scene. None
exists: the day's other stacks are at focus 56300-56680, a different set-up. Every arm shares its frames with the dense
render. That shared noise makes arm-against-dense agreement optimistic for noise, not for signal. So the null is the
two disjoint halves against each other, as the brief asks. ARGUED.

Measurements: `results/measure-all.json`; per-structure lines in `results/measure-k5k2.log`, `measure-k10.log`,
`measure-k15k20.log`; analysis `results/analysis.json`, `analysis.log`, `summary.log` (`scripts/analyse.py`,
`scripts/summary.py`).

## 5. Results

### Worst bracketed phase per structure (loss, distance d of z* to the arm's nearest plane, units)

| Step | T01 | T02 | T03 | T04 | T05 | T06 | T07 | T09 | T10 | T11 | T12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 8 | 0.0 % | 0.0 % | 0.6 % | 0.2 % | 1.8 % | 0.2 % | 0.0 % | 0.4 % | 0.1 % | 0.6 % | 0.9 % |
| 20 | 0.8 % d1 | 0.3 % d8 | 0.9 % d5 | 0.7 % d7 | **3.4 % d8** | 0.4 % d1 | 0.6 % d8 | 1.3 % d5 | 0.7 % d3 | 0.4 % d7 | 2.2 % d8 |
| 40 | 1.8 % | 1.0 % | 3.2 % | 1.2 % | 4.3 % | 2.1 % | 4.6 % | (fit lost) | 2.6 % | 1.6 % | **5.5 % d8** |
| 60 | 2.4 % | 2.8 % | 4.6 % | 1.6 % | **9.0 %** | 7.6 % | 1.9 % | - | 7.6 % | 3.2 % | 4.6 % |
| 80 | 3.2 % | 3.5 % | 7.7 % | 3.6 % | **11.4 %** | 11.4 % | 9.8 % | - | 9.0 % | 5.6 % | 5.5 % |
| null | 0.7 % | 0.4 % | 1.6 % | 0.3 % | 1.4 % | 0.9 % | 0.6 % | 0.5 % | 0.2 % | 1.6 % | 1.9 % |

MEASURED. Notes:

- T09 (a crack) keeps too few profiles in every render at step 40 and coarser, so it has no figure there.
- End phases (z* past an arm's last plane) lose more than gaps do: T12 22 % at step 80 (k20p12, 28 units past the last
  plane) and 8.8 % at step 60 (k15p3). The slab's margin matters more than its spacing. The capture's end rule already
  pads half a sharp depth.
- At step 20 the largest losses are on setae (T05, T12). T05 is the dimmest and widest-spread seta, with a null of 1.4 %.

### The fold in a gap (median loss by distance to the nearest plane, bracketed phases)

| Step | d 0-5 | d 5-10 | d 10-15 | d 15-20 | d 20-30 | d 30-45 |
| --- | --- | --- | --- | --- | --- | --- |
| 20 | 0.2 % (28) | 0.2 % (27) | - | - | - | - |
| 40 | 0.3 % (26) | 0.4 % (24) | 1.2 % (24) | 1.1 % (26) | - | - |
| 60 | 1.1 % (8) | 1.1 % (6) | 0.3 % (11) | 1.6 % (7) | 1.9 % (17) | - |
| 80 | 2.3 % (6) | -0.4 % (5) | 3.0 % (6) | 1.4 % (5) | 2.7 % (12) | 4.9 % (12) |

- **Loss grows with the step at the same distance**, and only weakly with distance inside one step. MEASURED.
- **The losing structures keep their width and lose peak.** At step 80: T05 width 1.03, peak 0.89; T03 1.01, 0.92;
  T10 0.98, 0.91. A plane taken alone at 12-39 units off focus would widen the line. So the fold keeps the nearest
  plane's core and blends in the defocused neighbours. Its pyramid blends the coarse bands across planes and averages
  frames its noise model cannot separate. That adds a broad pedestal and lowers the peak. MEASURED (ratios); ARGUED
  (mechanism, from the merge's own description in `stack --help`).
- **Not dropped.** Every structure is still fitted at every step it was fitted at step 20 (T09 aside). MEASURED.
- The depth estimate per structure is coarse (its 10-90 % spread is 13-90 units). The distance axis therefore blurs,
  which is one reason distance explains little inside a step. UNVERIFIED as the whole reason.

## 6. Pictures for the owner

The three structures with the largest worst-phase loss at step 20 (the 3.2 s arm's step). A = the dense reference on the
left, B = that structure's worst step-20 phase on the right. Native crops of 256 px, cut at B's affine shift rounded to
whole pixels. One display transform: value / 0.20, gamma 1/2.2. Letters top left. Origins in the `.json` beside each
(`scripts/sbs.py`):

- `C:\strehl-scratch\impl\wt\step-gap\experiments\frontier-impl-2026-12-10\step-gap\pictures\1-T05.png` (seta, k5p4, 3.4 %)
- `C:\strehl-scratch\impl\wt\step-gap\experiments\frontier-impl-2026-12-10\step-gap\pictures\2-T12.png` (seta, k5p2, 2.2 %)
- `C:\strehl-scratch\impl\wt\step-gap\experiments\frontier-impl-2026-12-10\step-gap\pictures\3-T09.png` (crack, k5p4, 1.3 %)

What I see at native size: the sides are indistinguishable. ARGUED.

## 7. What is not proven

- **One subject, one session, one exposure (1 s).** The arms decimate 1 s frames. A real 3.2 s arm also changes noise
  and the four-shot handling (pair lane). Only the step is isolated here.
- **Restoration off.** With restoration on, each arm measures its own system (restore-bright review), which adds about
  ±10 % of output in rings 2-3 between tile sets. Not measured here.
- **No setae against open background, and few structures over the body.** Four cracks, and one of them (T09) is lost
  past step 20.
- **Steps 60 and 80 sampled five phases each, not every phase.** The worst phase may be missed by up to 6-8 units of
  distance.
- **The arms share frames with the reference.** Agreement is optimistic for noise. The null halves are the only fully
  independent pair.
- **The step rule's 99 % target is about detail tiles,** not thin structures. The two curves agree here; on a subject
  whose thin structures have a narrower focus than its texture, they might not.

## 8. Scratch, processes, queue

- Scratch `C:\strehl-scratch\impl\step-gap\` held the arms (hard links), 29 masters (about 21 GB), decoded planes
  (4.3 GB) and logs. It was deleted at the end with one `Remove-Item -LiteralPath`. Deleting hard links leaves the
  capture files in place.
- No process of mine is left.
- No timings were taken.

## Labels

| Claim | Label |
| --- | --- |
| Worst-phase loss per step and the null | MEASURED |
| The 5 % line crossed between step 20 and 40; step 20 passes, step 40 at the line | MEASURED |
| The fold blends in a gap (peak falls, width kept; loss grows with step at equal distance) | MEASURED (pattern) / ARGUED (mechanism) |
| End phases lose more than gaps | MEASURED |
| The step rule is conservative by about 2 in step for 5 % on thin structures | DERIVED |
| The engine of the binary equals the head's | ARGUED (diff) |
| Capture folders untouched | VERIFIED (listings) |
| Pictures: same place, one transform, A dense and B worst step-20 phase | VERIFIED (JSON); ARGUED (what I see) |
