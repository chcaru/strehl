# Review of lane qh-raw (quality hunt of 2026-12-18)

Independent review of [../qh-raw.md](../qh-raw.md) at the lane's head `aafb59bad`, on branch `impl/qh-review-raw`.
Scripts, tables and crops are in [qh-raw/](qh-raw/). Brief and limits: [../README.md](../README.md) as on `main`
(`f7079ec1a`), including its rule on the key-holding files. Nothing in the product was changed except one
`#[ignore]` test (below); nothing was rendered or installed; the rig was not touched.

Inputs, all read-only: rig night 11's sets under `C:\strehl-scratch\impl\rig\caps\night11\` (`C`, `D`, `E`,
`F`, `product`), two owner stacks in `D:\StrehlCaptures` (`stack-1796516720085-650`,
`stack-1796555766941-2293`), lane qh-atlas's renders under `C:\strehl-scratch\impl\qh-atlas\r\` (masters,
developed results, depth maps, group records, highlight reports), the lane's kept tables in
`C:\strehl-scratch\impl\qh-raw\`. RAWs were restored one at a time by the codec crate's own
`strehl-raw-archive restore` (built here at `aafb59bad`, `cargo build --locked --release -p strehl-raw-codec
--bin strehl-raw-archive`, exit 0), read by a direct TIFF walk ([qh-raw/rawio_review.py](qh-raw/rawio_review.py)),
and deleted after reading. VERIFIED: the walk's full strip equals LibRaw's `raw_image` (rawpy 0.27, copied
inside the context) bit for bit on `E/stack-1797597131153-115392/frame-000001`. Environment: Windows 11,
Python 3.12.10, numpy 2.4.4, scipy 1.17.1. The engine test was built with `cargo test --locked --release -p
strehl-cli --lib --no-run` (`CARGO_BUILD_JOBS=4`, `CARGO_INCREMENTAL=0`, line-tables-only debug; "Compiling
strehl-cli" seen, exit 0).

## Verdicts

| Item | The lane said | Verdict | This review's numbers |
| --- | --- | --- | --- |
| Fall-backs (`C`) | Caused by the light change: the group fit has no gain term | **Confirmed, now a tested engine defect with a tested fix** | Planted gains on 3 clean groups: refused at 0.95 (1 of 3) and 0.90 (2 of 3); witness structure 0.98 -> 0.80-0.89 -> 0.49-0.80 -> 0.0. Fix arm passes all 12 and both real fall-backs; a planted moving subject is still refused |
| Entry 01, the light | 3.18 % rms, one gain per frame; divided out within a group; no seam seen | **Confirmed** (now with an instrument that has power) | Planted level step: faintly visible at 11 %, marginal at 5 %, not at 2 % (smooth green cuticle, full transfer); the real stack's worst plane reaches the master at most about 2.4 % |
| Entry 01, colour part | About 1 % period-2, 0.007 % after carry | **Confirmed in substance, number lowered** | The sampled 1 px Gaussian passes 1.4 % at Nyquist, not 0.7 %: about 0.014 %; still nothing |
| Entry 03, violet patch | Green pinned in the 1/15 s rung; hand-over takes it | **Confirmed** | 353-370 quads with green alone pinned in the 1/15 s rung, 15-18 with all three; 0 in the 1/125 s rung; green 5.2-5.8 x the rung's full scale. Code reading confirmed |
| Entry 03, proposals | Overflow-sized reaction; engine arm | **Capture rule confirmed with a cap required; engine arm lowered to "name it", hue rebuild unproven** | Across 8 rendered owner stacks only the 2026-12-05 capture pins its shortest rung (152 of 155 frames); every other pins 0 or 1 site |
| Entry 02, axial colour (measurement only) | Red +2.2 planes behind green on the close-up, blue +0.8; red keeps 0.949 | **Confirmed** | Own estimator: red +2.14 planes (IQR +1.35 .. +2.85), blue +0.86, null G2 +0.02; red keeps 0.941 of its fine amplitude at green's plane |
| Darks, hot sites | 1,800 warm sites over 20 DN; the ground specks are not these sites; no dark map | **Reason refuted; conclusion lowered, not reversed** | The specks *are* largely these sites: 13.9 % of specks lie on the radial trails of the 781 ground hot sites over 20 DN (placebo 1.1 %), 72 % in the site's own colour; 38.5 % on trails of sites over 10 DN (placebo 13.0 %). In the keyed developed result the trails nearly vanish (about 9 trails over placebo of 975 in dark surroundings) |
| Second conversion gain | 0.410 / 1.296 / 1.641 / 3.286 DN/e-; RN 3.0 -> 1.3 e-; ISO 400 buys 0.005 stop | **Gains and read noise confirmed; the 0.005 stop lowered (wrong statistic); conclusion stands** | 0.4113 / 1.3197 / 1.6617 / 3.3121; RN 3.27 e- (2.5 s) and 4.02 e- (8 s) at ISO 100, about 1.3 e- at ISO 400 and 800. At the subject's 1st-5th percentile: green 118-182 e- (0.08-0.06 stop), red and blue 43-72 e- (0.20-0.13 stop) |
| Ripple (`F`) | 0.27-0.83 % from 1/25 to 1/100, 3.3 % at 1/250, none at 1/8 | **Confirmed; 1/100 to 1/125 a little higher** | Own statistic, planted 0.500 % reads 0.554 %: 0.31 % (1/25), 0.71 % (1/50), 1.12 % (1/100), 1.13 % (1/125), 3.08 % (1/250), 0.044 % (1/8, null 0.022) |
| Withdrawn drift reading | Withdrawn | **Confirmed withdrawn; nothing else rests on it** | Member misses read by the engine's own windows estimator grow with member order (0.24 / 0.32 / 0.43 photosite at 8 s): motion, not a fixed-pattern lock |
| Blue linear to 15,871 DN | Within 0.6 % | Not checked | |
| First-pass negatives (14-bit, no long-exposure filter, noise model) | Clean | Not checked (read only) | |

## 1. The one-shot fall-backs: a test, not an argument

**What was run.** An `#[ignore]` test, `qhr_gain_fallback`, added to the existing real-frame test module of
`crates/strehl-cli/src/pixel-shift-offsets.rs` (module `review2`, beside lane gate-windows' own planted
controls). It decodes real members with `strehl_raw::decode`, and judges each group exactly as the default
gate does: `measure_with_tiles` (the witness: `pixel_shift::register`, the group check), then
`measure_windows` (`windows-first`, the default), `pairs_from_windows`, `judge` with `ResidualMode::Compensate`;
the windows' verdict where they place the group, else the witness's. Arms per group:

