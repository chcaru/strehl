# Review of qf-step34: step 34 at the close-up

Independent review of [qf-step34.md](../qf-step34.md) (branch `impl/qf-step34`, head 9cac4c723).
Reviewer's branch `impl/qf-review-step34`. Scripts, tables and crops are under [qf-step34/](qf-step34/),
crop captions in [qf-step34/crops/captions.txt](qf-step34/crops/captions.txt). Night 11's close-up of
the glitter weevil (64 planes, step 17, focus 60,000 to 61,071, f/8) was read only; its listing was
equal before and after every job (VERIFIED, `tables/verify-odd.txt`, `tables/ledger.txt`). Nothing in
the lane's files was changed.

## Verdict

**Step 34 holds with limits.** Across the whole frame step 34 carries 99 % of step 17's B1 detail in
phase and 96 to 97 % of the finest band (B0), the same on a kept plane as midway between two, in both
step-34 arms (the lane's even planes and the review's odd planes). The banding measure, redone on a
noise-free reading, excludes any banding larger than a 0.2 px blur at the midway point, well under what
the eye sees. Noise is not visible in the owner's exports, with or without the Adaptive part, and the
ground stays as black as step 17's.

The limits:
1. **Local losses.** In 2 to 6 % of in-focus 128 px tiles (4 to 11 of 189) one step-34 arm loses detail
   that the other arm and step 17 keep: B1 power 0.87 to 0.92 of step 17, the size of a 0.4 to 0.5 px
   blur, at different places in the two arms. Changing only the alignment map at step 17 produces none
   (0 of 189). The worst, at (4384, 6176), is a shade softer side by side at 1:1 and is not visible at
   the Web size (section 2).
2. **The alignment map kind decides more than the step.** The lane's step-34 arm used the in-focus map
   (S4), step 17 the ordinary map (S3). The two kinds place the same RAW 1 to 4 px apart (rms over
   planes), up to 10 px at the corners; maps of one kind at the two steps agree to 0.1 to 0.2 px. The
   odd-plane arm's own census chose S3. Which kind a real capture gets is not predictable from the step
   (section 1).
3. **The lane's "0.96" is mostly its measure, not the picture** (section 4).

For the capture: shoot step 34 with highlight rungs on every plane (as tested); treat a soft patch at
one depth as the known cost (re-shoot or patch by a short step-17 stack there); render with both map
kinds if a patch looks soft; and budget the disk and the heating hold as the lane says (section 6
confirms its figures).

## 1. The comparison's validity

**Registration.** Each lane arm was aligned on its own, so the masters differ in geometry: step 17's
coverage scale is 0.9872, step 34's 0.9890 (0.18 %, up to 9 px apart at the sides), and the two map
kinds place each RAW 1 to 4 px apart (rms over planes; `tables/mapdiff.txt`, `mapdiff.py`). The lane's
cell measure compares fixed 16 px cells, so this moves content across cells. Planted on step 17 alone
(`bands.py warp:1.0018:0`, the same picture rescaled by the arms' coverage difference), the lane's
measure reads B1 **0.975** and B2 0.984 with no detail lost; the interpolation alone (`warp:1:0.37`)
reads 0.998 and 1.000 (MEASURED, `tables/phase.txt`). So the registration difference fakes a loss in the
lane's measure. It can also hide one only where content moves into detailed cells, which the symmetric
choice limits.

The review's measure (`tilegain.py`, `cellgain.py`) registers each 128 px tile to step 17 (phase
correlation, 1/50 px) and reads per 16 px cell the power ratio p and the coherent gain g = <arm, ref> /
<ref, ref>. Controls, each run first (`tables/cellgain-controls.txt`): a planted 0.37 / -0.23 px shift
is found to 0.01 px and gives g 1.000; a 0.5 px blur gives B1 g 0.942 and p 0.890; noise matching step
34's extra noise gives g 1.000 and p 1.000 on detailed cells (detail stands far above the noise, as the
lane's fool plant said). Failing input: the band plants in section 3.

