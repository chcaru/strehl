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
