# qh-compute: frontier computation (quality hunt, 2026-12-18)

Lane `qh-compute`, worktree `C:\strehl-scratch\impl\wt\qh-compute`, branch `impl/qh-compute` from main
a9f1e46c7. Scratch `C:\strehl-scratch\impl\qh-compute\`. Evidence and scripts under
[qh-compute/](qh-compute/). Labels: MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED. Author-run, not
reviewed.

## Summary, ranked by gain and confidence

| Id | What | Gain | Label | Confidence |
| --- | --- | --- | --- | --- |
| [02](#qh-compute-02-the-restorations-square-root-domain-brightens-textured-areas-greener-on-the-scarab) | The restoration's square-root domain raises the level of textured areas (green +2 to +3 %, up to +5.7 %); a level-keeping correction costs no detail | colour and level as recorded; half a code on average, up to 3 to 4 codes, at native and Web size | MEASURED (two stacks; the cause in green by emulation and an engine dose and response) | medium-high |
| [01](#qh-compute-01-the-master-keeps-noise-where-the-lens-passes-nothing-cleaning-it-is-safe-and-invisible) | The master keeps noise past the lens's cutoff (today's restoration doubles it on texture); removing it is safe | invisible; HDR export 1.7 % smaller | MEASURED | high (safe), low (worth a switch) |
| [03](#qh-compute-03-a-per-window-per-frequency-restoration-takes-a-third-off-the-fine-noise-of-texture-unseen) | A per-window, per-frequency restoration inside the gate | -32 to -41 % fine-band noise power on texture at equal signal; invisible | MEASURED (half-stack truth, plant, placebo) | high on the numbers, low on worth |

Negatives: N1 sixteen shots and super-resolution (nothing at the close-up), N2 reduced-resolution processing
(a fifth of the pixels at most), N3 the noise gate (withholds little that holds detail; lambda 0.33 not worth
it), N4 the past-band noise meter (tracks the level, not the scale). Leads 2, 3 and 6 are answered by known
ground (below); nine ideas are listed untested with the test for each.

The one-line reading: at f/8 with the converter the optics, not the computation, set what the picture can
hold; tonight found no computation that adds visible detail, one small systematic error in today's
restoration (02), and confirmation that the noise the restoration leaves in the finest band is invisible.

## Leads and where they stand against known ground

| Lead | Known ground first | What this lane did |
| --- | --- | --- |
| 1 Noise past the optical cutoff | restoration.md R3 step 7 (the leak, `STOPBAND` proposed), R5 (coherent power past the cutoff); restore-gear round 3 (the gate holds the ground at x1.007 / x1.002) | measured on masters; prototype |
| 2 Through-focus restoration, the glow beside hairs | SYNTHESIS facts 1275-1353 (halo, two-layer unmixing dead on real captures), F4 closed not built, F5 (6 % veil, half kept) | not re-run: known ground |
| 3 Focus by colour | F3 built, parked 2026-12-13 (f3-focus.md: +11 % / +8 % red at closest focus, three lines fail) | not re-run: known ground |
| 4 Variance through the fusion, a denoiser told the variance | D7 proposed, D9 tried (invisible), F2 closed "not now" | the gate measured (N3); a per-window design on half-stacks (entry 03) |
| 5 What the oversampling is worth | N10 (S1 5.3), S2 item 13 | DERIVED numbers |
| 6 Depth as a product | F1 stopped, D4 relief built as a control | ideas with tests only |
| 7 Other | | the square-root level bias (entry 02); the past-band noise meter (N4) |

## Inputs, renders and the build (shared by the entries)

- Capture: the scarab head product stack of 2026-12-10, `C:\strehl-scratch\frontier\caps\stack-1796903300319-8919`
  (52 planes 55 760 to 56 780 step 20, f/8, ISO 100, 2 s with a 0.2 s rung on every second plane, 312 RAWs;
  black ground and glints in the frame). Read only; the listing was unchanged after every render.
- Build: the round's reference `C:\strehl-scratch\impl\integration\c19\package\strehl-cli.exe`
  (`strehl 0.1.0-alpha.6 (desktop-ba170de2daa14c26)`).
- Driver: `qh-compute/scripts/render.py` (step0-analysis's, with the queue ticket and a wait for 33 GB):
  the desktop's four-shot environment at every default, `STREHL_DECODE_THREADS=4 STREHL_READ_AHEAD_MB=1024
  STREHL_PYRAMID_WORKERS=2`, GPU fold, a private empty cache and a scratch `LOCALAPPDATA` per render,
  `gpu.lock` held, idle 300 s or more.

| Render | Switches | Master SHA-256 | Available at start / lowest (GB), peak private (GB), wall |
| --- | --- | --- | --- |
| prod-def | defaults, `STREHL_OPTICAL_RESTORE_DUMP` | `dbbd6f27...` | 33.0 / 20.5, 30.7, 60 s |
| prod-off | `STREHL_OPTICAL_RESTORE=off` | `d01a59c6...` | 33.1 / 19.9, 27.5, 56 s |
| prod-gate033 | `STREHL_RESTORE_NOISE_GATE=0.33` | `5907864e...` | 33.3 / 21.0, 30.4, 48 s |
| half-odd, half-even | odd and even planes, base groups only (`qh-compute/scripts/arm.py`, hard links into the scratch copy), `STREHL_OPTICAL_RESTORE=off` | `1a3794b3...`, `de015745...` | 33.9 / 26.3, 22.7, 24 s; 34.0 / 26.8, 21.8, 22 s |
| cu-def | night 11 close-up, defaults, dump | `9c4616c7...` | 33.1 / 18.5, 33.3, 58 s |
| cu-off | night 11 close-up, `STREHL_OPTICAL_RESTORE=off` | `166694a9...` | 33.6 / 21.2, 29.8, 48 s |
| prod-sigma100 | `STREHL_OPTICAL_RESTORE_SIGMA=1.0` (entry 02's dose and response) | `01a02da3...` | 33.1 / 20.8, 30.7, 54 s |

- Second stack: the rig lane's close-up of tonight, `C:\strehl-scratch\impl\rig\caps\night11\product\stack-1797591159745-115392`
  (weevil at 2.85x, 64 planes 60 000 to 61 071 step 17, f/8, ISO 100, 8 s with 1.3 s and 1/8 s groups, 512
  RAWs). Its restoration: 9 usable tiles of 75 planned (66 near clipping), green cutoff used 0.460 (fitted
  0.428), designed rise x4.15, green gate weight mean 0.122 (`qh-compute/results/cu-def-restoration-lines.txt`).

- The restoration's own lines (`qh-compute/results/prod-def-restoration-lines.txt`): green cutoff used 0.460
  (fitted 0.440, cube root 0.433), red 0.410, blue 0.529; Detail safe, target 0.70 px, designed rise x5.27
  ("even the widest target exceeds the budget"); the noise gate's green weight has mean 0.052, under 0.1 on
  93.9 % of samples and over 0.9 on 4.0 %; kernel signal gain at 0.4-0.5 cycles/px x3.72 (green).
- Develop: `strehl-cli develop <master> --out <tiff>` with no recipe, the same for both arms of a pair. It is
  not byte-equal to the render's own `result.tiff` (max 11 372 of 65 535 apart; not looked into), so the
  pairs are "same develop, both arms", not the render's finished file.

## Entries

### qh-compute-01: the master keeps noise where the lens passes nothing; cleaning it is safe and invisible

- Where: engine (restoration, write).
- What is lost today: nothing the eye sees. The finished master carries noise in the band past the lens's
  cutoff (and on textured areas today's restoration multiplies it), which buys no detail and costs about
  2 % of an HDR export's bytes.
- Evidence:
  - The passband, from the data (MEASURED, `qh-compute/scripts/passband_dump.py` on the prod-def dump,
    `qh-compute/results/passband-dump-prod.txt`; 35 in-focus tiles, the reference pair's cross-spectrum,
    no fit): green's signal-to-noise falls under 0.1 at 0.425 and under 0.02 at 0.435 cycles/px; red at
    0.385 / 0.395; blue keeps a weak tail to 0.515 / 0.625. The null (0.60-0.70) reads 0.00 +- 0.02 in every
    colour. The engine used 0.460 for green, 7 % past where the data say the band ends. On the night 11
    close-up (9 tiles only, `qh-compute/results/passband-dump-closeup.txt`) green falls under 0.1 at 0.395
    and under 0.02 at 0.455, red at 0.345 / 0.385; the engine again used 0.460.
  - What today's restoration delivers, by tile class (MEASURED, `qh-compute/scripts/lead1_masters.py`,
    prod-def over prod-off, 256 px tiles, median; `qh-compute/results/lead1-prod.json`): ground and smooth
    defocus 1.00 at every ring (the gate holds them); on the 87 richest tiles (detail S/N 20 or more times
    the ground's) green amplitude gain 1.53 at 0.21, 2.15 at 0.33, 3.32 at 0.39, **3.91 at 0.41**, then
    **2.58 / 2.10 / 2.02 / 1.87 at 0.43 / 0.45 / 0.47 / 0.49**: its largest gain sits where the reference
    S/N is 0.3 to 2, and it doubles the noise amplitude in a band with no signal.
  - On the close-up (`qh-compute/results/lead1-cu.json`, 152 rich tiles) the same reading: 2.64 at 0.39, then
    1.47 / 1.33 / 1.28 / 1.33 at 0.43 / 0.45 / 0.47 / 0.49; ground and smooth 1.00; ground's share of green
    power past 0.43 is 17 %.
  - The share of the restored master's power at 0.06 cycles/px or more that lies past the band end
    (R 0.40 / G 0.43 / B 0.55): ground R 35 %, G 19 %, B 7.5 %; smooth defocus R 28 %, G 18 %; on rich
    tiles 0.1 % (the signal dominates the total there).
  - The prototype (`qh-compute/scripts/stopband_master.py`): a zero-phase raised cosine from 0.97 to 1.07
    of each colour's band end on the restored linear master. Controls first (MEASURED, same script family,
    on a rich tile of the master): a planted grating at 0.30 cycles/px kept 0.999, at 0.408 (0.95 of
    green's end) 0.990, at 0.494 removed (0.0004); white noise kept 0.589 (the disc's area share). Removed
    rms on the head's texture (master (7350, 2600), 384 px): 1.37 % of the mean level; on defocused
    pronotum 0.05 %; on the ground 3.6 % of a level that renders black.
  - The pair (MEASURED; `qh-compute/crops/stopband-x7350-y2600-384px.png`, origin (7350, 2600), 384 px,
    one develop, panels today | cleaned | difference x16 about mid grey; `-lift4` copies at x4): the two
    cannot be told apart at native scale; the difference is uniform pixel-scale grain, slightly stronger on
    glint cells, with no edge or texture in it. Mean change 0.89 of an 8-bit code, at most 34.6 at a glint.
    The ground crop (8448, 1024) moves 0.02 codes.
  - The owner's HDR preset (AVIF, Rec.2020, HDR, quality 100, speed 2, full size, the same develop):
    22 832 918 bytes today, 22 438 403 cleaned: **-1.7 %**. At the Web size (2 546 px, 3.7x reduced) the
    band is removed by the reduction anyway (DERIVED).
- Cause: MEASURED that the band past 0.43 holds no signal (null-checked) and that today's design keeps a
  gain of 2 there on textured tiles (its cutoff is 0.460, its taper runs from 0.85 of that); the reason the
  joint fit sits high is known ground (restoration.md R1, the joint fit and its grid).
- Proposed fix: none on its own. Fold it into R3 when R3 is built: the aperture-family target is zero from
  the cutoff by construction, and the cutoff should be where the reference S/N ends (the dump already holds
  it, as above) rather than the joint fit. If a switch is wanted before R3:
  `STREHL_OPTICAL_RESTORE_STOPBAND=as-is|clean` (restoration.md R3 step 7's name), default `as-is`; `clean`
  multiplies the restoration's own kernel response by the raised cosine at each colour's data band end (no
  extra pass: the kernel is designed in frequency already; `crates/strehl-core/src/optical-restore.rs`
  `gain_at`, the taper), and also applies the same response to samples the gate holds (today the gate keeps
  their unrestored value, so their past-band noise stays).
- Expected gain: invisible at native scale and at the export sizes; 1.7 % of the HDR file; the past-band
  noise on textured areas (1.4 % of level rms on the head) removed.
- Cost and risks: none at render if folded into the kernel; a cutoff set too low would cut real detail
  (the guard is the data band end, not a fit). Rule 51: no new pass.
- Control: the planted gratings (kept 0.990 at 0.95 of the band end) and the null band (S/N 0.00 +- 0.02
  past 0.60) were run; a cleaned crop showing texture in the difference image would falsify "no signal
  removed", and none shows.
- Known ground: restoration.md R3 step 5 (DERIVED: half the square past the cutoff) and step 7 (the leak,
  the switch name); restore-gear round 3 (the gate holds the ground: x1.007 / x1.002; the leak "not
  visible on this stack's ground"). New: on textured tiles the build of tonight doubles the past-band noise
  amplitude (2.0 to 2.6), the band end read from the dump without a fit, the cleaned picture viewed, and
  the export size. This entry downgrades the leak's importance: cleaned, nothing visible changes.
- Confidence: high that it is safe and invisible (controls, crops, one stack); low that it is worth a
  switch of its own.

### qh-compute-02: the restoration's square-root domain brightens textured areas, greener on the scarab

- Where: engine (restoration, write).
- What is lost today: flux. Where the restoration acts (textured, in-focus areas) it raises the level the
  stack recorded: green by about 2 to 3 % (up to 4.5 to 5.7 %), so restored texture is a little brighter, and
  on the scarab greener, than the light captured and than the gated areas beside it. Small on screen: half an
  8-bit code on average at the Web size, up to 3 to 4 codes; it survives reduction because it is a
  low-frequency change, unlike noise.
- Evidence:
  - MEASURED (`qh-compute/scripts/level_bias.py`; tile mean restored over unrestored, R / G / B, 256 px tiles
    of lead1's classes):

    | Stack | smooth | faint | middle | **rich, median** | rich, 10th to 90th percentile |
    | --- | --- | --- | --- | --- | --- |
    | scarab head, f/8, 56 300 (`level-bias.json`) | 1.000 / 1.000 / 1.000 (400) | 1.000 x3 (64) | 1.000 / 1.000 / 1.000 (19) | **0.996 / 1.022 / 1.000** (87) | R 0.975-1.000, G 1.003-1.045 |
    | weevil close-up 2.85x, night 11 (`level-bias-closeup.json`) | 1.000 x3 (400) | 1.000 x3 (59) | 1.000 / 1.001 / 1.000 (28) | **1.021 / 1.029 / 1.008** (152) | R 1.004-1.049, G 1.005-1.057 |

    On the scarab G/R moves +2.6 % at the median (a green cast on texture); on the weevil red and green rise
    together (brighter, little hue change).
  - Cause, green (DERIVED from the code, MEASURED by emulation): the filter runs on `sqrt(x + o)` and squares
    back (`merge_cmd/optical-restore.rs` `channel`: `(y.max(0.0) + s).powi(2) - off`). A kernel with unit
    gain at zero frequency keeps the mean of the square root, not of the square: what it adds to the local
    variance of the root comes back as level. Today's delivered green response applied that way to the
    unrestored tiles reads 1.0225 on the scarab (engine 1.0221; tile-by-tile correlation 0.958 over 87 tiles)
    and 1.037 on the weevil (engine 1.030; correlation 0.880 over 152); applied linearly (the placebo) it reads
    1.000 (correlation -0.14 and 0.04). Red and blue do not follow the emulation on the scarab (it predicts
    +5 % and +3 %, the engine gives -0.4 % and 0.0 %) and only partly on the weevil (+11 % predicted, +2.1 %
    given): something else acts on them (the colour carry rebuilds them from green, or the gate), NOT SHOWN.
  - Dose and response in the engine (MEASURED, render prod-sigma100, `STREHL_OPTICAL_RESTORE_SIGMA=1.0`, a
    softer target: green's delivered lift 1.08 / 1.03 / 1.03 by band on the rich tiles instead of 1.25 / 1.52
    / 2.20; `qh-compute/results/level-bias-sigma100.json`, the same 87 tiles): green's level rises 1.0040
    (engine) where the square-root emulation of that render's own response predicts 1.0042 (tile-by-tile
    correlation 0.971); at the default dose 1.0221 against 1.0225. The engine's shift follows the predicted
    one at two doses five times apart, so the cause is shown in the engine, not only in the emulation.
  - The prototype (same script): `out' = out - B(out - L)`, `L` the unrestored master under the same delivered
    response applied linearly with the engine's glint split emulated (the layer capped at 4 x the local body
    filtered, the excess added back), `B` a 4 px Gaussian taken over samples away from glints only
    (normalised convolution; a first version without the glint split and the exclusion put coloured blobs on
    strong glints, see below). Rich tiles after it: scarab 1.000 / 1.000 / 1.000; weevil 1.006 / 1.006 /
    1.001 (the part added at the glints themselves stays). Green's amplitude against today's, 0.02-0.06 /
    0.06-0.10 / 0.10-0.15 / 0.15-0.30 / 0.30-0.43 cycles/px: scarab 0.999 / 0.999 / 1.000 / 1.000 / 1.000;
    weevil 1.002 / 1.000 / 1.000 / 1.000 / 1.000. No detail is given up.
  - Pairs, one fixed display transform per stack (each render's own tone points, sRGB;
    `qh-compute/scripts/lin_crops.py`), panels unrestored | today | corrected | (corrected - today) x16 about
    mid grey, or today | corrected | difference:
    - `qh-compute/crops/level-off-today-fixed-x7350-y2600-384px.png` (scarab head, origin (7350, 2600), 384
      px): today and corrected equally sharp; the difference is a smooth loss of green over the textured head,
      none on the defocused pronotum. Second place `...-x6600-y1700-384px.png`.
    - `qh-compute/crops/cu-level-today-fixed-x1700-y1500-384px.png` (weevil scales, origin (1700, 1500),
      384 px, tone 0.00025 / 1.1539): the scales a little less bright after the correction, glints unchanged
      in colour; faint dots remain at the strongest glints in the x16 difference.
    - Web size (box reduction by 3.733 in linear light, the same transform), scarab head region (5600, 1000),
      3900 x 3400 master px: corrected minus today in green -0.53 codes on average, 5th percentile -2.8, 1st
      percentile -4.3; red +0.10, blue +0.01. Crop `qh-compute/crops/level-web2546-today-fixed-x6700-y1300-1433master-384px.png`
      (master (6700, 1300), 1433 px shown at 384; green -1.05 codes on average there). A step in the
      difference panel's background is the prototype's seam between its 1536 px blocks, visible only at x16.
