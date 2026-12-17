# Review of the tiled step 0 analysis (lane step0-analysis, head a576bc027)

Reviewer lane `review-step0`, 2026-12-17, 06:54 to 07:25. Worktree `C:\strehl-scratch\impl\wt\review-step0`,
branch `impl/review-step0`. Under review: [README.md](README.md) and its scripts and results. Everything of this
review is in [review/](review/): its own estimator ([review/review_detail.py](review/review_detail.py), which does
not import the lane's `detail.py`), self-tests, jobs, results and crops. Labels: MEASURED, VERIFIED, DERIVED,
ARGUED, UNVERIFIED. Python analysis ran with 4 threads; no build, no performance timing.

## Verdict

| # | Claim | Verdict | Label | The fact behind it |
| --- | --- | --- | --- | --- |
| 1 | Scale 2.849 (s.e. 0.002), turned 9.8 degrees | **lowered** to 2.85 to 2.90 by region, 9.8 to 10.3 degrees | MEASURED | The close-up and the 1x picture are not one similarity apart: fitted per region m runs 2.848 to 2.897, residuals 1 to 7 px of the 1x picture; matches near the pairs give 2.856. The fit's s.e. understates the spread about 10 times. Effect on claim 2: under 1 % near the pairs. |
| 2 | Detail 2.10 [1.97, 2.21] (F1), 1.95 [1.82, 2.04] (F2) | **holds** as a measurement; what it means is **lowered** (below) | MEASURED | This review's own code on the lane's masters: 2.10 to 2.13 (F1, the lane's 46 pairs), 2.13 to 2.18 (62 pairs by this review's rule), 1.92 to 2.00 (F2); 1.9 to 2.07 when only the 1x picture's best-focused 3/4, half or quarter of the pairs is kept. |
| 2b | Equal light 1.81, 1.70 | **holds as a range**, 1.6 to 1.85 | DERIVED | The light ratio is 2.4 to 3.3 per area of subject on the lane's pairs depending on whether it is read from the level or from the noise, and up to 5.5 on another pair set; the reading at equal light moves with it. |
| 3 | Null 0.953; failing input 1.24, 1.12; plants | **holds**; the failing input is not a bias measure | MEASURED | A failing input whose truth is 1.0 (the 1x halves enlarged onto the close-up's grid, same pairs) reads **1.00 to 1.02**. The null is a difference between two captures, not estimator bias. The lane's reduce-and-enlarge input reads 1.18 to 1.23 here. |
| 4 | The per-tile shift correction (1.40 without it) | **holds**; the correction is legitimate | MEASURED | One 4-parameter similarity between the halves for the whole picture (residual 0.05 px) gives the same reading as per-tile shifts (2.095 to 2.117 against 2.100 to 2.126). Without a correction the tile and its own failing input read the same (1.47 and 1.47 by median; 1.82 and 1.84 by mean): the uncorrected estimator is blind, so 1.40 is not a reading of the tile. The correction lowers the failing input (to 1.18 to 1.23) and leaves the truth-1.0 input at 1.0. |
| 5 | Positive control 1.75 to 1.80; 1.96 not reproduced | **holds** | MEASURED | This review reads the same pair at 1.64 to 1.76 (per-tile correction, 251 pairs of its own); no arm reaches 1.96. The scoping's rule ("must reproduce 1.96 before the f/8 tile is read") was not met; the record says so. |
| 6 | Single shot against four-shot: 1.47 on 14 pairs | **holds, worded narrowly** | MEASURED | This review: 1.42 [1.34, 1.53] on 27 pairs of its own with per-tile correction; 1.78 to 1.84 with one similarity, which does not fit the single shot's halves (residual 0.51 px). State it as one band of one capture, base exposures only. |
| 7 | Gain plain at native scale; none at Web size | native: **holds**; Web: **reworded** | VERIFIED (native, by eye on three places drawn blind); ARGUED (Web) | At Web size the leg's detail looks alike, but the pair is not alike: tone, glint size and the parts in focus differ, none of which is the tiling gain. The gain shows at the 1x picture's own full size and faintly at half of it. |
| 8 | Costs | **holds**, with two additions | DERIVED | Plane count, time and disk arithmetic check out (236 planes, 69 min, 58.7 GB). The weevil's top end is 0.94 TB, not 0.9; the hours leave out the 15-minute settles (up to 4 h more if every tile needs its own hold, the hold's cap being 90 minutes). |

## The headline this review would sign

- **As shot: 1.9 to 2.1 times** the 1x picture's detail limit per unit of subject (F2 to F1, this review's code,
  5 to 95 % bootstrap limits 1.83 to 2.25 over all its arms at S/N 10), MEASURED. **At equal light per area of
  subject: about 1.6 to 1.85**, DERIVED.
