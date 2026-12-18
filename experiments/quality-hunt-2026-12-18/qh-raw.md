# Lane qh-raw: what the RAWs of existing stacks say about the capture

Quality hunt of 2026-12-18, lane `qh-raw`, branch `impl/qh-raw` from `a9f1e46c7`. Territory: the captured
data, plane by plane and frame by frame, before any fusion. Brief: [README.md](README.md). Scripts and small
tables are in [qh-raw/](qh-raw/). Nothing in the product was changed, rendered or installed.

## In one paragraph

The capture is sound where earlier rounds looked, and this lane confirms it on new ground: the frames are
true 14-bit at every exposure, linear to the container maximum, and the injected noise model matches the
temporal noise of repeated frames in like quantities wherever the subject sits. Three things in the RAWs
are worth an implementer's time, none of them large: (1) one of the owner's stacks was shot through an
unsettled lamp, single planes up to 7 % darker than their neighbours, with the plane-level correction (P1)
stopped and the lamp check before a stack off by default; (2) axial colour is a close-focus effect, red
sharpest 1.8 to 2 planes behind green at the close-up focus and step, in the four-shot path that cannot
correct it, with a measured ceiling of 3 to 7 % of red's mid-band amplitude; (3) TBD. The blue channel sits
2 stops under green under the halogen, but a bluer light would change luminance noise by 2 % (DERIVED), so
that is recorded as a negative.

## Inputs, reader and method

- **Captures** (read-only, `D:\StrehlCaptures` and `C:\strehl-scratch\frontier\caps`): the inventory of all
  157 runs is [qh-raw/inventory.tsv](qh-raw/inventory.tsv) (`inventory.py`, from each run's manifest,
  journal and `result.json`). The scanned stacks are in the table below. The owner's runs after 2026-12-10
  are no longer on disk; rig day 10's records (`C:\strehl-scratch\impl\rig\caps\day10`) carry journals only.
- **Reader, VERIFIED.** `strehl-raw-archive restore` (the codec crate's own tool, built in scratch at
  `a9f1e46c7`, `cargo build --locked --release -p strehl-raw-codec --bin strehl-raw-archive`, exit 0)
  writes the exact original ARW, checked against the archive's SHA-256 on every restore. `qh-raw/rawio.py`
  reads the CFA strip by a direct TIFF walk (IFD0, SubIFD with photometric 32803, compression 1, 14 bits,
  9600 x 6376, black 512 per channel from tag 0x7310, crop 9504 x 6336 at (32, 20)). Against LibRaw
  (rawpy 0.27, `raw_image` and `raw_image_visible` copied inside the context) on `frame-000001` of
  `stack-1796648455445-2293`: the full strip and the visible area are bit-identical. Every restored file is
  deleted once its numbers are taken.
- **Statistics** are over the active area only, per colour lattice (R, G1, G2, B, each 4752 x 3168),
  black subtracted. Subject and ground masks come from the brightest of three base frames (first, middle,
  last plane), binned 16 x 16 lattice px: subject over 5 % of the frame's 99.5th percentile, ground under
  1 %. Focus measures are per 64 x 64 lattice tile (128 sensor px), on each colour's own lattice, with the
  noise bias of the measure removed under the profile's model (g = 0.404 DN/e-, RN = 1.334 DN at ISO 100).
- **Scanner** `qh-raw/stackscan.py` (one Python process, under 2 GB), analysis `qh-raw/analyze.py`, table
  `qh-raw/table.py`; per-band colour focus `qh-raw/axialband.py`. Environment: Windows 11, Python 3.12.10,
  numpy 2.4.4, scipy 1.17.1, rawpy 0.27.0.

## Per-stack numbers

TABLE