- Proposed fix: in the restoration's write (`channel`, `crates/strehl-cli/src/merge_cmd/optical-restore.rs`),
  after the square-root filter, the carry and the gate: subtract the 4 px Gaussian, over non-glint samples, of
  the difference between the restored channel and the same kernel applied linearly to the capped layer plus
  the carried excess; weight it by the gate's own weight so gated samples keep their unrestored value exactly.
  On the device: one more convolution with the kernel already uploaded, two separable blurs and a mask. Switch
  `STREHL_RESTORE_LEVEL=as-is|keep`, default `as-is` (today's bytes). Alternatively, restore in the linear
  domain with the gate's variance in linear units (idea 8 below), which removes the cause rather than its
  effect.
- Expected gain: the textured areas' level and colour as recorded (green -2 to -3 % at the median, up to
  -5.7 %); on screen about half a code on average, up to 3 to 4 codes, at native scale and at the Web size.
- Cost and risks: a few per cent of the restoration's 4 to 6 s (UNVERIFIED); the owner may prefer the
  brighter texture (it reads as glitter), so it is a choice to show, not a fix to ship unasked. At strong glints
  the emulated linear reference differs from the engine's square-root carry; the first prototype painted blue
  and purple blobs there, which the exclusion removed; an engine version must keep the exclusion. Rule 51
  timings owed.
