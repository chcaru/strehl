# Second review of lane restore-short: the focus-peak test and the plain line (4b3b9bdf8..4d3971066)

Independent review of [restore-short.md](../restore-short.md) sections 9 and 10 at 4d3971066 (branch
`impl/restore-short`). First review: `reviews/restore-short.md` on `impl/review-short`. Reviewer's branch
`impl/review-step`. Pictures, scripts and logs in [restore-short-2/](restore-short-2/).

Re-run here: the golden beetle (`stack-1796268703331-23913`) whole and every second plane over its whole span (step 14,
0.67 of its width), each as installed and with the restoration off, highlight fusion off in all four (the
restoration question only); candidate 10's command line (`8cb96750786e...`), a fresh copy of the owner's store per
render (SHA-256 `e5fb8436...`, `c67b6a05...`), the GPU lock, 35 GB free, capture listing unchanged on every render;
the arm (13.4 GB) copied, rendered and deleted. Read: `axial-colour.rs` `peak`, `depth-guide.rs` (the switch and the
width diagnostic), `restore-short.rs` (the plain sentences), the lane's `widths.txt` and `widths.py`. No timings.

## Verdict

- **Claim 1 is right about the engine and corrects my step-thin figure; its comparison with "3.1 W" is not like
  with like.** The engine's own curve at the narrowest tile is about W / sqrt 2 wide in energy sigma, the simple
  model. On the weevil the engine's curve is 20 to 36 % narrower than the estimator's tile fits (median to narrowest
  tile), and my 6-or-7-frames figure used those fits. The planner's five-frame rule should use `W / sqrt 2` always, not the tile fits.
- **The beetle's A1 is a 6-width slab inside the subject, not a full-travel stack.** Its failure is contrast, which
  depends on how many widths the stack spans. The owner's stacks span 37 to 68 widths. The smallest sound guard the
  planner can apply at plan time is a span of at least 20 widths.
- **At the planner's steps the owner's restoration stays at today's strength** (golden beetle, measured): the fit
  moves 15 %, but the Detail budget moves the target the other way, and fine-band power is within 1 to 8 % of the
  whole's.
- **The plain line: fit to ship on.** True in every branch read; two setting branches use internal names.
- **The peak switch: off is today's code path; keep it in, off,** as the vehicle for the fit's cure, and take it out
  if that cure is not pursued.

## 1. Claim 1 against my 6-or-7 frames

Three different quantities were in play:

| Quantity | What it is | Weevil, in W (20.4 units) |
| --- | --- | --- |
| W | the finest band's coherent width: the sigma of a detail's amplitude through focus | 1 |
| Estimator `tile_fits.energy_sigma` | a Gaussian sigma fitted to a 256 px tile's energy through focus, 0.06 to 0.30 cycles/px, one RAW a plane | narrowest 1.19, 10th 1.26 |
| Engine curve (`STREHL_DEPTH_PEAK_WIDTHS`) | band 0 of the depth guide per 8 px cell, as `peak` smooths it, width over 30 % of the peak; tiles = median of 16 x 16 cells | width 2.48 W at the narrowest tile |

- The lane compares the engine's width with "3.1 W for the fitted Gaussian", that is a Gaussian whose sigma is W.
  But W is an amplitude sigma; the energy is its square, sigma `W / sqrt 2`, 2.19 W wide over 30 %. Against that,
  the engine's narrowest tile (2.46 to 2.48 W, at the fine step's smoothing) is 12 % wider, not 20 % narrower.
  DERIVED.
- Against the estimator's tile fits, on the weevil, the engine is narrower: 61.3 units against 82.9 predicted at the
  10th-percentile tile (26 %), 50.5 against 78.4 at the narrowest (36 %), 74.5 against 93.7 at the median (20 %);
  each prediction is 3.10 times the fit's sigma with the fine step's smoothing added. So my step-thin figure of 6 or 7 frames
  at 0.6 W, computed on the tile fits, was about a quarter too generous. The engine's curve is what its test reads;
  the lane's measurement is the right one. DERIVED from MEASURED widths.
- Taking the fine step's smoothing out and putting the coarse step's in (sigma squared minus one fine step squared,
  plus one coarse step squared): the narrowest tile has an energy sigma of 0.72 W (weevil) and 0.77 W (beetle). At
  0.6 W that gives 4.9 and 5.0 steps over 30 %, so 4 or 5 frames at the worst phase. The test needs 4. The lane's
  4.1 is the floor without the coarse step's own smoothing. DERIVED.
- **What the five-frame rule should use:** `W / sqrt 2` (0.71 W), always. It sits just under the engine's narrowest
  tile on both measured stacks (0.72, 0.77), so it is the right model and slightly cautious; the tile fits are not.
  It caps the step at 0.559 W. On the owner's four stacks (W 21.1, 18.2, 21.0, 20.4) it plans 11, 10, 11 and 11.
  By the journals' own costs, with highlight groups on every plane: butterfly no saving (today's plan stands),
  scarab 18 %, golden beetle 24 %, weevil 36 %. DERIVED.