Columns. Base member 1 of every plane unless said. *G p50 / p99 max*: the subject's median green and the
largest per-plane 99th percentile, DN above black (usable range 14848, container 15871). *Stops free*:
log2(14848 / p99 max). *R/G, B/G*: the subject medians' ratio in stops. *e- at tile p10*: the 10th
percentile over subject tiles of each tile's brightest level, in electrons, green and blue. *G clip %*: share
of subject samples at or over 15360 raw on the worst plane. *Plane level rms*: the whole-frame green mean
over its 9-plane running median (flux is conserved by defocus), in %. *G FWHM*: through-focus width at half
height of the fine-band energy, in planes. *Peak at ends*: share of subject tiles whose green peak lies in
the first or last two planes. *R/B peak - G*: median offset of the colour's fine-band peak from green's, in
planes and focus units; *null*: G1 against G2. *Amp kept*: the colour's fine-band amplitude at green's peak
plane over its own peak, median and 10th percentile.

## Entries

### qh-raw-01: an owner stack shot through an unsettled lamp, planes up to 7 % dark, nothing corrects it

- Where: capture (lamp check) and engine (plane level)
- What is lost today: in the green scarab's highlight-ladder stack of 2026-12-06 03:16
  (`stack-1796555766941-2293`, 135 planes, 0.4 s, 1/15 and 1/125 s rungs), single planes are 4 to 7 %
  darker than their neighbours and the members of one group differ by up to 8 %. The merge applies no
  per-plane gain, so where such a plane wins the election the master carries a tone step at the election's
  boundary. The photometric lane measured that a plane's level reaches the master at a third to a
  thirtieth of its size, so these planes would leave steps of about 0.2 to 2.4 % of local tone.
- Evidence: MEASURED. `python stackscan.py D:/StrehlCaptures/stack-1796555766941-2293 --hl
  --members-every 10 OUT; python analyze.py OUT`; series in
  [qh-raw/plane-level-s2555.tsv](qh-raw/plane-level-s2555.tsv). Whole-frame green mean of member 1 over its
  9-plane running median: 1.50 % rms, 16 of 135 planes more than 2 % off, 37 more than 1 %, the largest
  -7.1 % (plane 19), -5.8 % (95), -5.0 % (21), -4.9 % (121, 6). The same statistic reads 0.12 to 0.25 % on
  the five other stacks scanned (table). The dips are the light, not the scene: the left and right halves
  of the frame move together (correlation 0.99 over planes, 0.76 to 0.79 on calm stacks), and inside one
  group at one focus the four members move as much (members 2 to 4 against member 1: 1.9 / 2.4 / 3.1 %
  rms over 14 groups, largest 8.1 %; 0.09 to 0.34 % on the calm stacks). Around plane 19
  (`python dipcheck.py ... 18 19 20`, [qh-raw/dipcheck-s2555-p18-20.txt](qh-raw/dipcheck-s2555-p18-20.txt)):
  member 1 of planes 18, 19, 20 reads 174.7, 167.0, 179.8 DN, and plane 18's own members 174.7, 169.4,
  167.4, 167.8; the 1/15 s rung of plane 19 spreads 36.1 to 37.8 DN over its members (4.6 %).
- Cause: the light varied by several percent over seconds during this stack (MEASURED). Lamp or supply is
  not separated (UNVERIFIED); the frontier round saw the same kind of episode on 2026-12-10 (1 to 2.6 % rms
  for 90 minutes, cause open; 1.7 % after a re-light).
- Proposed fix: two parts, both built and off. (a) Capture: turn on the lamp check in the calibration
  (`capture-lamp.json` `check_in_calibration`, false today; about twenty frames, 40 s) and, new, repeat it
  as a cheap reading from the stack itself: the follower already decodes member 1 of every plane, so its
  whole-frame level against the last few planes is free; when the neighbour step passes 1 % on three planes
  of ten, say so in the capture's line ("the light is unsteady: planes N..M vary by X %") so the owner can
  pause. (b) Engine: P1 (`STREHL_PLANE_LEVEL=wander`, on branch `impl/matched-fusion` 3dc8bcaa9, not merged)
  divides out each plane's level; the four-shot assembly already divides member flux within a group.