- Control: the linear placebo (no shift), the emulation's tile-by-tile agreement (0.958 and 0.880 on two
  stacks) and the engine's dose and response (0.40 % at the soft target, 2.21 % at the default, each within
  0.02 points of the prediction) were run; the correction's detail cost was measured (none). Falsified by: an
  engine arm with the square root replaced by a linear filter (same kernel) still shifting green's level.
- Known ground: none found. The square-root domain appears in fixes-2026-12-09 (the gate's variance in it),
  the specular plan (GR1, the glint split in it) and the frontier restoration item (a white-noise test of the
  leak in it); none reads the level, and qh-ground has no row for it.
- Confidence: medium-high for the defect and its cause in green (two stacks, two subjects, two magnifications,
  a dose and response in the engine); red and blue's behaviour unexplained; the on-screen size is small, so
  whether to change it is the owner's call on the crops. Raised further by an engine arm with a linear-domain
  filter.

### qh-compute-03: a per-window, per-frequency restoration takes a third off the fine noise of texture, unseen

- Where: engine (restoration).
- What is lost today: on textured in-focus areas the restoration lifts the whole 0.30-0.50 cycles/px band by
  the same gain whatever each place's own signal, so where a window has no signal at 0.35 to 0.46 the lift is
  pure grain. Today that band carries 5.7 times the unrestored noise power on the scarab's rich tiles. Nothing
  of this is visible at native scale.
- Evidence:
  - The prototype (`qh-compute/scripts/qhc.py` `design_local` / `local_restore`): in 32 px windows (hop 16,
    square-root Hann overlap-add, identity to 2e-15), the window's noise level is read where the optics pass
    nothing (1.10 x 0.43 to 0.50 cycles/px) and taken as flat across the band times a calibration of 2.24;
    signal per ring `S = max(P - N, 0)`, `W = S / (S + N)`; gain `1 + (lift - 1) W` ('lift': never below the
    unrestored inside the band) or `lift x W` ('shrink'); zero past 1.07 x the band end; the image below a
    3 px Gaussian takes today's lift globally (a first version without that split showed error at the window
    scale on the plant). `lift` is today's delivered response on the rich tiles (`qh-compute/results/lift-rich.json`).
  - Plant first (MEASURED, `qh-compute/scripts/plant_local.py`, `qh-compute/results/plant-local.txt`): a
    power-law texture through a diffraction transfer at 0.43, bright and faint halves and a flat strip, two
    independent noise draws. On the faint half the emulated engine gate withholds the whole restoration
    (signal 0.63 of target at 0.15-0.30) while the local design keeps 0.995 there at 0.96 of today's noise and
    0.84 in 0.30-0.40 at 0.52 of today's noise.
  - Real data, half-stacks as truth (MEASURED, `qh-compute/scripts/halves_local.py`, odd and even planes of the
    scarab stack rendered separately, every arm designed once on their mean and applied alike to both; signal
    = their cross-spectrum, noise = their difference; `qh-compute/results/halves-local-cal.txt` and `.json`).
    On 38 rich tiles, against today's response applied as a plain filter (which matches the engine there: the
    gate passes rich tiles):

    | Arm | signal 0.06-0.15 / 0.15-0.30 / 0.30-0.43 | noise power 0.30-0.43 / 0.43-0.50 | noise power 0.30-0.50 vs unrestored |
    | --- | --- | --- | --- |
    | unrestored | 0.82 / 0.66 / 0.47 | 0.17 / 0.20 | 1 |
    | today | 1 / 1 / 1 | 1 / 1 | **5.73** |
    | today + stopband (entry 01) | 1.000 / 1.000 / 1.000 | 1.000 / 0.297 | 5.17 |
    | local, lift | 1.002 / 1.002 / 0.984 | 0.764 / 0.143 | **3.89** |
    | local, shrink | 1.002 / 1.002 / 0.970 | 0.683 / 0.033 | 3.40 |

    The placebo (the frozen gains of six tiles on two independent noise fields) reads S/N between -0.10 and
    +0.11 in every band: the measure does not manufacture signal.
  - Where the gate holds today (ground, smooth defocus) the local design alone does worse: noise power in
    0.15-0.30 x1.57 on the ground and x1.39 on smooth tiles against the unrestored (which is what the engine
    gives there). It must sit inside the engine's gate, not replace it.
  - Pair (`qh-compute/crops/local-today-local-x6550-y1650-384px.png`, scarab head and eye, origin (6550,
    1650), 384 px, fixed transform; and `...-x7350-y2600-384px.png`): today and the local design cannot be
    told apart at native scale. The x8 difference shows entry 02's level shift (the prototype filters linearly)
    and rings round the eye's glints (the prototype has no glint carry), nothing else.
