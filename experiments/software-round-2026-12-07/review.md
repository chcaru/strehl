# Review lane: the defaults shipped 2026-12-06 and 2026-12-07 (software round, afternoon)

An independent review of site lift, green-pair lift, the GS3 glint layer, Q13 device group
checks, the aperture compare and the warm-up law. The method: read the code and the data first,
then the lanes' records, and run what settles disputed points. Worktree `C:\strehl-wt\review`
(`sw/review` at `b2b298353`), release CLI built there (`cargo build --release --locked -p
strehl-cli`, "Compiling" seen), GPU fold (RTX 5090, "bit-identical to the CPU fold"). Renders:
[review/render.py](review/render.py), the GS3 harness's settings (every `STREHL_*` cleared, then
`STREHL_PIXEL_SHIFT=remosaic`, a private `STREHL_CACHE_DIR`, 32 rayon and pyramid workers).
No timings were taken. Every render waited for `host-quiet.lock` to be free.

Two sub-reviewers worked read-only on the code and data: one on Q13 and the lifts, one on the
aperture compare and the warm-up rule. Their findings are marked *(sub-review)*. I spot-checked
the load-bearing code claims and say which.

## Summary

| Item | Verdict | Recommended action |
| --- | --- | --- |
| **GS3 glint layer** | **Does not hold** | **Turn `STREHL_GLINT_LAYER` off by default now** (root decides). Rework before turning it on again (see 1.5). |
| Site lift, green-pair lift | Holds with caveat | Keep. Re-run the single-frame identity gate without the hull, and measure noise and fine texture on the butterfly. |
| Q13 device group checks | Holds with caveat | Keep. Release the device slots after the checks. Run `STREHL_GROUP_CHECK_VERIFY=1` once on any other GPU. |
| Aperture compare (f/8) | Holds with caveat | Keep f/8 and the compare. Fix the record's physics section. Add the f/22 positive control and a two-shutter placebo. Raise the margin a narrower aperture needs to win. |
| Warm-up law and rule | Holds with strong caveat | Wait by the idle law (about 7 min), or warm up by shooting. Treat a lower-bound age as unknown (offer the wait, do not impose it). Validate stored settings on load. |

## 1. GS3 glint layer (`STREHL_GLINT_LAYER`, default on since 2026-12-07)

### 1.1 Reproduction

VERIFIED: my default and `=off` masters reproduce the lane's hashes bit for bit.

| Subject | On | Off |
| --- | --- | --- |
| Scarab S1 | `9e6f95f5cbe4` | `f60451b2f063` |
| Butterfly S2 | `048ade8eaf5e` | `190b632f2753` |

The defects below are therefore in the renders the lane gated, and in the engine the desktop now
ships.

### 1.2 The layer pastes defocused light where the election has none (the main finding)

MEASURED with [review/pasted.py](review/pasted.py): 16 px blocks whose mean luminance on the
default master is more than 10 times the `=off` master's and above 0.02 linear. The tone white
is 0.70 on the wing and 1.03 on the scarab.

| Capture | Mask | Blocks over 10x | Blocks over 4x | Worst |
| --- | --- | --- | --- | --- |
| Scarab S1 `stack-1796268703331-23913` | 17.15 % | 229 (0.097 % of the frame) | 260 | x149: 0.0011 -> 0.159 green, on near-black ground |
| Dragonfly wing s26 `stack-1795713444768-14989` | 16.37 % | 156 | 244 | x78: a cyan patch, RGB (-0.38, 1.15, 2.30) over (0.003, 0.013, 0.025) |
| Butterfly S2 `stack-1796590004308-2293` | 23.20 % | 0 | 0 | |

