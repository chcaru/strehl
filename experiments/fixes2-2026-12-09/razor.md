# Fix round 2 of 2026-12-09, lane fix2-razor-2026-12-09: the rainbow streaks on the razor bevel

**Status:** reported. Author-run; no independent review. No code changed, no rig contact, nothing
flipped. Scripts in [razor/](razor/), small results in [razor/results/](razor/results/); scratch
`C:\strehl-scratch\sw\fix2-razor` (cleaned at the end); owner-facing crops in
`C:\strehl-scratch\sw\shared\fix2-razor`.

**Verdict: the colour is in the light that reached the sensor, not made by the pipeline.** Each
single exposure, read from its own Bayer sites with no member mixing, already carries the bevel's
rainbow at the same strength as the four-shot assembly; four exposures taken at different instants
through a CFA shifted by one photosite agree on it; a 10x shorter exposure, a capture 36 minutes later
at ISO 3200 and neighbouring focal planes show the same colour map; and the colour gets **stronger**
as the aperture closes, which sampling and registration artefacts cannot do and diffraction by the
grind marks predicts. Diffraction by the grind marks is the leading explanation (ARGUED); a thin-film
(coating) interference colour is not excluded by these captures (capture request below). The
pipeline adds about 10 % on top through the optical restoration (sharpening each colour's own
blur); the camera-to-sRGB matrix roughly doubles the camera-RGB chroma, as it does for any narrow-band
colour. No stage invents the streaks.

## Inputs and build

- M1 `D:\StrehlCaptures\stack-1796815577662-6379` (f/8, 1/2 s, ISO 100, 31 planes 62505..62895 step
  13, highlight groups 1/20 s and 1/200 s on odd planes), E1 `D:\StrehlCaptures\stack-1796817766087-6379`
  (f/8, ISO 3200, 16 planes 62630..62855 step 15, 0.4 s, 1/10 s and 1/160 s on every plane), the rig
  lane's reduced R1 sweeps `C:\strehl-scratch\sw\rig\r1\<arm>` (member 0's CFA crops of five razor-edge
  ROIs, seven aperture arms, 30 positions 62600..62774). All read only.