- Under this review's treatment the truth-1.0 failing input reads 1.00 to 1.02 and the lane's reduce-and-enlarge
  input 1.18 to 1.23; the null (F1 against F2) reads 0.95 to 0.97. The pass line 1.4 is cleared by every
  reading and by every selection tried; the failing inputs stay under it.
- **What the number means.** "Detail at S/N power 10" is the subject frequency at which the half-stacks' common
  signal power is still ten times one half's noise power. It rises with optics, sampling, light per area of subject
  and the subject's own contrast as lit. So 2.1 is not "twice the optical resolution": at equal light the reading
  falls to about the ratio of the two optical cutoffs the restoration fits give (0.452 against 0.724 / 2.849 = 0.254
  cycles per close-up pixel: 1.78, DERIVED from two unreviewed fits). The honest ceilings at this scale are the
  cutoff ratio, about 1.8, for optics alone, and 2.85 for sampling alone; 2.1 sits between them because the close-up
  also had about three times the light per area of subject. Plausible for the lens: ARGUED.
- **Which to tell the owner:** the equal-light figure first, "about 1.7 to 1.8 times finer detail from the
  close-up's optics and pixels", then "about 2 as shot". Reasons: the as-shot light came from two hand-set exposures
  on different nights (2.5 s against 5 s, 0.35 of the level per pixel), and night 9's lamp and polariser state are
  not recorded; the equal-light figure is the part that carries over to another exposure choice. Both clear 1.4.

## The re-measurement (rule 58)

**Renders** (MEASURED; the lane's isolation through [review/render_review.py](review/render_review.py), made from
the lane's `render.py` by [review/make_render_wrapper.py](review/make_render_wrapper.py): empty private cache,
scratch `LOCALAPPDATA`, no `STREHL_WARPMAP`, the three memory switches, `gpu.lock`, 33 GB at the start, a watchdog
at 10 GB; candidate 17 CLI `80cdec7490dcde60…`, build line `strehl 0.1.0-alpha.6 (desktop-fc8611a18cf28ab6)`):

| Render | Input | Start | Exit | Master SHA-256 | Lane's | Peak private |
| --- | --- | --- | --- | --- | --- | --- |
| R-T-odd | the lane's arm `T-odd` (240 RAWs, odd planes, base only), restoration off | 06:58:27 | 0 | `67bd6ebd339e0c67…` | equal | 21.9 GB |
| R-F1-odd | the lane's arm `F1-odd` (124 RAWs) | 06:59:09 | 0 | `7e5636f3654c057b…` | equal | 21.3 GB |

So the close-up's and the reference's odd halves are what the record says, byte for byte (VERIFIED), and the RAWs
they read decode as they did at 06:19 to 06:21. The even halves and the full renders were not re-rendered.