- Cause: MEASURED that today's response lifts noise in windows where the rich tiles' own signal ends earlier
  than the global design assumes; the global design is known ground (restoration.md R3: a global target and
  taper; step 6 proposes tapering where the modelled S/(S + N) falls under one half, globally).
- Proposed fix: none now. If R3 is built, its taper (step 6) could be made per window from the halves' spectra
  the restoration already measures, with the gate kept. Not worth an engine change on tonight's evidence: the
  gain is invisible at native scale and removed by any reduction.
- Expected gain: noise power in 0.30-0.50 on textured areas -32 % (lift) to -41 % (shrink) against today at
  equal signal to 0.30 cycles/px and 97 to 98 % of it to 0.43; nothing visible.
- Cost and risks: a windowed transform on the device (32 px windows, about 1.3 per output pixel); rings at
  glints unless the carry is kept; window-scale artefacts if the base layer is not split off (seen on the
  plant).
- Control: plant, placebo and the gate's own classes were run; the meter's calibration was fitted on the same
  stack (a constant fitted here cannot validate itself; see N4).
- Known ground: "locally adaptive restoration 1-2 %" (4S item 7, a spatial withholding at mid focus, refuted);
  the frontier's free-form response (FR 9.2, global); D9 (learned, 23-35 % of fine noise, invisible). New: per
  frequency and per window at close focus, measured against half-stack truth; it lands where D9 landed.