- **today**: member 3 scaled by `g` = 1, 0.98, 0.95, 0.90 (every unpinned sample's signal above black times
  `g`; a pinned sample stays pinned);
- **FIX**: the fix as an emulation: members 2 to 4 divided by the gain the group check itself measured
  (`Fit::gain`, `a[5] / a[6]`), then measured and judged again;
- **control**: a group planted from a real member 1 (the lane-p4a `scene` / `member` construction, real
  content, real lateral colour, fresh noise) at group 2's measured places, with a subject patch (a ninth of
  the area round the best window) of member 3 moved by 0.5 photosite, at the same gains, today and FIX.

Command (PowerShell; `QHR_GROUPS` lists four `.ARW.straw` paths per group): `strehl_cli-3511135c548c5ae4.exe
qhr_gain_fallback --ignored --nocapture` with `QHR_GAINS=1,0.98,0.95,0.9`, `QHR_MEMBER=3`,
`RAYON_NUM_THREADS=8`; outputs [qh-raw/fallback-test-clean.txt](qh-raw/fallback-test-clean.txt),
[qh-raw/fallback-test-real.txt](qh-raw/fallback-test-real.txt),
[qh-raw/fallback-test-plant.txt](qh-raw/fallback-test-plant.txt). MEASURED.

**Clean groups of `C` (8 s), member 3 scaled.** Witness structure of member 3 (gate needs over 0.8) and the
default verdict:

| Group (frames) | x1.00 | x0.98 | x0.95 | x0.90 | FIX, every gain |
| --- | --- | --- | --- | --- | --- |
| 2 (5-8) | 0.977, pass | 0.991, pass | 0.801, pass (windows) | 0.000, pass (windows on 2 windows) | 0.999, pass |
| 8 (29-32) | 0.981, pass | 0.865, pass | 0.488, **refused: offsets unmeasurable** | 0.000, **refused** | 0.999, pass |
| 13 (49-52) | 0.989, pass | 0.888, pass | 0.531, pass (windows, 6 used) | 0.000, **refused** | 0.999, pass |

