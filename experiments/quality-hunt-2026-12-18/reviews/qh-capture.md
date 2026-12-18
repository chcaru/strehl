# Review of lane qh-capture (quality hunt, 2026-12-18)

Reviewer: independent review lane `qh-review-capture`, branch `impl/qh-review-capture` from the lane's
head 0b7f8084d, from 05:45. Inputs read-only: `C:\strehl-scratch\impl\rig\caps\night11\` (no file in it
written or deleted; the product folder still holds 516 files, none newer than 03:50), the lane's renders
under `C:\strehl-scratch\impl\qh-capture\r\` and its per-group tile powers (`...\n11\powers\`, written with
the reference build), qh-atlas's master `n11-decode8` (equal to the lane's full render, master
`9c4616c7...`), `D:\StrehlCaptures` (journals and manifests only). RAWs were restored one at a time by
`strehl-raw-archive restore` into this lane's scratch and deleted after reading. No render was run, no
build, nothing under `%LOCALAPPDATA%` opened. Scripts and tables under [qh-capture/](qh-capture/); the
code reading for entries 08 and 09 was done by a sub-agent of this review and spot-checked (below).

## Verdicts

| Entry | Lane's claim | This review | Verdict |
| --- | --- | --- | --- |
| 06 | A whole close-up does not fit one night; step 34 keeps 0.91 of the finest band, step 51 0.87 | Time arithmetic confirmed (41.92 s a plane from the journal). The 0.91 and 0.87 are not the step's optical loss: they do not depend on where a surface's sharpest position falls between the arm's planes. Measured through-focus width 133 units (fine band) predicts 0.985 and 0.967 | **lowered** (arithmetic confirmed; step cost not measured by these renders) |
| 07 | Lamp unsteady through hold 2; light follows the lamp's plug power (r 0.92), not the mains (r 0.10); planes 7 and 8 may render coloured | Light movement confirmed with a different estimator; plug r 0.92 (0.95 against the reading nearest in time), mains 0.10; colour slope is a filament's; planes 7 and 8 do not show in the picture | **confirmed** (light), **lowered** (picture reach: not seen) |
| 08 | Survey planned at the 45-unit default: 300 frames, 817 s; at 126 units 129 frames, 320 s | Grid reproduced exactly (300); 129 at w0 = 126 holds. The limit is 720 s plus warm-up, not 360 s; the survey's cluster is never recognised, so at w0 = 126 the width would be measured from about one frame a width | **confirmed** (cause), **lowered** (fix as proposed would cost the step its width) |
| 09 | Reactive rung never fired in the owner's stacks because the PC was not checking; fired 32 of 32 on night 11 | Night 11's 1/8 s groups are the plan's fixed second rung (`shorter`), not reactions: 0 `highlight_reaction` events. The four "PC is not checking" stacks are agents' scripted runs; the owner's one react stack was checked and simply never reached 64 pinned quads | **refuted** as stated; the iterated rung is an untested idea |
| 02 | SNR 21.0 at 8 s against 10.8 / 10.7 at 2 s; ISO 400 gains 0.5 % | Arms within 4 % in light (8 s 0.963, 2 s ISO 100 0.925 in 8 s units); the ratio stands within about 2 % | **confirmed** (noise); picture reach not checked |
| 01 | The furnace keeps 0.85 of B2; the hold is worth x1.18 on unheld planes | Per group: one furnace-start group at 0.55, five running groups at 0.87 to 0.91; held detail itself fell 0.18 % a minute. Against the held trend: 0.91 running, 0.55 at a start. The furnace runs about 7 minutes in 24 | **lowered** (steady loss x1.10 B2, plus rare bad planes at starts) |
| 03 | The case for an LED source is light quantity and steadiness, not blue | Steadiness case strengthened (the wander is the lamp unit's own); quantity rests on maker figures | **confirmed** as an argued case |
| 05 | Only 1/8 s and longer are flat; 1/125 s 0.63 %, 1/250 s 3.3 % | Reproduced within 10 % at every time but 1/125 s, where the 120 Hz line reads 0.37 % (the 0.63 % is other structure); 1/125 s carries a ninth of 1/250 s's band, like 1/30 and 1/60 s | **lowered** (1/125 s is no worse than 1/30 to 1/60 s; visibility not shown) |
| 04 | Withdrawn | Not re-measured | not checked |

## The confounds

1. **Held detail drifts.** At one lens position under the hold, the groups' B2 (green cross power, contrast
   units, the `stillness compare` measure) falls steadily: C 1.063 to 1.032 over 9 minutes, C2 about
   1.01, E-R4's 8 s groups 0.99 to 1.01, 35 minutes later. A line through all 26 held groups:
   -0.181 % a minute (MEASURED, [furnace.py](qh-capture/furnace.py), [out/furnace.txt](qh-capture/out/furnace.txt)).
   B1 does not move, so it reads like a slow focus change, not motion. Any held-against-unheld figure from
   sets an hour apart carries it; the lane's placebo (2 %) was inside C only.
2. **The lamp is not a confound for B2.** The measure divides out each tile's level. Within C, B2 against the
   group's member spread: r -0.06; adding the spread to the held trend explains nothing (coefficient 0.0000).
   This also contradicts the lane's idea-1 line ("per-group detail varies 5 % rms and follows the lamp,
   r 0.76"): C's groups vary 1.4 % (coefficient of variation) and follow time, not the lamp.
3. **The furnace's own start.** The release came at 04:57:10, the furnace started at once (thermostat log
   state 1 at 04:57:25), and G's first group (04:57:38) reads 0.546 of E-R4's held mean; the next five read
   0.914, 0.882, 0.882, 0.869, 0.887. A start is a different disturbance from a running furnace.
4. **Hold 1 against hold 2.** Every comparison set but the product stack sits in hold 2 or after it, with
   the lamp re-lit at 03:48. Hold 1 was steadier (median member spread 0.98 % against 2.15 to 7.0 % in
   hold 2), but its light differs (+20 % in hold 2 at the same plane per the lane), so no level is
   comparable across the holds.
5. **The step renders differ in more than the step.** Each subset is aligned on its own (its own
   reference frame and pairs), and the arms move locally by up to 6 px against the full render. Where the
   step-34 render is softer, the step-51 render is not (owner pairs below).

## Entry by entry

### 01: the furnace at 2.83x

- MEASURED from the lane's per-group tile powers (17 tiles clear in all 32 groups, the compare rule):
  G over E-R4's 8 s groups **0.830, bootstrap 95 % [0.714, 0.897]** over groups (6 and 4); G over C 0.786
  [0.676, 0.850]. The lane's 0.85 +- 0.06 is the same reading with a narrower error.
- Against the held trend extrapolated to G's times (0.975): **0.852 with the start group, 0.909 without
  it** (the five running groups: coefficient of variation 1.9 %).
- B1 of the running groups 0.973 to 0.983. A Gaussian blur of 0.22 photosite rms fits both B1 (0.98) and
  B2 (0.91); the same blur keeps about 0.76 of the power at 0.30 to 0.45 cycles a photosite, the finest
  detail the optics pass (DERIVED, assumes a Gaussian). The start group fits 0.55 photosite and would keep
  about 0.2 there (DERIVED).
- The furnace's duty in the night's unheld spells (thermostat log): on 02:00:34 to 02:07:34, off until
  02:24:36, on 03:52:04 to 03:59:04: about 7 minutes in 24, a start every 20 to 25 minutes.
- So, in place of "x1.18 on unheld planes": a running furnace costs about 9 % of B2 (x1.10), on the
  roughly 30 % of unheld planes shot while it runs; a start costs about 45 % of B2 on the one or two groups
  that catch it. Averaged over an unheld stack the B2 cost is a few per cent; the hold's worth lies in
  never shooting the start-up planes and the running planes, which the fold then has to choose between.
  One start was observed; the start figure is n = 1.
- B2 per group sees blur inside each exposure only. It does not see member drift inside a group (the lane
  measured 0.51 photosite against 0.31 to 0.43 held; the four-shot assembly compensates measured offsets
  to first order) or placement errors between planes (solved by the alignment). Not checked: whether G's
  groups would be refused by the four-shot gate.
- The owner's "oh wow. big difference for sure" on a held against an unheld picture: the record of that
  comparison was not found in the repository, the root's notes or the known-ground map, so its
  magnification, measure and lamp state cannot be matched. It is not contradicted: the finest band and
  the start-up groups carry much larger losses than the B2 average.

### 02: ISO and shutter at the close-up

- Light per arm in E-R4 (fixed mask of smooth lit blocks, 8 s units, C's first frame = 1;
  [levels_roi.py](qh-capture/levels_roi.py), [out/lv-summary.txt](qh-capture/out/lv-summary.txt)): 8 s ISO 100
  0.963, 2 s ISO 100 0.925, 2 s ISO 400 0.994 (the last divided by 4: either 3 % more light or a gain a
  little above 4). Photon SNR scales with the square root, so the arms' light moves the 8 s over 2 s ISO
  100 ratio by about 2 %: 1.95 stands as about 1.92 to 2.0. CONFIRMED.
- The member spread inside the 8 s arm was 7 % (median), but the lane's estimator (G1 - G2 within a frame)
  does not see a level change between frames.
- Whether half the SNR shows: the fold averages the same number of planes and shots for either shutter,
  so the ratio carries into the master's noise floor (ARGUED). Visibility needs a rendered 2 s slab; not
  checked.

### 03: an LED source

- Not re-measured (maker figures). Entry 07's evidence below strengthens the steadiness half: the wander is
  inside the lamp unit, so a regulated source is the remedy that addresses it. CONFIRMED as an argued case.

### 05: ripple under 1/8 s

- MEASURED from F's RAWs ([ripple.py](qh-capture/ripple.py), [out/ripple.txt](qh-capture/out/ripple.txt)):
  row profile of each frame over the 1/8 s frames' mean, 32-site blocks; a 0.5 % band planted on the 1/8 s
  frames reads 0.499 %. Amplitude (median of 16 frames) at the strongest line from 6 to 20 cycles a
  frame height, and at the 120 Hz line (10.2 cycles): 1/25 s 0.28 / 0.27 %, 1/30 0.33 / 0.33, 1/50 0.62 /
  0.62, 1/60 0.36 / 0.36, 1/100 0.77 / 0.77, **1/125 0.59 / 0.37** (strongest at 8.1 cycles, not the
  line; null 0.16), 1/250 3.09 / 3.09 %. qh-raw's: 0.27, 0.32, 0.66, 0.35, 0.83, 0.63, 3.3 %.
- So 1/125 s is not "banded" more than 1/30 or 1/60 s; at the line it carries 0.12 of 1/250 s's band,
  near the first cut's 0.066 / 0.68 ratio (0.10). The first cut's move from 1/200 s to 1/125 s still
  reduces the band about eight-fold; "only 1/8 s and longer are flat" is true but every time from 1/25 to
  1/125 s carries 0.3 to 0.8 %. Whether 0.3 to 3 % shows in a fused glint is not shown (the lane's own
  control, a planted band rendered, was not run). Also: the owner's "reactive 1/200 s" is the plan's fixed
  second rung (`shorter`, see 09), taken at every ladder plane.

### 06: a close-up in one night, and the step

- Time: 128 groups from first intent to last buffered 2,682.8 s, **41.92 s a plane** (MEASURED, product
  journal). 350 planes at 41.9 s = 244 minutes: CONFIRMED. The subject's depth is less certain than the
  entry says: the failed survey's grid implies a range from about 54,082 (see 08), not 56,200, so the
  whole subject may be 5,900 to 8,000 units, 350 to 470 planes, 245 to 330 minutes. Either way it does
  not fit one night.
- Through-focus width (MEASURED, [throughfocus.py](qh-capture/throughfocus.py), [tf_fit.py](qh-capture/tf_fit.py),
  [out/tf-fit.txt](qh-capture/out/tf-fit.txt)): member 1 of every base group, green lattices' cross power (no
  noise bias) per 128-sample tile, Gaussian fit in lens position. Fine band (0.15 to 0.25 cycles a
  photosite): **FWHM of power 133 units** (p10 119, p90 191, 14 tiles); mid band 163 (15 tiles). Only
  tiles peaking 6 planes inside the 64-plane slab qualify; ground tiles fail the peak test (553 failed).
  This agrees with day 10's 121 to 126. Step 17 is 0.13 of it.
- What the optics predict from each tile's own curve: step 34 keeps a median **0.985** of fine-band power
  averaged over where the peak falls (0.956 at the worst, midway); step 51 **0.967** (0.904 midway).
- The phase test (MEASURED, [steplocal.py](qh-capture/steplocal.py), [out/st-steplocal.txt](qh-capture/out/st-steplocal.txt)):
  each detailed 16 px cell's sharpest plane from the full render's depth map, against the arm's planes.
  Step 34: cells on an arm plane keep 0.913, cells midway 0.944 (on minus midway -0.031, block bootstrap
  [-0.072, +0.003]); power 1.00 in every class; steep and flat alike. Step 51: 0.877 on a plane, 0.865 at
  0.9 to 1.5 planes off (+0.012, [-0.056, +0.082]). The lane's "kept" (0.91, 0.87) is reproduced, but
  it does not depend on the phase, so it is not detail lost between planes. It is the arms' renders
  differing in other ways (fewer planes averaged, their own alignment), which this metric counts as loss;
  the lane said its figures were upper bounds, and they are: the optical loss is a sixth to a quarter of
  them.
- The local view: a map of the step-34 render's "kept" in 64 px blocks
  ([out/steplocal-map-step34.png](qh-capture/out/steplocal-map-step34.png), 1/16 scale) puts the worst blocks
  (0.25 to 0.5) at the antenna club and the body's upper edge, not in bands along depth contours.
  **Seen with my eyes** in native crops: at the club, step 34 is visibly softer than step 17, while step 51
  is not (owner pairs 1 and 2); on the body (pair 3) the three look the same. Softer at step 34 than at
  51 cannot be the step's optics; the likeliest cause is the subset's own alignment at the club, far from
  the body (ARGUED, not isolated).
- So the step lever is neither cleared nor condemned by these renders. A clean test: render the odd planes
  as a second step-34 arm and render both arms with the full stack's alignment pinned (the same placements),
  then repeat the phase test; the owner judges the club and the body's rim.

### 07: the lamp

- Independent level series (fixed mask of 2,292 smooth lit blocks, per colour, every RAW of C, C2, E-R4, G;
  [blocks.py](qh-capture/blocks.py), [levels_roi.py](qh-capture/levels_roi.py)): member spread medians C 3.78 %,
  C2 2.15, E-R4 8 s 7.02, G 5.09; maxima 12.9, 9.5, 10.3, 11.3 (2 s ISO 100: 17.6). The lane's: 3.74,
  2.14, 4.72 (all E-R4), 5.07. CONFIRMED.
- Against the plug: C's group mean against the journalled watts r **0.92**, slope 4.4 in logs; against
  member 4 (the shot nearest the reading, which is taken as the group is buffered) **r 0.95**; against the
  mains voltage r 0.10. Over all 48 groups at 60,680: 0.87 and 0.91; voltage 0.17. CONFIRMED.
- What drives both: the colour moves with the level as a filament's does. Within groups, d ln(R/G) / d ln
  G = -0.096 and d ln(B/G) / d ln G = +0.103 in hold 2, -0.091 and +0.106 in hold 1; a tungsten filament
  near 3300 K predicts -0.10 and +0.17 (Wien, narrowband; the camera's broad blue filter lowers it). A
  moving guide or reflection would change level without colour. So the filament's temperature changes,
  and the mains does not explain it: the cause is inside the lamp unit (its regulation or the lamp itself;
  not separable here, ARGUED). The plug's meter is not a clean light meter: within hold 2 the light moves
  4.4 times faster than the plug's power in logs, while between the holds +15 % of power came with +20 %
  of light (slope 1.3), so part of the draw that rose after the re-light is not light.
- Hold 1 (the product stack): median spread 0.98 %, 13 of 64 base groups over 2 %, max 9.7 %; members 2 / 3
  / 4 from member 1 0.86 / 1.86 / 2.36 % rms ([prodlevels.py](qh-capture/prodlevels.py),
  [out/prodlevels.txt](qh-capture/out/prodlevels.txt)). Episodes at planes 22 to 31 (8.6, 9.7, 4.0, 6.1, 8.0 %)
  where the plug stepped 181 to 173 W. Steadier than hold 2, not steady. The same kind of multi-minute
  episode as the block of planes 70 to 82 in the owner's stack that qh-raw reported; this review did not
  test that stack's colour signature.
- Plane 7 (1-based; 0-based 6, focus 60,102): its 1.3 s rung reads members 1.000, 1.218, 1.219, 1.223
  (member 1 18 % low); its 8 s and 1/8 s groups steady within 0.8 %. Member 1 after a shutter change is
  not low on the median (1.002, 0.998, 0.997). That one frame is a lamp dip is likely, not shown (n = 1).
- **Planes 7 and 8 in the picture: not seen.** They are the sharpest plane in 2,437 of 235,224 depth
  cells, thin contour bands on the body. In those cells the master's brightest values are not capped:
  their histogram above the base exposure's range matches the fused neighbours' cells (for example 7,586
  ppm at 1.0 to 1.2 against 5,692 to 8,464 ppm), and the highest value there (39.7) exceeds the
  neighbours' (24.4) ([pin67.py](qh-capture/pin67.py), [plateau.py](qh-capture/plateau.py),
  [out/pin67.txt](qh-capture/out/pin67.txt), [out/plateau.txt](qh-capture/out/plateau.txt)). A native crop at
  origin (3980, 1950), 384 px, result.tiff top byte beside the master's linear /40 view and the plane map
  ([out/planes67-3980-1950-384.png](qh-capture/out/planes67-3980-1950-384.png)) shows no coloured or capped
  glint along the band. That the fold draws those cells' highlights from fused neighbouring planes is the
  likely reason (ARGUED). No owner pair: nothing shows.

### 08: the close-up survey

- Code and journal (sub-agent, spot-checked): `DEFAULT_DEPTH = 45.0` (`capture-measure.rs` 29); `w0` is
  the lens memory's width in the 2,000-unit bin of the sweep's seed, else 45, set once at the pass's start
  (`capture-workspace.rs` 1843-1846). The grid runs from range start - 3 w0 to range end + 2 w0, a long
  frame at every position, a short at every second and at the last, 25 cluster longs at 0.2 w0 round the
  busiest position. Reproduced exactly: 183 grid longs + 25 cluster longs + 92 shorts = **300**, range
  start 54,082. At w0 = 126 on the same range: **129** (131 if the range ends past 62,020); about 317 s at
  the measured 2.80 / 1.55 s a frame. `plan_survey` runs only when `plan.exposure` is `ByCaptureTime`
  (default `AsToday`) and walks only the shutters. CONFIRMED.
- The limit: `SURVEY_TIMEOUT` 360 s, but a two-shutter survey gets a second 360 s
  (`capture-workspace.rs` 1361, 1410-1415): **720 s plus the warm-up**. The 399 s the desktop showed is
  time remaining. 817 s of frames exceeds even 720 s.
- What the lane missed: the survey never recognises its own cluster (`survey-cmd.rs` `dense_run`: the grid's
  long-only positions fall inside the cluster window and break the run), so the width comes from all the
  long frames. Day 10's passing survey says so itself ("every long position (no dense cluster): 158
  positions spaced 45 units", `cal-A5.json`, checked). At w0 = 126 the width would be read from about one
  frame a width. The lane's "the cluster still measures the width, so the step is unaffected" is wrong in
  practice. Fix (c) is moot: the width is written to the lens memory as soon as the survey's measurement
  is done; tonight's survey never got there.
- The ends: found to within one frame spacing (126 units at w0 = 126, padded by half), the spec's rule
  (ARGUED).

### 09: the reactive rung

- `react` in a plan (`model.rs` 126-131) adds one group about two stops shorter than the shortest rung when
  the PC's verdict says it is still pinned in 64 quads or more, once a plane (`worker.rs` 2267-2420). It
  needs error correction and the PC's verdicts, which only the desktop's follower posts. CONFIRMED.
- `shorter` (`model.rs` 118-125) is a fixed second rung taken at every ladder plane. Night 11's plan was
  1.3 s with `shorter` 1/8 s and `react` true; the product journal has 96 highlight exposure intents (32 at
  1.3 s, 32 at 1/8 s, then the base) and **no `highlight_reaction` event**. The 1/8 s groups are the
  fixed rung; no reaction fired on night 11. "Fired on 32 of 32 ladder planes" is REFUTED (the rig lane's
  "reactive 1/8 s" wording is the source).
- The library holds five react stacks, not four. Four logged "error correction went off: the PC is not
  checking" (12-07 05:00, 12-09 03:26, 04:02, 14:17); all four were agents' scripted rig runs with no
  desktop following. Example lines from `stack-1796648455445-2293`: `"event":"error_correction_off"` with
  `"reason":"no check from the PC within 15 s"`, then `"event":"highlight_reaction"` with `"pinned":null,
  "reason":"error correction went off: the PC is not checking"`. The owner's own react stack
  (`stack-1796590004308-2293`, 12-06 12:46; checked here: `react` true, `shorter` 1/200 s, error correction
  never off, 8 retakes, 0 reactions) was checked by the PC; it took no reaction because no check reached 64
  pinned quads (or a verdict lacked the count; the follow journal was not read).
- So the owner captures with the desktop checking and would not have had to do anything differently; a
  silently absent protection in the owner's stacks is not shown. The 12-05 capture had neither `shorter`
  nor `react` (confirmed). What survives: counting on the host and an iterated rung are ideas without a
  test; whether the 64-quad trigger is too high for a 35-quad specular like 12-05's is open.

## What the lane missed in the night's data

- The furnace start's single group (0.55 of B2) and the furnace's duty cycle; the held detail's steady
  decline under the hold (-0.18 % a minute), which every held-against-later comparison carries.
- Night 11's second rung was fixed, not reactive; no reaction fired.
- The survey's cluster is never recognised; the survey's real limit is 720 s plus warm-up.
- The subject may reach 54,082: the whole close-up may be up to 470 planes.
- The step renders' deficit does not follow the depth phase; the visible softening at the club is worse at
  step 34 than at 51.
- The plug meter's slopes disagree within and between holds; the colour slope places the wander in the
  filament.

## Owner pairs

[reviews/qh-capture/owner-pairs/](qh-capture/owner-pairs/captions.txt): three files, each step 17 | step 34 |
step 51 at native scale, 384 px panels, result.tiff top byte. `step-1500-1450-384.png` (the antenna club,
the worst place: step 34 softer, step 51 not), `step-2112-1472-384.png` (the club's lower edge, the same),
`step-5900-4600-384.png` (the body, listed among the worst blocks by the metric: no visible difference).
Planes 7 and 8: no pair, nothing shows.

## Not checked

The ring-down (04); the furnace groups' placement (0.15 photosite) and member drift; the four-shot gate's
decisions on G; a rendered 2 s slab (02); a rendered planted band (05); the LED figures (03); the
harlequin stack's colour signature; the follow journal of the owner's react stack; any render (memory: the
step renders peak at 35 GB private, more than was free).

## Kept on disk

`C:\strehl-scratch\impl\qh-review-capture\`: `blocks\` (block means of every RAW read, about 40 MB),
`tf-powers.npz`, the analysis outputs, a copy of the archive tool (`bin\`), `agent09\`. Restored RAWs: none
left. The lane's renders under `C:\strehl-scratch\impl\qh-capture\r\` are the lane's and were not deleted.

## Third look (06:25 to 06:50): the pinned step test and the drift

The lane's third pass (head 6010b3569, merged here; its section 10.9) rendered step 34 as the even and the
odd planes with `STREHL_FRAME_PARITY`, the full stack's warp map copied into each arm, restoration on and
off. No new render here; this review's own measure on the kept renders
([pinned.py](qh-capture/pinned.py), [out/pinned-on.txt](qh-capture/out/pinned-on.txt),
[out/pinned-off.txt](qh-capture/out/pinned-off.txt)): the arms are pixel-aligned, so per 16 px cell the
finest band (DoG 0.5 / 1 px) and the next (1 / 2 px), 12,334 detailed cells, 2,570 smooth dark cells.

### 1. Is the pinned test valid, and what would the owner get? Valid for the optics; the owner's case differs

- **The switch.** VERIFIED by reading `merge_cmd.rs`: `frame_parity_keeps` returns before the frame is
  decoded in both preparation paths (`prepare_frame_into`, the CPU fold; `gpu_start`, the device), and the
  read-ahead plans skip the same frames. A skipped plane's highlight groups are never loaded, so the
  highlight fusion sees only kept planes; the noise model is injected per frame and needs no frame count;
  the alignment solves all 64 (pinned, which is the point); the restoration fits its cutoff on the arm's own
  folded master. The logs read `folded: 32 / 64`. So the fold and everything after it see only the kept
  planes. VALID.
- **Restoration off (the step's optics).** Step 34 even keeps **0.999** of the finest band (power 1.005),
  odd **0.987** (power 0.989); on an arm plane and midway within 0.005. CONFIRMED: the optics lose about
  1 % or less at step 34, as the measured through-focus width predicted.
- **Restoration on (what a render gives today).** Finest band: kept 0.918 / 0.921, **power 0.948 / 0.961**;
  next band **power 0.922 / 0.924**; no dependence on depth phase. So the restored step-34 picture carries
  5 to 8 % less detail power than the restored step-17 picture, although the unrestored masters are equal.
- **Why, and is it a real loss?** Not the optics and not fewer frames in the green fit. The per-channel
  green fits agree: full 0.428, even 0.440, odd 0.428 (logs, "fitted"). The 0.460 the full render used is
  the joint aperture fit across R, G and B, lifted by its blue fit of **0.764** ("B: ... fitted 0.764,
  cube-root -"), which the arms do not reproduce (their joint fits 0.424 and 0.416). None of the three
  passes the store's screen (2.5 to 4.9 effective tiles, fewer than 8). The restoration cutoff at the
  close-up is under-determined and moves by 10 % between renders of the same capture; that difference,
  not the step, makes the 5 to 8 %. ARGUED from the logs (which fit is "right" is not shown).
- **Seen at 2x** ([out/pinned-club-2x-1596-1546-192.png](qh-capture/out/pinned-club-2x-1596-1546-192.png),
  origin (1596, 1546), 192 px at 2x nearest, step 17 | even | odd): the even arm's cyan scales are a little
  softer than step 17; the odd arm is close to it. At native (the lane's pinned pairs at the club and on the
  body) I see no difference. A restoration effect of this size is under what the owner would notice.
- **The owner's own step-34 capture would not be pinned.** It would be aligned on its own 32 planes, as the
  self-aligned `n11-every2b` was, and that render was visibly softer at the antenna club (second look,
  owner pairs 1 and 2). The pinned test proves the optics, not the capture the owner would make. The
  recommendation needs the subset-alignment softening explained or fixed (the lane passed it to qh-shadow),
  or a real step-34 capture checked at a detached part like the club.

### 2. The noise cost: real, not visible here; I would make the recommendation, with conditions

- Smooth dark cells: finest-band power **1.868 / 1.899** times step 17's (restoration on), 1.869 / 1.900
  (off); the next band only **1.370 / 1.377**. CONFIRMED (half the planes; the next band gains back some of
  it in the fold's averaging).
- Seen: the darkest smooth window the search found is defocused body (out of the slab), where all three are
  smooth ([out/pinned-web-view-2736-336-1434to384.png](qh-capture/out/pinned-web-view-2736-336-1434to384.png),
  a Web-scale view: 1,434 px to 384 px by bicubic, about the Web preset's 2,546 px long edge, without its
  sharpening). The dark in-focus cuticle at native
  ([owner-pairs/pinned-dark-3700-380-384.png](qh-capture/owner-pairs/pinned-dark-3700-380-384.png), origin
  (3700, 380)) shows no visible grain difference. At the Web size noise is averaged over about 14 source
  pixels a displayed one and cannot show. ([noisecrop.py](qh-capture/noisecrop.py).)
- Would I make it: **yes for coverage**, because a whole close-up instead of a fifth of it outweighs a
  noise increase that does not show at native in this slab; **on two conditions**: the subset-alignment
  softening is shown not to occur in a real step-34 capture (or fixed), and the restoration uses a cutoff
  pinned from the gear and focus rather than one fitted per render. Step 51 remains untested.

### 3. The drift: sign and size agree; the seam claim needs its test

- Independent fit ([drift.py](qh-capture/drift.py), [out/drift-mid.txt](qh-capture/out/drift-mid.txt),
  [out/drift-fine.txt](qh-capture/out/drift-fine.txt)): this review's through-focus curves (green lattices'
  cross power, product stack) against the lane's per-group B2 of the 26 held groups. Convention: v < 0 means
  the plane in focus at 60,680 moves toward lower lens positions, so tiles peaking below 60,680 gain. Tiles
  below gain +0.42 to +0.52 % a minute, tiles above lose -0.45 % a minute; v = **-0.16 +- 0.09** (mid band)
  and **-0.11 +- 0.08** units a minute (fine band). Same sign and order as the lane's -0.092 +- 0.010, but
  only 3 to 4 tiles survive both this review's stricter through-focus fit and the clear-in-every-group test,
  so it does not confirm the lane's precision (placebo ratio 1.3 to 1.5). Sign CONFIRMED, size consistent.
- The second look's -0.18 % a minute of summed B2 is this drift, not blur: the lane's common term is small
  and positive, and B1 did not move. The second look's reading ("a slow focus change") stands.
- The seam: about 3 units over a 35-minute pause is a fifth of a step and harmless for depth coverage even
  at several times the rate. But the rate was measured in one held hour at one position; across a pause the
  heating runs and the camera, lens and stand change temperature, and the lamp may be re-lit (+20 % level
  across tonight's holds). "No seam a fold would see" is ARGUED and **needs the lane's own seam test
  (section 10.2) before it is believed**: one slab in two chunks against one hold, placement across the
  seam, the per-plane level step, native crops across it.

### Third-look verdicts

| Item | Verdict |
| --- | --- |
| Pinned step test | **Valid** for the optics: step 34 keeps 0.99 to 1.00 of the finest band unrestored. Restored, 0.95 / 0.92 of detail power, traced to an unstable restoration cutoff (the full render's blue fit 0.764), not the step. The owner's real step-34 capture would be self-aligned, and that render softened the club |
| Noise | **Confirmed** x1.87 to 1.90 (finest), x1.37 (next band); not visible at native in the dark cuticle or at Web size |
| Recommendation of step 34 | **Lowered to conditional**: yes for coverage, after the subset alignment is cleared and with a pinned restoration cutoff |
| Drift | **Confirmed in sign and order** (-0.09 lane, -0.11 to -0.16 here, few tiles); the no-seam claim needs the seam test |