**The estimator.** Same definition as the lane (S = Re(A conj B), N = |A - B|^2 / 2, contrast units, Hann, S/N 10
by log-linear crossing); every choice around it re-chosen: AKAZE registration with its own RANSAC; bins 0.01
wide; mean over pairs as well as median; S/N 3, 10 and 30; the halves' misregistration removed three ways (none;
one whole-picture similarity; per-tile shifts by skimage's upsampled cross-correlation), applied by a Fourier shift of
the tile with a 32 px margin before the window; a second pair selection of its own.

**Self-tests first** ([review/results/selftest.txt](review/results/selftest.txt), MEASURED): planted shifts
(0.37, -0.21) and (-0.9, 0.55) px found to 0.01 px; a planted blur and noise read f10 0.2341 against 0.2342
computed from the clean texture; pure noise reads S/N under 0.012 everywhere above 0.05 cycles/px with per-tile
shifts applied (the correction does not make signal out of noise); a 0.9 px misregistration drops f10 from 0.234 to
0.107 and both corrections restore 0.234; a picture enlarged 2.85 times against itself reads 1.001. One test first
failed for want of a stimulus: with no noise the small picture was censored at its Nyquist and the pair read 2.85;
with noise it reads 1.001 (kept in the file as written).

**Readings** ([review/results/](review/results/), every line with its job file in [review/jobs/](review/jobs/)):

