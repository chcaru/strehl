# Rig lane, night of 2026-12-07

The rig lane of [the night's build](README.md): the owner's items 5.1 (the butterfly at f/8, GA5's
breathing sweep) and 5.3's measurements (does a camera that is only on warm and walk like one that
is capturing; the walk law; whether sentinel planes are worth their minute). Scripts are in
[rig/](rig/); scratch is `C:\strehl-scratch\night\rig`; machine-readable results for the drift and
capture lanes are in `C:\strehl-scratch\night\shared\rig-results.json`.

Subject: the butterfly, unmoved since the owner's f/5.6 stack
`D:\StrehlCaptures\stack-1796590004308-2293` (2026-12-06; 99 four-shot planes 22275..23055 step 8,
0.5 s at ISO 100, highlight groups every second plane at 1/20 s with the 1/200 s reaction, FE 100mm
F2.8 Macro GM + 2x TC, reference focus 22642, 1038 s, camera on 18 min at its start).

## Plan (written before 03:00; no rig contact before then)

1. 03:00: take `rig.lock`; read the thermostat and record it; switch it off; record the host's
   whole state as found (`stack8.py found`).
2. **Arm IDLE** (`warm.py arm idle idle 40`): from a cold camera (plug off at least 30 minutes),
   camera and lamp on, connected and otherwise idle; a probe every 3 minutes at P0 = 22642
   (a 4 s thermometer frame and a 0.5 s frame, single shots) and a 17-frame through-focus sweep
   (P0 +- 40, step 5) at the start, middle and end. Then camera and lamp off for at least 30
   minutes.
3. **Arm CAPTURING** (`warm.py arm capturing capturing 40`): the same probes and sweeps, and between
   them four-shot ladders at the base exposure, continuously, as in a stack (deleted as they land).
4. The butterfly at f/8 through the product path (`stack8.py run 800 655370 65546 65636 -10 f8`):
   1.0 s base, 1/10 s highlight groups, 1/100 s reaction (each the f/5.6 value times (8/5.6)^2 to the
   camera's nearest), both marks 10 units lower (survey section 3.4: best focus 10 to 14 units lower at
   f/8). The camera is warm (40 minutes on).
5. Sentinels (`stack8.py sentinel f8 <folder>`): first, middle and last planes again, four-shot.
6. GA5's breathing sweep (`breathing-sweep.py`, f/22, 27 positions 30 units apart across the plan,
   then the first again).
7. Restore (`stack8.py restore`), thermostat back, `rig.lock` to `capture`.

A camera plug poller (`poll.py`, every 5 s) records the camera's watts, its power age, the phase and
the live-view counter throughout.

## Instruments, checked before the rig (dry checks on the f/5.6 stack)

[rig/measure.py](rig/measure.py) holds the measurements; each was exercised on the owner's f/5.6
butterfly stack before the rig was touched (VERIFIED; commands below, outputs in scratch).

