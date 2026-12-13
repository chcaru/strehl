# Strehl image-quality frontier: before the fold

Part of [the image-quality frontier plan](../2026-12-image-quality-frontier.md) (2026-12-10). Nothing
here is implemented. Evidence labels: MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED.

**Status on 2026-12-13** (the plan's sections 14.4 and 14.5; records in
[experiments/frontier-impl-2026-12-10/](../../../experiments/frontier-impl-2026-12-10/README.md)):
- P4: the default gate measures every group from its own windows first, on since the owner's yes of
  2026-12-12 (`STREHL_PIXEL_SHIFT_OFFSETS=witness` gives the gate of before; `gate-windows.md`; plan 14.4,
  rows 30 and 31). The exact assembly is built and off (`STREHL_PIXEL_SHIFT_ASSEMBLY=exact`; `p4b.md`).
- P6: built, off (`STREHL_FILLED_SITES=noise`; `p6.md`).
- P1: prototyped behind a switch, not merged (`matched-fusion.md`).
- P2, P3, P5: not started.

## 3. Before the fold

Each plane reaches the fold as its frames were recorded: at the level the lamp gave that exposure, with
every photosite trusted alike under one noise model, the four shots of a group set on each other by
measured offsets with a first-order correction, and resampled onto the stack's geometry by a Catmull-Rom
gather. Nothing between the decoder and the fold looks for a sample that is wrong in one frame only, or
for a site that is noisier than its neighbours. This section changes four things: one level per plane,
measured in the alignment pass and divided out at the gather (P1); single-frame photosite hits rejected
and noisy sites given their own variance (P2); a fourth-order gather on prefiltered planes (P3); and the
placement of a group's four shots on each other (P4). P1 and P2 are small in today's pictures and are
specified because later items lean on them; P3 and P4 concern how much of each plane's finest detail the
fold is handed. Records: [photometric.md](../../../experiments/frontier-2026-12-10/photometric.md),
[census.md](../../../experiments/frontier-2026-12-10/census.md),
[veil.md](../../../experiments/frontier-2026-12-10/veil.md),
[resample.md](../../../experiments/frontier-2026-12-10/resample.md).

### P1. One level per plane, measured in the alignment pass and divided out at the gather

Lane label: photometric section 8, the build specification for survey 1's Q21. Record:
[photometric.md](../../../experiments/frontier-2026-12-10/photometric.md). Priority: low on its own, a
prerequisite for F2 and for a flash.

**What the owner will see.** With today's fold, nothing in the picture: the corrected and the
uncorrected master cannot be told apart by eye. What appears is a line in the stack's banner that says
how far the light moved during the capture. The gain comes later: a matched fold (F2) and a flash both
want planes at one level, and a fold that took its tone from the in-focus planes would print the light's
wander as tone that follows depth.

**Mechanism.**

1. *The light is not constant.* Each exposure records the scene times the lamp's level during that
   exposure. On most stacks the level holds 0.1 to 0.3 % rms between planes; twice tonight it was
   unsettled at 1 to 2.6 % (Evidence, tonight's light), and what unsettles it is not established. The
   model is one positive scalar per stacked frame: plane k's black-subtracted samples are `c_k` times
   what a constant lamp would have given.
2. *Inside a four-shot group the engine already equalises* (VERIFIED by reading, `3fa3a84c3`).
   `strehl_core::pixel_shift::Fit::gain` is each member's flux over member 1's (`pixel-shift.rs:244`,
   fitted at `:596`). The assembly multiplies every member's black-subtracted samples by `1 / gain`
   (CPU gather `align_cmd.rs:4549` `inv`, device `merge_cmd.rs:7111` `RawGroup::inv`, shader
   `fold.wgsl:1253`). Member 1's gain is 1 by definition, so an assembled plane carries the lamp level
   of its first member's exposure. Groups rebuilt from measured positions (N11) are normalised the
   same way (`measured-assembly.rs`).
3. *Between planes nothing is equalised.* The pyramid path prints "not applied : photometric gain"
   (`merge_cmd.rs:10619`). The estimator backend has a two-pass term (`--photometric`,
   `PhotometricMap::from_flux`, `merge_cmd.rs:3921-4252`) that the pyramid backend refuses ("fitting it
   needs every frame's flux before the first frame is folded").
4. *Highlight fusion fits its own ratio per plane* (companion against its base), so a companion
   follows its base's level whatever the lamp did between the two.
5. *Why the picture barely carries it.* The weights of the fold's coarse bands and of its base are
   broad along the plane axis, so the local level of the picture is mostly an average over many
   planes, not the level of the plane that is in focus there.

**Evidence.**

The root's hypothesis at the start of the round was that each region of the picture carries its own
plane's lamp level, so a wandering lamp prints steps of a few percent along depth. **It is refuted in
size for the present fold.** The lane planted and removed plane levels in the real engine and read the
result in the master.

*The level series of real stacks* (MEASURED, photometric.md section 2; `photometric/flux.py`,
`series.py`; 128 x 128-photosite block means, the level of each plane's member 1, wander = the series
over a 15-plane running median, minus one):

| Stack (date) | Planes, cadence | Wander rms | Peak to peak | Largest step between neighbours |
| --- | --- | --- | --- | --- |
| green scarab f/5.6, 2.5 s (12-02) | 182, 17.4 s | 0.28 % | 2.5 % | 2.05 % |
| butterfly f/5.6, 0.5 s (12-06) | 99, 12.1 s | 0.31 % | 2.2 % | 0.89 % |
| butterfly f/8, 1 s (12-07) | 99, 11.5 s | 0.26 % | 1.7 % | 1.04 % |
| M1 PLA and razor f/8, 0.5 s (12-09 night) | 31, 9.4 s | 0.74 % | 3.1 % | 1.48 % |
| overexposed PLA f/8, 1.6 s ISO 800 (12-09) | 16, 20 s | 0.46 % | 1.9 % | 1.52 % |
| tonight, scarab head, dense f/8, 1 s (four chunks joined) | 121, 7.1 s | 1.34 % | 9.8 % | 5.78 % |
| tonight, scarab head, dense f/5.6, 0.5 s (first chunk) | 33, 5.2 s | 1.28 % | 6.1 % | 4.59 % |

Controls of the estimator, run first: the series from two disjoint checkerboard halves of the blocks
agree to 0.9e-4 (butterfly), 1.1e-4 (M1) and 3.6e-4 (scarab) rms; a planted 1.03 on one group reads
1.0300; G1 against G2 reads no wander (0.8e-4 to 4.8e-4 rms). How it can be fooled: defocus moves light
between blocks, which a fixed-region sum reads as a slow trend (butterfly end to end: +1.1 % by the
median of block ratios, +5.8 % by the fixed region); the fast part agrees between three estimators to
1e-4.

*Tonight's light* (MEASURED: photometric.md section 2, "Tonight's lamp"; the root's series of identical
frames, [exposure.md](../../../experiments/frontier-2026-12-10/exposure.md) section 1): 0.9 to 1.8 % rms
between planes, with steps to 5.8 %, until 03:19, then quiet. By dense chunk: f/8 chunks 1 to 4
(02:54-03:09) 1.82, 1.41, 1.14, 0.91 % rms; f/5.6 chunks 1 to 3 (03:09-03:19) 1.28, 1.62, 0.91 %; f/5.6
chunk 4 (03:19) 0.21 %; f/7.1 chunks 1 to 4 0.27, 0.21, 0.18, 0.14 %; the quarter-exposure f/8 chunks
0.11 to 0.14 %. The quiet level is that of the December 2-7 stacks (0.26 to 0.31 % rms).

**The lamp was unsettled twice tonight, and the time since switch-on does not predict it.** The figures
are the root's series of 60 identical frames over 120 s (exposure.md section 1) and the lane's level
series; the reading is corrected by [the independent
review](../../../experiments/frontier-2026-12-10/review.md), claim 5, which re-derived the five series
figures exactly.

- *The first period* ran at 1 to 2.6 % rms from at least 01:46 to 03:19. It was already present nine
  minutes after the lamp was lit from cold at 01:37 and before any off-on cycle, it read 1.9 % rms 25
  minutes after the re-light at 01:51, and it ended between two consecutive chunks, within three
  minutes. Its cause is not established. The lane ARGUED a disturbance on the lamp's supply, which
  fits the abrupt end and is UNVERIFIED; a warm-up does not fit an end that sudden.
- *The second period* began at the instant of an off-on cycle of 1.8 minutes at 04:30 with nothing else
  changed: 0.10 % rms at 04:15 after 2.4 hours on, then 1.7 % rms with steps to 6 % in the series that
  started one second after the re-light, and 0.24 % rms 7.5 minutes later. With the lamp left on after
  that: 0.18 % at 25 minutes and 0.13 % at 40 minutes (a later series at 60 minutes was taken and is
  in exposure.md). It is one event.
- *The same time after a switch-on gave two answers.* Twenty-five minutes after the 01:51 re-light the
  lamp read 1.9 %; 25 minutes after the 04:30 re-light it read 0.18 %. The round's earlier statement
  that the wander follows switching the lamp on is OVERSTATED (review, claim 5).
- *Managed power does not put a stack inside such a period.* It lights the lamp from cold at the start
  of each capture, and the December 2 to 7 stacks in the table, shot that way, wander 0.26 to 0.31 %
  rms, the lamp's quiet level. The round's earlier statement to the contrary is NOT SUPPORTED by the
  round's own numbers (review, claim 5).
- It is not the house heater (off at 02:30:10; the first period runs 49 minutes past it, and the second
  began with the heater still off) and not the lens aperture (the f/5.6 chunks, wide open, wander as
  the f/8 stack does). Not excluded for the small difference between 0.18 to 0.24 % and 0.10 %: the
  furnace ran on the same house supply before both later series (review).

What is supported: one off-on cycle inside a session cost minutes of 1.7 %; a steady level cannot be
assumed from a warm-up time and has to be measured before or during a stack; each plane's level is
worth recording in either case. Consequence for the other lanes: the dense f/8 stack and three quarters
of the f/5.6 stack were shot inside the first period, f/7.1 and the quarter-exposure stack after it.

*The engine experiment* (MEASURED on a diagnostic build, section 6). A scratch build of `3fa3a84c3`
with one switch (`photometric/group-gain-diagnostic.patch`, 91 lines, not on main):
`STREHL_AUDIT_GROUP_GAIN=<file>` divides every sample of a named plane's assembled group by a factor,
at the two places the members' inverse gains are applied (CPU `measured_rows`, device `RawGroup::inv`;
the highlight companion's group with it). Unset, it renders the stock bytes (VERIFIED: master sha256
`3b5c42fe67c6...8a2b`, the hash other lanes hold for this stack). Butterfly f/8
(`stack-1796648455445-2293`, 99 planes), GPU fold, desktop settings.

- Delta plant (planes 20, 35, 50, 65, 80 multiplied by 1.05), ratio of the planted master to the
  default, green on 16 px cells against each cell's depth:

  | Cells | A plane's own depth carries | Local kernel: peak, width, integral | Share of every plane everywhere |
  | --- | --- | --- | --- |
  | all lit cells with a depth peak (138,941) | 7.7 % of the plane's level | 0.065, 3.0 planes, 0.23 | 0.0119 a plane (plain mean of 99: 0.0101) |
  | smoothest third | 3.5 % | 0.024, broad, 0.07 | 0.0114 |
  | most textured third | 15.0 % | 0.140, 3.0 planes, 0.50 | 0.0105 |

  A 5 % brighter plane raises the cells it is in focus on by 0.4 % (0.2 % on smooth cells, 0.75 % on
  textured ones) and every other cell by 0.06 %. Fine detail follows the plane more closely: at the
  planted depth band power rises x1.045 (1-2 px), x1.037 (2-6 px), x1.031 (6-20 px), back to 1.00 by
  3.5 planes away: +2.2 % of amplitude where the plane alone would give +5 %. The depth map shifts by
  at most 0.05 plane toward the brighter plane. Over the whole master: median +0.34 %, 99 % of lit
  cells under +1.7 %, 0.21 % of cells more than 2 % from the median (largest +10.9 %, -5.9 %, single
  cells at silhouettes and glints). In the developed photograph: 0.11 codes rms of 8 bits, 99 % of
  cells within +-0.35, largest 2.3.
- Lamp plant (every plane multiplied by a first-order autoregressive series of 2.0 % rms, 9.8 % peak
  to peak, neighbour steps 2.4 % rms: tonight's lamp at this stack's cadence), 140,838 lit cells:
  **0.77 % rms** (robust 0.71 %), 5-95 % of cells within -1.2..+1.1 %, 13.9 % of cells more than 1 %
  from the median, 2.0 % more than 2 %, 0.4 % more than 3 %, extremes -8.6 % and +11.2 % in single
  cells. Two parts of equal size: a broad one (144 px means 0.48 % rms; whole regions such as the body
  against the wing sit 1 % apart, with fainter bands along depth) and a speckle at the scale of the
  texture (0.53 % rms). In the developed photograph: 0.28 codes rms, 99 % of cells within -0.8..+0.7,
  largest 2.3.
- The two plants agree: the master moves by **0.33 (delta) to 0.38 (lamp) of the series' rms** on this
  subject. About a third, as broad tone differences under 1 % and a texture-scale speckle, never as a
  step. Native 400 px crops (default, planted, 20 x the ratio; `bfly-delta-x3280-y1680-...` and
  `bfly-lamp-x5760-y2160-...`, named in photometric.md section 6): the masters cannot be told apart by
  eye.
- The footprint is smooth at the coarse bands' scale or sits inside the texture. It cannot draw the
  thin arcs the audit called fold seams (merge.md item 4), which need another cause.

*Tonight's worst stack through the engine* (MEASURED, section 7): the first chunk of the dense f/8
stack (31 planes, levels 2.4 % rms about their median with the slow part, 1.8 % rms of wander, 9.1 %
peak to peak, one step of 5.8 %), rendered as shot and with every plane divided by its measured level.
The as-shot master over the equalised one: **0.073 % rms** on the 11,755 cells with a depth peak (1-99 %
within -0.24..+0.25 %, extremes -1.4 % and +0.5 %), 0.052 % over all 190,102 lit cells; 0.03 codes rms
in the developed photograph, largest 0.23. That is 0.03 of the series' rms, a thirtieth: 88 % of that
frame is out of the chunk's focal range and the in-focus strip is smooth cuticle.

*Sizes for real light* (DERIVED from the measured ratio): the December 2-7 stacks, 0.1 % rms of tone
and 0.04 codes; a textured subject under tonight's lamp (1.3 to 1.8 % rms), 0.5 to 0.7 % rms, a quarter
of an 8-bit code, 1 % between broad regions. Below what can be seen, and within a factor of two to
three of it in the worst cells.