| Job | Pairs | none | model, mean / median | free, mean / median |
| --- | --- | --- | --- | --- |
| Tile against F1, the lane's pairs | 46 | 1.82 / 1.47 | 2.117 [2.06, 2.18] / 2.095 [1.94, 2.18] | 2.126 / 2.100 |
| Tile against F2, the lane's pairs | 42 | 0.89 / 0.63 | 1.976 [1.92, 2.04] / 1.995 [1.84, 2.05] | 1.964 / 1.954 |
| Tile against F1, this review's pairs | 62 | | 2.128 / 2.173 | 2.141 / 2.182 |
| Tile against F2, this review's pairs | 58 | | 1.933 / 1.984 | 1.915 / 1.970 |
| Failing, truth 1.0: F1 halves enlarged onto the close-up grid | 46 | 1.005 / 1.017 | 1.016 / 0.997 | |
| Failing: the tile reduced 2.85 times and enlarged (the lane's) | 46 | 1.84 / 1.47 | 1.179 / 1.230 | 1.180 / 1.231 |
| Null: F1 against F2, 181 px tiles | 767 | 0.61 / 0.62 | 0.955 [0.95, 0.96] / 0.966 | 0.952 / 0.960 |
| Positive: 2026-11-23 close against life size | 251 | | 1.452 / 1.489 (halves not a similarity, 0.27 px) | 1.641 [1.57, 1.72] / 1.757 [1.69, 1.84] |
| Four-shot against single shot (m = 1) | 27 | | 1.777 / 1.839 (single halves not a similarity, 0.51 px) | 1.423 [1.37, 1.47] / 1.419 [1.34, 1.53] |

Threshold: F1, model, mean: 2.26 at S/N 3, 2.12 at 10, 2.07 at 30 (median 2.12, 2.10, 2.11). Registered with this
review's own global fit (m 2.910) instead of the lane's, every tile reading rises about 2 %
([review/results/main-F1-ownreg-first.json](review/results/main-F1-ownreg-first.json)); the lane's fit is the nearer
one at the pairs (claim 1).

## Findings by claim

**1. Scale.** [review/reg_diag.py](review/reg_diag.py), [review/results/reg-diag-F1.txt](review/results/reg-diag-F1.txt).
On 906 common SIFT and AKAZE matches, a similarity fitted per third of the close-up gives m 2.848, 2.867, 2.879,
2.866 and 2.897 and rotation 10.06 to 10.32 degrees, residual 1.2 to 5.3 px of the 1x picture; within 700 px of the
pairs, m 2.856 and 9.97 degrees, residual 7.2 px. A focus-stacked 3-D subject seen from another camera position on
another night is not one similarity away; the lane's own fit had 9 patches and a 3.0 px residual. The record should
say "about 2.85 (2.85 to 2.90 across the field), turned about 10 degrees". The ratio of claim 2 scales with m: the
choice moves it by 0.25 % (near the pairs) to 2 % (this review's global fit).

**2. Detail.** Reproduced by independent code within 1 % on the same pairs, and within 4 % on another selection.
**Pair selection:** the rule (both depth maps in focus inside their band over half the cells) is a sound rule, but
the record does not show it was fixed before the readings; the scoping fixed the method, the pass line and the
controls, not the selection. This review therefore tried a selection that favours the 1x picture
([review/pairs_focus.py](review/pairs_focus.py), [review/results/pairs-focus.txt](review/results/pairs-focus.txt)):
ranking pairs by the 1x tile's own S/N in 0.09 to 0.14 cycles/close px and keeping its best 3/4, 1/2 and 1/4, the
reading goes 2.07, 2.05, 2.04 (mean; lane's pairs) and 2.06, 2.02, 1.97 (this review's pairs), with the 1x f10
rising from 0.151 to 0.161, near its Nyquist 0.175. An out-of-focus 1x reference is not what makes the number; it
explains about 3 to 7 %. F1's focus index at the pairs is 43 to 54 of 61 (the lane's `pair-depths.txt`), not at
the band's end.
**Fooled up, not removed:** the 1x reference is night 7 (crossed polarisers, "some glint still remain"), the tile
night 9 (polariser and lamp state not recorded; camera moved). The subject's contrast as lit enters S. On the lane's
pairs the close-up carries 1.25 to 1.4 times the 1x picture's contrast amplitude at the lowest subject frequencies
(0.01 to 0.03 cycles/close px, where neither lens loses contrast), measured against the truth-1.0 input on the same
pairs ([review/extra.py](review/extra.py), [review/results/extra.txt](review/results/extra.txt)); on this review's
own pairs the same figure is 1.02 to 1.07, but there it is calibrated with the other pair set's input, so it is only
approximate. If that excess is lighting, the as-shot reading would be about 1.8 to 2.0 and the equal-light one 1.55
to 1.7 (DERIVED, a bound, cause UNVERIFIED). It does not reach 1.4.

**2b. Equal light.** The lane's derivation (S/N scales with light per area of subject; read the same curve at a
threshold raised by that factor) is sound for shot noise. The factor is the weak part: from the mean level per pixel
times m squared it is 2.81 (F1) and 2.53 (F2) on this review's reading of the lane's pairs (the lane: 2.93, 2.59);
from one half's noise power at the same pixel frequency (0.30 to 0.45 cycles/px, what the S/N actually saw) it is
3.34 and 2.39, and 5.5 and 3.7 on this review's own pairs, where dark tiles weigh more. The equal-light reading
over those factors: 1.83, 1.78 (F1), 1.74, 1.76 (F2), 1.85, 1.62, 1.68, 1.58 (this review's pairs). Hence 1.6 to
1.85. The light check from the RAW files themselves was not made (no reader for the `.straw` archive outside the
engine): the factor stands on the masters.

**3. Null and failing input.** The null (0.953 by the lane; 0.95 to 0.97 here) compares two captures of the same
set-up on the same night: it is the reference's own spread (F2's f10 is 4 to 8 % above F1's on the tile's area too), not a
bias of the estimator. The lane's failing input does not have 1.0 as its truth: it keeps the close-up's light per
area (about three times F1's) and its S/N stays over 10 right up to the 1x Nyquist, where radial bins also take in
the square passband's corners (up to 0.247 cycles/close px), so it reads 1.18 to 1.24. Its job (stay under 1.4) it
does. The truth-1.0 input this review built (the 1x halves themselves enlarged 2.85 times onto the close-up's grid,
the same pairs, the same corrections) reads 1.016 / 0.997 (model, mean / median) and 1.005 / 1.017 uncorrected: the
estimator carries no bias above about 2 % across the change of scale, so no bias correction of the headline is
called for beyond that. The lane's blur, sharpening, level and noise plants were not re-run; the self-tests above
cover the same behaviour on synthetic pictures.

**4. The shift correction.** What it corrects: the two half renders anchor their solves separately; their scales
differ by -398 ppm (the tile) and +122 ppm (F1), so the halves sit 0.9 to 1.4 px apart in the close-up and 0.45 px
in F1, varying smoothly across the frame. A joint render has no such offset, so removing it restores what the
product's own stack has. How it is fitted: the lane fits two numbers per tile from the cross-spectrum's phase below
0.2 cycles/px. This review fitted instead **one similarity for the whole picture** (4 numbers from 208 tiles,
residual 0.054 px), which cannot follow a tile's noise, and read the same (table). Can it inflate a reading on its
own: on pure noise it makes no signal (self-test); on the truth-1.0 input it reads 1.0; on the failing input it
lowers the reading. A correction that lifted the failing input would be a fault; this one does the opposite.
Without it the estimator cannot tell the tile from its failing input, so "1.40 without the correction" should be
dropped from the record as a reading: it is a measure of the misregistration. What remains uncorrected: the scale
change across one tile, at most 0.2 px end to end, which can only lower the close-up's reading. Where the halves are
not one similarity apart (the 2026-11-23 close tile, 0.27 px; the single shot, 0.51 px) the whole-picture model and
per-tile shifts disagree, and the per-tile reading is the right one; on the tile and on F1 and F2 they agree.

**5. Positive control.** The 2026-11-23 pair (f/5.6, close tile against life size, the lane's X and Y masters)
reads 1.64 (mean) to 1.76 (median) with per-tile correction on 251 pairs chosen by this review's rule, and 1.45 to
1.49 with one whole-picture similarity, which does not fit that tile's halves (residual 0.27 px; the lane found
0.64 px). So the lane's 1.75 to 1.80 holds and 1.96 is not reproduced by any arm. The scoping declared that the
positive control "must reproduce the f/5.6 reading of 1.96 ... before the f/8 tile is read": that condition was not
met, and the record says so plainly. Which is nearer the truth: the new reading, ARGUED. The 1.96 came from regions
picked per capture rather than the same subject areas, without re-registered halves; it was DERIVED by the scoping
review from a table. Wording follows: "about twice" for f/5.6 should become "about 1.7 to 1.8", and the f/8 headline
should not be read as confirming that earlier figure. It does not lower the f/8 headline, which was read with the
same estimator as the 1.75.

**6. Single shot.** This review's selection (no depth map for the single shot, luma clipping only) kept 27 pairs
against the lane's 14 and read 1.42 [1.37, 1.47] (mean) and 1.42 [1.34, 1.53] (median) with per-tile correction.
With one similarity per picture it reads 1.78 to 1.84, but that model fits the single shot's halves badly (residual
0.51 px against 0.05 px for the four-shot halves), so the per-tile reading is the one to trust. The level per pixel
is 0.265 of the single shot's (2.5 s against 10 s: 0.25), so "equal light" holds. The lane's crop shows the
difference at native scale (softer, less colour, clipped glints rendered as blotches). Fit to state, in these words:
"On one band of one capture, at base exposures only, four-shot carried about 1.4 to 1.5 times the single shot's
detail at equal light." Not more general than that.

