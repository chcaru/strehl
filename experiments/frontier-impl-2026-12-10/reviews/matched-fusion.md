# Review: lane matched-fusion, first round (commit 01b930ef4)

Reviewer: an independent agent that wrote none of the lane's work. Branch `impl/review-fusion` at
01b930ef4, worktree `C:\strehl-scratch\impl\wt\review-fusion`. Record under review:
[../matched-fusion.md](../matched-fusion.md); brief: [../briefs/matched-fusion.md](../briefs/matched-fusion.md).
Scripts and results of this review: [matched-fusion/](matched-fusion/).

## Verdict

- **The planted-truth harness is not fit, as built, to judge the full fusion.** Its bias row works as a
  must-fail detector. Its noise rows do not measure what fold.md's criterion 0 asks: one gain per wide,
  overlapping band rewards a plain blur, and the noise was calibrated on those stand-in bands, so the
  protocol's B3 carries about twenty times the butterfly's noise power over signal. A known-right arm (the
  matched filter with the true transfer) fails the plant's B3 bar, and a 0.5 px blur of the election passes it.
- **Dropping A8 is right, on firmer ground than the record gives.** Scored as fold.md asks (best gain per
  ring), A8 gains nothing in B3 at the plant's noise and loses 2 to 5 times on the bias row. The record's
  "A8 leaves 0.65 to 0.82 of the election's error in B3" is an artefact of the score and must be withdrawn.
- **Criterion 0b, as computed, can pass arms that a planted truth shows are worse than the election.** Its
  fail of A8 on the dense run stands as a measurement, but 0b has no must-pass and no must-fail run on real
  data, and it is not yet a gate.
- **Criterion 10's first clause cannot be met by a fold that only lowers noise**, because the Detail budget
  is a ratio. The butterfly's softer target is a property of the restoration, not a fusion fact. At a fixed
  target the second clause reads 0.60 in B3 (MEASURED), but only by the half-stack score, with the two
  halves restored by different fits.
- Off is today: the product stack's CPU-fold master is `8a3fde3a...` in this review's own build (VERIFIED).
- The specification correction (a second weight and normaliser) is right (VERIFIED by reading).

## 1. The planted-truth harness

### What is planted, into what, and how truth is known

VERIFIED by reading `crates/strehl-core/src/pyramid-lifted-arm-plant.rs`. A grey scene of 360 sinusoids
(16 log-spaced frequency bins in 0.03-0.48 cycles/photosite, amplitude `f^-1.5 (1 - f/0.67)`). Plane `k`
multiplies each bin by `exp(-(k - D(x))^2 / 2 s(f)^2)` at every photosite, `s(f) = 1.47 + 0.336 / f`. A
plane's twelve site planes are point samples of that one image at the four sites of each quad, plus Gaussian noise.
The planes go straight into `BandMerge::add_frame_with_gain` with site lift. There is no decode, no
alignment, no gather and no resampling, so the truth is simply the unattenuated scene. "The engine's
geometry" here means the site lift and the pyramid fold only. That matches fold.md's arrangement for
criterion 0, but it means the harness cannot see anything the gather or placement does.

I reproduced the lane's table from my own dump of the same plant (`score-plant.py`, "lane" score):
A8 p=1 with gain reads 1.002 / 1.081 / 0.756 (rough surface) and 0.999 / 1.322 / 2.630 (bias alone),
identical to the record (MEASURED).

### Defect 1: the score rewards shrinkage (MEASURED)

The lane scores with three overlapping binomial band-pass images and **one best gain per band over the
whole image**. fold.md asks for the best gain **per tile and ring**. With one gain per wide band, an arm
that attenuates the noisy top of a band is credited for it, whatever it does to information. Controls on
the flat-depth plant (`controls-plant.py`, `results/controls-plant.txt`), error over A0's, B1 / B2 / B3:

| Arm | Lane's score (stand-ins, one gain per band) | fold.md's score (crisp rings 0.06-0.15 / 0.15-0.30 / 0.30-0.48, one gain per 0.02 cy/px ring) |
| --- | --- | --- |
| A0 blurred by a 0.5 px Gaussian (adds no information) | 2.73 / 2.19 / **0.48** | 1.11 / 1.00 / 1.00 |
| A0 blurred by 0.8 px | 8.12 / 6.15 / 0.79 | 1.53 / 1.02 / 1.01 |
| Matched filter with the true transfer (known right) | 0.16 / 0.44 / **0.97** | 0.30 / 0.62 / 0.89 |
| A8 p=1, gain | 1.01 / 1.09 / 0.75 | 1.06 / 1.07 / 1.03 |
| A8 p=1, no gain | 1.17 / 1.41 / 0.75 | 1.08 / 1.34 / 1.28 |