- The 10th-percentile cell on the weevil (1.95 W, energy sigma 0.53 W) is narrower still and would fall under 4
  frames at 0.6 W. But the weevil keeps 92 to 95 % of its confident cells even at 1.37 W (claim 2), so those narrow
  cells are not what holds its restoration. ARGUED.

## 2. The beetle, and what separates it from the owner's stacks

- **A1 is not a full-travel stack.** 32 planes at step 9 over 279 units, 6.3 of its widths, a slab inside a beetle
  far deeper than that. "Keeps 2 frames past its focus" is the engine's travel within the slab; nothing runs past
  the subject. So thinning A1 answers "a 6-width slab at 0.6 W", not "a closest-focus subject at 0.6 W".
- **What fails there is contrast, not the run or the travel** (claim 2, MEASURED by the lane: 94 to 96 % of the
  travel-band cells still show a peak; the median contrast falls from 8 to 5). Contrast is the peak over the
  curve's lowest sample in the stack. A 6-width stack never lets a curve fall far, so the contrast starts near the
  threshold, and the coarse step's frame-counted smoothing and sampling take the rest. The weevil's 199 planes run
  far past every surface and sit at the cap of 50 at every step tried. ARGUED (cause).
- **What the planner can see at plan time:** not the contrast. The calibration's records (`depth`, `step.coherent`)
  carry no peak-over-floor figure, and the 20 to 24 sampled tile fits carry no floor. It does know the span and
  the width.