**The map kind.** Rendered by the review: step 17 on the in-focus map (`s17-s4`,
`STREHL_ALIGN_CHOICE=infocus`, the lane's given cutoff). Against it, at one map kind, step 34 reads
(`tables/cellgain-s4.txt`):

| Comparison (detailed glint-free cells) | B0 p / g | B1 p / g | B2 p / g |
| --- | --- | --- | --- |
| step 34 (S4) against step 17 (S3), the lane's pair | 1.010 / 0.954 | 0.996 / 0.985 | 0.990 / 0.992 |
| step 34 (S4) against step 17 (S4), one map kind | 0.979 / 0.964 | 0.987 / 0.991 | 0.996 / 0.997 |
| step 17 (S4) against step 17 (S3), the map alone | 1.033 / 0.974 | 1.008 / 0.993 | 0.994 / 0.994 |
| odd planes (S3, own census) against step 17 (S3) | 0.980 / 0.958 | 0.993 / 0.988 | 0.987 / 0.992 |

So the map change alone costs as much coherence as the step does; at one map kind step 34 keeps 99 % of
B1 and 96 % of B0 amplitude in phase, and 98 to 99 % of their power. MEASURED.

**Restoration.** All three given-cutoff logs read "GIVEN by STREHL_OPTICAL_RESTORE_CUTOFF ...
cutoff=0.464" (VERIFIED). The fit is matched; its delivery is not: the green kernel delivers 0.964 of
the designed gain at step 17 (S3) and 0.912 at step 34, with blend transfer 0.98 against 0.93. Step 17
on the in-focus map reads 0.931 and 0.94, so this follows the map kind, not the step (VERIFIED in the
four logs). Restoration off, step 34's B0 g is 0.964 against 0.954 restored: about 1 % of the B0 gap is
this delivery difference.

**The subset as a stand-in.** The same RAWs a step-34 capture would take, at the same lens positions
(night 11's readback equalled the request on all 64 planes; focus moves took a median 0.02 s; MEASURED
from `events.jsonl`). What differs in a real capture (ARGUED): it takes half as long, so less drift per
plane (better for alignment); the census may choose either map kind (worse or better); highlight rungs
must be on every plane, since night 11's were on even planes only (the odd arm has none, and its glint
cells are left out of every measure); a soft or refused group on one plane has no neighbour 17 units
away to cover it, which is the likely shape of limit 1 (UNVERIFIED: the two worst tiles' planes 30, 32
and 37, 39 were all assembled from four shots).

## 2. Where a loss would show: the worst tile

Places chosen by rule on step 17's data before any arm was looked at (`places.py`, `tables/places.txt`):
192 px squares with the most cells at once fine (B0 top 20 %), steep (depth gradient top 25 %) and
midway. At the two best (origins 1376, 4144 and 736, 4160), step 34's B1 power is 0.980 and 0.965 of
step 17, equal to a 0.2 and 0.3 px blur (`cropgain.py`; crops `place1-*`, `place2-*`, `place2-cal-*`).
Side by side at 4x the 0.3 px strip and step 34 look alike; the 0.5 px strip is softer.

Whole-frame hunt (`worst-infocus.py`, `tables/worst-infocus.txt`), in-focus tiles only (three quarters
of the tile's detailed cells at the depth map's contrast cap; the out-of-focus tiles at the bottom left
rank lowest by g in every arm, including step 17 on the other map, and are glow, crop `worst-s34-*`):

| Arm | Tiles under 0.92 / 0.90 / 0.88 B1 power (of 189) | p5 of B1 power |
| --- | --- | --- |
| step 34 even (S4) against step 17 (S4) | 6 / 3 / 1 | 0.929 |
| step 34 even (S4) against step 17 (S3) | 4 / 1 / 1 | 0.935 |
| step 34 odd (S3) against step 17 (S3) | 11 / 5 / 2 | 0.912 |
| step 17 (S4) against step 17 (S3) | 0 / 0 / 0 | 0.992 |
| step 68 | 122 / 85 / 41 | 0.845 |
| step 17 blurred 0.5 px | 189 / 171 / 21 | 0.877 |