Butterfly-like noise, flat depth at plane 20.37. On the lane's score a plain blur **passes** fold.md's B3
bar for this row (at most 0.70) and the ideal estimator fails it. On the crisp per-ring score the blur reads
1.00, as it must. The lane's "A8 reaches 0.67-0.82 of the election's error in B3" is the same shrinkage
credit: per ring, A8 p=1 with gain reads 1.03 on the flat plant and 1.04 on the rough one (`score-plant.py`,
"ring"; per 128 px tile and ring 1.01 and 1.02).

Per ring (rough surface, `results/rings-plant.txt`): A8's transfer falls to 0.62-0.69 above 0.32 cy/px
against the election's 0.82-0.85, and its error after the per-ring gain is 1.01 to 1.08 of the election's in
every ring from 0.08 to 0.48 cy/px. In this plant A8 removes noise and loses signal coherence in the same
proportion.

### Defect 2: the noise is calibrated on the stand-ins, not on the protocol's bands (MEASURED)

The lane matched one plane's noise over signal to the butterfly in its stand-in B3 (0.41 against 0.33).
Measured in crisp bands on the same plant, with the plane's noise isolated exactly (the flat rows at the two
noise levels share the scene and the random draws):

| One plane, noise over signal | B1 | B2 | B3 |
| --- | --- | --- | --- |
| Plant, "butterfly-like", crisp bands | 8.3e-4 | 8.4e-2 | **7.1** |
| Butterfly (fold.md, criterion 0) | 8.1e-4 | 1.0e-2 | 0.33 |