- **Registration** (the survey's `twin-register.py`, unchanged: 512 px tiles, phase of the
  cross-power, similarity about the frame centre). Planted 150 ppm / 80 µrad / (0.40, -0.25) px
  read 148.3 ppm / 80.1 µrad / (0.398, -0.247) px, residual 0.006 px. Member 3 against member 1
  of one four-shot group (same moment, the actuator's one-photosite step) read (-1.05, +0.91) px
  and -1.7 +- 0.4 ppm: the scale floor is about 2 ppm.
  `python rig/dry-check.py D:/StrehlCaptures/stack-1796590004308-2293 <out.json>`
- **Best focus from a through-focus sweep** (per 128-sample tile of the green lattices, the
  cross-spectrum of the two lattices at 0.06-0.15 cycles/px over the squared level, as the survey's
  `aperture-sharpness.py`; each tile's log power fitted with a parabola over **every** sample at or
  above a quarter of its peak, never three points). Planes 40-60 (step 8) as a sweep: 175 tiles
  with the peak inside, FWHM 69 units (the survey measured 68-71 on the scarab). The same sweep
  from member 3 against member 1 (a different sampling phase, so aliasing differs): best focus
  +0.17 +- 0.04 units over 88 paired tiles, per-tile scatter 0.31 units.
  `python rig/dry-check-focus.py D:/StrehlCaptures/stack-1796590004308-2293 <out.json>`
- **Focus offset of one frame** against a measured sweep (linear interpolation of each tile's log
  power, a common gain, L1 over flank tiles): leave-one-out on the stack, each held-out plane told
  4 units higher reads exactly +4.0 more (it follows a known offset); but the planes themselves
  read -1.6 to +1.8 units off their commanded positions (member 3 agrees with member 1 within
  0.35, so this is the plane, not the estimator's noise: ARGUED, the lens's move-to-move
  positioning scatter, or interpolation over the 16-unit gap the held-out plane leaves). A first
  version (a fitted parabola extrapolated down the flanks, Huber with a moving scale) read -6, +5
  and +25 units on the same frames and was discarded. Consequence: the sweeps' whole-curve fits
  are the focus measurement; a single probe's reading is a secondary track with about +-1 unit of
  scatter.
- **Hot photosites** on the unlit ground: the butterfly fills most of the frame (the render log:
  subject 89 %, background 5 %), so the ground is the darkest 3 % by a 65 px mean, shrunk by 20 px
  (2.4 % of the frame; 4.6 DN, sigma 2.5 DN at 0.5 s), and a hot site must be isolated (4 x its
  four nearest same-colour neighbours' excess) as well as over 8 DN in three 4 s frames. A mock
  arm whose thermometer frames were ordinary frames selected 779,000 "sites" under the survey's
  rule (its darkest quarter takes in the subject here); hence the change.
- **The whole arm analysis** ([rig/warm-analyse.py](rig/warm-analyse.py)) run on a mock arm made
  from the stack ([rig/dry-check-arm.py](rig/dry-check-arm.py)): probe 1 = member 3 read
  (-1.07, +0.89) px, -1.0 ppm; probe 2 = probe 0 read 0; sweep from member 3 read +0.17 +- 0.04.

CLI for renders: built in this worktree at 6e5da304a (`cargo build --release --locked -p
strehl-cli`, 5 m 39 s, NASM from `%LOCALAPPDATA%\bin\NASM`).

## Session log

- 03:00:03 `rig.lock` taken ("rig 2026-12-07 03:00:03").
- **Thermostat**, read before any change (03:00): `selected_mode 1` (Heat), `target_c 21`,
  `indoor_c 21`, `equipment_state 0`. Switched `off` at 03:00 ("Verified mode: OFF"; read back
  `selected_mode 0`, target unchanged 21). To be restored to mode 1 (Heat) at the end.
- Rig as found (`stack8.py found`, 03:00): camera plug off, lamp off, not connected, managed power
  ON, plan 22275..23055 step 8 with both marks NOT set (`start_set`/`end_set` false), shots 4,
  error correction on (2 retakes), f/5.6, 0.5 s, ISO 100, highlight groups 1/20 s with the 1/200 s
  reaction; last run the owner's f/5.6 stack (sequence 8, 2026-12-06 13:04). The camera had been
  off about 14 hours: a cold start.
- First attempt at the idle arm stopped before touching anything: the host refuses `power_plan`
  without a connected camera (409 "Connect a camera that supports verified standby first"); the
  scripts now switch managed power off after connecting and back on before the camera goes off.
- 03:01:11 camera plug on (idle arm); connected 8.1 s later, USB 5000 Mbit/s, the lens woke at
  23055 (the end of the owner's stack: H10's restore). Managed power off for the session.
- 03:02-03:42 arm IDLE: 14 probes (1.0 to 40.0 min), 3 sweeps (1.2, 22.2, 40.2 min, 41-42 s each).
  03:42:11 camera and lamp off (`warm.py off`).
- 04:20:00-05:00:52 arm CAPTURING (camera on at 04:20:00 after 38 minutes off).
- 05:00:55-05:20:09 **the butterfly at f/8** through the product path, camera on 41 minutes:
  `python rig/stack8.py run 800 655370 65546 65636 -10 f8` -> 
  `D:\StrehlCaptures\stack-1796648455445-2293` (99 four-shot planes 22265..23045 step 8, 1.0 s
  base, highlight groups 1/10 s with the 1/100 s reaction, 800 files, 35.8 GB, 1155 s against the
  f/5.6 stack's 1038 s: +11 %). Kept: it is the owner's photograph.
- 05:20:12-05:20:38 sentinels: planes 0, 49 and 98 again, four-shot at 1.0 s (`stack8.py sentinel
  f8 <folder>`, 26 s for the three groups).
- 05:20:39-05:24:15 GA5's breathing sweep: `python
  experiments/green-scarab-quality-2026-12-04/rig/breathing-sweep.py <index.json> 2200 27 30 22275`
  (f/22, ISO 800, 1.0 s, 28 single shots 7.5-7.9 s apart, 22275..23055 then 22275 again 3.5
  minutes after the first; aperture, ISO, shutter and shots restored by the script).
- 05:24 restore (`stack8.py restore`): f/5.6, 0.5 s, ISO 100, highlight groups as found (1/20 s,
  1/200 s reaction), shots 4, error correction on (2), lens at 23055 (where the owner's stack ended
  it and where it woke tonight), managed power ON (set while connected), lamp off, camera plug off.
  Each setting was waited on until the host reported it. Compared with the state found: plan, ROI,
  marks (both unset once disconnected, as found), error correction and power identical; the phase
  reads "disconnected" ("Camera shut down · supply off") where it read "complete", and a
  disconnected host reports `shots_per_plane` 1 (it reads the camera's status, now empty; the
  camera was set to 4 before it went off).
- **Thermostat restored** 05:24: `heat` -> "Verified mode: HEAT"; read back `selected_mode 1`,
  `target_c 21` (unchanged), `indoor_c 19.5`, `equipment_state 1` (heating). The room cooled from
  21 to 19.5 C over the session: an uncontrolled variable across both arms (ARGUED small against
  the camera's own heat, not separated).
- 05:25:01 `rig.lock` set to `capture`. Rig use ended 05:24; the poller stopped.
- Captures deleted after analysis (all made tonight, kind `survey`): the arms' 34 probe and sweep
  folders (9.94 GB) and, as they landed, the capturing arm's 21 ladder runs (81.3 GB).

## Arm IDLE: a camera that is only on (MEASURED)

`python rig/warm.py arm idle idle 40 180`, then
`python rig/warm-analyse.py <series.jsonl> <poll.jsonl> idle warm-idle.json` and
`python rig/hot.py <series.jsonl> hot.json idle` (scratch `C:\strehl-scratch\night\rig`).
Registration control on probe 0: planted 150 ppm / 80 µrad / (0.40, -0.25) px read 148.7 / 80.1 /
(0.397, -0.248).

While idle the host stays connected and pulls live view: the preview counter advanced at a
median **6.2 frames/s** over 423 idle polls (`poll.py`), so "only on" means the sensor reads out
continuously, as the camera does on its own screen. The camera plug drew **3.9 W** (quartiles
3.9 / 3.9 / 3.9) the whole time.

| minutes on | walk down, px | walk across, px | scale, ppm | rot, µrad | residual, px | focus from probe, units | hot sites, DN |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1.0 | 0 | 0 | 0 | 0 | - | 0.4 | 3.82 |
| 4.0 | -3.68 | -0.47 | 8.6 | 9 | 0.03 | 1.8 | 4.06 |
| 7.0 | -5.09 | -0.86 | 23.5 | 33 | 0.05 | 2.8 | 4.29 |
| 10.0 | -5.15 | -1.21 | 54.0 | 52 | 0.05 | 3.3 | 4.48 |
| 13.0 | -5.15 | -1.03 | 68.3 | 51 | 0.06 | 4.0 | 4.80 |
| 16.0 | -5.32 | -1.41 | 59.3 | 64 | 0.07 | 6.5 | 5.03 |
| 19.0 | -5.09 | -1.33 | 73.3 | 69 | 0.08 | 7.2 | 5.32 |
| 22.0 | -5.23 | -1.52 | 78.5 | 66 | 0.08 | 7.6 | 5.55 |
| 25.0 | -4.96 | -1.72 | 81.5 | 73 | 0.10 | 8.7 | 5.76 |
| 28.0 | -4.66 | -1.74 | 91.8 | 75 | 0.10 | 10.9 | 6.19 |
| 31.0 | -4.74 | -1.92 | 90.7 | 73 | 0.11 | 12.0 | 5.97 |
| 34.0 | -4.90 | -2.00 | 85.6 | 65 | 0.12 | 12.2 | 6.24 |
| 37.0 | -4.86 | -2.22 | 87.6 | 70 | 0.13 | 12.5 | 6.60 |
| 40.0 | -4.31 | -2.32 | 105.8 | 67 | 0.13 | 13.4 | 6.60 |

- **Walk:** -4.97 + 8.33 exp(-t / 1.96 min) px down (se of tau 0.37 min; residual 0.28 px), then a
  slow return (+0.9 px from 22 to 40 min); across, a steady -0.05 px/min. The amplitude is the
  survey's (about 5 px), and it is faster: the survey's capturing camera had tau 5.5 to 6 min.
- **Focus creep:** the sweeps' whole-curve best focus moved **+9.1 +- 0.8 units by 22 min and
  +14.4 +- 1.2 by 40 min** (31 paired tiles); the probes' single-frame track agrees (+0.35
  units/min, residual 0.56). 14 units is almost two of the butterfly's 8-unit planes.
- **Scale:** +106 ppm by 40 min (102.8 - 116.1 exp(-t / 14.0 min); residual 6.6 ppm), about 7 ppm
  per unit of creep, near the lens's breathing (the f/5.6 stack's fitted track: 12 ppm/unit):
  the scale drift is mostly the focus creeping, as the survey argued.
- **Sensor warmth:** 2482 hot photosites (the ground is small here; sites picked on the mean of all
  4 s frames, see `hot.py`) read 3.82 DN at 1 min and 6.60 DN at 40 min, still rising (+0.07
  DN/min); sites 6 px away read -0.24 to +0.11 DN. A factor of 1.73 in dark current is about 5 K
  (ARGUED, doubling per 6 to 7 K).

So **yes: a camera that is only on warms, walks and creeps.** The walk is done in about 6 minutes;
the focus creep and the sensor's warming are not done at 40 minutes. (The comparison with a
capturing camera follows; the hot-site column above is the idle-only site set, superseded by the
joint set below.)

## Arm CAPTURING, and the answer (MEASURED)

03:42:11 camera and lamp off; 04:20:00 on again (38 minutes off), connected; the same probes and
sweeps, and between them four-shot ladders at 0.5 s (P0-60 upward in 6-unit steps, 5.5 to 6.7 s a
group, deleted as they landed): 21 runs, 332 groups (1328 RAWs, 81 GB written and deleted), so
with the probes and sweeps the camera was capturing for 2177 of the arm's 2455 s (89 %):
`python rig/warm.py arm capturing capturing 40 180`. Registration control on its probe 0: 148.8 ppm
/ 80.2 µrad / (0.398, -0.248).

| minutes on | walk down, px | walk across, px | scale, ppm | residual, px |
| --- | --- | --- | --- | --- |
| 1.0 | 0 | 0 | 0 | - |
| 4.0 | -3.52 | -0.53 | 17.4 | 0.03 |
| 7.0 | -5.43 | -1.50 | 31.6 | 0.04 |
| 10.0 | -5.88 | -1.89 | 47.9 | 0.05 |
| 13.0 | -7.19 | -2.23 | 50.7 | 0.06 |
| 16.0 | -7.51 | -2.42 | 56.4 | 0.07 |
| 19.0 | -7.78 | -2.55 | 67.9 | 0.07 |
| 22.0 | -8.12 | -2.61 | 68.9 | 0.08 |
| 25.0 | -8.65 | -2.95 | 64.7 | 0.09 |
| 28.0 | -8.15 | -3.01 | 66.1 | 0.10 |
| 31.0 | -8.57 | -3.29 | 65.7 | 0.11 |
| 34.0 | -8.18 | -3.43 | 67.6 | 0.12 |
| 37.0 | -8.13 | -3.44 | 72.1 | 0.12 |
| 40.0 | -8.30 | -3.50 | 68.5 | 0.13 |

Side by side (`hot.py` picked 1633 hot photosites on the mean of all 28 four-second frames of both
arms, so both arms read the same sites; sites 6 px away read -0.30 to +0.18 DN in every frame):

| | IDLE (on, live view) | CAPTURING (as in a stack) |
| --- | --- | --- |
| camera plug, median W | 3.9 | 4.2 (quartiles 4.0 / 4.2 / 4.35) |
| walk down, law | -4.97 + 8.33 exp(-t / 1.96 min), resid 0.28 px | **-8.36 + 9.66 exp(-t / 6.3 min)**, resid 0.24 px |
| walk down at 40 min | -4.3 (turned back after 16 min) | -8.3 |
| walk across at 40 min | -2.3 | -3.5 |
| best focus moved, 22 / 40 min (sweeps) | +9.1 +- 0.8 / **+14.4 +- 1.2** units | +8.5 +- 0.6 / **+13.1 +- 0.5** units |
| scale at 40 min | +106 ppm (still rising) | +69 ppm (flat from 19 min) |
| hot sites, DN, at 1 / 22 / 40 min | 2.71 / 5.85 / 7.94 (x 2.9) | 3.29 / 6.95 / 8.73 (x 2.65) |

**Answer to the owner's 5.3 question ("does just being on actually warm it up -- does it need to
be taking images?"):** being on is most of it. With the camera only switched on (and the host's
live view running, as it always does when connected), the sensor warmed to within about 10 % of
the capturing camera's dark current (7.9 against 8.7 DN at 40 min; about 1 K, ARGUED from the
doubling per 6-7 K), and the lens's focus crept the same (+14.4 against +13.1 units in 40 minutes,
0.26 to 0.29 units a minute still at the end). Taking pictures adds to the picture's **walk**:
8.4 px against 5.0 px down, with a slower time constant (6.3 against 2.0 minutes), and more
across. The extra 0.3 W of a working camera is small; the extra walk is probably the IBIS and
shutter mechanism's own heat near the sensor's mount (ARGUED, not separated here). For a warm-up
rule: **being on for 20 minutes settles the walk either way** (idle: done in 6 minutes; capturing:
95 % in 19 minutes), but **the focus creep does not settle within 40 minutes** in either arm, so a
warm-up cannot remove it; it has to be measured or modelled (sentinels, the drift lane's prior).

Caveats: one subject, one night, one run of each arm (no repeat); the capturing arm began after
38 minutes off and its sensor started warmer (3.29 against 2.71 DN), so the arms are not perfectly
matched at t = 0; the idle arm's three through-focus sweeps (51 frames) are a little work. The
single-frame focus estimate failed in the capturing arm from 28 minutes on (it stuck at 14.95, the
edge of its search), so only the sweeps are quoted for focus. The scale difference (106 against 69
ppm) is not explained: with the same focus creep the lens's breathing (12 ppm a unit) predicts
about 160 ppm in both (UNVERIFIED which part of the scale track is the creep).

## The butterfly at f/8 against f/5.6 (MEASURED)

Both stacks rendered by the same CLI build (6e5da304a's worktree, release) with the old gate and the
half-stack dump, each with a private cache:
`python rig/render.py <name> <stack> STREHL_ENSEMBLE_N_REF=off STREHL_HALVES_DUMP=<dir> --keep`
(f/5.6 167 s before the rig session, f/8 123.9 s at 05:25; host-quiet lock free both times; timings not
comparable for speed, other lanes' load not controlled). Then
`python experiments/opportunities-impl-2026-12-05/analysis/halves.py halves/f56 halves/f8`
(128 px tiles classed on the f/5.6 merge: 732 subject, 19 dim, 19 ground; ratios f/8 over f/5.6,
200-sample bootstrap over tiles):

| ring, cycles/plane px | 0-.02 | .02-.05 | .05-.1 | .1-.2 | .2-.3 | .3-.4 | .4-.5 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| subject signal (cross power) | 1.46 | 1.50 | 1.54 | 1.77 | **2.10** | **2.26** | **2.23** |
| +- | .02 | .02 | .02 | .02 | .03 | .05 | .06 |
| subject noise | 0.89 | 0.83 | 0.90 | 0.96 | 0.99 | 1.00 | 1.03 |
| +- | .06 | .04 | .04 | .03 | .03 | .03 | .04 |

The f/8 merge carries more signal at every scale with the same noise. Part is level: the lowest
ring's 1.46 (x 1.21 in amplitude) says the f/8 stack is about 20 % brighter for the same nominal
exposure (1 s at f/8 against 0.5 s at f/5.6). Normalised by it (DERIVED), the fine rings (0.2 to
0.5 cycles/px) still carry **x 1.44 to 1.55 the power, x 1.2 to 1.25 the amplitude**, and their
signal-to-noise is up x 2.1 to 2.3 in power. The dim and ground classes (19 tiles each) are too few
to read (bootstrap errors as large as the ratios). As on the scarab (survey 2: f/7.1-f/8 gave more
detail than wide open), **f/8 beats f/5.6 on this second subject**.

What else differs: the f/8 stack started with the camera on 41 minutes (f/5.6: 18) and its
alignment was tighter (in-focus census at span 4: 0.09 px against 0.17 px; stillness of base members
0.061/0.088 px across/down against 0.072/0.172). The restoration targets differ: f/8 measured its own
diffraction cutoffs (green 0.632 cycles/px, one aperture fitted to three channels, residual 0.0003)
and chose sigma 0.67 px; f/5.6 could not measure them and used a stored fit from another stack
(green 0.768) with sigma 0.58 px. The halves are before restoration, so the rendered pictures differ
less than the table: native 384 px crops of both results (`rig/aperture-crops.py`, masters
registered by phase correlation, offset (8, 10) px, identical display transform) show the same scale
pattern with the ridges on the scales a little more distinct at f/8 (crops 0, 2 and 5 viewed) and no
visible loss anywhere (ARGUED by eye). The stack took 1155 s against 1038 s (+11 %, the longer base
shutter). The f/8 stack is kept: `D:\StrehlCaptures\stack-1796648455445-2293`.

Caveats: one pair, different minutes of warm-up, marks 10 units lower at f/8 (so a different depth
range at the ends); halves fold half the frames each (halves.py's own caveat).

## GA5: the breathing sweep against the fitted tracks (MEASURED; gate FAILS)

The sweep (05:20-05:24, f/22, ISO 800, 1.0 s, single shots 30 units apart over the plan, then the
first position again after 207 s) was read by `python rig/breathing-analyse.py breathing-index.json
breathing.json <map> <stack> <name> ...` (neighbouring pairs registered with the similarity fit on
512 px tiles; planted-similarity control read 149.96 ppm / 79.87 µrad / (0.398, -0.249) against 150
/ 80 / (0.4, -0.25); drift from the repeat: -5.0 ppm and (0.53, 0.15) px in 207 s, removed linearly).

The lens breathes **linearly: 12.64 ppm per focus unit** (101 ppm per 8-unit plane), 25.7 ppm rms
about the line over the 780 units, no curvature worth a term (quadratic -2.5e-4 ppm/unit^2, 3 ppm
less residual). The 30-unit steps scatter by 25 ppm (sd), which is the lens's move-to-move scatter
(about 2 units; the instrument's own error is about 1 ppm). Against four tracks fitted at runtime:

| map | mean, ppm/plane (sweep) | 15-plane windows over 10 ppm/plane | rms difference | worst window |
| --- | --- | --- | --- | --- |
| f/5.6, in-focus (S4, scale poly3; the one rendered) | 96.2 (100.3) | **47 of 84** | 14.2 | planes 0-15: 61.5 against 99.5 |
| f/5.6, ordinary (S3) | 98.4 (100.3) | 16 of 84 | 6.9 | planes 45-60: 114.9 against 99.0 |
| f/8, in-focus (S4, poly3; the one rendered) | 98.2 (99.1) | 4 of 84 | 5.8 | planes 2-17: 86.0 against 99.2 |
| f/8, ordinary (S3) | 101.2 (99.1) | 21 of 84 | 7.1 | planes 63-78: 113.8 against 101.0 |

**Gate (every 15-plane window within 10 ppm/plane): fails on all four maps.** The means agree
within 4 %, so the tracks get the total right and bend it locally; the worst failures are the
in-focus map's cubic at the f/5.6 stack's start (-38 ppm/plane over 15 planes, about 3 px at the frame
corner by the end of the window, DERIVED) and wobbles of about +-15 in the ordinary maps. The
sweep's own error over a 15-plane window is about 2.5 ppm/plane (DERIVED: 25 ppm per position,
independent, over 14 planes), and the stacks' thermal scale drift is under 0.3 ppm/plane (the
capturing arm's law at 18 and 41 minutes on), so the departures are the fits'. For the drift lane:
a linear breathing prior of 12.64 ppm/unit (or the curve itself) is what the lens does; a cubic in
plane index is freer than the lens and spends its freedom at the stack's ends. Curve, tracks and
windows: `rig-results.json` section `breathing`.

## Sentinel planes (V3) on the f/8 stack (MEASURED) and the recommendation

After the stack, planes 0, 49 and 98 were taken again (four-shot, 1.0 s; `stack8.py sentinel`,
26 s) and member 1 of each was registered against member 1 of the original
(`python rig/sentinel-analyse.py series.jsonl f8 sentinels.json`; control 149.78 ppm / 79.86 µrad
against 150 / 80; focus against a local through-focus sweep of the stack's own planes k +- 6):

| plane | minutes since the original | walk down, across, px | scale, ppm | focus moved, units |
| --- | --- | --- | --- | --- |
| 0 (22265) | 19.3 | +0.19, -0.97 | +30.3 +- 2.2 | (-0.9 +- 2.3, one-sided; control failed) |
| 49 (22657) | 9.8 | +0.33, -0.33 | +23.1 +- 0.8 | **+1.45 +- 0.25** (member-3 control +0.20 +- 0.34) |
| 98 (23045) | 0.6 | -0.54, -0.26 | -18.2 +- 1.5 | (+3.9 +- 2.2, one-sided) |

Plane 98, re-shot 36 s later, is the floor: the lens re-positioned to the same command reads -18 ppm
and 0.6 px, so **the lens's move-to-move scatter (about +-20 ppm, +-1.5 units) is as large as
anything a warm camera does in 20 minutes**: 30 ppm and 1 px at 19 minutes, +1.45 units of focus at
10 minutes (0.15 units/min, about half the arms' end-of-arm rate, DERIVED). The end planes cannot
measure focus (their sweep is one-sided: the stack has no planes beyond them) and plane 0's
member-3 control failed (-8.1 +- 3.1 against 0), so only the middle sentinel measures focus.

Cold case (DERIVED from the capturing law, not measured with sentinels): a stack started at
power-on walks 7.8 px down and about 65 ppm and creeps about 8.5 units of focus in its first 20
minutes; sentinels would see all of it. But walk and scale are already fitted at runtime from the
stack itself, and what the warm-up wait (V5) is for.

**Recommendation: sentinels default OFF.** Numbers: on a warm camera they cost 26 s (2.3 % of a
19-minute stack) and 12 RAWs (0.65 GB, 1.8 % of the stack), and they measure changes (1 px, 30 ppm, 1.5 units)
no larger than the lens's own move-to-move scatter; walk and scale are measured better by the
stack's own alignment; the end planes cannot measure focus. Keep them as an option; if it is used,
the middle plane is the one that measures focus, and it earns its 9 s only when a stack starts
within about 20 minutes of the camera going on (focus creep 0.3-0.4 units a minute then, against a
depth of field of a few units at f/8). Better than either: the warm-up wait, which the walk law says
needs about 20 minutes for the walk (focus does not settle; the drift lane's prior can carry it).

## Rig and machine at the end

- Rig: as found except the transient fields listed in the session log (05:24). Thermostat: HEAT,
  target 21 C (unchanged), indoor 19.5 C at 05:24.
- Disk (D:, written only by the receiver): the f/8 stack kept, 35.8 GB; everything else made tonight
  deleted (probes, sweeps, ladders, sentinels, breathing frames).