**The worst tile for step 34 (the lane's arm): (4384, 6176), 128 px, depth 30.4 to 33.5**: B1 power
0.872, B0 0.869, g 0.93 against step 17, and the same against step 17 on the in-focus map; the odd arm
keeps it (1.03), step 68 reads 0.79 (`tilecompare.py`). The odd arm's worst, (2720, 4768), depth 35.7 to
41.5, is kept by the even arm. Crops: `worst-infocus-even-x4384-y6176-s128-T1z3.png` (step 17 | step 34
| odd arm | step 17 blurred 0.5 px) and `worst-infocus-even-native-x4256-y5944-s384-T1z1.png` (native).
My eye: at 3x the step-34 scale texture is a little smeared, like the 0.5 px strip; at native the
difference is at the edge of what side-by-side viewing shows; the Web export's 3.7x reduction would hide
it, as the lane found for step 68. These tiles are not where the lane looked (its places all lie in the
upper left).

## 3. The banding measure

The lane's "midway minus on-plane" uses step 17's depth map, step 34's own kept planes, detailed cells
and power ratios. Three findings (`phase.py`, `tables/phase.txt`; `cellgain.py`):

1. **It is noisy.** Block bootstrap (128 px blocks, 400 draws): +0.003 has SE **0.014** (B1) and 0.018
   (B0); 95 % interval -0.023 to +0.030. The lane gave no error.
2. **Its plant was easy.** The lane's plant uses the same depth map as the measure. Step 34's own map (x
   2) disagrees with step 17's by 0.3 plane (sigma) with a -0.2 plane offset; only 41 % of the lane's
   "on-plane" cells are on-plane by the other map (`tables/depth-agree.txt`). A plant whose blur follows
   the other map is read at about half its size. Also, scipy's Gaussian plants nothing under 0.4 px; the
   review's plants use a variance-matched kernel (`bands.py blur()`).
3. **Its smallest visible banding, in power:** a blur growing to 0.3 px midway reads B1 -0.030 (map of
   the measure) or -0.016 (the other map), against 2 SE of 0.028: at the edge. In B0, -0.083 and -0.045
   against 0.036.

The review's coherent reading has an SE of **0.0014** (B1) and 0.0032 (B0), ten times smaller, because
noise and registration drop out. Band plants through it (`tables/cellgain-bandplants.txt`), the blur
following step 34's own map:

| Planted banding (blur at midway, linear in distance) | B0 midway minus on | B1 midway minus on |
| --- | --- | --- |
| 0.15 px | -0.0058 | -0.0021 |
| 0.2 px | -0.0103 | -0.0037 |
| 0.3 px | -0.0231 | -0.0082 |
| step 34 even (S4), against step 17 (S3) | -0.0020 +- 0.0032 | -0.0007 +- 0.0014 |
| step 34 even (S4), against step 17 (S4) | -0.0008 +- 0.0038 | -0.0001 +- 0.0009 |
| step 34 odd (S3), its own kept planes | -0.0016 +- 0.0027 | -0.0022 +- 0.0017 |
| step 68 (control) | -0.0389 +- 0.0046 | -0.0263 +- 0.0022 |

So the smallest banding the measure can see is a **0.2 px** blur at the midway point (2.6 to 3.2 SE);
0.15 px is under 2 SE. Step 34 reads zero in both arms at both phases, by distance bin (flat within
0.004) and on the finest steep cells. A uniform 0.3 px blur is not visibly softer than step 17 in the
review's strips at 4x (`place2-cal-*`, `place1-zoom-*`), so the measure's floor lies below the eye's.
Step 68 falls steadily with distance (B1 g 0.950 to 0.914), which a real banding looks like. Both "both
classes lose equally" readings are ruled out by the per-bin profile and by the odd arm, whose kept
planes are the even arm's midway planes.

## 4. The 0.96

Cause, MEASURED: **mostly the measure.** The lane sums power over fixed cells of two masters whose
geometry differs (section 1). Registered per tile, step 34's power over the same cell choice is B1 0.996
and B2 0.990 against the lane's 0.960 and 0.954; the coverage-scale plant alone reproduces about 2.5 of
the 4 points in B1. What remains is real but small: at one map kind, B1 power 0.987 and coherent gain
0.991, B0 0.979 and 0.964, about a 0.15 to 0.2 px blur. Not the cause: fewer frames (noise raises power
and does not lower g: noise plant g 1.000), the restoration fit (given, and off reads the same), the
brightness (level ratio 0.998). Part of B0's gap follows the map kind's restoration delivery (section
1). The "even across depth" holds: by depth bin step 34 reads B1 g 0.977 to 1.000, the lowest at planes
24 to 32 in both step-34 arms (step 17 on the other map is flat there, 0.995): the soft tiles of section
2 lie at that depth. In the picture: invisible at Web size, and at native not distinguishable from step
17 except in the local tiles of section 2.

## 5. Noise, the ground and the owner's develop with its Adaptive part

The lane left out the preset's Adaptive part. Read in `crates/strehl-edit/src/spatial.rs`: it is a
coarse tone field (at most 20 x 20 cells of exposure and colour gains), not a sharpening, so it changes
noise visibility only through local gain. The review applied it through the product's export path
(`step-pair-develop fit` and `export`, built here, the same route as `reviews/qf-aperture.md`): the
GlitterWeevil adaptive parameters measured on step 17's master (20 x 13 field), the global part, the
ground key the lane's desktop seeded, step 17's display placement for every arm; SDR sRGB TIFF full size
and Web size (`devjob.py`; deviation: SDR, not the HDR AVIF).

Dark smooth tones, median high-pass grain (`noise-export.py`):

| Export | Level 0.5-1.5 % of white | 1.5-3.5 % | 3.5-8 % |
| --- | --- | --- | --- |
| HDR AVIF, no Adaptive (lane), 10-bit PQ codes, s17 / s34 / s68 | 0.35 / 0.41 / 0.48 | 0.34 / 0.39 / 0.46 | 0.33 / 0.37 / 0.43 |
| Web AVIF, no Adaptive (lane), PQ codes | 0.39 / 0.40 / 0.41 | 0.39 / 0.40 / 0.41 | 0.38 / 0.38 / 0.39 |
| SDR full, with Adaptive (review), 8-bit codes | 0.043 / 0.061 / 0.086 | 0.036 / 0.050 / 0.069 | 0.062 / 0.084 / 0.118 |
| SDR Web, with Adaptive (review), 8-bit codes | 0.038 / 0.042 / 0.047 | 0.034 / 0.037 / 0.043 | 0.059 / 0.062 / 0.070 |

Step 34's grain is 1.15 to 1.4 times step 17's in standard deviation and stays under half a PQ code and
under a tenth of an 8-bit code: not visible (DERIVED). Crops `adaptive-sdr-dark-*` (the darkest smooth
square, 2 % of white): even lifted 2 stops no grain shows in any arm, step 68 included. The ground: the
share of ground pixels at code 0 is 0.710 / 0.712 / 0.714 (HDR), 0.702 / 0.717 / 0.718 (SDR with
Adaptive), step 34 no less black than step 17 (MEASURED).

## 6. The capture figures

Checked against night 11's `events.jsonl`, `manifest.json` and files (VERIFIED): 64 planes 17 apart from
60,000; 256 base RAWs (mean 46.1 MB) and 256 rung RAWs (30.9 MB) on the 32 even planes; 48.8 s a plane
with rungs and 35.1 s without; plane counts `floor(span / step) + 1` correct; 0.431 GB a plane with
rungs on every plane; minutes and GB in the lane's table follow. The ranges trace to `qf-survey.md` test
2c and `rig-day12.md` (VERIFIED). Small points: the 56,086 to 62,386 row joins pass 3's top with the
host marks' bottom; the widest marks start at 56,036 (187 planes, not 186). The minutes leave out the
warm-up, approach and calibration (night 11's camera had been on 76 minutes). D: shows 56 GB free
(VERIFIED `df`). No error found.

## 7. What this review did not check

- Another subject or slab; a real step-34 capture (lamp, drift, census choice in a shorter run).
- The cause of the local losses of limit 1 (the groups on the nearby planes were assembled; sway, the
  fold's choice and placement were not separated).
- The odd-plane arm on the in-focus map (`odd-s4`): queued behind three other lanes' lock turns and
  withdrawn unrun (ticket returned, the RAW copy deleted), so whether the odd arm's soft tiles follow
  its map kind is open. The even arm's do not (they stay against step 17 on either map).
- The HDR AVIF with the Adaptive part (SDR TIFF only); the desktop's own Adaptive analysis.
- The CPU fold (rule sheet). No timings.

## Commands and exit codes

All from `experiments/quality-fixes-2026-12-18/reviews/qf-step34/`; exit 0 unless stated.
- `python -I depth-agree.py`, `subset-offset.py <capture> 2 <scratch>\arms\n11-odd 1` (128 RAWs copied),
  `verify-odd.py` (0 of 128 differ; listing unchanged).
- Renders under the queue, `gpu.lock`, `wow=0` and 27 GB: `python -I rrender.py r1.txt` (`s17-s4`; its
  `odd-s4` withdrawn while queued), `r2.txt` (`odd-s3`); masters `80ffc13c...` (s17-s4) and the rest in
  `tables/ledger.txt`. `devjob.py` (one lock turn: baseline, fit, three exports; masters unchanged).
- `cargo build --release --locked -p strehl-edit --example step-pair-develop --jobs 6` (NASM from the
  user's local bin on PATH; "Compiling strehl-edit"; two earlier attempts failed for NASM, exit 101).
- Under 4 GB each, outside the lock (`peakrun.py` records the peak, 0.5 to 1.6 GB): `bands.py` (cells
  and plants), `phase.py`, `tilegain.py`, `cellgain.py`, `worst-infocus.py`, `tilecompare.py`,
  `places.py`, `cropgain.py`, `rcrops.py`, `noise-export.py`, `darkcrops.py`, `mapdiff.py`.