- Expected gain: tone steps of up to about 2 % removed in stacks shot in such an episode (DERIVED from the
  photometric lane's transfer, not shown in a render). On calm stacks nothing (P1 moved the product
  stack's master by 0.018 % rms).
- Cost and risks: (a) 40 s a calibration, and nothing during the stack (the follower's decode is already
  paid). (b) P1's measured cost and its review are in `experiments/frontier-impl-2026-12-10/matched-fusion.md`;
  it decodes member 1 of every plane once before the fold, which rule 51 must price.
- Control: the members of one group (same focus, seconds apart) carry the same variation as the planes, so
  the dips are not focus breathing or glints changing with focus; the calm stacks, scanned by the same
  code, read a tenth of it.
- Known ground: P1 was stopped ("a plane's level reaches the master at 1/3 to 1/30"; qh-ground row 167)
  after the product stack measured 0.144 % rms; C5's check was built off. Photometric.md section 2 listed
  the December stacks at 0.26 to 0.74 % rms and did not include this one. New: an owner stack at 1.5 % rms
  with 7 % planes, one of the six owner stacks scanned here (a rate of about one in six, from six).
- Confidence: medium. The level variation is certain (MEASURED two ways); its size in the finished picture
  is DERIVED. Raise it by rendering `stack-1796555766941-2293` with P1 off and `wander` (same build, GPU
  fold) and differencing the masters at planes 19 and 95's in-focus tiles; and by checking the owner's
  render of this stack for a step at those tiles (lane qh-atlas).

### qh-raw-02: axial colour is a close-focus effect, and the four-shot path cannot correct it

- Where: engine (four-shot colour carry)
- What is lost today: at the close-up focus range the lens brings red to focus 37 to 42 focus units
  behind green, two to three planes at today's steps. The four-shot default takes red and blue as green
  plus their difference from green smoothed at 1 px (`STREHL_CARRY_RGB`), elected on green, so the colour
  difference comes from a plane where red is out of focus: a red-cyan fringe on edges and slightly washed
  red detail. Axial-colour correction (`STREHL_AXIAL_CA`) is refused with colour carry and pixel-shift
  assembly, which is the owner's path.
- Evidence: MEASURED. `python axialband.py RUN OUT.npz` (base member 1 of every plane; band energies per
  64 x 64 lattice tile with the noise bias removed; offsets and amplitude kept at green's peak plane, median
  and 10th percentile; G2 against the green mean as a partial null), and the fine band from `analyze.py`
  with G1 against G2 as the null:

  | Stack | Focus units, f | Step | Red offset, planes (units) | Red kept fine / mid / coarse (p10 of mid) | Blue offset (units) | Null (planes) |
  | --- | --- | --- | --- | --- | --- | --- |
  | s23060 scarab close-up | 56870-59880, f/5.6 | 14 | +2.78 to +2.96 (+39 to +41) | 0.850 / 0.894 / 0.942 (0.796) | +14 to +18 | -0.01 |
  | product head | 55760-56780, f/8 | 20 | +1.78 to +1.96 (+36 to +39) | 0.907 / 0.931 / 0.970 (0.808) | +4 to +8 | +0.04 |
  | capture 3 (a7cr-full-potential, earlier instrument) | 50300-51860, f/5.6 | 8 | +5.3 to +5.5 (+42) | 0.897 (one band) | +12 | - |
  | butterfly f/8 | 22265-23045, f/8 | 8 | +0.75 (+6) | 0.988 (fine) | +6 | -0.00 |
  | green scarab | 22621-23422, f/5.6 | 6 | +1.0 (+6) | 0.976 (fine) | +6 | +0.00 |
  | granulate scarab | 19475-20742, f/5.6 | 7 | +0.63 (+4) | 0.993 (fine) | +1 | +0.01 |

  CLOSEUP_EXTRA
- Cause: longitudinal chromatic aberration of the lens with the converter, growing toward close focus
  (MEASURED as a function of focus position on six stacks; the optical cause is ARGUED). In the default
  four-shot fold red and blue are elected on green (VERIFIED by reading `merge_cmd/colour-carry.rs`: "The
  election still runs on the same green luma").
- Proposed fix: let the colour-carry fold take the carried red and blue difference planes from the plane
  `k + d_c(x)`, with `d_c(x)` the offset field `merge_cmd/axial-colour.rs` already measures from every
  frame (red only where its kept amplitude is under 0.97, as that module's 1.03 rule does). Behind
  `STREHL_AXIAL_CA=on` with carry, default off until a rendered pair shows less fringe. Cheaper first
  step: measure the red offset field once per lens set-up and focus range, as the stored restoration fits
  are, and report it in the Checks row.
- Expected gain: red's mid band from 0.89 / 0.93 to about 1.0 of its own focus (f/5.6 / f/8 close-up),
  and a smaller coherent R-G fringe. On capture 3, a larger offset in planes, the single-shot correction
  cut that fringe by a further 7 points (33 % against 26 % for lateral alone). Here it is UNVERIFIED and
  expected smaller at f/8.
- Cost and risks: a second weight lookup per carried plane in the fold (rule 51: GPU and CPU fold timed);
  the earlier version that borrowed all of red lost 5 to 7 % of fine detail, which is why only the smoothed
  difference should move; misregistration between plane `k` and `k + d` (0.18 px between neighbours) adds
  fringe of its own.
- Control: G1 against G2 (and G2 against the green mean) read 0.00 to 0.04 planes on every stack, against
  0.6 to 3 for red. The red offset in focus units is the same at f/5.6 and f/8 and on three different
  subjects at close focus, as an optical cause predicts, and small at far focus on three others.
- Known ground: `STREHL_AXIAL_CA` built off, "opt-in until measured on more than one subject" (qh-ground
  row 145); axial colour v1 refuted for borrowing all of red; "a stack shot with a coarser focus step, or a
  lens with more axial colour, has more to gain; neither has been measured" (a7cr-full-potential). New:
  the second, third and fourth subjects; the dependence on focus position (6 units at 19 000 to 23 000,
  37 to 42 at 50 000 to 60 000); and that the owner's four-shot path is the one that cannot use the fix.
- Confidence: medium for the offset and the amplitude (MEASURED, null run, four close and three far
  stacks); low for the gain in the picture (not rendered). Raise it with a rendered pair on the close-up
  (today's default against the prototype), the R-G fringe measure of a7cr-full-potential on edges.

### qh-raw-03: TBD

## Negatives (looked at, found clean)

- **Bit depth: true 14 bits at every exposure the owner uses (lead 1). MEASURED.** `python bitdepth-all.py`
  over eight runs from 2026-11-15 to 2026-12-10, the first member-1 frame of every tier (base 0.4 to 3.2 s,
  rungs 1/200 to 0.4 s, ISO 100, 800, 3200): SubIFD 14 bits, compression 1 (uncompressed) in every file;
  odd codes 0.495 to 0.521 of green samples, codes divisible by four 0.240 to 0.295; every code between the
  green 1st and 99th percentiles is used (for example 15843 of 15843, 38 of 38 at 1/125 s). A 12-bit
  readout would read 0 odd codes, a lossy curve would leave gaps; neither occurs, including in the
  electronic shutter's short rungs. The mod-4 excess at the shortest rungs is the histogram's slope next to
  black (512 is divisible by four), not a missing bit. Table: [qh-raw/bitdepth-all.tsv](qh-raw/bitdepth-all.tsv).
- **Linear to the container maximum (lead 1). MEASURED.** `python linearity.py
  D:/StrehlCaptures/stack-1796648455445-2293 1` ([qh-raw/linearity-s2293-p1.txt](qh-raw/linearity-s2293-p1.txt)):
  rung over base in 8 x 8 blocks, binned by the base block's maximum, normalised to the 2000 to 8000 DN
  bins. 0.1 s against 1 s: 0.996 to 1.000 from 500 DN to 15871 DN in every colour, including blocks whose
  maximum lies between the usable white (14848 above black) and the container's (15871); 12 127 base
  samples sit in 15360 to 16382 raw, so the sensor does reach past 15360. The highlight fusion already pins
  at the container maximum (`CONTAINER_MAX_DN`), so there is no headroom to recover. Commanded against
  measured ratio: 0.993 (0.1 s) and 0.988 to 0.990 (0.01 s), which the engine measures and does not assume
  (`exposure-ratio.rs`).
- **The injected noise model in like quantities (lead 8). MEASURED.** `python noisemodel.py
  C:/strehl-scratch/frontier/caps/stack-1796895967525-8919` (six single shots each at 3.2 s and 0.8 s, one
  position, defocused subject; disjoint consecutive pairs, the second frame scaled to the first per 64 x 64
  block, block variance of the difference over (1 + k^2), median over blocks against g S + RN^2 with the
  profile's 0.404 DN/e- and 1.334 DN; [qh-raw/noisemodel-flat-iso100.txt](qh-raw/noisemodel-flat-iso100.txt)).
  Planted Poisson plus Gaussian pairs on the same means read 0.994 to 1.003 in every bin (the control).
  Green: 0.995 to 1.003 from 1000 DN up, 0.975 to 0.987 from 200 to 1000, 0.92 to 0.96 from 50 to 200,
  0.87 to 0.91 below 50, the same at 0.8 s and 3.2 s. Red 0.97 to 0.99 above 500 DN. Blue 0.81 to 0.91
  (the filled rows and the camera's blue processing, known). So no exposure-time term is needed at 3.2 s,
  the model is right within 1.5 % in sigma where the subject sits (the subject tiles' 10th percentile is
  600 to 3000 DN on the stacks below), and 4 to 7 % high in sigma under 50 DN, which is the ground and the
  sites the rms read noise includes (the bulk of sites is 15 % quieter, veil.md 2.4). The frontier's "long
  planes 6 to 12 % noisier than photon statistics" is therefore not the sensor at one position.
- **Blue two stops under green: changing the light would not help (lead 2). DERIVED.** Under the halogen the
  subject's blue median is 1.9 to 2.8 stops under green on every stack (table). `python colournoise.py`
  ([qh-raw/colournoise.txt](qh-raw/colournoise.txt)): through the A7CR's colour matrix (LibRaw's
  `rgb_xyz_matrix`, rows normalised, dcraw convention), photon noise of one four-shot pixel (one R, two G,
  one B) at equal green level. Camera blue carries 22 to 30 % of the developed luminance variance. A
  daylight source (the camera's daylight multipliers) changes luminance sd by -2 % and moves the chroma
  noise from blue to red (blue sd -23 %, red +21 %). A cooling filter costs light in green, so at equal
  capture time it loses. Not worth a rig session for noise. (A colour target under the lamp is a separate,
  known item, qh-ground row 138.)
- **Black level and its drift (lead 7). MEASURED.** The ground at the shortest rung of each ladder (where
  the lamp adds under 0.15 DN) reads the black offset: +0.25 to +0.34 DN on the butterfly, rising 0.01 to
  0.03 DN over 19 minutes (table, last column; the darks of 2026-12-10 read +0.15 to +0.45). No offset to
  correct and no drift with warming that matters.
- **Lamp ripple in short rungs, plane wander on calm stacks, member gains, dark pattern, hot sites, the
  sensor-halves step, row noise:** measured in depth by the frontier round (photometric.md sections 2 to 4,
  exposure.md section 1, veil.md) on stacks that include three of mine; this lane's own row statistic was
  scene-dominated (rung against base 1.4 to 1.7 % rms with period 110 to 140 rows, but base against base of
  the next plane 0.47 %, member 3 against member 1 0.93 %; `bandctl.py`), so it is not reported and the
  photometric lane's spectral line stands (0.34 % at 1/100 s, none at whole ripple periods).
- **The ends of the stack (lead 5).** No subject tile has its green peak in the first or last two planes of
  any of the owner's stacks scanned (table). The product test stack's 11.5 / 25.1 % are by design (a slab of
  the head, frontier rig.md). Through-focus width of the finest band: 8 to 11 planes at half height, so every
  stack samples each depth 8 to 11 times; no under-sampled depth (peak histograms in each `summary.json`).
  The calibration since 2026-11-27 reports running past an end (`reaches_first`/`reaches_last`).
- **Exposure use (lead 2).** On every owner stack green reaches the clip on some plane (p99 within 0.1
  stop of full scale) and 1.1 to 1.6 % of subject samples clip at the worst plane; the ladders catch them.
  The body's median sits 3.3 to 4.3 stops under the clip. This is the audit's finding (2026-12-08: glints set
  the exposure) and C1's question; nothing new to add from the RAWs. Read noise binds on under 0.003 % of
  subject samples at ISO 100 (fact 241 stands).
- **Rungs that caught nothing.** The 1/30 s rung of the granulate scarab was taken on 30 of 91 planes whose
  base had fewer than 64 pinned samples (97 s of a 49-minute stack); on the other owner stacks every rung
  plane's base was pinned. Skipping unneeded rungs would save 0 to 3 % of capture time. Not worth a rule
  (the GRND round refused "highlight groups only where the glints are" on similar grounds).

## Ideas not tested

- **The strip outside the camera's crop.** The CFA strip is 9600 x 6376; the engine uses the camera's crop,
  9504 x 6336 at (32, 20). The 32 columns on the left, the 64 on the right and the 20 and 20 rows above and
  below hold image (green up to the container maximum on the butterfly, `bitdepth.py`); LibRaw calls 9564 of
  the 9600 columns visible. About 1 % more width and 0.6 % more height. Test: a flat and a stack decoded
  with the margin kept; check the CFA phase, vignetting and the response pattern in the margin against
  the crop's edge, and whether the margin's last columns are real or the camera's padding.
- **Dark signal and filtering at the close-up's 8 s.** Dark level, hot sites and the dark pattern are
  measured to 3.2 s (exposure.md); the close-up is planned at 8 s. Requested of tonight's rig as qh-raw R2
  (with qh-capture R3, which adds 2.5 to 5 s and asks whether the body filters long exposures). Decides
  whether 8 s frames need a stored dark map (P5) or a cap on the shutter.
- **The noise model at 8 s, at one position.** The 3.2 s repeats match the model; 8 s is not measured.
  Requested as qh-raw R1 (8 groups at the close-up's base and 8 at 1 s, one plane).
- **A stored axial-colour table per lens set-up.** The red offset depends on focus position (entry 02), so a
  table of offset against focus, measured once per lens and converter, would let the planner say how many
  planes red trails and let a carry-path correction work on short stacks. Test: the offset field on the
  night-11 close-up stack against the 2026-11-29 and 2026-12-10 close-up stacks at the same focus.
- **A light-steadiness line from the follower** (entry 01 part a): costs nothing at capture. Test: replay
  `strehl follow` on `stack-1796555766941-2293` with the level series printed; the dips at planes 6, 19,
  21, 95, 104 and 121 must be named and the calm stacks must raise no line.

## What was not looked at

- Settle after a focus move, the first member's sharpness, the residual shift between members and between
  planes and its trend: measured in depth by the frontier round (C3, P4, frame-blur, the stillness probe)
  and requested again tonight by qh-capture (R1, R2). Not repeated.
- Hot sites against exposure time and the four-shot move's effect on them: no darks longer than 3.2 s are
  on disk (P2 and veil.md cover what is); requested as R2.
- Vignetting and the gain pattern from a flat: the frontier's flats were deleted except one defocused
  repeat set (`stack-1796895967525-8919`, used here for the noise model); the self-built flat
  (`STREHL_SELF_FLAT`) and its records are known ground.
- The owner's captures after 2026-12-10 (deleted) and rig night 11's (not yet captured at the time of this
  scan); rig day 10 has journals only.
- Plane-to-plane alignment, sharpness outliers by plane (frame-blur's detector covers smear), and the
  focus creep (survey 2).

## Files

FILES
