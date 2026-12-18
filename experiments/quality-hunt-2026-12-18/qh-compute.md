# qh-compute: frontier computation (quality hunt, 2026-12-18)

Lane `qh-compute`, worktree `C:\strehl-scratch\impl\wt\qh-compute`, branch `impl/qh-compute` from main
a9f1e46c7. Scratch `C:\strehl-scratch\impl\qh-compute\`. Evidence and scripts under
[qh-compute/](qh-compute/). Labels: MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED. Author-run, not
reviewed. DRAFT: being filled in.

## Leads and where they stand against known ground

| Lead | Known ground first | What this lane did |
| --- | --- | --- |
| 1 Noise past the optical cutoff | restoration.md R3 step 7 (the leak, `STOPBAND` proposed), R5 (coherent power past the cutoff); restore-gear round 3 (the gate holds the ground at x1.007 / x1.002) | measured on masters; prototype |
| 2 Through-focus restoration, the glow beside hairs | SYNTHESIS facts 1275-1353 (halo, two-layer unmixing dead on real captures), F4 closed not built, F5 (6 % veil, half kept) | not re-run: known ground |
| 3 Focus by colour | F3 built, parked 2026-12-13 (f3-focus.md: +11 % / +8 % red at closest focus, three lines fail) | not re-run: known ground |
| 4 Variance through the fusion, a denoiser told the variance | D7 proposed, D9 tried (invisible), F2 closed "not now" | prototype on half-stacks |
| 5 What the oversampling is worth | N10 (S1 5.3), S2 item 13 | DERIVED numbers |
| 6 Depth as a product | F1 stopped, D4 relief built as a control | TBD |
| 7 Other | | the stopband noise meter |

## Negatives (DERIVED, numbers kept)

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
    colour. The engine used 0.460 for green, 7 % past where the data say the band ends.
  - What today's restoration delivers, by tile class (MEASURED, `qh-compute/scripts/lead1_masters.py`,
    prod-def over prod-off, 256 px tiles, median; `qh-compute/results/lead1-prod.json`): ground and smooth
    defocus 1.00 at every ring (the gate holds them); on the 87 richest tiles (detail S/N 20 or more times
    the ground's) green amplitude gain 1.53 at 0.21, 2.15 at 0.33, 3.32 at 0.39, **3.91 at 0.41**, then
    **2.58 / 2.10 / 2.02 / 1.87 at 0.43 / 0.45 / 0.47 / 0.49**: its largest gain sits where the reference
    S/N is 0.3 to 2, and it doubles the noise amplitude in a band with no signal.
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

### qh-compute-02: the restoration's square-root domain brightens and greens textured areas

- Where: engine (restoration, write).
- What is lost today: flux. Where the restoration acts (textured, in-focus areas) it raises green's level by
  about 2 % (up to 4.5 %) and lowers red's by up to 2.5 %, so restored texture is a little brighter and
  greener than the light the stack recorded, and than the gated areas beside it. Small on screen: 0.5 of an
  8-bit code on average at the Web size, up to 3 codes.
- Evidence:
  - MEASURED (`qh-compute/scripts/level_bias.py`, prod-def over prod-off, 256 px tiles of lead1's classes;
    `qh-compute/results/level-bias.json`): tile mean restored over unrestored, R / G / B. Smooth (400),
    faint (64): 1.000 / 1.000 / 1.000. Middle (19): 1.000 / 1.000 / 1.000. **Rich (87): median 0.996 /
    1.022 / 0.999; 10th to 90th percentile R 0.975 to 1.000, G 1.003 to 1.045.** The colour ratio G/R moves
    +2.6 % at the median.
  - Cause, green (DERIVED from the code, MEASURED by emulation): the filter runs on `sqrt(x + o)` and squares
    back (`merge_cmd/optical-restore.rs` `channel`, `(y.max(0.0) + s).powi(2) - off`). A kernel with unit
    gain at zero frequency keeps the mean of the square root, not of the square: what it adds to the local
    variance of the root comes back as level. Today's delivered green response applied that way to the
    unrestored tiles reads 1.0225 (engine 1.0218), tracking the engine tile by tile (correlation 0.956 over
    87 tiles); applied linearly (the placebo) it reads 1.0001 (correlation -0.20). Red and blue do not follow
    the emulation (it predicts +5 % and +3 %; the engine gives -0.4 % and -0.1 %): something after or around
    their filter (the carry's rebuild of red and blue from green, or the gate) differs, NOT SHOWN.
  - The prototype (same script): `out' = out - G_4 * (out - L)`, `L` the unrestored master under the same
    delivered response applied linearly, `G_4` a Gaussian of 4 px, per channel. On the rich tiles the level
    returns to 1.000 / 1.0001 / 1.000, and green's amplitude against today's is 1.0001 / 0.9995 / 0.99994 /
    1.0000 / 1.0000 in 0.02-0.06 / 0.06-0.10 / 0.10-0.15 / 0.15-0.30 / 0.30-0.43 cycles/px: no detail is given
    up.
  - Pairs, one fixed display transform (the render's own tone points, sRGB; `qh-compute/scripts/lin_crops.py`):
    `qh-compute/crops/level-off-today-fixed-x7350-y2600-384px.png` (origin (7350, 2600), 384 px; panels
    unrestored | today | corrected | (corrected - today) x16): today and corrected are equally sharp; the
    difference is a smooth loss of green over the textured head, strongest on bright cell clusters, nothing
    on the defocused pronotum. Second place: `...-x6600-y1700-384px.png`. Web size (box reduction by 3.733 in
    linear light, the same transform), over the head region of the master (5600, 1000), 3900 x 3400:
    corrected minus today -0.54 codes in green on average, 5th percentile -2.9 codes; red +0.10, blue +0.01.
    Crop at that scale: `qh-compute/crops/level-web2546-today-fixed-x6700-y1300-1433master-384px.png` (master
    region (6700, 1300), 1433 px, shown at 384 px; today | corrected | difference x16; green -1.03 codes on
    average there). The step in the difference panel's background (top right) is the prototype's own seam
    between its 1024 px blocks, visible only at x16; an engine version filters whole channels.
- Proposed fix: in the restoration's write (`channel`, `crates/strehl-cli/src/merge_cmd/optical-restore.rs`),
  after the square-root filter and the gate, subtract the Gaussian-smoothed (4 px) difference between the
  restored channel and the same kernel applied to the linear channel (on the device: one more convolution
  with the kernel already uploaded, and two separable blurs). Switch `STREHL_RESTORE_LEVEL=as-is|keep`,
  default `as-is` (today's bytes); `keep` is the fix. The gate's weight should multiply the correction too, so
  that gated samples keep their unrestored value exactly (the prototype applied the correction everywhere; on
  smooth and faint tiles the level moved by less than 0.01 %).
- Expected gain: level and colour of textured areas as recorded (green -2.2 % median, up to -4.5 %, back to
  the stack's); on screen 0.5 code mean, up to 3 codes, at the Web size and at native scale alike (it is a
  low-frequency change, so it survives reduction, unlike noise).
- Cost and risks: one convolution and two blurs per channel at the write (a few per cent of the
  restoration's 4 to 6 s, UNVERIFIED); the owner may prefer the brighter texture (it reads as glitter), so it
  is a choice to show, not a bug fix to ship silently. Rule 51 timings owed.
- Control: the linear placebo (no shift) and the emulation's tile-by-tile agreement (0.956) were run; the
  correction's detail cost was measured (none). What would falsify the cause: a build with the square root
  removed (linear filter, same kernel) still shifting green's level.
- Known ground: none found. The square-root domain is described in fixes-2026-12-09 (the gate's variance in
  it), the specular plan (GR1, the glint split in it) and the frontier restoration item (a white-noise test of
  the leak in it); none reads the level. qh-ground lists no row for it.
- Confidence: medium. MEASURED on one stack (87 tiles) with its cause shown for green; red and blue's
  behaviour unexplained; the on-screen size is small. Raised by: the same reading on a second stack (the
  night 11 close-up) and an engine arm with the square root replaced by a linear filter.
