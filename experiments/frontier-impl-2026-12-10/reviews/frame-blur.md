# Review: lane frame-blur, rounds 1 and 2

Independent review of [frame-blur.md](../frame-blur.md) (round 1 at `eba739717`, round 2 at `9192b2e72`, both merged
here). Branch `impl/review-blur`, worktree `C:\strehl-scratch\impl\wt\review-blur`. Scripts, tables and the picture
are in [frame-blur/](frame-blur/). No product code changed. No switch set.

## Verdict

| Lane claim | Verdict |
| --- | --- |
| Detector catches 68 of 70 smears, all 21 deep ones | Stands as arithmetic, with a correction: the labels it is scored on are relative (member against its group), so are its flags. Against an absolute route 358 of 392 frames of n2 to n4 are softer along y than the still stack, and the detector flags 159 of them. It finds the members smeared worse than their partners, not the smeared frames. |
| 1 px plant caught every time | Stands for its plant. It shows the detector's reach on a straight convolution of one member, not that real frames lose detail that way. |
| No false alarm on 604 unseen frames | Does not stand out of sample: 22 flags in 1 048 further frames; 10 on stacks with no recorded disturbance (up to 12 per thousand), and on those stacks this review's own measure does not confirm the flags' axis. |
| Fooled when all members smear alike | Stands, and it is the beetle's case, not a corner case (section 7a). |
| Leaving flagged members out recovers 14 to 36 % | Stands as measured. The arm is weak, but a better one agrees: whole groups of a second capture, standing for a retake that keeps the better group, recover 0.10 / 0.03 of the y-over-x loss (B2 / B3), the same as a random pick (section 4). |
| Cause: not the furnace; unknown | Stands as "unknown". Round 2's "independent short events at a fixed rate" does not stand (section 7a). |
| Capture side: retake under 0.85, 2 a group, stop after 3 of 5 | Stands as a design; on a stand that shakes throughout it buys little (section 5). |
| Build first: report-only verdict plus thermostat reads | Stands with a correction: report per stack, and add the absolute check now, not later. |

**Is it motion?** Yes. The loss is the same in each colour plane taken alone (R, G1, G2, B correlate at 0.99 across
members), is not tied to the member index, leaves x detail alone (flagged members keep 0.997 of x), shows no row
banding, and runs about 2 to 5 degrees off the sensor's column axis, uniformly over the frame. MEASURED.

## What was run

- **Identity.** `strehl.exe` `strehl 0.1.0-alpha.6 (883a319ed9b8)`, SHA-256 `591017cb...` (copied from the earlier
  reviewer's scratch); `strehl-raw-archive.exe` SHA-256 `09702ceb...` (copied from the accept lane's payload). The
  base render of n1 under the default reproduces the lane's master `f1d03264...`. VERIFIED.
- **One pass over every RAW** ([rb_measure.py](frame-blur/rb_measure.py)): each archive restored into this review's
  scratch, read with rawpy (`raw_image_visible` copied inside the context), deleted. Per frame (a) the lane's own
  measure, `fb_measure.measure` imported unchanged with `FB_HALF=1`, and (b) this review's measure: each colour plane
  alone, 256 px tiles on a grid offset from the lane's, Hann-windowed power binned on the half plane (16 x 32 bins),
  raw (not normalised), plus row and column profiles. Frame identity taken from the journal by file name; the
  reviewer's order-based map agreed on every frame (0 mismatches in 14 stacks). The lane's detector input reproduces
  `rows-slim` to a relative 5e-4 and its scores exactly (largest difference in s: 0). VERIFIED.
- **Stacks.** The beetle n1 to n4 (`night3\stack-17970{77710177,78314399,78967033,79348439}-12054`, 520 frames).
  Out of sample, never read by the lane: B6 (`stack-1796952647213-8919`, scarab, glints, 1 s), B1
  (`-1796946742382-8919`), B3 (`-1796950545381-8919`, 3.2 s), day 2's g stack (`day2\stack-1797014497191-1156`, with
  highlight frames), night 2's N-stack (`stack-1796982961906-8919`, furnace released at plane 1), and from
  `C:\strehl-scratch\frontier\caps` dense-f8 chunk 1 (`-1796900092655-8919`), dense-f8-long chunk 1
  (`-1796904022337-8919`, 3.2 s), stillD (`-1796906514061-8919`, 30 groups at one position, 3.2 s). 1 048 frames.
- **Renders** ([renders-swap.sh](frame-blur/renders-swap.sh), [rb_render.py](frame-blur/rb_render.py): the lane's
  wrapper, scratch and lock owner renamed; a fresh private `STREHL_CACHE_DIR` per render, GPU lock and queue, below
  normal priority). `STREHL_WARPMAP` was tried first and refused (exit 1: `strehl stack` loads that map, it does not
  write it), so the fresh cache is the alignment's isolation, as in the lane. Every capture's listing was the same
  after each render (`capture-unchanged True`).
- Quiet flag absent throughout. No timings.

## 1. The truth labels

The lane's labels come from the reviewer's ring measure, and its detector is a sector version of the same thing on
the same green lattice. Three routes that share nothing with either:

- **Eye** ([rb_panels.py](frame-blur/rb_panels.py), [rb_points.py](frame-blur/rb_points.py) `--panels`). A stratified
  sample (n1: 6 groups; n2 to n4: 3 deep, 3 mild, 2 unflagged each; 28 groups, seed fixed), shuffled, members
  lettered at random, keys written to a file not opened until the grades were written
  ([grades-v1.json](frame-blur/results/grades-v1.json), [grades-v2.json](frame-blur/results/grades-v2.json)).
  Version 1: 128 x 128 native lattice crops at 3 x by pixel repetition (stopped after 12 panels: too blunt). Version
  2: eight bright points per member, 11 x 11 lattice px at 8 x.
- **M, in-group spectral** ([rb_analyse.py](frame-blur/rb_analyse.py)). Per colour plane, 16 tiles chosen on the
  members' median (symmetric), power minus the injected ISO 100 noise model, the member's y strip over x strip
  against the mean of the other three, median over the four planes. Smeared when under n1's lowest (0.978).
- **Ma, absolute.** The same strips against n1's group at the same plane. Control first: n1 against its own
  neighbour plane reads 0.970 to 1.029 (1st to 99th percentile), so a one-plane focus offset with astigmatism cannot
  make a frame read under 0.970 ([controls.txt](frame-blur/results/controls.txt)).
- **Points** ([rb_points.py](frame-blur/rb_points.py)): 200 isolated bright points per group found on the members'
  median, second moments per member, the excess of (sy2 - sx2) over the group's least.

Results ([summary.txt](frame-blur/results/summary.txt), [eyes.txt](frame-blur/results/eyes.txt),
[points.txt](frame-blur/results/points.txt)), MEASURED:

| Comparison (n2 to n4, 392 members) | Agree on | Notes |
| --- | --- | --- |
| Lane flag against M | 115 both, 44 lane only, 5 M only (0.88) | Spearman 0.86 between scores; the lane's deep flags all confirmed (36 of 36), its mild ones (0.85 to 0.94) 64 % |
| Lane flag against Ma (under 0.970) | 159 both, 0 lane only, 199 Ma only | Ma: 358 of 392 frames under the still range |
| Lane against points | Spearman 0.33 | Points are noisy (n1 floor 2.3 photosites); medians 1.77 / 1.14 / 0.70 photosites for lane s < 0.85 / 0.85 to 0.94 / unflagged |
| Eye against lane, M | 0.68 to 0.69 of members (mostly "neither") | The eye saw 2 of 9 lane s < 0.85 members in v2, 3 of 5 in v1; one deep smear (n2 plane 0, s 0.818) was graded 2 in both versions; 7 eye positives the lane did not flag, 2 of them in n1 |
| n1 (still) | 0 lane, 1 M, 0 Ma, 0 points | |

So: the deep smears are real by every route. The lane's mild flags are confirmed in-group by M about two times in
three and absolutely by Ma always; but Ma also puts 91 % of the unflagged frames of n2 to n4 outside the still range
(their median 0.944). The eye at native pixels is not a usable third route below about s 0.85. The detector's "68 of
70" is recall against labels of the same kind as itself; against the absolute route its recall is 159 of 358 (0.44)
and its precision 1.00.

## 2. Is it motion at all?

[summary.txt](frame-blur/results/summary.txt), [controls.txt](frame-blur/results/controls.txt), all MEASURED unless
marked:

| Alternative | Test | Result |
| --- | --- | --- |
| The member's own sample lattice (colour mixed in one plane) | M in each colour plane alone | Flagged members: R 0.962, G1 0.964, G2 0.962, B 0.960 (y over x); n1 1.000 in each; the four planes correlate 0.99 across members. Not a lattice effect. |
| Tied to the member index | Flags by member 1 to 4 | n1: 0 / 0 / 0 / 0; n2 11 / 12 / 13 / 12; n3 19 / 12 / 14 / 21; n4 15 / 9 / 9 / 12. Median M by index 0.996 to 1.031, n1 0.999 to 1.004. No tie (n3's ends are a little higher; round 2 shows they follow no sensor move). |
| Focus change between members | x detail of flagged members against their partners | 0.997 (IQR 0.994 to 1.001); an isotropic loss would lower x too. Not focus. |
| Lamp flicker or a row read-out effect (banding along rows) | Row profile RMS after a 31-row running median | Flagged 4.70e-2, unflagged 4.76e-2, n1 4.75e-2, deep 4.49e-2. No banding. |
| Registration before comparing | None is used: both the lane's and this review's measures compare power spectra, which a shift does not change | Not applicable. |
| The sensor's row or column axis exactly | Direction from a quadratic fit to the 2-D ratio, planted first | Plants: unbiased at 1 photosite, pulled toward 90 by 2.5 degrees at 4. Deep members (8): median 91.9 (90.4 to 92.9); mild (112): 93.4 (91.3 to 95.4). With the pull, about 93 to 95: not the column axis exactly. Round 2's fit says 92.9 (3 to 5 with its pull). Agree. |
| Uniform over the frame (translation) | Per tile, the six deepest members | Depth: IQR within 0.01 to 0.02 of the median, slopes over the frame 0.002 to 0.03 (one 0.095). Direction drifts 1 to 6 degrees across the frame, but a planted uniform smear at 93 drifts the same way (width -1, height -1.6 to -4.7: [tilt-plant.txt](frame-blur/results/tilt-plant.txt)); the residue is within about 1 to 2 degrees except for two members. Consistent with a translation of the whole image. |
| Noise on the darkest tiles | High-frequency y over x power where power is near the noise model (0.82 to 0.91 of it) | Flagged members read 2 to 3 % lower than unflagged in each stack, and n1 reads 4 to 7 % higher than n2 to n4. Motion cannot smear sensor noise; either these tiles still carry dim detail (likely: the model is 10 to 18 % off, so they are not pure noise) or something acts on the signal. Not resolved; it does not change the verdict. UNVERIFIED. |

**Verdict:** motion of the image along a direction about 3 degrees off the columns, the same over the frame. ARGUED
from MEASURED. The picture: [frame-blur/crops/n2-plane0-members.png](frame-blur/crops/n2-plane0-members.png), n2
plane 0, the four members' first green lattice, native 128 x 128 lattice px at lattice origin (y 1344, x 2944)
(photosites 2 x), shown 3 x by repetition, one display transform for the panel (linear over its 99.5th percentile
2044.65 DN, sRGB curve). A member 1 (lane s 0.887, M 0.969), B member 4 (0.940, 1.030), C member 2 (0.818, 0.901),
D member 3 (1.000, 1.099). C is the deep smear: its bright streaks are thicker along y.

## 3. The thresholds, out of sample

**What the 604 frames show.** The thresholds 0.94 and 0.96 are the floors of n1 and day 2's held stack; rule 2 was
formed after night 2. The 604 frames came after; that part is honest. But they were four captures.

**The detector unchanged on eight stacks it never saw** ([rb_oos.py](frame-blur/rb_oos.py),
[oos.txt](frame-blur/results/oos.txt)), MEASURED:

| Stack | Kind | Members | Flagged (rule 2) | Axis |
| --- | --- | --- | --- | --- |
| stillD | 30 groups at one position, 3.2 s | 120 | 0 | |
| dense-f8-long 1 | 3.2 s | 112 | 0 | |
| B3 | 3.2 s | 84 | 0 | |
| B1 | 1 s | 128 | 0 | |
| dense-f8 1 | 1 s | 124 | 2 | 135, y |
| B6 | scarab, glints, 1 s | 128 | 2 | y, y (s 0.889, 0.934) |
| day 2 g stack | with highlight frames | 168 | 6 (2 highlight) | 135, 135, x, 45, 45, 135 |
| night 2 N-stack | furnace released at plane 1, running | 184 | 12 | y 9, 45, 135, x |
| **All** | | 1 048 | 22 (21 per thousand) | |

- On the five stacks with no recorded disturbance and no flag history, 10 flags in 864 members: at most 12 per
  thousand if all are false. Two of them are on highlight frames, where the lane reported none.
- **This review's measure does not confirm them** ([rb_ingroup.py](frame-blur/rb_ingroup.py),
  [oos-ingroup.txt](frame-blur/results/oos-ingroup.txt)): of the 20 flags on N-stack, g and B6, M is under 0.978 for 3;
  the N-stack's nine "y" flags read as x or diagonal losses in M (x kept 0.81 to 0.97, direction 112 to 171). On the
  beetle the two measures agree (Spearman 0.86); on these subjects they do not, so a 6 % one-axis threshold on
  another subject is inside what two reasonable measures disagree about. Truth on these stacks is unknown.