- RAW crops ([razor/extract.py](razor/extract.py)): every member of every group, four 512 px ROIs in
  active photosites, through the audit's shared loader (`common.decode`: rawpy, `raw_image_visible`
  copied inside the context, active area, black removed; archived RAWs restored to scratch and deleted
  at once). ROIs: `bevel_a` [2752, 5904] (around e1m1's crop razor-edge x5950 y2800), `bevel_b`
  [5152, 7232] (around razor-edge-low x7280 y5200), `pla` [2352, 5152], `body` [3200, 6600]
  ([top, left], 512 x 512). Bevel mask: 30-150 photosites right of the cutting edge
  x = 0.554 y + 4488 (rig.md).
- Renders: release `strehl` built from origin/main **967da548c** in the lane scratch
  (`--version` 0.1.0-alpha.6 (967da548cb0d), sha256 `736d6b57...3802`), through
  [razor/render.py](razor/render.py) (e1m1's render.py: the desktop's settings, private cache per
  arm, `--master`), one render per `render.lock` hold, [razor/arms.sh](razor/arms.sh). The default arm's
  master is byte-identical to e1m1's M1 master (`3aa46098...e734`, built from 61a428e6e plus the
  root's flips): VERIFIED. Other lanes were busy on the host; no timings taken or needed.
- Python 3.12, numpy 2.4.4, scipy 1.17.1, scikit-image 0.26.0, rawpy 0.27.0.

## 1. Single exposures against the four-shot assembly (MEASURED, [razor/metrics.py](razor/metrics.py))

Chroma = ln(R/G), ln(B/G) after smoothing each colour at sigma 2 photosites (normalised convolution
over one member's own sites for a single exposure; the plain four-shot assembly, every site's colours
taken from the members whose photosite there carries them, for four-shot), mask mean removed; rms over
the bevel band. M1 base groups at planes 20-29 (the bevel's focus is plane 25-26, target 62817-62830):

| ROI, groups | single exposure, each member | four-shot | member-pair correlation | shared / member-specific rms | four-shot vs mean single, corr | lateral-CA share R^2 (R / B) |
| --- | --- | --- | --- | --- | --- | --- |
| bevel_a, base p20-p29 | 0.334-0.356 | 0.334-0.354 | 0.949-0.975 | 0.330-0.349 / 0.053-0.077 | 0.993-0.994 | 0.03-0.08 / 0.02-0.07 |
| bevel_b, base p20-p29 | 0.393-0.424 | 0.392-0.421 | 0.946-0.975 | 0.389-0.415 / 0.062-0.093 | 0.994 | 0.16-0.21 / 0.04-0.13 |
| bevel_a, 1/20 s p23, p25, p27 | 0.355-0.365 | 0.350-0.356 | 0.909-0.915 | 0.340-0.347 / 0.106-0.109 | 0.992 | 0.06-0.07 / 0.03-0.05 |
| bevel_b, 1/20 s p23, p25, p27 | 0.412-0.431 | 0.412-0.422 | 0.931-0.941 | 0.403-0.415 / 0.104-0.110 | 0.994 | 0.18-0.20 / 0.06-0.11 |

Compensating each member's measured residual (0.0-0.6 px) changes the four-shot value by under 0.15 %.

**Controls, on the same texture** (the group's own four-shot green as a white scene at the real
channel levels, remosaicked into four members with Poisson-Gaussian noise at ISO 100; the inputs that
must make each reading fail). Base groups p20-p29, both bevel ROIs:

| plant | single exposure | four-shot | member-pair correlation |
| --- | --- | --- | --- |
| neutral, members exact (x0) | 0.022-0.043 | 0.009-0.011 | -0.24 to -0.08 |
| neutral, measured residuals (x1) | 0.021-0.038 | 0.009-0.013 | -0.15 to -0.06 |
| neutral, 4x the measured residuals | 0.020-0.037 | 0.010-0.015 | -0.14 to +0.10 |
| coloured: the measured mean single-member chroma painted on (painted rms 0.288-0.350) | 0.263-0.313 | 0.262-0.312 | 0.96-0.98; recovered against painted 0.981-0.987 |

(On the 1/20 s groups the neutral plants read 0.072-0.092 single, 0.033-0.045 four-shot, correlation
-0.08 to +0.03: noise at a tenth of the light.)

So sampling (Bayer aliasing in a single exposure, with noise) makes 5-13 % of the observed chroma
and member misregistration, even at four times the measured residuals, 2-4 %, and both give
**uncorrelated** member maps (the CFA moves one photosite between members, so a sampling colour
changes sign); the observed maps agree at 0.95-0.98 (0.91-0.94 on the 1/20 s groups). The estimator
recovers a real colour of this size and shape (coloured plant). The lateral CA of the RAW (the
profile's -465/+206 ppm: about 0.7 px red at bevel_a, 1.6 px at bevel_b) explains 3-8 % of red's
chroma variance at bevel_a and 16-21 % at bevel_b, and the pipeline removes it.

The PLA and blade-body ROIs carry 0.12-0.21 with member agreement 0.86-0.94 (real tint, glints and
CA in the RAW; not neutral references). Under the 1/20 s groups the PLA's member agreement falls to
0.48-0.53 (S/N: a tenth of the light on the dark PLA).

## 2. The colour map is the object's (MEASURED, [razor/stability.py](razor/stability.py))

Chroma maps (four-shot, sigma 2) registered on green by phase correlation, correlation against M1's
plane 25 base group inside the bevel band; coarse = sigma 8, fine = sigma 2 minus sigma 8.

| compared with M1 p25 base (1/2 s) | bevel_a corr (coarse / fine) | bevel_b corr (coarse / fine) |
| --- | --- | --- |
| M1 p25, 1/20 s group (10x less light, other instants) | 0.991 (0.997 / 0.988) | 0.995 (0.998 / 0.993) |
| M1 p23 / p27 base | 0.989 / 0.987 | 0.991 / 0.988 |
| M1 p13 base (12 planes, 156 units out) | 0.755 (0.943 / 0.649) | 0.800 (0.957 / 0.719) |
| M1 p1 base (24 planes out) | 0.414 (0.813 / 0.130) | 0.403 (0.840 / 0.084) |
| E1 p13-p14, 1/10 s, ISO 3200, 36 min later | 0.984-0.986 | 0.983-0.985 |
| E1 p13-p14, 1/160 s | 0.932-0.934 | 0.961-0.964 |
| E1 p13-p14, 0.4 s base (clips 18 % / 31 % of the bevel band in some member) | 0.768-0.771 | 0.645-0.649 |

Through focus the correlation falls smoothly on both sides of plane 25 and **never changes sign**
(axial colour would flip a fringe's colour across focus); the chroma rms falls with defocus (0.35 ->
0.19 over 24 planes), blur mixing neighbouring colours. The exposure rung changes the colour only by
clipping: E1's 0.4 s base clips part of the bevel and is the one arm that disagrees.

## 3. Aperture: the colour strengthens as the aperture closes (MEASURED, [razor/r1chroma.py](razor/r1chroma.py))

R1, member 0 alone (one exposure, no pipeline), single-exposure chroma rms at sigma 2 in the bevel
band of the five edge ROIs, grouped by the bevel's fine energy (green lattice minus its sigma 1.5
smoothing, power over level squared) so that arms are compared at matched sharpness. The bevel's own
focus lies beyond the sweep's end (62774), so every R1 reading is somewhat defocused.

| fine energy | f/5.6 | f/6.3 | f/7.1 | f/8 | f/11 (1 s) | f/11 ISO 400 (1/4 s) | f/5.6 repeat |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0.020-0.035 | 0.263 (38) | 0.276 (30) | 0.291 (28) | 0.304 (25) | 0.327 (20) | 0.330 (22) | 0.268 (35) |
| 0.035-0.050 | 0.273 (32) | 0.289 (22) | 0.307 (17) | 0.318 (19) | 0.345 (18) | 0.348 (16) | 0.277 (25) |
| 0.050-0.070 | 0.280 (14) | 0.304 (27) | 0.317 (21) | 0.338 (12) | 0.363 (20) | 0.366 (20) | 0.273 (13) |
| 0.070-0.100 | - | 0.300 (18) | 0.336 (21) | 0.351 (18) | 0.387 (31) | 0.393 (32) | - |

(counts of group x ROI readings in brackets; every edge ROI separately shows the same order.) The
f/5.6 repeat 17.5 minutes later reproduces f/5.6 (within 0.01), and f/11 at a quarter of the light
and 4x the ISO equals f/11 at 1 s, so neither drift nor exposure/noise makes the trend.

**Control** ([razor/plant-blur.py](razor/plant-blur.py)): the neutral plant blurred by 0-2 px before
sampling: its single-exposure chroma **falls** (bevel_a 0.031 -> 0.022, bevel_b 0.024 -> 0.019, the
noise floor) as blur rises. A sampling colour moves opposite to the measured trend.

**Why diffraction predicts it (DERIVED/ARGUED).** The grind marks are a random grating across the
bevel: a groove spacing d sends wavelength lambda into direction sin(theta_out) = sin(theta_in) + m
lambda / d. The lens accepts a cone of object-side half-angle NA = m_opt / (2 N (1 + m_opt)), about
0.066 at f/5.6, 0.046 at f/8 and 0.034 at f/11 for m_opt = 2.83, so each point sends a wavelength
band of width about d x 2 NA into the lens: for d = 2 um, 260 nm at f/5.6 (nearly white), 180 nm at
f/8, 135 nm at f/11. Closing the aperture narrows the band and saturates the colour; along a groove the
local spacing varies, so the colour changes along each streak, as seen. Not measured: the groove
spacing (at 1.33 um per photosite at the object, the grooves sit at or below the optics' cutoff, about
0.28-0.36 cy/px at f/8) and the lamp's angle.

## 4. What the pipeline does to it (MEASURED, render arms)

Each arm switches one stage off against the desktop's settings; sRGB chroma rms (result.tiff 16-bit,
smoothed at sigma 2, bevel band of e1m1's two crop boxes) and median HSV saturation
([razor/crops.py](razor/crops.py)); master sha256 in [razor/results/arms-sha256.txt](razor/results/arms-sha256.txt).

| arm | switch | razor-edge chroma / saturation | razor-edge-low chroma / saturation |
| --- | --- | --- | --- |
| default | (desktop settings) | 0.511 / 0.471 | 0.575 / 0.486 |
| glint layer off | `STREHL_GLINT_LAYER=off` | 0.511 / 0.472 | 0.575 / 0.486 |
| highlight fusion off | `STREHL_HIGHLIGHT_FUSION=off` | 0.511 / 0.471 | 0.575 / 0.486 |
| gamut knee off | `STREHL_GAMUT_KNEE=off` (master bytes unchanged) | 0.520 / 0.471 | 0.591 / 0.486 |
| lateral CA off | `STREHL_FIX_CA=off` | 0.489 / 0.491 | 0.571 / 0.544 |
| CA refinement off | `STREHL_REFINE_CA=off` | 0.487 / 0.480 | 0.521 / 0.495 |
| chroma smoothing off | `STREHL_CARRY_RGB=raw` | 0.515 / 0.526 | 0.576 / 0.549 |
| **restoration off** | `STREHL_OPTICAL_RESTORE=off` | **0.457 / 0.418** | **0.532 / 0.432** |
| single exposures | `STREHL_PIXEL_SHIFT=member1` (each plane's member 1, demosaiced; no carry, no restoration) | 0.449 / 0.425 | 0.496 / 0.443 |
| all of the above off | glint, restoration, carry raw, CA, highlight fusion, knee | 0.484 / 0.463 | 0.621 / 0.512 |

- **Every arm shows the streaks** (crops below); the single-exposure render keeps 86-88 % of the
  default's chroma and the all-off arm 95-108 %.
- The **optical restoration** adds about 10 % (0.457 -> 0.511, 0.532 -> 0.575; saturation +13 %):
  it restores each colour's own diffraction blur (cutoffs R/G/B 0.389/0.436/0.502 on M1) toward one
  target, so fine colour contrast rises with fine luminance contrast. In the linear master at bevel_a
  ([razor/compare.py](razor/compare.py): master against the plain four-shot assembly of plane 25 mapped
  by a fitted 3x3 colour transform) the default reads 1.14x (sigma 2) and 1.18x (sigma 0.7) the
  transformed RAW chroma; restoration off 1.04x and 1.00x. Whether that 10 % overshoots the truth is
  not measured.
- The **colour transform** (as-shot white balance, then the decoder's camera-to-sRGB matrix) takes
  the camera-RGB chroma 0.351 to 0.661 at bevel_a (fitted map, linear): normal for saturated,
  narrow-band light, and the reason the streaks read as rainbow rather than tint.
- Glint layer, highlight fusion, chroma smoothing (rms), the gamut knee (-2 to -3 %) and the CA stages
  (+-5 %, which way depends on where the streak ends sit) do not make the colour. The bevel_b master
  comparison is less clean (registration shift 10-11 px against plane 25, fit R^2 0.88; lateral CA
  1.6 px there) and is not used for the verdict.

## Fix

None: the streaks are a property of the light. If the owner prefers a quieter bevel, the levers are
optical and aesthetic, not corrections: a wider aperture (f/5.6 reads 13-17 % less chroma than
f/8 at matched sharpness, and loses detail, rig.md R1), a broader or more diffuse light (more angles
per point, a whiter mix; ARGUED), or restoration off (about -10 %, and its detail gain with it). A
"desaturate fine chroma" filter would remove real colour; not proposed.

## Capture request (optional; decides diffraction against thin-film interference, not the pipeline)

For the root, after 02:30, same staging (razor + PLA, closest focus), f/8 unless stated:
1. **Aperture at the bevel's own focus:** four-shot groups at 62760..62880 step 6 (the bevel's f/8
   focus is about 62817-62830 on M1; the R1 aperture focus shifts put f/5.6 about 48 units higher and
   f/11 about 13 lower) at f/5.6 (1/4 s), f/8 (1/2 s) and f/11 (1 s), ISO 100. Predicts (diffraction):
   chroma rms rising f/5.6 < f/8 < f/11 at each arm's own best focus.
2. **Blade rotated 90 degrees in its plane** (grind marks turned against the lamp), refocused on the
   bevel, f/8 1/2 s, a dozen planes through the bevel's focus. Diffraction: the colour map changes
   entirely (different orders enter the lens); a thin-film colour keeps its hue distribution.
3. Optional: the same with the lamp moved round the subject by about 45 degrees instead of the blade.

## Files

- [razor/rzlib.py](razor/rzlib.py) (assembly, single-exposure colour, chroma, mask),
  [razor/extract.py](razor/extract.py), [razor/look.py](razor/look.py) (focus and residuals per group),
  [razor/metrics.py](razor/metrics.py), [razor/stability.py](razor/stability.py),
  [razor/r1chroma.py](razor/r1chroma.py), [razor/plant-blur.py](razor/plant-blur.py),
  [razor/render.py](razor/render.py), [razor/arms.sh](razor/arms.sh), [razor/compare.py](razor/compare.py),
  [razor/crops.py](razor/crops.py), [razor/panel.py](razor/panel.py), [razor/r1strip.py](razor/r1strip.py)
- [razor/results/](razor/results/): `metrics-m1.json/.log`, `stability-m1.json/.log`,
  `stability-e1.json/.log`, `r1chroma.json`, `compare-arms1.json`, `compare-arms2.json`,
  `m1-arm-crops.json`, `arms-sha256.txt`, `look.json`

**Crops** (`C:\strehl-scratch\sw\shared\fix2-razor`, native, no resampling; origins in the JSON beside
them):
- `m1-<arm>-razor-edge-x5950-y2800-400px.png` and `...-low-x7280-y5200-400px.png` for every arm
  (result.tiff >> 8, e1m1's boxes), and `m1-razor-edge*-strip-default-minimal-member1-restoreoff.png`
  (the four side by side, 6 px white gaps);
- `raw-bevel_{a,b}-g48-p25-base-*.png`: the RAW alone, plane 25 base group: the plain four-shot
  assembly, the same with residuals compensated, the four-shot at sigma 2, and each member alone at
  sigma 2; one display transform per ROI (white balance = the bevel band's mean colour, scale = its
  99.5th percentile of green, gamma 1/2.2; `raw-bevel_*.json`);
- `r1-edge4-aperture-strip.png` (f/5.6, f/7.1, f/8, f/11, f/5.6 repeat; member 0 alone, matched fine
  energy, one white balance, each scaled by its own green mean; `r1-edge4-aperture-strip.json`).
