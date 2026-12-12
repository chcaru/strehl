# Review: lane restore-gear, rounds 1 and 2 (measurement only)

Reviewer's worktree `C:\strehl-scratch\impl\wt\review-gear`, branch `impl/review-gear`, at the lane's head
4ccbe2036 (code 974ab3c59). Record under review: `restore-gear.md` and `restore-gear/`. Scripts, results and
pictures of this review: [restore-gear/](restore-gear/). Nothing of the lane's code was changed.

## Verdict

**Do not build the recommendation as stated. Build a narrower piece now, and measure before any store.**

- Build now, behind default-off switches: (1) the stored cutoff is consulted when tiles are short (the order
  of `ensure!` and `choose_cutoffs`); (2) the blend transfer set to 1, with the shallow-tile measurement
  logged only; (3) the warning "green's own fit against the stored value, outside 0.90 to 1.10", with the
  one-sided physical check of section 7 beside it.
- Do not build a store of the joint fit, which the lane's ceiling used (0.469 to 0.477). It reads 9 to 16 %
  above the sweep's DERIVED cutoff at this focus (0.41 to 0.43), and one channel's contaminated spectrum
  moves it 18 %. Do not store green's own fit while its grid stops at 0.400: at focus 59 800 every stack's
  green and red fits sit on that floor.
- The ceiling looks good because its cutoff is high. The recommendation's own estimator (green's own fit,
  0.437) with its own blend transfer (1) designs 1.32 times D's gain at 0.3 cycles/px and a noise rise of
  x10.1 against D's x5.5. Rendered here (arm G), it sits between D and the plant the lane called harmful.
  The physical cutoff asks for more again (x11 to x14). So R1 cannot be accepted apart from R3's target.