The windows lose their windows as the gain moves (10 used at 1.00; 4 to 6 at 0.95; 2 at 0.90, "fewer than
five windows registered, and they disagree"), because their per-window start is the same gain-blind
Lucas-Kanade fit (`pixel_shift::Reference::register`, set aside under structure 0.5 by `BLOCK_STRUCTURE`).
When both fail, the gate refuses for "offsets unmeasurable". So the gate refuses at a 10 % change of light
between members, and sometimes at 5 %; at 2 % it does not.

**The real fall-backs and the near misses, unscaled.**

| Group | Members' gains (witness) | Today | FIX |
| --- | --- | --- | --- |
| 9 | 0.961, 0.918, 0.922 | refused, offsets unmeasurable (structure 0.79 / 0.06 / 0.15; windows 10 / 4 / 5) | pass (0.999 / 0.998 / 0.999; windows 10 / 10 / 10) |
| 10 | 0.898, 0.880, 0.946 | refused, offsets unmeasurable (0.00 / 0.00 / 0.60; windows 2 / 2 / -) | pass (0.998 / 0.998 / 0.999) |
| 5, 11, 15 | 4 to 5 % off | pass on the windows; witness alone unmeasurable (0.66-0.78) | witness passes too (0.999) |
| 14 | 0.945, 0.950, 0.940 | pass on the windows; witness alone misread the offsets as (1, -2) | witness reads (1, -1), passes |

**Control.** With a subject patch of member 3 moved by 0.5 photosite the gate refuses for local motion
("witness tiles disagree locally by 0.51-0.52 px at p99", limit 0.51) today and under FIX, at every gain; the
fix does not admit a group that moved. One difference, in the fix's favour: at gain 0.90 today the moved
group is refused as "offsets unmeasurable" (which says a retake cannot help: `retake_helps` is false for it),
under FIX as local motion (a retake can help). The control sits at the local test's limit (0.51 against
0.51); a larger move was not run. The still plant at gain 0.90 passes today on two agreeing windows, so the
planted content is easier than the real groups; the real groups are the evidence.

**Verdict: confirmed.** The cause is now shown, not argued: a change of light between members lowers the
group check's structure to zero and empties the windows' starts; dividing by the measured gain restores
both, on real frames, without admitting planted motion. The lane's proposed fix is right and should reach
both users of the fit: `pixel_shift::normal` and `Terms::normal` (`e = kk / g - c`, `g` from the same
sums), which the windows' block start calls too; the device mirror (`strehl-gpu` group check) must follow
bit for bit, with `GROUP_CHECK_VERSION` bumped. This test emulates it by pre-dividing whole members, which
is equivalent for a gain constant over the frame (the lane's 0.18 % spatial residual). Even a 1 to 3 % gain
lowers structure today (0.977 -> 0.999 under FIX on group 2), so the fix also moves `structure` in groups
that pass; `measured_assembly` reads `structure > 0.9` for placement, so the rebuilt path should be checked
with it. Rule 51: one more division per position, no extra read.

**How much of the owner's library it explains.** Group records of lane qh-atlas's eight renders
(`result.four-shot-groups.json`; [qh-raw/refusals-atlas-renders.txt](qh-raw/refusals-atlas-renders.txt),
`python refusals.py`): 1,127 groups, of which 2 folded as one shot and 2 rebuilt for an unmeasurable fit.
Two of those four have a member 10 % off: the 2026-12-06 ladder's one-shot group (10.75 %, refused as
"offsets (0, -2) do not cover the four parities", the same misread as group 14 above) and the night-11
close-up's rebuilt group (10.05 %). The two of `stack-1795371396674-6430` sit at 1.5 and 2.2 % and are not
explained by light. So the fix explains about 2 of 1,127 groups in the renders in hand, and 2 of 16 in the
unsteady 9 minutes of `C`; its worth is in unsteady sessions and in naming the refusal truly. The other
five renders (1,000 groups) hold assembled groups with members up to 8-10 % off that passed, so a 10 %
change does not always fail. Not counted: the owner's stacks not rendered by qh-atlas.