*Members inside a group* (section 4): the engine's journalled member gains agree with an independent
estimate (median of block ratios over the group's unclipped blocks; butterfly, 99 base groups) to
**0.05 % rms** (mean +0.03 %). VERIFIED: the normalisation inside a group is sound. The wander is as
large between the exposures of one group as between groups (members 2-4 over member 1: 0.18 % rms on
the butterfly by the engine's gains, 0.8 to 2.2 % rms tonight during the unsettled period), so a
plane's level is that of one exposure, its first.

*Colour moves with the level* (MEASURED, every stack, one sign): when the lamp is 1 % brighter R/G is
0.09 to 0.25 % lower and B/G 0.02 to 0.09 % higher. A 3 % level step carries 0.5 % of red-to-blue
balance.

*What is argued, not measured.* That a fold which takes its coarse bands from the in-focus planes
would carry a plane's level to its own depth whole, and print 1 to 2 % of tone along depth under a
disturbed lamp, is the lane's argument (ARGUED). No such fold was run with planted levels, and F2 as
finally specified is not such a fold: it changes the two finest levels only (Depends on). That a
flash varies from pop to pop in the same way is ARGUED; no flash was measured. The correction as
specified below (measured in the alignment pass, journalled, with a trend) is not built: what ran in
the engine is a divide by factors read from a file. A non-invasive test on an unmodified master
(`photometric/contour.py`, 300 shuffled series) has no power at this size.

Not measured: a smooth glossy surface in focus (the pronotum was outside the dense stacks; the delta
plant's smoothest third carries the least, which argues it is the safest case); the colour term in a
master; the diagnostic hook on the CPU fold (every render used the device fold); a second subject for
the delta plant.

**Specification.**

Not implemented. Everything below is a proposal behind a default-off switch.

1. *Model* (lane 8.1). One positive scalar `c_k` per stacked frame. For a four-shot group it is the
   level of member 1's exposure, because the assembly already refers members 2-4 to member 1. Not per
   row (photometric.md section 3, carried in C5: only below 1/100 s, only in glints). Not per channel in
   the first version (the colour term is 0.09 of the level term and exactly correlated with it).
2. *Level record* (lane 8.2, no extra decode). Where a stacked frame is decoded for alignment (the
   ladder's `on_frame` hook in `align_cmd.rs`, `measure_ladder_streaming_hooked`; and `strehl follow`
   during the capture, which decodes every plane's first member), reduce its alignment plane (green
   luma, black removed) to block means over 64 x 64 plane px (128 photosites; 74 x 49 blocks at 61 MP)
   and a clipped flag per block (a sample within 2 codes of the container top in the raw frame). One
   pass over 15 M samples on the decoder thread that has just spent about 180 ms decoding.
3. *Journal.* Keyed by the file's archive SHA-256 and a `LEVEL_VERSION`, floats stored as bits, beside
   the edge journal (`align-edge-journal.rs` is the model: a frame whose pairs all come from the
   journal is never decoded, so its level must come from the journal too). A stack whose journal
   predates the record gets one level pass (each stacked frame's first member decoded once, about
   0.2 s a plane on four decoders) and is then journalled; the banner says so.
4. *Series.* For consecutive stacked frames in stack order, `r_k` = the median over blocks valid in
   both of `L_k / L_(k-1)`. Valid: unclipped in both and above 30 DN (ISO 100 scale) in both. Fewer
   than 200 valid blocks: the step is unmeasured, the chain restarts there and the banner counts it.
   `ln g_k = sum ln r_j`.
5. *Trend and factor.* `T` = a robust local line through `ln g` (Gaussian weights, sigma 8 planes,
   three reweightings at 2.5 robust sd). `c_k = exp(ln g_k - T_k)`, renormalised to a median of 1, so
   the stack's exposure is unchanged. A sustained lamp step becomes a ramp about 20 planes long in
   what is left; single-plane excursions and wander are removed whole. `|ln c_k|` over 0.2: the plane
   is left at 1 and reported (a measurement failure is likelier than a 20 % lamp excursion).
6. *Application* (lane 8.3, no per-pixel work added). `c_k` divides plane k's black-subtracted samples
   at the gather, folded into parameters the gather already has:
   - assembled groups: `inv[j] = 1 / (gain_j c_k)` at `align_cmd.rs` `measured_rows` (CPU) and
     `RawGroup::inv` in `merge_cmd.rs` (device; the shader multiplies every member's sample by its
     `inv`, `fold.wgsl:1253`). The diagnostic build is exactly this change with the factor read from a
     file.
   - a highlight companion: `Companion::ratio / c_k` and `variance_ratio / c_k`, so the blend against
     the base is unchanged in relative terms; the pin tests stay on raw codes.
   - single frames (ordinary stacks, demoted groups): the same scalar where black is subtracted (CPU
     deinterleave; the device's `extract` / `mhc` `f` parameters).
   - the noise model of that frame: `gain_dn_per_e / c_k` and `read_dn / c_k` (the variance of `S / c`
     is `(g S + r^2) / c^2`; the device's `Kernel::Variance` already takes per-frame `nz.gain`,
     `nz.read_dn`), the highlight variance patch likewise. The gate floor's probe draws its noise at
     the frame's sigma and follows.
   - per-frame ceilings (`fused_ceilings_by_frame`, the restore clip) divide by `c_k`; the hull is
     taken on the scaled samples.

   Nothing downstream needs to know: site lift, green-pair lift, the glint layer, restoration (its
   half stacks and reference frames are the scaled planes) and tone see a stack shot under a steadier
   lamp.
7. *Switch and arms* (lane 8.4). `STREHL_PLANE_LEVEL`, declared in `scripts/check-defaults.py`, kind
   quality:

   | Value | Meaning |
   | --- | --- |
   | `off` (default) | factor exactly 1: `inv` has the same bits, output bytes unchanged |
   | `wander` | steps 2 to 6: the candidate |
   | `flat` | `c_k = g_k / median`: the comparison arm that also removes the slow trend |
   | `placebo` | `1 / c_k`: must be worse |
   | `plant:<file>` | multiply named planes by given factors before measuring (control A1) |

   Default off until reviewed, then `wander`.
8. *The banner.* The level record is also the instrument that tells the owner the light moved during
   a stack: report the wander's rms, the largest step and the count of unmeasured steps.
9. *Not specified here.* An arm `geometric` (trend = the warp map's scale to a fitted power in [0, 2];
   the butterflies fit 0.7 to 1.0, the bellows law's 2m/(1+m) at life size) would also remove slow lamp
   drift. It needs sentinel groups or a regulated-lamp stack as its reference. Sentinel groups (host
   capability `sentinels`, off) revisit one focus position during a stack and would measure the slow
   part of the lamp's drift directly; the lane names them and gives no design.
10. *Open in the specification (flagged by this document).* (a) Section 2's tables use a running
    median over 15 planes as the trend; step 5 uses a local line of sigma 8 planes. They differ: on the
    scarab the local line reads a wander of 0.40 % rms where the running median reads 0.28 %, and a
    lamp step stays in the running median's trend but not in the local line's. Acceptance numbers
    below are stated against step 5. (b) `off` is VERIFIED byte-identical for the diagnostic hook on
    the device fold only; the CPU path of the hook was not rendered. (c) Step 2 measures the frame the
    alignment pass decodes; for a four-shot group that must be member 1, the member the assembly
    refers the others to. The lane states this for `strehl follow` and for the catch-up pass, not for
    the ladder's hook. (d) Rebuilt groups (N11) and demoted groups: which exposure's level a rebuilt
    plane carries is not stated beyond "each plane's own exposure is measured".

**Acceptance.**

Controls first. The numbered controls are the lane's (8.5).

| # | Control | Pass |
| --- | --- | --- |
| A1 | Plant: an AR(1) series of 2 % rms (step rms 2.4 %) multiplied onto the butterfly's planes (`plant:`), switch `wander`; the master against the same stack's `wander` master without the plant, green on 16 px cells | ratio - 1 at most 0.05 % rms and 0.3 % at its largest over lit cells. With the switch off the same plant must first read 0.77 % rms: the control has to fail before it can pass |
| A2 | Constant light: a stack with `flat` pre-applied by the plant arm, switch `wander` | every `c_k` within 3e-4 of 1; master within 5e-4 of the unswitched one |
| A3 | Real light: a stack shot inside the lamp's unsettled period, arm `flat`. The lane's reference was tonight's dense f/8 chunk 1 (31 planes, wander 1.8 % rms, a step of 5.8 %), deleted with the round's test captures. Capture it again: straight after an off-on cycle of the lamp (the one condition that unsettled it on demand, once, for under 7.5 minutes), `python rig/fr.py dense <tag> <start> <end> 6 800 100 1.0` over the in-focus depth of a subject at close focus (tonight 56140 to 56860; f/8, 1 s, ISO 100, step 6, four-shot, no ladder; commands in rig.md), and keep the first chunk whose level series wanders at least 1 % rms. Render it also with the diagnostic patch (kept in `photometric/`) and `mkgains.py flat` as the reference | the master moves against off by the size the diagnostic build measured on such a frame (0.03 of the series' rms where most of the frame is out of the chunk's range, 0.05 to 0.07 % rms tonight; up to a third on an all-texture subject) and gives the diagnostic build's ratio map to 0.02 % rms; `wander` moves it by no more; native crops unchanged to the eye |
| A4 | Placebo `1 / c_k` on A3's stack | the ratio map against A3's corrected master doubles |
| A5 | Selection and noise: the engine log's averaged shares per band, ground noise power in B1-B3, restoration cutoffs | within 0.5 % of off on a stack with 0.3 % wander |
| A6 | Off | master bytes equal to the build without the feature, GPU and CPU fold |
| A7 | Rule 51: wall time and `STREHL_FOLD_TRACE` on the 99-plane butterfly and on a stack where every plane is corrected by over 1 %, GPU and CPU fold, host load recorded | fold time unchanged within run-to-run spread; first solve at most +1 % (the block means); a journalled stack +0 |

**Correction to control A1 (2026-12-11, lane `matched-fusion`,
[matched-fusion.md](../../../experiments/frontier-impl-2026-12-10/matched-fusion.md), "Conclusion",
correction 6).** A1 cannot pass with `wander` as specified: its sigma-8 trend keeps the slow part of an
AR(1) series by design. Run A1 with `flat` (2 % rms removed to at most 0.05 % rms), and for `wander`
plant a series already detrended by step 5's line. P1 itself works on both folds behind
`STREHL_PLANE_LEVEL`, off byte-identical (VERIFIED by the review).

How these can be fooled (lane): a ratio of two masters hides anything the two share, so A1 and A3 need
the constant-light reference of A2 and the crops. Cell means of 16 px hide nothing at the footprint's
scale (64 px and up) but say nothing about fine detail, which A5 covers. A3's first reference was a
test capture and is gone; the recapture in its row stands in for it, and A1's plant needs no capture.

**Cost.** Step 2 is the only per-pixel work and runs once per frame per stack lifetime on a decoder
thread. The fold's critical path gains nothing. Memory: 3.6 k floats a frame. Estimated by the lane
from the design; the record reports no render times for the diagnostic build.

**Risks.**

- A real through-focus flux change read as lamp. Geometry gives one smooth trend (bellows: under 1.5 %
  end to end on the butterflies, exponent 0.7 to 1.0 against the solved scale) and the trend keeps it.
  A fast real change would need most blocks' flux to move between adjacent planes, which the median
  over blocks does not follow (a glint coming into focus moves a few blocks). Scarab, the glint
  subject: split-half precision 3.6e-4.
- The slow part. Level changes slower than about 15 planes cannot be divided between the lamp and the
  through-focus trend from a stack's frames (the scarab's 3 % step at planes 94-101 that stays, its
  6.5 % slow range over 49 minutes). `wander` leaves them in the picture. Sentinel groups would settle
  it.
- Retaken or rebuilt planes sit out of time order. The series is in stack order and each plane's own
  exposure is measured, so they need nothing special. A plane refused by alignment has no consumer.
- Stacks of under about 10 planes: the trend is the median; nothing else changes.
- Colour. R/G falls 0.09 to 0.10 and B/G rises 0.08 per unit of level (correlation 0.95 to 0.97 on
  tonight's stack): a plane 5.8 % brighter is 1 % bluer in R/B. Three scalars per plane would remove it
  (the record would keep red and blue block means from the raw frame, since the alignment plane is
  green only). Left out of the first version, to be added if A3's crops show a colour band.

**Falsified by.** A1's planted series not removed to A1's bounds. A2 moving a constant-light master by
more than the lamp moves a real one (then the estimator's noise is the larger term and the switch
stays off for steady lamps). A regulated lamp arriving and the corpus wander falling under 0.05 % rms
(then the feature is insurance, not a gain).

**Depends on / interacts with.**

- [F2](fold.md#f2-matched-filter-fusion-of-the-finest-band-and-of-noise-limited-detail) (matched-filter
  fusion): the reason the item is in the plan, and a smaller reason than first argued. The photometric
  lane's argument is for a fold that takes its coarse bands from the in-focus planes: a plane's level
  would then reach its own depth whole (ARGUED). F2 as finally specified changes only the two finest
  levels and leaves the coarser levels and the base to the election (fusion.md 5.1), so the picture's
  tone keeps today's broad averaging. In the fine levels a level error is an amplitude error inside a
  coherent sum: five planes with 2 % errors leave about `4e-4 / EW` of the signal power, half of B1's
  own noise floor on the butterfly and nothing in B2 and B3 (DERIVED,
  [fusion.md](../../../experiments/frontier-2026-12-10/fusion.md) 5.4). The fusion lane still asks for
  each group's level to be normalised before the fold (5.4; 5.9 rule 5). Its remark there that 6 % steps
  between groups are visible in flat tone is not borne out for the present fold: the 5.8 % step of
  tonight's chunk moved the master by 0.073 % rms (Evidence). P1 goes in before F2, and F2's acceptance
  repeats A1 with the plant on and P1 off, to measure what both lanes argued.
- C8 ([capture.md](capture.md), flash): a flash's pop-to-pop variation is a level per exposure of the
  same kind (ARGUED). With a flash the members of a group also differ; the member gains already cover
  that (0.05 % rms).
- Highlight groups: the fusion fits each companion's ratio against its own base, so they do not need
  P1; step 6 keeps them consistent by dividing the companion's ratio and variance ratio by `c_k`. The
  lane does not list them among its reasons.
- C5 ([capture.md](capture.md), the lamp): the capture side measures and does not prescribe. It reports
  the lamp's steadiness from twenty identical frames, since no warm-up time predicts it, and it sets no
  rule for how the lamp is powered (the owner's decision of 2026-12-10). P1 removes what is left, and it
  is the only cover for a period like tonight's first one, whose cause is unknown and which no capture
  rule would have prevented. The level record is the per-stack measurement behind "lamp steady to x %";
  the plug's power log is a diagnostic beside it, not a substitute.
- R1 to R3 ([restoration.md](restoration.md)): its half stacks and reference frames are the scaled
  planes; A5 checks the cutoffs do not move.
- P3 (the gather): the factor rides in `inv`, which P3 does not change. P4 (member placement): groups
  rebuilt from measured positions are normalised to member 1 like the others (`measured-assembly.rs`,
  Mechanism 2), so the factor applies to them unchanged; step 10 (d) keeps what the lane left
  unstated. D7 ([finish.md](finish.md), noise map): the per-frame noise parameters are scaled by
  `1 / c_k` and any map built from them follows.

### P2. Single-frame photosite hits, and the noisy-site map

Two mechanisms, kept as two parts. Part 1 (hits) is cheap and removes a defect that is visible on the
black ground today. Part 2 (the noisy-site map) is the lowest priority in this document: its defect is
hidden by the ground key and its reach onto the subject is not shown.

**What the owner will see.** Part 1: no lone red, green or blue pixels on the black ground, and no
false one-pixel sparkle on dark cuticle. Part 2: nothing at the default tone; with the ground key off
or the shadows lifted, the dotted trails on the ground go.

**Mechanism.**

1. *A transient hit in one frame.* One photosite in one frame of the stack reads thousands of DN above
   its neighbours (a particle hit or a blinking site). On empty ground it is the only contrast in any
   plane, so the fold selects it, and it survives as one or two pixels of one primary. The ground key
   keeps a neighbourhood around it because it looks like subject.
2. *A fixed population of sites that swing.* The read noise is not one Gaussian. At ISO 100 the bulk of
   sites has a temporal sd of 1.107 DN (2.8 e- at 0.400 DN per electron) and a tail of sites swings far
   more; the rms over all sites is 1.33 DN (3.3 e-). The sites are fixed on the sensor but their
   excursions are not steady from frame to frame. A site lands on a different master pixel in each frame
   (the placement moves), and the fold keeps each excursion as detail, so one site draws a dotted line
   across the master. The injected noise model has one read term for every site and cannot down-weight
   them. The engine has no defect handling (no code found in `crates/`, veil.md 2.4).

**Evidence.**

Part 1, from [census.md](../../../experiments/frontier-2026-12-10/census.md) section 3.7 (granulate
scarab, `stack-1796268703331-23913`, 182 planes, 728 base frames, default render and default
develop with the ground key):

- MEASURED: 26 specks farther than 40 px from the subject on the granulate scarab, 9 on s650 and 12
  on s2293 (the ranked table of the same record says "9 to 48 specks elsewhere"; the 48 is not broken
  down in section 3.7). Each is one or two pixels of one primary, up to code 82 in the export, inside
  a faint disc about 25 px across, which is the key's kept neighbourhood.
- MEASURED: they are not fixed hot photosites. At the mapped sensor position in planes 30, 90 and 150
  (the map moves it 42 px over that span) nothing exceeds 30 DN.
- MEASURED, one speck traced: `transient.py` scanned all 728 base frames for the speck at master
  (3749, 4704). One frame, plane 114 member 1 (`frame-000706.ARW`), has one green photosite at
  3 285 DN over black in a neighbourhood of median 11 DN. No other frame exceeds 150 DN there.
- ARGUED: the other specks share its look and are taken to be the same thing. By area the same rate
  puts about a dozen more on the subject, where they pass as sparkle. None on the subject was found
  or traced.

Part 2, from [veil.md](../../../experiments/frontier-2026-12-10/veil.md) section 2.4 (12 lamp-off single
RAWs at ISO 100 taken tonight; the granulate scarab's default linear master, captured a week before):

- MEASURED (`veil/rts_sites.py`): 1.13 % of sites have a temporal sd over 3.5 DN and carry 26.7 % of all
  temporal variance; 0.49 % over 5 DN carry 20.8 %; 0.16 % over 7 DN carry 14.7 %. In one frame 151 598
  samples lie beyond +-8 DN (0.25 %; Gaussian read noise would give under one), 43 264 beyond +-12 DN
  and 1 860 beyond +-20 DN. The 1.33 DN read figure is a bulk of 1.11 DN plus this tail: in electrons
  3.3 rms and 2.8 for the bulk, the figures the sensor record now carries
  ([exposure.md](../../../experiments/frontier-2026-12-10/exposure.md) section 1; the 2.62 e- quoted
  earlier in the round came from a quantised statistic and is withdrawn).
- MEASURED (`veil/hot_sites.py`): the excursions are not steady. A site high in one four-frame mean
  is not high at the next shutter (median ratio 0.06-0.08). Steady hot sites are few: 43 over 20 DN
  and 11 over 100 DN in the whole frame at ISO 100 (476 / 13 at ISO 320, 2 113 / 14 at ISO 800,
  13 400 / 312 at ISO 3200).
- MEASURED: the master's far ground is smooth (robust sigma 0.17 DN) with 2.0-2.6 % of pixels per
  channel beyond ten sigma (1.7 DN), up to +94 and -22 DN, laid out as parallel dotted lines (crop
  `scarab-master-ground-trails.png`, named in veil.md 2.4).
- MEASURED (`veil/trail_xcorr.py`): the sites with sd over 7 DN in tonight's darks have a master
  outlier at lag (-6, -10) px in 8.2 % (red sites), 7.8 % (blue) and 8.3 % (green) of cases, against
  an outlier density of 2.0-2.6 %. Control: the same sites mirrored left to right peak at 4.1-4.2 %
  at unrelated lags. So sensor-fixed swinging sites draw at least part of the trails.
- UNVERIFIED: reach onto the subject. Over the subject an 8-12 DN excursion is under three sigma of
  the local noise once the level passes about 25 DN, and no smooth dark subject area was found on
  that beetle to test. (The specification's own mechanism line says "under about 15 DN". The two
  figures are one rule at two sizes of excursion: three sigma of the injected model is 8.4 DN at a
  level of 15 DN and 10.3 DN at 25 DN. DERIVED here.)

Not measured by either lane: a hit or a noisy-site trail on the subject; noisy sites in four-shot
members; per-site statistics at ISO 320 to 3200 (four frames each, too few); how many of the 26 specks
are single-frame hits (one was traced); the hit rate from more than one picture; the cost of either
part in the engine.

**Specification.**

Part 1, hit rejection (census R2; new, default off until timed):

1. *Test.* A photosite is a hit when both hold:
   - it exceeds the largest of its eight same-colour neighbours by more than `k` sigma of the
     injected noise model at that level, `k` about 8; and
   - the same scene point in the two adjacent planes' frames holds less than a quarter of the
     excess. The scene point is found through the map; the comparison window is 5 x 5 same-colour
     sites, which a real point defocused by one plane still fills with its whole light.
   - *In numbers* (DERIVED here). The injected model at ISO 100 is 0.404 DN per electron with a read
     term of 1.334 DN. That read term is the rms over all sites, 3.3 e- (the bulk of sites 2.8 e-,
     1.107 DN). `k` = 8 is then 10.7 DN at black and 19.3 DN on a 10 DN ground. The round's correction
     of the read noise (3.3 e- where 2.62 e- was quoted) does not move these: the lane set the
     threshold on the model's DN, which already held the rms.
2. *Repair.* Replace the sample by the median of its same-colour neighbours, and mark the site so the
   noise model does not count it.
3. *Where.* On the decoder threads, on the u16 CFA, once per frame, before assembly and before
   anything gathers the frame.
4. *Report.* The count of hits per frame.
5. *Switch.* Default off, off byte-identical to today. The lane names no variable; this document
   proposes `STREHL_SITE_HITS=off|reject`.
6. *Open in the specification (not settled by the lane).* The test needs the two adjacent planes'
   decoded frames and the solved map at decode time, so the decoder threads must hold a three-plane
   window; the first and last plane have one neighbour; whether highlight-group frames are tested, and
   whether the other three members of a four-shot group (same focus, same scene point, about a second
   apart) should replace or join the adjacent planes as the witness, are not stated.

Part 2, noisy-site map (veil V-2; lowest priority):

1. *Measurement.* On the Setup page: twelve or more lamp-off single RAWs at each ISO in use (managed
   power turns the lamp off; by hand, a lens cap). Per site, the temporal sd after each CFA lattice's
   frame mean is removed (`veil/rts_sites.py` is the prototype). No extra capture per stack.
2. *Storage.* Per body and ISO a u8 map: sd in quarter DN, saturating.
3. *Where.* `strehl-raw` hands the map beside the decoded CFA. The injected noise model
   (`strehl-core`) adds it to the read term per site, so every consumer (assembly, the noise gate, the
   fold's weights) sees it. No private estimates.
4. *Substitution.* A second switch value substitutes a flagged site's sample at four-shot assembly:
   the other green sample for green; the same-colour neighbours for red and blue.
5. *Switch.* `STREHL_SITE_NOISE=off|weight|drop`, default off, off byte-identical.
6. *A route with no dark frames (not prototyped).* A map from the stack itself: the variance of a
   site's disagreement with the other green sample of the same scene point, accumulated over all
   groups.

**Acceptance.**

Part 1. Controls first:

- the traced hit (scarab plane 114 member 1, sensor (3756, 4693), 3 285 DN) must be found;
- a real glint must not be: plant the same excess present in the adjacent planes and require no flag;
- the count per frame is reported (the ground count suggests about 0.05 per frame per 60 Mpx).

Then: the 26 ground specks are gone, and `chroma_real.py`'s adjacent-plane correlations on the three
dark patches do not change. Shipping needs the rule 51 timings on both folds ("default off until
timed").

Part 2. Controls first:

- plant: add +-12 DN to 0.1 % of sites of every frame at fixed sensor positions, map them, and require
  the master's ground outlier share to return to the unplanted value;
- placebo: the map mirrored left to right must change nothing beyond noise.

Then: ground pixels beyond ten robust sigma fall from 2.0-2.6 % to under 0.5 % per channel; pixels
over 100 DN change by under 1e-3 relative; glint peaks are unchanged (a flagged site inside a glint
core is the failure to look for under `drop`). Shipping needs the rule 51 timings on both folds.

**Cost.** Part 1: one 3 x 3 same-colour comparison per photosite per frame on the decoder threads,
and the adjacent-plane lookup only for candidates; UNVERIFIED, not timed. Part 2 (the lane's
estimate): one byte per photosite per ISO on disk (61 MB raw, far less packed); one table lookup per
sample in kernels that already read the noise model; `drop` touches 1.1 % of samples on the decoder
threads.

**Risks.**

- Part 1 can remove real one-plane sparkle, a facet that flashes in a single plane. The adjacent-plane
  rule is the guard, and the falsifier below tests it.
- Part 1's expected count and part 2's tail do not agree as written. With `k` about 8 and the
  injected model (0.404 DN per electron, read 1.334 DN) the threshold is near 11 DN at black and near
  19 DN on a 10 DN ground, and one dark frame holds 43 264 samples beyond +-12 DN and 1 860 beyond
  +-20 DN from the swinging sites (part 2). Their excursions are absent from the adjacent planes, so
  the test as specified would flag them too: hundreds to thousands a frame on dark tones, not 0.05.
  DERIVED here from the two lanes' numbers; neither lane ran the test. Either the count is reported by
  size of excess and the two populations are told apart, or the threshold is set on the excess the
  traced hit shows (thousands of DN) and the tail is left to part 2.
- Part 2: site identity may change with temperature or after the camera's own pixel mapping. The link
  above held over a week at 8 % of sites, four times chance, not more. The map is per ISO.
- Part 2 under `drop` can hollow a glint core if a flagged site sits inside it.
- Part 2's measurement is specified on the Setup page, which is designed and not built.

**Falsified by.**

- Part 1: real one-plane sparkle is removed. Compare glint counts on the granule field with the
  switch off and on.
- Part 2: down-weighting the mapped sites leaves the trails. Then they are drawn by something else,
  and the map buys only the 14 % of read noise that matters under 5 DN.

**Depends on / interacts with.** The injected noise model (one model for every stage; part 2 extends it
per site, part 1 marks sites out of it). D-stage ground key: the specks sit inside the key's kept
neighbourhood, and the moat around them (census R4) shows once shadows are lifted by hand
([finish.md](finish.md), D2 step 3). F2: a fold that averages every plane holding a detail dilutes a
one-frame excursion where the election keeps it whole (ARGUED; not measured), so both parts should be
re-measured under F2 before either ships. P3: the hit repair runs on the CFA before assembly, so the
prefilter never sees the hit; a hit left in place would ring through a prefiltered gather. C1: longer
exposures at ISO 100 do not change the tail's size in DN but raise the level it has to compete with. P4:
part 2's substitution is defined for a group assembled on the nominal grid; in a group rebuilt from
measured positions a flagged sample would be left out of the rebuild instead (this document's note;
neither lane states it). A fixed pattern common to the planes is a different term, outside both parts:
the fusion lane finds that the ground's noise does not average down as 1/N (the mean of 16 planes keeps
2.6 / 2.0 / 1.2 times the white prediction in B1 / B2 / B3; about 10 / 7 / 2 % of one plane's noise
power is the same in every plane, [fusion.md](../../../experiments/frontier-2026-12-10/fusion.md) 3.6)
and assigns it to dark and flat calibration. Part 2's map is a variance per site and does not remove it,
and no item of this plan specifies that calibration.

### P3. The gather: cubic O-MOMS on prefiltered planes

Evidence and the full derivations: [resample.md](../../../experiments/frontier-2026-12-10/resample.md).
The lane's labels S1 to S9 are named once below. The independent review
([review.md](../../../experiments/frontier-2026-12-10/review.md), claim 10) let the measured pattern
stand with a caveat, corrected one side statement, and marked the candidate as a prediction: it has run
on one real plane and on emulated folds, never in the engine. Its corrections are carried below and
labelled as the reviewer's.

**What the owner will see.** Little at a glance: the pattern this removes is hidden in ordinary
texture today and has not been seen by eye at 100 %. What is measured is the pattern: in the default
butterfly master the finest band's power is 14 % lower (7 % in amplitude) where the gather's phase is
near a half than where it is near zero, in patches with a period near 150 px. What is predicted, and
not yet run in the engine: the new gather removes two thirds to three quarters of that pattern (14 %
to about 4 to 5 %), returns a few per cent of fine-band signal-to-noise on detail-rich subjects, and
leaves less error at the rims of glints. It matters more once the fold blends more planes (F2).

**Mechanism.** A frame's sample at an output position with sub-pixel phase `p` is an FIR on the source
lattice. With prefilter symbol `P(f)` and basis `phi`,

```text
H_p(f) = sum_t phi(t - p) exp(-2 pi i f (t - p)) / P(f)
```

and both the scene and the frame's noise pass `H_p`. Four consequences (DERIVED, resample.md
"Theory"):

- *One frame loses nothing.* `|H_p|^2` multiplies signal power and noise power alike, so the
  signal-to-noise ratio at each frequency is the source frame's. The frame is invertible at every
  phase except at its zero (Nyquist at p = 1/2).
- *Coherence between frames at different phases.* If the fold draws a coefficient from several frames
  with weights that ignore phase, signal adds as `E[H_p]` and noise as `E[|H_p|^2]`. The
  signal-to-noise power kept is `|E H|^2 / E|H|^2`: in B3, Catmull-Rom 0.90 (uniform weight) to 0.94
  (f^-2 weight), cubic O-MOMS 0.966 to 0.984. This is the true loss of a mix: 6-10 % of B3 power for
  Catmull-Rom, 1.6-3.4 % for O-MOMS.
- *The modulation.* Where one frame supplies a coefficient, signal amplitude and noise grain both
  follow `|H_p|` across the frame, with period 1 / (1 - a') px (147 px on the butterfly, a' =
  0.993191). The ratio is uniform, the look is not: soft, quiet patches at half phase beside crisp,
  grainy ones at phase 0. A restoration tuned to the average over-sharpens one and under-sharpens the
  other, and no single later filter undoes it.
- *The floor is not phase-resolved.* The gate floor `gate x beta x var` uses one beta per frame, while
  the gathered noise power in the finest band runs from 1.0 (phase 0) to 0.41 of the source's. The
  election leans towards planes at phase 0.

Catmull-Rom (Keys a = -1/2) is a third-order kernel and Keys a = -1 a first-order one; prefiltered
cubic splines and O-MOMS are fourth-order. A first-order kernel errs in the low bands, where the
signal is 10^2 to 10^3 times the noise. The two earlier rounds tried Keys -1 and stopped; the lane
reads their result as that kernel's side effects, not as a verdict on sharper gathers.

**Evidence.**

Kernel table (DERIVED, `resample/kern.py`, 2-D separable, 17 x 17 phases, uniform band weight):

| Kernel | Gather taps | B1 amp | B2 amp (cov over phase) | B3 amp / coherent | B3 amp at (0,0), (.5,0), (.5,.5) | B3 avg-eff |
| --- | --- | --- | --- | --- | --- | --- |
| Catmull-Rom | 4 | 0.997 | 0.960 (0.020) | 0.793 / 0.745 | 1.000 0.791 0.556 | 0.901 |
| Keys -1 | 4 | 1.030 | 1.060 (0.026) | 0.901 / 0.865 | 1.000 0.908 0.783 | 0.947 |
| cubic B-spline + prefilter | 4 | 1.000 | 0.991 (0.004) | 0.875 / 0.849 | 1.000 0.878 0.741 | 0.959 |
| cubic O-MOMS + prefilter | 4 | 1.000 | 1.000 (0.002) | 0.927 / 0.905 | 1.000 0.910 0.812 | 0.966 |
| quintic B-spline + prefilter | 6 | 1.000 | 0.999 (0.000) | 0.931 / 0.916 | 1.000 0.932 0.858 | 0.979 |

- **E1, one real plane at known phases** (MEASURED; butterfly plane 59, a 768 px tile, against the
  exact Fourier shift, with the other green as the reference so noise does not enter). Control: phase
  0 reads T = 1.000 for every kernel. Catmull-Rom's B3 amplitude runs 1.00 at phase (0, 0) to 0.692 at
  (0.5, 0.5), its B3 power there 0.474 of phase 0's, and B2 1.00 to 0.951. Cubic O-MOMS: B3 0.925 at
  (0.5, 0.5), B2 0.998. Keys -1 over-boosts B2 to 1.073-1.110 at half phase. The planted-shift control
  passes for position to 0.05 px, not better.
- **E2, ringing beside real glints** (MEASURED on three fields of a simulated sensor twice as coarse
  as the real one, real HDR glints to 30-64 times the pin, three half-photosite phases each). On
  unclipped data the prefiltered splines have no notch at all and 1.7-3 times less error than
  Catmull-Rom. Their notches come only from the clipped base (O-MOMS 102 dark samples on the base
  path of scarab plane 141) and the pin guard removes every one: fused, dark / over-bright / rms
  relative error is 0 / 23 / 0.0370 for Catmull-Rom, 871 / 0 / 0.0808 for Keys -1, 58 / 127 / 0.0333
  for O-MOMS without a guard and 0 / 0 / 0.0277 for O-MOMS with the pin guard; the two other fields
  read alike (O-MOMS + guard 0 / 4 / 0.0274 and 0 / 0 / 0.0181). Keys -1 notches unclipped data
  (271-936 notches against 0), which is why its guard had to cover every bright point and gave the
  gain back. The guard covered 19-24 % of these glint-rich fields.
- **E3, the pattern in a shipped master** (MEASURED; default butterfly master, GPU fold, sha256
  `3b5c42fe...`, lock-in over 21 377 blocks of 32 px). Beta = +0.219 [+0.174, +0.267] of the
  predictor's modulation, at the predicted origin with the predicted sign flip at half phase (-0.212
  at (1/2, 1/2)). Control: a wrong plane (k + 9) reads +0.021 [-0.022, +0.064]. Depth in the master:
  14 % of B3 power (7 % of amplitude) between the extreme phase bins (the median `B3 / B1` power of
  blocks in the phase bin 1/3 to 1/2 on both axes over the bin 0 to 1/6: 0.858, and 0.84 to 0.87 across
  the lane's block selections). The census lane's own script on the same picture agrees: B3/B1 falls
  to 0.852 at half-photosite phase in both axes (8 % in amplitude), shuffled-phase placebo 0.971 to
  1.016, and it calls the pattern not visible (census.md 3.6).
  - *The caveat it stands with* (review, claim 10). One restored master of one subject, on the blocks
    where the pattern is least diluted: one in-focus plane in the depth map and B1 power above the
    median. B3 block power is signal plus grain, and the grain's modulation is deeper than the
    signal's, so 14 % is an upper reading for detail where B3 is noise-limited. The fold-only master
    and a scarab master were not measured.
  - *It is the fold's figure too* (MEASURED by the reviewer, not independently checked). The worry
    was that the restoration's gain rises across B3 and deepens the pattern. On this stack the
    restoration's power gain is flat across B3 (1.35 to 1.38 in every 0.02 ring from 0.31 to 0.49
    cycles/px), so the 14 % does not come from the restoration, provided the restoration is uniform
    over the frame. A noise gate that keys on local detail could still deepen it; the fold-only master
    is the check.
  - *How much of one plane's modulation survives the fold: about a third, not a fifth.* The record
    set 14 % against 51 % for one plane and read beta as the surviving share, "about four fifths
    averaged out". That is OVERSTATED (review, claim 10). The regression's predictor assumes a band
    spectrum of f^-2; the butterfly's B3 spectrum is far steeper, so a real plane loses less at half
    phase than the predictor says: 0.52 of its power weighted by the master's own ring spectrum and
    0.48 on the real plane of E1 (T = 0.692 in amplitude), against 0.367 for f^-2 and 0.310 for a flat
    band. In log power the predictor is 1.4 to 1.5 times too deep, so the master carries 0.30 to 0.34
    of one real plane's modulation (DERIVED by the reviewer from the record's own JSON and an
    independent derivation of the kernels). About two thirds is averaged out. This does not change
    the 14 %. It weakens the reading that the engine mixes far more planes than the emulation, and it
    moves the acceptance bound on beta by the same factor (Acceptance 1).
- **E4, nine real planes folded** (MEASURED on an emulated fold; used for amplitudes and uniformity
  only, because the two-green score is biased under a selective fold). Under the exact arm's election
  Catmull-Rom's B3 amplitude is 0.844 of an exact gather's and its local value spans 0.727-0.943
  (p10-p90); O-MOMS 0.977 and 0.905-1.011. Keys -1's error power in B1 is 1.97 of the exact fold's
  noise. The probe's finest-band beta: exact 0.888, Catmull-Rom 0.543, Keys -1 0.689, O-MOMS 0.721.
- **E5, the same with a known truth** (MEASURED on a plant: real texture, real focus steps and
  geometry, a simulated sensor twice as coarse, synthetic noise, two seeds). Fidelity against the
  truth relative to an exact gather: Catmull-Rom's fold 0.30-0.76 in B3 and 0.48-0.92 in B2 across
  two subjects and two noise levels; cubic O-MOMS 0.96-1.05 and 1.01-1.03. Keys -1 is worse than
  Catmull-Rom below B3 (B2 0.07-0.35). Phase-aware gains on Catmull-Rom fail (B3 0.22-0.82, B2
  0.13-0.56). The stopped arms' floor mismatch is small and not consistent: a kernel run with
  Catmull-Rom's beta loses 2.6 % (Keys -1) and 3.4 % (O-MOMS) of B3 fidelity on the scarab plant and
  nothing on the butterfly.

What the evidence does not show (the lane's own list):

- No engine render of the proposed arm exists: no master, no developed crop. Every number for it is
  a Python prototype. On real planes it is narrower than the list of experiments suggests (review,
  claim 10): E1 is one real butterfly plane resampled at known phases, and a second tile that turned
  out to be ground; E4 is nine real planes through an emulated fold, used for amplitude and uniformity
  only; every signal-to-noise or fidelity figure (E5's 0.30-0.76 against 0.96-1.05) comes from a plant
  whose scene is an octave coarser. The pin guard, the probe change and the restoration's refit are
  untested at the points where the two earlier kernel rounds failed. The acceptance tests below are
  the first engine evidence.
- *How much of the pattern goes* (DERIVED by the reviewer, an independent derivation of both kernels):
  O-MOMS keeps 0.24 to 0.35 of Catmull-Rom's log-power modulation between phase 0 and (0.5, 0.5) for
  band spectra from f^-6 to flat. So two thirds to three quarters of the pattern goes on any content.
  "A fifth remains" is E1's one tile; on grain about a third remains. Applied to the master, 14 %
  becomes about 4 to 5 %.
- The plant is the optimistic bound. Its fold emulation elects 1.2-1.8 planes per finest coefficient
  and has no site lift, pooled evidence, ensemble gate or hull clamp. The engine's fold averages about
  two thirds of the pattern away already (E3), so the gain in a master is a pattern nobody has yet
  seen at 100 %, plus a derived 5 to 7 % of B3 signal-to-noise power (review). The coherence loss
  (6-10 % against 1.6-3.4 % of B3 power) is the lower bound of the gain.
- Glints were measured on a simulated coarser sensor with the script's own hand-over ramp, not in an
  engine render, and visibility after tone mapping was not rendered.
- Why Keys -1 lost 3.7 % of B3 on the scarab at matched noise is not reproduced. The plant shows at
  most about a third of it from the floor mismatch and none from the kernel's B3; the restoration's
  part is UNVERIFIED. Arm A4 isolates the floor in the engine.
- Whether site lift's shared weight map changes the election's lean towards phase-0 planes is
  UNVERIFIED.

**Specification.** Nothing here is implemented. Everything is a default-off arm.

1. *The gather (S1).* Cubic O-MOMS (Blu, Thevenaz, Unser 2001) on prefiltered planes. With `f` the
   fraction of the source position past its floor sample, taps at offsets -1, 0, 1, 2:

   ```text
   w(-1) = phi(1 + f),  w(0) = phi(f),  w(1) = phi(1 - f),  w(2) = phi(2 - f)
   phi(x) = x^3 / 2 - x^2 + x / 14 + 13 / 21            0 <= x < 1
   phi(x) = -x^3 / 6 + x^2 - 85 x / 42 + 29 / 21        1 <= x < 2
   ```

   The four weights sum to 1. Coordinates, support test, tap order and the row-then-column
   accumulation stay exactly those of `gather_rows_catmull_rom_checked` and `gather_value`. Only the
   weight polynomials change, and the plane read is the coefficient plane.

2. *The prefilter (S2).* The coefficients `c` satisfy `(4 c[k-1] + 13 c[k] + 4 c[k+1]) / 21 = s[k]`
   along each axis. Pole `z1 = (-13 + sqrt(105)) / 8 = -0.3441311`. It is applied as a symmetric FIR,
   so that CPU and device compute the same f32 values and bands stay independent:

   ```text
   h[n] = 2.0493902 * z1^|n|,  |n| <= 12, then divided by their sum (1.0000029)
   h[0..12] = 2.0493842, -0.7052570, 0.2427009, -0.0835209, 0.0287422, -0.0098911, 0.0034038,
              -0.0011714, 0.0004031, -0.0001387, 0.0000477, -0.0000164, 0.0000057
   ```

   VERIFIED numerically by the lane against `resample/kern.py`: the weights equal the prototype's
   taps at f = 0, 0.25, 0.5, 0.9 and sum to 1; this FIR convolved with the symbol (4, 13, 4) / 21
   differs from a delta by at most 2.9e-6 (0.05 DN at a full-scale edge); prefilter plus taps at
   phase 0 returns the samples to 1e-5 of the image's spread. At 8 taps a side the error would be
   2.1e-4 (3 DN), which is why 12. Rows first, then columns; index clamped at the plane edge; each
   output accumulates from n = -12 to +12 in that order, in f32.

   - *Device.* Two compute passes after `assemble` (and after `mhc` only if step 6's demosaiced arm
     is on), per channel plane of `rgbw`: horizontal into one scratch plane, vertical back. One
     scratch plane of fw x fh f32 (241 MB at 9504 x 6336). `rgbw` then holds coefficients.
     `gather_value` gets `omoms_weights` beside `cr_weights` and a kernel flag in `P`.
   - *CPU.* The banded gather prefilters the rows it reads. `catmull_rom_row_support` already gives a
     band's source rows; the band is extended by 12 rows each side (a plugin-halo style expansion),
     the horizontal pass runs on those rows, the vertical pass produces the band's rows. No
     whole-frame serial stage; the work is on the threads that gather.
   - The same f32 expressions in the same order on both sides, tested bit for bit against each other
     as the Catmull-Rom row kernel is today.

3. *The glint guard (S3).* Per assembled plane, a sample is *pinned* if any member that delivered it
   is at or above 0.95 of the raw pin (the threshold the highlight guard already uses). Let `d` be the
   Chebyshev distance in source samples from the pull's floor cell to the nearest pinned sample of
   that plane, from three separable dilations of the pinned mask (radius 4, 5, 6; `hl_dilate_h` /
   `hl_dilate_v` are the pattern), two bits per sample:

   ```text
   m = 0 (d <= 4), 1/3 (d = 5), 2/3 (d = 6), 1 (d > 6)
   value = m * omoms(c) + (1 - m) * catmull_rom(s)
   ```

   Where m < 1 the Catmull-Rom taps need samples, not coefficients:
   `s[k] = (4 c[k-1] + 13 c[k] + 4 c[k+1]) / 21` over the 6 x 6 coefficients around the cell (36
   loads, ring only). The companion frame is guarded by its own pinned samples with the same rule. No
   ratio rule: E2 shows it is unnecessary for prefiltered kernels and turns the kernel off over most
   of a glint-rich field (it covered 55-86 % of the patch). E2's prototype used a Euclidean ramp from
   4 to 6 px around samples within 8 DN of the pin; the Chebyshev steps and the 0.95 threshold here
   cover a superset of that region.

4. *What else must use the same kernel (S4).*
   - **Gate-floor probe** (`merge_cmd/gatefloor.rs`): the probe frame goes through the same prefilter
     and weights (no pins in a probe, so unguarded). Expected finest-band beta about 0.72 against
     0.54. This is the item the stopped arms omitted.
   - **Highlight companion pull** (`gather_companion`, the blend in `fold.wgsl`): the companion is
     assembled, prefiltered and pulled with the same kernel and guard, so the base and its companion
     have the same transfer where the hand-over mixes them. The hand-over test compares like with
     like.
   - **Pixel-shift assembly and colour carry.** Under `STREHL_PIXEL_SHIFT=remosaic` the group is
     assembled to measured red, green and blue planes and each site pulls its native channel and the
     two carried ones (twelve planes, `colour-carry.rs`). All twelve pull from prefiltered channel
     planes with the same weights; the carried sites are quantised as today. Residual compensation
     (`compensate_rows`) runs before the prefilter. `smooth_chroma` is unchanged.
   - **Colour.** Red and blue have their own pulls (CA refinement: +307 and -220 ppm on the
     butterfly, about 3 and 2 px across the width), so their sub-pixel phase walks against green's
     across the frame. Under Catmull-Rom the three channels then differ in fine-detail transfer at
     the same site, a false colour difference in B3 that `smooth_chroma` currently absorbs; under
     O-MOMS the difference is a quarter to a third of that (ARGUED from the transfer table, with the
     reviewer's 0.24 to 0.35 for the remaining modulation; not measured). The pin test is per channel
     plane.
   - **Restoration.** Its gather term (`STREHL_OPTICAL_RESTORE_GATHER`, `restore.rs`'s model of the
     resampler) takes the kernel's mean transfer; with O-MOMS that is 1.000 / 1.000 / 0.927-0.97 in
     B1 / B2 / B3 and the fitted cutoff stops absorbing a gather loss.
   - **Warp map.** The map records its resampler; `omoms3` is a new value, and a map made for one
     kernel is not reused for another (the existing rule).

5. *Not changed in the first arm (S5).* Demosaiced frames (not four-shot) and demoted planes keep
   Catmull-Rom: their samples are two-thirds interpolated and their Nyquist content is demosaic
   error, which a half-phase Catmull-Rom pull currently hides. A second arm tests them. The
   alignment's own measurements keep their resampler. The unwarped `extract` path is untouched (an
   identity placement never reaches the gather).

6. *Switches and arms (S6).* `STREHL_GATHER_KERNEL = catmull-rom (default) | omoms3 | bspline3`;
   `STREHL_GATHER_GUARD = pin (default) | off`; `STREHL_GATHER_DEMOSAICED = catmull-rom (default) |
   same`. Off is byte-identical to today (no prefilter pass, no mask).

   | Arm | Purpose |
   | --- | --- |
   | A0 default | reference |
   | A1 omoms3 + pin guard, probe through the kernel | the candidate |
   | A2 omoms3, guard off | shows the guard is what removes the notches (must fail the ringing bound) |
   | A3 bspline3 + pin guard | the conservative kernel |
   | A4 A1 with the probe left on Catmull-Rom | the stopped arms' defect, isolated on the scarab |
   | A5 A1 + demosaiced frames on the kernel | second step |

7. *Considered and not proposed.* Phase-aware gains on Catmull-Rom (measured no better than
   Catmull-Rom itself, E5); a finer working lattice (removes the modulation completely, DERIVED, at
   2-2.25 times the fold's pixels, memory and time); accumulation without interpolation (ARGUED: no
   case at about 1.2 sharp planes per coefficient); exact Fourier resampling (a sinc rings across the
   frame from glints 30 times the pin); Lanczos-3 (6 taps, notches unclipped data, over-boosts B2 by
   2 %); the quintic B-spline (0.03 of B3 minimum for 2.25 times the gather taps and more plateau
   ringing). Keys -1: do not re-propose.

**Acceptance.** The lane's S7, with step 0 and the bounds of step 1 changed after the review. On the
butterfly, the scarab and the close weevil, default renders (restoration on), GPU fold and CPU fold,
one fresh isolated map per arm:

0. **Before any code: two default renders** (the review's cheapest experiment). `master_phase.py` on
   the fold-only butterfly master (`STREHL_OPTICAL_RESTORE=off`, the render that was withdrawn) and on
   one scarab master, with the predictor weighted by each master's own B3 ring spectrum instead of
   f^-2. It says whether the 14 % belongs to the fold, whether a noise-limited subject shows the
   pattern at all, and what the bound for the O-MOMS arm should be. If the scarab shows no pattern
   and the fold-only butterfly shows under half of 14 %, the item drops to "with F2 only".
1. **Uniformity (the reason for the change).** On the butterfly master, with the textured
   single-plane blocks of E3:
   - the depth between the extreme phase bins falls from 14 % of B3 power to at most 6 % (expected 4
     to 5 %, DERIVED by the reviewer);
   - beta against the predictor weighted by the master's own spectrum falls from 0.30-0.34 (DERIVED;
     step 0 measures it) to at most 0.12. With the lane's f^-2 predictor the same bound reads 0.22
     [0.17, 0.27] to at most 0.08. The lane expected about 0.05, on the reading that a fifth of the
     modulation remains; the reviewer's derivation expects 0.24 to 0.35 to remain, so 0.05 to 0.08
     with that predictor, and a pass at 0.08 is not assured on steep content. The bound is restated
     from step 0's number before the arm is run;
   - the phase scan's sign flip is gone.

   On a single plane rendered through the full map (the audit's branch-only `STREHL_AUDIT_COVER_MAP`),
   B3 power by phase bin within 0.85-1.00 of the phase-0 bin on textured tiles (Catmull-Rom 0.47-1.00;
   0.85 is E1's one tile, 0.925 squared) and not below 0.66 on grain (the kernel table's 0.812
   squared), and B2 within 0.99-1.00.
2. **B3 at matched ground noise** with the audit's tiles: not lower than A0 on any subject (lower
   interval bound above -1 %). No gain is required; on the butterfly a gain of a few per cent is
   expected from the coherence loss.
3. **Ringing.** Round 1's dark-ring count beside glints not above A0's on either subject (A0: 36
   butterfly, 751 scarab), no sample at or below zero beside a glint that A0 does not have, and
   `glint.py`'s fused notch count 0. A2 must fail this, or the guard is not what it is claimed to be.
4. **Phase 0.** A plane at an identity placement differs from A0 by at most 1 DN.
5. **Cost** (rule 51): later render on the butterfly and on a glint-heavy stack within +3 % (GPU) and
   +5 % (CPU fold) of A0, with the trace; off costs nothing.

The controls that make the measures fail are in the list itself: the wrong-plane placebo of
`master_phase.py` (must stay near 0.02), arm A2 (must fail the ringing bound), and the phase-0
identity.

**Cost.** The lane's S8. Per assembled frame and channel plane: 2 x 25 taps (13 multiplies with the
symmetric fold) per source sample, once; 180 M samples x 50 taps at 60 MP, three planes. Gather taps
unchanged (16). Guard: three dilation passes of a bit mask, and 36 extra loads on ring pulls only.
Device memory: one scratch plane (241 MB at full resolution) plus the mask. Passes: +2 per plane, +3
mask passes per frame. UNVERIFIED in the engine; the CPU fold is where it will show.

**Risks.**

- Every sharp scheme rings 11-15 % on a hard edge, and the prefiltered ones reach further (O-MOMS
  undershoot -0.124, overshoot +0.110, 1 % tail at 3.1 px and 0.1 % tail at 5.2 px on a unit step,
  against Catmull-Rom's -0.074 / +0.061 / 1.3 / 1.5). That is why the guard is defined by distance to
  a clipped sample and not by the four nearest taps. Guard: step 3, and arm A3 if it does not hold.
- The benefit in a master may be near the lower bound (a few per cent of B3 signal-to-noise) because
  the engine's fold already averages about two thirds of the pattern out, and what remains has not
  been seen by eye. Two sharper kernels were stopped in the engine before; this one is a prediction
  until arm A1 runs.
- The election may react to the kernel in a way the plant does not model, as it did for Keys -1 on
  the scarab. Arm A4 and the falsifier below are the watch.
- A single-frame photosite hit left in a frame would ring through the prefilter (P2 part 1 runs
  before assembly).
- 241 MB of device memory on a fold whose buffers are already near limits at 60 MP.

**Falsified by.** The lane's S9, and step 0 of the acceptance.

- Step 0 finds no pattern in the fold-only butterfly master: then the 14 % was the restoration's and
  the item is closed.
- Beta does not fall on the butterfly master: the pattern is not the gather's, or the prefilter is
  not reaching the pull.
- B3 at matched noise falls on the scarab with the probe on the same kernel (A1), interval excluding
  zero: then the election reacts to the kernel in a way the plant does not model, and the arm stops
  like its predecessors, this time with the cause open.
- A1's dark-ring count exceeds A0's: unclipped real glints are not as well sampled as the simulated
  sensor's, and the guard radius or the kernel (A3) has to change.
- A2 passes the ringing bound: the guard is unnecessary and should be dropped rather than shipped.

**Depends on / interacts with.**

- **F2.** A matched filter blends more planes at unrelated phases than the election does, so it pays
  the gather's coherence loss in full (`|E H|^2 / E|H|^2`: 6-10 % of B3 signal-to-noise power under
  Catmull-Rom, 1.6-3.4 % under O-MOMS). Measure P3 together with F2: the acceptance above is against
  the present fold, and the gain should be larger under F2.
- **R1-R3** ([restoration.md](restoration.md)). The restoration's model carries the gather's transfer:
  the channel model is built with it (`ChannelModel::new_with_gather`, `optical-restore.rs:667`, the
  code anchors of [optics.md](../../../experiments/frontier-2026-12-10/optics.md), Specification). It
  must take the new kernel's mean transfer (step 4). Today a fitted cutoff absorbs part of a gather
  loss; under R1 the cutoff comes from the lens state, and R2's lens table is measured on four-shot
  groups assembled outside the engine, which no gather has touched. The gather term then has to be right
  on its own (ARGUED from the two specifications). R1 to R3 are fitted and accepted on masters made with
  the kernel they will ship with.
- **The highlight companion pull.** Base and companion go through the same prefilter, kernel and
  guard (step 4), or the hand-over compares two different transfers.
- **F3.** Red and blue have their own pulls and phases; a per-colour election reads their fine bands,
  which O-MOMS makes more alike across channels (ARGUED).
- **P2.** Hit repair runs on the CFA before assembly and the prefilter.
- **[P4](#p4-the-four-shots-of-a-group-measure-where-they-landed-and-assemble-them-exactly).** Member
  placement is the other resampling a plane goes through. Residual compensation (`compensate_rows`)
  moves the members by parts of a photosite before the prefilter, and a group the gate refuses is
  rebuilt on member 1's grid from the placed samples (the engine's log). The kernel table above
  describes the gather alone. What P4 changes in the assembly runs before the prefilter and has to be in
  place, or held fixed, when P3's acceptance is run; otherwise the B3 figures mix the two (ARGUED; the
  size of member placement in a route without registration is in
  [fusion.md](../../../experiments/frontier-2026-12-10/fusion.md) 3.7).
- **The gate-floor probe and the warp map.** The probe goes through the kernel; a map is pinned to
  its resampler.

### P4. The four shots of a group: measure where they landed, and assemble them exactly

**What the owner will see.** Every four-shot group used as four shots. Less grain and more colour detail
at any shutter time, most of all in dim stacks, where today most groups are folded as one shot of four.
No red fringe from rebuilt groups. A line in the report that says where the shots of each group landed
and what was done about it.

**Mechanism.** Pixel shift assumes four exposures one photosite apart. On this stand they are not.
Between the shots of a group the picture moves up or down by a third of a photosite rms, more the longer
the group lasts, and one shot lands more than half a photosite from its place in 5 % of the groups at
1/4 s and in 15 to 36 % at 2 to 3.2 s. The engine deals with this in three tiers. It measures each
group's offsets and corrects the members' sub-photosite residuals at the assembly to first order
(`STREHL_PIXEL_SHIFT_RESIDUAL=compensate`). A witness gate judges what is left. A group the gate refuses
is rebuilt from measured positions, each colour on member 1's grid from every placed sample
(`STREHL_PIXEL_SHIFT_ASSEMBLY=refused`, N11); a group whose members cannot be placed is folded as member
1 alone, one exposure of four and a demosaiced plane.

Three things are lost on the way.

1. *The offset measurement fails on dim groups* whose RAWs carry the offsets plainly.
2. *Both the first-order correction and the rebuild are approximations where an exact answer exists.*
   Each member samples a colour on a lattice of period two photosites. At the nominal places the four
   lattices of red (or blue) tile the plane and the eight of green tile it twice. With a member displaced
   they no longer tile it. But the picture is band-limited: the optics cut off at 0.41 to 0.46
   cycles/px, under the 0.5 a full grid carries. On a period-two lattice four frequencies fold onto one,
   and four lattices at known positions give four equations for them:

   ```text
   Y_k(f) = 1/4 * sum over a in {0,1}^2 of  X(f + a/2) * exp(2 pi i (f + a/2) . p_k)
   ```

   with `p_k` the true position of lattice `k`. The matrix is a diagonal of unit phases times
   `B[k, a] = exp(pi i a . p_k) / 4`, so the noise of the solution does not depend on the frequency: the
   variance of each alias is `sigma^2 * inv(B^H B)[a, a]`. At the nominal places that is the noise of a
   perfect group. Anywhere else it is a number known from the positions alone. Only when a member lands
   exactly on another member's lattice does red or blue lose a parity (three lattices for four
   unknowns); green, with eight lattices, never does.
3. *A rebuilt plane's red lands 0.3 to 0.5 px from an assembled plane's.* (Withdrawn 2026-12-11: that
   was the research instrument's own lateral-colour fit per one-group render; under one shared
   correction the difference is 0.07 px. Evidence item 9 below.)

**Evidence.**

1. *Where the shots land* (MEASURED from the RAWs alone; `rig/memberstack.py`, `rig/memberstack_an.py`,
   `rig/results-memberstack-summary.json`). Each member's 2 x 2 binned plane is registered to member 1's
   by phase correlation on ten windows the group chooses for itself (largest fine-detail variance over
   mean, unclipped, over 40 DN). Residuals are against the nominal sequence, in photosites. "Spread" is
   the standard deviation over the ten windows, the measure of how well a position is known. A first
   version chose its windows by variance over the squared mean, landed on the dark ground and read
   (0, 0) for every member: the sensor's fixed pattern registers at zero shift. That is the failing
   input for this instrument.

   | Series | Group lasts | Groups | Residual in y, rms, members 2 / 3 / 4 | In x | Worst member over 0.25 | Over 0.5 | Spread | Level |
   | --- | --- | --- | --- | --- | --- | --- | --- | --- |
   | Focus stack, 1/4 s, step 6 | 4.6 s | 121 | 0.15 / 0.23 / 0.25 | 0.06 / 0.12 / 0.15 | 38 % | 5 % | 0.036 | 73 DN |
   | Repeat groups, 1 s, furnace off | 7.2 s | 14 | 0.12 / 0.19 / 0.22 | 0.07 / 0.12 / 0.14 | 29 % | 0 % | 0.022 | 239 DN |
   | Repeat groups, 1 s, furnace running | 7.2 s | 27 | 0.19 / 0.29 / 0.30 | 0.08 / 0.20 / 0.27 | 56 % | 18 % | 0.021 | 238 DN |
   | Focus stack, 1 s, step 6 | 7.1 s | 121 | 0.19 / 0.30 / 0.33 | 0.07 / 0.15 / 0.14 | 61 % | 17 % | 0.029 | 289 DN |
   | Product stack, 1.6 s, f/7.1, step 20 | 9.5 s | 52 | 0.24 / 0.34 / 0.37 | 0.07 / 0.15 / 0.13 | 60 % | 25 % | 0.038 | 470 DN |
   | Product stack, 2 s, f/8, step 20 | 11.1 s | 52 | 0.30 / 0.43 / 0.41 | 0.07 / 0.15 / 0.16 | 83 % | 29 % | 0.034 | 483 DN |
   | Repeat groups, 3.2 s, furnace off | 15.8 s | 10 | 0.17 / 0.32 / 0.43 | 0.07 / 0.16 / 0.18 | 60 % | 30 % | 0.105 | 916 DN |
   | Repeat groups, 3.2 s, furnace running | 15.8 s | 20 | 0.25 / 0.39 / 0.38 | 0.09 / 0.13 / 0.15 | 65 % | 15 % | 0.109 | 916 DN |
   | Focus stack, 3.2 s, step 13 | 15.8 s | 56 | 0.30 / 0.41 / 0.47 | 0.08 / 0.17 / 0.18 | 84 % | 36 % | 0.034 | 911 DN |

   The motion is up and down (y is two to three times x), it grows with the time since the first shot
   (members 2, 3, 4), and it is there with no focus move and with the furnace off. In both focus stacks
   at 2 s and 3.2 s member 2 sits 0.30 off, against 0.18 and 0.25 in the repeat series at 3.2 s: the
   focus move may add to it (suggestive only; step 7 tests it).

   Correction (2026-12-11). `memberstack.py`'s binned phase correlation is the noisier instrument:
   on the 3.2 s repeat series it is biased on members 3 and 4 (whose nominal place is odd in x) by up
   to 0.08 photosite against the engine's block estimator on the same windows
   ([reviews/c3c2.md](../../../experiments/frontier-impl-2026-12-10/reviews/c3c2.md), first review,
   finding 3). Re-read with the engine's estimator the two 3.2 s repeat rows read y 0.17 / 0.28 / 0.45
   (furnace off) and 0.24 / 0.36 / 0.40 (running): member 3 moves by about 0.03 photosite and the
   shares do not move (same review, second review, question 6). "Spread" is not an error either: a
   bias every window shares does not show in it
   ([reviews/p4a.md](../../../experiments/frontier-impl-2026-12-10/reviews/p4a.md), finding 2).
2. *The engine's verdicts on the 2 s product stack are right.* Of the 15 groups it refused as "offsets do
   not cover the four CFA parities", the RAWs put a member past half a photosite in 11 and at 0.44 to
   0.48 in the other 4. Its message, "a shot slipped by a whole photosite", misnames it: the shot sits
   more than half a photosite away, and the nearest whole offset is another parity. One group the engine
   assembled has a member 0.82 photosite off by the RAWs (frame 33).
   Correction (2026-12-11): right for those 11, not for every refusal. The gate's witness reads a
   pair's shift `2 pi f / sin(2 pi f)` times the truth for detail at frequency `f`: 1.28 to 1.32 times
   on the real stacks (1.320 +- 0.006 on this one), a factor that depends on content. The stack's 4
   "witness pairs misregistered" refusals pass with it divided out, so they are refused for that scale
   alone; the "local" test reads the same scale; and some of the 4 "parity" refusals at 0.44 to 0.48
   are probably the gate's whole-frame fit rounding past half a photosite (DERIVED, not tested).
   MEASURED in [p4a.md](../../../experiments/frontier-impl-2026-12-10/p4a.md) ("Rework after review",
   section 6); mechanism VERIFIED in
   [reviews/p4a.md](../../../experiments/frontier-impl-2026-12-10/reviews/p4a.md), second review,
   finding 4. The default is unchanged (the owner's decision); the exact assembly does not use the
   witness.
3. *On dim groups the engine's measurement fails and the RAWs do not.* The 1 s dense stack (the selected
   windows at 289 DN, a fiftieth of full scale): the engine refused 107 of 121 groups, 65 as "offsets
   unmeasurable (too little scene structure)" and 17 with offsets read as zeros, rebuilt 51 and folded 56
   as one shot (engine-pair.md 4). From the RAWs all 121 groups are placed, with a spread over the
   windows of 0.027 photosite at the median (over 0.1 in 13 groups). The fusion lane found the same on
   repeat groups at 0.4 s and 1 s: of 11 refused groups 10 cover the four parities by the RAWs
   (fusion.md 3.9).
4. *What a refused group costs today* (fusion.md 3.9, per plane, noise at equal sharpness against the
   best plane of its series): rebuilt from all four members 1.04 to 1.75 times; from two or three members
   1.5 to 2.4 times; member 1 alone 2.3 to 3.3 times. In a whole stack (engine-pair.md 5): the 1 s stack
   as the engine renders it has 0.6 to 0.9 of the signal-to-noise on detail of the same stack folded
   from first shots alone, and more noise on blank tiles (1.06 / 1.19 / 1.46 in B1 / B2 / B3), ARGUED
   there to be single-shot planes winning the election on plain ground (`STREHL_DEMOTED_NOISE` exists
   for that and is off). On tonight's product stacks the gate refused 22 of 52 groups at f/8 and 2 s
   and 36 of 52 at f/7.1 and 1.6 s (11 of those not rebuilt).
5. *What an exact assembly would carry* (DERIVED; `rig/memberbound.py`, `rig/results-memberbound.json`).
   The variance from the model above at each group's measured positions, averaged over the four aliases,
   over the same at the nominal places. Controls: the nominal places read 1.000 in all three colours; a
   member moved onto another's parity is singular in red and blue and reads 1.333 in green.

   | Series | Green: median, 90th percentile, largest | Red and blue: median, 90th percentile, largest | Red and blue over 2 | Over 4 |
   | --- | --- | --- | --- | --- |
   | Focus stack, 1/4 s, step 6 | 1.02, 1.06, 1.15 | 1.07, 1.22, 1.6 | 0 % | 0 % |
   | Repeat groups, 1 s, furnace off | 1.01, 1.03, 1.08 | 1.05, 1.11, 1.4 | 0 % | 0 % |
   | Repeat groups, 1 s, furnace running | 1.02, 1.05, 1.17 | 1.10, 1.87, 2.3 | 7 % | 0 % |
   | Focus stack, 1 s, step 6 | 1.03, 1.09, 1.24 | 1.10, 1.32, 2.2 | 1 % | 0 % |
   | Product stack, 1.6 s, f/7.1, step 20 | 1.03, 1.08, 1.41 | 1.11, 1.34, 2.9 | 2 % | 0 % |
   | Product stack, 2 s, f/8, step 20 | 1.04, 1.17, 1.30 | 1.18, 2.18, 5.7 | 14 % | 4 % |
   | Repeat groups, 3.2 s, furnace off | 1.03, 1.07, 1.11 | 1.12, 1.41, 1.5 | 0 % | 0 % |
   | Repeat groups, 3.2 s, furnace running | 1.03, 1.15, 1.26 | 1.16, 1.53, 2.5 | 5 % | 0 % |
   | Focus stack, 3.2 s, step 13 | 1.04, 1.24, 1.40 | 1.21, 1.98, 5.8 | 11 % | 4 % |

   So the four shots as they landed hold nearly a full group's worth of green in every group, and of red
   and blue in all but about one group in ten at 2 to 3.2 s. The bound assumes rigid displacements known
   exactly and says nothing of blur inside an exposure.
6. *The rebuild that exists is not that estimator.* With every group assembled from measured positions
   (`STREHL_PIXEL_SHIFT_ASSEMBLY=measured`) two planes of a still scene differ by 1.41 / 1.87 / 2.54 /
   2.42 / 1.91 times the pipeline's noise in 0.05-0.15 / 0.15-0.20 / 0.20-0.25 / 0.25-0.30 / 0.30-0.35
   cycles/px, against 1.30 / 1.38 / 1.72 / 1.93 / 1.72 for the default, at the same flat-tile noise and
   0.97 of the in-focus power (fusion.md 3.9, ten groups the gate passes). It is not to be made the
   default as built.
7. *What a gate-assembled plane still carries, and where it probably comes from.* Two gate-assembled
   3.2 s planes of the still scene differ by 1.7 to 2.3 times the pipeline's noise power from 0.20 to
   0.35 cycles/px after a per-tile registration, 1.3 to 1.4 at 0.15 to 0.20, 1.2 to 1.4 below
   (fusion.md 3.9). The excess is a fixed share of the signal: 0.04 %, 0.12 %, 0.5 %, 1.6 % of the
   signal power over the four rings from 0.15 to 0.35. It is the same in absolute terms at 1 s and
   3.2 s, and in the lane's test it did not follow how far a group's members sat from whole photosites
   (correlation 0.04 over 15 groups). It is 18 to 34 dB under the texture it rides on: not visible
   grain, but a ceiling on what more light buys on lit texture
   ([C1](capture.md#c1-expose-by-capture-time-base-iso-and-the-longest-shutter-the-night-allows)).
   Two later measurements say where to look
   ([exact-assembly.md](../../../experiments/frontier-2026-12-10/exact-assembly.md)). A nominal assembly
   of the same RAWs in Python, with no resampling of any member, shows two planes of that series
   differing by only 1.06 to 1.29 times the noise (MEASURED, 34 pairs). And a 4-tap cubic pulled at
   unrelated sub-pixel phases makes two planes differ by 0.05 %, 0.27 %, 1.1 %, 3.5 % of the signal
   power over the same four rings (DERIVED, `rig/gatherexcess.py`; a 32-tap sinc reads zero): the same
   steep rise as the measured excess and about twice its size. The engine assembles a group at the
   gather, pulling each member at its own position. So the error is ARGUED to be mostly the cubic's
   phase-dependent transfer at that pull, [P3](#p3-the-gather-cubic-o-moms-on-prefiltered-planes) met
   inside the group, and not the placement of the members as such. Not tested in the engine.
8. *A prototype of the exact assembly* (Python, the 3.2 s repeat series; exact-assembly.md; run once,
   unattended, not reviewed). On a planted scene sampled at the measured positions of real groups it
   passes: no excess (0.91 to 0.93 where a first-order emulation reads 1.2 to 1.7 and the nominal
   assembly 1.1 to 1.6), an error of a millionth to a five-thousandth of the signal power where first
   order leaves 0.03 to 3 %, and the noise its design predicts (1.00 in green, 1.05 to 1.07 in red).
   On the real groups it reads as predicted on the 19 pairs whose groups both have their worst member
   0.25 to 0.5 photosite off: 1.04 / 1.09 / 1.13 / 1.09 / 1.06 in green against 1.06 / 1.17 / 1.24 /
   1.18 / 1.15 for the nominal assembly, and 1.00 in red against 1.00 to 1.27. On the other pairs both
   arms that use the member positions read tens of times the noise where the nominal arm reads 1.1 to
   2.7. The cause was not found; it points at the positions those arms were given for some groups.
   **So the estimator is shown on planted data and on a third of the real pairs, and has an unexplained
   failure on the rest.**
   Correction (2026-12-11): the failure was the score's. It accepts a registration shift of at most
   1.0 px; the exact arm builds each plane in member 1's frame and eight of 135 pairs needed 1.02 to
   1.42 px, so they were scored unregistered (40 to 660 times the noise). With the limit lifted the
   exact arm reads 1.04 / 1.14 / 1.21 / 1.16 / 1.08 in green over all 135 pairs against the nominal
   arm's 1.18 / 1.71 / 1.92 / 1.66 / 1.37, and the positions were right (within 0.005 photosite of an
   unbinned fit). The rest is real differences of sharpness between planes (g00, g12, g21). MEASURED
   in [p4-proto.md](../../../experiments/frontier-impl-2026-12-10/p4-proto.md); VERIFIED in
   [reviews/p4-proto.md](../../../experiments/frontier-impl-2026-12-10/reviews/p4-proto.md).
9. *A rebuilt plane's red is displaced:* 0.47 px rms from an assembled plane's red against 0.09 between
   assembled planes, on two series; green is not (0.05 to 0.11). Tonight's product stack mixes 30
   assembled and 22 rebuilt groups.
   Correction (2026-12-11): **0.07 px, not 0.47.** The 0.47 came from `fusion/member.py`, which renders
   each group alone and let each render fit and apply its own lateral-colour correction from one
   plane. Under one shared correction a rebuilt and an assembled plane of `stillD` differ by 0.071 px
   red less green, and one group assembled and rebuilt by 0.023 px; in a stack render one fit serves
   every plane. No engine defect. MEASURED in
   [p4a.md](../../../experiments/frontier-impl-2026-12-10/p4a.md) ("Step 6: the red of a rebuilt
   plane"); VERIFIED with a shared-fit control in
   [reviews/p4a.md](../../../experiments/frontier-impl-2026-12-10/reviews/p4a.md), question 4.
10. How it can be fooled. The RAW-side positions bin 2 x 2 photosites and colour detail biases them by up
   to about 0.1 photosite. One subject, one stand, one night, two apertures. The bound is not a
    measurement. Fourteen tiles at one focus position carry items 7 and 8, and item 8's real-data path
    was run once and is not debugged.

**Specification.**

1. *Report (no change to pixels).* The banner and the desktop's stack report gain one line: groups
   assembled, rebuilt (by members used) and folded as one member, with the count per reason, and the rms
   of the members' residuals in y and x. "A shot slipped by a whole photosite" becomes "a shot sits more
   than half a photosite from its place (x.xx)". The capture's evidence file carries the per-group list.
2. *Offsets from the group's own structure.* When the witness measurement fails ("unmeasurable", or
   offsets that do not cover the parities), measure again as `rig/memberstack.py` does before refusing:
   2 x 2 binned members, ten windows of 256 x 256 cells chosen per group by fine-detail variance over
   mean (unclipped, over a level floor from the noise model), each member registered to member 1 with
   sub-cell precision, the median over windows as the position and the spread as its confidence. A
   position is accepted when the spread is under 0.05 photosite. Runs on the decoder threads. Switch
   `STREHL_PIXEL_SHIFT_OFFSETS = witness | windows`, default `witness` (today's bytes).
3. *Exact assembly.* A third value for the existing switch, `STREHL_PIXEL_SHIFT_ASSEMBLY = exact`
   (default stays `refused`). For each group, colour and output parity the engine designs one small
   kernel over the group's lattices from the measured positions:

   ```text
   w = inv(C + s2 * I) * c      C[i, j] = k(p_i - p_j)      c[i] = k(p_i - q)
   ```

   with `p_i` the sample positions inside the kernel's support, `q` the output site, `s2` the noise
   over the signal power from the injected noise model, and `k` the autocorrelation of a picture with
   nothing above the restoration's cutoff ([R1](restoration.md), 0.47 cycles/px until R1 lands). This is
   the least-squares solution of the model above with a finite support. The design also returns its own
   predicted error and noise gain. The support is the smallest (3 x 3, 5 x 5 or 7 x 7 cells) whose
   predicted error is within 5 % of the largest's, so a group at its nominal places costs one tap, as
   today, and only displaced groups pay. The kernels are designed once per group on the decoder threads
   and applied where the assembly is applied today, at the gather, GPU and CPU fold alike. The
   first-order correction and the gate's refusal are not used in this mode: every group whose positions
   are known (step 2) is assembled this way.
4. *The plane's noise goes to the fold.* The design's noise gain per colour (1.00 for a perfect group)
   multiplies the injected noise model for that plane, and a plane folded as one shot carries its real
   factor. One noise model, no private estimate: it is the existing `STREHL_DEMOTED_NOISE` idea made
   general. A noisy plane then cannot win the election on plain ground because it is noisy.
5. *A member on another's parity.* Where the design's noise gain for red or blue passes 4 (about one
   group in twenty-five at 2 to 3.2 s tonight) the kernel's prior fills the missing parity from the
   three lattices that exist, which is a demosaic of that colour for that group, and step 4's factor says
   so to the fold. Reported per group.
6. *Red of a rebuilt plane* in today's `refused` mode: find why it lands 0.3 to 0.5 px from an assembled
   plane's (the rebuild puts each colour on member 1's grid; the origin of red's sites against the
   assembled plane's convention is the first thing to check) and make the two agree. No switch: a defect
   of an existing path.
7. *Capture side* (no engine change). (a) The planner's exposure choice shows the share of groups it
   expects to have a member past a quarter and past half a photosite at the chosen shutter, from the
   stillness probe's member offsets ([C3](capture.md#c3-stillness-measured-from-raws-per-exposure)).
   (b) One series settles the focus move's part: 3.2 s groups stepping 20 units, alternating the settle
   time after the move between today's and 2 s more, 20 groups each; if member 2's residual falls
   towards the repeat series' 0.18, the settle for four-shot stacks is raised by what that costs least.
   (c) The gap between shots ([C7](capture.md#c7-the-078-seconds-between-shots)) matters twice: it is
   capture time, and it is lag for the stand to move in. (d) The owner's stiffer frame is the hardware
   remedy; `memberstack.py` on its first stack says what it bought.
8. *Before any engine work, run the prototype's failure down* (item 8 of the evidence): for every group
   and tile, the positions the exact arm used against `memberstack.py`'s, and the arm's reading group
   by group. The estimator is not built in the engine until it reads no worse than the nominal arm on
   every pair of the repeat series.
9. *The error a gate-assembled plane carries* (item 7): score P3's kernel in place of the cubic at the
   assembly's pull with `fusion/member.py`, whose placebos exist. If the excess falls to the nominal
   arm's 1.1 to 1.3, the cause is the pull and P3 is the fix for today's assembly as well. If not:
   registration in strips of 32 rows instead of one rigid shift per tile (shear from the electronic
   shutter), and the plane's excess against its single-member signal power (blur during the exposure).
10. *Not to build:* `STREHL_PIXEL_SHIFT_ASSEMBLY=measured` as the default (item 6 of the evidence).

**Acceptance.** Controls first: the design at the nominal places returns the identity and a noise gain
of 1.000; a planted scene, band-limited and sampled at the measured positions of real groups with model
noise, is recovered with the bound's noise and no excess; the same group rendered twice reads 0; flat
tiles predict flat tiles within 3 %; a window set that lands on the dark ground is refused by its spread
or its level (the failing input above). Then, on the stacks kept from tonight (section 8.6 of the plan):

- `stillD` (30 groups of a still scene, 3.2 s): at least 28 of 30 groups assembled from four shots; the
  flat-tile noise of every plane within 1.1 of its design figure; two planes' difference over noise at
  0.20 to 0.35 cycles/px no higher than today's gate-assembled pairs (1.7 to 2.3) for any pair, and
  stated; red's plane shift between any two planes at most 0.1 px rms.
- The 1 s dense stack: at least 115 of 121 groups assembled from four shots (today 14); the default
  render no worse than the first-shots render in any band on detail and on blank tiles.
- The equal-time pair re-rendered: blank-tile noise of the 3.2 s stack over the 1 s stack within 15 %
  of the light's 0.68 in every band (today 0.20 to 0.42).
- The 2 s product stack: the master's red and blue signal in 0.15 to 0.50 cycles/px not lower, the
  count of step 1's line before and after, no red fringe at native crops of the groups that were
  rebuilt before.
- `STREHL_PIXEL_SHIFT_ASSEMBLY=refused` and `STREHL_PIXEL_SHIFT_OFFSETS=witness` give today's bytes, GPU
  and CPU fold. Rule 51 timings on a typical stack and on one where every group is displaced, before
  either becomes a default.

**Amended (2026-12-11): P4 as built and ruled.** Sources: lanes p4-proto, p4a and p4b
([p4-proto.md](../../../experiments/frontier-impl-2026-12-10/p4-proto.md),
[p4a.md](../../../experiments/frontier-impl-2026-12-10/p4a.md),
[p4b.md](../../../experiments/frontier-impl-2026-12-10/p4b.md)) and their reviews in
`experiments/frontier-impl-2026-12-10/reviews/`. Where this list and the text above differ, this list
holds.

- *Step 2, the estimator.* Not `memberstack.py`'s binned phase correlation but
  `strehl_core::pixel_shift_windows::measure`: an iterated block fit at photosite resolution on
  windows of 512 photosites with every quarter lit over a level floor from the noise model. Per member
  it returns a position, a `sigma` and a reason. On planted groups of content it was not tuned on,
  158 accepted values had a worst error of 0.016 photosite and 97.5 % lay within two sigmas
  ([reviews/p4a.md](../../../experiments/frontier-impl-2026-12-10/reviews/p4a.md), second review,
  finding 1). A member is accepted with five windows, or with two to four that agree (chi-square at
  the 95th percentile; sigma widened by `sqrt(5 / n)`).
- *Offsets from the windows only.* Under `exact` every four-shot group is measured by the windows, and
  no position or `sigma` is taken from the witness or its whole-frame fit (the root's ruling, after
  reviews/p4a.md, second review, finding 4).
- *Step 3, the regulariser and the support.* `s2 = 0.03`, not the Wiener value of step 3 (noise over
  signal power, `s2 = 1` in the prototype prior's units). The Wiener value softens a perfect group (red
  transfer 0.94 at 0.30 to 0.35 cycles/px, 0.87 at 0.35 to 0.42) by an amount that changes from group to
  group; the optimum is flat from 0.003 to 0.03, and 0.03 is quieter in green
  ([reviews/p4-proto.md](../../../experiments/frontier-impl-2026-12-10/reviews/p4-proto.md), question
  3). The support is a fixed radius, 3.5 photosites for green and 2.5 for red and blue (green at 2.5 is
  up to 40 % over the bound; red is noisier at 3.5; same review, finding 1). "The smallest support
  within 5 %" and "one tap at the nominal places" do not hold: with a small `s2` the design is not one
  tap.
- *Nominal offsets.* A group whose members all sit within **0.01 photosite** of whole, and which the
  gate passes, is assembled as today. Nominal places are usable only that close: at 0.03 photosite the
  kernel and the nominal assembly differ by up to twice the sensor noise in green (same review,
  question 7 (d)); at 0.01 the largest difference is 0.027 of it (p4b.md, bar 4).
- *Which groups.* Every group the windows place, whatever the gate said of a slip, a misregistration,
  the buffer's edge or the witness's local test. Gate: the position error at a place (the windows'
  scatter about the placement used, net of their own errors, with the measurement's `sigma`) at most
  0.05 photosite; an affine field across the windows is kept where it lowers that by 0.01 or more.
- *The guard, in place of the witness's local test (Risks above).* Each member's greens are predicted
  from the other three members' by the same design. Only tiles with detail count (where a 0.2 photosite
  misplacement would add half a noise unit to chi), at chi 2.5. A cluster of four touching disagreeing
  tiles, or more than 10 % of the tiles with detail, sends the group back to today's path; a subject
  too small for a cluster is judged tile by tile; a group with no tile of detail is reported as not
  judged. It catches 0.1 photosite on a subject as detailed as the product stacks' and 0.5 on half that
  contrast; one of 304 real groups falls back (p4b.md, "The guard";
  [reviews/p4b.md](../../../experiments/frontier-impl-2026-12-10/reviews/p4b.md), "The guard after
  rework").
- *Step 4.* The noise factor reaches the injected model per colour, not green alone.
- *Step 5.* The gain limit stays 4 (`s2` raised along 0.1, 0.3, 1.0): only one real group lies between
  2 and 4, and a limit of 2 would soften it (reviews/p4b.md, question 2).
- *Steps 6 and 8.* Nothing to fix in step 6 (evidence item 9). Step 8 is done (evidence item 8).
- *Acceptance, red and blue.* "The master's red and blue signal in 0.15 to 0.50 cycles/px not lower"
  cannot hold at 0.15 to 0.25. There the default path fills red and blue from green (one-shot and
  rebuilt planes), and its first-order compensation overshoots a planted truth by 12 to 15 % in power,
  where the exact kernel returns red within 0.2 %. The exact assembly's lower red and blue there is the
  removal of green detail the default copies in, not a loss (reviews/p4b.md, "Bar 6", question 2;
  MEASURED on a plant and on real data). Red's plane shift is read against 0.07 px (evidence item 9).
- *Results.* With the windows and the guard, `exact` assembles 52 of 52 groups of the 2 s product
  stack, 52 of `D`, 121 of 121 of the 1 s dense stack (today 14) and 31 of 32, 31 of 32 and 15 of 15
  of the day's stacks B5, B6 and B7. The day's equal-time pair (B7 at 3.2 s over B6 at 1 s) reads a
  flat-tile noise of 0.70 to 0.79 against the light's 0.68 (today's default 0.31 to 0.47). Off is
  byte-identical, GPU and CPU fold (p4b.md).
- *Not a default yet.* With the restoration on, an `exact` master measures softer (0.70 to 0.96 of the
  default's detail on `D`), because the restoration fits its cutoff on each render and gates its lift
  on one frame's modelled noise, so it lifts the quieter exact planes less, or not at all (B5 under
  `exact` was not restored). Without the restoration `exact` carries as much repeating detail or more.
  That is the restoration's to fix, not P4's: key the gate on the master's own noise, fit the cutoff
  once per gear (R1), fall back to a stored fit rather than to none (reviews/p4b.md, "Bar 6", finding
  B1 and question 4; ARGUED from the report lines and the code). Until then `exact` is not a default.
  Rule 51 is open too: the kernel and the windows run on the CPU decoder threads behind two
  process-wide slots.

**Cost.** Step 2: one registration of four binned planes on ten windows for a group the witness could
not place (memberstack.py does it in about a second a group in Python on one core, decode included; not
timed in the engine). Step 3: the kernel design is a few small linear solves a group. At the gather a
displaced group costs its kernel's taps instead of one; how many groups need more than 3 x 3 cells is
not measured, so the render cost is not known and rule 51 decides whether `exact` can be the default.
Steps 1, 4, 6 cost nothing.

**Risks.** Non-rigid motion inside a group (the witness's local test, 11 of 153 refusals on three stacks
tonight, stays as a guard and sends such a group to today's path). A position wrong by more than its
spread says (the binning's colour bias, up to 0.1 photosite): the planted control measures what 0.1
costs before the acceptance is run. A subject with no structure at a plane: the group stays one shot, as
today, and says so.

**Falsified by.** The planted control failing in the engine; or step 8 finding that the prototype's
failure on real groups belongs to the estimator and not to its inputs; or the exact assembly on `stillD`
showing more difference between planes than today's default at equal noise, as the existing measured
arm does.

**Depends on / interacts with.**
[C1](capture.md#c1-expose-by-capture-time-base-iso-and-the-longest-shutter-the-night-allows) (what a
longer shutter buys, and what it costs in displaced members),
[C3](capture.md#c3-stillness-measured-from-raws-per-exposure),
[C7](capture.md#c7-the-078-seconds-between-shots),
[C4](capture.md#c4-aperture-f8-stays-f71-is-tried-again-after-the-restoration-is-rebuilt) (the refusals
at f/7.1), [P3](#p3-the-gather-cubic-o-moms-on-prefiltered-planes),
[P6](#p6-blue-rows-the-camera-fills-in-a-site-map-and-what-each-stage-does-about-them) (samples that are
not measurements must be left out of the design),
[F2](fold.md#f2-matched-filter-fusion-of-the-finest-band-and-of-noise-limited-detail) (uses step 4's
factor; with positions known, displaced members of neighbouring planes fill each other's gaps),
[F3](fold.md#f3-red-and-blue-at-their-own-focus) (red's placement must be right before red is fetched
from its own planes), [R1](restoration.md) (the cutoff in the kernel's prior).

### P5. The pattern the planes share: a stored dark map with a fitted scale, and the flat field on the device

**What the owner will see.** Nothing at today's default tone. After F2, and in a picture lifted by hand,
the deepest shadows stop at a grain that no amount of stacking removes; this takes that floor away.

**Mechanism.** Noise that differs from frame to frame averages down when planes are combined. A pattern
fixed to the photosites does not: neighbouring planes are warped by a fraction of a photosite against
each other, so the pattern lands on the same picture points and adds in full. The better the fold
averages (F2), the sooner the pattern is the floor.

**Evidence.**

- MEASURED by the fusion lane (fusion.md 3.6): on the ground the mean of sixteen planes keeps 2.6 / 2.0 /
  1.2 times (B1 / B2 / B3) the noise that `1/N` predicts. The share common to the planes is about 10 %,
  7 % and 2 % of one plane's noise power at that level (9 DN): photosite pattern and row structure.
- MEASURED by the root (exposure.md section 1; `exposure/dsnu.py`): lamp-off frames at ISO 100 share a
  pattern of 0.34 to 0.36 DN rms per photosite (0.85 to 0.90 e-) in the 04:30 set, 6 to 7 % of one
  frame's read-noise power, and 0.30 to 0.32 DN in the 01:50 set. Control: a 16-photosite shift reads
  zero.
- *The same pattern after 2.7 hours, and a larger one.* The covariance of the two sets' mean frames is
  0.106 to 0.120 DN^2, against 0.118 to 0.130 inside the later set and 0.084 to 0.105 inside the earlier
  one. As a correlation of the two shared patterns that is 0.99 to 1.06, so 1.0 within the estimate:
  the shape kept. The size did not: the later pattern is the earlier one scaled by 1.13 to 1.2 in
  amplitude, about 15 % larger, with the camera 2.7 hours warmer. "Unchanged" in the round's earlier
  wording was wrong; "undiminished" was right. (The root's figures; the scale and the correlation are
  MEASURED by the reviewer, not independently checked:
  [review.md](../../../experiments/frontier-2026-12-10/review.md), claim 4.)
- MEASURED by the reviewer, not independently checked: the pattern is nearly independent of exposure
  time (0.27 to 0.30 DN at 0.4 s against 0.29 to 0.32 DN at 3.2 s, in the same minute), so it is mostly
  an offset pattern and not dark current. That makes a map that keeps for hours plausible. One camera
  session; days and other temperatures are UNVERIFIED. The darks are lamp-off, not capped; the
  high-pass makes that harmless.
- DERIVED here: a map applied with the wrong scale leaves the square of the scale error. At the 13 to
  20 % seen inside this one session an unscaled map would still remove 96 to 98 % of the pattern's
  power, if the shape holds as measured. The scale matters where the change is larger than tonight's,
  which nothing here measured.
- DERIVED: on subject tones the dark pattern is small beside shot noise (0.12 DN^2 against 20 DN^2 at
  50 DN: 0.6 % of one plane, 6 % of a ten-plane matched average). It is the floor under about 10 DN.
- Not measured: the gain pattern (pixel response differences), which grows with the level and is what a
  flat field removes; the pattern at other ISOs; its shape and size over days and at other temperatures;
  any of it in a master on a subject. The engine has a self-built flat field from the four-shot round of
  2026-11-17, default off, applied on the CPU fold only (`merge_cmd.rs`, "a self-built flat field is
  applied on the CPU").

**Specification (measure first; build only what the measurement asks for).**

0. *One capture that says whether a map keeps* (the review's cheapest experiment). Twelve capped darks
   at ISO 100 on another day with the camera cold, compared with tonight's 04:30 set by the covariance
   of `exposure/dsnu.py`: the correlation of the two shared patterns and the scale between them. This
   needs tonight's 04:30 dark set (`dark4-iso100`, twelve frames) or its mean frame to be kept. If the
   correlation is under 0.9 a stored map is not worth building and the item closes there.
1. *Measure on a master.* On two stacks with deep shadows on the subject (not the ground), with F2's
   arm on: the half-stack cross-spectrum of two disjoint sets of planes in tiles under 30 DN, against
   the same with one set shifted by 16 px (the control that removes anything fixed to the sensor). The
   pattern's share of the delivered noise is the difference. Build step 2 if it exceeds 15 % in B1 or
   B2 on either stack; otherwise stop here and record the number.
2. *Dark map, stored once and scaled per stack.*
   - *The map.* The Setup page (designed, not built) or a by-hand procedure with the lens cap takes 16
     frames per ISO used, at the longest shutter of the profile, with the camera warm (after the
     warm-up the capture plan already asks for). The map is the mean frame minus its 33 x 33 box mean,
     stored as 8-bit steps of 1/32 DN beside the camera profile with the body's serial, the ISO and
     the date (61 MB a map uncompressed; it compresses to a few MB).
   - *The scale.* The pattern is not one size: it grew about 15 % in 2.7 hours of one session. So the
     map is applied as `a x map`, with one scalar `a` per stack. `a` is fitted from the stack's own
     frames: on photosites whose level stays under 10 DN in every frame read so far (the ground, in
     sensor coordinates), the mean over frames of the sample minus its 33 x 33 box mean is regressed on
     the map; `a` is the slope. It is a pure result, computed once per run on the decoder threads from
     a fixed subsample of sites (every 16th row is enough: about 240,000 sites on a quarter-frame
     ground), and journalled with the stack. Fewer than 20,000 such sites, or a fit outside 0.5 to 2:
     `a = 1` and the banner says the map was applied unscaled. No dark frames are taken per session:
     that would cycle the lamp, which C5 rules out.
   - *Where it is applied.* The engine subtracts `a x map` from each black-subtracted sample at the
     gather (one lookup and one multiply per sample, on the device: the fold already reads the raw
     sample there).
   - *The map's own noise.* A map from sixteen frames carries 1/16 of the read variance, about as much
     as the pattern it holds. So it is not subtracted everywhere: a photosite's value is used only
     where it exceeds 2.5 of its own standard errors. How much of the pattern's power that keeps
     depends on how concentrated the pattern is, which was not measured; the share kept is part of
     this step's report, and if it is under a half the map needs more frames (64 keep the same gate at
     half the error).
   - *Rows that are not measurements*
     ([P6](#p6-blue-rows-the-camera-fills-in-a-site-map-and-what-each-stage-does-about-them)). The map
     is built and applied at those blue sites like any other (their values are still a fixed function of
     the frame), but the standard error used by the gate is their own, not the model's.
3. *Flat field on the device.* Only if step 1, run in tiles of 200 to 2000 DN, shows a shared pattern
   that grows with the level: move the existing self-built flat field's multiply to the device gather
   so that it no longer forces the CPU fold.
4. *Switch.* `STREHL_DARK_MAP = off | profile`, default off; off is byte-identical.

**Acceptance.** Controls first: with a map from another body (or the map shifted by 16 photosites) the
half-stack measure must not improve, and the fitted `a` must read 0 within 0.1. The scale on known data:
with the earlier dark set's mean as the map and the later set as the stack, `a` reads 1.13 to 1.2 (of
tonight's two sets only the later one is kept, so this needs a new cold set against it, or two new sets
taken cold and warm in one session). Then step 1's measure with the map on: the shared share falls by at
least half; with `a` forced to 1 it falls by no more than with the fitted `a`; the ground's mean stays
at black within 0.05 DN; GPU and CPU fold agree as they do today; rule 51 timings before any default.

**Cost.** One byte per photosite on the device per ISO in use (61 MB); one lookup, one multiply and
one subtraction per sample; the scale fit is one pass over a subsample of ground sites on the decoder
threads, once per run. Estimated, not measured.

**Risks.** A stale map adds its own pattern (the acceptance's control is the test; the map carries its
date and the banner says how old it is and what scale was fitted). The shape changing with temperature
or over days, not only the size: UNVERIFIED, and step 0 is the test; a fitted scale does not repair a
changed shape. A subject that fills the frame leaves no ground to fit the scale on (then `a = 1`,
which inside one session cost 2 to 4 % of the pattern's power).

**Falsified by.** Step 0 reading a correlation under 0.9 between days: a stored map does not keep.
Step 1 reading under 15 % with F2 on: then the pattern is not what limits any picture and the item is
closed with that number.

**Depends on / interacts with.** F2 (which is what makes it matter), a lift by hand
([D2](finish.md#d2-one-roll-off-for-sdr-and-hdr-and-a-ground-that-stays-black-under-a-lift)), which is
what would show it, P2 (the swinging sites are a different population and a different map),
[P6](#p6-blue-rows-the-camera-fills-in-a-site-map-and-what-each-stage-does-about-them) (blue sites whose
values are computed, with their own noise), C5 (the steadiness check after darks taken inside a
session), the Setup page.

### P6. Blue rows the camera fills in: a site map, and what each stage does about them

Found by the independent review ([review.md](../../../experiments/frontier-2026-12-10/review.md), claim
4) while it looked for the reason blue's fitted gain came out low. Checked independently the same
night with a different method (`experiments/frontier-2026-12-10/exposure/pdaf_rows.py`, results in
`exposure/results/pdaf-rows.json` and `pdaf-sites-lamp-series-2.json`). No lane of the round knew of
them. Nothing is built.

**What the owner will see.** Probably nothing by itself. One blue row in six does not hold plain
measurements, so in a four-shot plane one pair of rows in six carries the camera's own interpolation
of blue instead of a blue sample. The item is here because every stage that reads blue per photosite
(the noise model, the hit detector, a dark map, a blue election) is wrong on those rows until it knows.

**Mechanism.** On this body 514 of the 3088 blue rows hold values whose noise is 0.54 to 0.58 of a
plain blue site's and is shared with eight neighbours. Photon noise cannot be shared between sites, so
those values were computed from their neighbours before the RAW was written. The rows all lie in one
third of the blue rows (sensor row modulo 6 equal to 3), half of that third, at gaps of 6, 12, 18 and
24 sensor rows with no fixed period. (Corrected 2026-12-11: **520 of the 3168** blue rows of the
active area; 514 of 3088 is the count inside the narrower range the round's script classed, sensor
rows 101 to 6275, where the two lists are identical. The variance factor depends on ISO: 0.56 to 0.59
at ISO 100 (the profile keeps 0.59) and about 0.537 from ISO 400, where the second conversion gain
starts.
[reviews/p6.md](../../../experiments/frontier-impl-2026-12-10/reviews/p6.md), question 1 and finding
3; MEASURED on five flat sets at four ISOs.) Every site of such a row is affected alike. That is
what rows of phase-detect sites which the camera fills in would look like (ARGUED; not checked against
any document
for this body). In a four-shot group every scene point gets its blue from exactly one member, so the
filled rows reach the assembled plane as pairs of adjacent rows, about one row in six.

**Evidence.**

- MEASURED by the reviewer, not independently checked: on pairs of the lit defocused field at ISO 100,
  blue's noise variance over twice its level by blue row modulo 3 reads 0.396 / 0.314 / 0.396, and the
  low class shares noise with the green beside it (+0.050) and above it (+0.043) where ordinary rows
  share nothing (+0.001). Blue's fitted gain of 0.362 DN/e- is an average over the two kinds of row.
- MEASURED here, rows classed blind with no period assumed (a row is special when its variance over
  level is under 0.80 of the running median of its 19 neighbours), on the flat frames at ISO 100, 320,
  800 and 3200, two exposures each:
  - 514 special blue rows, 16.65 % of the blue rows, the same 514 rows in every one of seven sets (no
    row in one set only). Gaps between them: 3, 6, 9 and 12 blue rows (151, 226, 122 and 14 times).
  - Their variance over level is 0.54 to 0.58 of the neighbours' (5th to 95th percentile 0.52 to 0.60);
    all other blue rows read 0.98 to 1.03.
  - The photon-transfer slope of the special rows is 0.2315 DN/e- against 0.394 for ordinary blue rows
    at ISO 100 (1.75 against 3.26 at ISO 800). Ordinary blue rows agree with red (0.398) and green
    (0.403): one gain, as it must be.
  - Shared noise of a special blue site (correlation coefficients at ISO 100, two exposures): with the
    green beside it 0.11 to 0.12, with the green above and below 0.09, with the blue two sites along
    the row 0.13 to 0.14 and four sites along 0.10 to 0.11, with the blue two rows up and down 0.16 to
    0.17. Ordinary blue rows: 0.000 to 0.010. Placebos (a green two rows further, a green three sites
    along): 0.000 to -0.017.
  - It is the whole row: the special-over-ordinary ratio is 0.534 to 0.537 in each of 16 blocks of
    columns, the per-site variances form one hump, and no column period from 2 to 96 stands out (60
    frames, 30 pairs).
  - Controls that must show nothing: red and both greens have no row under 0.93 at any setting, and at
    blue's special rows they read 0.98 to 1.01 of their neighbours.
- Not measured: what the camera's fill is (how much of a special site's value is its own light), whether
  a finished master shows a row pattern in blue, whether other bodies of this model have the same rows,
  and the pattern under the lens's real picture rather than a flat field.

**Specification.** Measure first; each use behind its own default-off switch.

1. *The map.* `pdaf_rows.py rows <flat tags>` writes the list of special rows. It goes into the camera's
   data profile as `filled_sites`: colour, the list of sensor rows, and the measured variance factor.
   The Setup page's flat step can make it for another body. A body with no map behaves as today.
2. *What the fill is.* From sixty flat frames regress each special site's temporal residual on its
   neighbours' residuals (the eight above, and its own level). The coefficients are the camera's fill
   kernel and say how much of the value is the site's own light. If the own share is under a quarter
   the sites are treated as missing in step 4; otherwise as measurements with a known kernel. One
   script, no capture beyond the flats.
3. *Noise model* (`STREHL_FILLED_SITES = off | noise`). The injected noise model takes the map: a
   filled site's variance is the measured factor times a plain site's, and blue's gain is fitted on
   plain rows only. Every consumer of the model inherits it: the fold's noise gate, P2's hit test (a
   filled site must be judged against its own variance, or it is never a hit and its neighbours often
   are), P5's dark map (the pattern is measured per site class).
4. *Assembly* (`STREHL_FILLED_SITES = assemble`). In the exact assembly of
   [P4](#p4-the-four-shots-of-a-group-measure-where-they-landed-and-assemble-them-exactly) a filled
   sample is left out of the design, or kept with its kernel, as step 2 decides. Blue at those scene
   points then comes from the neighbouring blue samples of the same group with the design's own noise
   figure, which the fold receives. Under today's assembly nothing changes.
5. *The fold's blue* ([F3](fold.md#f3-red-and-blue-at-their-own-focus)). Where blue is elected on its
   own energy, the energy is read with the filled rows left out, so that a row whose detail is the
   camera's interpolation does not vote.
6. *First, is it in a picture?* On one four-shot group rendered as a single plane and on one master:
   the mean of blue's row-direction fine-detail power folded by the map (rows that received a filled
   sample against rows that did not), on in-focus tiles. If the two differ by less than 2 % in a master
   the item stops at step 3.

**Acceptance.** Step 1: the map from two different flat sets is the same list. Step 3: the hit test on a
flat pair flags filled sites at the rate it flags plain ones (today's rate on those rows stated first);
blue's fitted gain within 2 % of green's. Step 6's reading stated for a single plane and for a master.
Steps 4 and 5 only if step 6 shows more than 2 %: blue's B3 power on rows with a filled sample within
1 % of the other rows', no change in green or red, `off` byte-identical, GPU and CPU fold.

**Cost.** A list of 514 numbers in a profile. Step 3: one multiply per blue site of a mapped row in the
noise evaluation. Steps 4 and 5: not measured.

**Amended (2026-12-11): P6 as built.** From lane p6
([p6.md](../../../experiments/frontier-impl-2026-12-10/p6.md)), its review
([reviews/p6.md](../../../experiments/frontier-impl-2026-12-10/reviews/p6.md)) and the integration
([integration.md](../../../experiments/frontier-impl-2026-12-10/integration.md), "One camera data
profile" and "The filled rows' variance by ISO").

- *The count.* The map holds **520** filled rows of the **3168** blue rows of the active area (16.4 %),
  the same at ISO 100, 400, 1600 and 6400 and in every member; an independent estimator finds exactly
  those rows and no others. "514 of 3088" above and in the plan is the round's narrower range.
- *The profile.* The map lives in the camera's one data profile, `crates/strehl-core/profiles/
  ilce-7cr.toml` (`filled_sites`), the same file as C1's exposure section; there is no JSON profile.
- *The variance factor by ISO.* `[[filled_sites.by_iso]]`: ISO 100 to 320 keep the photon factor 0.59
  and the read factor 0.79 measured at ISO 100; from ISO 400 both are 0.537 (the mean of the review's
  0.541, 0.534 and 0.535 at ISO 400, 1600 and 6400). The same flats read 0.574 at ISO 100 and the base
  pair was kept (reviews/integration.md, question 4).
- *Step 4.* Under the exact assembly a filled site must be left out of the designs that would read it,
  by its absolute sensor row, and the design solved again without it. Treating it as a clipped sample
  (nearest samples) would drop most blue sites to the nominal estimate
  ([reviews/p4b.md](../../../experiments/frontier-impl-2026-12-10/reviews/p4b.md), question 7). Not
  built.

**Risks.** The map differs between bodies or firmware (it is per profile, and step 1 is cheap). The rows
may be filled differently where the picture has detail than on a flat field (step 6 is on a picture).

**Falsified by.** Step 6 reading under 2 % in a single plane as well as in a master: then the rows are
a matter for the noise model only. The reading "phase-detect rows" is not what the item rests on.

**Depends on / interacts with.** [P2](#p2-single-frame-photosite-hits-and-the-noisy-site-map),
[P4](#p4-the-four-shots-of-a-group-measure-where-they-landed-and-assemble-them-exactly),
[P5](#p5-the-pattern-the-planes-share-a-stored-dark-map-with-a-fitted-scale-and-the-flat-field-on-the-device),
[F3](fold.md#f3-red-and-blue-at-their-own-focus), C1's camera profile.
