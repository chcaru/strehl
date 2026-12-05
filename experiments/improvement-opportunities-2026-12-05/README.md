# Improvement opportunities, second survey: the record (2026-12-05)

Evidence for [the proposal](../../docs/proposals/2026-12-improvement-opportunities-2.md).
Nothing here changes product code. Everything measured is author-run, on one subject (the
green scarab as the owner had staged it), on one evening, with no independent review.

**Build and state.** `main` at `f4d89cf15` with the specular-subject lane's uncommitted tree
beside it (read, never built or run by this survey; no `cargo` command was run). Installed
desktop `desktop-4c24c220cf1a732c`. Pi host as deployed, driven through
`outputs/shelly-power-2026-11-18/bench.py`. Camera: A7CR, FE 100 mm Macro GM with the 2x
converter, ISO 100, electronic shutter throughout (EXIF `ShutterCount` 2 on every frame),
SteadyShot off, USB 5000 Mbit/s. Host load: the analyses ran two or three at a time on the
owner's machine; no timing in this record is a performance figure.

## Layout

| Path | What |
| --- | --- |
| `reviews/` | Seven reviews written for the proposal (code citations, sources, long tail). `ui-tools/` holds the scripts that took the UI review's screenshots; the screenshots were deleted at clean-up. |
| `rig/` | What drove the rig. `rig.py` (up, down, focus, test), `find-focus.py`, `twins.py`, `twin-schedule.py`, `perturb.py`, `extra.py`. |
| `analysis/` | The estimators. Each script's docstring states its method, what can fool it and its controls. |
| `results/` | The small result files (1.1 MB), by experiment. `results/rig/series.jsonl` lists every capture taken: label, time, positions, shutters. |

The session took 39 `survey` stacks on `D:\StrehlCaptures` (22 GB; every folder is named
in `series.jsonl`). All of them and the scratch folder `C:\strehl-scratch\opps-2026-12-05`
were deleted at the end; the results are in `results/`.

The owner's stacks were read and not changed. The scarab stack analysed is
`stack-1796268703331-23913` (2026-12-02, 182 planes, 91 highlight groups).

## What was run on the rig

All through the product's host as `survey` captures (`capture_positions` with explicit
positions; never followed, stacked or listed). Times in minutes from the first twin pass
(unix 1796465654).

| Minutes | Label | What |
| --- | --- | --- |
| -4.5 (fitted) | | camera on; `find-focus.py` |
| -2.2 | | lamp on |
| 0 to 27.6 | `twin-p1` to `twin-p10-prelamp` | ten positions 19500 to 20715 (135 apart), single shots, 2.5 s, f/5.6, ten passes |
| 15.1 | `shutter-series-20105` | twenty single shots at one position, 1/60, 1/15, 1/4, 1, 2.5 s four times |
| 16.9, 21.9 | `fsweep-1`, `fsweep-2` | 36 positions 20000 to 20210, 1/30 s, f/5.6 |
| 19.3 to 20.3 | `four-60`, `four-2500`, `four-1000th` | four-shot groups at 20105 |
| 23.0, 24.0 | `fsweep-f8`, `fsweep-f11` | the same sweep at f/8 (1/15 s) and f/11 (1/8 s) |
| 28.4 to 38.4 | | **lamp off** (`perturb.py lamp`), then passes at 0, 2, 4, 7 min |
| 47.0 to 57.0 | | **camera off** (`perturb.py camera`), then passes at 0, 2, 4, 7 min |
| 65.0 to 74.8 | `sharp-f56-a`, `sharp-f8`, `sharp-f11`, `sharp-f56-b` | 21 positions 20150 to 20250, 2.5 s, 5 s, 10 s, 2.5 s |
| 74.8 to 78 | `ab-single-a`, `ab-four`, `ab-single-b` | position 20469 at 1/30 s: 40 single shots, 10 four-shot groups, 40 single shots |
| 108.7 to 120.2 | `sharp2-f56-a`, `sharp2-f63`, `sharp2-f71`, `sharp2-f8`, `sharp2-f56-b` | 26 positions 20150 to 20400, 2.5 s, 3.2 s, 4 s, 5 s, 2.5 s |

At the end: aperture f/5.6, shutter 2.5 s, four shots per plane and the focus position as
found (20742), lamp and camera off (`rig.py down`). Managed power was off when the session
began and was left off.

## Results, with the command that produced each

