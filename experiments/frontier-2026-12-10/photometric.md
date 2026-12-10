# Frontier 2026-12-10, photometric lane: the lamp's wander from plane to plane

Ledger row `frontier-photometric-2026-12-10` (allocated by the root when the lane was added). Owned
paths: this file and [photometric/](photometric/). Status: **in progress** (author-run, no independent
review). Scratch `C:\strehl-scratch\frontier\photometric\`, crops `C:\strehl-scratch\frontier\shared\photometric\`.

## Question

The lamp's output is not constant (root, [exposure.md](exposure.md) section 1). The default pyramid merge
applies no per-frame gain. What does plane-to-plane brightness wander do to the finished picture, and what
is the right correction?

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
is 1 % brighter R/G is 0.09-0.25 % lower and B/G 0.02-0.09 % higher (tonight's repeats: R/G -0.09 to -0.10,
B/G +0.07 to +0.09, in all thirteen series). The light gets bluer as it gets brighter. A gain per plane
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
01:50:24, and on since. Tonight's light wanders 1-2.6 % rms and 4-10 % peak to peak within a minute,
five to eight times what the December 2-7 stacks show, and it does not settle between 10 and 45 minutes
after switch-on; the house heater is not the cause (off at 02:30:10, the next four series are no
quieter). It is slow against one exposure (lag-1 0.6-0.9 at a 1.5-4 s cadence, dips of 4-5 % lasting 5 s
in the 120 s series), so a plane is typically 1-3 % from the next. What changed since December 7 (lamp
setting, lamp, supply) is UNVERIFIED.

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

- The lamp carries a mains ripple: a line at 12.0-12.1 cycles per frame height appears only where the
  exposure is not a whole number of ripple periods. Its size follows the exposure's averaging
  (sinc of the period count: 0.156 at 1/100 s, 0.30 at 1/160 s), which puts the ripple's depth at about
  **1.5-2.3 % of the light** (line / (sqrt 2 x sinc), two members at independent phase). DERIVED from
  the two short tiers; the faint 0.03 % line tonight at 1/10 s and 0.4 s is what 11.9 and 47.6 periods
  leave if the camera's nominal times are powers of two (ARGUED).
- **The electronic shutter reads the frame in about 101 ms** (12.1 cycles of a 120 Hz ripple over 6336
  rows; 16 microseconds a row). DERIVED; it assumes the ripple is twice a 60 Hz supply. Survey 2 left
  the readout time unmeasured.
- For the ladder: a rung at 1/8 s or longer is flat to 0.05 %; 1/15 to 1/60 s leave at most 0.15 %;
  1/100, 1/160, 1/200 and 1/250 s print 0.2-1.5 % of row banding (12 bands down the frame), a different
  phase in each member, so an assembled short group carries it as a colour pattern between members.
  It lands only where the rung is used (clipped glints) and inside the hand-over gate's +-3 % it is at
  most a third of the margin. **No photometric row term is needed for the picture**; the free fix is at
  capture: prefer rung shutters that are whole ripple periods (1/60, 1/30, 1/15, 1/8 s and slower) and
  go below 1/125 s only when a glint needs it. `STREHL_HIGHLIGHT_ROW_TERM` (A23/A24) is a displacement
  term and stays off; it does nothing for this.
- How this reading can be fooled: at 0.2-0.5 % the corpus stacks' whole-profile rms is scene, not
  ripple (members are a photosite apart and sway 0.1 px, and a row bin that holds a bright edge moves by
  that much: the 1 s base reads the same 0.19 % as the 1/10 s tier). Only the narrow line at 12 cycles is
  the ripple, which is why the spectrum and not the rms is reported.

## 4. Members inside a group, and the engine's member gains (MEASURED / VERIFIED)

- Members 2-4 against member 1 (the exposures of one group, 1.5-4 s apart): 0.20-0.37 % rms on the corpus
  stacks (largest 0.5-2.6 %), 0.6-2.2 % rms tonight (largest 7.1 %). The wander is as large between the
  exposures of a group as between groups, so a plane's level is that of one exposure, its first.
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

- **A warm-up rule does not fix tonight's wander.** It is as large 45 minutes after switch-on (heater off,
  house asleep) as after 10; survey 1's H34 (the lamp falls 8-11 % in the first minutes of a
  managed-power capture) is a separate, slow effect and stays worth a wait. UNVERIFIED what the December
  2-7 stacks had that tonight lacks: their plane-to-plane wander is five to eight times smaller with the
  same nominal lamp.
- **The signature is that of a source that follows its supply:** brighter means bluer (R/G -0.10, B/G
  +0.08 per unit of level, every series), a 120 Hz ripple of 1.5-2.3 %, and the plug's own power reading
  moved between 165.9 and 170.5 W over the hour (the host's snapshots at the end of each run, about
  168 W load). ARGUED: a lamp on an unregulated or phase-cut supply; an aperture that re-stops for each
  exposure would not change colour and would not be correlated from one exposure to the next (lag-1
  0.6-0.9 here). The f/5.6 dense stack (lens wide open, no iris) settles it: see section 7.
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