## 2. Entry 01: a seam instrument with power, and where the real stack sits

**Instrument.** [qh-raw/seam.py](qh-raw/seam.py): on a master with its depth map, a level change is planted on
one plane's share of the picture and the crop is looked at at native scale through lane qh-atlas's fixed
transform T1, beside the unplanted crop. The share is "hard" (1 where the depth index rounds to the plane,
then a 2 px Gaussian: an election that takes the plane whole, the worst case) or "soft" (a Gaussian of 0.6
plane in depth). The weevil close-up's plane regions are small and broken (only planes 36, 37 and 42 have a
window a quarter covered), and its scales sit on dark gaps that hide any step, so the threshold was set on
the green scarab's smooth cuticle (`ggs-ladder`, `stack-1796555766941-2293`, plane 114, window (4224, 3456),
400 px), and checked on the close-up (plane 36, (3648, 5760)).

**What the eye finds** (this reviewer, the crops below): a hard step of -11 % shows faintly as a darker band
on the smooth cuticle; -5 % is marginal (seen only knowing where to look); -2 % and -1 % are not seen. On
the close-up's scales nothing is seen even at -11 %. In display terms
([qh-raw/seam-metric.txt](qh-raw/seam-metric.txt), `python seam_metric.py`): median dL* inside the plane's
share -1.26 / -0.56 / -0.22 / -0.11 at -11 / -5 / -2 / -1 % on the cuticle (L* 17.5, fine texture sd 3.15
L*), -1.70 / -0.76 / -0.30 at L* 29.5, -1.35 / -0.60 / -0.24 on the close-up. **Threshold: about 5 to 11 %
for a plane-level step at full transfer on smooth tone, about 0.6 to 1.3 L*; nothing below 2 %.** The
metric can be fooled toward visibility by a hard share (real elections are softer) and toward invisibility
by texture; the smooth window was chosen to be the hard case.

**Where the real stack sits.** The worst planes are -6.9 % (close-up, plane 26) and -7.1 % (the green scarab
ladder, plane 19) against their neighbours. At full transfer the worst would sit at the threshold; at the
largest measured transfer (a third, the photometric lane) it is 2.4 %, under it. Planting the green
scarab's whole level series at full transfer
([qh-raw/seam-smooth-hard-realseries-T1.00-4224-3456-400-T1.png](qh-raw/seam-smooth-hard-realseries-T1.00-4224-3456-400-T1.png))
shows nothing in that window. qh-ground row 255 (lamp wander refuted: 2 % rms moves the master 0.77 % rms)
agrees. **Entry 01 is confirmed as a capture-guidance line; P1 stays stopped.**

Crops (origin and size in each name; captions in
[qh-raw/captions-seam-ggs.txt](qh-raw/captions-seam-ggs.txt)):
[where plane 114 sits](qh-raw/seam-smooth-where-plane114-4224-3456-400.png),
[-11 %](qh-raw/seam-smooth-hard-plane114-11pc-4224-3456-400-T1.png),
[-5 %](qh-raw/seam-smooth-hard-plane114-5pc-4224-3456-400-T1.png),
[-2 %](qh-raw/seam-smooth-hard-plane114-2pc-4224-3456-400-T1.png). Left unplanted, right planted.

**The colour part of a member gain.** VERIFIED by reading: `merge_cmd/colour-carry.rs` `CHROMA_SIGMA = 1.0`.
The lane's 0.7 % passage is the continuous Gaussian at 0.5 cycles a pixel; a sampled kernel of sigma 1 (taps
0.399, 0.242, 0.054, 0.004) passes about 1.4 % at Nyquist along one axis. A 1 % period-2 pattern leaves about
0.014 %, not 0.007 % (DERIVED). The mean of the members' colour errors (not period-2) survives as a per-plane
colour cast of the order of the plane-level wander's colour slope (R/G -0.09 per unit level), under 0.1 %:
nothing. Confirmed in substance.

**A side observation.** The capture journal logs the lamp's plug power per group: groups 9 and 10 of `C`,
the two fall-backs, read the lowest (196.7 and 196.3 W against 197.8-200.0 W for the other 14). One
reading per group, up to 3 s old, so it cannot carry the 12 % dip; it agrees with a supply-side cause
(UNVERIFIED).