Native witnesses are in `C:\strehl-scratch\sw\shared\review\`, unresampled, one transform per
image ([review/crops.py](review/crops.py); the sRGB panels are the CLI's own `--srgb` result):

- `s1-ground-x2660-y4340-260px-rgb.png` and `...-srgb-result.png`: on the lane's own scarab, a
  broad defocused green ghost of the leg is laid onto the black ground with staircase (cell)
  edges. In the delivered sRGB result it stands well above the ground key.
- `s1-edge-x520-y2720-260px-rgb.png` and `...-srgb-result.png`: a smooth green blob about 100 px
  wide beside the subject's silhouette, where `=off` has ground and the sharp edge.
- `s26-wing-x5880-y2780-260px-rgb-w07.png`, `s26-wing-x7620-y920-260px-rgb-w07.png` and
  `s26-wing-edge-x9304-y2340-200px-rgb.png`: bright cyan and green bands, blocky, pasted over dark
  wing membrane. White is 0.7, the render's tone white.

Why the gates missed it:

- "Darkest ground decile unchanged" looks only at ground far from the subject.
- The witness crops were all chosen on glints.
- The detail metric reads its crops only.

Cause, DERIVED from the code (`glint-layer.rs` `cell_weights`/`prepare`, `depth-guide.rs`
`energies`):

1. **The weight is not noise-normalised.** It is the raw finest-band energy (luma minus its
   sigma-1 blur, squared, summed per cell) to the 4th power. In flat or dark places that energy is
   mostly photon noise, whose variance grows with the signal. The weight therefore grows like
   brightness^4, and the layer picks the brightest frame, not the sharpest. Beside a silhouette
   the brightest frame is a far-from-focus one whose blur spreads the subject's light onto the
   ground. Highlight-fused sites (the short frame times a ratio of 50-80) carry noise variance
   times ratio², which makes this worse.
2. **The core qualifies itself.** `r = max(ye, yg) / body`. A wrong, bright layer value (`yg`)
   passes the core test on its own, and the core takes the layer whole (`k >= 1`, no ring `min`).
   Nothing checks that the election has light there.

### 1.3 Inside the mask, the optical restoration is undone; the scarab's x0.79 is mostly this

The layer is blended after the restoration but is not itself restored.

MEASURED with [review/region-stats.py](review/region-stats.py): fine-band energy (DoG 0.7-1.6 px
of green) by mask class, against `STREHL_OPTICAL_RESTORE=off` (the unrestored election):

| Capture, class | Off over unrestored | On over unrestored | On over off |
| --- | --- | --- | --- |
| Wing, ring (14.8 % of frame) | x1.46 | x1.21 | **x0.82** |
| Wing, core (1.5 %) | x1.09 | x0.85 | x0.78 |
| Scarab, ring (13.1 %) | x3.35 | x2.94 | x0.88 |
| Scarab elytra crop, GS5 "detail" | x1.32 | x1.04 | x0.789 (the lane's x0.79) |

Over the same crops, the GS5 detail of on against the unrestored election is x1.04-1.05. The
x0.79 is therefore the restoration's gain coming out, not speckle going out. The pronotum crop
(`s1-pronotum-x7350-y3050-200px.png`) also shows something real: the layer draws compact points
where the election (restored or not) draws rimmed discs. So the lane's glint-size result holds;
its reading of the detail metric does not.

On the wing the in-focus detail itself is unchanged. MEASURED with
[review/vs-frame.py](review/vs-frame.py) against the single frame at the crop's own focus
(`STREHL_ONLY_FRAME=82`, restoration off, crop 4308, 5168, 400 px, integer offset -23/+1
removed). The correlation of each arm's fine band with the frame's is:

| Class | On | Off | Unrestored |
| --- | --- | --- | --- |
| Ring | 0.557 | 0.559 | 0.557 |
| Core | 0.507 | 0.507 | 0.504 |

So the arms hold the same detail at different amplitudes: the layer removes amplitude, not
speckle. The limit: the correlation ceiling is set by sub-pixel placement between the frame and
the merge. This is one crop, at one focus.

### 1.4 Other points

- **The record says no non-specular stack was rendered because "the mask is empty without
  glints".** That is not so. MEASURED: on the wing the mask covers 16.37 % of the picture, along
  every vein and the sheen (`s26-overview.png`, resized, orientation only).
- The ring takes `min(layer, picture)` of two noisy, differently sharpened estimates, so it is
  biased dark (ARGUED, E[min] = mean - E|d|/2). The ring level reads x0.92 on the scarab and
  x0.97 on the wing (MEASURED).
- MEASURED: 256,601 samples on the scarab and 50,283 on the wing have a negative channel in the
  master with the layer and none without it. These are camera-RGB colours outside the matrix's
  gamut, from the layer's uncorrected red and blue.
- CPU/GPU: `gl_cells`/`gl_accum` mirror `cell_weights`/`weight_at`, operation for operation.
  Bit identity rests on the driver not contracting `a + (b - a) t` into an FMA. The lane verified
  it on the 5090 (DERIVED; another GPU is UNVERIFIED).
- `add_prepared` adds unconditionally, while `fold_observed` adds only when the fold took the
  frame. That is harmless today (ARGUED), but it is a divergence to keep in mind.

### 1.5 Verdict and action

**Does not hold.** The glint-size gain on the pronotum is real. But the default pastes visible
ghosts on two of the three subjects tested, including the lane's own scarab. It also takes the
restoration's gain out of 13-17 % of the picture.

Recommend `DEFAULT_ON = false` now; that is the root's call. Before it returns:

1. Normalise the weight by the injected noise model: energy minus its expected noise, per cell,
   from the same model (AGENTS: inject one noise model).
2. Require the election's light in the core (for example `ye >= core/2 x body`), or a local
   light-conservation bound (the layer's box sum over the ring at most about 1.2x the
   election's).
3. Restore the layer with the restoration's measured kernels, or blend before the restoration
   without moving its tiles.
4. Gate with `pasted.py` (failing input: S1 as it stands, 229 blocks) on S1, s26 and S2 before
   any detail metric.

## 2. Site lift and green-pair lift *(sub-review; code spot-checked)*

- **Correctness.** DERIVED: the CPU (`pyramid.rs` `site_haar`/`site_predict_row`/`pair_*`) and
  GPU (`fold.wgsl` 1490-1567) expressions match operand for operand. The constants check out
  on linear and bilinear fields. The fold stays linear for fixed weights, so the lift changes
  only where weights vary spatially.
- **A vacuous gate.** The acceptance row "one frame alone (`STREHL_ONLY_FRAME`), on against off:
  max difference 0" cannot fail under the default hull. With one frame lo = hi = the frame
  (`pyramid.rs` `clamp_hull` clamps to them), so every sample is forced to the input whatever the
  lift did. VERIFIED by reading `clamp_hull`. The test must run with the hull off.
- **Unmeasured.** No noise or flat-ROI measurement exists, off against on. The zipper metrics
  fall under blurring. Two of four texture crops lose 7-13 % of power at 0.35-0.42 cycles per
  photosite. Every twelve-plane stack checked is the same glossy scarab. The green-pair
  "independent" reference shares the site lift's predictor.
- **Regression the lane accepted (MEASURED by the lane).** Glint feet on near-black ground rise
  (site +7 -> +29 % at glint A; pair -22 -> -41 %). DERIVED in display terms: about 1-4/255.
- **Verdict: holds with caveat.** Next, in this order:
  1. hull-free identity (`STREHL_ONLY_FRAME=100 STREHL_HULL=unclamped`, restoration off, lift on
     against off);
  2. flat-ROI noise on the scarab and the butterfly;
  3. butterfly fine texture, off against on;
  4. crops of the 3.43 % of coffee-bean samples the green pair moves.

## 3. Q13 device group checks *(sub-review; code spot-checked)*

- DERIVED: f64 is native (the context requires `SHADER_F64`). Every arithmetic operation is
  NoContraction with DenormPreserve. Each sum runs in one invocation in the CPU's order, with no
  atomics. Empty tiles become NaN as on the CPU.
- The one operation Vulkan does not require to be correctly rounded is the f64 division
  `d*d/v`. The per-process self-test would catch a device that rounds it differently (ARGUED).
- "Identical" is bitwise on a superset of the statistics `demotion()` reads.
- MEASURED from the v4 journals (207 butterfly, 281 scarab records): every gate fails somewhere.
  The closest margin is 1.2e-4 relative (a retake flag), so the decisions do exercise near-ties,
  and bit identity is more than enough.
- Caveats (ARGUED):
  - There is no run-time check against the CPU unless `STREHL_GROUP_CHECK_VERIFY=1`, and the
    self-test uses small synthetic groups.
  - The `map_async` callbacks `expect`, so a device loss panics.
  - About 2 x 1.1 GB of device slots stay allocated for the rest of the process, including the
    desktop session.
- **Verdict: holds with caveat.**

## 4. Aperture compare at calibration *(sub-review)*

- The estimator is the green-lattice cross power over the squared level, fitted through focus
  per tile. Noise drops out in expectation and level is normalised.
- MEASURED by the sub-reviewer's Python ports on the butterfly f/5.6 and f/8 stacks:
  - f/8 over f/5.6 is 1.31-1.38 across five other estimators, including an alias-solved
    four-shot estimator to 0.35 c/px, and 1.04-1.21 above that;
  - the even/odd control reads 1.000-1.001;
  - the choice does not flip.
- Both known biases favour the narrower aperture: lattice aliasing about 2 %, 128 px tiles about
  5 % against 32 px.
- The tie rule's sigma is a bootstrap over tiles. Readings of the same comparison on different
  regions differ by 5-6 of those sigmas (DERIVED from the record). In practice the 5 % floor
  decides, and it is about the size of the biases.
- The controls cannot fail for those biases. There is no two-shutter placebo and no real f/16 or
  f/22 positive control.
- The record's physics conflicts with its own rig data. N_eff 13.1 -> 18.7 -> 25.7 predicts
  f/11/f/8 of about 0.55 at 0.175 c/px; the rig read 1.008, the same as the f/8 repeat.
  So N_eff at this magnification is probably lower than claimed (UNVERIFIED).
- **Verdict: holds with caveat.** Keep f/8. Correct the record. Add the two controls. Require
  about 10 % for a narrower aperture to win, or use 64 px tiles.

## 5. Warm-up law and rule *(sub-review; code spot-checked)*

- VERIFIED refit: 2 parameters on 14 probes from one run, giving 10.44 px and tau 6.68 min, so
  13.7 min to 0.2 px/min. A hold-out fit (t <= 19 min) predicts the rest with a +0.47 px bias.
- The rule waits by the *capturing* law but spends the wait *idle*. MEASURED by refits:
  - the idle arm is under 0.2 px/min by 6.5-7 min;
  - the walk that capturing adds grows only once shooting starts (3-4 px by 25-40 min).
  So the last ~7 min of the wait buy little, and an idle-warmed camera still walks during the
  stack.
- Confounds: one run per arm in a fixed order, the room cooling 21 -> 19.5 °C, and the capturing
  arm starting warmer.
- **Code.** VERIFIED by reading `program.rs` `Warmth::new` and `worker.rs` `camera_age`: `known`
  is recorded but never used. Two cases make a warm camera wait up to 13.7 min:
  - after a Pi restart with the plug already on;
  - without a plug, where the age counts from connection.
  Also (sub-review, not checked by me):
  - `schedule.rs` deserialises stored settings without `validate()`, so `tau_min: 0` gives NaN
    and a negative duration panics;
  - a clock lost mid-wait freezes `left`.
- **Verdict: holds with strong caveat.** Wait by the idle law (about 7 min) or warm up by
  shooting. Offer, rather than impose, the wait when the age is a lower bound. Validate stored
  settings on load. Settle it with a repeated, counterbalanced night with the heater in normal
  operation and room temperature logged.

## Bugs fixed

None. The glint layer's defects are design faults that need re-gating, not one-line fixes, and
its default is the root's decision. The warm-up `known` and validation issues are noted above for
the capture owner.

## Artefacts

- Scripts: [review/](review/): `render.py`, `crops.py`, `diffcrop.py`, `overview.py`,
  `region-stats.py`, `vs-frame.py`, `anomalies.py`, `pasted.py`.
- Witnesses, kept: `C:\strehl-scratch\sw\shared\review\` (PNG crops named by subject, origin and
  size). Masters and caches deleted after measurement.