Commands are run from `analysis/`; `S` is the scratch folder, `R` is `results/`. Labels:
MEASURED unless marked.

### 1. Drift (proposal section 3.1)

```
python twin-register.py S/rig/series.jsonl S/twin S/twin/twins.json twin-p1
python twin-summary.py R/twin/twins.json R/rig/series.jsonl
python drift-model.py R/twin/twins.json R/rig/series.jsonl R/twin/drift-model.json
python twin-residual.py R/twin/twins.json twin-p15-precam
python hot-sites.py S/twin R/twin/twins.json R/rig/series.jsonl R/twin/hot-sites.json
```

- Estimator control (planted 150 ppm, 80 µrad, 0.40, -0.25 px): read 148.9 ppm, 79.1 µrad,
  0.398, -0.248 px; residual 0.005 px.
- The series is the table in the proposal; `R/twin/drift-model.json` holds every pass.
- Lamp off (10.9 min between passes): walk +1.02 px, scale +44.9 ppm, roll +24.1 µrad;
  the 7.2 min before: -0.71 px, +33.4 ppm, +37.2 µrad.
- Camera off (10.9 min): walk +6.46 px, across +0.02, scale -53.8 ppm, roll -20.8 µrad,
  residue -0.12 px. Seven minutes after: -5.02 px, +40.9 ppm, +17.9 µrad.
- Warm-up law for the walk after the camera came back: -4.32 + 7.30 exp(-t / 5.5 min),
  rms 0.12 px on four points (three parameters: it says what time constant is compatible,
  not how good an exponential is). First warm-up with tau 6 min: switch-on at -4.5 min,
  asymptote -4.82 px, rms 0.086 px (tau 4: 0.29; 8: 0.12; 12: 0.26).
- Hot sites: 46 sites on the ground above 8 DN in four selection frames. Mean excess per
  pass on the two frames not used for selection: 5.3, 5.1, 5.9, 6.1, 7.3, 6.1, 7.7, 9.0,
  10.7, 10.5 | lamp off | 12.1, 12.6, 12.7, 11.7, 12.1 | camera off | 8.1, 6.5, 8.6, 9.9 DN.
  Control sites -0.26 to +0.24 DN; ground level 5.69 to 6.38 DN. Correlation with scale
  0.84, with the walk -0.44. The temperature in kelvin is ARGUED (doubling per 6 to 7 K).
- Focus creep: section 3 below (glints) and section 5 (body).

### 2. Motion during readout (proposal section 3.2)

```
python stack-index.py <scarab stack> S/scarab/index.json
python glint-cache.py <scarab stack> S/scarab/index.json S/scarab/hl 0 highlight
python glint-track.py S/scarab/hl S/scarab/glints.npz
python glint-remeasure.py S/scarab/hl S/scarab/glints.npz S/scarab/glints-rg.npz
python rolling-sway.py <scarab stack> S/scarab/index.json S/scarab/glints.npz S/scarab/glints-rg.npz S/scarab/hl/meta.json S/scarab R/scarab/rolling-sway.json <43 frame indices>
python rolling-sway-pool.py R/scarab/rolling-sway.json R/scarab/rolling-sway-pool.json
python fixed-stretch.py R/rig/series.jsonl S/ab R/ab/fixed-stretch.json ab-single-a ab-four ab-single-b
python row-trace.py measure R/rig/series.jsonl S/ab ab-single-a ab-four ab-single-b
python row-trace.py analyse S/ab R/ab/row-trace.json ab-single-a ab-four ab-single-b
python shutter-series.py <shutter-series folder> S/shutter R/shutter/shutter-series.json
```

- Scarab stack, joint fit on 22 groups with 400 glints or more: row slope 0.254 (vertical)
  and 0.157 (across) px per frame height; column control 0.094 and 0.061; errors 0.033,
  0.023. Roll against member 1: -0.052 ± 0.030, -0.134 ± 0.036, -0.094 ± 0.031 px per
  frame height. Planted control (0.3 px, 6 rad per readout) read 6.4 rad, explained 0.40.
- Fixed position, pair slopes rms (px per frame height): singles 0.811 and 0.976 vertical,
  0.364 and 0.426 across; four-shot members 0.740 and 0.348; column control 0.065 to 0.095
  and 0.043 to 0.055; errors 0.03 to 0.06. Lag-1 correlation of the pair slopes -0.49,
  -0.46.