## 3. Entry 03: the violet patch

**Pin counts, read again** (`python patchcheck.py RUN 4873 4833 128 103 105 107`, member 1, 128 px window at
the lane's centre; [qh-raw/patchcheck-s0650.txt](qh-raw/patchcheck-s0650.txt),
[qh-raw/patchcheck-s2293.txt](qh-raw/patchcheck-s2293.txt)). MEASURED. 2026-12-05, 1/15 s rung, planes 103,
105, 107: pinned R 110-122, G1 408-419, G2 402-418, B 16-23 (the lane: R 98-127, G 400-430, B 11-29). Per
2 x 2 quad: green pinned with red and blue not, 353-370; all three, 15-18; red or blue without green, 0. The
1/125 s rung of 2026-12-06 pins nothing; its green reaches 9,646-10,369 raw, so at 1/15 s green is
(10,369 - 512) x 8.33 = 82,000 DN, 5.2 times the full scale (the lane's 5.8 from the window's maximum over
planes 100-112). A two-stop reaction (1/60 s) would leave green at 1.3 times full scale with red and blue
under it: the violet case. **Confirmed.**

**The hand-over** (VERIFIED by reading `crates/strehl-cli/src/highlight-fusion.rs`): the weight comes from the
base's dilated brightest sample per photosite (`dilated.at`, `ramp(m, ...)`, about 3979-3981), the same `w`
for every colour plane of the site, and the value is the companion's own sample times the ratio whether or
not it is pinned (3986-3988). The only thing done with a pinned companion is a count, `c[4]` when `v >=
companion_pin` (3993), reported as `companion_near_pin` per frame and in the run's highlights line. Develop
then clips at the fused ceiling (`strehl-core/src/color.rs` `clip_highlights`: a channel over its ceiling
brings every channel down to the neutral ceiling, channels below it left alone, "keeps its hue direction"),
so a site with green pinned and red and blue true keeps a wrong hue; and the merge's averaging leaves many
such sites under the ceiling where the clip does not act at all. **When every rung pins, the fusion knows
only as that count; it neither warns the owner in plain words nor changes what it takes.** The ladder
(`merge_ladder`) fuses shorter rungs into the longest by the same rule.

**How often a shortest rung pins in the owner's renders** (`highlight-report.jsonl` of lane qh-atlas's
renders): the 2026-12-05 green scarab, 152 of 155 frames with 64 or more companion sites near the pin (up to
32,903); its 2026-12-06 ladder, at most 1; the granulate scarab (ratio about 80), the dragonfly (about 50),
the butterfly ladder (about 10, two rungs), the weevil close-up of night 11: 0. So the owner's one case is a
capture with a single rung at 6 times; every capture with a rung 10 times or more shorter caught it.

**The capture proposals.** "React until fewer than 64 sites pin" ends on every subject in hand within two
reactions (6 x -> 24 x still pins green at 1.3 x; -> 96 x does not), but it has no end of its own: a mirror
reflection of the lamp itself (a metallic jewel scarab reflects much more of the lamp than the dielectric
glints measured here: ARGUED, no such stack in hand) would walk the shutter list to its shortest, at about
3.2 s a reactive group a step, on every plane the reflection sits on, and into the ripple bands (section 5:
1.1 % at 1/125 s, 3.1 % at 1/250 s). The overflow-sized rule estimates the clipped colour from the
unpinned ones and has nothing to estimate from where all three pin. Either needs a cap (a shortest shutter,
for example 1/125 s while the lamp ripples, and at most one or two reactions a plane) and a plain line when
the cap is hit. With a cap, either rule would have caught the 2026-12-05 spot. **Confirmed with that
condition.**

**The engine arm.** It touches only sites where the companion's own colour pins: on every render in hand
but one, 0 or 1 site, so its cost elsewhere in pixels is nil and in time one comparison the gather already
makes (`c[4]`). Its risk is the invented hue. A cheaper, safer first step: name it in the Checks row
("highlights still clipped in the shortest exposure at N sites; colour there is not true") and, behind a
switch, neutralise those sites to the companion's pin in every colour (white) rather than rebuild a hue: the
2026-12-06 rung shows the true colour there is green-white, which white is nearer than violet. Lowered from
"rebuild the hue" to "name it, or neutralise", until a rendered pair shows the hue rebuild beats white.

