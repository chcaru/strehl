# Review of qh-compute (quality hunt, 2026-12-18)

Independent review of lane `qh-compute` at b26f5b6cc. Worktree `C:\strehl-scratch\impl\wt\qh-review-compute`,
branch `impl/qh-review-compute`. Scratch `C:\strehl-scratch\impl\qh-review-compute\`. Evidence under
[qh-compute/](qh-compute/) (`scripts`, `results`, `crops`, `owner-pairs`). Labels: MEASURED, VERIFIED, DERIVED,
ARGUED, UNVERIFIED. Every number below is the reviewer's own unless it says "lane".

Inputs: the lane's kept masters `prod-def`, `prod-off`, `cu-def`, `cu-off` (read only); the night 11 repeat set
`caps\night11\C\stack-1797596038605-115392` (16 four-shot groups at 60 680, 8 s) and
`stack-1797596621248-115392` (8 groups, 1 s); one mid-focus owner stack, `D:\StrehlCaptures\stack-1796648455445-2293`
(butterfly, planes 47 to 49, frames 381 to 400). RAWs were restored one at a time into scratch with a build of
this repository's `strehl-raw-archive` (`cargo build --locked --release -p strehl-raw-codec`, scratch target),
decoded with rawpy (`raw_image_visible` copied inside the context), cropped, and the restored file deleted.
Renders: the round's reference build `strehl 0.1.0-alpha.6 (desktop-ba170de2daa14c26)`, the lane's driver with
this review's paths and tonight's limits (`qh-compute/scripts/render.py`), `STREHL_READ_AHEAD_MB=2048`.

## Verdicts

| Item | Lane | Verdict | Reviewer's numbers |
| --- | --- | --- | --- |
| 02 level rise | green +2.2 % (scarab), +2.9 % (close-up) on rich tiles; a correction keeps detail | **confirmed** (defect, cause), **lowered** (where it shows, the prototype, the size) | strongest tiles: tile mean G 1.034 / 1.039, pixel median 0.959 / 0.962, light added not moved; prototype moves unrestored dark gradients by up to 12 codes |
| 01 past-band content | noise doubled past the band; a kernel-side stopband removes it | **lowered**: safe and invisible, but the cause is mislabelled and the proposed fix would not work | past-cutoff amplitude on rich tiles: engine 1.77, square-root emulation 2.30, linear 0.001, emulation on input low-passed at 0.40 still 2.32 |
| 03 local restoration | -32 % fine-band noise power at equal signal, invisible | **confirmed** on the numbers, low worth | design-on-own-mean bias: none on bright, +2 to 3 % in power on faint; today and local not told apart (lane crops) |
| N1 sixteen-shot, super-resolution | nothing at the close-up; 1 to 7 % at mid focus | **confirmed** by an independent estimator | close-up single RAWs: no green signal past 0.43 (S/N per RAW within +-0.025 to 0.50); mid focus: green signal to 0.50 |
| N2 reduced resolution | 18 to 23 % of pixels at most | **confirmed** (arithmetic; band end agrees) | green ends 0.42 to 0.43 at the close-up |
| N3 noise gate | withholds only classes with no signal above 0.15, except middle (2 %) | **lowered** | faint tiles (8 %) hold S/N 0.88 per half-stack at 0.15-0.30, about 1.8 for the full stack |
| N4 past-band meter | tracks the level, not the scale | **not checked** | |
| Repeat-set check (new) | | averaging 6 groups against 2 through the engine | noise power 0.34 to 0.48 (ideal 0.33); green 0.30-0.40 signal 0.35 to 0.43 of the 2-group pair's |
| Leads 2, 3, 6 by known ground | closed | **fair reading** | qh-ground rows 165, 166, 175, 269 say the same |

## qh-compute-02: the square-root domain adds light to textured areas

**What was rebuilt.** `qh-compute/scripts/level_review.py`, 128 px tiles over the whole frame (not the lane's 256
px tiles or classes), classed by how strongly the restoration acted (rms of the high-passed change over the tile
mean), per channel: the tile mean (its total light), the pixel median, the square-root-domain mean, and the
identity `mean(x) + o = E[r]^2 + Var(r)`, `r = sqrt(x + o)`, which splits a level change into "the root's mean
moved" and "the root's variance grew". MEASURED, `results/level-review-prod.json`, `-cu.json`.

| Stack, strongest class | tiles | tile mean R / G / B | pixel median R / G / B | root mean G | G change: total = variance part + root-mean part | G/R |
| --- | --- | --- | --- | --- | --- | --- |
| scarab head (prod) | 203 | 0.991 / 1.034 / 0.999 | 0.982 / 0.959 / 0.922 | 1.003 | 0.034 = 0.027 + 0.006 | +4.2 % |
| weevil close-up (cu) | 420 | 1.028 / 1.039 / 1.010 | 0.946 / 0.962 / 0.984 | 1.002 | 0.039 = 0.038 + 0.002 | +0.5 % |

- Mean against median. The pixel median falls (0.96) while the tile mean rises (1.034 to 1.039). A restoration
  that only moved energy within a tile would leave the mean at 1.000; this one does not. The challenge "a
  sharpening moves the median, not the mean" is refuted for this engine: the mean moves.
- Added, not moved. Total light, restored over unrestored, green: acting tiles 1.029 (scarab) and 1.038
  (close-up); the ring of tiles two deep around them 1.0012 and 1.0034; the whole frame 1.0012 and 1.0095. If the
  light came from the neighbours the ring would fall. It does not.
- The root's mean is kept to 0.2 to 0.3 % and its variance carries 80 to 97 % of the rise: the signature of a
  unit-DC filter in the square-root domain.
- Synthetic texture of known mean (`scripts/root_domain.py`, `scripts/root_target.py`, MEASURED on a plant): a
  log-normal texture through a diffraction transfer at 0.44, restored with the engine's design rule (target
  Gaussian 0.70 px, cap 8, taper to zero at 0.46). Linear arm: mean 1.0000 exactly. Square-root arm: +0.12, +0.56,
  +1.45 % at contrast 0.3, 0.6, 1.0 (+0.29 to +2.42 % against the design target at 0.5 to 1.5). Against the
  design target, by tone, the square-root arm is too bright in every tone (dark +0.14 to +1.24 codes, bright +0.19
  to +1.38 at a plain sRGB tone); the lane's correction returns all three tones to within 0.3 codes. So the rise
  is an error against what the restoration is designed to deliver, not a matter of taste.
- Colour. On the scarab red falls (0.991) and blue's root mean falls (0.979) while green rises: G/R +4.2 % on
  the strongest tiles (lane +2.6 % on its 87). On the close-up red and green rise together (G/R +0.5 %). Red and
  blue are moved by another stage; the lane's "not shown" stands.

**Where it shows.** The lane says the scales are "a little less bright after the correction". In display codes
the change lands mostly on the dark gaps between scales. Lane's correction, rebuilt with the lane's own code
(`scripts/correction_region.py`), render tone points, sRGB:

| Region (origin x, y; 384 px) | darkest quarter, G codes | middle half | brightest quarter | glint samples |
| --- | --- | --- | --- | --- |
| close-up scales (1700, 1500) | -6.5 mean (1st percentile -21.7) | -1.5 | -0.2 | blue +10.7 |
| scarab head (7350, 2600) | -3.6 | -1.8 | -1.4 | |

The glints of the close-up region change in blue (+11 % at glint samples): "glints unchanged in colour" holds
only in green.

**The prototype touches what the engine left alone.** It applies the rich tiles' delivered response, which lifts
0.01 to 0.05 cycles/px by 3 to 11 %, to gated samples as well. On regions where today equals the unrestored
master (the gate held), the prototype still moves them (`scripts/native_pairs.py`, `crops/cu-native-pairs.json`):

| Close-up region (x, y) | today vs unrestored, G mean abs codes | prototype vs today, G mean / 99th percentile |
| --- | --- | --- |
| smooth dark gradient beside the leg (1900, 2100) | 0.01 | 1.68 / 12.0 |
| darkest body stripe (5600, 5600) | 0.00 | 0.37 / 1.9 |
| dark joint (200, 3500) | 1.38 | 1.44 / 5.4 |

So the lane's on-screen figures (Web size: -0.53 codes on average, 1st percentile -4.3, on the scarab) may hold
some of the prototype's own error as well as the restoration's bias (ARGUED; the scarab's gated areas were not
read apart, and on the scarab the gated and ungated corrections differ little, darkest quarter -3.6 against -3.2
codes). The lane's engine proposal names the remedy (weight by the gate);
the prototype did not apply it. A stand-in weight (`scripts/owner_pair.py`: where the engine changed the pixel as
much as the linear reference would, 1; where it left it, 0) leaves the dark gradient alone (-0.02 codes) and gives,
on texture, green -1.3 to -2.0 codes on average, darkest quarter -1.9 to -3.2, 1st percentile -5.5 to -7.3; red
+0.4 and blue +0.2 on the scarab.

**What I saw.** Scarab head, today against the level kept (gate-weighted), same transform: the right panel is a
touch less vivid green over the textured head. Side by side I can just see it; alone I could not say which is
which. Close-up scales: I could not reliably tell them apart; at most the gaps between scales look a hair deeper.
The lane's prototype panel of the dark gradient beside the leg (`crops/cu-today-stopband-level-x1900-y2100-384px.png`,
third panel) is visibly darker next to the blob: that is the prototype's fault, not a gain.

**Owner pair.** `qh-compute/owner-pairs/entry02-today-left-levelkept-right-x7350-y2600-384px.png`: scarab head,
master origin (7350, 2600), 384 px, transform `(v - 0.0001) / (0.39387 - 0.0001)`, clipped, sRGB (the render's
tone points). Caption: "Left today, right with the light the restoration adds on texture taken back; the head is a
touch less green on the right, nothing else changes." Controls beside it: the close-up scales (x1700 y1500, x2400
y4800) and the dark gradient (x1900 y2100, unchanged by design).

**Known ground missed.** qh-ground row 238 and S2 A16, "spectra measured on linear data, filter applied on its
square root: across a 10:1 edge the same kernel sharpens the dark side more" (proposed, never built, ARGUED), are
the same root cause. The lane says none was found. The level is new; the domain mismatch is not.

**Verdict.** Confirmed: the restoration adds 2 to 4 % of green light to textured in-focus areas (more on the
strongest), and the square-root domain is the cause in green (lane's emulation and dose response, the reviewer's
variance split, a plant of known mean). Lowered: on screen it is a slight deepening of dark gaps between scales and
a slight loss of green saturation on the scarab, at the edge of visibility side by side; the lane's prototype must
not be used as the measure of the fix (it moves gated dark gradients by up to 12 codes). The cleaner fix is the
lane's idea 8, restoring in the linear domain, which also removes entry 01's content (below).

## qh-compute-01: what lies past the cutoff on textured tiles is made by the squaring

- MEASURED (`scripts/root_domain.py` part B, 84 of the lane's rich scarab tiles, a kernel built to the engine's
  rule with zero gain past 0.46): amplitude in 0.47-0.55 cycles/px over the unrestored tile's: engine 1.77;
  square-root emulation 2.30 (tile-by-tile correlation with the engine 0.961); the same kernel applied linearly
  0.001; the square-root emulation run on the input low-passed at 0.40 (its noise past 0.40 removed) 2.32.
- So the content past the cutoff is not the unrestored noise kept and doubled. The kernel removes that. The
  squaring back, `(y + s)^2`, makes new content from the restored in-band picture (sum frequencies of the texture,
  and on rich tiles mostly signal times signal). It is a distortion product of the same mechanism as entry 02.
- Consequence for the fix. The lane proposes to multiply the kernel's own response by a raised cosine at the data
  band end "with no extra pass". The kernel is already zero past 0.46; the content is created after it. A kernel
  change cannot remove it. Only a filter after the squaring (the lane's prototype filtered the finished master,
  which is why its controls passed) or a linear-domain restoration does.
- Safety and visibility stand. Stopband on the close-up (`crops/cu-native-pairs.json`), mean absolute change in
  codes R / G / B: darkest stripe 0.13 / 0.10 / 0.05, dark joint 0.22 / 0.10 / 0.03, smooth gradient 0.10 / 0.09 /
  0.04, rich pronotum 0.76 / 0.22 / 0.07 (99th percentile in red 8.6). I could not tell today from the stopband
  panel on any of the five regions.
- Verdict: lowered. Safe and invisible (confirmed); "noise doubled" is the wrong cause; the proposed engine fix
  would not do what the prototype did.

## qh-compute-03: per-window restoration

- Reference bias (MEASURED, `scripts/halves_bias.py`, the lane's own plant and design code, three noise seeds):
  designing the gains on the halves' mean and reading "signal kept" from the halves' cross-spectrum can read
  signal where the noise happened to agree. Against the plant's true throughput: bright region none (0.985 read,
  0.985 true, 0.30-0.43, lift); faint region +2 to 3 % in power (lift 0.686 read, 0.672 true; shrink 0.525 read,
  0.510 true). The lane's placebo (frozen gains on new noise) cannot see this; the plant shows it is small where
  the lane's headline sits (rich tiles).
- The half-stacks hold different planes, so their difference carries focus differences as "noise" (the lane says
  so in N4; its meter reads 0.21 of that "truth" on rich tiles). The arm-over-today ratios share it; the -32 % is of
  noise plus plane differences. ARGUED, not measured.
- Rich tiles are chosen on the full unrestored master (0.10-0.25 over past 0.47) and measured on the halves in
  other bands; both arms are read on the same tiles, so the selection cancels in the ratio. Minor.
- Seen: the lane's pair (x6550 y1650): today and local not told apart; the difference shows rings at the eye's
  glints and entry 02's level, nothing else. Verdict: confirmed on the numbers; worth stays low.

## Negatives

- **N1, confirmed with an independent estimator.** At the close-up no green signal is detectable past 0.43 in
  single RAWs (band end below); "0.0000 at Nyquist" is a model value, and the measurement agrees with it within
  S/N +-0.025 per RAW. At mid focus (butterfly, focus about 22 650) single RAWs carry green signal to 0.50 (S/N
  per RAW 0.4 to 0.47 at 0.40-0.445, 0.09 to 0.20 at 0.455-0.495; signal power at 0.45-0.50 is 0.7 % of that at
  0.25-0.30), consistent with the lane's 1 to 7 % alias band. What lies above 0.5 at mid focus is not measured;
  sixteen-shot's worth there stays open (the lane's idea 7). Blue was not measured independently: one RAW holds
  blue on a pitch-2 lattice (Nyquist 0.25), and the engine's masters rebuild red and blue detail from green (colour
  carry), so neither reads blue's own band. DERIVED only: blue's cutoff at the close-up 0.44 to 0.46 (465 nm),
  its short-wavelength edge 0.49 to 0.51.
- **N2, confirmed** (the arithmetic; the band end it rests on agrees with every estimator below).
- **N3, lowered.** The halves' signal-to-noise is per half; the full stack holds about twice. Faint tiles (64,
  8 % of the subject) read 0.88 per half at 0.15-0.30, so they do hold signal there; "the gate holds only classes
  with no signal above 0.15" is wrong for faint as well as middle (19, 2 %). About 10 % of subject tiles carry
  signal the gate withholds. Whether restoring it would show is not measured; the lambda 0.33 arm (ground noise
  up, faint unchanged) still argues against that particular trade.
- **N4, not checked.**

## The band end, independently

| Method | Where | Green | Red | Blue |
| --- | --- | --- | --- | --- |
| Physics, DERIVED: `fc = pitch / (lambda N_w)`, pitch 3.756 um (35.7 mm / 9 504), N_w = 8 x 2.2 to 2.3 (restoration.md, measured at 62 700) | close focus | centre 0.38 to 0.40, band tail +7 %: 0.41 to 0.43 | 0.34 to 0.36 | 0.44 to 0.46; 420 nm edge 0.49 to 0.51 |
| Single RAWs, MEASURED (`scripts/rawspec2.py`): green mosaic, axis rows only, pairs of RAWs, translation removed, clipped tiles dropped | close-up 60 680, 1 s, 66 tiles x 12 pairs of different sensor positions (16 same-position pairs agree) | S/N per RAW 0.09 at 0.39, 0.036 at 0.40, 0.01 to 0.02 at 0.42-0.43, -0.016 to +0.004 at 0.45-0.49 | not readable | not readable |
| Same estimator, members within a group (`scripts/midfocus_band.py`) | close-up, 1 s | under 0.1 at 0.395, under 0.02 at 0.415, none from 0.425 | | |
| Same, members within a group | mid focus, butterfly | signal to 0.50 (above) | | |
| Engine masters of the repeat set, restoration off, two disjoint 8-group halves (`scripts/masters_xspec.py`) | close-up, 8 s, sharpest 8 % of tiles | S/N under 0.02 at 0.395 | 0.415 (green's detail, colour carry) | 0.415 (same) |
| Lane, engine dump | scarab 56 300; close-up | 0.425 / 0.435; 0.395 / 0.455 | 0.385 / 0.395; 0.345 / 0.385 | weak tail to 0.515 / 0.625 |

The estimators agree: at the close-up green ends at 0.42 to 0.43 and nothing is detectable from 0.43 to the
four-shot Nyquist.

Two failure inputs were found and are recorded because they would have reversed N1. First, a wedge of +-8 degrees
about each axis reaches within 0.43 of a mosaic replica centre near 0.48 and folds signal in; only the axis rows
are clean. Second, pinned glints: the first 8 s reading (`results/rawspec-C8s.json`, `rawspec2-C8s.json`,
superseded) showed green "signal" to 0.49 (S/N 0.12 to 0.46 per RAW at 0.43-0.49); 0.5 % of the crop's samples
sat at 16 383 and a clipped glint has harmonics past any cutoff, the same in every RAW. With every tile holding a
sample at or over 15 000 DN dropped, it vanished. Controls run: a placebo of different tiles (S/N -0.006 to
+0.011 by band on the unclipped 8 s tiles), pixel-tied pattern measured directly (0.03 to 0.16 of one RAW's noise
on the axes past 0.40 at 1 s, an upper bound since it holds scene smeared by drift) and pairs with different sensor
positions (agree with same-position pairs within 0.06).

## The repeat set: the check run

What the 16 groups at one plane allow that a stack does not, and what came out (MEASURED unless said):

- **Temporal noise against the injected model**, like for like (per green site, RAW DN, `scripts/raw_noise.py`):
  flat unclipped tiles 0.90 (1 s) and 0.94 to 0.99 (8 s) of the model `0.4040 x level + 1.334^2`; fitted slope
  0.42 to 0.43 DN per electron. The model holds. On textured tiles two RAWs of the same plane differ by more than
  the model, growing with detail and time apart: 1.02 (8 s, the unclipped and so less detailed tiles, 36 s apart),
  1.27 to 1.34 (same tiles, 4.8 min apart), 1.39 to 1.6 (1 s, the sharpest tiles, 36 s apart). That excess is not
  photon noise (sway blur that differs per exposure, change over minutes); a gate that judges differences with the
  photon model alone (the restoration's, the fold's) reads it as signal.
- **Registration.** Members' fitted offsets agree with the engine's report within about 0.15 px (group 1, unclipped
  tiles: m2 0.74 px down, m3 (0.76 down, 0.48 across), m4 (0.12, 0.22); engine m2 0.89, m3 (0.95, 0.60), m4 (0.14,
  0.35), signs aside): at 8 s members sit 0.2 to 0.6 photosite off the whole-photosite grid. The scene drifted 2.3 to
  3.4 px over the 9.6 min run depending on the region, so the drift is not a pure translation. Same-position pairs
  4.8 min apart keep 0.72 of the 0.30-0.43 signal (relative to 0.10-0.20) of pairs 36 s apart (unclipped tiles;
  pixel-tied pattern can inflate both readings alike).
- **Averaging several groups at one plane through today's engine buys noise, not fine detail** (MEASURED, cause
  UNVERIFIED). A first set of arms (groups 1-2, 9-10, 1-8, 9-16) mixed four-shot and single-shot planes (groups 9
  and 10 "folded as one shot: offsets unmeasurable") and is discarded (`results/masters-xspec-repeat*.json`). The
  clean set, every plane assembled from four shots (logs checked): groups 3-4 against 13-14, and 1-6 against
  11-16, restoration off, each pair from disjoint RAWs (`scripts/masters_xspec.py`,
  `results/masters-xspec-clean-top0.5.json`, `-top0.08.json`). Six groups over two, the frame's more detailed half
  of tiles (sharpest 8 % in brackets):
  - noise power 0.34 to 0.48 (0.28 to 0.57) in-band, 0.45 to 0.49 (0.52 to 0.69) in the corners; three times the
    frames would give 0.33;
  - signal kept 1.00 to 1.01 at 0.05-0.15, but green's 0.30-0.40 signal falls to 0.35 (0.43) of the two-group
    pair's, red 0.59 (0.99), blue 0.78 (0.93);
  - so green's band end does not move out: S/N under 0.02 at 0.385 (0.415) for two groups, 0.375 (0.395) for six.
  Six groups span 3.6 min, over which the scene drifts 1 to 2 px and not as a pure translation (above); a smear
  of slightly misplaced planes or the fold's choice among planes of the same focus would both read this way.
  Shooting more groups per plane at the close-up, through today's alignment and fold, lowers noise by about two
  for three times the frames and gives up green fine detail; a within-plane average registered group by group,
  over seconds rather than minutes, is untested.
- **Capture fact on the way** (MEASURED in the engine's logs): of the 16 groups at 8 s at the close-up, 2 could not
  be assembled and fell back to one shot (offsets unmeasurable, groups 9 and 10 in both arms that held them) and 3
  had a member slip a whole photosite and were rebuilt from measured positions.

## "Invisible at native scale": what I looked at

Close-up, five regions (`crops/cu-today-stopband-level-*.png`, panels today | entry 01 | entry 02 prototype):
darkest body stripe (5600, 5600), dark joint (200, 3500), smooth dark gradient beside the leg (1900, 2100), rich
pronotum (2400, 4800), body edge (4560, 4500). Entry 01: no region where I could tell it from today. Entry 02:
the prototype panel is visibly darker on the smooth dark gradient (its own fault); on texture, side by side, only
the scarab's green saturation is perceptible. Entry 03: the lane's pairs, not told apart. I did not look at the
Web size myself; the lane's reduction figure for entry 02 may hold some of the prototype's error on gated areas.

## What the lane missed

1. Entry 01's content is a product of the squaring, so its proposed kernel-side fix would not remove it; entries
   01 and 02 have one cause, and restoring in the linear domain (its idea 8) is the fix that addresses both.
2. Known ground A16 (qh-ground row 238) for entry 02.
3. The prototype correction is not gated, which inflates its on-screen numbers and darkens unrestored dark
   gradients beside the subject by up to 12 codes.
4. Texture differs between frames by up to 1.3 to 1.6 times the photon model, growing with detail and time apart
   (above): relevant to every gate that decides "signal or noise" from the model alone, and to the noise the
   lane's entry 03 and N3 reason about.
5. Averaging more groups per plane through today's engine gives up green fine detail at the close-up (above);
   any proposal to shoot several groups per plane must register them group by group.
6. A RAW-only passband was abandoned for a registration mismatch; it is feasible (above) once pinned glints and
   mosaic replicas are excluded, and it agrees with the dump.

## Leads closed by known ground

Fair. F3 (colour focus) is stopped with three acceptance lines failing (qh-ground row 269), F4 is refused on
evidence (real, not seen at native scale, row 165), F5 is proposed and never built (6 % of a hair's contrast,
row 166), the halo correction stage erases real hairs (row 175). The lane's reopen conditions (a visible glow or
veil at 2.85x; red's offset in B2 widths at the close-up) are the right ones for the fresh lanes.

## Not checked

N4; blue's own band end by measurement; anything above 0.5 at mid focus; the Web-size view of entry 02 with a
gated correction; the engine's own transfer relative to a single RAW (two attempts, `results/engine-transfer-*.json`,
were confounded: the master's green is a matrixed working-space channel and the low-detail unclipped tiles gave
unstable fits; not used); the cause of the green fine-band loss when groups are averaged through the engine.

## Kept, deleted, and the rules

- In git: scripts, results (JSON, two small tile tables as `.npz`), crops and owner pairs (PNG, 384 px per
  panel, origins in the names).
- Scratch `C:\strehl-scratch\impl\qh-review-compute\` (renders, arms as copies, RAW crop volumes, the archive tool
  build, the eight repeat-set renders): deleted after their numbers were recorded (render hashes in
  `qh-compute/results/renders.txt`); nothing large is kept.
- No key-holding file was opened, copied, printed or hashed; nothing under `%LOCALAPPDATA%\strehl` or
  `%LOCALAPPDATA%\StrehlCaptureReceiver` was read (the archive tool was built from this repository rather than run
  from the receiver's folder). The lane's kept folders and the other lanes' folders were only read; captures were
  only read (the render driver compared listings before and after: unchanged).
