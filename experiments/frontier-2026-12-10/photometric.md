# Frontier 2026-12-10, photometric lane: the lamp's wander from plane to plane

Ledger row `frontier-photometric-2026-12-10` (allocated by the root when the lane was added). Owned
paths: this file and [photometric/](photometric/). Status: **complete for this round** (author-run, no
independent review). Scratch `C:\strehl-scratch\frontier\photometric\`, crops `experiments/frontier-2026-12-10/pictures/photometric/`.

## Question

The lamp's output is not constant (root, [exposure.md](exposure.md) section 1). The default pyramid merge
applies no per-frame gain. What does plane-to-plane brightness wander do to the finished picture, and what
is the right correction?

## Answer in one paragraph

Planes differ in level by 0.26-0.31 % rms on the December 2-7 stacks and by 0.9-1.8 % rms (steps to
5.8 %) during an episode tonight that ended abruptly at 03:19; the cause is the light, not the sensor,
the heater or the aperture. **The picture barely carries it.** Planting and removing plane levels in the
real engine shows a plane's level reaching the master at a third of its size on a textured subject and
a thirtieth on tonight's: under 1 % of tone, a quarter of an 8-bit code, never a step. The hypothesis of
visible depth-following tone bands is refuted for the present fold, and so is any part in the audit's
fold seams. A per-plane level measured in the alignment pass and divided out at the gather is free and is
specified (section 8), at low priority, as a prerequisite for a fold that takes its coarse bands from the
in-focus planes and for flash. By-products: the lamp has a 120 Hz ripple of 1.5-3 % that bands rungs
shorter than 1/125 s, the electronic shutter reads the frame in about 101 ms, the camera's shutter times
are powers of two, and the engine's member gains inside a group are good to 0.05 %.

## 1. What the code does today (VERIFIED by reading, 3fa3a84c3)

- **Inside a four-shot group the members are equalised.** `strehl_core::pixel_shift::Fit::gain` is each
  member's flux over member 1's (`pixel-shift.rs:244`, fitted at `:596`); the assembly multiplies every
  member's black-subtracted samples by `1 / gain` (CPU gather `align_cmd.rs:4549` `inv`, device
  `merge_cmd.rs:7111` `RawGroup::inv`, shader `fold.wgsl:1253`). Member 1's own gain is 1 by definition, so
  **an assembled plane carries the lamp level of its first member's exposure**. Groups rebuilt from
  measured positions (N11) are normalised the same way (`measured-assembly.rs`, "Member flux over the
  reference's").
- **Between planes nothing is equalised.** The pyramid path prints "not applied : photometric gain, ..."
  (`merge_cmd.rs:10619`). The estimator backend has the term (`--photometric`, default on there): pass one
  folds each frame's mean flux over a fixed, eroded low-detail region chosen on the middle frame, and
  `PhotometricMap::from_flux` turns that into one gain per frame against the middle frame
  (`merge_cmd.rs:3921-4252`); it is a two-pass design and is refused on the pyramid backend
  ("fitting it needs every frame's flux before the first frame is folded").
- **Highlight fusion fits its own ratio per plane** (companion against its base), so a companion follows
  its base's level whatever the lamp did between the two.
- `STREHL_HIGHLIGHT_ROW_TERM` (survey A23/A24) is a **displacement** term by row for short members
  (off by default: no image gain for +35 % time); there is no photometric row term.

## 2. The brightness series of real stacks (MEASURED)

`photometric/flux.py` decodes every member of every group (the audit's `common.decode`, black removed)
and keeps 128 x 128-photosite block means per CFA channel; `photometric/series.py` turns them into the
level of each plane's **member 1** (the level the assembly keeps) by three estimators: `med` (chained
median of block ratios between consecutive planes), `sum` (chained ratio of block sums), `fix` (summed
blocks over a fixed never-clipped region against its stack median). The slow part (running median over
15 planes) is the trend, which holds real through-focus flux changes as well as slow lamp drift; the
**wander** is the series over its trend minus one.

Controls. (1) Split-half: the series from two disjoint checkerboard halves of the blocks agree to
0.9e-4 (butterfly), 1.1e-4 (M1), 3.6e-4 (scarab) rms, so the estimator's precision is 0.01-0.04 % of
level. (2) A planted 1.03 on one group reads 1.0300 (`med`). (3) G1 against G2 reads no wander
(0.8e-4 to 4.8e-4 rms). How it can be fooled: defocus moves light between blocks, which the fixed-region
sum reads as a slow trend (butterfly trend end to end: `med` +1.1 %, `fix` +5.8 %); the wander, being the
fast part, agrees between the three estimators to 1e-4. A lamp drift slower than about 15 planes is not
separable from the through-focus trend with frames alone and is left in the trend.

| stack (date) | planes, cadence | wander rms | peak to peak | largest step between neighbours | neighbour step rms | lag-1 | planes over 0.5 % / 1 % | members 2-4 over member 1, rms / max |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| green scarab f/5.6, 2.5 s (12-02) | 182, 17.4 s | 0.28 % | 2.5 % | 2.05 % | 0.40 % | +0.01 | 6.6 % / 0.5 % | 0.37 % / 2.6 % |
| butterfly f/5.6, 0.5 s (12-06) | 99, 12.1 s | 0.31 % | 2.2 % | 0.89 % | 0.33 % | +0.41 | 11.1 % / 1.0 % | 0.24 % / 0.89 % |
| butterfly f/8, 1 s (12-07) | 99, 11.5 s | 0.26 % | 1.7 % | 1.04 % | 0.29 % | +0.38 | 6.1 % / 1.0 % | 0.25 % / 0.85 % |
| M1 PLA and razor f/8, 0.5 s (12-09 night) | 31, 9.4 s | 0.74 % | 3.1 % | 1.48 % | 0.47 % | +0.78 | 22.6 % / 12.9 % | 0.20 % / 0.52 % |
| overexposed PLA f/8, 1.6 s ISO 800 (12-09 afternoon; blocks up to 2 % clipped allowed) | 16, 20 s | 0.46 % | 1.9 % | 1.52 % | 0.62 % | +0.13 | - | 0.29 % / 0.93 % |
| tonight: scarab head, dense f/8, 1 s (12-10, four chunks joined) | 121, 7.1 s | **1.34 %** | 9.8 % | 5.78 % | 1.39 % | +0.46 | 48.8 % / 27.3 % | 1.01 % / 4.20 % |
| tonight: scarab head, dense f/5.6 wide open, 0.5 s (12-10, first chunk) | 33, 5.2 s | **1.28 %** | 6.1 % | 4.59 % | 1.43 % | +0.39 | 45.5 % / 30.3 % | 0.83 % / 2.98 % |

E1 (ISO 3200, 0.4 s) clips most of its blocks; with clipped blocks allowed its wander reads 0.7-1.0 % rms
(a lower bound, clipped samples do not move) and is not used further.

Reading (MEASURED): on the December 2-7 stacks a plane's level sits 0.26-0.31 % rms from its neighbours'
trend, with single planes 0.9-2 % off (butterfly plane 17: -1.04 %; scarab plane 89: +1.52 %) and one
plane in a hundred more than 1 % off. On the two close-focus stacks of December 9 it is 0.5-0.7 % rms with
steps of 1.5 %, and M1's last four planes sit 1.1-2.4 % above the rest (the lamp's level changed and
stayed). The slow part is larger and cannot be assigned from the frames alone: the scarab's level, read
this way, dips 2 % by plane 70 and ends 4.5 % above its start over 49 minutes, while the butterflies move
under 1.5 % end to end.

**Colour moves with the level** (MEASURED, every stack and every series below, one sign): when the lamp
is 1 % brighter R/G is 0.09-0.25 % lower and B/G 0.02-0.09 % higher (tonight's repeats: R/G -0.07 to -0.14,
B/G +0.03 to +0.12 in fifteen of sixteen series, the four-shot and long ones all within -0.09..-0.10 and
+0.07..+0.09; the sixteenth moved 0.07 % and has no slope to read). The light gets bluer as it gets brighter. A gain per plane
and channel would remove it; at 0.1 of the level wander it is small (a 3 % level step carries 0.5 % of
red-to-blue balance).

### Tonight's lamp (MEASURED, `photometric/tonight.py`, the root's repeated-frame captures)

Same focus position and exposure, every exposure against the capture's median (fixed blocks; precision
1e-5 to 2e-5 by split halves):

| series (start) | exposures, span | level rms | peak to peak | largest step between consecutive exposures | lag-1 |
| --- | --- | --- | --- | --- | --- |
| defocused field, 3.2 s ISO 100 (01:46) | 6, 39 s | 0.63 % | 1.8 % | 1.7 % | -0.09 |
| defocused field, 0.4 s ISO 800 (01:47) | 6, 22 s | 1.19 % | 3.2 % | 2.0 % | +0.13 |
| defocused field, 0.1 s ISO 3200 (01:48) | 6, 9 s | 0.07 % | 0.18 % | 0.16 % | +0.10 |
| head, four-shot, 0.1 s ISO 3200 (02:01) | 24, 34 s | 0.60 % | 2.0 % | 1.0 % | +0.63 |
| head, four-shot, 0.4 s ISO 800 (02:01) | 24, 29 s | 2.21 % | 7.1 % | 3.3 % | +0.89 |
| head, four-shot, 1 s ISO 320 (02:02) | 24, 42 s | 2.58 % | 9.6 % | 8.0 % | +0.59 |
| head, four-shot, 3.2 s ISO 100 (02:03) | 24, 92 s | 0.59 % | 2.5 % | 1.5 % | +0.45 |
| defocused field, single RAWs, 0.4 s ISO 800 (02:16) | 60, 120 s | 1.89 % | 7.7 % | 3.8 % | +0.83 |
| heater off: 0.1 s ISO 3200 (02:30) | 24, 33 s | 0.72 % | 3.1 % | 1.4 % | +0.59 |
| heater off: 0.4 s ISO 800 (02:31) | 24, 38 s | 1.15 % | 3.8 % | 3.4 % | +0.62 |
| heater off: 1 s ISO 320 (02:32) | 24, 42 s | 1.56 % | 5.0 % | 1.6 % | +0.92 |
| heater off: 3.2 s ISO 100 (02:32) | 24, 92 s | 1.73 % | 6.4 % | 3.4 % | +0.70 |

The lamp was first switched on at 01:37:08, off and on four times for the darks between 01:48:34 and
01:50:24, and on since. Until 03:19 tonight's light wandered 1-2.6 % rms and 4-10 % peak to peak within
a minute, five to eight times what the December 2-7 stacks show. It is slow against one exposure (lag-1 0.6-0.9 at
a 1.5-4 s cadence, dips of 4-5 % lasting 5 s in the 120 s series), so a plane is typically 1-3 % from
the next: the dense f/8 stack of 02:55-03:10 (table above) has 1.34 % rms between planes, 27 % of its
planes more than 1 % off their neighbours' trend and one step of 5.8 %.

- **It is an episode, and it ended abruptly.** 0.6-1.2 % rms at 9-11 minutes after the first switch-on,
  0.6-2.6 % at 11-15 minutes after the last, 1.9 % at 26, 0.7-1.7 % at 40-44, 0.9-1.8 % at 64-89; then
  **0.21 % from 03:19 and 0.11-0.27 % for the next 27 minutes** (the dense chunks, one every three
  minutes: table below). The change falls between two consecutive chunks. The quiet level is the
  December 2-7 stacks' level.
- **Not the house heater** (off at 02:30:10; the four series that follow are no quieter, and the episode
  runs 49 minutes past it).
- **Not the lens aperture.** The f/5.6 dense chunks (the lens wide open with the converter, no iris to
  re-stop) wander 0.9-1.6 % rms with steps to 4.9 % while the episode lasts, as the f/8 stack does, and
  with the same colour signature. MEASURED.
- **Not a warm-up** in the ordinary sense: a lamp that settles thermally drifts and converges; this one
  wandered with 4-5 % dips for 100 minutes and stopped within three. ARGUED: something on the lamp's
  supply was running until 03:19 (section 5). UNVERIFIED.

| dense chunk (start) | minutes after the lamp's last switch-on | planes | wander rms | peak to peak | largest step |
| --- | --- | --- | --- | --- | --- |
| f/8 1-4, 1 s (02:54-03:09) | 64-79 | 31, 31, 31, 28 | 1.82, 1.41, 1.14, 0.91 % | 8.9, 6.7, 4.8, 4.8 % | 5.8, 5.4, 2.8, 3.0 % |
| f/5.6 1-3, 0.5 s (03:09-03:19) | 80-89 | 33, 33, 33 | 1.28, 1.62, 0.91 % | 6.1, 5.9, 4.2 % | 4.6, 4.9, 3.4 % |
| f/5.6 4, 0.5 s (03:19) | 89 | 32 | **0.21 %** | 0.74 % | 0.69 % |
| f/7.1 1-4, 0.8 s (03:22-03:35) | 92-105 | 31, 31, 31, 28 | 0.27, 0.21, 0.18, 0.14 % | 1.3, 0.7, 0.8, 0.6 % | 0.55, 0.55, 0.39, 0.38 % |
| f/8 quarter 1-4, 0.25 s (03:35-03:46) | 105-116 | 31, 31, 31, 28 | 0.11, 0.13, 0.14, 0.14 % | 0.45-0.65 % | 0.25-0.47 % |

(Consequence for the other lanes: the dense f/8 stack and three quarters of the f/5.6 stack were shot
inside the episode, f/7.1 and the quarter-exposure f/8 stack after it. Comparisons between them need
each group's level divided out; their member-to-member wander differs by the same factor of five to
ten.)

## 3. Short rungs: the electronic readout against the lamp's ripple (MEASURED, `photometric/rows.py` and the spectrum run in this section)

Inside a group the four members see one scene a second apart, so the ratio of two members' row-bin
means (16 lattice rows by the full width, greens) cancels the scene and leaves what varies down the
frame. Averaged spectrum of that ratio over all groups of a tier (198 bins a frame, zero-padded):

| stack, tier | exposure in periods of 120 Hz | strongest line, cycles per frame height | amplitude | band median (floor) |
| --- | --- | --- | --- | --- |
| butterfly 1 s, 1/10 s | 120, 12 | none above the floor (21.0) | 0.06 % | 0.03 % |
| butterfly 1/100 s | 1.2 | **12.1** | **0.34 %** | 0.08 % |
| butterfly f/5.6 1/2 s, 1/20 s | 60, 6 | none | 0.06 % | 0.03 % |
| M1 1/2 s, 1/20 s | 60, 6 | none | 0.06-0.18 % | 0.02-0.05 % |
| E1 0.4 s, 1/10 s | 48, 12 | none | 0.06 % | 0.01-0.02 % |
| E1 1/160 s | 0.75 | **12.0** | **0.96 %** | 0.07 % |
| overexposed 1.6 s, 0.4 s, 1/40 s | 192, 48, 3 | none | 0.05-0.15 % | 0.02-0.07 % |
| tonight 1/10 s, 0.4 s (head, six groups each) | 12, 48 | 12.1 | 0.03 % | 0.003-0.005 % |

(The 1/200 s and 1/30 s tiers of three stacks sit under 8 DN a row bin and were not read.)

Tonight's exposure bracket (the veil lane's request: one focus position, four-shot groups, two of each,
ISO 100, f/8; `photometric/ripple.py`) gives the same line on one scene:

| nominal shutter | if times are powers of two: periods of 120 Hz, sinc | line at 12.0-12.1 cycles | band median |
| --- | --- | --- | --- |
| 1/60 s | 1/64 s: 1.875, 0.065 | 0.26 % | 0.06 % |
| 1/15 s | 1/16 s: 7.5, 0.042 | 0.19 % | 0.02 % |
| 1/4 s | 30, 0 | 0.005 % (none) | 0.005 % |
| 1 s, 4 s | 120, 480, 0 | 0.002 % (none) | 0.001-0.003 % |

(1/250 s was too dark to read by row; 15 s reads 0.02 % with clipped rows.)

- The lamp carries a mains ripple: a line at 12.0-12.1 cycles per frame height appears only where the
  exposure is not a whole number of ripple periods, and its size follows the exposure's averaging (the
  sinc of the period count). A line at 1/60 and 1/15 s, which would be whole periods if the camera's
  times were the nominal ones, says they are **powers of two** (1/64 s, 1/16 s). With that, every tier
  gives the same ripple depth (line / (sqrt 2 x sinc), two members at independent phase):
  **1.5-2.3 % of the light on the December stacks, 2.8-3.2 % tonight.** DERIVED. A 100 Hz ripple (50 Hz
  mains) would leave almost nothing at 1/100 s (0.98 of a period) and thirty times more at 1/160 s; the
  two tiers differ by a factor of 2.8, as 120 Hz predicts (2.1), so the ripple is 120 Hz.
- **The electronic shutter reads the frame in about 101 ms** (12.1 cycles of a 120 Hz ripple over 6336
  rows; 16 microseconds a row). DERIVED. Survey 2 left the readout time unmeasured.
- For the ladder: rungs at 1/8, 1/4, 1/2, 1 s and longer are whole ripple periods and flat; 1/15, 1/30,
  1/60 and 1/125 s leave 0.04-0.07 of the ripple (0.1-0.2 % of row banding, 12 bands down the frame);
  1/100 s 0.15, 1/160 s 0.31, 1/200 s 0.52, 1/250 s 0.68 of it (0.2-2 %). Each member has its own phase,
  so an assembled short group carries it as a colour pattern between members. It lands only where the
  rung is used (clipped glints), and against the hand-over gate's +-3 % it is at most two thirds of the
  margin at 1/250 s and a tenth at 1/60 s. **No photometric row term is needed for the picture**; the free
  fix is at capture: prefer 1/8 s and longer for rungs, then the whole stops down to 1/125 s, and the
  third-stop times between and below only when a glint needs them. `STREHL_HIGHLIGHT_ROW_TERM` (A23/A24)
  is a displacement term and stays off; it does nothing for this.
- How this reading can be fooled: at 0.2-0.5 % the corpus stacks' whole-profile rms is scene, not
  ripple (members are a photosite apart and sway 0.1 px, and a row bin that holds a bright edge moves by
  that much: the 1 s base reads the same 0.19 % as the 1/10 s tier). Only the narrow line at 12 cycles is
  the ripple, which is why the spectrum and not the rms is reported.

## 4. Members inside a group, and the engine's member gains (MEASURED / VERIFIED)

- Members 2-4 against member 1 (the exposures of one group, 1.5-4 s apart), by the engine's own
  journalled gains: 0.18 % rms on the butterfly (largest 0.81 %), 0.30 % on the scarab (largest 2.5 %).
  By this lane's block sums, which read 0.05-0.1 % high (next bullet): 0.20-0.37 % on the corpus stacks,
  0.8-2.2 % rms tonight during the episode (largest 7.1 %), 0.2 % after it. The wander is as large between
  the exposures of a group as between groups, so a plane's level is that of one exposure, its first.
- The engine's own member gains (the group-check journal, `m.gains`, butterfly, 99 base groups) agree
  with an independent estimate (median of block ratios over the group's unclipped blocks) to
  **0.05 % rms** (mean +0.03 %): the assembly's normalisation inside a group is sound. VERIFIED.
  A first comparison against block sums over one fixed region read 0.16 % rms with a +0.19 % offset on
  the two members displaced by a row: that was the comparison's bias (a member is a photosite away, and
  blocks holding a bright edge change by that much), not the engine's.
- On the butterfly's highlight groups (1/10 and 1/100 s) the two disagree by 0.54 % rms: at 1/100 s the
  row banding of section 3 makes "the member's gain" depend on where in the frame it is read (the engine
  fits the central half). That is the size of the colour error between members in a fused glint at that
  shutter time.

## 5. The light itself (capture side)

- **Two states of the same lamp.** Quiet: 0.1-0.3 % rms between exposures (December 2-7 stacks, and
  tonight after 03:19). Disturbed: 1-2.6 % rms with dips of 4-8 % (tonight 01:46-03:19; the two
  close-focus stacks of December 9 sit between, 0.5-0.7 %). A warm-up rule does not separate them: the
  disturbed state lasted 100 minutes from switch-on and ended inside three. Survey 1's H34 (the lamp
  falls 8-11 % in the first minutes of a managed-power capture) is a separate, slow effect and stays
  worth a wait.
- **The signature is that of a source that follows its supply:** brighter means bluer (R/G -0.10, B/G
  +0.08 per unit of level, every series, correlation 0.93-0.97 on the dense stack), a 120 Hz ripple of
  1.5-3.2 %, an abrupt end, and the plug's own power reading moved between 165.9 and 170.5 W over the
  hour (the host's snapshots at the end of each run; about 168 W of load). ARGUED: the lamp's output
  follows the mains voltage, and another load on that supply was running until 03:19. Neither the heater
  nor the lens is the cause (section 2). What the load was is UNVERIFIED; the owner will know what runs
  after bedtime.
- **What the host can record for nothing.** The plug's power is already polled; writing its power (and
  voltage where the plug reports it) into `events.jsonl` with each `capture_buffered` would give every
  stack a lamp history at about 0.1 W in 168 W (0.06 %) for diagnosis and for a "light moved x % during
  this stack" line in the desktop. It is not a substitute for the measurement from the frames
  (section 2: 0.01-0.04 % of level, synchronous with the exposure by construction): the plug is read
  about once a second and its snapshots tonight could not be matched to exposures.
- **A regulated source is the real cure** for both terms (wander and ripple); the software correction of
  section 8 makes the picture indifferent to the first and the rung rule of section 3 to the second.
- **Sentinel groups** (host capability `sentinels`, off) revisit one focus position during a stack: they
  would measure the slow part of the lamp's drift directly, which the frames of a stack cannot separate
  from the through-focus trend (section 2).

## 6. What a plane's level does to the master (MEASURED on the engine)

**The clean experiment.** A scratch build of 3fa3a84c3 with one diagnostic switch
([photometric/group-gain-diagnostic.patch](photometric/group-gain-diagnostic.patch), 91 lines, not for
main, no branch: the lane does not commit; built from `git archive HEAD` in
`C:\strehl-scratch\frontier\photometric\eng`): `STREHL_AUDIT_GROUP_GAIN=<file>` divides every sample of a
named plane's assembled group by a factor, at the two places the members' inverse gains are applied (CPU
`measured_rows`, device `RawGroup::inv`; the highlight companion's group with it). Renders through
`photometric/render.py` (the protocol's driver and environment, GPU fold, render.lock held), butterfly f/8
(`stack-1796648455445-2293`, 99 planes).

- **Unset, the diagnostic build renders the stock bytes** (VERIFIED): master sha256 `3b5c42fe67c6...8a2b`,
  the census lane's and the hand-over round's hash for this stack.
- **Delta plant** (`mkgains.py delta`: planes 20, 35, 50, 65, 80 multiplied by 1.05; five of 99). The ratio
  of the planted master to the default one, green on 16 px cells, against each cell's depth
  (`photometric/kernel2.py`, `footprint.py`; depth from the default render's depth map):

| cells | a plane's own depth carries | local kernel: peak, width (FWHM), integral | share of every plane everywhere |
| --- | --- | --- | --- |
| all lit cells with a depth peak (138,941) | **7.7 %** of the plane's level | 0.065, 3.0 planes, 0.23 | 0.0119 a plane (a plain mean of 99: 0.0101) |
| smoothest third (by texture inside the cell) | 3.5 % | 0.024, broad, 0.07 | 0.0114 |
| most textured third | 15.0 % | 0.140, 3.0 planes, 0.50 | 0.0105 |

  Reading: **the picture's local level is mostly an average over many planes, not its in-focus plane's
  level.** A 5 % brighter plane raises the cells it is in focus on by 0.4 % (0.2 % on smooth cells, 0.75 %
  on textured ones) and every other cell by 0.06 %. Fine detail follows the plane more closely: at the
  planted depth band power rises x1.045 (1-2 px), x1.037 (2-6 px), x1.031 (6-20 px), back to 1.00 by 3.5
  planes away, that is +2.2 % of amplitude where the plane alone would give +5 %. The election barely
  moves: the depth map shifts by at most 0.05 plane toward the brighter plane (0.16 plane rms over the
  frame, noise included).
- Over the whole planted master: ratio - 1 has a median of +0.34 %, 99 % of lit cells under +1.7 %, 3.0 %
  of cells more than 1 % from the median and 0.21 % more than 2 % (largest +10.9 %, -5.9 %: single cells
  at silhouettes and glints, where coarse bands do select). In the developed photograph (the engine's
  sRGB result, green, 8-bit codes per cell): difference 0.11 codes rms, 99 % of cells within +-0.35,
  largest 2.3.
- Native crops (400 px, one display transform; default, planted, 20 x the ratio):
  `experiments/frontier-2026-12-10/pictures/photometric/bfly-delta-x3280-y1680-default-delta-ratio20.jpg` and
  `...-x3840-y3120-...`, each with 45-47 % of its cells at planted plane 35: the two masters cannot be
  told apart by eye; the amplified ratio shows the scales' own detail a few percent stronger and no band.

- **Lamp plant** (`mkgains.py lamp`: every plane multiplied by a first-order autoregressive series of 2.0 %
  rms, 9.8 % peak to peak, neighbour steps 2.4 % rms: tonight's lamp at this stack's cadence). The
  planted master over the default one, green on 16 px cells, 140,838 lit cells: **0.77 % rms** (robust
  0.71 %), 5-95 % of cells within -1.2..+1.1 %, 13.9 % of cells more than 1 % from the median, 2.0 % more
  than 2 %, 0.4 % more than 3 %; extremes -8.6 % and +11.2 % in single cells. It has two parts of equal
  size: a broad one (144 px means: 0.48 % rms, 1-99 % within +-1.0 %; whole regions such as the body
  against the wing sit 1 % apart, with fainter bands along depth) and a speckle at the scale of the
  texture (0.53 % rms). In the developed photograph: 0.28 codes rms, 99 % of cells within -0.8..+0.7
  codes, largest 2.3. Crops: `...\shared\photometric\bfly-lamp-x5760-y2160-default-lamp-ratio20.png`
  (native 400 px, the window with the largest broad range, 1.5 %) and
  `bfly-lamp-x4160-y1280-r4-default-lamp-ratio20.jpg` (a 1600 px region reduced 4x: orientation only):
  the masters cannot be told apart by eye; the 20x ratio shows the pattern.
- The two plants agree on the size: the master moves by **0.33 (delta) to 0.38 (lamp) of the series' rms**
  on this subject. The kernel's mean response (7.7 % at a plane's depth) understates it by a factor of
  three, because the response varies from cell to cell with the structure in the cell; the measured ratio
  is the number to use.

So the hypothesis (each region carries its plane's lamp level, steps of a few percent along depth) is
**refuted in size for the present fold**: the weights of its coarse bands and of the base are broad along
the plane axis (they select on evidence that changes slowly with focus; the engine's log still reports
them as selecting, mean selection 1.000 in the coarsest bands, and the ensemble gate averaged only 9.4 /
7.4 / 2.6 % of the three finest bands' coefficients), so a plane's level reaches the picture at about a
third of its size, as broad tone differences of under 1 % and a texture-scale speckle, not as steps. The
footprint is smooth at the coarse bands' scale or sits inside the texture; it cannot draw the thin arcs
the audit called fold seams (merge.md item 4), which therefore need another cause.

Sizes for real light (DERIVED by the measured ratio, linear in the series within the two plants):
December 2-7 stacks (wander 0.26-0.31 % rms): 0.1 % rms of tone, 0.04 codes. A textured subject shot
under tonight's lamp (1.3-1.8 % rms): 0.5-0.7 % rms, a quarter of an 8-bit code, 1 % between broad
regions. Below what can be seen, and within a factor of two to three of it in the worst cells.

The non-invasive test (`photometric/contour.py`: does an unmodified master's brightness follow the
measured series along depth, against 300 shuffled series) has no power at this size: on the default
butterfly master the placebo spread of the fitted transfer is +-2.2 to +-43 for assumed mixing widths of
1 to 8 planes, against an expected value under 1. The scene's own contrast hides it, which is the same
statement as "not visible".

The Python emulation of the fold on a crop that the lane's brief suggested was not built: the engine
itself, with planted and removed levels, answers the same question without an emulation's doubts.

## 7. Tonight's stack through the engine: the real lamp, removed (MEASURED)

The worst stack of the night, the first chunk of the dense f/8 stack (31 planes, 6 focus units apart,
1 s, ISO 100, four-shot; plane levels 2.4 % rms about their median with the slow part, 1.8 % rms of
wander, 9.1 % peak to peak, one step of 5.8 %; `C:\strehl-scratch\frontier\caps\stack-1796900092655-8919`,
a survey-kind capture, which the engine stacks without complaint). Rendered twice with the diagnostic
build under the desktop's settings: as shot, and with every plane divided by its measured level
(`mkgains.py flat`). The as-shot master over the equalised one, green on 16 px cells
(`photometric/footprint.py`):

| cells | ratio - 1, rms | 1-99 % | extremes | developed photograph, 8-bit codes |
| --- | --- | --- | --- | --- |
| with a depth peak (the in-focus strip of the head, 11,755) | **0.073 %** | -0.24..+0.25 % | -1.4 %, +0.5 % | 0.03 rms, largest 0.23 |
| all lit (190,102; most of the frame is out of this chunk's range) | 0.052 % | | | |

The real lamp at its worst moved this picture by seven parts in ten thousand: 0.03 of the series' rms,
ten times less than on the butterfly, because 88 % of this frame is out of the chunk's focal range (an
average of all 31 planes) and the in-focus strip is smooth cuticle. The product stack (expected 04:20, 52
planes through the product path with a rung) was not rendered by this lane: the lamp had gone quiet by
then (section 2), so it would show less still.

## 8. Specification: one level per plane, measured in the alignment pass and divided out at the gather

Prior art: survey 1's Q21 ("Per-plane flux gain ... measure a gain per plane in the alignment pass and
scale the noise with it"), R4 (a photodiode or reference patch) and H34 (lamp warm-up); SYNTHESIS fact
1254 (frames are not the same brightness; the bellows law); the estimator backend's two-pass
photometric normalisation. None was built for the pyramid path. This is the build specification for Q21
with the measurements above behind it.

**Where it stands.** With the present fold the picture gains almost nothing: a plane's level reaches
the master at a third of its size on a textured subject and a thirtieth on tonight's (sections 6 and 7),
under 1 % of tone in the worst case measured. It is specified because it costs nothing at render time,
because three things would make it matter at once (a fold that takes its coarse bands from the in-focus
planes, such as the fusion lane's estimator: a plane's level would then reach its own depth whole, and
a disturbed lamp would print 1-2 % of tone along depth; a flash, whose output varies from pop to pop; a
lamp episode worse than tonight's), and because the level record is also the instrument that tells the
owner the light moved during a stack. Priority: low on its own, a prerequisite for those three.

### 8.1 Model

Plane k's black-subtracted samples are `c_k` times what a constant lamp would have given: one positive
scalar per stacked frame. For a four-shot group it is the level of **member 1's exposure**, because the
assembly already refers members 2-4 to member 1 (section 1). Not per row (section 3: only below 1/100 s,
only in glints) and, in the first version, not per channel (the colour term is 0.09 of the level term
and exactly correlated with it; 8.6).

### 8.2 Measurement (no extra decode)

1. **Level record.** Where a stacked frame is decoded for alignment (the ladder's `on_frame` hook in
   `align_cmd.rs`, `measure_ladder_streaming_hooked`; and `strehl follow` during the capture, which
   decodes every plane's first member), reduce its alignment plane (green luma, black removed) to block
   means over 64 x 64 plane px (128 photosites; 74 x 49 blocks at 61 MP) and a clipped flag per block
   (a sample within 2 codes of the container top in the raw frame). One pass over 15 M samples on the
   decoder thread that has just spent about 180 ms decoding.
2. **Journal.** Keyed by the file's archive SHA-256 and a `LEVEL_VERSION`, floats stored as bits, beside
   the edge journal (`align-edge-journal.rs` is the model: a frame whose pairs all come from the journal
   is never decoded, so its level must come from the journal too). A stack whose journal predates the
   record gets one level pass (each stacked frame's first member decoded once, about 0.2 s a plane on
   four decoders) and is then journalled; say so in the banner.
3. **Series.** For consecutive stacked frames (stack order), `r_k` = median over blocks valid in both of
   `L_k / L_(k-1)`; valid = unclipped in both and above 30 DN (ISO 100 scale) in both. Fewer than 200
   valid blocks: the step is unmeasured, the chain restarts there and the banner counts it.
   `ln g_k = sum ln r_j`.
4. **Trend and factor.** `T` = a robust local line through `ln g` (Gaussian weights, sigma 8 planes,
   three reweightings at 2.5 robust sd); `c_k = exp(ln g_k - T_k)`, renormalised to a median of 1 (the
   stack's exposure is unchanged). A sustained lamp step becomes a ramp about 20 planes long in what is
   left; single-plane excursions and wander are removed whole. `|ln c_k|` over 0.2: the plane is left at
   1 and reported (a measurement failure is likelier than a 20 % lamp excursion).

Measured precision of step 3 on real stacks (split halves of the blocks): 0.002-0.04 % of level per
plane (section 2); a planted 3 % reads 3.00 %. (Section 2's tables use a running median over 15 planes
as the trend, which keeps a lamp step in the trend; the local line of step 4 does not: on the scarab it
reads a wander of 0.40 % rms where the running median reads 0.28 %. `mkgains.py smooth` is this trend.)

### 8.3 Application (no per-pixel work added)

`c_k` divides plane k's black-subtracted samples at the gather, folded into parameters the gather
already has:

- assembled groups: `inv[j] = 1 / (gain_j c_k)` at `align_cmd.rs` `measured_rows` (CPU) and
  `RawGroup::inv` in `merge_cmd.rs` (device; the shader multiplies every member's sample by its `inv`,
  `fold.wgsl:1253`). The diagnostic build of section 6 is exactly this change with the factor read from
  a file.
- a highlight companion: `Companion::ratio / c_k` and `variance_ratio / c_k`, so the blend against the
  base is unchanged in relative terms; the pin tests stay on raw codes.
- single frames (ordinary stacks, demoted groups): the same scalar where black is subtracted (CPU
  deinterleave; the device's `extract` / `mhc` `f` parameters).
- the noise model of that frame: `gain_dn_per_e / c_k` and `read_dn / c_k` (variance of `S / c` is
  `(g S + r^2) / c^2`; the device's `Kernel::Variance` already takes per-frame `nz.gain`, `nz.read_dn`),
  the highlight variance patch likewise. The gate floor's probe draws its noise at the frame's sigma and
  follows.
- per-frame ceilings (`fused_ceilings_by_frame`, the restore clip) divide by `c_k`; the hull is taken on
  the scaled samples.

Nothing downstream needs to know: site lift, green-pair lift, the glint layer, restoration (its half
stacks and reference frames are the scaled planes) and tone see a stack shot under a steadier lamp.

### 8.4 Switch and arms

`STREHL_PLANE_LEVEL` (declare in `scripts/check-defaults.py`, kind quality):
`off` (factor exactly 1: `inv` has the same bits, output bytes unchanged; VERIFIED for the diagnostic
hook, master 3b5c42fe...), `wander` (8.2), `flat` (`c_k = g_k / median`: the comparison arm that also
removes the slow trend), `placebo` (`1 / c_k`: must be worse), `plant:<file>` (multiply named planes by
given factors before measuring, for control A1). Default off until reviewed; then `wander`.
A later arm `geometric` (trend = the warp map's scale to a fitted power in [0, 2]; the butterflies fit
0.7-1.0, the bellows law's 2m/(1+m) at life size) would also remove slow lamp drift; it needs sentinel
groups or a regulated-lamp stack as its reference and is not specified here.

### 8.5 Controls and acceptance

| # | Control | Pass |
| --- | --- | --- |
| A1 | Plant: an AR(1) series of 2 % rms (step rms 2.4 %) multiplied onto the butterfly's planes (`plant:`, the series of section 6), switch `wander`; the master against the same stack's `wander` master without the plant, green on 16 px cells | ratio - 1 at most 0.05 % rms and 0.3 % at its largest over lit cells; with the switch off the same plant must read section 6's 0.77 % rms first (the control has to fail before it can pass) |
| A2 | Constant light: a stack with `flat` pre-applied by the plant arm (every plane at one level), switch `wander` | every `c_k` within 3e-4 of 1; master within 5e-4 of the unswitched one |
| A3 | Real light: tonight's dense f/8 chunk 1 (wander 1.8 % rms, a step of 5.8 %) with `flat` | the master moves against off by what section 7 measured with the diagnostic build (0.05-0.07 % rms, the same ratio map to 0.02 % rms); `wander` moves it by no more; native crops unchanged to the eye |
| A4 | Placebo `1 / c_k` on A3's stack | the ratio map against A3's corrected master doubles (the correction's sign and plane order are right) |
| A5 | Selection and noise: engine log's averaged shares per band, ground noise power in B1-B3, restoration cutoffs | within 0.5 % of off on a stack with 0.3 % wander |
| A6 | Off | master bytes equal to the build without the feature, GPU and CPU fold |
| A7 | Rule 51: wall time and `STREHL_FOLD_TRACE` on the 99-plane butterfly and a stack where every plane is corrected by over 1 %, GPU and CPU fold, host load recorded | fold time unchanged within run-to-run spread; first solve + at most 1 % (the block means); a journalled stack + 0 |

How the acceptance numbers can be fooled: a ratio of two masters hides anything the two share, so A1 and
A3 need the unplanted, constant-light reference of A2 and the crops; cell means of 16 px hide nothing at
the footprint's scale (64 px and up) but say nothing about fine detail, which A5 covers.

### 8.6 Cost, risks, what would falsify it

- **Cost.** Section 8.2 step 1 is the only per-pixel work and runs once per frame per stack lifetime on
  a decoder thread; the fold's critical path gains nothing. Memory: 3.6 k floats a frame.
- **Risk: a real through-focus flux change read as lamp.** Geometry gives one smooth trend (bellows:
  under 1.5 % end to end on the butterflies, exponent 0.7-1.0 against the solved scale) and the trend
  keeps it; a fast real change would need most blocks' flux to move between adjacent planes, which the
  median over blocks does not follow (a glint coming into focus moves a few blocks). Scarab, the glint
  subject: split-half precision 3.6e-4.
- **Risk: retaken or rebuilt planes** sit out of time order; the series is in stack order and each
  plane's own exposure is measured, so they need nothing special. A plane refused by alignment has no
  consumer.
- **Risk: stacks of under about 10 planes**: the trend is the median; nothing else changes.
- **Colour.** R/G falls 0.09-0.10 and B/G rises 0.08 per unit of level, correlation 0.95-0.97 on tonight's
  stack: a plane 5.8 % brighter is 1 % bluer in R/B. Three scalars per plane (the record would keep red
  and blue block means from the raw frame, since the alignment plane is green only) would remove it;
  left out of the first version, to be added if A3's crops show a colour band.
- **Falsified if** A1's planted series is not removed to A1's bounds; if A2 moves a constant-light master by
  more than the lamp moves a real one (then the estimator's noise is the larger term and the switch
  should stay off for steady lamps); or if a regulated lamp arrives and the corpus wander falls under
  0.05 % rms (then the feature is insurance, not a gain).

## 9. Not settled, requests, files

Not settled:

- **What disturbed the light until 03:19**, and so whether it will recur. The December 9 stacks (0.5-0.7 %)
  suggest it does. The root runs the later lamp series (`lamp-series-2`, `-3`) and reports whether the
  03:19 quiet holds; a stack shot while the plug's power is logged per exposure would tell the cause.
- **The slow part.** Level changes slower than about 15 planes (the scarab's 3 % step at planes 94-101
  that stays, its 6.5 % slow range) cannot be divided between the lamp and the through-focus trend from
  a stack's frames; the bellows law explains about 1 % on the butterflies (fitted power 0.7-1.0 against
  the solved scale). Sentinel groups would settle it.
- **A smooth glossy surface in focus.** The butterfly is all texture and tonight's dense chunk is mostly
  out of range; the pronotum of the present subject (smooth, bright, sloping in depth) was outside the
  dense stacks. The delta plant's smoothest third of cells carries the least (3.5 % at a plane's depth),
  which argues it is the safest case, not the worst; not measured on such a subject.
- **The colour term** was measured in the frames (section 2) and not followed into a master.
- No independent review. The reviewer should re-choose the estimator's blocks and trend, repeat the
  delta plant on a second subject (the green scarab's glints), and check the diagnostic hook on the CPU
  fold (every render here used the device fold).

Rig requests: none. (A note for the owner rather than a request: something was loading or disturbing
the lamp's supply from before 01:46 until 03:19.)

Shared resource note for the root: eight lanes shared `render.lock` by polling; a lane polling every
20 ms with two waiters took most rounds, and this lane's last two renders waited 35 minutes until it
polled as fast. A queue (a numbered ticket file per waiter) would be fairer than a race.

Files: `photometric/flux.py` (block means per group), `series.py` (the level series and its controls),
`tonight.py` (repeated-frame captures), `rows.py` and `ripple.py` (the ripple line), `merge_npz.py`
(chunked stacks), `mkgains.py` (factor files: equalise, flat, smooth, lamp, delta), `render.py` (the
protocol's driver with this lane's paths), `footprint.py`, `kernel2.py`, `contour.py`, `crops.py`,
`group-gain-diagnostic.patch`; `photometric/results/` (every series, the footprints, the kernel, the
planted series). Diagnostic build: `strehl-audit.exe` sha256 `5cadc7b2f2e21137...`. Renders: `bfly-audit-none`
(`3b5c42fe...`), `bfly-delta`, `bfly-lamp`, `dense1-none`, `dense1-flat` (hashes and wall times in
`photometric/results/render-hashes.txt`).

Deleted and kept (2026-12-10, about 04:05): everything under `C:\strehl-scratch\frontier\photometric\`
is deleted (the diagnostic build `eng` with its `target` and `bin\strehl-audit.exe`, the five renders and
their masters, the decode cache, the factor files, the block-mean `.npz` files of every series; about
7 GB), and no process of this lane is running. Kept: the eleven crops and ratio maps in
`experiments/frontier-2026-12-10/pictures/photometric/`, and in the repository the scripts, the patch
`photometric/group-gain-diagnostic.patch` (rebuilds the diagnostic engine from 3fa3a84c3) and
`photometric/results/`. The block means are rebuilt by `flux.py` from the captures, the factor files by
`mkgains.py` (their series are in `results/gains/`).
