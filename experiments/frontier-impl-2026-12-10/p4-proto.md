# Lane p4-proto: why the exact-assembly prototype read tens of times the noise on some real pairs

P4 step 8 of `docs/proposals/2026-12-image-quality-frontier/before-the-fold.md`. Python and analysis only.
No engine code, no GPU, no rig. Data: `stillD` (thirty 3.2 s four-shot groups of one still scene,
`C:\strehl-scratch\frontier\caps\stack-1796906514061-8919`, read only), the fusion lane's 14 textured and
36 flat tiles. Scripts and small results are in `p4-proto/`. Scratch (crops, planes) was in
`C:\strehl-scratch\impl\p4-proto\` and is deleted.

## Answer in short

1. **The "tens of times" was the score, not the assembly.** The prototype's score registers the two
   assembled tiles of a pair with one rigid shift, but accepts the shift only if it is at most 1.0 px in
   y and in x. Otherwise it scores the unregistered difference, which reads 40 to 660 times the noise.
   The exact arm builds each plane in member 1's frame. The nominal arm builds it, in effect, at the
   members' mean position. The stand drifts between groups, so member 1 of one group can sit more than
   1 px from member 1 of another while their mean positions sit closer. Eight of the 135 pairs needed
   1.02 to 1.42 px in the exact arm. They were scored unregistered, and because a class reading is a sum
   over pairs, those eight pairs made whole classes read 19 to 60. With the limit lifted, the exact arm
   reads 1.04 / 1.14 / 1.21 / 1.16 / 1.08 times the noise in green over all 135 pairs, and the nominal
   arm reads 1.18 / 1.71 / 1.92 / 1.66 / 1.37. MEASURED.
2. **Positions were right.** The per-tile refinement agrees with `memberstack.py`'s whole-frame
   positions, with a model fit that uses no binning (within 0.005 photosite), and across the 14 tiles
   (0.004 to 0.02 spread). It never fell back. MEASURED.
3. **What is left is real differences between planes.** With the limit lifted, the exact arm still
   reads up to 1.22 times the nominal arm in green on a few pairs, mostly those of g00 (the first
   group after a 33,000-unit focus move, a softer plane) and g12 (member 1 blurred during its
   exposure). The nominal assembly hides these by softening every other plane through misplacement. With a plane-level
   sharpness match in the score, the exact arm reads no worse than the nominal arm on every pair,
   within 2.2 % (green) and 0.3 % (red). Without the match, red reads no worse than nominal on every
   pair within its scatter (largest ratio 1.012, lowest ring). MEASURED.
4. **The estimator itself did not fail anywhere on this series.** The kernel form the engine will build
   (a finite support, designed from positions) matches the Fourier prototype on real pairs when it uses
   the prototype's prior. A flat prior with a tiny regulariser does not.

Detail, controls and what the engine lane needs follow.

## How it was run

Every command was run from `experiments/frontier-impl-2026-12-10/p4-proto/` with Python 3.12.10, numpy
2.4.4, scipy 1.17.1, scikit-image 0.26.0. Exit code 0 for every run listed.

```text
python -X faulthandler extract.py --workers 6                 # CFA crops of the 30 groups, 50 tiles
python -X faulthandler positions.py <scratch>/positions.json  # per-tile refinement against memberstack
python -X faulthandler assemble.py --workers 8                # the prototype's three arms, unchanged
python -X faulthandler pairs.py <scratch>/pairs-proto.json --arms a,b,c
python pairs_an.py <scratch>/pairs-proto.json                 # reproduces the research numbers, and splits
python shifts_an.py <scratch>/pairs-proto.json results/shifts.json
python bar.py <scratch>/pairs-proto.json --use free           # pair-by-pair, exact against nominal
python pergroup.py <scratch>/pairs-proto.json                 # excess per group
python -X faulthandler fitpos.py plant <scratch>/fitpos-plant.json
python -X faulthandler fitpos.py fit <scratch>/fitted --workers 8
python -X faulthandler consistency.py <scratch>/consistency.json --plant
python -X faulthandler member_loo.py <scratch>/loo.json --plant
python -X faulthandler planemtf.py <scratch>/planemtf-proto.json --arms a,c
python -X faulthandler pairs.py <scratch>/pairs-proto-matched.json --arms a,c --match 1
python -X faulthandler placebo.py <scratch>/placebo.json
python -X faulthandler kernel.py plant <scratch>/kernel-plant.json
python -X faulthandler kernel.py plant <scratch>/kernel-plant2.json --arms prior@0.01:2.5,prior@0.01:3.5,prior@0.01:5.0
python -X faulthandler kernel.py assemble kp35 prior 3.5 --workers 6
python -X faulthandler kernel.py assemble kf25 flat 2.5 --workers 6
python -X faulthandler kernel.py assemble kq35 prior@0.01 3.5 --workers 8
python -X faulthandler kernel.py assemble kq25 prior@0.01 2.5 --workers 8
python -X faulthandler kernel.py assemble kq35d0 prior@0.01 3.5 --positions <scratch>/d0pos --workers 8
python -X faulthandler kernel.py assemble kq35med prior@0.01 3.5 --positions <scratch>/medpos --workers 8
python -X faulthandler pairs.py <scratch>/pairs-kernel.json --arms a,c,kp35,kf25
python -X faulthandler pairs.py <scratch>/pairs-kernel2.json --arms a,kq35,kq25
python -X faulthandler pairs.py <scratch>/pairs-kernel3.json --arms a,kq35d0,kq35med
```

`d0pos` holds `memberstack.py`'s whole-frame positions for every tile; `medpos` the median of the
per-tile model fits. A kernel run started as `kf50` (flat, R 5.0) was stopped by me before it finished
(it oversubscribed the machine's cores; later runs set `OMP_NUM_THREADS=1`); it has no result. Readings
per pair for every arm are in `results/pair-readings.json`; the printed tables in
`results/pairs-summary.txt`, `results/kernel-plant*.txt`, `results/placebo.txt`.

`common_p4.py` imports the research prototype `rig/exactassembly.py` unchanged and points its scratch at
this lane's folder. The research round's files were not edited. Kept results: `p4-proto/results/`.

Reproduction check (VERIFIED): `pairs_an.py` on this lane's re-run gives the research record's numbers
to the last digit (nominal green, all pairs, as scored 4.07 / 5.67 / 5.04 / 3.06 / 1.83; exact 18.93 /
26.61 / 21.81 / 10.44 / 4.09; the 19 pairs 1.04 / 1.09 / 1.13 / 1.09 / 1.06).

Rings throughout: 0.05-0.15 / 0.15-0.20 / 0.20-0.25 / 0.25-0.30 / 0.30-0.35 cycles/px. Readings are
difference power over the pair's flat-tile noise prediction (fusion.md 3.9's unit); 1.00 means two
planes differ by sensor noise alone.

## The candidates, one by one

For each: what a healthy run shows, what this one shows.

| Candidate | Healthy | Observed | Verdict |
| --- | --- | --- | --- |
| Per-tile refinement returns wrong positions | Per-tile positions agree with whole-frame ones and with an independent estimator; few fallbacks | Tile median within 0.03-0.07 of memberstack (whose own spread on this series is 0.1); within 0.005 of the model fit; tile-to-tile spread 0.004-0.02; 0 of 1260 member-tiles fell back | Ruled out |
| Sign, axis or whole-photosite convention | Plant re-measure matches; real positions agree in sign with an estimator built differently | Plant: refine error 0.007 rms; the model fit (no binning, no phase correlation) agrees on real tiles within 0.005; after the score fix exact <= nominal in red on every pair | Ruled out |
| Phase correlation locking on fixed pattern | Positions away from (0, 0), consistent over tiles | All members at their sequence places +- 0.7; spread 0.005 | Ruled out |
| A member rounds to another whole offset | Exact handles it if parities stay covered; nominal does not | g10 member 3 at (1.98, -1.16): parities still covered. Nominal excess of g10 6.26, exact 0.06 (0.20-0.25) | Not a failure: the exact arm's best case |
| Registration between the two groups after assembly | Every pair registered | 8 pairs, 96 tiles refused by the 1 px limit in the exact arm (15 in the nominal arm, groups 0-9) | **The cause** |
| Non-rigid motion inside a group | Members are the same picture | g12 member 1 blurred (leave-one-out transfer 0.87 on vertical detail, every tile); g00 a softer plane | Real, small, explains the remainder |

### The cause: the score's 1 px registration limit (MEASURED, and a causal placebo)

- The exact arm's shift for a pair differs from the nominal arm's by the difference of the two groups'
  mean member residual: regression of `shift_a - shift_c` on `rbar_i - rbar_j` over 1890 tile pairs has
  slope -0.97 (y) and -0.89 (x) with residual 0.015 px and 0.012 px rms, against a 0.31 px rms
  difference to explain (`shifts_an.py`, `results/shifts.json`). The nominal plane sits at member 1's
  frame moved by the mean residual; the exact plane sits at member 1's frame.
- The eight pairs and their median exact-arm shifts: (0,5) -1.34 px, (0,7) -1.10, (0,8) -1.40,
  (0,9) -1.06, (2,5) -1.00, (2,8) -1.06, (10,16) +1.12, (26,29) -1.02 (y). Scored unregistered they read
  250 to 660 in the 0.15-0.20 ring; registered, 1.04 to 1.84.
- The nominal arm had its own refused pairs, (0,7) one tile and (0,8) all 14 tiles, which is why the
  research record had "groups 0 to 9 read 3 to 13 times in the nominal arm as well". Lifted, groups 0-9
  read 1.12 / 1.37 / 1.52 / 1.37 / 1.25 in the nominal arm, not 9.8 / 13.2. The settling after the focus
  move is real but small; the large number was the same limit.
- Causal placebo on planted data (`placebo.py`, case `drift`): ten planted groups whose whole scene
  drifts by -0.75 to +0.75 px in y between groups (six pairs differ by more than 1 px). Exact arm, green,
  all pairs: 98 / 176 / 141 / 65 / 19 with the 1 px limit, 0.98 / 0.99 / 0.99 / 0.95 / 0.95 without;
  on the six drifting pairs 728 / 1318 / 1046 / 474 / 133 against 1.03 / 1.03 / 1.02 / 0.95 / 0.95. Red
  the same (77 / 72 / 41 / 15 / 4.7 against 0.92). The prototype's plant passed only because its planted
  groups did not drift. MEASURED.
- The fixed score still fails what it should fail (control): unbounded, the nominal arm still reads
  1.42 / 3.03 / 3.42 / 2.73 / 1.99 on the planted drift series and g10's nominal excess is still 6.26
  at 0.20-0.25 on real data. Position errors given to the exact arm still raise it (below). A rigid
  shift between planes is what stack alignment removes, so registering it away hides nothing an
  assembly is responsible for.

### What remains after the fix (MEASURED)

Pair by pair, green, unbounded registration (`bar.py --use free`): exact median 1.03 / 1.08 / 1.12 /
1.09 / 1.05, nominal 1.07 / 1.28 / 1.36 / 1.26 / 1.19; exact over nominal at most 1.11 / 1.22 / 1.22 /
1.20 / 1.10. Red: exact over nominal at most 1.012 / 1.003 / 0.994 / 0.988 / 0.978, so red is no worse
than nominal on every pair. In green, exact reads above nominal by more than 0.1 (in any ring) on 7
pairs: five with g00, (12, 19) and (1, 3); by more than 0.05 on 10. Per-group excess (`pergroup.py`, 0.20-0.25 cycles/px):

| Group | Nominal | Exact | Why |
| --- | --- | --- | --- |
| g00 | +0.63 | +0.93 | a softer plane: first group after the focus move |
| g12 | +0.07 | +0.29 | member 1 blurred during its exposure |
| g10 | +6.26 | +0.06 | member 3 a whole photosite off; exact places it |
| g29 | +1.58 | +0.29 | all members 0.7 px late in y |
| g21 | +0.67 | +0.16 | |
| others | -0.07 to +0.52 | -0.02 to +0.22 | |

Two instruments say what g00 and g12 are:

- **Plane transfer** (`planemtf.py`): each plane against the mean of groups 20-29's exact planes. In the
  exact arm groups 1 to 9 are 6 to 13 % sharper at 0.30-0.35 cycles/px than the reference; g00 is not
  (1.00 vertical, 0.975 horizontal). g12 is 0.906 on vertical detail where its block reads 0.98 to 1.02.
  In the nominal arm the healthy groups are themselves softened by misplacement (g10 0.57, g29 0.80,
  g21 0.86 on vertical detail), so g00 and g12 stand out less. MEASURED.
- **Planted counterparts** (`placebo.py`). One member of a planted group blurred by a 1.4 px box in y (as
  g12's member 1): the exact arm's pairs with that group read 1.00 / 1.28 / 1.34 / 1.20 / 1.05 in green
  against 0.92 elsewhere, and red barely moves (0.91 / 0.94 / 0.95 / 0.92 / 0.95). Real g12 shows the
  same split: green excess 0.29, red 0.01. One planted group defocused as a whole (Gaussian 0.6 px, a
  stronger softening than g00's): pairs with it read 49 / 66 at 0.15-0.25 in the exact arm against 38 /
  53 in the nominal arm, on a plant where the exact arm is otherwise right (0.92). A softer plane reads
  more against sharp planes than against planes the nominal assembly has softened. MEASURED.
- **Leave one member out** (`member_loo.py`): green aliases solved from three members predict the
  fourth. Control: planted members read 0.997 to 1.001; a member blurred by a 1 px box in y reads 0.935 on
  vertical detail at 0.18-0.23 cycles/px and the others 1.02. Real g12: member 1 reads 0.84 to 0.90 on
  vertical detail on every one of five tiles checked (about a 1.4 px move inside its 3.2 s exposure),
  the other members 1.01 to 1.06. g00 shows no single blurred member; its whole plane is softer, which
  fits a lens still settling after the move (ARGUED). MEASURED except where marked.
- **Sharpness-matched score** (`pairs.py --match 1`): a plane-level anisotropic Gaussian transfer, fitted
  per pair and tile and applied to the sharper plane, with the noise prediction carried through it.
  Exact over nominal at most 1.021 / 1.022 / 1.019 / 1.022 / 1.009 in green and 1.003 / 0.997 / 0.994 /
  0.988 / 0.977 in red; no pair beyond its scatter. g00's exact excess falls from 0.93 to 0.05 and g12's
  from 0.29 to 0.02. How it can be fooled: in green the nominal arm's misplacement is itself mostly a
  softening, and the match absorbs it (g10's nominal excess falls from 6.26 to 0.04). So the matched
  score cannot judge the nominal arm in green; it only shows that what the exact arm still carries is a
  whole-plane sharpness difference, not an assembly error. In red the match leaves the nominal arm's
  aliasing (g10 0.45, g29 0.38 at 0.30-0.35).

Is it the model? A green consistency test (`consistency.py`) checks whether eight lattices fit four
aliases within noise. Controls: model 1.01 to 1.02; a position 0.1 off 1.17 to 1.30; 0.03 off 1.02 to
1.03; a 1 px blur only 1.02 to 1.07 (weak). On real groups it reads 1.06 to 1.34 in the upper rings
with no group standing out, and 1.2 to 1.5 in the lowest lattice ring on flat tiles as well. So the
test is weak against blur and has an unexplained low-frequency floor; it was not used as a gate.

## The bar, stated

"On every pair of the series the exact arm reads no worse than the nominal arm."

- Red: **passes** on every pair with the score fixed (largest exact over nominal 1.012, inside scatter).
- Green, sharpness differences counted: **fails** on 7 of 135 pairs by more than 0.1 (five with g00,
  (12, 19), (1, 3)), by up to 1.22 times, for differences of sharpness between planes that the nominal assembly hides by blurring the other planes. Not an
  estimator failure: the exact arm's planes are sharper and as noisy (flat-tile noise of exact over
  nominal 1.006 / 1.006 / 1.007 / 1.018 / 1.012, as the estimator predicts).
- Green, sharpness matched: **passes** on every pair, within 2.2 %.
- Planted data: still passes (exact 0.92 to 0.99 against 1.4 to 3.4 for nominal on the drift plant).

The bar as written cannot be met by any assembly that keeps sharpness, on a series where one plane is
genuinely softer. The decision whether that reading is acceptable belongs to the root.

## Position accuracy (MEASURED)

Planted (`placebo.py`, case `poserr`): the exact arm given positions with Gaussian errors per member and
axis. Registered reading, all 45 pairs:

| Error, photosite rms | Green | Red |
| --- | --- | --- |
| 0 | 0.93 / 0.91 / 0.92 / 0.92 / 0.92 | 0.92 / 0.91 / 0.91 / 0.91 / 0.91 |
| 0.005 | 0.94 / 0.93 / 0.93 / 0.93 / 0.92 | 0.92 / 0.93 / 0.91 / 0.92 / 0.92 |
| 0.01 | 0.95 / 0.96 / 0.95 / 0.94 / 0.93 | 0.91 / 0.92 / 0.91 / 0.92 / 0.92 |
| 0.02 | 0.95 / 0.97 / 0.95 / 0.95 / 0.95 | 0.91 / 0.91 / 0.91 / 0.92 / 0.92 |
| 0.05 | 0.95 / 0.97 / 0.97 / 0.95 / 0.94 | 0.93 / 0.92 / 0.93 / 0.95 / 0.96 |
| 0.1 | 0.95 / 0.98 / 1.01 / 1.06 / 1.06 | 0.94 / 0.95 / 0.99 / 1.05 / 1.12 |

So 0.05 photosite costs 3 to 5 % of a noise power at the top rings and 0.1 costs 14 to 20 %, still under
the nominal arm on the same plant (green 1.39 / 3.01 / 3.34 / 2.71 / 1.90; red 0.98 / 1.10 / 1.19 / 1.35 /
1.66). The specification's acceptance spread of 0.05 is adequate; 0.1 is the edge.

Real groups (`kernel.py assemble ... --positions`): one position per group is enough on this series.
The kernel `prior@0.01`, R 3.5, given `memberstack.py`'s whole-frame medians for every tile (0.028 / 0.023
photosite rms from the model fit, largest 0.07), reads green 1.03 / 1.09 / 1.12 / 1.08 / 1.04 and red
0.99 / 1.01 / 1.02 / 1.02 / 1.01, against 1.03 / 1.09 / 1.12 / 1.09 / 1.05 and 0.98 / 1.00 / 1.00 / 1.01 /
0.99 with per-tile fitted positions; no pair worse than nominal beyond scatter. The median of the
per-tile fits as one group position gives the same (green 1.03 / 1.08 / 1.11 / 1.08 / 1.04).

The model fit (`fitpos.py`): solve the green aliases at trial positions and minimise the residual of the
eight lattices; no binning. Planted: 0.0017 / 0.0014 photosite rms (largest 0.006), against 0.007 for
the binned phase correlation, and 0.0018 with a member blurred by 1 px. On real tiles it agrees with the
binned refinement within 0.005 at the median.

## The kernel form the engine will build (MEASURED)

`kernel.py` builds the specification's design, `w = inv(C + s2 I) c` with `sum(w) = 1` (ordinary
kriging, so the level passes unchanged), `C[i, j] = k(p_i - p_j)`, `c[i] = k(p_i - q)`, over every sample
of the colour (every member, every site) within R photosites of the output photosite q. Four kernels per
group and colour (one per output parity), applied on the period-two lattices. k is the radial
autocorrelation of a prior spectrum with nothing above 0.47 cycles/px, tabulated by a Hankel transform.
Three priors were tried: `flat` (a jinc; s2 = 1e-4), `prior` (the prototype's prior shape, signal over one
plane's noise falling from 5000 at 0.05 to 1 at 0.47 cycles/px; s2 = 1, the Wiener choice), and
`prior@0.01` (the same shape, s2 = 0.01).

Planted data (`kernel.py plant`, ten groups at real fitted positions including g10 and g29; rings as
above; "noise" is flat-tile noise over the nominal assembly's in the same ring):

| Design | Taps red / green | Registered, green | Registered, red | Noise-free error over signal, red, 0.30-0.35 | Noise, red | Noise, green |
| --- | --- | --- | --- | --- | --- | --- |
| nominal | 1 / 2 | 1.39 / 3.01 / 3.34 / 2.71 / 1.90 | 0.98 / 1.10 / 1.19 / 1.35 / 1.66 | 0.41 | 1 | 1 |
| Fourier prototype | all | 0.91 / 0.92 / 0.91 / 0.92 / 0.93 | 0.90 / 0.91 / 0.91 / 0.91 / 0.92 | 8.8e-4 | 1.05-1.09 | 1.00-1.02 |
| flat, R 2.5 | 21 / 42 | 0.92-0.95 | 0.95-1.00 | 6.6e-3 | 1.09-1.36 | 1.18-1.53 |
| flat, R 5.0 | 81 / 162 | 0.91-0.93 | 0.91-0.92 | 7.5e-4 | 1.25-1.30 | 1.02-1.13 |
| prior, R 2.5 | 21 / 42 | 0.92-0.95 | 0.91-0.92 | 4.9e-3 | 0.99-1.10 | 0.99-1.04 |
| prior, R 3.5 | 37 / 74 | 0.91-0.94 | 0.91-0.92 | 3.0e-3 | 1.01-1.11 | 1.00-1.03 |
| prior@0.01, R 2.5 | 21 / 42 | 0.91-0.92 | 0.91-0.92 | 6.1e-4 | 1.08-1.23 | 1.10-1.18 |
| prior@0.01, R 3.5 | 37 / 74 | 0.91-0.93 | 0.91-0.92 | 1.1e-4 | 1.12-1.27 | 1.03-1.12 |

(The first-order correction leaves 3e-2 to 1.3e-1 of the signal power at 0.30-0.35; the research
plant.) Every design removes the planted excess. They differ in noise and in what they do at the nominal
places, where the frequency response of the design is (rings, then 0.35-0.42 and 0.42-0.47):

| Design, R 3.5, red | Transfer at the nominal places | Noise over nominal, whole band |
| --- | --- | --- |
| prior (s2 = 1) | 0.995 / 1.000 / 1.006 / 0.995 / 0.946 / 0.817 / 0.644 | 0.59 |
| prior@0.1 | 1.000 / 0.999 / 1.000 / 1.001 / 0.997 / 0.971 / 0.909 | 0.78 |
| prior@0.01 | 1.000 / 1.000 / 1.000 / 1.000 / 1.001 / 0.996 / 0.976 | 0.89 |
| flat (s2 = 1e-4) | 1.000 in every ring | 0.99 |

The whole-band noise under 1 is the corners of the Nyquist square above 0.47 cycles/px, which every
design with the cut removes. `prior` with s2 = 1 is a Wiener filter: it softens a perfect group above
0.30 cycles/px, which is the fold's and the restoration's business, not the assembly's.

Real pairs (`pairs.py`, unbounded registration, 135 pairs; exact over nominal, largest over pairs):

| Arm | Green median | Green, largest over nominal | Red median | Red, largest over nominal | Pairs worse beyond scatter |
| --- | --- | --- | --- | --- | --- |
| Fourier prototype (c) | 1.03 / 1.08 / 1.12 / 1.09 / 1.05 | 1.11 / 1.22 / 1.22 / 1.20 / 1.10 | 0.99 / 1.01 / 1.00 / 1.01 / 1.00 | 1.012 / 1.003 / 0.994 / 0.988 / 0.978 | 0 |
| prior, R 3.5 | 1.03 / 1.09 / 1.12 / 1.09 / 1.04 | 1.16 / 1.19 / 1.18 / 1.22 / 1.14 | 0.99 / 1.01 / 1.01 / 1.01 / 1.00 | 1.016 / 1.002 / 0.996 / 0.991 / 0.977 | 0 |
| prior@0.01, R 3.5 | 1.03 / 1.09 / 1.12 / 1.09 / 1.05 | 1.11 / 1.23 / 1.23 / 1.21 / 1.10 | 0.98 / 1.00 / 1.00 / 1.01 / 0.99 | 1.030 / 1.007 / 0.996 / 0.992 / 0.979 | 0 |
| prior@0.01, R 2.5 | 1.04 / 1.09 / 1.11 / 1.09 / 1.05 | 1.09 / 1.18 / 1.19 / 1.22 / 1.13 | 0.99 / 1.01 / 1.00 / 1.01 / 1.00 | 1.029 / 1.006 / 0.996 / 0.992 / 0.980 | 0 |
| flat, R 2.5 | 1.05 / 1.12 / 1.15 / 1.13 / 1.05 | 1.21 / 1.31 / 1.40 / 1.42 / 1.38 | 1.03 / 1.03 / 1.04 / 1.03 / 1.01 | 1.117 / 1.037 / 1.098 / 1.050 / 0.992 | 8 (green) |
| nominal (a) | 1.07 / 1.28 / 1.36 / 1.26 / 1.19 | | 1.00 / 1.05 / 1.10 / 1.15 / 1.25 | | |

So a finite kernel designed from the positions reproduces the Fourier prototype on real pairs, with the
prior's falling spectrum as its regulariser. The flat prior passes the plant and fails on real data: 8
green pairs worse than nominal beyond scatter (seven with g18 or g26, and (1, 3)), and red 3 % noisier at the lowest
ring. Its noise gain is several times more sensitive to small position changes (a green sample that
lands near another is trusted alone), so it is the wrong regulariser for real members. MEASURED.

Near a singular parity the small s2 is not enough. A red member 0.1 photosite from another's parity:
noise gain per output parity 0.54 / 0.97 / 0.97 / **24** with s2 = 0.01, 0.49 / 0.91 / 0.91 / 2.2 with
0.1, 0.44 / 0.83 / 0.83 / 1.5 with 0.3, 0.37 / 0.69 / 0.69 / 1.06 with 1. Exactly on the parity
(singular for the bound) s2 = 0.01 gives 1.78 at the missing parity: the prior fills it. No group of
`stillD` comes near (largest red bound 2.35, g29; kernel gains there 0.91 / 1.18 / 3.09 / 0.92).
DERIVED from the design.

## The corrected prototype

- The score: `scorefix.py` (in memory) and `pairs.py` (files) register a pair with whatever rigid shift
  the phase correlation finds; no 1 px limit. Pair readings are stored per pair, so a class aggregate can
  be checked for one dominating pair. Optional `--match 1` for the sharpness-matched reading.
- The estimator: the research prototype's Fourier arm (c) needed no change. Its spatial form for the
  engine is `kernel.py` (`prior@0.01`, R 2.5 or 3.5).
- Positions: `fitpos.py` (model fit) or the research `ea.refine`; on this series `memberstack.py`'s
  whole-frame positions do as well.
- Diagnostics that were useful and are cheap: `member_loo.py` (is a member the same picture?),
  `planemtf.py` (is a plane softer than its neighbours?), `pergroup.py` (which group carries an excess).

## What the engine lane (p4b) needs

1. **Kernel form.** `w = inv(C + s2 I) c` with the constraint `sum(w) = 1` (ordinary kriging; solve the
   bordered system). `k(r) = 2 pi * integral over rho from 0 to 0.47 of S(rho) J0(2 pi rho r) rho drho`,
   with S the prototype's prior shape (`PRIOR_F`, `PRIOR_S` in `rig/exactassembly.py`: log-interpolated
   signal over one sample's noise, 1e5 at 0, 5000 at 0.05, 1858, 793, 539, 183, 44, 10, 3, 1 at 0.47
   cycles/px; zero above). Tabulate k once (it is the same for every group). **s2 = 0.01** in those
   units. Not s2 = 1: that is a Wiener filter that softens a perfect group (transfer 0.95 at 0.30-0.35 and
   0.64 at 0.42-0.47). Not a flat spectrum: it passes the plant and fails on real pairs.
2. **Support.** Every sample of the colour within R photosites of the output site, over all four
   members. R = 2.5: 21 to 22 red and 41 to 43 green taps; R = 3.5: 37 to 42 red, 74 to 81 green. Planted
   noise-free error over signal at 0.30-0.35 cycles/px, red: 6.1e-4 (R 2.5), 1.1e-4 (R 3.5), 2.0e-5
   (R 5.0); green 8.5e-6, 6.6e-6, 1.9e-6. Real pairs: R 2.5 and R 3.5 read the same. The specification's
   rule (smallest support within 5 % of the largest's predicted error) would pick R 5 by predicted
   error; I recommend fixing R 2.5 for red and blue and R 2.5 for green unless rule 51's timings allow
   3.5, and keeping the 5 % rule only as a report. The per-tap cost is a gather of one lattice sample.
3. **At the nominal places.** With s2 = 0.01 the design is not one tap: it removes what lies above 0.47
   cycles/px (noise over nominal 0.89 red, 0.93 green over the whole band, transfer 1.000 to 0.35 and
   0.996 at 0.35-0.42). The specification's control "returns the identity and a noise gain of 1.000"
   holds only within the band. If byte-identity of perfect groups matters, use the nominal assembly when
   every member is within a tolerance of its place (say 0.02 photosite) and the kernel otherwise. That
   is a decision for the root (below).
4. **Near a singular parity** raise s2 for that group and colour until every output parity's noise gain
   (sum of squared weights, over the nominal's: 1 for red and blue, 0.5 for green) is at most 2.
   Exactly singular: s2 = 0.01 already fills the parity (1.78). 0.1 photosite from singular: 24 at
   s2 = 0.01, 2.2 at 0.1, 1.5 at 0.3. Report the group and the s2 used; send the noise gain to the
   fold (specification step 4). No group of `stillD` needed it.
5. **Positions.** One position per member per group (median over windows, as step 2 specifies) is
   enough here. Accuracy: 0.05 photosite rms costs 3 to 5 % of noise power at the top rings, 0.1 costs
   14 to 20 %. Keep the step 2 spread limit of 0.05.
6. **The planted control, with numbers** (`kernel.py plant`, ten real position sets including a member a
   whole photosite off (g10) and one at bound 2.35 (g29); 6 textured, 12 flat tiles; model noise):
   - nominal places: transfer at least 0.999 in every ring to 0.35 cycles/px and 0.995 to 0.42 (R 2.5
     and 3.5, red and green);
   - registered pair reading of the exact assembly 0.91 to 0.93 in every ring, both colours (nominal
     assembly on the same plant: green 1.39 / 3.01 / 3.34 / 2.71 / 1.90, red 0.98 / 1.10 / 1.19 / 1.35 /
     1.66);
   - noise-free error over signal at most 1.1e-3 in red and 1.6e-5 in green at 0.30-0.35 (R 2.5, largest
     over the ten groups); first order leaves 3e-2 to 1.3e-1;
   - flat-tile noise over nominal within 3 % of the design's predicted gain (the prototype held 1 to 2 %);
   - a planted drift of up to 1.5 px between groups must not change the reading (0.95 to 0.99 for the
     Fourier prototype here; the kernel was not run on the drift plant);
   - the same group against itself reads 0.
7. **When to fall back, and to what.**
   - Positions not measured (step 2 spread over 0.05, or no windows): today's path.
   - A member not the same picture as the others (a blurred member: g12 here). The exact assembly is
     still better than nominal on such a group in red and no worse in green on its own plane; it is the
     difference to other planes that grows. No fallback is needed for correctness. If one is wanted, a
     leave-one-out transfer under about 0.9 at 0.18-0.23 cycles/px on vertical or horizontal detail
     marks the member; this is ARGUED and was not built as a gate.
   - Red or blue noise gain over 2 after raising s2: specification step 5 (the prior fills; report it).
8. **What the engine must not take from the prototype's score.** Any instrument that registers two
   planes must not refuse shifts over 1 px. Stack alignment can leave planes more than 1 px apart, and
   an exact assembly puts each plane at member 1, not at the members' mean, so its planes move further
   between groups than a nominal assembly's.

## Acceptance lines of P4 touched by this lane

Specification step 8: "for every group and tile, the positions the exact arm used against
`memberstack.py`'s, and the arm's reading group by group". Done (`results/positions.json`,
`results/pairs-summary.txt` per group).

| Line | Result |
| --- | --- |
| Cause of the prototype's failure found, with a control | Pass: the score's 1 px registration limit; causal placebo on planted drift; shift regression residual 0.015 px |
| Exact arm no worse than nominal on every pair of the repeat series | Red: pass. Green: fail on 7 pairs by more than 0.1 (up to 1.22 times) as scored; pass on every pair (within 2.2 %) with plane sharpness matched. Cause of the remainder: plane sharpness differences (g00, g12), shown on planted data. Root decision |
| Planted data still passes | Pass: 0.91 to 0.99 for every exact arm and kernel design with the prior shape |
| Design at the nominal places: identity, noise gain 1.000 | Pass within 0.47 cycles/px for `prior@0.01` (transfer 1.000 to 0.35); not one tap and whole-band noise 0.89. Fail for `prior` (s2 = 1) |
| Planted scene recovered with the bound's noise and no excess | Pass for excess. Noise: `prior@0.01` 1.08 to 1.27 over nominal in red where the Fourier prototype holds 1.05 to 1.09; the bound's alias-averaged figure for these groups is up to 2.35. Not compared ring by ring with the bound |
| Same group rendered twice reads 0 | Pass (research plant; kernel is deterministic) |
| Flat tiles predict flat tiles within 3 % | Pass: flat control 0.98 to 1.02 in every planted arm (`ea.score_arm`); 1.01 to 1.03 on the real flat tiles (research run) |
| Window set on the dark ground refused | Not run here (step 2 belongs to `p4a`) |
| Engine acceptance on `stillD`, the 1 s stack, the equal-time pair, the 2 s product stack, off-is-identical, rule 51 | Not run: engine work is `p4b` |

## Not done, and risks

- One series, one focus position, 14 textured tiles. The 1 s dense stack and the product stacks were not
  run through the prototype. Groups past a singular parity do not occur in `stillD`; that path is tested
  only on constructed positions.
- The sharpness-matched score cannot judge the nominal arm in green (it absorbs misplacement). It is used
  only to say what kind of difference the exact arm still carries.
- g00's softness is ARGUED to be the lens settling after the 33,000-unit move; not separated from other
  causes. g12's blurred member is MEASURED; why member 1 moved during its exposure is not known.
- The green consistency test has an unexplained floor of 1.2 to 1.5 in the lowest lattice ring on flat
  tiles; it was not used for any conclusion.
- The research plant draws its truth from one real tile set and obeys the model; the blur and drift
  cases are mine and are simple (a box in y, a Gaussian, a rigid drift).
- No engine code, no Rust, no GPU, no switches: nothing reaches the engine, so off-is-identical does not
  apply.
- Kernel `kf50` was stopped unfinished by me; it is not cited.

## Decisions for the root

1. **The bar.** As written ("no worse than nominal on every pair") it fails in green on 7 of 135 pairs by
   up to 1.22 times, because the exact assembly keeps a softer plane (g00) and a plane with a blurred
   member (g12) as they are, while the nominal assembly softens their neighbours. Is the matched reading
   (passes within 2.2 %) plus red (passes as scored) the bar for `p4b`, or must the engine handle a
   blurred member?
2. **Nominal groups.** Kernel everywhere (whole-band noise 0.89 of today's for a perfect group, transfer
   1.000 to 0.35 cycles/px, changes today's bytes for every group in `exact` mode), or nominal assembly
   below a position tolerance and the kernel above it.
3. **s2.** The specification says s2 from the injected noise model, which is the Wiener choice (s2 = 1
   here); it softens perfect groups above 0.30 cycles/px. I recommend s2 = 0.01 in the prior's units, a
   change to the specification's wording.