- Trace about the mean inside the rows the glints cover (0.378 to 0.654 of the frame
  height): 0.047 ± 0.004, 0.046 ± 0.006, 0.060 ± 0.006 px vertical; 0.024, 0.023, 0.027
  across; by column 0.007 to 0.012 and 0.005 to 0.007; rows shuffled 0.000 to 0.004;
  planted 0.2 px at 3 cycles read 0.134 to 0.137 rms (0.141 expected). The sinusoid
  spectrum below 4 cycles per frame is not usable with this cover (the planted 3-cycle
  signal leaks into every lower bin).
- Position of the picture, single shots: rms about a line 0.218, 0.210 px vertical and
  0.078, 0.100 across; rms difference by lag (1.6, 3.2, 4.9, 8.1, 13, 19 s): vertical
  0.153, 0.223, 0.284, 0.320, 0.302, 0.369 and 0.174, 0.249, 0.291, 0.332, 0.336, 0.247;
  across 0.107 to 0.131 and 0.116 to 0.156; white part from second differences 0.082,
  0.098 (vertical), 0.072, 0.093 (across).
- Exposure-time series (44 compact glints): position scatter 0.10, 0.17, 0.17, 0.16, 0.10
  px vertical at 1/60, 1/15, 1/4, 1, 2.5 s; size against 1/60 s: +0.07 ± 0.03 (1/15) and
  +0.11 ± 0.03 px² (1/4) vertical, with the split-half control at 0.065 ± 0.045.
- DERIVED: blur of about 0.1 px rms inside a 2.5 s member, 2 to 5 % at the sampling limit.
  ARGUED: about one cycle per readout. UNVERIFIED: the readout time.

### 3. Glints as a star test (proposal section 3.3)

```
python glint-fit.py S/scarab/glints.npz R/scarab/glint-fit-rg.json S/scarab/glints-rg.npz
python glint-colour-focus.py S/scarab/glints.npz R/scarab/glint-colour-focus.json
```

20,244 tracks, 4,912 size fits, 765 compact. In-focus variance 1.79 px² (quartiles 1.16,
2.26; 5th percentile 0.46). Disc growth 0.170 px per unit (quartiles 0.135, 0.215).
Radial minus tangential focus 0.55 ± 0.43 units; placebo 0.44 ± 0.42. Vertical minus
horizontal focus -2.71 ± 0.46 units; in-focus size 1.78 (vertical) against 1.56 px².
Red minus green focus 4.80 ± 0.27 units, blue minus green 9.1 ± 1.0 (316 tracks).
Synthetic control: truth 0.6, 0.45, 2.5 px² read 0.56 to 0.58, 0.48, 2.50.

### 4. Aperture, on glints (proposal section 3.4)

```
python sweep-glints.py S/rig/series.jsonl S/sweeps fsweep-1        (and -2, -f8, -f11)
python sweep-compare.py S/sweeps R/sweeps/drift.json fsweep-1:5.6 fsweep-2:5.6
python sweep-compare.py S/sweeps R/sweeps/aperture.json fsweep-2:5.6 fsweep-1:5.6 fsweep-f8:8 fsweep-f11:11
python aperture-flux.py S/sweeps S/rig/series.jsonl S/flux R/sweeps/aperture-flux.json fsweep-2:5.6:0.0333 fsweep-1:5.6:0.0333 fsweep-f8:8:0.0667 fsweep-f11:11:0.125
python sweep-stretch.py S/sweeps R/sweeps/sweep-stretch.json fsweep-1 fsweep-2 fsweep-f8 fsweep-f11
```

The numbers are the first table of the proposal's section 3.4. Repeat control: best focus
+1.2 to +1.5 ± 0.17 units in 5 minutes (so 0.25 unit a minute), light 1.00 (body) and 1.01
(glints).

### 5. Aperture, on the lit body (proposal section 3.4)

```
python aperture-sharpness.py R/rig/series.jsonl S/sharp R/sharp/aperture-sharpness.json sharp-f56-a:5.6 sharp-f56-b:5.6 sharp-f8:8 sharp-f11:11
python aperture-sharpness-stack.py S/sharp/powers.npz R/sharp/aperture-sharpness-stack.json sharp-f56-a sharp-f56-b sharp-f8:8 sharp-f11:11
R2_MIN=0.3 SHARE_MIN=0.03 python aperture-sharpness-stack.py S/sharp/powers.npz R/sharp/aperture-sharpness-stack-loose.json sharp-f56-a sharp-f56-b sharp-f8:8 sharp-f11:11
```