- **Round 2's "no y-only smear in 1 064 older frames"** needs a footnote: night 2's N-stack (not read by the lane)
  has nine flags the detector calls y, while the furnace ran. M does not call them y.
- **The 1 px plant.** It rests on a box convolution of one member's mosaic, every colour plane, with noise put back
  by model. It shows the detector's reach for that kernel on n1 and held frames. It cannot show: that real motion
  (before the pixel aperture, along a 2-D path, at 93 degrees) reads the same; how the threshold behaves on another
  subject's member-to-member spread (aliasing differs between the four pixel-shift positions on fine structure);
  or anything about a smear shared by all members.

## 4. The exclusion arm, and a better one

**Why the lane's arm is weak.** A member left out makes N11 rebuild the group from three members: a quarter of the
sites lose their own sample and are filled, which costs noise (1.1 to 2.2 times) and some detail of its own; the
fold then weighs a rebuilt plane against whole neighbours. The arm trades smear for rebuild, so its result is a floor,
not what a retake would give. The random placebo shares the rebuild, which is why it scatters (-16 to +23 %).

**The better arm: whole groups of a second capture.** n2 and n4 are the same plan, subject and exposure (3.2 s, the
same 32 focus positions), 17 minutes apart. A plane taken from the other capture is what a retake on the same shaking
stand would give: a whole, real four-shot group, no rebuild, the same noise.
[build_swap.py](frame-blur/build_swap.py) makes the input folder (hard links; n4's events for the chosen planes,
files renamed, their durable receipts appended). Choices fixed before any render from the lane's own scores
([swap_choices.py](frame-blur/swap_choices.py), [swap-choices.txt](frame-blur/results/swap-choices.txt)): `best` (per
plane, the group whose worst member is better: a retake of every plane, keeping the better), `worst` (the mirror),
`r1`, `r2` (random, the cost of mixing captures).

- **Identity first.** All planes from n2 renders n2's master byte for byte (`e064fab2...`); all planes from n4, inside
  n2's journal, renders n4's master byte for byte (`aadeafed...`). VERIFIED. So mixing costs nothing by itself.

**Results** (the lane's picture measure, [rb_picture.py](frame-blur/rb_picture.py) = `fb_picture.py` with only its
output path changed; reference n1, base n2; [picture-swap.txt](frame-blur/results/picture-swap.txt)). Controls first,
on n1: a [1 2 1]/4 blur along y gives A 0.729 (B2), the mask at a = 1 gives A 0.993 with Dy 1.490, as the lane found.
MEASURED.

| Arm | Planes from n4 | Mean worst member (lane s) | Dy B2 / B3 | A B2 / B3 | N B2 | Share of n2's A loss recovered B2 / B3 |
| --- | --- | --- | --- | --- | --- | --- |
| n2 (base) | 0 | 0.903 | 0.635 / 0.401 | 0.633 / 0.413 | 1.00 | - |
| best | 20 | 0.929 | 0.672 / 0.431 | 0.671 / 0.431 | 1.17 | +0.10 / +0.03 |
| worst | 12 | 0.877 | 0.664 / 0.428 | 0.641 / 0.403 | 1.04 | +0.02 / -0.02 |
| r1 (random) | 21 | 0.899 | 0.673 / 0.436 | 0.674 / 0.432 | 1.11 | +0.11 / +0.03 |
| r2 (random) | 17 | 0.897 | 0.638 / 0.382 | 0.652 / 0.402 | 1.05 | +0.05 / -0.02 |
| n4 whole | 32 | 0.903 | 0.647 / 0.405 | 0.680 / 0.445 | 1.07 | +0.13 / +0.05 |

- **Keeping the better of two whole groups at every plane recovers a tenth of the y-over-x loss in B2 and nothing in
  B3, the same as a random choice of the two, and less than taking n4 whole.** Best against worst: +0.03 in A (B2).
  The noise-matched blind mask on n2 gives Dy 0.679 at best's noise against best's 0.672. MEASURED.
- **Inside the stacks:** groups with no flagged member are as soft along y as groups with two or more (mean Qa 0.928
  against 0.914 in n2; 0.928 against 0.919 in n4; [groups-clean.txt](frame-blur/results/groups-clean.txt)). The
  in-group flag barely ranks groups by what they give the picture. MEASURED.
- **So the lane's small recovery is the picture's truth, not only its arm's weakness.** On this stand a retake comes
  back about as smeared as the group it replaces, because every group is smeared (section 7a). What a retake can
  gain is bounded by best minus worst: about 0.03 of A, under the measure's own spread between captures (n2 against
  n4: 0.05). ARGUED from MEASURED. Masters: best `1a784937...`, worst `b3cab587...`, r1 `f31aa59d...`, r2
  `d065bf0b...`.

## 5. The capture-side design

- **Why 0.85 when the flag is 0.94.** The lane's reason holds: at 0.94, 25 to 32 of 32 groups qualify in n2 to n4 and
  a retake is clean a fifth of the time or less. 0.85 keeps only deep smears.