## 4. Entry 02: the axial-colour measurement

Only the measurement was ruled on (a separate lane builds the picture pair). An estimator of this review's own
([qh-raw/axialcheck.py](qh-raw/axialcheck.py), `python axialcheck.py RUN 0.4113 1.65 OUT`; output
[qh-raw/axialcheck-n11.txt](qh-raw/axialcheck-n11.txt)): member 1 of all 64 base planes of `product`; per colour
lattice and 64 x 64 lattice tile the energy of a difference-of-Gaussians band (sigma 0.7 minus 1.6), less its
noise term under the measured gain and the 8 s read noise; the peak plane as the centroid of the energy above
half its maximum (no parabola, no smoothing, unlike both the lane's and the engine's); tiles kept where
green's peak is three planes or more from either end and its maximum 20 times its noise term. MEASURED, 438
tiles: **red +2.14 planes behind green (IQR +1.35 .. +2.85), blue +0.86 (+0.27 .. +1.39), the null G2 against
G1 +0.02 (-0.00 .. +0.06)**; red keeps 0.886 of its fine-band energy at green's peak plane (p10 0.718), that
is 0.941 of its amplitude (the lane: +2.16 to +2.21, +0.73 to +0.82, +0.01 to +0.03; 0.925 fine, 0.949 mid).
The estimator can be fooled toward zero offset by tiles whose red is noise-dominated (the 5-times floor guards
it) and by a band whose peak is broad; the G2 null reads zero. **Confirmed.** The other stacks of entry 02's
table were not re-measured.

## 5. The negatives

**Darks and hot sites: the reason is refuted.** The lane matched hot sites to specks as if the master had
the sensor's active-area geometry. It does not: the render log of `n11-decode8` says the field of view was
scaled to 0.9872 so every frame covers every pixel, and every plane is placed against reference plane 32
with a scale that follows focus (Chebyshev degree 3). A fixed sensor site therefore lands at u = c + (x - c)
a in the master, with a near 1/0.9872 and different in every plane: a radial trail, not a point. Scanning a
([qh-raw/hotmap-warm8s-20dn-R3.tsv](qh-raw/hotmap-warm8s-20dn-R3.tsv), `python hotmap.py`): at a = 1 (the
lane's mapping) 0.39 % of the ground's hot sites over 20 DN have a speck within 3 px (placebo 0.44 %); from a
= 1.003 to 1.024 the share is 3 to 11 % (placebo 0.3 to 0.6 % at every a), peaking at 1.022. Drawing each
site's trail from a = 1.000 to 1.027 ([qh-raw/hottrail-warm8s-R2.txt](qh-raw/hottrail-warm8s-R2.txt),
`python hottrail.py`, 2 px): of the lane's 11,743 specks (40 sigma), **13.9 % lie on the trails of the 781
ground hot sites over 20 DN (placebo 1.1 +- 0.4 %), 72 % of them in the site's own CFA colour (chance about
38 %)**; 38.5 % on the trails of the sites over 10 DN (placebo 13.0 %); 2.2 % on the 11 sites over 50 DN
(placebo 0.05 %), 30 specks a site. The same sites are hot in the stack's own RAWs, every plane and member
(for example (9257, 5476): 153-199 DN against neighbours 7-10;
[qh-raw/hotsites-in-product-raws.txt](qh-raw/hotsites-in-product-raws.txt)). Seen: a green hot site of 163 DN
draws a dotted line along its predicted trail at T2
([qh-raw/trail-ground-hot-9257-5476.png](qh-raw/trail-ground-hot-9257-5476.png): master T1, master T2, the
developed result, T2 with the trail in magenta; origin (9253, 5443), 128 px, x3 nearest). So the "diagonal
trails" the lane saw are hot sites drawn by the placement; they are not P2's single-frame hits, and P2's
hit rejection cannot remove them (they are in every frame).