- **Evidence by span in widths** (the step review's windows, the restore-short reviews, the lane):

  | Case | Span | Step | Restoration |
  | --- | --- | --- | --- |
  | Beetle A1 slab | 6.3 W | 0.41 / 0.61 W | 19 / 4 tiles |
  | Weevil window | 7.2 W | 0.69 W | not restored (5 usable; 23 of 28 near clipping) |
  | Golden window | 8.0 W | whole, 0.33 W | not restored even whole (5 usable) |
  | Butterfly window | 10.2 W | 0.76 W | restored, own fit |
  | Scarab window | 13.2 W | 0.66 W | restored |
  | Owner's four whole stacks | 37 to 68 W | 0.66 to 0.76 W | restored, 15 to 117 usable |

- **The smallest sound rule:** offer the coarser step only when its Start to End, after widening, spans at least
  20 widths. Everything that failed was 8 widths or less, everything at 10 or more held, and 20 keeps margin. Every
  owner stack passes. ARGUED from eight cases, two of which failed for glints as much as for span. A rule that predicts
  usable tiles from the calibration would be better, but needs a new survey measurement (the engine's peak test on
  the calibration's own frames at the new step): not available now.
- **A rig night on that beetle:** not a repeat if it spans the whole subject, because then the contrast question is
  open. Not worth the owner's time unless they shoot closest-focus whole stacks. The useful version is one stack of
  about 20 widths at closest focus at 0.56 W, to test the threshold itself.

## 3. Claim 4 and the fit at the planner's steps (MEASURED, golden beetle)

| Render | Usable tiles | Green cutoff | Target | Lift of restoration, own power B2 textured / smooth |
| --- | --- | --- | --- | --- |
| Whole (step 7) | 21 of 200 (179 near clipping) | 0.876, stored fit | 0.48 px, x1.63 | 1.28 / 1.19 |
| Every 2nd (step 14, 0.67 W) | 15 of 200 (185 near clipping) | 0.740, own fit (not stored: fails the screen) | 0.50 px, x1.61 | 1.33 / 1.27 |

Restored every 2nd against restored whole (173 subject tiles, placement 0.27 px rms; `power.py`, `logs/power.log`):

| Tiles | B1 T / own power | B2 T / own power | B3 T / own power |
| --- | --- | --- | --- |
| Textured | 1.005 / 1.02 | 0.993 / 1.01 | 0.940 / 1.01 |
| Smooth | 1.017 / 1.04 | 1.008 / 1.08 | 0.938 / 1.07 |

- The fit falls 15 % (0.876 to 0.740), as the lane and the first review found, but the Detail budget picks a
  slightly wider target (0.50 against 0.48), so the restored picture carries 1 % more fine-band power on textured
  tiles and 7 to 8 % more on smooth ones. Unrestored, the two differ by 0 to 1 %. That is within today's strength,
  not the weevil-at-step-21 case (targets 0.35 to 0.37) or the beetle at step 27 with the switch on (own power 1.39
  to 2.08). MEASURED.
- At native size, one display transform, the two are not distinguishable
  ([1-golden-whole-vs-every-2nd-native.png](restore-short-2/1-golden-whole-vs-every-2nd-native.png), whole left,
  origin in the json). ARGUED (eye).
- **Coverage:** with this, the steps the planner would choose on the owner's stacks (10 to 12, at or under 0.67 W)
  are covered on three stacks: the scarab (stored fit both, target 0.50 to 0.47; step-thin review), the butterfly
  window (own fit unchanged, target 0.68 to 0.66) and the golden beetle (here). The weevil at full span every 2nd
  was counted by the first review (91 usable, stored fit both), not rendered for power. The weevil's harder
  restoration (claim 4) is at 1.03 to 1.37 W, steps the planner does not choose.

## 4. The plain line (`STREHL_RESTORE_SAY_WHY`, on by default)

Read as the owner would, each sentence after "Not restored: " and before "Fine detail is softer than in a restored
picture.":
- The depth, tile and lens-value sentences are true and plain. "Too little of the subject came into focus and went
  out of it again within the stack's planes", "of 28 areas sharp enough to measure the lens, 23 were too bright",
  and "no checked lens value is saved for this lens and aperture near this focus" say what happened. "Checked" is
  the right word: the owner's saved f/5.6 value exists but is not screened.
- "More planes, running past the subject at both ends, may let it restore" is true and the right advice; on the
  beetle, running further past is what raises contrast.
- Two setting branches use internal names: "the older gather restoration is on" and "temporal energy is on". The
  owner most likely never sets either (environment switches; not checked against the desktop's settings,
  UNVERIFIED). Not a blocker.
- The lane's evidence that `off` gives candidate 10's lines byte for byte, and that masters do not change, is
  MEASURED there; not re-run here.
- **Fit to ship on: yes.**

## 5. `STREHL_DEPTH_PEAK_FOCUS`

- **Off:** `peak_scale` returns `None` unless the variable is `on`, and `None` calls today's `peak` unchanged. The
  capture's step is read from `manifest.json` at every render, which changes nothing when off. The lane's masters
  (product, `witness`, E1, B7 on both folds) equal candidate 10's. VERIFIED by reading; MEASURED by the lane.
- An unknown value stops the render with an error; acceptable for a hidden switch.
- **Keep it in, off.** It is the only way to test the fit's cure (reference frames chosen in focus distance), and
  costs nothing off. Remove it if that cure is not taken up; on its own it restores a coarse slab harder than its
  whole (the lane's own finding).

## Labels

| Claim | Label |
| --- | --- |
| Engine's narrowest tile 2.46 to 2.48 W over 30 % | MEASURED (lane); not "20 % narrower" than the energy model (DERIVED) |
| Engine's curve 20 to 36 % narrower than the estimator's tile fits (weevil) | DERIVED from MEASURED widths |
| Five-frame rule on `W / sqrt 2`: steps 11, 10, 11, 11; savings 0, 18, 24, 36 % | DERIVED |
| A1 is a 6-width slab; contrast falls with span in widths | MEASURED (span), ARGUED (cause) |
| Span of at least 20 widths as the guard | ARGUED (eight cases) |
| Golden every 2nd: fit 0.876 to 0.740, target 0.48 to 0.50, fine-band power within 1 to 8 % | MEASURED |
| Plain line fit to ship on | ARGUED (read) |
| Peak switch off is today's path | VERIFIED (read); MEASURED (lane) |

## Final delta read: the two setting sentences (4d3971066..3fee5fa7e)

**Fit to merge: yes.** No failing case found.

- **The sentences, as the owner reads them:** "Not restored: another sharpening setting of this render is on, and
  the two do not run together." and "Not restored: a setting that judges focus across neighbouring frames is on, and
  the two do not run together." Each then ends "Fine detail is softer than in a restored picture." Plain and true:
  the first stands for the older restoration (`STREHL_RESTORE`), a sharpening by any plain reading; the second for
  temporal energy, which compares neighbouring frames.
- **The test** (`every_skipping_branch_gets_its_own_true_sentence`) now checks every branch's sentence for
  "gather", "temporal", "tile" and "cutoff", besides `STREHL_`, the em dash, the closing sentence and the full stop.
  Run here on 3fee5fa7e in a separate checkout: 4 `short_rules` tests passed ("Compiling strehl-cli"). Control: with
  "(gather)" planted in the first sentence the test failed, exit 101, naming "gather". VERIFIED.
- One word left that the owner may not know: "demosaicked", in brackets after "a full-colour picture". Not a blocker.
- **Incident, mine:** I ran that test in a hand-made worktree of this submodule. Restoring the planted file with
  `git checkout` there wrote the file into the submodule's git directory (`.git/modules/projects/strehl/crates/...`),
  because a worktree of this submodule resolves its work tree wrongly (a known trap). I removed that one stray file
  and its folders (all created by that command, one file in total), checked the main checkout unchanged
  (`git status`: only the earlier untracked `day.log`), and removed the worktree. Next time: a plain copy of the
  file, not git, inside such a worktree.