- Confidence: high that the numbers hold on this stack; high that it is invisible; low that it is worth
  building.

## Negatives (searched and found clean, or not worth it)

### qh-compute-N1: sixteen shots, dither or super-resolution add nothing at f/8 with the converter

- Where: capture.
- What it would give: nothing measurable at the close-up; at mid focus at most an alias-free band whose
  optical contrast is 1 to 7 %.
- Evidence (DERIVED, `qh-compute/scripts/passband_arith.py`, `qh-compute/results/passband-arith.txt`;
  the cutoffs are the records' measured values, red and blue scaled by wavelength as the engine does):
  diffraction x photosite aperture above the four-shot Nyquist (0.5 cycles/px):
  - close-up (green cutoff 0.44 to 0.45, the step 0 tile): green 0.0000 at 0.50; blue (0.52) 0.006 at
    0.50 and nothing above.
  - mid focus (butterfly, green 0.60 to 0.63): green 0.05 to 0.07 at 0.50, 0.02 to 0.03 at 0.55, 0 to
    0.006 at 0.60; blue (0.72) 0.13 / 0.08 / 0.04.
  So at close focus four shots already sample everything the lens passes; at mid focus a sixteen-shot
  group would unfold a band of 1 to 7 % contrast that today aliases into 0.40 to 0.50 at the same few
  per cent (the restoration does not lift past its taper).
- Known ground: S1 N10 and S2 item 13 reach the same conclusion for the converter (the bare lens is the
  open case, not re-argued here); qh-ground lists sixteen-shot as refused on evidence. New here: the
  close-up numbers (green 0.0000 at Nyquist) and the alias band's contrast at mid focus.
- Confidence: high for the direction (the cutoffs are measured twice), medium for the mid-focus alias
  figures (a diffraction-only model; aberrations lower them further).

### qh-compute-N2: processing the close-up at reduced resolution would free little

- What it would free: the green band ends at 0.44 to 0.45 at the close-up, so the luminance could be
  resampled to a photosite 1.11 to 1.14 times larger with no loss: 18 to 23 % fewer pixels. At the lens's
  closest focus (0.38 to 0.40) 36 to 42 %. Blue ends at 0.51 to 0.52 at the close-up: no reduction at all
  for a colour that keeps its own fine detail. Under the colour carry red and blue take their fine detail
  from green, so the luminance figure is the one that would apply. DERIVED, same script.
- Why not worth it: the saving is a fifth of the pixels at the magnification the owner is moving to, it
  would apply after the four-shot assembly (the fold reads the native grid), and the same stopband that
  makes it lossless can instead be cleaned in place (entry 1) at no cost in pixels. Nothing measured.
- Confidence: high on the arithmetic; not worth a build.

### qh-compute-N3: the restoration's noise gate withholds little that holds detail

- Question (lead 4's first half): the gate (`STREHL_RESTORE_NOISE_GATE`, lambda 1) judges each sample against
  ONE frame's modelled variance, several times the merged picture's; it leaves the restoration off on 94 % of
  the scarab picture's samples (green mean weight 0.052). Does it withhold real detail?
- Evidence (MEASURED): today's delivered gain by class (`lead1_masters.py`, prod-def over prod-off) is 1.00 on
  ground, smooth defocus and faint tiles, 1.01 to 1.02 on "middle" tiles and 1.5 / 2.2 at 0.15-0.30 /
  0.30-0.43 on rich tiles; the same on the close-up (middle 1.14 / 1.21 there). The half-stacks give each
  class's own signal-to-noise (power) in 0.06-0.15 / 0.15-0.30 / 0.30-0.43 cycles/px
  (`qh-compute/results/halves-local-cal.txt`): ground 0.09 / 0.12 / 0.11; smooth 0.76 / 0.19 / 0.04; faint
  2.7 / 0.88 / 0.13; middle 14.9 / 2.4 / 0.21; rich 244 / 64 / 21. So the gate holds exactly the classes with
  no signal above 0.15 cycles/px; the only class it withholds that has some (middle, S/N 2.4 at 0.15-0.30) is
  19 of about 800 subject tiles (2 %), at dark rims and silhouettes.
- The arm (MEASURED, prod-gate033, `STREHL_RESTORE_NOISE_GATE=0.33`, `qh-compute/results/lead1-gate033.json`):
  middle tiles get 1.05 / 1.15 / 1.39 by band; faint and smooth stay 1.00; the ground's noise rises to 1.03 /
  1.08 / 1.21 in amplitude (where lambda 1 gives 1.00 / 1.01 / 1.00); green mean weight 0.065, over 0.9 on
  5.0 % of samples against 4.0 %. Not a trade worth making: 2 % of the subject sharpened by 15 % in one band
  against grain on all of the ground (black after the tone key, so cheap, but nothing to buy).
- Known ground: fixes-2026-12-09 edges.md measured the gate by depth stratum (at most 0.5 % of B1/B2 lost);
  this adds the reading by the tile's own signal-to-noise and the lambda 0.33 arm. Confidence: medium (one
  stack's half-stacks; the close-up agrees on the delivered gains).

### qh-compute-N4: the band past the cutoff measures the noise level, but not its scale

- Question (lead 7): the master's band past the optical cutoff holds no signal (entry 01), so its power is a
  model-free local noise reading (the idea of Mandracchia et al. 2020's ACsN for sCMOS microscopy). Could it
  replace the injected model where the restoration's gate or a denoiser needs the merged picture's noise?
- Evidence (MEASURED, `halves_local.py`, 168 tiles of five classes, the past-band level of the halves' mean
  against the noise of that mean in 0.30-0.43 from the halves' difference): log correlation 0.991 over the
  tiles (a thousand-fold range of level), but the ratio is 0.94 on the ground, 0.44 to 0.49 on smooth, faint
  and middle tiles and 0.21 on rich tiles. Part of the rich tiles' low ratio is the truth's own fault: the two
  half-stacks hold different planes, so their difference carries focus differences as well as noise there.
- So a past-band reading tracks the level of noise but not the spectrum's shape, which differs between the
  ensemble-averaged ground and the selected subject by a factor of two. A gate or denoiser driven by it needs a
  shape per class (or the fold's own noise map, D7), and the one-constant calibration used in entry 03 was
  fitted on the same stack. Confidence: medium.

## Leads answered by known ground (not re-run; what would reopen each)

- **Lead 3, focus by colour.** Measured and built already. The colour-focus lane and lane f3-focus
  (`experiments/frontier-impl-2026-12-10/f3-focus.md`, fold.md F3) put red's best focus about 50 lens
  units from green's at closest focus (M1: +3.87 planes, 50.3 units, 3 110 tiles), uniform from the
  centre to the corner (50.0 to 51.6 units), about 0.8 units per 1 000 units of focus up to 56 500; the
  feature `STREHL_COLOUR_FOCUS` gives red +15 % (B1) and +22 % (B2) at the fold and +11 % / +8 % after
  the colour finish on M1, +4.5 % in red B1 on the scarab at 56 500, nothing at 20 000 to 23 000. It was
  parked on 2026-12-13: false colour fell 15 % against a 20 % line, up to 22 % of B1 lost on the scarab's
  rim and setae, and the change is at the edge of visibility. Nothing tonight changes those facts. What
  would reopen it: the close-up (2.85x) stack of night 11 read with the lane's estimator, if red's offset
  there in B2 widths is well above M1's 0.39 to 0.48; and the cause of the rim loss (lane f3-focus's
  open item 1).
- **Lead 2, the glow beside a hair in front of a deeper surface.** The occlusion halo is measured as
  manufactured by the fold (SYNTHESIS facts 1298, 1310), two-layer unmixing works on plants and fails on
  real captures (facts 969, 1277, 1353), the shipped halo correction erases real detail (facts 1300,
  1334, 1352), F4 is closed not built (`f4-proto.md`: not visible at native scale on two subjects; its
  prototype's faults are more visible than the defect) and F5 (the veil behind a defocused foreground)
  is about 6 % of a hair's contrast with half kept by the master. A through-focus point spread from the
  data was measured in the frontier round (Gaussian and symmetric in frame index, facts 1077 to 1084,
  with multi-lobed patches at depth steps). Not re-run. What would reopen it: a visible glow at native
  scale on the night 11 close-up, where the depth steps are 2.85 times larger in pixels.
- **Lead 6, depth as a product.** Every desktop render writes `result.depth.tif` (one peak per 8 px
  cell, no uncertainty); the depth product with a second layer and uncertainty (F1) is stopped "not
  now"; relief (D4) is built as a Develop control without depth; stereo, depth retouch and clips are
  survey ideas (S1 O2, O3; S1 U35) never tested. See "Ideas not tested" for the tests.

## Ideas not tested (each with the test that would settle it)

1. **A depth-matted ground (lead 6).** Every render writes `result.depth.tif` with a contrast page that is 0
   where a cell was filled from neighbours. Cells with no focus evidence and a dark level are ground; the
   matte could take the ground to pure black without a level threshold. Test: on three stacks, the matte
   against the ground key's region (`STREHL_TONE_GROUND=key`, `STREHL_GROUND_REGION=robust`): count hair and
   seta pixels the matte calls ground (the risk) and ground pixels the key leaves above black (the gain).
   Data it needs: 8 px cells are coarse beside setae; a hair 3 px wide vanishes in a cell.
2. **A stereo pair or a wiggle from the depth map (lead 6).** Shift each pixel by a disparity proportional
   to its plane index (depth-image-based rendering), fill the holes from the far side. Test: a pair at the
   Web size viewed by the owner, and the hole area at silhouettes. Data it needs: depth to a fraction of a
   plane at the silhouette (today one peak per 8 px cell, no second layer: F1 is stopped), else hairs
   detach from their sockets in depth.
3. **Relighting from depth normals (lead 6).** Normals from the depth map's gradient. Test: a ball bearing or
   a matte sphere of known radius stacked at the close-up, normals against the sphere's. Data it needs:
   depth noise well under a plane per cell; the frontier's through-focus curves stand 84 to 512 sigma above
   their own curve (SYNTHESIS fact 286), so the precision may be there; multi-lobed cells at depth steps
   (fact 1078) are the risk.
4. **Through-focus restoration of the veil beside hairs (lead 2), at the close-up.** Test: the night 11
   close-up: a hair over a deeper surface, the veil's profile against the through-focus point spread fitted
   from the same stack (Gaussian in frame index, facts 1077 to 1084); only if a veil is visible at native
   scale (F5's reopen line).
5. **Red's own focus at 2.85x (lead 3).** Test: lane f3-focus's estimator on the night 11 close-up; reopen F3
   only if red's offset in B2 widths is well above M1's 0.39 to 0.48.
6. **A denoiser told the variance, in the deep shadows (lead 4, second half).** The stopband meter gives a
   model-free local noise level in the master; a shrinkage filter driven by it would act only where the
   signal is weak. D9 found 23 to 35 % of fine noise power removable and invisible at native scale on the
   frontier's stacks. Test: the night 11 close-up's darkest body tones, half-stacks as truth, at matched
   fine-band signal against a blind denoiser; only worth it if grain in dark body tones is seen at native
   scale first (qh-atlas would show it).
7. **Sixteen shots against moiré on butterfly scales at mid focus (lead 5).** Optical contrast above the
   four-shot Nyquist is 5 to 7 % (green) and 13 % (blue) at mid focus (entry N1); periodic scale ridges at
   that frequency would alias as luminance moiré. Test: look for moiré in the owner's butterfly masters
   first (an atlas question); only then one sixteen-shot group on the same wing.
8. **The restoration in the linear domain with a variance-stabilised gate (entry 02's alternative).** Test:
   an engine arm with the kernel applied linearly and the gate's variance in linear units; compare the
   ring beside glints (R3 reading 2), the level (entry 02) and the noise on texture against today.
9. **The local design near glints.** A window holding a glint reads a high past-band level (the glint's
   harmonics) and so withholds the lift there: it may shrink the ring beside glints that limits R3 (g 0.86
   chosen for the ring). Test: R3 reading 2 on E1 (glints 40 to 50 times the body) with the local design
   against today and g 0.86. Tonight's head region had no glint core at 16 times its local body, so the
   reading had nothing to read there.

## Not done, and why

- **The passband from the RAWs alone** (no engine): a Python four-shot assembly of base and highlight groups at
  one plane, whose cross-spectrum would give each colour's band end. Abandoned: my registration of the members
  read about 0 photosite between them where the engine's own `pixel-shift` report reads about one (m2
  (-0.05, -0.94) on plane 1); the null band past 0.55 cycles/px then carried correlated power. Not
  debugged; the engine's dump gave the band end instead (entry 01). Scratch deleted.
- **Halves of the close-up**, to repeat entry 03 and N3 to N4 there: not rendered (the queue).
- **Lead 6 crops** (a stereo pair, a depth matte): not made; tests listed above.
- **The rig's repeat set** (requested as qh-compute R1, aimed at in-focus texture): scheduled by the rig lane
  for after 04:40; not read by this lane.

## References

- B. Mandracchia, X. Hua, C. Guo, J. Son, T. Urner, S. Jia, "Fast and accurate sCMOS noise correction for
  fluorescence microscopy", Nature Communications 11, 94 (2020), doi:10.1038/s41467-019-13841-8: noise read
  from outside the optical transfer function's support (N4).
- L. Yaroslavsky, "Local adaptive image restoration and enhancement with the use of DFT and DCT in a running
  window", Proc. SPIE 2825 (1996); the empirical Wiener filter in a sliding transform window (entry 03's
  design is of this family, written here from the description, no code consulted).
- The project's own: restoration.md R1 to R5, restore-gear.md round 3, fixes-2026-12-09 edges.md, f3-focus.md,
  f4-proto.md, SYNTHESIS facts cited in place.

## Kept on disk, and the commits

- Kept in `C:\strehl-scratch\impl\qh-compute\` (2.8 GB), for a review of entries 01 and 02: the linear masters,
  logs and restoration dumps of prod-def, prod-off, cu-def and cu-off (`render\<tag>\master.tiff`, `log.txt`;
  `render\prod-def-dump.json`, `render\cu-def-dump.json`) and the driver logs. Deleted after their numbers were
  recorded: the half-stack, gate and sigma renders, every `result.tiff`, the arms (hard links only), the
  stopband, local and level-corrected master copies and the developed TIFF and AVIF files; each is rebuilt by
  the commands above (render hashes in `qh-compute/results/renders.txt`). The capture copies were read only.
- Evidence in git: `qh-compute/scripts/` (every script named above), `qh-compute/results/` (tables and JSON),
  `qh-compute/crops/` (PNG, 384 px, origin and size in each name).