**What reaches the picture: very little.** In the stack's developed sRGB result (ground key on, the
desktop's render settings; `python trailresult.py`,
[qh-raw/trailresult-n11.txt](qh-raw/trailresult-n11.txt)): trails with an excess of 4 codes or more, 16.4 %
against a placebo of 15.6 % (the hits are subject texture); in dark surroundings (local median under 20
codes, 975 trails) 32 against about 23 by chance, at 8 codes 23 against 20. One is plainly visible at native
scale in the glow beside the subject
([qh-raw/trail-glow-hot-420-3209.png](qh-raw/trail-glow-hot-420-3209.png), origin (297, 3145): 15 codes over a
level of 4). At the Web export (long edge 2,546 px, a quarter of the width) a 1 px dot of 15 codes falls to
about 1 code. **Lowered: hot sites do reach the master and its lifted ground, as trails; at the owner's
keyed develop and export sizes they reach the picture only in a few places of glow.** A stored hot map by
shutter time (P5, P2 part 2) would remove them and is the item to reopen if the owner lifts the ground or
keys less (qh-ground: "the owner's lifts show trails"; "coordinate disputed" on the defect map is this
geometry). The lane's darks themselves (levels, 1,800 warm sites, readout change at 8 s) were not
contested.

**The second conversion gain: confirmed; its worth lowered.** Own photon transfer
([qh-raw/ptc-review-night11.txt](qh-raw/ptc-review-night11.txt), `python ptc_review.py`): same member of the
two groups of each `E` run, one global scale for the light, median block variance per signal bin, a line
from 100 DN to 60 % of the brightest bin. Gains 0.4113 / 1.3197 / 1.6617 / 3.3121 DN/e- at ISO 100 / 320 /
400 / 800 (the lane 0.410 / 1.296 / 1.641 / 3.286; within 0.3 to 1.8 %). Read noise: darks of `D` (warm),
half the variance of same-member pair differences over the central 2048 x 2048 green sites: 1.344 DN = 3.27
e- at ISO 100 and 2.5 s, **1.653 DN = 4.02 e- at 8 s**, 3.90 DN = 2.96 e- at ISO 320 (the lane 3.27, 3.05);
with the 0.05 % tails set aside 3.12 / 3.90 / 2.80 e- (the lane's "bulk" 2.78 and 2.42 e- read lower, by a
statistic not re-run here);
at ISO 400 and 800 from the low bins (variance less g S): 1.2 to 1.37 e- and 1.26 to 1.37 e- (the lane 1.22,
1.36). The step between 320 and 400 is confirmed.

The lane's "ISO 400 buys 0.005 stop" read the subject at "the 10th percentile of its subject tiles, 1,330
e- red and blue", but that statistic (`stackscan.py`: each tile's *brightest* level) does not describe dark
tones. With the subject taken from the master (green over 3e-3, the lane's own ground test inverted) and each
block's level at its brightest plane (`python isoshadow2.py`,
[qh-raw/isoshadow-n11.txt](qh-raw/isoshadow-n11.txt); 8 x 8 lattice blocks, 11 planes), the close-up's
subject sits at: green p1 118 e-, p5 182 e-, p10 415 e-, median 5,421 e-; red p1 43, p5 72, p10 191; blue p1
46, p5 67, p10 151 e-. At equal exposure ISO 400 (1.3 e-) against ISO 100 at 8 s (4.02 e-) lowers one
sample's noise there by 0.08 / 0.06 stop in green and 0.20 / 0.13 stop in red and blue at p1 / p5, 0.05 stop
or less from p10 up. **Lowered: about a tenth of a stop in luminance noise in the darkest 1 to 5 % of the
subject, a fifth of a stop in its darkest red and blue samples, at the price of two stops of highlight
headroom. The negative stands as a negative.** Blocks of 16 px hide darker single pixels.

**Ripple: confirmed.** Own statistic (`python ripple_review.py`,
[qh-raw/ripple-review-night11-F.txt](qh-raw/ripple-review-night11-F.txt)): per green row, the frame's sum over
the 1/8 s reference's sum on lit sites, cubic removed, Hann window, Fourier amplitude. Controls first: a 1/8 s
frame against the others 0.086 % (null 0.034 %); a planted 0.500 % band at 12.1 cycles reads 0.554 % at
12.00. Bands (median of 16 frames): 1/8 s 0.044 % (null 0.022), 1/25 0.31 %, 1/30 0.37 %, 1/50 0.71 %, 1/60
0.58 %, 1/100 1.12 %, 1/125 1.13 %, 1/250 3.08 % (the lane 0.02 / 0.27 / 0.32 / 0.66 / 0.35 / 0.83 / 0.63 /
3.3). Same shape; at 1/60 to 1/125 this statistic reads up to 1.8 times the lane's, and its peaks there
fall at 10 to 11 cycles, so the line's height there is 0.6 to 1.1 %.