**The refused single-shot render** (ARGUED from the code, no fix). The engine's log for `S-full`: "in-focus survey:
0 of 83 planes from the follower's journal, 83 surveyed here", then "Error: the in-focus solve is singular"
(`crates/strehl-cli/src/align-infocus.rs`, `solve_track`, lines 2380 to 2435). The in-focus alignment
(`STREHL_ALIGN_TILES=infocus`, the desktop's setting) takes the single-shot capture's 83 frames as 83 planes: the
highlight frames (0.5 s and 1/20 s, 4.3 and 7.6 stops under the 10 s base) are not folded into their planes as a
four-shot ladder is. Likely path, not traced: frames 4 to 8 stops dark give the solve almost no in-focus tiles above
its content floor, and frames that share a plane's focus give its second-difference prior in focus position no
spacing to work with (`normalised_positions`, the prior at lines 1832 to 1863), so the normal equations go
singular. A single-shot capture with highlight groups is something the product's own plan and
host made (night 9, and the night 7 survey arms), and the refusal comes as a generic numerical error, not a message
saying why: a bug, not a design. Which row makes the matrix singular was not traced.

**7. Crops.** The lane's crops: one display transform per strip after one level gain on the 1x side (0.24 to 0.40,
recorded), the close-up a plain cut at native scale (no resampling; `crops.py` lines 155 and 165), the 1x picture
brought through the fitted similarity with Lanczos4, origins and sizes in `tile-vs-1x-crops.json`: fair. The places
were chosen by rule, but the rule ranks windows by the close-up's own high-band power, so it picks the close-up's
richest places. **Blind places** ([review/blind_crops.py](review/blind_crops.py); seed 20261217 written into the
script before any crop was made; a permutation of the lane's 46 in-focus pair centres, 800 px apart; the lane's
display transform imported unchanged): at close-up origins (4672, 1856), (6720, 5440) and (5696, 5696), 384 px,
[review/crops/](review/crops/) (`review-blind-lin-*` and `review-blind-photo-*`). The gain is plain in the first
(spines and scales of the leg: crisp edges against soft ones) and the second (glint points small and sharp against
blurred discs); the third is mostly dark ground with a band of scales at its foot, where the close-up is sharper but
the place shows little. By eye the same structures sit at the same places in all three; the glints differ in place
and size between the nights, which is lighting, not detail.
**Web size.** The lane's Web pair is not alike side to side. What differs: the close-up is darker and more
contrasty in tone (each picture's own product tone); the 1x picture's glints on the pronotum are larger and
brighter (F1 is out of its band there, so they are blur discs, and the lighting differs); the close-up's band misses
the femur's outer hairs, which F1 has sharp; the scale texture on the leg reads alike. So the sentence should be:
"At the Web preset the leg's detail looks the same in both; the pictures still differ in tone, glints and which parts
are in focus, and none of those differences is the close-up's extra detail." Sizes in between, the same place, both
finished pictures, one resampling each ([review/crops/review-sizes-x2112-y3392.png](review/crops/review-sizes-x2112-y3392.png),
rows: Web, the 1x picture at 50 %, at 100 %): no gain at Web; at 50 % a slight crispness of the scale outlines in
the close-up; at 100 % the gain is plain (ARGUED, my eye). DERIVED from the readings: the 1x picture's detail above
noise (f10 0.146 to 0.158 cycles/close px against its Nyquist 0.175) fills an output up to about 0.83 to 0.9 of the
1x picture's native size; any smaller export cannot carry the close-up's extra detail. For a whole-weevil export the
gain starts to show at about 8 000 px across (the 1x picture's 9 504 px framing) and is complete only at about
2.1 times that.

**8. Costs** (DERIVED from `facts-tile.txt`, `facts-single.txt` and the rig record): (60 220 - 56 225) / 17 + 1 =
236 planes; 35.3 min / 120 planes = 17.65 s a plane, 69.4 min; 29.83 GB / 120 = 0.249 GB a plane, 58.7 GB; single
shot 236 x 14.4 s = 56.6 min and 17.7 GB; left out (58 180 - 56 225) / 17 + 1 = 116 planes, 1.7 to 1.9 mm: all as
the lane states. Whole weevil, 14 to 16 tiles at most a whole depth each: 0.83 to 0.94 TB (the lane: "0.8 to 0.9")
and 16.3 to 18.7 h of capture, which leaves out each tile's 15-minute settle: a hold is capped at 90 minutes (night 9,
the cap 04:15:13 for a hold from 02:45:13) and a 70-minute tile fills one, so a whole weevil is 14 to 16 holds and up
to 3.5 to 4 h of settles more, 20 to 23 h in all (DERIVED). A 59 GB tile does not fit D: as it stood on night 9
(40 GB allowed, 56 to 60 GB free). Peak private 31.9 GB for the 960-RAW render: VERIFIED in the lane's
`renders.txt`; a 1 900-RAW render is UNVERIFIED, as the lane says.

## Process facts

- **Render clock times** (the lane's `render\*\log.txt` first lines and `renders.txt`, MEASURED): the lane's batch
  waited on `quiet.flag` from 04:07:21 to 06:16:21 (its `batch1.log`); its first render started at **06:19:25**
  (`T-odd`) and its last ended at **06:47:10** (`S-full`, exit 1). Every one of its 22 renders started after 06:18.
  The 04:07:11 line is a refusal test (quiet.flag present, nothing run). Four seed-copy failures at 06:19:22 to
  06:35:17 ran nothing (the copy fails before the lock). This review's two renders: 06:58:27 to 06:59:01 and 06:59:09 to
  06:59:31, the owner away (idle over 17 000 s, no Wow).
- **The owner's cache** (`%LOCALAPPDATA%\strehl`, [review/results/listing-checks.txt](review/results/listing-checks.txt),
  names and counts only): **1 file** written after 03:50 on 2026-12-17, in `hold-programs` (the rig lane's record
  names the hold program's own log there; holds ran to 06:12:56). No file in any cache folder.
- **The captures:** the lane recorded **no hashes** of them; its `render.py` compared names, sizes and write times
  before and after every render (all "input-unchanged True"). The journals' SHA-256 are of the RAWs before archiving
  and do not match the `.straw` files (2 of 2 probed), so they cannot be checked without the engine's decoder. The
  four folders' listings: files equal to the journal (960, 83, 368, 368 `.straw`), no other files beyond the four
  journal files, latest write 03:35:46, 03:48:53 (12-17) and 03:16:22, 04:28:38 (12-16): nothing written after 03:50
  on 12-17 (MEASURED). Byte-unchanged is shown only for what the two re-renders read (VERIFIED by their masters).

## Not checked

- The even halves, the full renders, F2, X, Y, W and S renders were not re-rendered; their hashes are the lane's.
- The light per area from the RAW levels (no Python reader for `.straw`); the exposure record (2.5 s against 5 s)
  and the masters' levels agree with each other only through the master's normalisation, which was not traced.
- The lane's blur, sharpening, level and noise plants on the real tile; the 2026-11-23 reading of 1.96's own method.
- Night 9's polariser and lamp state (not in the rig record); whether the low-frequency contrast excess is lighting.
- The owner's look at the crops (the pass line's second half) is still owed.
- A second close-up capture (the close-up's own capture-to-capture spread) does not exist.

## Files

[review/](review/): `review_detail.py` (the estimator), `review_selftest.py`, `make_jobs.py`, `run_jobs.py`,
`jobs/*.json`, `reg_diag.py`, `pairs_focus.py`, `extra.py`, `transfer_check.py`, `blind_crops.py`,
`capture_hashes.py` (the probe), `listing_checks.py`, `make_render_wrapper.py`, `render_review.py`;
`results/` (each job's JSON and log, the self-tests, the registration, pair, extra and listing results); `crops/`
(three blind places, `lin` and `photo`, the sizes strip, `review-blind-crops.json`). The two re-renders were deleted
at the end (rule 58: command above, build `desktop-fc8611a18cf28ab6`, hashes in `results/review-renders.txt` and
`results/R-*-sha256.txt`); the lane's `render` folder and every capture are untouched.