- **What the rules would have done** ([rb_retake.py](frame-blur/rb_retake.py), [retake.txt](frame-blur/results/retake.txt);
  all three rules together, a retake drawn from the stack's own first attempts, as the lane assumes; DERIVED):

| Stack | First attempts under 0.85 | Retakes (RAWs, seconds added) | Left under 0.85 | Mean worst member | Stop rule |
| --- | --- | --- | --- | --- | --- |
| n1 | 0 | 0 | 0 | 0.981 | no |
| n2 | 4 | 4.5 (18, 70 s) | 0.1 | 0.903 to 0.913 | no |
| n3 | 21 | 5.0 (20, 34 s) | 19.3 | 0.818 to 0.830 | fires (plane 4) |
| n4 | 6 | 7.1 (28, 110 s) | 0.2 | 0.893 to 0.917 | no |

  The retakes lift the stack's worst-member mean by 0.01 to 0.02, against 0.98 for a still stand. Section 4 bounds
  what that is worth in the picture. On n3, the stop rule leaves 19 deep groups.
- **Does a report-only verdict help the owner?** Per frame, no: a line saying member 3 of plane 12 was smeared gives
  no action. Per stack, yes: n1 had 0 flagged groups, n2 to n4 had 25 to 32 of 32. "This stack was shaken: 29 of 32
  groups have a frame smeared along y; re-shoot when the house is quiet" is an action. Out of sample the false-flag
  rate is up to about 12 per thousand members (section 3), about 1.5 a 32-plane stack, so the stack line needs a
  floor (for example a fifth of the groups) rather than "any".
- **The absolute check is the one the beetle needed.** Section 7a: the whole stack was smeared and the in-group test
  sees only the worst member of each group. The survey frames at the same focus positions exist in every calibrated
  capture; the y-over-x balance against them read 0.92 median on n2 to n4 against 1.00 on n1. That, not the in-group
  flag, says how much the stand cost.

## 6. Verdict and what to build first

Per claim: the table at the top.

**Build first:** the measure in `check_plane`, report only, with the verdict stated per stack (share of groups with
a flagged member, against a floor) and, in the same change, the absolute balance against the calibration survey's
frame nearest in focus, reported per stack. No retake and no frame left out until a rig session has shown that a
retake on this stand comes back better (section 4 bounds the gain). The thermostat read during holds, as the lane
proposes.

**What a rig session must show** (to the root, three lines):
> Beetle as night 3, one focus position, groups in blocks; score every group both in-group and against block A at
> the same position. Show which block makes the absolute balance fall under the still range, not only which raises
> in-group flags; and a block with a rigid target in place of the pinned specimen under the same exciter.

## 7. Round 2: the cause

### a. "Independent events at a fixed rate"

[rate.txt](frame-blur/results/rate.txt), MEASURED:

| Stack | Exposure | Lane flags | M flags | Qa 10th / 50th / 90th | Frames inside the still range |
| --- | --- | --- | --- | --- | --- |
| n1 | 1 s | 0.00 | 0.01 | 0.992 / 1.000 / 1.007 | 1.00 |
| n2 | 3.2 s | 0.38 | 0.30 | 0.872 / 0.915 / 0.956 | 0.05 |
| n3 | 1 s | 0.50 | 0.32 | 0.819 / 0.914 / 0.964 | 0.08 |
| n4 | 3.2 s | 0.34 | 0.30 | 0.882 / 0.930 / 0.978 | 0.12 |

- **Not discrete events.** Short events at a rate would leave most frames untouched: a peak at 1.00 and a tail. The
  histograms ([rate.txt](frame-blur/results/rate.txt)) are one shifted hump in each stack: 88 to 95 % of frames sit
  under the still range, median 0.91 to 0.93. Every frame is smeared; the flags pick the worst of each group.
- **Not a fixed rate per second.** With events shorter than a frame, a 3.2 s frame would be hit about three times as
  often as a 1 s frame: at n3's flag share (0.32 to 0.50) the 3.2 s stacks would read 0.7 to 0.9. They read 0.30 to
  0.38. And a short shock spread over 3.2 s would smear less deeply than over 1 s; the medians are equal (0.914 at
  1 s, 0.915 and 0.930 at 3.2 s).
- **What fits:** a continuous vibration, present throughout, whose strength wanders from frame to frame. A steady
  vibration smears every frame alike once the exposure spans many cycles, so the depth does not depend on 1 s or
  3.2 s; a wandering strength gives the frame-to-frame spread, and averaging over 3.2 s narrows it: the 10th to 90th
  spread is 0.145 at 1 s and 0.084 and 0.096 at 3.2 s (ratio about 1.6, near the square root of 3.2). ARGUED from
  MEASURED. "Runs match shuffles" holds, but it only says the strength decorrelates faster than the member spacing.
- **The rate is not the same in n2, n3 and n4** if counted per second (n3's flags per second of exposure are about
  four times n2's); per frame it is near the same (0.30 to 0.32 by M), which is what a continuous source predicts.
  Over the thirds of each stack the median Qa moves by at most 0.03 (no trend).
- So the candidates are things that run continuously for half an hour from about 04:25: a motor, blower, pump or fan
  (the furnace's blower among them), not a door, a footstep or a click.

### b. "The stand or mount, not the sensor"

- **The tilt supports "not the sensor's own move"**: the sensor shifts along its pixel grid, and the smear is 2 to 5
  degrees off it in both estimators. It does not separate the stand, the mount, the lens or the specimen: any of
  them has a mode in some fixed direction, and a pinned specimen rocking about its pin's base (a pivot far below the
  surface, along the lens axis) moves the image almost as a translation too.
- **Translation or rotation:** uniform over the frame (section 2): depth constant within 0.01 to 0.02, direction
  constant within the estimator's own drift. A rotation about a point in or near the frame is not supported; a
  rotation about a distant axis cannot be told from a translation. MEASURED / ARGUED.
- **Background or stage:** the ground is black and out of focus; nothing rigid is in the frame, so whether the
  specimen moved alone cannot be told from these frames. UNVERIFIED.
- **Why only this subject?** It sat at 62 739, near the end of the lens's travel (1 509 to 63 487), where the
  magnification and working distance differ from the older captures at 55 760 to 56 780 (the magnification was not
  measured here). A vibration of the same size moves the image by more pixels at a higher magnification, and a
  different specimen on a different pin and pedestal has its own modes. So "no y-only smear in older frames" does not
  rule out the same exciter. ARGUED.

### c. The protocol

It fails to separate:
- **The specimen from the stand.** Every block keeps the pinned beetle; a block that shakes names an exciter, not
  what responds to it.
- **Its own criterion misses the beetle's case.** It counts groups with a flagged member (in-group). A vibration that
  smears every member alike raises no flag: night 2's furnace-running phase gave none. Score each block against
  block A at the same position (absolute), as in section 1.
- **The night's sequence.** n2 to n4 began right after a hold release and re-apply; block C covers the furnace, but
  not the release and 120 s settle as it ran on night 3.

Change: **drop block B** (PC load: 4 of 272 flags at high load, already weak); **add a block E**: the same exciter as
whichever block shakes, with a rigid target (the slide, or a flat card on the pedestal) in place of the pinned beetle
at the same magnification. If E shakes, it is the stand or the lens; if not, the specimen on its pin. Optional and by
hand: a phone's vibration logger on the stand plate during all blocks names a motor by its frequency.

## Labels

| Claim | Label |
| --- | --- |
| The lane's measure and scores reproduced; n1 master, the swap builder's two identities | VERIFIED |
| Deep smears confirmed by every route; mild flags by M about two in three | MEASURED |
| 358 of 392 frames of n2 to n4 under the still range absolutely; detector recall 0.44 against it | MEASURED |
| The eye cannot judge below s about 0.85 | MEASURED |
| The same loss in each colour plane; no member-index tie; x kept; no banding | MEASURED |
| Direction about 93 to 95 degrees; uniform over the frame | MEASURED (with plants) / ARGUED |
| Dark-tile anomaly | UNVERIFIED |
| Out of sample: 22 of 1 048 flagged, up to 12 per thousand false; not confirmed by M | MEASURED |
| Continuous vibration, not events at a rate | ARGUED from MEASURED |
| Retake rules' counts | DERIVED |
| Best of two whole groups recovers 0.10 / 0.03 of A's loss, as a random pick; clean groups as soft as flagged ones | MEASURED |
| A retake gains little on a stand that shakes throughout | ARGUED from MEASURED |
| Specimen or stand | UNVERIFIED |

## Scratch

`C:\strehl-scratch\impl\review-blur\`: binaries, restored-RAW temporaries, spectra (about 1.1 GB), hard-link input
folders (no space of their own), masters (about 0.7 GB each). Deleted at the end, one `Remove-Item -LiteralPath` per
folder. Every process this review started ended; two of its own render batches were stopped by it (a failed
`STREHL_WARPMAP` attempt, and the builder before receipts were added) with their queue tickets removed.

## Second pass: rounds 3 and 4 (lane head 2309d1915, merged)

No new frames were measured in this pass: it reads the lane's records, its result files, the thermostat log
`C:\strehl-scratch\impl\rig-night3\s\thermostat.jsonl` (read only), `rig-day2.md` and the hold code, and reuses this
review's out-of-sample flags ([oos.txt](frame-blur/results/oos.txt)).

### Verdict of this pass

| Round 3 / 4 claim | Verdict |
| --- | --- |
| Survey shaken, n1 still, n2 shaken from its first frame | Stands. n1's stillness rests on its own groups plus one inference (below). |
| Strength decorrelates within 1.5 s; CPU load does not move W | Stands. |
| Beetle: shaken up to 11 min after a run, still from about 16; "no settle under about 16 min is shown enough" | Stands only as "one still window, four shaken". It is not a decay curve, and the furnace times in it are partly inferred. |
| Scarab back within about 0.01 in 1 to 2 min, ten times faster than the beetle | Does not stand. W is blind to the isotropic part; by rig-day2's own B2 measure the scarab took 18 to 28 min to come back within 2 %. |
| Stack median W under 0.95 against a reference at matching focus | Stands, with the lane's own limits (focus gap, shaken reference). |
| Reference-free share: 0.34 to 0.50 shaken against at most 0.028 still | Stands as a whole-stack figure on my eight stacks too (at most 0.065). It does not stand as an 8-plane window: two of my stacks reach 0.125 and 0.219. |
| Design (a), holds standing between stacks | Within the 90 min cap by the code, but it moves the cap's release into a later stack. It also holds the house while no capture runs, which is new behaviour and the owner's call. |
| Design (b), wait for measured stillness | Rests on something unshown: whether live view sees this vibration. Its stillness limits are guesses. |

### 1. The furnace timeline

- **What the record is.** The thermostat log holds the thermostat's own reads: `state` (1 running, 0 idle),
  `target_c` and `indoor_c`, each at one instant. In the beetle window the reads are 04:01:50, 04:03:23 and 04:03:55
  (running); 04:14:40 (idle, target 15) and 04:14:56 (idle, target 21); then one read at each stack's end, just after
  its release (04:24:58, 04:36:01, 04:42:26 and 04:53:32, all running). There was no read during any hold or any
  stack. MEASURED.
- **So the stops are inferred, not read.** "Stopped" means the hold set the target to 15 (04:05:24, 04:25:14 and so
  on). The 22 to 30 s, 17 s and 15 s "calls" are the gaps between a release and the next hold. They are not
  measured burner or blower times. Whether the burner stopped at once, or the blower ran on for minutes after it, is
  not in the records. "2 to 11 min after the stop" means "after the target dropped". UNVERIFIED as furnace times.
- **Decay or coincidence.** There are five windows: survey shaken, n1 still, then n2, n3 and n4 shaken. One is still.
  It is also the only one whose release found the thermostat idle (04:14:56, target back to 21, state 0). If one
  window in five were still by chance, it would fall on that one with a probability of 1 in 5. The data support
  "shaken after every recorded call, still once when there was none". They do not support a time constant: there is
  no observation between 10.8 and 15.6 min, and none after 19.4. DERIVED / ARGUED.
- **What else follows the same clock.** The hold's own set-point changes (21 to 15 to 21), the release itself, the
  blower and its run-on, warm air from the vents onto the stage, and ducts ticking as they warm. None of these can
  be told apart from the burner with these reads. Monotonic clocks are excluded by the order shaken, still, shaken:
  the camera's age, the lamp's age (both on since about 04:05) and a steady cooling of the house. The indoor reading
  is not monotonic (21.5, 21, 21, 20.5, 21, 20.5) and is too coarse to test. ARGUED.
- **Is n1 still by a check outside its own groups?** Not absolutely: no still reference of this scene exists.
  Against n1, the survey (W median 0.88, 36 of 37 frames losing y) and n2's first planes (0.82 to 0.95, losing y)
  lose y by about the same amount. A shaken n1 would have them "losing x" (round 3's inverted-reference control), so
  n1 is the least shaken of the night. Under the lane's own finding that the strength wanders within 1.5 s, a shaken
  n1 would show member-to-member spread, and it shows none (in-group 0.982 to 1.014; flags 0). n1 could only be
  shaken by a vibration that stayed equal from member to member. ARGUED from MEASURED.

### 2. The reference-free share, out of sample

The lane's rule, unchanged, on the eight stacks this review used (counts from [oos.txt](frame-blur/results/oos.txt),
base frames; DERIVED):

| Stack | Members flagged / share | Groups with a flag | Largest 8-plane share |
| --- | --- | --- | --- |
| stillD, dense-f8-long 1, B3, B1 | 0 | 0 | 0 |
| dense-f8 1 | 2 of 124, 0.016 | 2 of 31 | 0.062 |
| B6 (glints) | 2 of 128, 0.016 | 2 of 32 | 0.062 |
| day 2 g stack (base) | 4 of 80, 0.050 | 3 of 20 | **0.125** (planes 0 to 7) |
| night 2 N-stack (furnace running) | 12 of 184, 0.065 | 8 of 46 | **0.219** (planes 8 to 15) |
| Beetle n2 to n4 (lane) | 0.34 to 0.50 | 29 of 32, 33 of 33, 26 of 33 | 0.44 to 0.56 |

- **As a whole-stack share the gap holds:** 0.34 to 0.50 against at most 0.065 here and 0.028 in the lane's set.
- **As a window it does not:** a running verdict that speaks after 8 planes would have called the g stack (truth
  unknown, axes 135, 135, x and 45) and the N-stack "shaken". The binomial in round 4 assumes members are flagged
  independently. They are not: N-stack planes 8 and 14 had three flags each, the g stack's plane 6 two. Its
  false-alarm figures (0.007) are too low. Count groups, not members.
- **Day 2's furnace stacks.** The furnace stack reads 0.025 (two members in its first group); the N-stack 0.065. Both
  were shaken in other directions and nearly alike in every member, which this statistic cannot see. A low share
  means "not shown shaken", never "still".
- **Where a report may speak:** at the end of the stack, over 16 planes or more, when at least half the groups have
  a flagged member. That is 0.79 to 1.00 of the groups on the beetle, at most 8 of 46 (0.17) anywhere else. The threshold
  rests on one shaken subject; it should be read as "clearly shaken", not as a calibrated detector.

### 3. The scarab's quick return

- **Same measure, a different and better reference.** W, but against the series' own still frames: single 1 s
  frames at the same position before the release, compared with single 1 s frames after it. For the beetle it is
  four-shot members against n1, the stillest stack of the night, at matching focus. The scarab's reference is the
  cleaner of the two.
- **The figure hides the tail.** In `decay.txt` the medians are within 0.01 of still from 1 to 2 min. But most frames
  stay below the still floor for half an hour (a1: 7 of 9 at 7 to 10 min, 9 of 30 at 20 to 30; a2: 11 of 15 at 15 to
  20 min, 24 of 30 at 20 to 30; the last under the floor at 29.4 and 29.8 min).
- **rig-day2's own measure** (B2 kept, which sees isotropic loss as well): within 5 % from 2 min, within 2 % only
  after 18 to 28 min (two runs).
- **So the honest comparison:** the scarab's loss after a stop is shallow (a few per cent) and lasts 20 to 30 min.
  The beetle's is deep (W 0.88 to 0.91) for at least 11 min, and gone by 16 min once. That is "the beetle responds
  more strongly", not "the scarab settles ten times faster". MEASURED (the counts) / ARGUED (the reading).

### 4. The two designs

- **(a) Standing holds.** By the code, the hold's deadline is written once, when its record is created
  (`hold-desktop.rs`, `deadline` passed to `Lease::create_applying`; `hold.rs` `Lease::create_with`). An adopted
  standing hold keeps it, so (a) cannot hold the house past 90 min (+4 min grace) from the first apply. ARGUED from
  the code read; not tested. Two things the design does not yet cover:
  - **The cap moves into a stack.** A stack that adopts a hold with 10 min of its cap left has the hold released
    mid-stack: the furnace call the design exists to prevent. Before adopting, compare the cap's remaining time
    with the stack's expected time plus a margin. If it is short, say so and release and re-apply (a fresh settle).
  - **Held with no capture running.** Today the house is released at every capture's end. With (a), after the
    owner's last stack the heating stays at 15 until the Capture step is left or for up to 90 min. That is inside
    the agreed cap, but it is a new behaviour, so ask the owner before making it the default.
  - Its benefit on night 3 ("n2 to n4 probably still") rests on the one-still-window inference above. The 6.4 min
    of settles saved is DERIVED and does not depend on the cause.
- **(b) Waiting for measured stillness.** Not supported yet. Whether live view sees this vibration is the open
  question (the slide study found live view reads vertical motion about twice the RAWs). The limits (0.15 px rms,
  0.25 px within 1 s) are guesses. Reusing the warm-up's `max_wait_min` (20 min) ties two meanings to one setting.
  With (a), every wait also spends the hold's cap.

### 5. A report-only verdict built now

- **Statistic:** at the end of a stack, the share of base four-shot groups with at least one member flagged by rule
  2 (unchanged), over at least 16 planes, with the axis most often lost.
- **Threshold:** half the groups (shaken beetle stacks 0.79 to 1.00; everything else at most 0.17). Nothing below
  it: no line. Never during the stack and never over an 8-plane window.
- **Words:** "Something shook the set-up during this stack: in 29 of 32 groups one frame lost detail along y against
  the others. The picture will be softer along y. Re-shoot when the house is quiet." The numbers and the axis come
  from the stack.
- **It must not claim:** that a stack without the line was still (it is blind to shaking equal in every frame:
  day 2's furnace stack, night 2's running furnace); what shook it (the furnace is not shown); how much detail was
  lost (only the absolute check against a reference at matching focus can say); that a retake or leaving frames out
  would help (section 4 of the first pass); or anything about a single frame.

### Labels (second pass)

| Claim | Label |
| --- | --- |
| The thermostat log has no read during any hold or stack; stops and call lengths are inferred | MEASURED |
| One still window among five, the only one with no call before it; 1 in 5 by chance | DERIVED / ARGUED |
| n1 the least shaken; shaken only if equally in every member | ARGUED from MEASURED |
| Scarab frames under the still floor for 30 min; B2 within 2 % after 18 to 28 min | MEASURED (lane and rig-day2 files) |
| Whole-stack share holds out of sample (at most 0.065); 8-plane window fails (0.125, 0.219) | DERIVED (from measured flags) |
| The hold's deadline is set once at apply; (a) can release mid-stack | ARGUED (code read) |
| (b) rests on live view seeing the vibration | UNVERIFIED |

## Third pass: the built report (lane head 8e8ddf48a, code 466f6049a to 3299aa3cb, merged)

**What was run.** `cargo build --release --locked -p strehl-cli --bin strehl` at `8e8ddf48a`, no local change under
`crates`, exit 0, "Compiling strehl-cli"; `strehl 0.1.0-alpha.6 (8e8ddf48a8ce)`, SHA-256 `c9512afd...`.
`cargo test --locked -p strehl-cli --lib -- follow_smear`: 9 passed, 1 ignored, exit 0, "Compiling strehl-cli"
([unit-tests.txt](frame-blur/results/third/unit-tests.txt)). The lane's `r5_replay.py`, unchanged, with this build:
n4 and the day 2 g stack with the switch on, the g stack with it off; a fresh private cache each, capture listings
unchanged ([replays-on.txt](frame-blur/results/third/replays-on.txt),
[replays-off.txt](frame-blur/results/third/replays-off.txt)); the journals compared with the lane's round 5 journals
([rb_cut_compare.py](frame-blur/rb_cut_compare.py)). The quiet flag was absent throughout. No timings.

### 1. The code against the specification

| Item | Code | Verdict |
| --- | --- | --- |
| Statistic | Share of planes whose four-shot group has a flagged member (`stack_line`, `stack_words`) | Matches |
| Member rule | Score under 0.94 and anisotropy under 0.96, four 45-degree sectors, 0.15 to 0.45 cycles per lattice px, 16 witness tiles ranked on member 1 | Matches the lane's rule 2 (its cheap ranking) |
| Thresholds | `2 * flagged >= judged`, `judged >= 16` | Matches (at least half, at least 16) |
| Judged plane | Base tier, four decoded members, a witness verdict ("no witness" planes are not counted) | Matches. Rebuilt groups are counted (their four frames were shot); one-shot planes, highlight and sentinel groups are not |
| Retaken planes | CLI: the line of the group the stack uses (the plane's last complete group) | Matches: the final frames |
| | Desktop: the last base line read for the plane that carries a flag | Differs in one case: when the final group has "no witness", the desktop keeps the superseded group's flag and the CLI does not count the plane. Rare; the two can disagree by a plane |

**Speaking on fewer planes:** no path. **Staying silent wrongly**, by code reading:
- The desktop shows the line only when its checker reaches `Finished`. A checker stopped by "A newer capture
  started", "Turned off" or "No new RAWs for 10 minutes" says nothing, even with every plane judged.
- **An invalid switch value stops the checker.** `STREHL_FOLLOW_SMEAR=1` made `strehl follow` exit 1 before its first
  plane ([invalid-switch.txt](frame-blur/results/third/invalid-switch.txt)). The checker also drives error correction,
  so a typo turns retakes off for that capture. MEASURED. The desktop passes the variable on only when it was itself
  started with it, so this cannot happen by default.
- The words count judged planes: "29 of 32 planes" means 32 judged, which can be fewer than the stack's planes.

### 2. Off is nothing; on changes nothing else

- **Off, by code reading:** the switch is read once (`enabled()`); the tables are built only on the first
  measurement; `check_plane` adds nothing when the switch is false. **MEASURED on the g stack:** the journals with the
  switch off and on have 42 lines each; with the timing fields and the `smear` fields removed, no line differs. The
  off journal carries no `smear` field. Every other cache file (group journal, edge journal, surveys) has the same name
  and SHA-256 in both runs.
- **On:** the smear is computed after the group's verdict and its retake decision and feeds neither. On g, every
  verdict, reason and retake field is equal on and off (above). The measure took 11 to 12 ms of wall time a plane
  on the default workers (median, `smear_seconds`). MEASURED. The pace of a capture is not touched: the checker runs
  beside it.

### 3. The cut

- **Same flags, by this review's own replay:** n4 132 of 132 members and the g stack 88 of 88 carry the same flag as
  the lane's round 5 journals (the plain transform, its own build). The scores and anisotropies are equal to the
  journal's four decimals, the planes judged and flagged are equal (n4 33 / 26 over all lines, 25 of 32 on the planes
  used; g 22 / 3), and n4 speaks with the same line. MEASURED.
- **The transform, by reading:** the two rows packed as one complex row are separated correctly
  ((Z[k] + conj Z[-k]) / 2 and (Z[k] - conj Z[-k]) / 2i). Columns 1 to 127 are weighted 2 and columns 0 and 128 are
  weighted 1, which is right because the sector map is symmetric under negation. The one place where the mirror
  mapping is ambiguous, the Nyquist row and column, lies outside the band (radius 0.5 is more than 0.45).
- **Tile edges and odd sizes:** the transform always works on 256 x 256 tiles, so an odd lattice size only changes
  the grid. The grid keeps every tile inside the lattice (`x + 2T < w`). The equality test covers one square lattice
  whose stride equals its width; the replays cover the decoder's real active window. VERIFIED (replay and reading).

### 4. The words, where and when

- **The claim.** "Moved while shooting: 29 of 32 planes have a frame smeared along one direction. Fine detail is
  likely reduced." It names no cause and gives no advice. A silent desktop says nothing at all, and the CLI's "nothing
  to report ... a smear alike in every frame is not seen" claims no stillness. "Moved" is shown only where the beetle
  reached the threshold. On another subject, fine periodic structure that the four pixel-shift positions render
  differently could read as "moved" (the lane's ARGUED case). That is the claim's weak point; it is not a reason to
  hold it back behind a switch.
- **Where:** only in the desktop's Checks activity, appended to its finished summary after " · ". It is not in the
  in-flight feed, the capture's report, the library or the rendered picture's record.
- **When:** a few seconds after the capture's last plane is checked, so while the specimen is still on the stage.
- **Later:** not there. Followers start only for the capture in progress or a follow-up retake, so opening the
  capture later or restarting the desktop shows nothing. The per-plane flags stay in the checker's journal in the
  cache. ARGUED (code read).

### 5. Resumed, out of order, two checkers

- **Two checkers on one journal:** impossible; `strehl follow` takes an operating-system lock on the run's journal
  and a second one fails.
- **Resumed:** lines are kept by group id. A resume with the switch on counts only the planes whose line carries a
  verdict (the lane's mixed-journal test). The CLI prints the line only when the resumed session has the switch on,
  while the desktop reads the flags from the journal whatever the session.
- **Out of order:** the CLI picks each plane's group by key and is unaffected. The desktop takes the last line per
  plane, which is the final group in normal arrival order. A superseded group checked after its retake (for example a
  late receipt) would win there. Low risk; not shown on disk.

### 6. Verdict

**Fit to merge behind its switch: yes.** Two small changes are worth making first, neither blocking. An unknown
value should leave the checker running (warn and treat it as off). The desktop should drop a plane's flag when the
plane's latest base line carries no verdict.

**Before it could be on by default, a rig night must show:**
- on a stand held still (heating held well before and throughout, the house quiet), three stacks of 16 planes or
  more, on the beetle at its own focus and on one other subject, all silent;
- on one stack started just after a furnace call, the line speaking, with the shake confirmed by the absolute check
  against a still stack at matching focus;
- the checker keeping up with the fastest capture while the PC is busy (rule 51).

The owner must also see the line where it lasts: with the capture, not only in a session's activity list.

### Labels (third pass)

| Claim | Label |
| --- | --- |
| Statistic, thresholds and floor as specified; judged planes as specified | VERIFIED (code read) |
| Desktop and CLI can differ when a final group has no witness | ARGUED (code read) |
| An invalid switch value stops the checker before its first plane | MEASURED |
| Off: journal equal outside timings, no smear field, other cache files equal; on: verdicts and retakes unchanged | MEASURED (g stack) |
| The cut gives the same flags and scores (n4 132 / 132, g 88 / 88) | MEASURED |
| The transform's pairing, weights and band edges are right | VERIFIED (reading, with the replay) |
| The line appears only in the session's Checks summary, seconds after the last plane, not when reopened | ARGUED (code read) |
| Fit to merge behind the switch | ARGUED |

## Fourth pass: round 7 (lane head 34cd5a2c3, merged)

**What was run.** Build at `34cd5a2c3` (`cargo build --release --locked -p strehl-cli --bin strehl`, exit 0,
"Compiling strehl-cli"; no difference under `crates` from the lane's head). `cargo test --locked -p strehl-cli --lib
-- follow_smear`: 11 passed, 1 ignored, exit 0. n2 through `strehl follow` with the switch on and off, each into its
own fresh cache. Then n2 rendered under the default from a copy of each cache, with `rb_render2.py` (rb_render.py plus
`CACHE_FROM`). Evidence in [frame-blur/results/fourth/](frame-blur/results/fourth/). Quiet flag absent. No timings.

1. **The two gaps are closed.**
   - The switch: an unknown value now goes through `switch()`, which turns the check off and says so once. The new
     test `an_unknown_switch_value_is_said_once_and_treated_as_off` would not compile on `8e8ddf48a` (no `switch`),
     so it fails there. It tests the parser, not `run`; the behaviour in `run` is the lane's B7 replay (exit 0).
   - The desktop: a base line without a verdict now removes the plane's earlier flag. The test
     `a_final_group_without_a_verdict_replaces_an_earlier_flag` asserts that plane 1 is no longer judged. On
     `8e8ddf48a` the reader never removed a flag, so the assertion fails there. VERIFIED by reading; the old code was
     not run.
2. **The stored line.**
   - **It can go stale.** The checker writes `stack_smear` only when its session has the switch on and reaches its
     end. The CLI reader takes the last such line in the journal; the desktop prefers the recorded line over the plane
     lines. A later session without the switch leaves the old line standing, and that line then speaks for groups it
     never counted. Examples: follow-up retakes checked by a desktop started without the switch, or by an older build.
     So does a later session that is stopped before its end. ARGUED (code read; not shown on disk). A resumed and
     extended capture checked with the switch on writes a new line, and the newest stands: correct.
   - **Fix before any default:** write the line at the end of every session, with `measured: false` when the switch
     is off, or make readers ignore a `stack_smear` line that has a base plane line after it.
   - **Masters and reports.** The render only prints the words (`merge_cmd`), and the desktop adds a Checks row only
     when they are present. n2 rendered from the checker's cache with the verdict stored and from the cache without
     it: both masters `e064fab2...`, equal to n2's base master. The "moved" line is in the first render's log only.
     MEASURED. With no stored line, no row and no new output, so existing reports are unchanged. ARGUED (code read).
3. **A copied capture or a cleared cache loses it:** acceptable behind a switch that is off. Before it could be a
   default, the verdict must travel with the capture into the library record, without writing inside the capture
   folder.
4. **Verdict: fit to merge behind its switch, yes.** Fix the stale line before any default.

## Fifth pass: round 8 (lane head 40ad3a92d, merged; a reading, nothing run)

The rule. `stack_record` lists the `(plane, group)` pairs it counted. `RecordTracker` keeps each plane's last base
line in journal order. A record stands only if no plane line follows it and its pairs equal those last groups; the
last record that stands wins.

- **Every reader is covered.** The desktop's Checks summary (`Progress::smear_words` through the tracker),
  `strehl stack`'s row (`merge_cmd` through `recorded_words`, the same tracker) and therefore the report rebuilt for
  a reopened capture (it shows the render's row) all share one rule. My stale case (a later session without the
  switch adds a plane line) now retires the record everywhere. The four named tests exist (`a_retake_after...`,
  `a_capture_extended_after...`, `a_later_session_with_the_switch_off...`, `of_two_records...`). Records written by
  round 7, which have no `planes` list, never stand. ARGUED (code read).
- **Recount against none.** With no standing record, the desktop recounts from the plane lines and may still speak,
  while a render shows nothing. The owner could see "Moved while shooting" in Checks at the end of the capture and
  not find it in the picture's checks. The difference only ever errs toward saying nothing, and a missing line
  claims no stillness. It is acceptable behind the switch; before a default, use one rule in both places (the
  desktop should also show nothing once a record has been retired).
- **One fresh record that never stands.** When a plane's last group never completes, the checker writes an
  `incomplete` line for it. `finals` then holds that group, while the record lists the last complete group, so the
  checker's own record never stands. The result is silence in the render and a recount on the desktop. The fault is
  safe in direction, but the rule should count the same groups as `used`.
- **What the listed groups cannot see.**
  - A plane deleted from the capture after the record: the journal still holds its lines, so the record stands and
    counts one plane too many.
  - A capture moved or copied to another path: its journal is a different file, so there is no record.
  - A journal cleared and checked again: no record until the new session ends. Truncated at the tail: the record is
    lost, so silence.
  - A journal rewritten in another order, with the same groups last: the record stands, correctly.
  Only the deletion case can make the record speak for a capture that changed. Thin deletion is not built today.
- **Verdict: merge behind the switch, yes.** Before any default: one rule for the desktop and the render, `finals`
  taken from the groups the stack uses, and the record checked against the capture's current planes.

## Sixth pass: rig night 4's smear result (lane rig, `impl/rig-day2` at 2f0375b28)

Read: `rig-night4.md` and `rig-night/results/night4/` at 2f0375b28. The lane's per-frame score rows were in its
scratch only (`rig-night4\s\score\*.json`); they are copied, unchanged, to
[results/night4/lane-rows/](frame-blur/results/night4/lane-rows/) so that this record keeps them. Re-measured from the
RAWs: the two kept blocks C7 (`caps\night4\stack-1797160264562-33580`, 32 frames) and F-on 2
(`...-1797164725806-33580`, 96), and night 3's n1 and n3. This review's `rb_measure.py` was used unchanged, with
`strehl-raw-archive.exe` from the accept payload. Scripts: [rb_n4score.py](frame-blur/rb_n4score.py),
[rb_n4points.py](frame-blur/rb_n4points.py), [rb_n3pointdir.py](frame-blur/rb_n3pointdir.py),
[rb_n4timeline.py](frame-blur/rb_n4timeline.py); results in [results/night4/](frame-blur/results/night4/). Captures
read only; no render; no timings.

### Verdict

**Stands, with stated limits.** Running the furnace smears the beetle badly: every frame shot with it running (128 of
128, in two forced runs) loses most of its detail along one direction (Qa 0.37 to 0.40 against still frames). Frames
read still again 10 to 12 min after it stops (one full series and two partial ones). With the furnace held off, a GPU
render loop and the lamp on for 1 h 24 min do not smear.

It does not show which part of the furnace does it: the burner, the blower, warm air on the pinned specimen, or the
house's structure. It does not show whether the stand or the specimen moves. The direction (about 72 degrees) and
"worst 5 to 8 min after the stop" do not stand as stated. A soft block 53 min after the last run (A3) is unexplained.

**For the owner, established:** "On night 4, turning the furnace on smeared every frame of the beetle badly, twice,
and the frames came back sharp about 10 minutes after it stopped. With the furnace held off, the PC's load and the
lamp made no difference."

### 1. Re-measured from the RAWs

| Block | Against | Median Qa | p10 | Share under 0.970 | Lane |
| --- | --- | --- | --- | --- | --- |
| F-on 2 | C7's first group (the lane's reference) | 0.365 | 0.265 | 1.00 | 0.365 |
| F-on 2 | all 32 frames of C7 | 0.369 | 0.267 | 1.00 | - |
| F-on 2 | n1 (62 743) | 0.343 | 0.251 | 1.00 | 0.343 |
| C7 | n1 | 0.917 | 0.900 | 1.00 | 0.917 |
| C7 | C7's first group | 0.991 | 0.975 | 0.03 | not scored |
| C7 | the other seven groups of C7 (its own null) | 1.003 | 0.984 | 0.00 (min 0.974) | not scored |

Frame by frame, the lane's values reproduce exactly (largest difference 0.000 over 96 frames against C7 and 128 against
n1). That only confirms the arithmetic: it is the same code ([score-review.txt](frame-blur/results/night4/score-review.txt)).
MEASURED.

**A second measure that shares nothing with the spectra** ([points-summary.txt](frame-blur/results/night4/points-summary.txt)).
150 bright points found on C7's member-1 median image; per frame, their second moments against that image after the
frame's shift is removed.
- C7: the smear length along its main axis is 0.95 photosites median, p10 to p90 0.28 to 1.31. That is the floor;
  its direction is random.
- F-on 2: 7.1 photosites (5.97 to 8.10), a lower bound because the 8 px disc truncates long smears. Direction 86.8
  degrees (p10 to p90 85.3 to 90.8). Frame-to-frame image shift: y sd 4.0 lattice px, x 1.1; C7 0.27 and 0.27.
- So while the furnace runs, the image moves several photosites along y during each exposure and by up to about 10
  lattice px between frames. MEASURED.

### 2. The reference and the line

- **Switching from n1 to C7 is sound.** n1 is a different night and focus: C7 reads 0.917 against it, and the lane's
  own control showed n1's planes at plus or minus 36 units reading 0.900 to 0.954. Choosing C7 after seeing the data
  is a post-hoc choice, but C7 was the block the design meant as settled (24 min after a stop, in-group share 0).
- **But the lane's "C7" is C7's first group only.** That group reads C7 itself 0.01 low. Every Qa against it
  is about 1 % low against all of C7: the ratio is 1.010 to 1.012 frame by frame (MEASURED), so it can be corrected.
- **The line.** C7 against its own other groups reads at least 0.974. So 0.970 sits right at the floor of the null,
  and the lane never measured that null (C7 was not scored against itself). The later still blocks read above C7:
  E 1.025, F-off 7 1.029, about 1.035 to 1.04 against all of C7. Either C7 is itself a little soft, or the scene
  or focus drifted during the night. The still level is therefore uncertain by about 0.03.
- **Do the verdicts move?** Not the big ones. F-on 1 and 2 read 0.37 to 0.40 under any reference, and the still
  blocks read 0.99 to 1.04. The mild verdicts are only about as large as that uncertainty: F-off 1 to 3 at 0.95 to
  0.98 against all of C7, and A3, a third of whose frames are under 0.970 under any of the lines (0.95 to 0.98) and
  references tried ([timeline.txt](frame-blur/results/night4/timeline.txt),
  [reference-shift.txt](frame-blur/results/night4/reference-shift.txt)). MEASURED.

### 3. The causal claim against the thermostat

- **The record.** The thermostat was read every 30 s, its own equipment state. Running periods during the scored
  night: 02:45:43 to 02:46:43 (a natural call at a hold release), 03:44:53 to 03:49:40 (forced), 04:22:35 to
  04:28:34 (a natural call at item 4's release, then forced to 23 at 04:24:23).
- **Frames with the furnace running:** 128, every one soft, and deep (Qa 0.37 to 0.40). Nothing else of the night
  comes within 0.5 of that. No still frame was shot with the furnace running. MEASURED.
- **Soft frames with the furnace idle for more than 12 min:** 79 of 824. 36 are in A3 (03:39, 53 min after the
  last run, a third of its frames, the first block after the GPU loop ended at about 03:38). The rest are scattered
  at 3 to 11 % per block, against a C7 null of 0 %. That is not "exactly" the furnace's minutes: a mild softness also
  occurs with the furnace idle, and its cause is unknown. MEASURED.
- **Shift test.** Moving the three running periods together by every offset over 15 min (99 offsets), none matched
  the soft frames as well as the real times. Windows of 8, 10 and 12 min give agreement 0.87, 0.89 and 0.82 against
  a shifted maximum of 0.70 to 0.75. With three events the null is coarse. The case rests on the deep effect
  repeating on, off, on with returns to still between. MEASURED / ARGUED.
- **What else changed at the forced runs:**
  - The set-point: hold released to 21, then 23.
  - The burner, the blower and warm air from the vents, all together; the thermostat's state cannot separate them.
  - The lane's own thermostat commands.
  - Time since the last block, 2 to 3 min both times.
  - Not the GPU load: it ended at 03:38 and 04:23:45, before F-on 1 and F-on 2. Not the lamp: on throughout.
- **Block A (and C1)** also followed the lamp's switch-on at 02:48. Its decay is confounded with the lamp's first
  20 minutes; the forced runs are not.
- **Shown:** turning the furnace's equipment on shakes the beetle badly, and stopping it ends that within about
  10 min.
- **Not shown:** burner against blower against moving air; stand against pinned specimen (no rigid target; R was
  not shot). The large frame-to-frame shifts along y (sd 4 lattice px) fit a large, softly held object being pushed
  about, for example the specimen on its pin in moving air, as well as a stand mode. ARGUED.

### 4. The decay

| Series | Last soft block (minutes after the stop) | First still block | Spread |
| --- | --- | --- | --- |
| F-off after F-on 1 | F-off 3, 8.0 (0.938) | F-off 4, 10.6 (1.019) | one series, 8 groups a block |
| A, C after the natural run (n1-calibrated; lamp confound) | C1, 9.2 (0.951) | C2, 11.8 (1.000) | one series |
| after F-on 2 | none shot before E | E, 11.1 (1.025) | one point |

- **"Still from about 10 min" rests on two series and one point.** The boundary falls between 8 and 12 min.
- **Waiting time I would defend:** 15 min after the furnace last ran, and longer while unproven. Night 3's n4 was
  shaken up to about 11 min after a call, and A3 shows that waiting does not guarantee stillness.
- **"Worst 5 to 8 min after the stop":** F-off 2 and 3 against F-off 1 differ by -0.031 in median, group-bootstrap
  90 % interval -0.046 to -0.002, in one series ([decay-bootstrap.txt](frame-blur/results/night4/decay-bootstrap.txt)).
  It is suggestive, not established, and the cause the lane offers (blower run-on) is untested.

### 5. Direction

- **The 72 degrees is the spectral fit's, outside its range.** The fit assumes a short smear (quadratic transfer).
  At 7 photosites the transfer passes its first zero inside the fitted band, and the fit swings: 71.5 to 72.3
  degrees here, against 86.8 from the point moments on the same frames.
- **Night 3 measured the same absolute way** (n3 against n1 at the same plane) reads 81 to 82 degrees for deep
  smears and 71 for mild ones. In-group it reads 92 to 95. With points, in-group, 96.9 degrees (quartiles 84 to 112;
  [n3-pointdir.json](frame-blur/results/night4/n3-pointdir.json)).
- **So both nights smear close to the sensor's y axis** (within about 5 to 10 degrees). The difference "72 against
  93 to 95" comes from method and depth, not from mechanism. Direction does not separate the two nights' causes.
- **Does tonight explain n2 to n4?** It makes the furnace the leading candidate. n2 to n4 sat 2 to 11 min after
  calls and read about 0.91 against n1, like tonight's post-run blocks, not like the running ones. It does not
  close the case: night 3's call lengths and stops are inferred, and A3 shows a mild softness without the furnace.

### 6. The report switch

- **Silent:** C7 and F-on 1 (8 planes, under the floor); item 4 (40 planes, under load).
- **Speaks:** F-on 2 (20 of 24).
- **Not replayed** (frames deleted): A, A2, B, A3, D, E and the F-off blocks. Whether it would have spoken on A is
  unknown. Its in-group share there (0.34 by this review's M, not the report's rule 2) is like n2 to n4's (0.30 to
  0.32 by M), which spoke at 25 to 32 of 32, so it probably would. UNVERIFIED.
- **It matters for the tail, not for the furnace itself.** The report is built to catch the running furnace and did.
  It is not built to catch a mild post-run or idle softness (F-off 1 to 3, A3) and should not be read as clearing it.

### 7. What the deleted frames take with them

The lane's rows keep, per frame: Qa against n1, A and C7's first group; theta; and in-group Qg. They are enough for
medians, shares, the timeline and the decay. They are not enough for:
- a better reference (all of C7, corrected here by the measured constant ratio);
- the point measure and its direction;
- a replay of the report;
- crops;
- checking A3's softness for a cause (direction, whether it sits in one region).

F-on 1 is gone, so of the running blocks only F-on 2 can still be checked.

### Labels (sixth pass)

| Claim | Label |
| --- | --- |
| Kept blocks reproduce exactly (same code) | VERIFIED |
| Running furnace: every frame deeply soft, twice; no still frame with it running | MEASURED |
| Still again 10 to 12 min after a stop (two series, one point) | MEASURED |
| GPU load and the lamp on 1 h 24 min do not smear | MEASURED |
| C7's self-null 0.974 minimum; the lane's reference about 1 % low; still level uncertain by about 0.03 | MEASURED |
| A3 soft 53 min after the last run; cause unknown | MEASURED / UNVERIFIED |
| Smear about 7 photosites along about 87 degrees while running; 72 degrees is a fit artefact | MEASURED (points) / ARGUED |
| Worst at 5 to 8 min after the stop | suggestive, one series |
| Burner, blower or air; stand or specimen | UNVERIFIED |
| The report would have spoken on A | UNVERIFIED |

## Seventh pass: rounds 9 and 10 (lane head b7b8c06f4, code a0f67506b, merged)

**What was run.**
- Release builds of `strehl` at main `ad23627cc` (a detached worktree in this review's scratch, removed after) and at
  the lane's code. A shared target folder let cargo reuse main's `strehl-cli` for the second build: "Finished in
  0.27s", no "Compiling strehl-cli", both executables `dc348954...`. The lane's build was therefore redone in its own
  target folder ("Compiling strehl-cli", `strehl 0.1.0-alpha.6 (b7b8c06f4c48)`, `5290d882...`;
  [builds.txt](frame-blur/results/seventh/builds.txt)).
- `cargo test --locked -p strehl-cli --lib -- follow_smear`: 20 passed, 1 ignored, exit 0.
- n2 of night 3 through `strehl follow` three times, each into a fresh private cache: main with the switch off, the
  lane's build with it off, and the lane's build with it on.
- Five renders under the default with the switch unset ([rb_render2.py](frame-blur/rb_render2.py) strips every
  `STREHL_*`), each from a copy of a checker's cache or a fresh one; GPU lock taken per render.
- The library copy built as the desktop keeps it ([rb_libcopy.py](frame-blur/rb_libcopy.py)). A same-named and a
  renamed copy of n2 made of hard links ([rb_copycap.py](frame-blur/rb_copycap.py)); the source listing was unchanged.
- No timings. The quiet flag was absent and `Wow.exe` was not running.

### Verdict

- **Fit to merge behind the switch: yes.**
- **Standing between this and a default-on report:**
  - the short-stack statistic;
  - the "half" line, calibrated only against stacks whose stillness is argued;
  - a render that still speaks from a stored record with the switch off;
  - a rig session that keeps its frames.

### 1. The short-stack rule

- **On the lane's own data, the group count at 8 planes has no room above the line.** The shaken stacks' quietest
  8-plane windows hold 6 flagged planes, and the line is 6.
- **The same windows counted by flagged members separate twice as widely**
  ([rb_windows.py](frame-blur/rb_windows.py), [windows.txt](frame-blur/results/windows.txt); every member's rule 2
  score from the replay journals and the round 1 member files):

| Statistic over 8 consecutive judged planes | Shaken (F-on 1 and 2, n2 to n4): quietest window | Still or unknown (C7, item 4, n1, held, dense, product, B5): busiest | Room |
| --- | --- | --- | --- |
| Planes with a flagged member (built; line at 6) | 6 | 4 | 2 below the line, 0 above |
| Flagged members, of 32 | 9 | 4 | 5 (a line at 7 leaves 2 each side) |
| Median weakest-member score | 0.932 | 0.944 | 0.012 |

  MEASURED. One subject's shaken stacks, so the member line is no better calibrated than the plane line; it only
  has room.
- **Short still stacks the lane did not have.** On the eight stacks of my first pass ([oos.txt](frame-blur/results/oos.txt)),
  no 8-plane window reaches the plane line. The busiest are the g stack, planes 0 to 7 (3 planes, 4 members), and the
  N-stack, planes 8 to 15 (3 planes, 7 members). Under a member line at 7 the N-stack window would speak. It was shot
  with the furnace running, so that would be a true line, but it shows the member line's room is two members at
  most. DERIVED from the measured flags.
- **Is a short-stack verdict worth having?** The owner's stacks are 16 planes or more. Short ones are tests, and the
  report speaks on them only by a margin of zero (planes) or two (members). Keep it behind the switch. Before any
  default, count members rather than planes, or drop the short band.
- **The 8-plane wording** ("Moved while shooting: 6 of 8 planes have a frame smeared along one direction. Fine detail
  is likely reduced.") claims no more than it shows. At exactly the line it is right to say "likely".

### 2. Item 4 and the "half" line

- **Its frames are gone** (only `events.jsonl` and `manifest.json` in `caps\night4\item4-records`), so neither my
  absolute measure nor the point measure can score it.
- **What remains supports the lane's reading as mild real movement.** The checker's journal shows 12 flagged members,
  all along y, at 0.886 to 0.937. 29 of 40 planes have their weakest member losing along y (0.80 of the planes,
  against n1's 0.41). The flags spread over members 1 to 4 and planes 2 to 38. The furnace had been idle 28 min.
  Night 4 showed the same idle-time softness absolutely in A3 (a third of its frames under the still range, 53 min
  after the last run, sixth pass). ARGUED, as the lane says.
- **What that does to "half".** If item 4 moved, the report speaking on such a stack would be true but mild, and
  "half" separates moved from still. If it was still, still stacks reach 0.41 over 17 planes, 0.09 under the line,
  and independent planes at its rate (0.28) reach half in 16 planes 5 % of the time (the lane's figure). Either way,
  "half" is calibrated on one shaken subject and on still stacks whose stillness is argued or measured against
  another night. A default-on line needs stacks known still by an absolute measure, with their frames kept, on at
  least two subjects.

### 3. The stored verdict: stale cases, the library copy, off

- **The library copy is keyed by folder name and checked against the capture.** MEASURED
  ([render-moved-lines.txt](frame-blur/results/seventh/render-moved-lines.txt)):
  - A renamed copy of n2 (fresh cache, library file named) says nothing; a same-named copy in another folder says
    "29 of 32".
  - Both masters `78d9043f...`.
  - A copy elsewhere is validated against its own planes and group ids, so another capture with the same name would
    need the same camera group ids to be mistaken for it.
- **Concurrent writers.** The file is read, changed and renamed over whole, without a lock. Two desktops keeping
  verdicts at once lose one entry (silence, not a wrong line). A corrupt file, or one over 32 MB, is read as empty
  and rewritten with one entry, losing the others (silence). The store path is process-wide and set when a catalog
  opens. Acceptable behind the switch. ARGUED (code read).
- **Round 8's records are read as complete.** A plane whose group is not complete now then fails
  `stands_for_capture`, so the error can only run toward silence.
- **A retake the record never saw** retires it when the retake completed (another group id). When the retake is
  incomplete, the stack still uses the old group, so the record stands and is right.
- **Off is not nothing.**
  - The journals and cache files are equal: main and the lane's build with the switch off wrote 32 journal lines each,
    none differing outside the timing fields, no smear field, and the 34 other cache files share names and SHA-256.
  - The masters are equal: main and the lane's build with the switch off both rendered `78d9043f...`.
  - But with a stored record in the engine cache and the switch unset, the lane's build printed "Moved while shooting:
    29 of 32 ..." and the master was still `78d9043f...`. MEASURED.
  - The render reads, and on finding a record checks, the verdict whatever the switch says. Only the library file and
    the desktop's own end are gated. That reading has been there since round 7, and the desktop's run record shows
    the render's line.
  - So a desktop that once ran with the switch on keeps showing those captures' lines after it is turned off, and
    every render with the switch off still reads and parses the checker's journal. Before a default, gate the
    render's read on the switch, or state that a stored verdict outlives the switch.
- **The render's extra reads (rule 51, rule 53).**
  - Per render pass it reads the checker's journal (n2: 33 KB, about 1 KB a plane). When a record exists, it also
    reads `events.jsonl` and the receipts: n2 240 and 52 KB; the largest capture in the owner's library (by size
    only, read only) 2.6 and 0.6 MB.
  - Parsed line by line, that is milliseconds to tens of milliseconds and a few tens of MB at most, against a render
    of minutes and tens of GB. DERIVED; not timed.

### 4. What a default-on report still needs

1. A short-stack statistic with room (flagged members), or no short band.
2. The render's read gated on the switch, or a stated rule that a stored verdict outlives the switch.
3. A rig session that keeps its frames:
   - still stacks of two subjects, scored absolutely;
   - one stack after an idle-time softness like A3 or item 4;
   - one furnace-shaken stack.
   The report must stay silent on the first, be explained on the second and speak on the third.

### Labels (seventh pass)

| Claim | Label |
| --- | --- |
| Off: journals equal outside timings, other cache files equal, masters equal (main against the lane) | MEASURED |
| With the switch unset, a stored record still speaks through the render | MEASURED |
| Library copy: renamed silent, same-named speaks, masters equal | MEASURED |
| Member counts separate short windows (9 against 4) where plane counts do not (6 against 4, line 6) | MEASURED |
| Item 4 is mild real movement | ARGUED (frames gone) |
| Concurrent writers lose an entry; a corrupt file is rebuilt empty | ARGUED (code read) |
| The render's extra reads are small | DERIVED |

## Eighth pass: round 11 (lane head d26bf4b88, code b53ee667f, merged)

**What was run.**
- One release build at the lane's code ("Compiling strehl-cli", `strehl 0.1.0-alpha.6 (d26bf4b8888c)`, `71563066...`,
  no difference under `crates` from b53ee667f; [eighth/](frame-blur/results/eighth/)).
- `strehl follow` on n2 with the switch on and off, and on F-on 2 (night 4) with it on, each into a fresh private
  cache.
- Six renders under the default; every `STREHL_*` stripped and the arms added. Masters hashed and deleted, and each
  capture's listing unchanged.
- This review's absolute measure on night 2's N-stack and N-stack-2 ([rb_nstack.py](frame-blur/rb_nstack.py)).
- No timings. Quiet flag absent.

### Verdict

**Fit to merge behind the switch into the next candidate: yes.** Off is now nothing in every case tried. The short
band's member line leaves the room the lane states. One wording point is open before any default.

### Off, typo, on (MEASURED; [render-moved-lines.txt](frame-blur/results/eighth/render-moved-lines.txt))

| n2 render | Cache | Library file named | Switch | Line | Master |
| --- | --- | --- | --- | --- | --- |
| 1 | the checker's, switch off (no record) | no | unset | none | `78d9043f...` |
| 2 | the checker's with a stored record | yes | unset | none | `78d9043f...` |
| 3 | the same | yes | `1` (mistyped) | none, no failure | `78d9043f...` |
| 4 | fresh | yes | `on` | "29 of 32" from the library copy | `78d9043f...` |

| F-on 2 render (my choice) | Cache | Switch | Line | Master |
| --- | --- | --- | --- | --- |
| 5 | the checker's with a stored record | unset | none | `4597db7f...` |
| 6 | the same | `on` | "20 of 24" | `4597db7f...` |

- **Logs.** Renders 2 and 3 against render 1, sorted, with numbers and paths masked: 1 635 lines each, differing only
  in the wrapper's own header (the arms it was given). The engine printed nothing more and nothing less.
- **Masters.** `78d9043f...` is main's n2 master as measured in the seventh pass, so off matches main in pixels.
- **Reads.** The gate is the first statement of `recorded_words` (`enabled_or_warn` before `journal_in`), so off reads
  neither the journal nor the capture's records. VERIFIED by reading; reads were not traced.
- **The desktop.** `render_env` gives a render the switch and the library file only when the desktop's own switch is
  on. `settle` already returned before any read with it off. ARGUED (code read). The desktop tests were not run in
  this pass (one build).
- **Outside the feature:** nothing. The diff touches `follow-smear.rs` and its tests, `capture-checks.rs` and its
  tests, and `jobs.rs`, where the render's environment is set.

### The short band's member line

- **Room, confirmed** ([rb_windows2.py](frame-blur/rb_windows2.py), [windows2.txt](frame-blur/results/windows2.txt);
  the stacks with every member's score). The line is 7 members over 8 planes: still or unknown stacks reach at most
  4, shaken at least 9. That is the lane's "3 below, 2 above". Longer windows leave more room: 9 to 15 planes, 3 to
  6 below and 2 to 5 above. No still window and no furnace stack in that set speaks. One subject's shaken stacks.
- **The N-stack window** (planes 8 to 15, 7 flagged members, so it speaks as an 8-plane capture). Against N-stack-2,
  the same plan held still to plane 25 ([nstack-window.txt](frame-blur/results/nstack-window.txt)):
  - the window reads a median Qa of 0.972 (p10 0.922);
  - planes 0 to 7 read 0.978 and planes 16 to 25 read 1.014;
  - the scarab's own null (each N-stack-2 member against its other three) spans 0.917 to 1.065 (1st to 99th), with a
    minimum of 0.909, and 9 % of the window's frames fall below that minimum.
  So the window is at most mildly softer than still, within the scarab's wide null. A line there would not be shown
  true. Call it unconfirmed, not a true line. MEASURED / ARGUED.
- **The words can mislead.** The rule counts members and the line counts planes. Three planes with three flagged
  members each (9, over the line) say "3 of 8 planes have a frame smeared", while six planes with one each (6, under
  it) say nothing. The displayed number is not monotonic in the verdict: an owner would read "3 of 8" as milder than
  a silence that hid "6 of 8". In the short band, count what the rule counts, for example "9 of the 32 frames in 8
  planes are smeared along one direction". DERIVED.

### Labels (eighth pass)

| Claim | Label |
| --- | --- |
| Unset or mistyped: no line with a stored record and a library file; logs equal; masters equal to main's | MEASURED |
| On: the line from the record and from the library copy alone | MEASURED |
| Off reads nothing | VERIFIED (code read) |
| The desktop gives the switch and the library only when on | ARGUED (code read; tests not run here) |
| Member line: 3 below and 2 above at 8 planes; more room longer | MEASURED (stored flags) |
| The N-stack window is not shown to be a true line | MEASURED / ARGUED |
| Planes in the words against members in the rule can mislead | DERIVED |

## Ninth pass: rounds 12 and 13 (lane head 53b14a481, merged)

**What was run.**
- One release build at `53b14a481` ("Compiling strehl-cli", `strehl 0.1.0-alpha.6 (53b14a481e81)`, `ff2e8a0c...`;
  [ninth/](frame-blur/results/ninth/)).
- An 8-group capture made from F-on 2's first eight groups by the lane's `r10_prefix.py` (hard links; source
  unchanged), and n2, each through `strehl follow` with the switch on.
- Four renders under the default from copies of those caches, with the switch on and unset.
- The round 13 line against every 8 to 15 plane window ([windows3.txt](frame-blur/results/windows3.txt)).
- No timings. Quiet flag absent.

### Verdict

**Fit to merge behind the switch: yes.** The lane's own condition stands and should be kept: a default-on report
carries no short band until a rig night gives short stacks scored absolutely.

### Checks

- **The wording as it shows.** MEASURED; [render-moved-lines.txt](frame-blur/results/ninth/render-moved-lines.txt).
  - The checker and the render on the 8-group F-on 2 capture both say "Moved while shooting: 13 of the 32 frames in 8
    planes are smeared along one direction. Fine detail is likely reduced." The render prints it once per pass, as
    before.
  - The record behind it holds judged 8, flagged 6, flagged members 13.
  - n2 still says "29 of 32 planes have a frame smeared along one direction".
  - Each line now counts what its rule counts, so the earlier non-monotonic reading ("3 of 8 planes" speaking where
    "6 of 8" stayed silent) is gone.
- **Off, one case.**
  - n2 with a stored record and the switch unset: no line, master `78d9043f...` (main's).
  - The 8-group capture: no line unset; `da668244...` both ways, the same as the lane's round 10 prefix master.
  - MEASURED.
- **Older stored records** (code read).
  - Every reader (render, CLI reader, desktop summary, library copy) now derives the words from the record's counts
    by the current rule: `record_words`, with the stored `words` ignored.
  - A record of 16 planes or more reads as before.
  - A round 11 short record is judged again at one in four. It can only fall silent where it spoke at one in five,
    never claim more, since its counts were made by the same member rule (0.94 / 0.96, unchanged since round 5).
  - A round 10 short record has no member count. It still stands and is still copied to the library, but it says
    nothing. So it leaves itself behind on disk, silent and harmless, and while it stands the library copy is not
    consulted for that capture (it would hold the same record).
- **The one-in-four line** (8 of 32 frames over 8 planes, up to 15 of 60), against the stored flags:

| Window | Line (frames) | Still stacks' busiest | Night 2's N-stack (unconfirmed) busiest | Shaken stacks' quietest |
| --- | --- | --- | --- | --- |
| 8 planes | 8 | 4 (room 4) | 7 (room 1) | 9 (room 1) |
| 9 to 15 | 9 to 15 | 5 to 7 (room 4 to 8) | 8 to 9 (room 1 to 6) | 10 to 17 (room 1 to 3) |

  MEASURED (stored flags). The lane's "one frame each side at 8 planes" is right. On the shaken side the room
  stays 1 to 3 frames at every length, so a shake a little milder than night 3's or night 4's would be silent in a
  short stack. One subject. Hence: no short band in a default-on report yet.
- **Outside the feature.** The diff touches `follow-smear.rs` and its tests, one call in `capture-checks.rs` (to
  `record_words`) and its test, and a test in `run-record-tests.rs`. Nothing else.

### Labels (ninth pass)

| Claim | Label |
| --- | --- |
| Short line states frames; 16-plane line unchanged | MEASURED |
| Off: no line with a stored record; masters equal to main's and the lane's | MEASURED |
| Older records are reworded from their counts by the current rule; round 10 short records are silent | VERIFIED (code read) |
| One in four: room 1 above at 8 planes; 1 below against the N-stack, 4 against the still stacks | MEASURED |

## Tenth pass: round 14 (lane head ff3c24ea5; default on and the settle time)

**What was run.** No build and no render.
- This review's spectra (`rb_measure.py`, unchanged) on night 5's A1, A2, A3, S-on and S-after
  (`caps\night5\stack-17972{45186087,46709362,47185209,47975739,48580275}-52011`, read only).
- [rb_n5.py](frame-blur/rb_n5.py) for the reference and focus controls; [rb_n5crop.py](frame-blur/rb_n5crop.py) for
  the native crop.
- The structure of one frame of each of the owner's 21 captures that have judged planes
  ([rb_structure.py](frame-blur/rb_structure.py), `D:\StrehlCaptures`, read only), and planted smears in the two most
  one-directional ones ([rb_plants14.py](frame-blur/rb_plants14.py), the lane's own plant and detector code).
- The owner's capture of 2026-11-29 looked at in its frames ([rb_owner_panel.py](frame-blur/rb_owner_panel.py)).
- Evidence in [results/night5/](frame-blur/results/night5/) and [crops/](frame-blur/crops/). No timings.

### Verdict

**The default-on case for stacks of 16 planes or more stands**, with these limits:
- the true cases are one subject;
- the settle figure is not ready to shorten;
- the timing run owes its cells (below).
**The 8 to 15 band stays behind the switch.** I found no failing case for the long band. The structure test, the one
untested input the lane named, does not make it speak, though on a subject ruled along y it brings a still stack
within 0.06 of the line under a half-photosite smear of one frame per group.

### 1. The 0.55 and 0.93 (MEASURED; [n5.txt](frame-blur/results/night5/n5.txt))

- **Reproduced and robust to the reference.**
  - S-on 0.550, 0.546 or 0.566 and S-after 0.929, 0.924 or 0.926, against member 1 of A1 and A3 (the lane's), all
    eight members of A1 and A3, or A1 alone.
  - A2, outside every reference: 1.013, 1.013 and 1.009.
  - S-on and S-after are exactly A1's focus positions, at A1's 1 s.
- **Time alone does not make 0.93.** A3 against A1 alone (30 min apart): 1.004.
- **Nor does a small focus difference.** A2 against the reference of a neighbouring plane reads 0.995, 1.005, 1.024
  and 1.039 at -18, -9, +9 and +18 focus units. Qa compares y with x, so defocus moves it only a few hundredths here.
  0.93 is a real one-axis loss, not a focus or region mismatch.
- **At native scale** ([crops/n5-still-still-after.png](frame-blur/crops/n5-still-still-after.png); plane 3, focus
  62 626):
  - A is A1 member 1 (`frame-000013`), B A2 member 1 (`frame-000013`), C the S-after frame nearest the block median
    (`frame-000015`, member 3, Qa 0.929);
  - 384 x 384 lattice px at lattice origins (2176, 3328), (2181, 3322) and (2178, 3322); one transform, linear over
    A's 99.9th percentile (912.5 DN).
  - By eye I cannot tell C from A and B. Like the eye test of the first pass (nothing below about 0.85 was seen),
    0.93 is a few per cent of fine detail along one axis: measurable, not visible in one frame.
  - The running furnace's 0.4 to 0.55 is visible (the lane's crop).

### 2. The untested false alarm: one-directional structure

- **The most one-directional of the owner's captures** (the strongest of the four sectors over the weakest, median
  over the 16 strongest tiles; [structure.json](frame-blur/results/night5/structure.json)) is the 2026-12-07
  butterfly, `stack-1796648455445-2293`: 7.3 times, mostly along 45 degrees. Next are `-1795371396674-6430` (6.1),
  `-1796590004308-2293` (5.6) and the two most ruled along y, `-1794689780304-11226` (4.6) and `-1794786793543-11226`
  (4.1). The ordinary subjects read 1.1 to 1.9.
- **What the report reads on them** (the lane's replays):

| Capture | Whole stack | Busiest 16 or more |
| --- | --- | --- |
| Butterfly | 0 of 99 | - |
| `-1794689780304` | 8 of 79 (0.10) | 0.33 |
| `-1794786793543` | 12 of 196 (0.06) | 0.19 |

  The two ruled along y, the furnace's own axis, carry the most flags of any owner's capture, but stay well under
  half. No false line.
- **Planted along y** in one frame per group, 16 middle planes ([plants14.json](frame-blur/results/night5/plants14.json)),
  as groups with a flagged frame:

| Planted box length (photosites) | Butterfly | `-1794689780304` (ruled along y) |
| --- | --- | --- |
| none | 0 of 16 | 4 of 16 (0.25) |
| 0.5 | 5 of 16 | 7 of 16 (0.44) |
| 1, 2, 4, 8 | 16 of 16 each | 16 of 16 each |

- **What that means.**
  - On both, a smear of one photosite in a single frame per group crosses the line everywhere.
  - On the subject ruled along y, the line has 0.25 of room unplanted, and half a photosite in one frame per group
    leaves 0.06.
  - Every line there would still be a true one (something did smear). But the margin on such subjects is set by
    their structure, not by the beetle's 0.31.
  - The plant is one frame of four smeared by a box. A real shake moves all four by different amounts (round 1's
    caveat). It cannot show a pattern the four pixel-shift positions render differently: a ruled grating test
    (the lane's proposal) is still owed. MEASURED / ARGUED.

### 3. The owner's capture of 2026-11-29: it moved

- **Panels** ([crops/owner-1129-plane023-members.png](frame-blur/crops/owner-1129-plane023-members.png),
  [-plane045-](frame-blur/crops/owner-1129-plane045-members.png); members 1 to 4, native 128 x 128 lattice px at 3 x,
  origins in [owner-panels.json](frame-blur/results/night5/owner-panels.json)):
  - plane 23: member 2 (0.509) has its glints drawn into streaks and its bright diagonal doubled;
  - plane 45: member 4 (0.426) has the bright horizontal rule smeared thick along y.
  - The other members are sharp.
- **The checker's own group check said so too.** In the stretch, groups were demoted for whole-photosite slips
  ("offsets (0, -2), (1, -1), (1, 0) do not cover the four CFA parities") and for witness tiles disagreeing by 0.5 to
  1.6 px. Those are displacements between frames, the gate's own evidence of movement.
- **So the stretch moved**, both between frames and, in the flagged frames, during them. MEASURED (by eye and the
  checker's lines; cause unknown). The report was right to be close to speaking there (0.75 over 16 planes), and
  right to stay silent on the whole stack (0.14).

### 4. The settle time

- **What carries "still from 10.6 min":** three blocks, all on night 4.
  - F-off 4 (10.6 min after a forced 5-minute run).
  - E (11.1 min after the second forced run).
  - C2 (11.8 min after a 1-minute natural run; scored against n1, and confounded with the lamp's first minutes).
- **What carries "soft up to 9.2":** night 4's C1 (9.2, the same confound), F-off 3 (8.0) and F-off 2 (5.3), and
  night 5's S-after (5.9 to 7.7).
- **The two nights therefore meet only on the soft side.** Night 5 shot nothing between 7.7 and 15 min after its stop.
- **The clock.** Every "after the stop" is counted from the hold going on (the set-point dropping; the first idle
  read follows within 30 s). The thermostat reports neither the blower nor its run-on. The product's settle also
  starts at the hold's apply, so the clocks agree, and whatever the blower does after the burner is inside the
  measured minutes.
- **Night 5's ordinary Start**, 15 min after its hold went on, was soft on its first two planes (0.60 to 0.94) with
  a motion retake. So even 15 min did not give a fully still start. The cause is unverified.
- **What is solid:** the running furnace smears hard, twice on night 4 and once on night 5; within about 8 minutes of
  a stop the frames are still measurably soft (0.93 to 0.95); and on night 4, from about 11 minutes on, they read
  still.
- **"15 minutes can become 12" is not supportable today.** It rests on one night's still side, three blocks with no
  spread to speak of, and a 1.4-minute margin over the last soft block. Keep 15 until the probe (8-group blocks 7 to
  15 minutes after a 5-minute run, scored absolutely), which is well designed and should also be repeated after a
  1-minute call.

### 5. The plane-count rule, and 8 to 15

- **16 is not derived from a false and missed rate.** It came from the first pass: whole-stack shares on the beetle
  (0 still against 0.78 to 1.00 shaken), and a wish for enough planes that half is not a handful.
- **8 to 15 at one in four of the frames** (the ninth pass, the stored flags): no still window speaks (room 4 frames
  at 8 planes), and no shaken window is missed (room 1 to 3). Night 2's N-stack window, not shown shaken, sits 1
  under the line. In counts: false 0 of the still windows tried, missed 0 of the shaken, on one subject, with 1 frame
  of room each side at 8 planes.
- Keep it behind the switch, as the lane says.

### 6. The words

- **Today's line** ("Moved while shooting: 14 of 16 planes have a frame smeared along one direction. Fine detail is
  likely reduced.") is true wherever it has spoken (the furnace cases), and would be true on the owner's 2026-11-29
  stretch had it spoken.
- **The proposed addition** ("Re-shoot when the stand is still, for example with the heating held and settled")
  is advice about a cause the report cannot see.
  - On the 2026-11-29 capture the cause is unknown.
  - Night 5's ordinary Start was soft with the heating held and settled 15 min.
  - On a structured subject a line would reflect a real but small smear.
  Keep "Re-shoot when the stand is still". Name the heating only when the capture had no heating hold, which the
  journal knows. Otherwise "for example with the heating held" tells an owner who held it to do what he did.

### 7. What the timing run owes (rule 51, rule 53)

1. The checker, off and on, default workers, quiet host, on a typical still stack (night 5's A1) and one that flags
   everywhere (S-on), with peak memory. Round 10's figures are on an older build and carry no memory figure.
2. The render, off and on, both passes, GPU fold and CPU fold, `STREHL_FOLD_TRACE=1`, on the same two stacks, with
   peak memory. With the switch on, a stored record makes the render read the capture's events and receipts, so
   time one render with a record present.
3. The desktop's interaction smoothness at a checker's end, off and on.
4. The host load, the build identity and the worker count with each cell.

### Labels (tenth pass)

| Claim | Label |
| --- | --- |
| S-on 0.55, S-after 0.93; the same under three references; A2 1.01 | MEASURED |
| Focus offsets of up to 2 planes and 30 min of time move Qa by under 0.04 | MEASURED |
| 0.93 is not visible at native scale in one frame | MEASURED (by eye, one crop) |
| The most one-directional owner's captures do not make the report speak | MEASURED (replays) |
| A one-photosite planted smear crosses the line on both; half a photosite leaves 0.06 on the subject ruled along y | MEASURED (plants) |
| The owner's 2026-11-29 stretch moved | MEASURED (frames, the checker's group check) |
| Still from about 11 min rests on three night-4 blocks; keep 15 until the probe | ARGUED from MEASURED |
| The heating advice should depend on whether a hold was applied | ARGUED |

## Eleventh pass: round 15 (lane head 3b2c89d03, code b4bf4cd92; a code and behaviour read)

**What was run.**
- **The build.** `cargo build --release --locked -p strehl-cli --bin strehl` in the lane's idle worktree at
  `3b2c89d03` with its own target, as the root asked ("Compiling strehl-cli", `strehl 0.1.0-alpha.6 (3b2c89d03b2a)`,
  `3022859c...`). `cargo test ... -- follow_smear`: 26 passed, 1 ignored, exit 0.
- **Today's engine.** Candidate 10's packaged `strehl-cli.exe` (`desktop-4d02a6766be6b4b2`). Main `28e5c599d` has no
  change under `crates` since candidate 10's integration (`d717ed2f8`).
- **The checker.** `strehl follow` on night 5's A1 (still, 32 planes) and S-on (furnace, 16), each into a fresh
  private cache: today's engine; this build with `off`; this build unset (`auto`). Also an S-on prefix of 15 planes
  (`r10_prefix.py`) unset and `on`, night 3's n3 (33 groups with a retake) unset, and S-on with
  `STREHL_FOLLOW_SMEAR=1`.
- **Renders.** Six under the default from copies of those caches (GPU lock; 39 GB free before).
- **The hold sentence.** A port of `hold_sentence_in` over every capture journal at hand
  ([rb_holdcases.py](frame-blur/rb_holdcases.py)), checked against the engine's line on the speaking stacks.
- **Results** in [results/eleventh/](frame-blur/results/eleventh/). Captures unchanged; no timings.

### Verdict

**Fit to install: yes.** One wording note on the second sentence (below), not a blocker. The timing script needs
the items listed before it runs.

### Checks

- **Off is today's behaviour** ([compare.txt](frame-blur/results/eleventh/compare.txt)). MEASURED.
  - On both stacks, the checker's output against today's engine has 0 differing lines (numbers and paths masked).
  - Its journal: 32 and 16 lines equal outside the timing fields, with no smear field.
  - Every other cache file (34 and 18) has the same name and SHA-256.
  - The render logs differ only in the build stamp and the wrapper's own header.
  - Masters are equal: A1 `4a6aeac4...`, S-on `ea7e9cea...`.
- **No pixel changes in any mode.** Today's engine, `off` and `auto` give the same master on both stacks. Under
  `auto`, the S-on render adds only "Moved while shooting: 14 of 16 planes ..." and the preview's run-to-run
  "file reads" line; A1's adds the latter only.
- **The 15/16 edge and the count** ([checker-lines.txt](frame-blur/results/eleventh/checker-lines.txt)):

| Stack | Mode | Line |
| --- | --- | --- |
| S-on, 16 judged | unset | "14 of 16 planes" |
| S-on's first 15 | unset | the silent line, which names `on` |
| S-on's first 15 | `on` | "30 of the 60 frames in 15 planes" |
| n3, 33 groups, one retaken | unset | "32 of 32 planes": the plane's used group counts once |
| A1 | unset | silent |

  Refused groups that the render rebuilds are still judged (their four frames were shot), as before.
- **The unknown value.** `STREHL_FOLLOW_SMEAR=1` gives one line ("... is not auto, on or off: the smear check is off
  for this capture; every other check runs as usual"), no smear field, and exit 0.
- **The second sentence against the hold records** ([holdcases.txt](frame-blur/results/eleventh/holdcases.txt)).
  The hold's name is read from `hold_applied`; nothing about heating is in the code but the record's own name.

| Record | Case | Sentence |
| --- | --- | --- |
| Night 3 n1 to n4 | applied, settled, summary held | none. n2 to n4 speak with the line alone (n3 checked on the engine) |
| Night 4 item 4; night 5 product D1 | adopted standing hold, settled | none |
| Night 5 ordinary Start | applied and settled 15 min | none |
| Night 5 A arms, S-on, S-after (survey-kind runs) | no hold event | none; S-on speaks with the line alone (checked on the engine) |
| Night 5's first stack (Start during a stand's settle, stopped, 0 planes) | no `hold_applied`; summary held, no settle time | none (and no line: no planes) |
| Night 4 item 1 (two 4-plane stacks: a Start over a standing hold, and a fresh hold after its holder was killed) | applied, settled, then `hold_marked over_unsettled` from plane 1; summary `held: false` | "Heating was not held and settled for this capture and is the likely cause ..." |
| A stack released at the cap mid-way | none on disk | not tested; by the code, a mark makes `held: false` and so the sentence |

- **The wording note.** The two item 1 stacks were in fact settled before their first frame. The rig record says
  the second's first exposure came 7.5 s after `holds_settled`. The host marked them because it could not confirm
  the hold it took over. So the sentence's "was not held and settled" overstates what a mark means ("not confirmed
  held and settled"). Those stacks were 4 planes and would never speak, but a 16-plane capture taken over that way
  and shaken by something else would blame the heating. Suggest: "Heating was not confirmed held and settled for
  this capture and may be the cause: re-shoot with it held and settled." Also, a capture whose takeover writes no
  `hold_applied` returns before the summary's `held: false` is read, so it gets no sentence. That is the safe side.
- **Older captures and catalogues** (code read): a capture checked before this build has no record, or one that is
  read from its counts. A pre-round-8 record lists no planes and never stands. A round 10 short record says nothing.
  A 16-plane record of any round reads its counts. `capture-checks.json` is read tolerantly; a file it cannot parse
  reads as empty. Nothing false can be shown. Not run in a desktop instance.

### The timing script, before it runs

It covers rule 51's shape: typical and trigger stacks, both passes, GPU and CPU fold, `STREHL_FOLD_TRACE=1`, off
against the default on the same build, peaks, and incomplete cells marked (rule 54). Missing or worth changing:

1. **Rule 53's comparison with the replaced build.** Peaks are taken for `off` and `auto` on the new build only.
   Add candidate 10's engine (the installed one) as a third arm in cells A and B, at least once a cell, so a large
   figure reads as old or new behaviour. Compare its masters too: today `4a6aeac4...` for A1 and `ea7e9cea...` for
   S-on under the default.
2. **A cold first run.** Each cell's first run reads its 3 to 6.5 GB stack from the drive; the rest read from the
   file cache, and the first is always `off`. Add one discarded warm-up run per stack, or report the first run
   apart.
3. **The CPU fold.** Set `STREHL_RESTORE_DEVICE=off` with `STREHL_GPU_FOLD=off` (as the lanes' render wrappers do),
   or say the restoration's convolution stays on the device.
4. **The GPU lock.** `gpu_lock` skips the queue tickets the other lanes use and has no stale-lock limit. Take a
   ticket as `render.py` does, or say the root has the GPU to itself in that window.
5. **Load.** Host load is recorded but never acted on. Mark a run taken with `Wow.exe` present or the CPU over a
   set level as not counted (rule 54 style), since the window is the owner's PC.
6. **Peak memory.** It is read from the engine process alone (`peak_wset` and `peak_pagefile` through psutil). Say
   so. The render spawns no child, but the desktop's cell D (1) is a test binary, not the desktop's checker path.
7. **Cell D (2).** Run it with the desktop of candidate 10 as well, since "before" for a desktop change is the
   installed desktop, and keep the "not run" outcome if the synthesized catalogue does not open (the lane says it is
   unproven).
8. **Rule 55.** The two stacks are kept captures; no frames are made, so nothing to keep. Keep the timing's render
   logs and fold traces (it does).

### Labels (eleventh pass)

| Claim | Label |
| --- | --- |
| `off`: checker output, journal and cache files equal to today's engine; render logs differ only in the stamp; masters equal | MEASURED |
| No pixel changes in `off`, `auto` (and today's engine) on a still stack and the furnace block | MEASURED |
| 15 planes silent by default, speaking with `on`; 16 speak; a retaken plane counts once | MEASURED |
| An unknown value warns once and runs as off | MEASURED |
| The hold's name comes from the record; held and settled, adopted, and no-hold cases add nothing | MEASURED (engine on speaking stacks) / VERIFIED (port over all records) |
| A host mark after a takeover gives the sentence although the hold was settled | VERIFIED (records) / ARGUED (wording) |
| Older captures and catalogues show nothing false | ARGUED (code read) |

## Twelfth pass: round 16's timing run (lane head fcbafa4d3; files read, nothing re-run)

Read: `C:\strehl-scratch\impl\frame-blur\timing-r16\` (`results.jsonl`, `report.md`, `analysis.txt`), the script at
`5710db1bf` and its history, the aborted start's console (`results/r16/timing/aborted-first-start.console.txt`),
and round 16's section of the lane's record. Every figure below was recomputed from `results.jsonl`, using only the
runs with `exit` 0 and no `not_counted` reason, cold runs apart.

### Verdict

**Rules 51 and 53 to 55 are met for the report on by default from 16 planes: yes.** Three things to put right or
put to the owner (below); none changes the answer.

### The checks

- **Figures from the counted runs.** The checker medians reproduce:
  - A1 off 9.23 s, auto 9.63 s, c10 9.43 s; 0.276 against 0.2886 s a plane.
  - S-on 0.267 against 0.279 s.
  - Peaks 3.7 / 3.8 GB (A1) and 2.7 / 2.8 GB (S-on).
  The render medians reproduce in every cell but one row of the lane's table:
  - A1, GPU fold, `off` is 6.0 / 13.2 s (counted runs 8.3 / 12.9, 6.0 / 13.2, 5.8 / 13.2), not 5.9 / 13.0, which is
    the `auto` column repeated.
  - The difference the lane gives (-0.1 / -0.1 s) is about right, and the conclusion stands. Correct the row.
  - Cold runs are reported apart in every cell and never counted. MEASURED.
- **Masters.** One master per cell across `off`, `auto`, `c10` and the cold run: A1 `4a6aeac4...` on both folds,
  S-on `ea7e9cea...`. `moved` lines: one in C's `auto` runs (and its cold run, which is an `auto` run), none
  elsewhere. MEASURED.
- **The two incomplete cells** are reported per cell at 2 of 3 and not pooled (rule 54): B, S-on, CPU fold, `off`;
  and C, `auto`. 2 of 3 is enough for their claim ("no measurable change").
  - In B the render does no smear work at all (no stored verdict; `recorded_words` finds none).
  - The two counted runs sit inside the other arm's range: B `off` 14.1 / 31.2 s against `auto` 14.2 / 30.6 s,
    `c10` 14.3 / 31.6; C `auto` 7.4 / 11.65 s against `off` 7.3 / 11.6, `c10` 7.2 / 12.0.
  - The excluded runs (14.2 / 32.5 s and 7.1 / 11.6 s) would not change either reading.
  - A completing run would tighten them but is not needed for this decision.
- **The exclusions were made by the stated rule, not after the times were seen.**
  - `quiet_enough` sets `not_counted` inside the script, from the host before and after each run: Wow.exe, CPU over
    `--load-limit` (10 %), another Strehl process, or the processes present at the start using more than 1 s of CPU
    during the run.
  - The two reasons are "CPU 24 % after" and "CPU 10 % before" (`%.0f` of a value over 10).
  - Nothing else was dropped.
- **The aborted start.** At 06:11:58 the script excluded any Strehl process by name, so the owner's idle receiver
  made every run "not counted" (its console shows A1's runs all so marked). The change at 06:14:07 (`5710db1bf`)
  watches the receiver's CPU time instead (more than 1 s during a run excludes it). That is a correction to a rule
  that could never count anything, decided on the receiver's presence, not on any time. Nothing of the aborted start
  is used. Acceptable.
- **What the +4 to 5 % is.**
  - Per plane, +0.011 to +0.013 s, of which the measure itself is 10.6 to 10.8 ms (`smear_s`). The rest is the
    journal line and the record, a millisecond or two.
  - The measure reads nothing new: it uses the four frames the check has already decoded, and adds 208 tile spectra
    of 256 x 256 a group.
  - That is the measure as specified, not the least possible work. Round 6 noted a cheaper witness ranking (about 64
    tiles), not adopted because it would change the flags.
  - So it is proportional to the work, with no extra reads in the checker. Since a cheaper version exists, put it to
    the owner explicitly: about 11 ms a plane on the checker.
  - The render, when on, reads the checker's journal, and the capture's events and receipts when a record exists.
    These are extra file reads that cost nothing measurable in cells B and C. Name them too in what the owner
    accepts (rule 51's "extra files read").
- **What +0.012 s a plane means.** The checker runs beside the capture, one plane at a time as each arrives (about
  5.7 s a plane at short exposures; 0.28 s a check here). So the owner does not wait on it during the stack.
  - A 100-plane stack adds about 1.2 s of checker time in all, hidden between planes.
  - What the owner can wait on is the last plane's check before the checker ends: about 0.012 s more.
  - The desktop's added work at the checker's end is 2 to 8 ms on the journal reader's thread.
- **Rule 53.** Peaks are recorded for every arm and fold, including the replaced build: about 30 to 31 GB private on
  the GPU fold and 28 to 33 GB on the CPU fold, the same in all arms.
- **Rule 55.** The files are kept: 5.3 GB of logs, traces, smoothness folders and executables.
- **Desktop smoothness.** Round 16's desktop off, auto, auto and off, and candidate 10's once; `compare` exit 0 each.
  Read from `report.md`; the traces were not re-analysed here.

### Owed

1. Correct the A1 GPU `off` row (6.0 / 13.2 s).
2. The owner's explicit acceptance of the checker's 11 ms a plane (a cheaper ranking exists but changes the flags),
   and of the render's reads of the checker's journal and the capture's records when the report is on.
3. Optionally, one more counted run in each of the two incomplete cells.

### Labels (twelfth pass)

| Claim | Label |
| --- | --- |
| Quoted figures come from counted runs; cold runs apart (one row misquoted, the conclusion unchanged) | VERIFIED (recomputed from results.jsonl) |
| Incomplete cells reported per cell; 2 of 3 enough for "no measurable change" | VERIFIED / ARGUED |
| Exclusions by the rule in the script; the aborted start's change corrects a rule that excluded everything | VERIFIED (code, history, console) |
| +0.011 to +0.013 s a plane is the measure's own work, with no extra reads in the checker; not the least possible | VERIFIED (journal fields) / ARGUED |
| Rules 51 and 53 to 55 met for default on from 16 planes | ARGUED from VERIFIED |