**What a band does in a rung after the hand-over.** The fused site takes the rung's sample times a ratio
measured over cells across the whole frame, so the band, about 528 rows a period (12 cycles over 6,336 rows),
averages out of the ratio and stays in the fused values: a glint's fused core is off by up to the band's
amplitude at its row, and where the ramp hands over from base to rung (0.75 to 0.90 of the pin) the two
disagree by up to that much. Numbers (DERIVED from the table): up to +-3.1 % at 1/250 s, +-1.1 % at 1/125
and 1/100 s, +-0.3 to 0.7 % from 1/25 to 1/50 s, nothing at 1/8 s. The hand-over gate (sites 1.00 within 3
%, from a median over the frame) cannot see it. A 3 % step at a highlight's hand-over is about 1 L* before
the highlight knee compresses it (ARGUED; not looked for in a picture). This bears on any reaction rule that
goes under 1/125 s (section 3).

**The withdrawn drift reading.** Nothing in the record still rests on it: entry 01 and the second pass cite
the engine's windows positions and qh-compute's review for drift; `series-C-analysis.txt` carries the
withdrawal at its head. The member misses come from the engine's own windows estimator, which chooses lit,
textured windows (variance over mean, quarters lit) and was planted to 0.003 photosite. Recomputed from the
lane's JSON: off-grid distance of members 2 / 3 / 4 at 8 s, median 0.24 / 0.32 / 0.43 photosite (all 0.29;
the lane 0.27); at 1 s 0.13 / 0.11 / 0.19 (all 0.14; the lane 0.13). A lock on the sensor's fixed pattern
would pull a member toward the sensor's own position, a whole photosite from its place, and the windows would
disagree; instead the miss grows with the member's time in the group. **Confirmed: motion during the group.**

## 6. What the lane missed

1. The fall-back acts through the windows too: their per-window start is the same gain-blind fit. And the
   wrong reason matters: "offsets unmeasurable" tells the capture a retake cannot help, so a group spoiled by
   a lamp dip is not retaken.
2. Small gains already lower the group check's structure (0.977 at 1 %); the witness alone calls 5 of 16 `C`
   groups unmeasurable and misreads one's offsets; the windows hide this today.
3. The render's coverage scale and per-plane placement scale in the speck test; with them the specks are hot
   sites' trails.
4. The deep-shadow statistic: the tile's brightest level is not a dark tone.
5. The 8 s read noise (4.0 e-) in the ISO comparison, which favours ISO 400 there, if only slightly.
6. That when every rung pins the fusion only counts it, and that develop's clip keeps the wrong hue.
7. The sampled Gaussian's passage at Nyquist (twice the continuous one; immaterial).

## 7. Not checked

Blue linearity to 15,871 DN; the first-pass negatives (true 14-bit, no long-exposure filtering, noise model
in like quantities) beyond reading their method; the light time series of `C` itself (taken as measured; its
consequences were tested); the lane's table of per-stack numbers; the hot-site trails on the owner's other
stacks; a render with the fall-back fix (no pair exists, so no owner pair is offered); a larger planted move
in the fall-back control; the in-loop form of the fix (the test pre-divides).

## 8. Owner pairs

None. Nothing in this review was rendered as a today-against-prototype pair. The trail and seam crops above
are evidence for this review, not owner pairs.

## 9. Kept on disk and in git

In git, [qh-raw/](qh-raw/): the scripts named above, their text outputs, five seam crops and two trail crops
(about 1.9 MB), and the `qhr_gain_fallback` test in `crates/strehl-cli/src/pixel-shift-offsets.rs`
(`#[ignore]`, not run by default). In `C:\strehl-scratch\impl\qh-review-raw\`: the logs of the test runs and
of each script, and the full crop sets (`trail`, `trail-subject`, `seam`, `seam-ggs`), a few MB in all. The
build tree (`target`), the restore folder (`tmp`) and the band-energy array are deleted at the end of the
review. No RAW is left restored.