- Tiles: 364 body tiles of 256 px; 10 with a wide-open peak well inside the sweep in both
  wide-open arms (11 with the looser thresholds, same numbers); 7 of them in the
  stopped-down arms. Cross/auto share at the peak 0.96; fit R² 0.99.
- Amplitude against the mean of the two wide-open sweeps, rings 0.015-0.03 to 0.20-0.25
  cycles per px. Repeat: 0.998, 0.999, 1.007, 1.007, 1.007, 1.009 (± 0.002 to 0.007).
  f/8: 1.041, 1.066, 1.133, 1.221, 1.291, 1.337 (± 0.018, 0.012, 0.015, 0.018, 0.024,
  0.032). f/11: 1.078, 1.064, 1.136, 1.224, 1.265, 1.266 (± 0.045, 0.020, 0.027, 0.033,
  0.029, 0.028). Diffraction alone (N 13.1 at f/5.6, 0.55 µm): f/8 0.975, 0.947, 0.898,
  0.821, 0.713, 0.573; f/11 0.944, 0.882, 0.773, 0.607, 0.390, 0.150.
- Best focus: repeat +2.0 ± 0.3 units (8.3 minutes later), f/8 -11.0 ± 0.35, f/11 -13.5 ±
  1.1. Width (full width at half the band's power): 68 ± 4 units wide open; ratio 1.111 ±
  0.010 at f/8 and 1.571 ± 0.041 at f/11.
- Controls. Planted blur (sigma 1 lattice sample): power 0.931, 0.759, 0.401, 0.109,
  0.012, 0.0007 against 0.923, 0.726, 0.364, 0.085, 0.008, 0.0003 expected. "Ground"
  control: 0.139 at f/5.6, which is not a failure of the estimator but of the control (the
  darkest tiles of these frames hold defocused light at f/5.6; the same tiles at f/11 read
  0.0005 off the axes). Banding: on those tiles the two lattices share 15 to 26 % of their
  power within one bin of the fx = 0 axis, so both axes are left out of every ring.
- **Second run** (`extra.py sharp2`, 45 minutes later, a wider sweep in third-stops; the
  same two commands with `S/sharp2` and labels `sharp2-f56-a sharp2-f56-b sharp2-f63:6.3
  sharp2-f71:7.1 sharp2-f8:8`; results in `R/sharp2/`). 358 body tiles, 30 selected, 28 in
  the stopped-down arms. Repeat: 1.004, 1.004, 0.998, 0.995, 1.000, 1.014 (± 0.003 to
  0.016). f/6.3: 1.003, 1.020, 1.048, 1.075, 1.101, 1.103 (± 0.001 to 0.012). f/7.1:
  1.018, 1.037, 1.098, 1.176, 1.238, 1.274 (± 0.005 to 0.024). f/8: 1.031, 1.039, 1.121,
  1.217, 1.307, 1.351 (± 0.009 to 0.031). Best focus: repeat +1.0 (9.6 minutes later),
  f/6.3 -5.5 ± 0.35, f/7.1 -7.5 ± 0.35, f/8 -10.25 ± 0.44. Width 71 ± 3 units wide open;
  ratios 1.000, 1.040 ± 0.014, 1.116 ± 0.018. Planted blur: 0.930, 0.749, 0.392, 0.106,
  0.012, 0.0006. The two runs' f/8 arms agree within their errors in every ring.
- The first two versions of this estimator failed their controls and are described in the
  scripts' docstrings and in the proposal's section 3.5.
- What the result does not separate: lens from subject (proposal section 3.4).

### 6. Did not work

- `lamp-ripple.py` on the 1/1000 s four-shot frames: 0.35 counts a photosite; nothing to
  read (`R/ripple/ripple.json`). UNVERIFIED: ripple, readout time.
- `glint-colour-focus.py`: the predicted sign failed.
- `sweep-stretch.py` as a shutter control: confounded by aperture; see its docstring.

## What was not measured

The readout time; micrometres per focus unit; anything on a second subject; any render or
timing; the effect on a finished stack of any item in the proposal. The seven reviews read
code and sources; where the proposal marks an item CODE, a review read the cited lines and
this record did not re-read them.