- Measure first: a second subject at this gear and focus; the flat-target sweep at 56 360 and 59 800; the
  grid floor lowered (the specification's step 9, first arm); R3's target on the kept product stack.

## What was run

- Build: `cargo build --release --locked -p strehl-cli --bin strehl` in this worktree
  (`restore-gear/cargo.sh`; `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, line-tables-only), exit 0, "Compiling
  strehl-cli" seen, `strehl 0.1.0-alpha.6 (4ccbe2036f81)`, SHA-256 `d192d0f0f240382d...`
  (`results/build-release.log`). The lane's offline tool: `cargo build --release --locked -p strehl-core
  --example restore-gear-probe`, exit 0, "Compiling strehl-core" (`results/build-probe.log`).
- Renders (`restore-gear/renders.sh` through `render.py`, a copy of the lane's renderer with this review's
  scratch and lock name): the desktop's defaults, GPU fold, below-normal priority, the GPU lock taken and
  released per render, the quiet flag honoured (absent throughout), `Wow.exe` not running at any start.
  **Isolation:** every render gets a fresh `STREHL_CACHE_DIR` under
  `C:\strehl-scratch\impl\review-gear\out\<tag>\cache`; the warp map, the journal and the store of fits are
  that render's own, and the cache is deleted after. The product's shared store in the default cache was
  never read or written. `STREHL_WARPMAP` was not set: it names a pre-solved map and refuses to solve, so
  each arm solved its own map in its own fresh cache instead. Every capture's listing (names, sizes,
  modification times) was unchanged after every render (`results/renders.txt`).
- **Control, VERIFIED:** the four arms the lane also rendered give its masters byte for byte: today
  `5b975253`, restoration off `22ce54cb`, windows-first `ddec7534`, D `864e2332`, cutoff 15 % low `7fa14d21`.
- Offline (`restore-gear/tiles.py`, `blend.py`, `estimators.py`, `red.py`, `designs.py`, on the lane's
  probes, unpacked to scratch): numpy ports of `fit_cutoff`, `fit_cutoff_joint` and `blend_transfer`.
  **Control, VERIFIED:** the ports reproduce the lane's `own` rows exactly (cutoffs: largest difference 0;
  blend transfer: 2.8e-13 over 30 probes). The design numbers use the lane's tool, whose own control
  reproduces the engine (`prod-A`: cutoff 0.464, rise 4.84136651989...).
- No timings. Scratch: `C:\strehl-scratch\impl\review-gear` (deleted after, except what is cited here).

## 1. "A property of the gear": independent evidence, or one scene repeated?

**One scene repeated.** VERIFIED from the captures' manifests and `captures.json`
(`restore-gear/scan_caps.py`, `results/scan.txt`) and the probes' tile places (`results/tiles.txt`, section 1):

- Near 56 360 every stack is the same specimen in the same placement: the product stack (2026-12-10 03:48),
  B1 to B7 (15:52 to 17:34 the same day, one slab 56 220 to 56 500) and g (2026-12-11 10:41). B1, B5 and
  B6 measure seven or eight of the **same** tile places. B2, B3, B4 and B7 each measure one tile, and it
  is **the same place**, (3840, 1408), in all four. The lane's "even 1-tile fits land within 3 %" is one
  patch of one subject measured four times.
- Near 59 800: dn1 to dn4 are four chunks of **one** through-focus stack (59 524 to 60 124, step 4, 11:41
  to 12:00); held and furnace are two identical plans three minutes apart (12:41, 12:43). One hour, one
  set-up.
- There is **no pair of different subjects at the same gear and focus** in any capture folder. The only
  other f/8 subject probed is the butterfly, at focus 22 657 (green's own fit 0.600). Three f/8 stacks at
  62 500 to 62 900 (2026-12-09) exist, subject unrecorded, not probed.
- Worse for the near-59 800 family: green's own fit reads 0.400 to 0.408 and red's 0.400 on all six stacks
  (`results/estimators.txt`). The grid starts at 0.400. That family's "agreement" in the estimator the
  lane recommends storing is the grid floor, not a measurement. MEASURED.

What is shown: the fit repeats on one subject at one place (precision on that scene). What is not shown:
that it is independent of the subject. The fit's model is a power-law object times diffraction; a subject
whose spectrum is not a power law (regular scales, glints that under-fill the pupil) moves it, and nothing
here can say by how much. **Capture that would settle it:** at f/8 and focus 56 360 (within 200 units), two
or three subjects of different texture (the scarab; a matte, finely textured subject; a flat print), two
stacks each with at least 16 usable tiles and a power-effective count (below) of at least 8, plus R2's
flat-target sweep at the same focus for accuracy.

## 2. B5's fit, 18 % high on eight tiles

**It is a contaminated reference spectrum, not too few tiles.** MEASURED (`results/tiles.txt` section 2,
`results/red.txt`):

- Per channel B5 reads red 0.612, green 0.472, blue 0.544 (red over green 1.30; diffraction gives 0.89).
  The joint fit (one aperture for three channels) is pulled to 0.572 by red and blue.
- B5's reference spectra carry a flat, positive correlated floor at 0.40 to 0.48 cycles/px in all three
  channels (signal-to-noise 0.2 to 0.9 on its largest tile), where B6's same tile reads zero or below. No
  lens passes signal there at f/8. Even the model-free cube-root zero reads 0.504 on B5 (0.424 to 0.453 on
  the others).
- The same capture under windows-first, on seven of the same eight places, reads joint 0.484 and green
  0.448. So the error belongs to how today's reference frames were assembled (gate-windows records that
  most of B5's preview planes are one-shot or rebuilt; correlated aliasing is the ARGUED mechanism), not to
  the tile count.
- The lane's null cannot see this. It resamples tiles of one measurement, so it holds neither the repeat
  noise of a tile nor processing that contaminates a whole stack. The repeat null is in the data: B1, B5, B6
  on the same places read joint 0.512 / 0.572 / 0.480 (sd 9 %) and green 0.440 / 0.472 / 0.436 (sd 4.4 %),
  against the lane's 3 % at eight tiles. DERIVED.
- Tile count also overstates evidence. The fit pools power, and one tile carries 35 to 53 % of the fit
  band's power on B1, B5 and B6: their power-effective tile counts are 3.1 to 4.5, not 8 (the product's
  random 8-tile draws: median 5.2). MEASURED.

What it says: evidence should be counted as power-effective tiles **and** gated by the spectrum's own
consistency (no correlated power where optics pass none; the channels' cutoffs in wavelength order).

## 3. The blend transfer

**What it is.** What the fold's mixing of frames costs at focus: the merged half-stack's transfer over a
single in-focus frame's. The engine measures `sqrt(S_merge / S_ref)`, where `S_ref` is the cross-power of
the two frames nearest the tile's median focus (`blend_transfer`, core `optical-restore.rs:566`, clipped to
0.3 to 1.15, held non-increasing).

**The lane's account holds within stacks.** If a tile is deeper than one frame's depth of field, the two
reference frames are soft over part of it and the merge is not, so the ratio exceeds 1 for a reason that
has nothing to do with the fold. The lane showed it pooled across stacks, where depth is confounded with
the stack. Split within each stack (`results/blend.txt` section 2, per-tile ratio at 0.10 to 0.20, shallow
under 120 units / deep): B5 0.97 / 1.44, B6 0.99 / 1.42, B1 0.98 / 1.42, held 1.04 / 1.18, ladder 1.04 /
1.67, green scarab 1.02 / 1.18, butterfly 0.99 / 1.40. Twelve of the 13 tile lists with both classes
(both arms counted) read higher on deep tiles; g's one shallow tile reads 1.65. MEASURED.

**Focus units order it better than frames**, which supports a depth-of-field reading: the dense chunks
(step 4) have tiles 20 to 24 frames deep that read 1.02 to 1.04 (79 to 95 units). MEASURED
(`results/tiles.txt`, section 5).

**120 units is this lens's number.** It is the depth of field at f/8, this magnification and this
converter, in Sony's focus units. Another lens, aperture or focus position moves it. The generic quantity is
the tile's depth extent over the depth of field, both in focus units. The engine already measures the
second: the width of the cells' through-focus contrast peak in the depth guide. ARGUED.

**"Shallow tiles or 1": take 1.** A shallow-only measurement fails exactly where the cliff is: B7 has no
shallow tile, the product one of 33, g one of 13 (it reads 0.63), B5 three of eight. Tile weighting alone
does not remove the depth bias (0.08 to 0.16 above the shallow value on the near-56 360 stacks). Power
pooling fails even on shallow tiles when one bright tile dominates (green scarab 0.40, ladder 0.89). Shallow
and tile-weighted, the estimate reads 0.96 to 1.02 on every stack but the scarab's windows-first arm (1.10).
So the measurement adds nothing that 1 does not give, and needs tiles the thin stacks lack. MEASURED.

**Does today's default under-lift deep subjects? Yes, by 6 to 10 % in gain, bounded by the 1.15 clip.** On
the near-56 360 stacks that pass the tile limit the engine's blend transfer reads 1.07 to 1.10. With 1 in its
place the design's green gain at 0.3 cycles/px rises: product 1.88 to 2.00, B1 1.46 to 1.60, B6 1.69 to
1.85, g 1.89 to 2.07; none on the near-59 800 stacks or the butterfly, whose tiles are shallow. DERIVED
(`results/designs.txt`, the lane's tool). Every one of those designs is already over the noise budget at
the widest target (rise x2.3 to x4.8; x2.8 to x5.5 with 1), so the bias is real but not one to fix alone
before R3.

## 4. The ceiling's detail figures: real detail?

`restore-gear/measure.py` on B5, every arm over round 5's unrestored render (`rv-b5-C`), 256 px tiles, the
lane's classes (66 textured, 219 smooth, 114 ground), rings 0.05-0.15 / 0.15-0.25 / 0.25-0.35 / 0.35-0.50
(`results/measure.txt`, `measure.json`).

**Controls first, VERIFIED.** White noise of known sigma on the smooth tiles reads 2.880 / 4.993 / 6.970 /
8.356 against 2.893 / 4.993 / 6.947 / 8.351 predicted. A 0.8 px Gaussian reads 0.912 / 0.625 / 0.363 / 0.144
(textured) against the Gaussian's 0.881 / 0.603 / 0.321 / 0.102 at the ring centres (ring averaging, as
expected).

**The fooling control: a blind lift passes as "detail".** An unsharp mask that knows nothing of the optics,
`1 + k (1 - G(1.0 px))`, reads on the textured tiles:

| Over round 5 | Textured rings 1 / 2 / 3 / 4 | Smooth | Outline: 1 px outside, 1st pc / 2 px inside, 99th pc | Glint peak, median |
| --- | --- | --- | --- | --- |
| Blind lift, k 0.40 | 1.055 / 1.210 / 1.319 / 1.382 | 1.07 to 1.39 | not measured | not measured |
| Blind lift, k 0.60 | 1.083 / 1.315 / 1.479 / 1.574 | 1.10 to 1.58 | not measured | not measured |
| D (lane's gear pins) | 1.089 / 1.278 / 1.464 / 1.453 | 1.000 | -0.082 / +0.278 | x1.30 |
| Gb (green 0.437, D's blend) | 1.109 / 1.365 / 1.741 / 1.856 | 1.000 | -0.112 / +0.372 | x1.39 |
| G (green 0.437, blend 1: the recommendation) | 1.163 / 1.455 / 1.876 / 2.025 | 1.000 | -0.133 / +0.454 | x1.50 |
| cl (lane's 15 % low) | 1.155 / 1.558 / 2.432 / 2.259 | 1.000 | -0.179 / +0.604 | x1.65 |

- The textured-tile ratio is the filter's gain on whatever is there. A blind mask with k 0.6 matches D ring
  for ring; the measure keeps rising as the cutoff falls (D, Gb, G, cl), so it has no optimum and cannot say
  which lift is right. That needs the true transfer (the sweep). MEASURED (the numbers); ARGUED (the
  reading).
- The smooth tiles read 1.000 in every engine arm because the noise gate withholds the lift there, not
  because the lift adds no noise. A blind lift raises them; a gated one would not. So "flat tiles unchanged"
  says the gate works, not that the textured areas stay clean. The lane's pair instrument is the right one
  for noise on texture, and it already says detail over noise is unchanged (1.00 / 1.03 / 1.02): no
  information is recovered, as for any linear filter. MEASURED.
- **Overshoot and ringing grow with the lift.** Inside the outline (2 px) the 99th percentile of the change is
  +0.28 of the local level under D, +0.45 under G, +0.60 under cl. Outside (1 px) the 1st percentile is -0.08,
  -0.13, -0.18. At glints the median peak rises x1.30, x1.50, x1.65 over round 5, and the 10th percentile at
  3 px turns negative (+0.018 unrestored; -0.014 D; -0.020 G and cl): a darker halo. The ground tiles move
  1.00 to 1.04 in every arm. MEASURED.
- **Is 1.22 real detail?** It is a gain of 1.22 in band amplitude (over today's render) applied by a design
  whose cutoff sits 9 to 16 % above the DERIVED physical one. It is real contrast in the picture and no new
  information; whether it is the right amount is not measured. In native crops
  (`pictures/b5-place1-today-r5-D-G-cl.png`) D is crisper than round 5 with no visible artefact at this
  size; G shows visibly more fine grain and speckle on the scale texture, close to the lane's plant (E).
  ARGUED (inspection).

## 5. How good a stored value must be

- **The lane judged its tolerance around a biased centre.** D's cutoff (joint, 0.469 to 0.477) is 9 to 16 %
  above the cutoff the specification DERIVES at this focus from the print sweep (0.41 to 0.43,
  `restoration.md`, "A second subject"). The "15 % low" plant (0.399 to 0.405) is 1 to 7 % **below the
  physical value**, closer to it than D. What the lane measured as the harm of a wrong value is mostly the
  harm of an accurate cutoff under today's target. ARGUED from MEASURED and DERIVED.
- **Sensitivity** (B5 under windows-first, the lane's tool; `results/designs.txt` section 2): green gain at
  0.3 cycles/px is 1.75 at 0.477, 1.83 at 0.469, 2.42 at 0.437, 2.55 at 0.43, 3.04 at 0.41, 3.17 at 0.399;
  designed rise x4.9 to x14. About 3 to 5 % of gain per 1 % of cutoff near 0.44. Spectra from one, two or
  seven tiles give the same gain at 0.3 to 2 % under the same pins (8 % at 0.4). DERIVED.
- **So the precision needed is 2 to 3 %** for 10 % of gain at 0.3 cycles/px; the asymmetry matters (low
  over-lifts, high under-lifts). The repeat spread of one estimator on one scene is 4.4 % (green) to 9 %
  (joint) per eight-tile stack; pooling three or more admitted stacks reaches about 2.5 %. Accuracy is a
  separate question that only the sweep answers.
- **Bin width.** The shift between the two families is estimator-dependent: joint 0.477 against 0.438 (8 %),
  cube-root 0.435 against 0.415 (5 %; its window is anchored on a floor-bound fit near 59 800), green
  floor-limited. That is 1.4 to 2.6 % per 1 000 units if linear, on one subject. A key in raw focus units
  is this lens's encoding. Store `r = N_eff / N` against focus position as the specification does,
  interpolate between rows, and refuse to extrapolate more than about 500 units past the nearest row.
  ARGUED.
- **Admission rule** for a stack's fit to enter or refine the store: green's estimator interior to its grid
  by two steps (lower the floor first); no correlated reference power where the stored or fitted cutoff
  passes none; channels in wavelength order within their repeat noise; power-effective tiles at least 8;
  cube-root zero and fit within 5 %; within 10 % of the stored value, else recorded as disputed and not
  pooled. Pool by median of admitted stacks, not by tile counts (repeat noise is not tile noise). ARGUED.

## 6. Restored on one or two tiles (3.2 s), and on none

- **One or two tiles:** the cutoff and blend transfer are pinned, so the tile's spectra set only the object
  model (`log_a`, `alpha`), the noise per bin for `choose_sigma`, and the Wiener factor. Every such design is
  over budget, the target is forced to the widest (0.70 px), and the gain at 0.2 to 0.3 is set by target
  over system MTF. B7 (two tiles), B2 (one) and B5 (seven) under the same pins give green gain 1.72 to 1.75 at
  0.3 and 3.0 to 3.25 at 0.4; the fitted `alpha` swings from 0.38 to 1.53 with no visible effect. DERIVED
  (the lane's tool on `b7-C`, `b2-C`, `b7-A`, `b5-C`). So with the target pinned, one tile is enough; once R3
  lets the budget choose a target, one tile's noise and signal decide that choice, and that is untested.
- The single tile is always the same place on these stacks (3840, 1408), the least clipped one; its
  spectrum stands for the subject only by luck. The noise gate reads the injected noise model, not tiles.
- **None:** the knob's range is 1 to 8, so zero usable tiles always refuses; and with no tiles
  `ChannelModel::new_with_gather` has no signal bins and fails ("could not be modelled"). A store-backed
  design with no tiles would need the noise spectrum from the injected model and an object exponent from
  elsewhere: a new design, not measured by the lane. VERIFIED (code).

## 7. A check that notices a wrong stored value

- **The engine half-notices today.** The log prints the given cutoff beside the stack's own joint fit, and
  the over-budget line ("designed rise x13.94 -- even the widest target exceeds the budget, so it is used")
  fires for the plant. It says the same for today's B6 (x4.10) and the product stack (x4.84), so it cannot
  tell. VERIFIED (logs).
- **Check A, the one to build: green's own fit over the stored green cutoff, flag outside 0.90 to 1.10.**
  Failing input: B5 under windows-first with the lane's plant 0.399: 0.448 / 0.399 = **1.12, flagged**; the
  same plant on B6, B7 (two tiles) and B2 (one tile) reads 1.12, 1.12, 1.10, so it works on thin stacks.
  Passing inputs: the gear value 0.437 reads 1.02 to 1.03. On the joint fit instead, today's B5 would raise a
  false alarm (0.572 / 0.469 = 1.22). MEASURED (`results/blend.txt` section 3).
- **Check B, physical and one-sided (the harmful direction): correlated signal past the stored cutoff.**
  Diffraction passes nothing above the true cutoff, so reference signal-to-noise over 2 in bins between the
  stored cutoff and 0.47 says the stored value is too low. A plant 15 % under the green gear value (0.371):
  pooled S/N 2.1 on B5 (28 % of bins over 2), 1.7 on B6, 5.3 on B7, 3.0 on B2, 1.4 on the product: flagged;
  at 0.437, 0.05 or less. Flag when the pooled signal-to-noise exceeds 1. Blind where a stack has little
  fine signal (g: 0.11) and to the lane's milder plant (0.399: 0.33). MEASURED. It needs no fit, so it also
  guards a store filled from a biased estimator.

## 8. The recommendation, item by item

| Item | Evidence now | Needs |
| --- | --- | --- |
| The store is read only when a fit fails; the tile limit comes first | VERIFIED (code, the lane's and here) | nothing |
| Bypass the tile limit when a stored cutoff exists | Supported in mechanism: one or two tiles design the same gains as seven under the same pins (DERIVED) | a store worth reading (below); R3 before the default |
| Store green's own fit per gear and narrow focus bin | Not supported: one subject; floor-bound at 59 800; precision only | second subject; the sweep; floor lowered; admission rule (section 5) |
| The stored value comes from ordinary stacks | Precision yes on one scene (repeat sd 4.4 % green); accuracy no (joint 9 to 15 % above the DERIVED cutoff) | the sweep |
| Blend transfer: shallow tiles, tile-weighted, or 1 | 1 supported; shallow-only fails on thin stacks | nothing for 1 |
| Warn at 10 % between own and stored | Supported if on green's own fit (Check A), not the joint fit | add Check B |
| The ceiling (D) as the aim | D's look rests on a cutoff 9 to 16 % above the physical one; G and the physical cutoff give x10 to x14 | R3's target first |

## What the lane got wrong or overstated

1. "Six stacks near 59 800 agree within 2.7 %" and "nine near 56 360 within about 7 %" are repeats of one
   scene, one of them a stack cut into four; on green's own fit the 59 800 family sits on the grid floor.
2. "Even 1-tile fits land within 3 %": four measurements of the same tile place.
3. "B5's eight-tile fit (18 % high)" read as tile-count noise; it is a contaminated reference (red at 1.30
   times green, a correlated floor above any f/8 cutoff) that the same capture under windows-first lacks.
4. The tolerance ("within 2 to 3 % low") and "15 % low visibly harms" are judged around D's joint-fit value,
   itself 9 to 16 % above the DERIVED physical cutoff. The plant is closer to the physical value than D.
5. The recommendation stores green's own fit, but the ceiling was rendered with joint-fit pins; the
   recommended arm (G) was not rendered. It lifts 1.32 times D at 0.3 cycles/px.
6. "At round 3's noise": D's ring-3 noise power is 0.449 against round 3's 0.394 (+14 %); its detail over
   noise equals round 3's and round 5's (the lane says so too). See section 4.
7. "The cutoff shifts 8 % over 3 400 units": joint fit only; the cube-root estimator says 5 %.
8. "Nothing in the engine notices": the over-budget line fires, but it fires on today's stacks as well.

## Pictures

Native 400 px crops, one display transform per picture (panel A's green 99.5th percentile to white, sRGB
curve), letters only; origins in the JSON beside each. A today, B round 5 (windows-first, unrestored), C the
lane's D, D the recommendation as stated (G), E the lane's cutoff 15 % low.

- `restore-gear/pictures/b5-place1-today-r5-D-G-cl.png` (x 7456, y 2544, the lane's place 1).
- `restore-gear/pictures/b5-outline-today-r5-D-G-cl.png` (x 8213, y 4691: the window where G darkens the
  band outside the subject's outline most, `restore-gear/findplace.py`, `results/findplace.txt`). The edge
  there meets an out-of-focus part of the specimen, not the black ground; the halos are faint at this size.
- What I see (ARGUED): in the first picture panel C (arm D) is crisper than B with no new artefact; panels
  D (arm G) and E carry visibly more fine speckle on the scale texture. That is the picture the
  recommendation as stated would
  make under today's target.

## Labels

| Claim | Label |
| --- | --- |
| Lane masters reproduced byte for byte; ports reproduce the lane's fits | VERIFIED |
| Both families are one scene each; no two subjects share a gear and focus | VERIFIED (manifests, tile places) |
| Green and red fits at the grid floor near 59 800 | MEASURED |
| B5: red 1.30 x green, correlated floor at 0.40-0.48; windows-first same capture 0.484 | MEASURED |
| Repeat spread on the same places 4.4 % (green) to 9 % (joint) | DERIVED |
| Power-effective tiles 3.1 to 4.5 on B1, B5, B6 | MEASURED |
| Blend ratio deep over shallow within 12 of 13 tile lists | MEASURED |
| Depth-of-field reading of the 120 unit break | ARGUED |
| Shallow-only blend fails on thin stacks; shallow tile-weighted reads 0.96 to 1.02 but one arm | MEASURED |
| Today's default under-lifts F1 stacks 6 to 10 % in gain at 0.3 | DERIVED |
| D's cutoff 9 to 16 % above the DERIVED physical cutoff | DERIVED (specification's value) |
| Gain sensitivity to the cutoff; one tile designs as seven under pins | DERIVED |
| Check A flags the plant at 1.10 to 1.12; Check B flags a 15 % plant under the green value | MEASURED |
| Section 4 controls (noise plant, blur) | VERIFIED |
| A blind unsharp mask reads as D on the detail measure; the measure has no optimum | MEASURED / ARGUED |
| Overshoot, undershoot and glint halos grow D < G < cl; ground and smooth tiles unchanged | MEASURED |
| G visibly grainier than D in native crops | ARGUED (inspection) |
| Verdict | ARGUED |

## Second pass: round 4 (lane head 3c64f6734)

The lane's head merged into this branch (no conflict). Build `cargo build --release --locked -p strehl-cli
--bin strehl`, exit 0, "Compiling strehl-cli", `strehl 0.1.0-alpha.6` at the merge
(`results/pass2/build-release2.log`). Renders `restore-gear/renders2.sh` through the same renderer and
isolation as the first pass: a fresh `STREHL_CACHE_DIR` per render, a store only as a copy into that cache
(`STORE_IN`), the GPU lock per render, the quiet flag absent, `Wow.exe` not running at any start, every
capture listing unchanged (`results/pass2/renders.txt`). No timings.

### Verdict of the second pass

**Switches 1 and 2 on short stacks: yes as an A/B for the owner, with the stored value pinned and named;
not yet as a candidate default.** In the way: switch 2 acts on every stack, not only short ones; the value a
short stack takes depends on what the shared store holds at that moment (shown below: a factor of 3.7 in
designed noise rise on one stack); check A false-alarms whenever the stack's own fit sits on its grid
ceiling, which is exactly when today's stored path runs. Each is small to fix; the rule 51 timing after
that should find almost nothing to time (one store read, no per-frame work).

### The lane's two refinements

- **The floor held red, not green: the lane is right and my first pass was wrong.** Refitted with the
  grid from 0.30 (`restore-gear/floorcheck.py`, `results/pass2/floorcheck.txt`): green is unchanged on all
  six near-59 800 stacks (0.400 to 0.408), red moves from 0.400 to 0.376-0.388. Green's fits there were
  interior values that happen to lie within two steps of the floor. The family is still one scene.
  VERIFIED.
- **"9 to 16 %" belongs to the joint fit.** Agreed; it was stated of D's joint-fit pins. Green's own fit
  is 1 to 11 % above the DERIVED value near 56 360, and the DERIVED value is itself a derivation. Agreed.

### 1. The three switches' code

Read in full (`git diff 4ccbe2036 3c64f6734`; `restore-gear.rs`, `optical-restore.rs`, the desktop's
`pipeline.rs` and `run-record.rs`). VERIFIED (reading):

- **Switch 1** (`short_rule`, `choose_cutoffs_short`) is what was asked: 1 to 7 usable tiles take the
  nearest stored fit through the unchanged `stand_in` (same camera, `LensType3`, f-number, model, never the
  stack's own capture); no stored fit or no tile: not restored, said in words; the short stack's own fit is
  neither used nor stored. Two things it keeps from today that matter: the **16 000 unit focus window**
  (my first pass asked for 500 to 1 000), and the store's **newest-on-a-tie** choice. Spectra and blend
  still come from the tiles.
- **Switch 2** sets every channel's transfer to 1, with `STREHL_RESTORE_BLEND_PIN` first. It also turns on
  the planner's per-tile record (`probing`, `optical-restore.rs:1284`) and an extra per-tile radial sum for
  its log line: work, no pixel. Its log splits tiles at the stack's median depth in frames, so on the
  product stack the "shallower half" is 288 units deep and reads 1.308; the split should be against a
  depth of field, or the words "shallower half" dropped.
- **Switch 3** is as asked: A on green's own fit over the green cutoff used (not applied to a measured
  cutoff), B the count-weighted reference signal-to-noise from the cutoff used to 0.47, over 1 flagged. A
  small inconsistency: with the gather in the model (`STREHL_OPTICAL_RESTORE_GATHER`, off) A reads the
  gather-divided fit and B the undivided spectrum. Neither changes a pixel (below).
- **Bytes, VERIFIED:** off, today's product stack `8a3fde3a`, B5 today `5b975253`, B5 and B7 under
  windows-first `ddec7534`, `65991461`: all the lane's. On, B5 and B7 under windows-first with switches 1,
  2 and 3 and a store holding only the product stack's fit: `0be77f7a` and `58876af3`, the lane's
  `r4-b5-C12` and `r4-b7-C12`. Switch 3 alone on the green scarab under windows-first: `964ea7c6`, the
  lane's round 2 master without it.

### 2. Blend 1 alone: why the deep stacks cross the bound and the scarab falls

Both are the same correction seen from two sides. The measured transfer on the deep f/8 stacks reads 1.07
to 1.10 because deep tiles' reference frames are soft (first pass, section 3): the model thinks the system
sharper than it is and lifts less. On the green scarab it reads 0.50 because one glint tile holds half the
pooled power: the model thinks the system half as sharp and lifts about twice. Setting 1 raises the first
and lowers the second. The ring bound is today's own value, so any extra lift crosses it by construction;
crossing it says the lift grew, not that 1 is wrong. ARGUED from MEASURED.

**Is 1 right?** Where the measurement's premise holds (shallow tiles, tile-weighted) it reads 0.96 to 1.02
(first pass). On the deep f/8 stacks the truth is near 0.95 to 0.99, **below** 1, not between the measured
1.07-1.10 and 1: so 1 still under-lifts them slightly. On the scarab the truth is near 1.0 (shallow,
tile-weighted 1.009), far above 0.50. So 1 is the better value everywhere measured. DERIVED.

**Fit to offer alone? No.** On passing stacks it adds more noise than detail on B5 and B6 (detail over
noise 0.90 to 0.95, the lane's pair) because every such design is already over its budget at the widest
target: removing a bias that acted as a safety margin. That belongs with R3's target. The scarab's gain
can be had without touching the deep stacks: hold the measured transfer at no less than about 0.95 (today
it may fall to 0.3). On the deep stacks it is then today's; on the scarab it removes the over-lift. That
reduces lift only, so it is the safe direction. Not rendered. ARGUED.

### 3. Short stacks on the stored 0.464 with blend 1: what it is, and the blind mask

- **The honest description is close to the root's**, with one change: *short stacks restored on another
  stack's joint fit, about as strongly as today's restoration treats stacks that pass; no better founded in
  the cutoff (the same estimator, 8 to 13 % above the DERIVED value), better founded in the blend.* Designed
  rise x6.8 to x6.9 on B5 and B6, over budget at the widest target like today's passing stacks. MEASURED
  (logs).
- **The blind mask: the margin is the noise gate, not the optics model.** Any filter that is the same at
  every place multiplies a band's detail and its noise amplitude alike, so detail over the square root of
  noise power stays at 1. The lane's matched mask does exactly that at ring 3 (1.167 / sqrt 1.378 = 0.99).
  Switches 1+2 read 1.619 / sqrt 1.378 = 1.38 at ring 3 (1.03 / 1.19 / 1.38 / 1.90 by ring). A gain in that
  ratio can only come from something that varies from place to place: the noise gate, which withholds the
  lift where the injected noise model says signal is weak, or a halo both captures share counted as
  detail. Today's restoration has the same gate, so the 1.10 to 1.39 over the mask is the gate's credit and
  would come with any gated lift. DERIVED from the lane's MEASURED figures.
- **The pictures, native pixels.** The lane's `r4-b5-place1-today-r5-s12.png`: C is crisper than B and
  close to A, no new artefact. `r4-b7-place1-r5-s12.png`: B is plainly crisper than A. Both places are flat
  scale texture, chosen before looking at harms. The worst places, searched for by rule
  (`restore-gear/findglint.py`, `findplace.py`, `results/pass2/worst.txt`): beside glints the arm darkens
  0.21 to 0.24 % of the 3-8 px annulus below half of round 5 (today's B5: 0.23 %), at most 22 samples in any
  400 px window. Along the outline the worst windows are the lamellae against the dark ground on B5
  (x 5463, y 5936) and the head's edge on B7 (x 8210, y 4691): `pictures/p2-b5-worst-today-r5-s12.png` (A
  today, B round 5, C switches 1+2) and `pictures/p2-b7-worst-r5-s12.png` (A round 5, B switches 1+2). At
  the B5 lamellae C has a thin dark rim on each edge and none of today's red and cyan fringes; on B7 the
  sparkle is crisper with darker gaps between grains. **It is an honest candidate to show**, with those two
  places as its worst. ARGUED (inspection).

### 4. A render that depends on the store's content at that moment

**Not acceptable for a candidate default.** Shown on the stacks of this record, with the store today's own
renders of B5 and B6 leave behind (lane Part 1: B5 0.572, contaminated; B6 0.480). A stack never takes its
own fit, so under switches 1+2 (`results/pass2/check-lines.txt`):

| Short stack | Store holds | Stored value taken | Designed rise | Check A |
| --- | --- | --- | --- | --- |
| B5, windows-first | product only (the lane's arm) | 0.464 | x6.9 (lane) | 0.97 |
| B5, windows-first | B5 and B6 | B6's 0.480 | x5.39 | 0.93 |
| B6, windows-first | product only | 0.464 | x6.8 (lane) | 0.97 |
| B6, windows-first | B5 and B6 | **B5's 0.572** | **x1.85** | **0.79, flagged** |

The same capture is restored three to four times more strongly or gently according to which stacks were
rendered before it, and a fresh install restores it not at all. Today this happens only when a fit fails;
switch 1 makes it the rule for every short stack. Before a default: record the value used (cutoff, source
capture, focus) with the stack and reuse it on every later render of it; admit a fit to the store only if
check A and B pass on it at write time (B5's 0.572 would not be written); and narrow the focus window.
MEASURED (the table); ARGUED (the remedy).

### 5. The cutoff check: false alarms, and the Checks line

- **Check A false-alarms when the stack's own fit sits on its grid ceiling.** The green scarab under
  windows-first, switch 3 alone: "A: green's own fit 0.900 is 1.17 x the stored cutoff 0.768: OUTSIDE"
  (VERIFIED, render `rv2-sc-Cchk`, the master unchanged). Offline on every probe with the cutoff each render
  used (`restore-gear/checks13.py`, `results/pass2/checks13.txt`): the same flag on the ladder today and
  windows-first (0.900 / 0.768). These are f/5.6 stacks, restored on a seed because their fit failed: the
  one case where the stored path runs today, and where green's own fit means nothing. Among the lane's 13
  masters, today's ladder raises it (offline); the scarab's windows-first arm (rendered here) does too; no
  stack raises B. The lane ran
  check 3 on 5 stacks and 2 plants only, so it did not see this. Fix: A is not applicable when green's own
  fit is within two steps of its grid floor or ceiling, and says so.
- **The Checks line is not plain enough.** "this stack's own reading is 0.79 x the lens cutoff used" does
  not say of what, or which way it errs. Suggested: "the stored lens sharpness is 21 % above what this stack
  shows: restored more gently than it could be" (under 0.90), and "... 12 % below what this stack shows:
  may be over-sharpened; look at edges and glints" (over 1.10); for B: "fine detail beyond what the lens
  value allows: the value looks too low; may be over-sharpened". The engine's line ("check that the lens,
  converter, aperture and focus are as recorded") is good and should reach the desktop too. ARGUED.

### 6. The rig request

- **Right in kind, a little more than the least, and missing one control.** S1 and S2 (the flat sheet in
  focus near 56 360 and 59 800, f/8 and f/11) are what settle the physical cutoff and its focus slope; S3 (a
  second subject, two stacks) is what tests "a gear property". Both are needed.
- **One height with a longer sweep cannot serve.** The sheet is sharp at one lens position for one
  height; a longer sweep only adds defocused planes of the same lens state. A second lens state needs a
  second height. A tilted sheet would give many focus positions in one placement but ties each to a place
  in the field, so focus and field (R4's zones) could not be told apart. ARGUED.
- **S4 is mostly redundant.** If S1's sheet is the printed noise pattern and S1 runs as a plan-kind
  four-shot stack, S1's own planes are an ordinary stack of a flat print at this gear: render it through
  the probe as S4 would be. Saves about 18 minutes.
- **Add a scarab stack in the same session as S3** (one 32-plane stack, about 9 minutes, the B5 settings).
  Without it, a difference between S3 and the scarab is subject or session, and cannot be told apart.
- S5 (the razor) is optional, as the lane says; it is R3's, not R1's.

### 7. Switches 1 and 2 on short stacks only

- **As an A/B for the owner: yes**, with the stored value pinned and named in the comparison (0.464, the
  product stack's joint fit), the three pictures above, and the plain statement of section 3.
- **As a candidate default for a rule 51 timing: not yet.** In the way, in order: switch 2 scoped to the
  short path (today it changes every stack's lift, which section 2 does not support alone); the value used
  recorded with the stack and the store's admission guarded (section 4); check A exempt at the grid's
  ends and its Checks words plain (section 5). After those, rule 51's timing is a formality for this pair
  (one small file read per render; no per-frame or per-site work), but it is still owed.
- The scarab's fix (section 2, a floor on the measured transfer) is a separate, smaller candidate that
  reduces lift only.

### Labels (second pass)

| Claim | Label |
| --- | --- |
| The switches' code does what was asked; nothing else changes a pixel | VERIFIED (reading, bytes) |
| Off and on masters equal the lane's (six renders) | VERIFIED |
| Green near 59 800 not held by the floor; red was | VERIFIED (refit) |
| Blend 1 crosses today's ring because the bound is today's lift; 1 is nearer the truth everywhere measured | ARGUED from MEASURED |
| Blend 1 alone not fit to offer; a floor near 0.95 would take the scarab's gain alone | ARGUED |
| The margin over the blind mask is the noise gate's (an even filter keeps detail over noise at 1) | DERIVED |
| Switches 1+2 worst places: thin dark rims at lamellae, 0.2 % of glint annuli darkened | MEASURED / ARGUED (inspection) |
| One short stack restored at x1.85 to x6.9 by store content | MEASURED |
| Check A false alarm at the grid ceiling (scarab windows-first; ladder) | VERIFIED / DERIVED |
| One height cannot serve; S4 redundant with S1; a same-session scarab control needed | ARGUED |
| Pair 1+2: A/B yes, candidate default not yet | ARGUED |

## Third pass: round 5 (lane head 94b4c85d4)

The lane's head merged (fast-forward). Build `cargo build --release --locked -p strehl-cli --bin
strehl`, exit 0, "Compiling strehl-cli", `strehl 0.1.0-alpha.6 (94b4c85d4b9e)`
(`results/pass3/build-release3.log`). Renders `restore-gear/renders3.sh`, same renderer and isolation (a
fresh `STREHL_CACHE_DIR` per render; a store only as a copy into it, so the choices record is the
render's own and is deleted with its cache); quiet flag absent, `Wow.exe` not running, every capture
listing unchanged (`results/pass3/renders.txt`). No timings.

### Verdict of the third pass

**Yes: `STREHL_RESTORE_STORED_WHEN_SHORT` is fit for the rule 51 timing and then for the owner as a
candidate default**, described as "short stacks restored the way today's restoration treats stacks that
pass, on another stack's screened fit of the same gear". Caveats to state with it: the stored value is
the joint fit, 5 to 13 % above the DERIVED physical cutoff, as today's passing stacks' own values are;
seeds come only from rich f/8 stacks within 1 000 focus units, so a gear with no seed (any f/5.6 gear
today) is never restored when short, as today; one subject, one lens; the record lives in the engine's
cache. One fix belongs to the diagnostic switch, not the candidate: check A's exemption at the grid floor
(section 5).

### 1. The record, the store and the bytes

- **Bytes, VERIFIED:** off, product `8a3fde3a`, B5 and B6 under windows-first `ddec7534`, `bb75ee66`, B6
  today `4fda7045`, B6 off `c1c660e7`; on, product `8a3fde3a` (a passing stack is today's), B6 on store P
  `08dde7c0` (the lane's), B5 on P `0be77f7a`, on G `83164f81`.
- **The short path adds nothing to the design, VERIFIED:** B5 under windows-first with the switch off,
  the experiment tile limit at 1, the cutoff given as P's (`0.41373...,0.464,0.53384...`) and the blend
  pinned at 1 gives `0be77f7a`, the candidate's bytes. The candidate is today's restoration at a given
  cutoff and a blend of 1, nothing more.
- **The store, off, is today's:** the product stack's record written with the switch off has today's 13
  fields and no `screen` key; on, the same plus `screen` (`results/pass3/store-prod-off.json`,
  `store-prod-on.json`). VERIFIED. One difference with the switch on that the bytes do not show: a
  measured fit that fails the screen is **not stored** (B5 and B6 today), so a later stack whose own fit
  fails and reaches today's stand-in path finds fewer records than today. Today's seeds still stand
  there; it is the safe direction, and should be stated.
- **Is the cache the right home? Adequate for the candidate, not ideal.** A later render never reads the
  store again (the lane's five-row table; not repeated here). Races: the record and the store are each
  read, changed and replaced through a per-process temporary file and a rename, so two renders at once can
  lose one record (the later rename wins) but cannot leave a torn file; a lost record means the next render
  takes a value afresh and says so. A rollback to an older build ignores the record and the switch; an
  older build that rewrites the store drops `screen`, so the candidate then finds no seed until a rich
  stack is measured again (safe direction; the lane's test). Two gaps to state: a cache clear resets every
  short stack's value (reported in the log), and `strehl session` renders with its own cache
  (`session-cmd.rs:271`), so the same stack there takes a value afresh from an empty store and is not
  restored. Keeping the value with the library run is the better home; not needed before the timing.
  VERIFIED (code) / ARGUED.
- The record never updates by itself: once the sweep gives a better value, a recorded stack keeps the old
  one until its record is cleared. Retiring records (a version in the record) is needed later.

### 2. The screen's thresholds

| Rule | Earned or fitted |
| --- | --- |
| Joint fit within two steps of the grid's ends; green's own at the ceiling | Earned: a value there is the grid. |
| Signal past the fitted cutoff over 1 | Earned: diffraction passes nothing there; the plants (first pass). |
| Red over green over 1.10 | Fitted to one subject: clean 0.94 to 1.04, contaminated 1.18 and 1.30. Any value over 0.89 is already off diffraction (red's weak signal on a green specimen at 1 s); a red-rich subject may sit elsewhere. |
| Effective tiles under 8 | Fitted, by a null this review faulted (thinning one stack holds no repeat noise). g passes at 8.8, by 0.8. |
| Focus window 1 000 units | Earned on one subject's two positions (1.4 to 2.6 % per 1 000 units). |

**Who can seed, VERIFIED (the lane's offline screen on every probe, `results/round5/screen-offline.txt`):**
only stacks with roughly 13 or more usable tiles of even power: the product plan stack (20.4 effective),
g (8.8), the butterfly (19.2), the dense and held / furnace survey stacks (16 to 54). Never: any stack of 8
or fewer usable tiles (1 to 4.5 effective), the 3.2 s and slab stacks, and every f/5.6 stack (the fit runs
to its ceiling). So on a glossy subject a seed comes only from a plan over the whole subject at f/8, near
the same focus position. **A gear with no seed is never restored when short: it is written unrestored, as
today, and the log says why.** A seed serves 1 000 units either side of its focus, so each magnification
the owner uses needs its own rich stack first.

### 3. x4.9 to x8.2: what the picture shows

B5 under windows-first on store P (0.464, x6.91) and store G (0.452, x8.20): native 200 px crops of the
first pass's place 1 (scale texture) and of the lamellae (panels round 5, P, G; inspected, not kept) show
no difference I can see; textured ring 3 differs 6 % (the lane's 1.61 against 1.70). The designed rise is
dominated by the band near the cutoff, where little signal is left, so it overstates the visible change.
Today's passing stacks spread more by their own 8-tile fits: B5 x1.66 against B6 x4.10, four minutes
apart. **Acceptable for a default:** the candidate's spread is smaller than today's. Which value is right
waits for the sweep, and so does today's default. ARGUED (inspection) from MEASURED.

### 4. The rim

- **It is the restoration's ordinary rim at a stronger lift; the short path adds nothing** (the bytes in
  section 1). The lane's "three times today's" is against B5 today, whose contaminated cutoff 0.572 made
  it unusually gentle (x1.66). Against a passing stack at a similar lift, on the same lamellae
  (`restore-gear/rim.py`, the lane's measure, `results/pass3/rim.txt`), band pixels darkened by more than 5
  % and the 1st percentile:

| At y 5936, x 5463 | Darkened | 1st percentile | Designed rise |
| --- | --- | --- | --- |
| B6 today, restored on its own fit, against its unrestored render | 206 of 14 429 | -0.070 | x4.10 |
| B6, candidate on P, against round 5 | 248 of 14 373 | -0.102 | x6.81 |
| B5, candidate on P, against round 5 | 291 of 14 357 | -0.108 | x6.91 |
| B5, candidate on G, against round 5 | 299 of 14 357 | -0.125 | x8.20 |

  So 1.2 to 1.4 times the passing B6's rim in count and about 1.5 times as deep. These lamellae are also
  B6 today's own worst outline window (413 darkened pixels at x 5486, `findplace.py`). MEASURED.
- **Worse than unrestored?** Not plainly. At native pixels each lamella edge gains a thin dark line and a
  crisper edge; today's restored B6 shows the same line plus today's red and cyan fringes, which the
  windows-first planes do not have. At normal viewing size (the frame reduced about four times on a
  screen) a 1 to 3 px line 10 % darker averages into one pixel a few per cent darker: not visible. ARGUED.
- **The picture:** `pictures/p3-lamellae-b5r5-b5cand-b6off-b6today.png` (native 400 px at x 5463, y 5936;
  A B5 round 5 unrestored, B B5 candidate on P, C B6 unrestored as today, D B6 restored as today; one
  display transform, letters only).

### 5. The check after the exemption

- **The plant still trips:** B5 under windows-first with the switch, the check and a given 0.399: "A:
  green's own fit 0.448 is 1.12 x the given cutoff 0.399: OUTSIDE", `check=own-fit-1.12-of-cutoff-used`.
  VERIFIED (`results/pass3/lines.txt`).
- **The exemption is too wide at the floor.** `at_grid_end` exempts A within two steps of 0.400 as well as
  0.900. Green's own fit near 59 800 reads 0.400 to 0.408 and is interior (this review's concession in the
  second pass; the screen itself was corrected for it in f1288bc53). So A never applies on that whole
  family. A stored value 15 % under the joint fit there (0.371) then goes unnoticed: A exempt, B 0.72 on the
  held stack (first pass, `results/blend.txt`). Fix: exempt A at the ceiling only, as the screen does. It
  touches the diagnostic switch, not the candidate's pixels. DERIVED.
- **The Checks line is plain now:** "Lens value: the saved value is 11 % below what this stack shows, so
  it may be over-sharpened. Look at edges and glints, and check that the lens, converter, aperture and
  focus are as recorded." It says what, which way and what to do. VERIFIED (desktop test, reading).

### 6. Verdict

Fit for the rule 51 timing, then the owner, with the caveats at the top of this pass. Nothing must change
first. The check A floor exemption should be narrowed in the same round, since it belongs to the
diagnostic.

### Labels (third pass)

| Claim | Label |
| --- | --- |
| Off and on bytes equal the lane's; the short path equals the passing path at a given cutoff and blend 1 | VERIFIED |
| Store written as today with the switch off; with it on, failing fits are not stored | VERIFIED |
| Races lose a record at worst; rollback and `session` take a value afresh | VERIFIED (code) / ARGUED |
| Two screen rules fitted to one subject; who can seed; no seed means not restored when short | ARGUED / VERIFIED (offline screen) |
| P and G not visibly different; spread smaller than today's own | ARGUED (inspection) / MEASURED |
| The rim is 1.2 to 1.4 times a passing stack's at x4.1; not visible at normal size | MEASURED / ARGUED |
| The plant still trips check A; the floor exemption silences A near 59 800 | VERIFIED / DERIVED |
| The candidate fit for timing and the owner | ARGUED |

## Fourth pass: the flip (lane head 785649051, from 2b3f35c14)

The lane's head merged. Build `cargo build --release --locked -p strehl-cli --bin strehl`, exit 0,
"Compiling strehl-cli" (`results/pass4/build-release4.log`). Two renders (`restore-gear/renders4.sh`, same
renderer and isolation, started at 00:30, outside the rig's 02:30 to 04:30 window; quiet flag absent,
`Wow.exe` not running, capture listing unchanged). The owner's store was read as a file only.

**Verdict: mergeable and installable, yes.** One sentence of `docs/ARCHITECTURE.md` should be softened
(section 3); it changes no pixel.

### 1. The flip is a default and nothing else

- The code diff (`git diff 2b3f35c14 785649051 -- crates scripts/check-defaults.py`): the parser takes a
  default (`switch`); `STREHL_RESTORE_STORED_WHEN_SHORT` reads on when unset or empty, `off` when set
  so; `STREHL_RESTORE_CUTOFF_CHECK` keeps off when unset or empty, as before; the blend log line's words;
  comments. `check-defaults.py` changes that one row. The desktop sets no such variable (it is named only
  in `strehl-cli`), so it takes the engine's default. No other default moved. VERIFIED (reading).
- **Bytes, VERIFIED:** B7 with the product's screened fit in its fresh cache: unset gives `a13e6baf` (the
  lane's, round 5's restored), `off` gives `03505c09`, the old build's unrestored master. The log names
  the fit and its screen and says the blend is 1 "for a short stack on a stored cutoff".

### 2. The owner's five fits

- **Refusing them is the right reading.** A record holds the joint green fit, its residual, the tile
  count, the focus and the capture. The screen needs the tiles' powers (effective tiles), the per-channel
  own fits (red over green) and the spectrum past the cutoff; none is recorded. Only the grid-end rule
  could be checked at read, which would admit B5's contaminated 0.572. A stored fit earns its screen by
  being measured again, which one render of its stack does. VERIFIED (code, the record's fields).
- **Nothing is written by running the new build.** Reading the store, finding no screened fit and refusing
  writes nothing (the short path fails before `pin_choice`; `load` only reads). The store is written, as
  before, only when a stack measures its own fit; with the new default a fit that fails the screen is not
  written, and one that passes carries `screen`. The choices file is written only when a short stack takes
  a screened fit. VERIFIED (code).
- The file as read (2 439 bytes, last written 2026-12-11 14:08): the lane's five records, none with
  `screen`. Two are f/5.6 fits at 0.852 (155 tiles, focus 58 375) and 0.876 (63 tiles), measured, below
  the joint ceiling. See section 3.

### 3. The ARCHITECTURE paragraph

Plain and true, and its caveats match these passes (one subject, one lens, fitted limits, the joint fit 5
to 13 % above the DERIVED cutoff, the cache and `session` gaps, failing fits no longer stored). One
sentence is stronger than the evidence: "no f/5.6 stack can [pass], because its fit runs to the grid's
ceiling". The two f/5.6 stacks measured in this lane did run to the ceiling, but the owner's own store
holds f/5.6 joint fits at 0.852 and 0.876, inside the grid; whether those stacks pass the screen is not
measured. If one does, it seeds its f/5.6 span with a cutoff well above the physical one (the
specification DERIVES about 0.54 at f/5.6): a gentle restoration, the safe direction. Suggested words: "no
f/5.6 stack measured so far has passed, because its fit ran to the grid's ceiling; a fit near the ceiling
that passes would restore gently". ARGUED from the file.

### 4. The rule 51 section

"The restoration's own work and nothing more" holds as measured in the sense the lane states: on the GPU
fold the added +1.6 s (mean; +2.0 s by medians) is no more than the restoration's own 1.93 s, and the
product stack's restoration takes the same 1.93 s; nothing per frame changes in the fold traces. Its
precision is the B7 A arm's own scatter (9.2 to 11.1 s), so "nothing more" means nothing larger than about
a second. On the CPU fold the 0.5 to 0.6 s over the product's `restore()` is explained by the kernel radii
(32 / 32 / 32 against 31 / 27 / 8) and is ARGUED, not measured, as the lane says. Not triggered, the
differences sit inside both arms' ranges. Sound for rule 51. MEASURED (the root's logs) / ARGUED (CPU).

### 5. Seeding the owner's store

**No reason not to, with four conditions.**

- Render through the desktop, or with the desktop's render settings (the environment of
  `restore-gear/scripts/render.py`). The restoration runs by default only for a four-shot stack with
  colour carry and `--demosaic`; a bare `strehl stack` may not restore at all and then stores nothing, or
  stores a fit from another path than the one screened here.
- One at a time, not in parallel (two renders at once can lose one record), and outside 02:30 to 04:30.
- After each, read the log line ("stored ...; screened: N effective tiles, red ... x green, ...") and the
  store file: the new record must carry `screen` with `pass: true`. The installed build's verdict is
  UNVERIFIED until then.
- Tell the owner what it does: short f/8 stacks within 1 000 units of 56 270 and 59 814 are then restored
  on those values; a short stack's first value is kept for its later renders.

**The held stack is fit to seed 59 800.** The old grid floor held red's own fit (0.400 against about
0.38 with the floor lowered), which raises red over green (0.99 read, about 0.94 true): toward refusal,
never toward a false pass. The joint fit does not use the per-channel grid (its red can reach 0.357), so
0.436 is the same kind of value as the product's: a joint fit 5 to 11 % above the DERIVED cutoff there
(0.392 to 0.415). Offline it passes with margin: 54.4 effective tiles, red 0.99 x green, signal past the
cutoff 0.00 (the lane's `results/round5/screen-offline.txt`). The same caveat as at 56 360 applies: one scene, so "a property of the gear" is
still the rig's question. ARGUED from MEASURED.

### Labels (fourth pass)

| Claim | Label |
| --- | --- |
| The flip changes one default; `off` equals the old build (B7 `03505c09`), on equals round 5 (`a13e6baf`) | VERIFIED |
| Old records cannot be screened at read; running the build writes nothing until a fit is measured | VERIFIED (code) |
| ARCHITECTURE's f/5.6 sentence is stronger than the evidence | ARGUED (the owner's store file) |
| Rule 51: added time within the restoration's own, to about a second on the GPU fold | MEASURED / ARGUED (CPU) |
| Seeding fit to do, under the four conditions; the held stack's seed sound | ARGUED |

## Fifth pass: the beetle (rig night 3; lane head 93719e4ee, its R9)

The lane's head merged. Captures `C:\strehl-scratch\impl\rig\caps\night3\` read only: n1
`stack-1797077710177-12054` (1 s), n2 `stack-1797078314399-12054` (3.2 s), n3 `stack-1797078967033-12054`
(1 s), n4 `stack-1797079348439-12054` (3.2 s). Records: each folder's `events.jsonl`, the rig lane's
`rig-night3.md` (branch `impl/rig-day2`) and its thermostat log `C:\strehl-scratch\impl\rig-night3\s\
thermostat.jsonl`, read only.

**What was run.** Every RAW of the four stacks (520 frames, retakes included), restored one at a time by
the project's own `strehl-raw-archive restore` (built here, `cargo build --release --locked -p
strehl-raw-codec --bin strehl-raw-archive`, exit 0) into a private temporary folder outside the captures,
read with rawpy (`raw_image_visible` copied inside the context), measured and deleted
(`restore-gear/frames.py`, below-normal priority, CPU only). Per frame: the full-resolution green (red and
blue sites filled from their four green neighbours) in 512 px tiles, ring power 0.05-0.15 / 0.15-0.25 /
0.25-0.35 cycles/px over the tile's mean squared; one green site parity at half resolution for low bands,
direction and drift (`results/beetle/frames2.jsonl.gz`). Then the four stacks rendered under the default
(`restore-gear/renders5.sh`; fresh private cache each, GPU lock, quiet flag absent, `Wow.exe` not running,
started 07:5x, outside the rig's window): masters equal the lane's n1-A to n4-A (`f1d03264`, `e064fab2`,
`3160f0d9`, `aadeafed`). VERIFIED. No timings.

### Verdict of this pass

**n2 is not the odd stack: n1 is.** n2's frames are as sharp as n4's, and its master equals n4's. n1 is the
only still stack of the four. In n2, n3 and n4, 15 to 23 % of the frames are blurred during their own
exposure, one member at a time, along the image's y axis only. n1 has none. The pattern fits a disturbance
that the hold's 120 s settle did not outlast: each of n2, n3 and n4 began within about three minutes of a
furnace run that the previous stack's release let start; before n1 the last read showing the furnace
running was 04:03:55, and the reads at 04:14:40 and 04:14:56 were idle.
That cause is ARGUED; the blur is MEASURED. Nothing in the product saw the blur. Consequences: the beetle's
"detail does not repeat" is n1 against three disturbed stacks; the 3.2 s question rests on n3 against n4
alone; the fits' repeatability partly measures motion.

### 1. Why n2 looks soft

- **Single frames, at each tile's best plane** (78 tiles in focus inside all four stacks;
  `restore-gear/beetle_fine.py`, `results/beetle/beetle-fine.txt`): n2 over n4, rings 1 / 2 / 3: 0.99 /
  0.99 / 0.99. n2 over n1: 0.94 / 0.77 / 0.60; n4 over n1: 0.95 / 0.79 / 0.61; n1 over n3 (both 1 s):
  1.03 / 1.10 / 1.08. MEASURED. The 3.2 s frames carry less noise power, which lowers their ratio against 1
  s in ring 3, so n2 and n4 against n1 overstate the loss; n2 against n4 has no such bias.
- **The masters agree** (`restore-gear/master_rings.py`, textured subject tiles): n2 over n4 1.00 / 1.02 /
  1.04; n1 over n3 1.04 / 1.17 / 1.19 (same exposure). At the lane's picture origin (x 5560, y 2744) n2
  over n4 reads 0.97 / 0.94 / 1.02: n2 is a little softer there, not overall (`place_rings.py`). MEASURED.
- **Blur inside a frame.** For each group, each member's ring 2 on the tiles in focus at that plane, over
  the group's sharpest member (`member_blur.py`, `results/beetle/member-blur.txt`):

| Stack | Frames | Under 0.90 | Under 0.80 | By third of the stack's time (share under 0.90) |
| --- | --- | --- | --- | --- |
| n1, 1 s | 108 | 0.00 | 0.00 | 0.00 / 0.00 / 0.00 |
| n2, 3.2 s | 120 | 0.15 | 0.03 | 0.20 / 0.22 / 0.05 |
| n3, 1 s | 116 | 0.23 | 0.11 | 0.25 / 0.23 / 0.22 |
| n4, 3.2 s | 108 | 0.23 | 0.05 | 0.17 / 0.31 / 0.22 |

  Any member can be the soft one (n4 plane 16: member 1). The focus sweep through each stack is a smooth
  curve in n1 and jagged in the other three (`beetle-fine.txt`). MEASURED.
- **One axis.** On the worst groups the soft member keeps its x-axis detail (0.98 to 1.03 of the sharp
  member) and loses y-axis detail (0.58 to 0.82) and diagonal detail (`member_dir.py`,
  `results/beetle/member-dir.txt`; n2 planes 8, 14, 21; n3 planes 6, 25; n4 planes 16, 24); n1's members
  move by at most 0.07. So the image moved along y during those exposures. At 1 s (n3) the loss is as
  deep as at 3.2 s, so the motion is fast compared with a second: a vibration or a bounce, not a slow
  drift. MEASURED (direction) / ARGUED (kind).
- **Not a focus offset, not the fold.** Focus readback equals the request on every plane of every stack;
  each tile's best plane differs by at most one plane between stacks; no stack lacks in-focus planes
  (`beetle-frames.txt`). The fold does not separate n2 from n4 (masters equal). MEASURED.
- **The timeline** (`events.jsonl`; thermostat log). Each hold applied Heat 15 and settled 127 to 128 s
  later; the first group came 10 to 19 s after the settle. The thermostat was read only at each stack's
  end, just after its release: equipment running at 04:24:58 (before n2's hold, 04:25:14), 04:36:01 (before
  n3's, 04:36:07) and 04:42:26 (before n4's, 04:42:28). Before n1 the hold had stood from 04:05:24 to
  04:14:50 and the reads at 04:14:40 and 04:14:56 were idle; n1's hold came at 04:18:48. Whether the furnace
  kept running inside a hold is not known (nobody read it). Session 1 of the rig measured the furnace's
  disturbance lasting more than 11 to 14 minutes after it stopped ("120 s is not a recommendation",
  `rig-session2.md`). So: releasing the hold between back-to-back stacks let the furnace start each time,
  and 120 s did not outlast what followed. ARGUED from MEASURED. Camera power age (606 to 2 244 s) and lamp
  time rise steadily through the four and do not separate n1 from n3.
- **Did the product notice?** Error correction (witness tiles, placement disagreement between members)
  retook one group in n3 and one in n4, none in n2; the four-shot gate assembled 31 of 32 groups in n2. Both
  test where a member lies, not whether it is sharp, so a member blurred along y passes. The report says
  nothing. It could notice: the witness tiles already read each member; a member's ring-2 amplitude against
  the group's sharpest on in-focus witness tiles, with the y-against-x split, flags every soft member in the
  table above (0.58 to 0.82 against 0.98 or more when still). A retake at 0.85 would have taken a few per cent
  of n2's groups and over a tenth of n3's (retakes are capped at 2 per stack today). The cheaper fix is
  upstream:
  do not release the heating hold between stacks of one session. ARGUED.
- **Picture:** `restore-gear/pictures/p5-n2-plane8-members.png` (n2, plane 8, the four RAW frames of one
  group, full-resolution green, native 400 px at x 7736, y 3640; A to D the members; one display transform).
  C and D are softer than A along y; the fine-band amplitude against A is x 0.98 / 0.99 and y 0.69 / 0.75.

### 2. n3's red

The same cause, at its worst. n3 has the most blurred frames (23 % under 0.90, 11 % under 0.80, members as
low as 0.58 along y). The reference for the fits is the cross-power of two adjacent planes; members blurred
differently in the two make them less alike, which lowers the reference signal-to-noise (the lane measured
n3's at half n1's in every channel). Red, the weakest channel on this subject, then fits into its noise
floor: red over green 1.29 to 1.32. n1, the still stack, reads 0.95. ARGUED from MEASURED. The screen refused
n3's fit, as it should.

### 3. The exposure pair, with n2 understood

- **The noise ratio stands:** ring 3, 0.28 to 0.38 of 1 s on dark tiles in both pairs, against 0.31 from the
  light alone. Noise comes from the light and the sensor, not from motion.
- **The detail comparison rests on n3 against n4 alone:** both disturbed, about equally (23 % of frames
  under 0.90 each); with the restoration off, n4 over n3 reads 1.01 to 1.03 (the lane). Pair n1/n2 compares a
  still stack with a disturbed one and is not a measure of exposure. The lane's failed null (rings 1 and 2)
  is the same fact: arm (n1, n2) holds the one still stack. So "0.28 to 0.38 of the noise at equal detail"
  is supported by one disturbed pair on one subject (and by the scarab's B7 and B2 at 1.02 to 1.03).
- **How often a 3.2 s stack goes soft:** on this evidence not more often than a 1 s stack. The blurred share
  is 15 and 23 % at 3.2 s and 23 % at 1 s (n3), 0 % at 1 s (n1); the depth of the blur is no greater at 3.2
  s. What decided it was the disturbance, not the shutter. A 3.2 s exposure does spend longer per frame
  open to a disturbance, so in a disturbed session it should lose more frames; this data cannot show that
  difference. ARGUED from MEASURED.

### 4. The fits

- **Green's own fit tracks the physics here, and more directly than the lane says.** 62 739 is the print
  sweep's own focus (62 600 to 62 774); the 0.38 to 0.40 there (most likely 0.39 to 0.40) is the sweep's
  reading with the review's plant correction, not a value scaled from another focus. Green's own fit reads
  0.404 to 0.420: 1.01 to 1.08 of 0.39 to 0.40. The still stack reads the highest (n1 0.420; n2 to n4 0.404
  to 0.412), so motion lowers the fit by 2 to 4 % and the "repeats within 3 %" partly measures motion.
  MEASURED against the sweep. What it does not show: a stored value carried from one subject to another at
  one focus (the scarab has no stack within 2 900 units).
- **Blue:** its own fit (0.72 to 0.81) runs up a noise floor (signal-to-noise 0.09 to 0.24 past 0.40) and
  lifts the joint fit 2 to 10 % above the red-and-green joint (0.436 to 0.456). Dropping blue from the joint
  fit is supported on this subject. It is a change to shipped behaviour: every stack that passes today
  would take a cutoff a few per cent lower (up to about 10 %), which by the first pass's sensitivity (3 to 5 %
  of gain per 1 %) is roughly 5 to 40 % more gain at 0.3 cycles/px under a target already over its noise
  budget. It belongs with R3's target, not alone.
  ARGUED from MEASURED.

### 5. The seeds 0.464 to 0.480 at 62 738

They are joint fits 16 to 26 % above the sweep's value at this focus (the 56 360 seed sits 8 to 13 % above
its DERIVED value). A short stack there would be restored more gently than the physics allows: the safe
direction, and the same estimator today's passing stacks use for themselves. Good enough by today's rules;
no change to the screen now. A rule refusing joint fits far above green's own (for example over 1.10 times:
the beetle seeds read 1.11 to 1.17, product 1.06, held 1.08, g 1.05) would be a threshold fitted to seven
stacks and would leave short beetle stacks unrestored, which is also safe. Record the joint-over-green ratio
in the screen so the choice can be made later on more subjects. ARGUED.

### Labels (fifth pass)

| Claim | Label |
| --- | --- |
| Masters reproduce the lane's n1-A to n4-A | VERIFIED |
| n2's frames and master equal n4's; n1 is sharper than all three | MEASURED |
| 15 to 23 % of n2-n4's frames blurred during their exposure, none of n1's | MEASURED |
| The blur is along y only, as deep at 1 s as at 3.2 s | MEASURED / ARGUED (vibration) |
| No focus offset; the fold not the cause | MEASURED |
| Furnace runs before n2-n4's holds, not before n1's; a 120 s settle too short | MEASURED (reads) / ARGUED (cause) |
| The product did not notice; a per-member sharpness check could | VERIFIED (events) / ARGUED |
| n3's red comes from its blurred references | ARGUED from MEASURED |
| Noise ratio stands; detail rests on n3/n4; 3.2 s not shown to go soft more often | ARGUED from MEASURED |
| Green's own fit 1.01 to 1.08 of the sweep's value at its own focus; motion lowers it | MEASURED |
| Blue to be dropped only with R3; beetle seeds acceptable, gentle | ARGUED |