The scene's spectrum falls as `f^-3` in power with a roll-off, so the stand-in B3, whose content sits
mostly at 0.15-0.30 cy/px, is far quieter than the crisp band. In the protocol's B2 and B3 the
"butterfly-like" row is a dim subject (8 and 21 times the butterfly's noise power), and the "bias alone"
row is a bright subject in B3 (one plane 0.07; the oracle reads 0.61 of A0 there, so a large part of A0's
error in that row is noise, not bias; ARGUED from the oracle's reading). Consequences:

- In crisp B3 the election's error is 58 % of the signal power on the "butterfly-like" row. The
  error after a per-ring gain saturates at the signal power when noise dominates, so every arm reads near 1
  there. The oracle reads 0.89; the bar of 0.70 cannot be met by the ideal estimator on this plant.
- The rows bracket the wrong subjects: nothing in the table sits at the butterfly's crisp-band SNR.

### Defect 3: no must-pass control (MEASURED that one can be built)

The lane has a must-fail (the near-mean) and a placebo (the wiring control), but no arm known to be right,
so nothing shows the harness can pass a correct estimator. The oracle above is one: on the bias row it reads
0.01 / 0.09 / 0.61 (crisp rings) and 0.00 / 0.01 / 0.25 (lane's score), and it fails the noise row's B3 bar
under both scores. A harness that fails its own oracle cannot certify the full fusion. Its signal part is
the scene by construction (an unbiased filter with the true transfer); its noise part is measured.

### What the plant leaves out, and in which direction each can fool it

| Property | In the plant | Real stacks | Direction |
| --- | --- | --- | --- |
| Placement jitter 0.03 px, flux wander 0.4 % per plane | absent (fold.md requires both) | present | flatters any arm that sums more planes |
| Sub-pixel phases and the gather's resampling (P3) | every plane sampled on the same grid | each plane resampled at its own phase | flatters averaging arms; the plan says a matched sum "pays the gather's loss in full" |
| Cross power between different planes | coherent | 2-4 % under the Gaussian model (fusion.md 3.3) | flatters averaging arms |
| Through-focus width of the finest band | `s` falls to 2.17 planes at 0.48 cy/px | measured law rises toward the cutoff (2.78 at 0.48 on the butterfly) | damns averaging arms at the top of B3 |
| Through-focus transfer | positive Gaussian, local attenuation, no blur across depth changes | defocus PSF with sign changes; blur mixes neighbours | flatters averaging arms (an energy weight cannot see a sign flip) |
| Scene | 360 random sinusoids, near-Gaussian texture | fold.md asks for 8 real green crops; edges and periodic scales | unknown; texture-energy bias depends on how local energy varies |
| Planes of unequal noise (fold.md variant) | all equal | 1.04 to 3.3 times on real stacks | not run |
| Noise | white, per photosite | white plus the assembled planes' excess above 0.2 cy/px (P4) and fixed pattern | unknown |

The width law was the one I could test: with the butterfly's measured law (`mrough-*`), A8's verdict does
not move (bias row, crisp B3: 4.9 against 4.7; noise row 1.06 against 1.04; MEASURED).

Can the plant validate its own calibration? Its widths come from an independent measurement (the
butterfly's coherent widths), which is sound. Its noise level was checked against the butterfly in a band
definition the protocol does not use, which is the failure above. fold.md's own plant control (reproduce the
energy-matched estimate's delivered power, 1.06 / 0.76 / 0.65) was not run, because no energy-matched
estimator exists yet.

## 2. The verdict against A8

- "1.5 to 7.5 times the election's error on bright texture" is a property of this cheap arm, measured on a
  plant whose "bias" row is really a bright subject in B3. Scored per ring it is larger, not smaller: A8 p=1
  with gain 4.7 (rough) and 5.2 (flat) in B3 and 2.1-2.2 in B2; without gain 17.7 and 19.8 (MEASURED,
  `results/plant-scores.json`). The excess grows from 1.6 times at 0.16-0.20 cy/px to 3.3-5.6 times above
  0.24 cy/px, where A8's transfer falls to 0.59-0.79 against the election's 0.80-0.86 (MEASURED,
  `results/rings-plant.txt`). Error left after a per-ring gain is not a transfer change; that it follows
  local texture energy is ARGUED from the arm's design, not shown.
- On the noise row A8 gains nothing per ring (1.03-1.04). So A8 fails criterion 0 more clearly than the
  record says, and its one apparent success on the plant is the score's.
- Would the election pass for the right reason? The election is the reference, so it reads 1 by
  construction. Its absolute error is 2.7-3.1 % of the B3 signal on the bias row (crisp rings), and the
  oracle reads 0.61 of that, so the election is not near the truth there either; the plant is quiet enough
  in B1 and B2 to show its bias.
- A must-pass arm was missing (Defect 3). The near-mean is a fair must-fail: it fails on the bias row under
  both scores.
- The real-data half-stack figure (0.58 in B3) cannot rescue A8: on the plant's 0b sub-stacks the same kind
  of score credits A8 with 0.15-0.20 of noise removed where the truth says its error is unchanged (below).

Recommendation on A8: drop it (ARGUED on the plant, per ring, and the dense run's 0b; it holds under both
width laws and both surfaces).

## 3. Criterion 0b

**What it measures.** VERIFIED by reading `zerob.py`: per 0.02 cy/px ring,
`1 - X(arm_A, A0_B)^2 / (X(A0_A, A0_B) X(arm_A, arm_B))`, times A0's signal, summed over the band, over A0's
noise. A ring-wise linear transfer and a constant gain cancel. Misregistration between sub-stacks A and B
cancels to first order, because arm and A0 fold the same frames with the same map (DERIVED; the maps are
deterministic, since the off master is identical across fresh caches and both folds).

**What the planted truth says about 0b** (MEASURED, `score-plant.py`, `dflat-n` and `drough-n`: 164 planes
at a quarter-plane spacing, four interleaved sub-stacks at the plant's step, the lane's statistic on one
448 px tile; B3 values, all three offsets):

| Arm | 0b noise removed | 0b not-noise part | 0b says | Error against the truth, per ring, over A0's |
| --- | --- | --- | --- | --- |
| A8 p=1, gain | 0.14-0.20 | 0.05 | pass | 1.02 |
| A8 p=1, no gain | 0.55-0.59 | 0.24-0.26 | pass | **1.27** |
| near-mean (must fail) | 0.51-0.59 | 0.35-0.38 | **pass** | **1.50** |
| oracle, direct form (right in B3) | 0.17-0.21 | 0.007 | pass | 0.89 |

The oracle in this table is the direct form (`score-plant.py`: the matched filter applied to the noisy planes
by FFT). It carries spectral leakage of the non-periodic sinusoids across frequency bins of different width,
so it is exact only where noise dominates: in B3 it reads 0.89 against the truth like the exact construction
of section 1, in B1 0.65 against 0.30. Its B1 0b reading (fails at two offsets of three) is therefore not a
must-pass result and is not used. So on this plant 0b passes two arms the truth shows are worse than the
election in B3 and passes the known-right arm there. The plant is
noise-dominated in B3 (Defect 2), which is where 0b is weakest, so this does not show 0b mis-judges at the
butterfly's SNR. It shows the inequality "not-noise below noise removed" is not sufficient, and that 0b
needs the same must-pass and must-fail runs as criterion 0 before it is used as a gate.

**The real fail of A8.** The lane's numbers stand as a measurement. On the questions put:

- Residual misregistration: cancels to first order (above); not the explanation (DERIVED).
- Focus-step aliasing between parities: on the plant the not-noise part does not change with offset
  (0.048 / 0.047 / 0.052). On the dense run it falls with offset (0.87 / 0.67 / 0.65), the opposite of what
  a focus-offset artefact would do. Offsets 1 and 3 are the same focus phase from opposite sides, so their
  gap (0.22) is a fair measure of the statistic's scatter, and the record's linear extrapolation to offset 0
  (0.95) has no meaning for a periodic offset (ARGUED).
- What the election scores: zero by construction. There is no real-data null and no real-data must-fail
  (fold.md names A9 in B1 and B2; the near-mean could serve in B3). Not run by the lane.
- What remains unseparated: averaging more planes at unrelated sub-pixel phases changes the fine band's
  response tile by tile. That is a real cost of averaging, but 0b cannot say whether it is the arm's error or
  the election's (the record says so too: ARGUED, not shown).

## 4. The half-stack noise numbers

Noise at matched transfer, not transfer at unmatched noise (VERIFIED, `halves.py` line 173: per ring the
arm's noise times the reference's signal over the arm's, summed, over the reference's noise). Two limits the
record states and I confirm: "signal" is the halves' cross spectrum, so any repeatable error of the arm
counts as signal and the scaling then flatters the arm; the halves are at twice the step. The planted
sub-stacks show the size of the first: A8 p=1 with gain is credited with 0.14-0.20 of B3 noise removed at
matched transfer where its error against the truth is 1.02 of the election's (MEASURED, above). The 0.58 and
0.57 are noise-at-matched-transfer statements only; they are not evidence of a better picture.

## 5. Criterion 10 and the restoration

The Detail budget is a ratio: the sharpest target whose restored noise power in 0.30-0.50 cy/px is at most
1.7 times **the unrestored** (VERIFIED, `strehl-core/src/optical-restore.rs`, `choose_sigma`, `noise_rise`).
A fold with less noise does not relax that ratio. With a higher signal-to-noise the Wiener factor passes
more of the lift, which raises the ratio, and A8 also lowers the measured blend transfer at 0.4 cy/px (0.96 to
0.91), so the restoration must lift more for the same target (ARGUED from the code and the record's log
lines). A softer chosen target (0.69 against 0.67 px) is therefore what this budget does to any quieter,
softer fold; criterion 10's first clause is not reachable by noise reduction under it. The plan's row 12 of
section 14 already records that the restoration gates its lift on modelled noise and re-fits per render.

The second clause (B3 noise down at least 30 % at the same target) is the one to read, and the lane did not
measure it. I rendered the butterfly's even and odd half-stacks for A0 and A8 (p=1, gain), restoration on
at the default, the target fixed at 0.67 px (`STREHL_OPTICAL_RESTORE_SIGMA=0.67`, the log confirms the
budget was not consulted), CPU fold, and scored them with the lane's `halves.py` (B3 to 0.50; 30 tiles
qualify, not 48, because the restored peaks are higher). MEASURED, A8 over A0, B1 / B2 / B3:

| | Delivered signal | Noise as delivered | Noise at matched transfer |
| --- | --- | --- | --- |
| Restored at 0.67 px, both arms | 1.006 / 0.978 / 0.856 | 0.948 / 0.813 / 0.511 | 0.942 / 0.839 / **0.601** |

So by the half-stack score the second clause is met (B3 noise down 40 % at the same target). That is the
half-stack score again, with every limit of section 4, and it adds one: the restoration fits each render
separately, and A8's two halves got different fits (green cutoff 0.628 and 0.636 cy/px, blend transfer at
0.4 cy/px 0.93 and 0.97; A0's halves 0.96 and 0.97). The restored comparison mixes the fold with a
restoration that is not the same between the halves of one arm. Criterion 10 is therefore not a fusion fact
either way; A8's "fail" on it should be struck, and its "pass" on the second clause adds nothing to
criterion 1.

With the restoration off on both arms the comparison is the lane's half-stack table: 0.58 of A0's noise at
matched transfer in B3 with 0.78 of its signal. That is the fold's fact; with the planted truth above it
reads as softening plus noise removal, not a gain in information.

## 6. Off is today, CPU fold

VERIFIED: `cargo build --locked --release -p strehl-cli --bin strehl` at 01b930ef4 (exit 0, "Compiling ...
strehl-cli", binary SHA-256 `0e309d46...`), then the desktop's render environment with
`STREHL_GPU_FOLD=off` on `C:\strehl-scratch\frontier\caps\stack-1796903300319-8919`: exit 0, log
"gpu fold : off (CPU fold ...)", master SHA-256
`8a3fde3a14b047e74e51125bc4e36cda9d4965636a3961db4250a59dfa6a2c78`, the protocol's master; capture listing
unchanged. No GPU lock was taken for this or any other render of this review (all CPU fold, as the root
allowed); the plant runs are CPU only.

## 7. The specification correction

The lane is right. `accumulate_level` adds one weight `w` to `den[k]` and to all twelve `num` slots of
level `k` (VERIFIED, `pyramid.rs` around line 4360). An exponent on the nine lifted slots alone therefore
needs its own weight map and its own normaliser on the levels it covers; "one table and the gain" cannot
express it. The arm's memory (nine slots and a normaliser on levels 0 and 1, about 0.75 GB at 61 MP) is
DERIVED correctly from the layout. One further note on the arm: its level gain is fitted against the
election's level, not against any truth, and sat at its 1.5 cap on every slot of the butterfly, so it is a
free parameter that tracks the election's transfer on average and cannot correct local variation.

## What the lane must change before the full fusion is judged on this harness

1. Score in crisp bands (0.06-0.15, 0.15-0.30, 0.30 to the band top) with the best gain per tile and ring,
   as fold.md says (`score-plant.py`, "tring", is one implementation). Keep the stand-in score only as a
   second view, never as the verdict.
2. Calibrate the plant to the stack it stands for **in those bands**: one plane's noise over signal near
   8.1e-4 / 1.0e-2 / 0.33 for the butterfly. A single noise multiplier cannot do it with this scene; the scene's
   fine-band content has to rise (fold.md's real green crops, or a spectrum fitted to the stack).
3. Add a must-pass arm (the matched filter with the true transfer, flat and tilted) and a must-not-pass blur
   of A0; keep the near-mean. Every bar must be met by the oracle and missed by the blur before it judges a
   real arm. Re-derive the B3 bar (0.70) on the calibrated plant; on this one the oracle reads 0.89.
4. Add what fold.md specifies and the plant lacks: 0.03 px placement jitter, 0.4 % flux wander, unequal
   plane variances, real crops, and preferably the measured width law and per-plane sub-pixel phases
   through a resampler.
5. Validate 0b on the calibrated plant (oracle passes, near-mean and A9 fail) before using it as a gate; drop
   the linear extrapolation to offset 0; run a real-data must-fail.
6. Read criterion 10 at a fixed target (`STREHL_OPTICAL_RESTORE_SIGMA`), restoration on, both arms.

## What stays unproven

- Whether the full matched fusion with the noise-limit gate gains anything: no harness here can yet say.
- Whether A8's real-data 0b difference is A8's error or the election's (both are measured only against
  each other on real planes).
- How gather resampling, sub-pixel phases and inter-plane incoherence change any arm (absent from the
  plant).
- Red and blue; glints; two layers; the device fold; rule 51 timings.
- My own scores share the plant's other limits (one scene, one seed, synthetic texture); the oracle's signal
  part is exact by construction, not by measurement.

## Commands

All with `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, line-tables debug info, NASM on `PATH`.

| Command | Result |
| --- | --- |
| `cargo build --locked --release -p strehl-cli --bin strehl` | exit 0 |
| `REVIEW_PLANT_DUMP=... cargo test --release --locked -p strehl-core --lib review_plant_dump -- --ignored --nocapture` (test file `matched-fusion/pyramid-lifted-arm-review.rs`, compiled in place for the run, not committed in the crate) | exit 0, "Compiling strehl-core", 1 passed |
| `python -I score-plant.py <dump> plant-scores.json` | `results/plant-scores.json` |
| `python -I controls-plant.py <dump> plant-controls.json` | `results/controls-plant.txt`, `results/plant-controls.json` |
| `python -I rings-plant.py <dump> rough-n` and `rough-b` | `results/rings-plant.txt` |
| render, product stack, `STREHL_GPU_FOLD=off` | master `8a3fde3a...` |
| renders, butterfly `D:\StrehlCaptures\stack-1796648455445-2293`, `STREHL_GPU_FOLD=off STREHL_FRAME_PARITY=even` or `odd`, `STREHL_OPTICAL_RESTORE_SIGMA=0.67`, with and without `STREHL_FUSION_LIFTED_EXPONENT=1` | four exits 0, capture listings unchanged |
| `python -I halves.py c10-halves.json 0.50 A0=<even>,<odd> A8p1=<even>,<odd>` (the lane's script) | `results/c10-halves.json` |

Renders used a copy of the lane's `render.py` with this review's paths and a `--nolock` option for CPU-fold
runs; wall times are not timings (other lanes were rendering).

## Second pass: the repaired harness and F-A (commit 4bf5cc5f9)

The lane's head 4bf5cc5f9 was merged into `impl/review-fusion` (a fast-forward); nothing of the lane's
worktree was touched. Scripts of this pass: `matched-fusion/r2-*.py`; results: `matched-fusion/results/r2-*`.

### Verdict

- **The repaired harness is sound with limits.** It now scores as fold.md asks, is calibrated in the
  protocol's bands, and its three controls land. I reproduced the lane's tables exactly (VERIFIED: my rerun of
  `plant2.py score` on my own regeneration and fold of `flat`, `rough` and `mixed-flat` prints the same
  figures to three decimals). Its limit is the question of how far its calibration describes a real stack
  (question 4).
- **The oracle's 0.70 is a fair ceiling for this plant's flat, equal-noise rows.** It does not contradict the
  Python's "about half": they measure different things.
- **F-A's failure is mostly the method of source A, not only this implementation.** A second, independent
  energy-read estimator (mine, in Python) fails the same rows, and both succeed only where the gate forbids
  them to act. Depth-known and variance-aware matched filters still reach 0.60 to 0.64.
- **The 0.85 bar is principled in form and was not moved to let F-A pass.** But it asks for a gain too small
  to see.
- **The real butterfly's e/u of about 70 is not shown to be non-noise.** On defocused planes it is 1.2 to
  1.8, so the noise unit holds. The gate opens on about half of the real coefficients. What the in-focus
  excess is remains open, and the mean is the wrong statistic to decide it.
- **P1** is off byte-identical on the CPU fold, and the GPU and CPU folds agree with it on (VERIFIED).
- **For the owner:** matched fusion is not worth more engine work now. It is worth one more try later, only in
  its depth-guided form (F-B), after F1's depth product and the planes' variance scales exist. A measurement
  must first show that a real subject has enough noise-limited fine detail. On the plant the ideal is about
  a third less error in the finest band.

### 1. The oracle's 0.70, and "about half"

The oracle is `sum H Y / sum H^2` with the true transfer, by FFT on periodic planes (VERIFIED by reading
`plant2.py`). For a flat surface and planes of equal noise it is the minimum-variance unbiased linear
estimate. With the per-ring gain of the score, no estimate built from these planes does materially better
(DERIVED). It ignores two things a better arm could use: each plane's own Catmull-Rom transfer and
placement error, and unequal variances. On the mixed row the variance-aware oracle (item 2: each plane's
true transfer, softened single shots included, weighted by `1/v`) reads **0.280 / 0.444 / 0.635**, against
the plain oracle's 0.381 / 0.643 / 0.892 (MEASURED, `r2-analyse.py`). So 0.70 is a ceiling only for the rows
it was measured on.

The two numbers measure different things. I folded a second realisation of each row (the same scene and
depth, its own noise, placements and phases) and measured noise at matched transfer as the Python did.
MEASURED on the flat butterfly row, arm over A0, B1 / B2 / B3:

| Arm | Error against the scene | Noise at matched transfer |
| --- | --- | --- |
| Oracle | 0.403 / 0.584 / 0.701 | 0.446 / 0.569 / **0.641** |
| F-A | 0.961 / 0.883 / 0.953 | 1.026 / 0.999 / 0.806 |

Where noise dominates a ring, the error after the best gain saturates at the signal's power, so halving the
noise lowers the error by less. The ideal estimator removes about a third of the election's B3 noise power on
this plant (0.64), not half. The Python's figures (0.48 to 0.52) came from tiles chosen as the best case and
from split scores that the first review showed favour averaging (fold.md F2, Evidence), so they are the more
favourable reading. Both are right for their own
quantity. For the owner the error against the scene is the one that counts: **about 30 % less error in the
finest band, for a perfect estimator, on bright single-surface texture at the butterfly's noise.** It is about
1.9 dB of B3 noise power.

Is the plant close enough to real stacks for the bound to mean something? It is calibrated to the butterfly's
per-plane noise over signal on its best tiles. It has placement error, flux wander, resampling, unequal
planes and the measured width law. It has no member mismatch, glints, second layers or occlusion. Its
in-focus lifted planes are far quieter, relative to the modelled noise, than the engine reads on the real
butterfly (question 4). So the bound describes regions of a subject at the butterfly's tile SNR. Whether those
regions are most of a real subject or a minority is not known (ARGUED).

### 2. The method's failure or the implementation's

I separated the two with two further arms on the same plant. One is a **known-depth oracle** for the rough
surface: per frequency bin, the local transfer from the planted depth. The other is **an independent source A**
written in Python on the full-resolution green, outside the engine's geometry: per 0.025 cycles/photosite bin
above 0.25, pooled bin energy less its measured noise, admitted above 1.5 times it, amplitude weights, and
`1/v` where the variances are given. Error over A0 in B3 (MEASURED, `results/r2-analyse.txt`):

| Row | Ceiling (oracle; depth-known on rough; variance-aware on mixed) | F-A | F-A, gate off | Python source A |
| --- | --- | --- | --- | --- |
| butterfly, flat | 0.701 | 0.953 | 0.953 | 1.080 |
| butterfly, rough | **0.599** (depth known) | 1.336 | 1.336 | 1.297 |
| unequal planes | **0.635** (variance-aware); 0.892 without | 3.107 | 3.107 | 2.276; **1.234** with `1/v` |
| dim | 0.667 | 1.091 | 1.091 | 1.292 |
| bright, flat | 0.604 | 1.000 (gate closed) | 1.395 | **0.631** |
| bright, rough | **0.223** (depth known) | 1.000 (gate closed) | 2.061 | 1.452 |

- **Rough surface:** the method with the depth known gains (0.60). Both energy-read estimators lose
  (1.34, 1.30). That is source A's limit, because its pooled energy mixes depths. It is not just a bug in
  F-A. The fix is a depth (F-B with F1), not a narrower pool (DERIVED from two implementations).
- **Unequal planes:** the 3.1 is not missing variance weights alone. The plain oracle, also without them,
  reads 0.89. F-A reads a noisier plane's extra noise as signal: `s = (e - u) / u` with the nominal `u`
  (VERIFIED by reading `pyramid-matched-fine.rs`). Variance scales halve the harm in the Python estimator
  (2.28 to 1.23) but leave it worse than the election. Item 2 is necessary and not sufficient.
- **Butterfly and dim rows:** neither energy-read estimator beats the election. At one plane's B3 SNR of
  about 3, energy weights are too noisy to be matched weights. F-A does remove noise (0.81 at matched
  transfer), but its error does not fall in step, so it adds error of its own.
- **Bright rows:** energy-read weights work on a flat bright surface (Python 0.63 against the oracle's 0.60).
  F-A with the gate off does not (1.40), so there F-A's implementation is at fault. On the bright rough
  surface energy-read weights fail again (1.45), and a known depth reaches 0.22.
- **The design conflict:** rule 0 sends the estimate to coefficients where the election is noise-limited,
  which is where energy-read weights are least reliable. It keeps the election where they would work, on
  bright flat texture. On this plant the gain that exists is reachable with a depth and variances, not
  from energies (ARGUED from the table: two implementations, one plant, one seed).

What a correct implementation could reach on this plant: 0.60 to 0.70 of the election's B3 error, given an
accurate per-pixel depth and the planes' variances. How close F-B gets depends on the depth product's
accuracy, which nobody has measured.

### 3. The re-derived bar (0.85)

The bar is `1 - (1 - oracle) / 2`: half the ideal estimator's gain. Tying a bar to a known-right arm is
principled. fold.md's 0.70 sat exactly on the oracle and was unmeetable by any real estimator. The factor
of a half is a choice, not a derivation. The bar was not moved to let something pass: F-A fails it (0.95)
and A8 fails it. What it buys if met: B3 error 0.85 is about 15 % less B3 noise power at the butterfly's
SNR (DERIVED from `e / s = 1 / (1 + SNR)` with A0's 8.35e-2), under 1 dB. That is likely below what the
owner can see. I would keep the bar as a floor for "the arm works", and judge "worth shipping" by
criterion 12's crops.

### 4. The real butterfly's e/u of about 70

`mean e/u` is the mean, over every frame and coefficient of a level, of the pooled lifted energy over the
modelled noise (VERIFIED by reading). It is a mean of ratios over the whole frame, so high-contrast scales
and glints (1.2 to 1.5 % of the butterfly's frame) dominate it. I rendered four-group windows of the
butterfly with `STREHL_FUSION=matched`, CPU fold, restoration off. MEASURED (`results/r2-eu-probes.txt`):

| Window (frames) | Groups | Mean e/u, level 0 / 1 | F-A share, level 0 |
| --- | --- | --- | --- |
| 0-3 (stack end) | 4 assembled | **1.25 / 1.29** | 0.45 |
| 95-98 (stack end) | 2 assembled, 2 rebuilt | **1.76 / 1.36** | 0.54 |
| 40-43 | 4 assembled, none rebuilt | 207 / 126 | 0.53 |
| 44-47 | 3 assembled, 1 rebuilt | 205 / 133 | 0.56 |
| 48-51 | 2 assembled, 2 rebuilt | 193 / 130 | 0.51 |
| 52-55 | 2 assembled, 2 rebuilt | 159 / 118 | 0.50 |
| 56-59 | 2 assembled, 2 rebuilt | 107 / 85 | 0.54 |

The plant's own figures, for one in-focus plane folded alone (MEASURED, `results/r2-plant-one-plane-eu.txt`):
**12.7 / 4.5** at the butterfly's noise and 1100 / 323 at a hundredth of it.

- On defocused planes the ratio is 1.2 to 1.8. The noise unit is right within a factor of two, and there is
  no excess energy on planes that hold no detail. So it is not a wrong noise model and not mismatch present
  everywhere.
- In focus, real windows read 8 to 16 times the plant's single focused plane, although they average four
  planes and include the black ground. The excess is tied to in-focus content.
- It does not come from rebuilt groups: a window of four normally assembled groups reads the highest, 207.
  The exact assembly changed it by under 0.5 % where it applied (193.0 to 192.6, 204.6 to 205.3, 158.9 to
  158.2), but it applied to only one group of four in three windows, and to none in two. Member mismatch is
  therefore neither shown nor excluded.
- Candidates, not separated: real fine detail stronger than the 48-tile calibration says; glints and edges
  dominating a mean; mismatch that grows with in-focus contrast (UNVERIFIED).
- **The gate does open on real stacks**: on about half the coefficients in every window and on the full
  butterfly (the lane's 0.43 to 0.53). So "no noise-limit gate will ever open" is refuted. Whether it opens on
  noise-limited detail or on dark ground is not known.

What would decide it: log percentiles of `P` and `e/u` by region (ground, body, scales, glints) instead of a
mean, and repeat on a stack where every group is assembled exactly. This is cheap; it should come before any
further estimator work.

### 5. P1

VERIFIED with my build of 4bf5cc5f9 (binary SHA-256 `2aef2c19...`) on the product stack:

| Render | Fold | Master |
| --- | --- | --- |
| off | CPU (`STREHL_GPU_FOLD=off`) | `8a3fde3a14b047e74e51125bc4e36cda9d4965636a3961db4250a59dfa6a2c78`, the protocol's |
| `STREHL_PLANE_LEVEL=wander` | CPU | `db3c3ba1f9f787bab591dbca8d10432849b2aff3f851ef73c142711b01526c10` |
| `STREHL_PLANE_LEVEL=wander` | GPU (log: "gpu fold : ON"; GPU lock taken through the queue) | `db3c3ba1...`, identical |

Both match the lane's. Both logs print the same P1 banner (wander 0.144 % rms, largest step 0.510 %). I did
not re-run A1 or the placebo. The lane's point that A1's 0.05 % bar cannot be met by `wander` as specified is
ARGUED from the specification, and I agree with the reasoning: a sigma-8 trend keeps the slow part of an AR(1)
series by design.

### 6. Other points

- 0b: the lane's recommendation to stop using it as a gate agrees with my first pass. On the repaired plant
  it fails F-A, which the truth puts at 0.93 (the lane's table, reproduced).
- Criterion 10 restated: the wording is right in kind (fixed target, one shared restoration fit); it is not
  run.
- My Python source A uses narrow bins and a simple peak. It is a second opinion on the source, not a
  candidate design.

### What the lane must do before more estimator work

1. Measure the real lifted planes properly: percentiles of `P` by region, glints masked, exact assembly
   throughout. If in-focus texture sits at `P` far above 120, matched fusion has little to act on in a real
   subject.
2. Do not tune F-A further: on this plant no energy-read estimate beats the election where the gate lets it
   act.
3. If (1) shows enough noise-limited detail: F1's depth product and item 2's variance scales, then F-B, judged
   on this harness against the depth-known and variance-aware oracles added here.

### Commands of the second pass

Same environment as the first pass; disk kept under 3 GB of scratch, everything deleted at the end.

| Command | Result |
| --- | --- |
| `cargo build --locked --release -p strehl-cli --bin strehl` at 4bf5cc5f9 | exit 0, 8 m 40 s |
| `cargo test --release --locked -p strehl-core --lib plant_fold --no-run`, then `-- --ignored --nocapture` with `PLANT2_DIR`, `PLANT2_VARIANTS` | exit 0, every variant folded |
| `python -I r2-gen.py <lane dir> <plant dir> flat flat2 rough rough2 mixed-flat mixed-flat2 noise-flat bright-flat dim-flat` and `bright-rough` | calibration prints 8.08e-4 / 1.01e-2 / 0.330, as the lane's |
| `python -I plant2.py score <plant dir> flat rough mixed-flat` (the lane's) | the lane's figures, identical |
| `python -I r2-analyse.py <lane dir> <plant dir> r2-analyse.json flat,rough,mixed-flat,bright-flat,bright-rough,dim-flat` | `results/r2-analyse.txt`, `.json` |
| One-plane folds (plane 20 of `flat` and `bright-flat`) | `results/r2-plant-one-plane-eu.txt` |
| `r2-runs.py`, `r2-runs-eu.py` (renders), `r2-eu-summary.py` | `results/r2-renders.txt`, `results/r2-eu-probes.txt`; every capture listing unchanged; only `p1-wander-gpu` took the GPU lock |
