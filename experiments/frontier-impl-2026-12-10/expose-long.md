# Lane expose-long: 3.2 s at step 20 against 1 s at step 9, on today's build

Worktree `C:\strehl-scratch\impl\wt\expose-long`, branch `impl/expose-long`, from e460c0ab6 (main be54380fd,
candidate 7's code, plus the brief). Brief: `briefs/expose-long.md`. Scripts, logs and pictures are in
[expose-long/](expose-long/). A measurement lane: no product code changed, so no switch and no byte check.
Reviewed: see the note below.

**Review, 2026-12-13** (`reviews/expose-long.md` on `impl/review-expose`, 8c6a7cfa7). The answer stands, with
these corrections, which take precedence over the sections below where they differ:

- Detail is level, 0.99 to 1.01 of the 1 s arm, not 1.02 to 1.05. The excess this record reads is the
  restoration lifting the long arm 1 to 3 % more than the short one.
- Noise power is 0.68 to 0.71 of the 1 s arm.
- The old "third" of `pair.md` is reproduced with the `witness` gate, which confirms its cause.
- The clipped glint cores render white at a normal display transform in both arms. "Capped and pale" in
  section 4 and `3-glints.png` is only visible at this record's low gain; it is not a visible loss.
- The restoration's report shows weaker red and blue restoration on the 3.2 s stacks. Cause not found.
- The planner change of section 10 may stay behind its switch, but its rung on every plane fails on the
  scarab: the rule keeps 1 s and gives up 0.70 of the noise power for cores that are white either way. The
  reviewer would put rungs on every second plane by default, none for isolated glints, and on every plane
  only where a measured loss in clipped body areas needs it. The code is not changed yet: tonight's D1 and
  D3 (section 9a) decide it.

## The plain answer

**Shoot 3.2 s at step 20: yes, when today's base exposure is short (about 1 s or less), and with highlight
rungs if the glints matter. On today's build it no longer comes out softer.**

- **Detail is level or better.** On the scarab pair as the owner's install renders it (store seeded), the
  3.2 s capture carries 1.03 / 1.02 / 1.03 of the 1 s capture's detail amplitude in the protocol's bands B1 /
  B2 / B3 (B3 read below the cutoff), and the replicate 1.05 / 1.03 in rings 2 and 3. The old 0.89 to 0.91 is
  gone. MEASURED.
- **Noise power is the light's share, not a third.** 0.69 to 0.79 of the 1 s arm's on dark and smooth tiles
  (rings 2 and 3), 0.72 to 0.75 at arm level. The 0.32 to 0.36 of `pair.md` came from 1 s groups folded as one
  shot; under windows-first none is. MEASURED.
- **Why the restoration no longer decides it.** Under windows-first every stack of this pair is short of
  usable tiles: 7 on each 1 s stack, 2 and 1 on the 3.2 s stacks. With the owner's seeded store all five are
  restored on the same stored fit with a blend transfer of 1, so both arms get the same lift (1.13 / 1.25 /
  1.37 on texture, same capture on and off, within 1 % between arms). With a fresh cache none is restored, and
  the arms are again level. MEASURED.
- **What the long arm loses: glint cores.** About 30 green photosites a frame clip at 3.2 s, at most one stop
  over the range; nothing clips at 1 s. Without rungs the brightest glints are capped and whiten. A rung on
  every second plane would carry all of them, for about 15 % more capture time. MEASURED (counts), DERIVED
  (the rung cost).
- **When it pays.** The gain is the shutter's share of each group's time against the 0.78 s a shot the camera
  spends. From 1 s to 3.2 s that is 0.70 in noise power (as measured). From a 2 s base it would be about 0.89
  (DERIVED). So it is worth it over short bases, not over bases near 2 s.
- **Movement** costs the long arm nothing measurable on a quiet stand. Under the furnace both exposures lose
  alike (ARGUED from the kept records; section 5).

## 1. Inputs, build and renders

**Build.** `cargo build --release --locked -p strehl-cli` in the worktree, `CARGO_BUILD_JOBS=8`,
`CARGO_INCREMENTAL=0`, line-tables-only debug, NASM on `PATH`; exit 0; "Compiling strehl-*" for 7 crates
(`results/build.log`). `strehl 0.1.0-alpha.6 (e460c0ab6cb7)`, `strehl.exe` SHA-256 `6ce235ec...`. The archive
tool for RAW counts: `-p strehl-raw-codec`, exit 0 (`results/build-codec.log`). VERIFIED.

**Captures** (`C:\strehl-scratch\impl\rig\caps\`, read only; lane pair's tags; all f/8, ISO 100, no ladder):

| Tag | Folder | Shutter, step, planes | Session | Still? |
| --- | --- | --- | --- | --- |
| B1 | `stack-1796946742382-8919` | 1 s, 9, 32 | 1 | still |
| B2 | `stack-1796947486220-8919` | 3.2 s, 20, 15 | 1 | still |
| B5 | `stack-1796952361956-8919` | 1 s, 9, 32 | 2 | still |
| B6 | `stack-1796952647213-8919` | 1 s, 9, 32 | 2 | still |
| B7 | `stack-1796952883206-8919` | 3.2 s, 20, 15 | 2 | still |

"Still" is `frame-blur.md`'s whole-stack verdict (round 3, "The verdict on stacks known still and known
shaken"): B1 to B6 read 0.964 to 0.984 against B7 at the same focus, no false alarm, and B7 is that
reference. MEASURED there, not here. The beetle's stacks of night 3 are in section 6.

**Renders** (`scripts/render.py`, `scripts/queue.sh`): the desktop's environment for a four-shot capture (as
lane pair's, checked against `crates/strehl-ui/src/jobs.rs` at this head), a fresh private cache per render,
the GPU lock and queue per render, at least 35 GB free before each, below-normal priority. Three arms per
capture:

- `-d`: the cache seeded with `restore-gear/results/round5/store-product-screened.json` (the product stack's
  screened fit, green 0.464 at focus 56 270). This is the record the owner's store was seeded with
  (`rig-night3.md`, "Candidate 2 installed", seed 1); his second seed (59 814) lies 3 454 units from this
  pair and cannot be read for it. So `-d` is what the owner's install does with these stacks (ARGUED from
  `nearest_screened`'s 1 000-unit window).
- `-f`: a fresh cache, nothing stored (a new install, or a focus with no seed).
- `-nr`: `STREHL_OPTICAL_RESTORE=off`.

15 renders, every exit 0, every capture listing unchanged (`results/renders.txt`). GPU fold. Rough wall 20 to 43
s each, with other lanes' renders interleaved through the queue; not timings.

**Consistency** (VERIFIED, not independent evidence): B5-f `ddec7534`, B6-f `bb75ee66` and B7-f `65991461` equal
restore-gear's round 5 windows-first masters; B6-d `08dde7c0` equals restore-gear's "first" render on the
product's screened fit.

What each render did (`results/summary.log`, `results/lines-*.txt`):

| Capture | Groups: assembled / rebuilt / one shot | `-d` restoration | `-f` | Designed rise (`-d`) |
| --- | --- | --- | --- | --- |
| B5 | 25 / 7 / 0 | ON, stored fit; 7 usable tiles | not restored (7 tiles) | x6.91 |
| B6 | 23 / 9 / 0 | ON, stored fit; 7 | not restored (7) | x6.81 |
| B1 | 30 / 2 / 0 | ON, stored fit; 7 | not restored (7) | x6.95 |
| B7 | 12 / 3 / 0 | ON, stored fit; 2 | not restored (2) | x6.10 |
| B2 | 8 / 7 / 0 | ON, stored fit; 1 | not restored (1) | x5.80 |

Every `-d` render: cutoffs R/G/B 0.414 / 0.464 / 0.534 from the stored fit, blend transfer set to 1, target
0.70 px. One rule on both arms. No group of either arm is folded as one shot (lane pair had 7 to 10 of 32 at 1
s). MEASURED.

## 2. The pair, measured

### The instrument and its controls (run first)

`scripts/masters.py` is lane pair's instrument unchanged except the scratch path, three added rings (the
protocol's B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.41 cycles/px, B3 cut below the cutoff: the stored green
cutoff is 0.464, the DERIVED physical one 0.41 to 0.43), and plants that take their tags. The tiles are lane
pair's `tiles.json`, chosen before any of these renders existed (655 subject tiles: 218 dark, 218 smooth, 66
lit texture, 32 in span). `scripts/measure.py` reads them (`results/measure.log`). The run's last step, writing
`measure.json`, failed on a float32 (exit 1) after every line of the log was written; the log is the result.
Its "S/N" lines (pooled sums over a class) are not used: a few tiles dominate the sums and they go negative
where the cross power does.

| Control | Input that must fail | Reads | Verdict |
| --- | --- | --- | --- |
| Noise plant: white noise added to B6-d | expected rise | smooth 1.119 / 1.272 / 1.495 against 1.120 / 1.273 / 1.498 expected; cross 1.00 | pass. MEASURED |
| Blur plant: [1 2 1] on both repeats | must fall | 0.863 / 0.465 / 0.173, B3 0.077 (ring-mean `|H|^2` 0.783 / 0.424 / 0.135 / 0.054) | pass. MEASURED |
| Capture-level transfer: B7-d blurred by [1 2 1] | must fall | 1.022 -> 0.841 (ring 2), 1.019 -> 0.652 (ring 3) | pass. MEASURED |
| Flat-ROI: same capture restored over unrestored, smooth tiles | - | amplitude 0.999 / 0.98 to 1.08 (rings 1, 2); ring 3 has no signal there; own power +3 / +7 / +15 % (B5) | detail kept; the gate lets some noise through. MEASURED |
| Amplitude null: B6-d read as the long capture, against (B5-d, B1-d) | - | 0.996 / 0.981 (rings 2, 3); B3 0.974 | within 2 to 3 %. MEASURED |
| Noise null: the same, dark tiles | - | 0.981 / 0.972 (rings 2, 3) | within 3 %. MEASURED |

### Detail (lit texture, amplitude 3.2 s over 1 s)

| Reading | Rings 2 / 3 | Bands B1 / B2 / B3 |
| --- | --- | --- |
| B7 against (B5, B6), `-d` | **1.022 / 1.019** | 1.028 / 1.021 / 1.025 |
| B2 over B1 at capture level, `-d` (0.972 / 0.970 over 0.926 / 0.939) | **1.05 / 1.03** | |
| Arm level, A = (B1, B6), B = (B2, B7), `-d` | 1.061 / 1.038 | 1.076 / 1.053 / 1.057 |
| B7, `-f` (both unrestored) | 1.003 / 1.005 | 1.013 / 1.004 / 1.009 |
| B7, `-nr` | 1.003 / 1.005 | 1.013 / 1.004 / 1.009 |
| Arm level, `-f` / `-nr` | 1.024 / 1.009, 1.024 / 1.011 | 1.048 / 1.018 / 1.017, 1.048 / 1.018 / 1.037 |

MEASURED. Against the 0.97 line of C1's acceptance: passes in every arm and band.

### Noise (dark and smooth tiles, power 3.2 s over 1 s, at matched tone)

| Reading | Dark, rings 2 / 3 | Smooth, rings 2 / 3 | Dark, bands B1 / B2 / B3 |
| --- | --- | --- | --- |
| B7 against (B5, B6), `-d` | **0.787 / 0.700** | 0.770 / 0.690 | 1.064 / 0.765 / 0.705 |
| B2 over B1, `-d` (0.849 / 0.762 over 1.103 / 1.008) | 0.77 / 0.76 | 0.75 / 0.75 | |
| Arm level, `-d` | **0.732 / 0.727** | 0.744 / 0.732 | 0.740 / 0.730 / 0.725 |
| Arm level, `-f` and `-nr` | 0.727 to 0.728 / 0.722 | 0.744 / 0.732 | 0.725 to 0.726 / 0.726 / 0.715 |
| Light alone (lane pair, first shots only) | 0.70 / 0.70 | 0.72 / 0.73 | |

MEASURED. The restoration lifts both arms alike on these tiles, so these ratios are at matched transfer (the
flat-ROI row and the same-capture lift: B7 1.134 / 1.255 / 1.384, B5 1.135 / 1.249 / 1.371 on texture).
Against C1's line (at most 0.85 on dark and smooth): passes in rings 2 and 3 and every band at arm level.

**Ring 1 at capture level is not noise.** B7's own residual against (B5, B6) reads 1.06 to 1.23 in ring 1 and
band B1, and on texture 1.6 to 1.9 in rings 1 and 2, in every arm alike. The arm level, where both arms span
the session gap, reads 0.74. Something low-frequency differs between the step-20 capture and the step-9 pair
(the planes the fold blends out of focus, or the lamp's level); it is not the long exposure's grain. The
cause is UNVERIFIED. It is why the texture "detail over noise" at capture level is not used here.

### Depth between the coarse planes

Far tiles (5 to 10 units from the nearest step-20 plane) over near ones, amplitude against the 1 s arm, using
lane pair's per-tile distances: B7 `-d` 0.990 / 0.990 (rings 2, 3), B3 0.986; B2 `-d` 0.987 / 0.985, B3 0.980;
`-f` and `-nr` 0.996 to 1.005. MEASURED. C2's formula predicts 0.975 at the worst half step (10 units, coherent
width 44 units; DERIVED). The restored renders lose 1 to 2 % at the far tiles that the unrestored ones do not;
within the null's 2 to 3 %.

### Against the records this lane was asked to read

- **`pair.md`'s "about a third of the noise power"** was today's gate in its day: 7 to 10 of 32 one-shot planes
  at 1 s. Its own exact-assembly arm read 0.72 to 0.77, which is what windows-first gives now (0.72 to 0.75).
  Its estimator stands; the arm it measured no longer ships.
- **Its "10 % less detail"** was a lift on one arm only. The amplitude-by-cross-power estimator counts the
  restoration's linear lift as detail; with the lift on both arms the deficit is gone, and with it off on both
  it never existed (pair.md 1.01 to 1.04; here 1.00 to 1.01). Detail over noise, which a linear lift does not
  move, favoured the long arm throughout.
- **`restore-bright.md`'s refusal** (mass 4.5 against 12, round 2) is moot for this pair today: its evidence gate
  is not on main, and the short path takes the stored fit. The fragility it found remains for one case
  (section 4).
- **`step-gap.md`** measured step 20 within 3.4 % on thin structures against a dense 1 s stack, restoration off.
  Its arms share frames with its reference, which favours agreement in noise, not in the loss it reports; its
  null (disjoint halves) is the stricter pair, so its margins are conservative. On the real step-20 captures
  here, far over near is at least 0.98 (above). The two agree with C2's DERIVED 2.5 % at the worst half step.
  Not re-run.

## 3. Pictures

Native crops, 384 px, no resampling, each capture cut at its fitted affine shift rounded to whole pixels and
divided by its exposure scale (1 s units). One display transform per picture: value times the stated gain over
0.12, clipped, gamma 1/2.2. A = B6-d (1 s, as installed), B = B7-d (3.2 s, as installed). Places are lane
pair's, chosen by rule before these renders; the glint place is where B7's RAWs clip (405 of its 449 clipped
sites lie in this window; `scripts/glint_place.py`). Origins in the JSON beside each (`scripts/crops.py`).

- `expose-long/pictures/1-dark-texture.png` (gain 4; A origin y 3777, x 8383): look at the grain in the
  defocused right half. B is smoother; the in-focus scale dots on the left are alike.
- `expose-long/pictures/2-lit-texture.png` (gain 1; A origin y 961, x 6079): the head's scale dots. Alike;
  B a little cleaner on the dark ground beside the hairs.
- `expose-long/pictures/3-glints.png` (gain 0.125; A origin y 1025, x 6143): the glinting band down the
  middle. In B the brightest dots are capped and pale; in A they keep their colour.
- Also `4-far-depth.png` (gain 1): the tile farthest from a step-20 plane (d = 9.8 units). Alike.

What I see is ARGUED; the files are VERIFIED by their JSON.

## 4. Highlights

`scripts/clip_count.py` restores each member-1 RAW from its archive into scratch, decodes it with rawpy and
counts sites at or over 0.98 of the range (black 512, white 15 360) and over 0.8 (the restoration's near-clip
level). For a 1 s capture it also counts what a 3.2 s frame of the same scene would reach: the sites whose
level / 0.3125 reaches 0.98, with how far over in stops. `results/clip-*.json`.

| Capture | Member-1 frames | Green clipped | Green over 0.8 | Red, blue clipped | Brightest |
| --- | --- | --- | --- | --- | --- |
| B7, 3.2 s | 15 | 449 (30 a frame) | 1 559 | 0, 0 | 1.000 |
| B2, 3.2 s | 15 | 486 | 1 695 | 0, 0 | 1.000 |
| B6, 1 s | 32 | 0 | 0 | 0, 0 | 0.622 |
| B6 read at 3.2 s | 32 | 1 038 (32 a frame) | 3 518 | 0, 0 | 1.99 |

- **The control:** B6 read at 3.2 s predicts 32 clipped green sites a frame; B7 has 30, B2 32. The two counts
  agree, so the scaling reads what a long frame clips. A rerun of B7 gave the same totals. MEASURED.
- **What clips:** green only, about 30 sites a frame out of 30 million, all in the glinting band of the head
  (405 of 449 in one 384 px window). MEASURED.
- **How far over:** read on B6, 860 of those sites lie within half a stop over the range, 99 between half and
  one stop, none beyond one stop. MEASURED.
- **What a rung would recover:** all of it, with any rung of about a third of the base or shorter (1 s or
  less: B6 is such a rung, its brightest site at 0.62; a 1.6 s rung would leave the hottest at 0.995). The pair
  has no ladder, so none is recovered here: in the finished 3.2 s picture the glint window's green tops out at
  0.40 (1 s units) against 0.91 in the 1 s picture. MEASURED (the values); what the picture loses is in
  `3-glints.png`.
- **What a rung costs at equal time** (DERIVED from the camera profile's cadence, 0.78 s a shot and a 4.6 s
  floor a group): a rung group on every second plane, 8 groups at the floor, about 37 s on 239 s (+15 %); on
  every plane about 69 s (+29 %). That time could instead buy planes; at step 20 nothing is gained from more
  planes in detail (pair.md, step 14), so the rung is the better use only if the glint cores matter.

## 5. Movement

From the kept records; nothing new was captured.

- **Quiet stand, this pair.** Every frame of B2, B3 and B4 (3.2 s) reads 0.978 to 0.984 against B7 at the
  same focus, B1, B5 and B6 (1 s) 0.964 to 0.973 (`frame-blur.md`, "PC load, redone with W"). All are
  inside the still range. MEASURED there.
- **The same exposures in the stillness probes** (capture.md, C1 step 4): 0.987 of the band-2 amplitude at 1
  s, 0.982 at 3.2 s, 0.975 at 4 s on a quiet stand; with the furnace running 0.89 at 1 s and 0.91 at 3.2 s.
  MEASURED there.
- **The beetle (night 3):** n1 (1 s) still, n2 (3.2 s), n3 (1 s) and n4 (3.2 s) shaken: 0.909, 0.885 and
  0.912 against n1 (`frame-blur.md`). The 1 s stack n3 was the most shaken. The disturbance decorrelates in
  under 1.5 s (`frame-blur.md`, "Time scale"), shorter than both exposures, so both average it alike.
- **Placement in a group.** The 3.2 s groups rebuild more often (3 and 7 of 15 against 2 to 9 of 32), and a
  rebuilt plane carries 1.0 to 1.5 times an assembled plane's variance. The measured noise sits at the
  light's share (above), so the cost is within the reading. MEASURED (counts and noise); ARGUED (that the
  rebuilds cost little).

So on these records the long arm loses no more to smear than the short one, quiet or not. What decides a
shaken stack is the disturbance (C8's hold), not the shutter. ARGUED from MEASURED.

## 6. The second pair (the beetle, night 3): what it can and cannot say

Not re-rendered. Its arms are not equal-time: both are 32 planes at step 9, so the 3.2 s stacks took about
twice the time. Its smear differs between arms (n1 still, n2 shaken), so pair 1-2 says nothing about exposure
(the brief's own rule). Pair 3-4 is shaken on both sides, n3 more. What it does show (`restore-gear.md`, R9,
on a build before windows-first became the default): on a matte subject every stack is restored on its own
fit, 0 to 3 planned tiles near clipping at 3.2 s, no site clipped, and ring-3 noise 0.28 to 0.38 of the 1 s
arm at the same step (the light alone, 0.31). It supports section 5's reading of the furnace, and nothing
about the equal-time trade.

## 7. What is left, and the smallest fix

**Nothing in this pair is softer, so nothing was built.** One case remains in which the long arm would come
out softer, and the code allows it today:

- A subject where the 1 s stack has 8 or more usable tiles (so it measures its own cutoff and is restored),
  the 3.2 s stack has fewer only because glints put tiles near clipping, and the store holds no screened fit
  within 1 000 focus units. The 3.2 s stack is then not restored and the 1 s stack is. This is the asymmetry
  of the old pair, which today's gate removed here by making both arms short. ARGUED from the code paths
  (`restore-gear.md`, section 1) and this lane's tile counts; not observed on either subject.
- The lift it would lose is the restoration's 1.25 / 1.37 in rings 2 and 3 (same capture, on over off).
  MEASURED here as the size; the case itself is not measured.
- **The smallest fix, not built:** when a stack is short only because of near-clip tiles and the same session
  holds a stack of the same gear within 1 000 units that measured its own fit and passed the screen, take
  that fit. This is the existing short path with one more source; it needs the screen to pass on a stack of
  8 to 12 tiles, which the screen currently refuses (fewer than 8 effective tiles). Restore-bright's spare
  tiles are not the fix (its review: biased, weightless tiles). The architect's choice; see the end.

## 8. What the planner would need to choose the long exposure (item 6)

A design only. Nothing was built: the owner can already shoot this pair by hand, and the change that matters
is a default the owner decides.

- **Today, by hand:** "Body first" (the survey's `advice.body_first`, off by default) gives a base up to two
  stops over the full exposure while at most 1 % of the body's sites reach the fusion's hand-over, with a
  highlight group on every plane, held by the stillness check's longest still exposure
  (`capture-measure.rs`, `body_first_choice`). The step is set separately: by hand, or C2's
  `plan.step` (0.45 of the measured coherent width: 20 units here). Body first plus step 20 is this lane's
  B arm with rungs.
- **What C1 (`plan.exposure`) would need** (14.1 of the plan already says most of it; nothing here changes
  it): its base-ISO candidates bounded by `advice.body_first`'s shutter instead of 1.02 times the full
  exposure; each candidate's rungs costed in `d(T)` (on every plane for body first, every second plane
  otherwise); the candidate's step taken from C2's width so equal time is kept by planes, not by adding
  time; and the detail floor read from a probe at or near the candidate's shutter, not extrapolated.
- **The readout it should show:** the light per capture second against today's (the duty cycle), the rung
  time, and the glint share that clips. From this pair: at a 1 s base the trade is 0.70 in noise power for
  +15 % with rungs on every second plane; at a 2 s base about 0.89 (DERIVED: 12.8 s of 15.9 s a group against
  8 s of 11.1 s), not worth rungs.
- **Not small**, because it changes the candidate loop, its costs and its probe rule together, and it is a
  default-facing choice. So it stays a design.
- (Later the same day the root asked for it to be built behind `plan.exposure`; section 10 has what was
  built.)

## 9. Captures for a night session (none is a blocker)

Each at f/8, ISO 100, four-shot, the heater held, the furnace off for 15 minutes first, the lamp settled.

1. **The missing case of section 7:** a glinting subject at a focus far from 56 270 and 59 814, with a 1 s
   step-9 stack and a 3.2 s step-20 stack of the same span, back to back, then the 3.2 s again. Read the
   restoration's usable tiles in each. If the 1 s stack has 8 or more and the 3.2 s fewer, this is the case.
2. **The same pair at today's planner exposure:** the survey's `accept` shutter (expected 1.3 to 2 s on the
   scarab) at the step the calibration sets, against 3.2 s step 20 with a rung on every second plane, at
   equal capture time. That is C1's real acceptance; this lane's 1 s arm was held by hand.
3. **A second matte subject still on both arms**, equal time, to replace the beetle pair.

### 9a. Tonight's list (2026-12-13 to 14, the beetle on the stage)

Asked by the root for the rig lane after 02:30; this lane does not touch the rig. All at f/8, ISO 100,
four-shot, error correction as the owner's, the beetle's span of night 3 (62 599 to 62 878, 280 units),
shot back to back so one standing hold covers them (its 15-minute settle counts once, before the first).
Times from the cadence measured on the scarab pair: a plane costs 4 T + 3.1 s, a rung group of 4 shots
4 t + 3.1 s (DERIVED; a retake adds one group).

| # | Arm | Shutter | Step | Planes | Rungs | Minutes |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | A1 | 1 s | 9 | 32 | none | 3.8 |
| 2 | B1 | 3.2 s | 20 | 15 | none | 4.0 |
| 3 | C1 | 3.2 s | 23 | 13 | 4 x 0.4 s on every second plane (7 groups) | 4.0 |
| 4 | D1 | 5 s | 20 | 8, the middle of the span (62 669 to 62 809) | 4 x 1.6 s on every plane | 4.4 |
| 5 | C2 | as C1 | | | | 4.0 |
| 6 | B2 | as B1 | | | | 4.0 |
| 7 | A2 | as A1 | | | | 3.8 |
| 8 | D3 | 5 s | 20 | the same 8 as D1 | 4 x 1.6 s on every second plane (planes 1, 3, 5, 7) | 3.7 |
| 9 | A3 | as A1 | | | | 3.8 |
| 10 | B3 | as B1 | | | | 4.0 |

About 40 minutes of shooting, about 45 with the moves between captures. (Revised on 2026-12-13 after the
review: D2, the same planes without rungs, became D3; a render of D1 with the highlight fusion off gives the
no-rung case.)

- **What each settles.** A against B: the equal-time pair on a second, matte subject. A against C: the same
  with the rungs' time counted (C holds 240 s by a step of 23). D1 against D3, each rendered
  with the highlight fusion on and off (`STREHL_HIGHLIGHT_FUSION=off`, the base exposure alone): what rungs
  recover where the base clips, on every plane against every second plane. This is the evidence that
  chooses the rung policy (night 3 read the beetle's top near 0.8 of the range at 3.2 s, so 5 s clips it;
  1.6 s holds anything up to three times the range). D against B over the same planes: the cost of the longer base.
- **Drift and movement.** The order A B C D C B A runs each arm on both sides of the middle, so a steady
  drift cancels between repeats; the repeats of each arm are its null. Every frame is kept, so
  `frame-blur`'s whole-stack verdict can be read on each capture: an arm pair whose stillness differs is
  not read for exposure.
- **Drop first if the night is short:** 9 and 10 (the third repeats), then 5 (C2), then 8 (D3; without it
  the rung policy is not decided). The least that still answers: 1, 2, 3, 6, 7 (about 20 minutes).

## 10. Built: a base past the full exposure, behind `plan.exposure` (the root's ruling)

Built on the root's ruling after the first hand-off. Desktop planner code only
(`crates/strehl-ui/src/capture-exposure-rule.rs`, about 150 lines added), tests in
`capture-exposure-rule-tests.rs`. Nothing in the engine, the host or a file format changed.

**What the rule now does, only with `plan.exposure = by-capture-time`:**

- **Candidates past the full exposure.** At the survey's ISO, the offered shutters longer than the full exposure
  (the body's top at 0.8 of full scale) up to the survey's body-first ceiling (`advice.body_first.s`: at most
  1 % of the body's sites reach the fusion's hand-over), and within the stand's measured stillness range (the
  existing cap: 1.3 s where nothing is measured). Without the survey's ceiling, nothing past the full exposure is
  considered, as before.
- **Only with the step from the measured width.** They are considered only when `plan.step` gives the step from
  C2's width; otherwise the plan says so in one line ("a base past the full exposure is considered only with the
  step from the measured width (plan.step), which holds the capture time").
- **The rungs cover what it clips, and are paid for.** Each such candidate carries a highlight group on every
  plane: first the rung that reads the clipped body sites below the hand-over, an offered shutter at most
  `COVER` = 0.75 / 0.8 of the full exposure, the cheapest by the camera profile's cadence (the longest at that
  cost); then the survey's own shorter rungs, as today. Their time is in the candidate's duty, `d(T)`.
- **Capture time held.** Such a candidate is admitted only if its capture time at the plan's step is at most
  `TIME_HELD` = 1.02 times the as-today plan's (today's exposure at today's step, its rungs every second
  plane). The existing detail line (with the step's cost) and the light floor apply to it unchanged.
- **The plan it gives:** `UseExposure` with the base shutter, the covering rung as the highlight group, the
  survey's shorter rungs as the ladder and `every` 1. The readout gains a row "Past full exposure": the stops
  over the full exposure and the rungs, or "not chosen; considered up to ..." with how many were refused for
  time.

**Design choices made here** (recorded, not the owner's): every plane for the covering rung, because the
clipped body sites are in focus on every plane (as Body first does; every second plane would read them up to
one step from focus, 0.90 of the finest band at the scarab's width, under the 0.97 line); the cheapest rung,
because at the group floor any shorter rung costs the same time; 2 % for "held", the rule's own tie margin.

**What it means on the measured subject.** At the scarab's width (44 units, step 20 against today's 9) the rule
keeps today's exposure: the bases from 2 s up lengthen the capture once a rung group is on every plane, and 1.3
s and 1.6 s collect less light a capture second than today's 1 s after the rung. It chooses a longer base only
where the measured width allows a much coarser step (in the test, width 80, step 36: 3.2 s with a 1/3 s rung,
nine planes, inside today's time). DERIVED from the profile's cadence and checked by the unit test. This lane's
pair needed no rung for the body (nothing but 30 glint sites clipped at 3.2 s), so on that subject 3.2 s lies
within the survey's full exposure and today's planner may already reach it; the 1 s arm was held by hand. That
the scarab's full exposure is near 3 s is ARGUED (B6's brightest site at 1 s is 0.62 of the range), not read
from a survey.

**Automatic path and by hand.** Automatic: the rule above, on the survey and the stand's own record; the camera's
cadence from its data profile (or the user's `capture-camera.toml`, or the conservative default); nothing names
this rig. By hand: the owner holds the exposure and the step (`Held`), or turns on Body first and sets the step;
the rule then only shows its readout. A camera with no driver gets the same readout from its survey.

**Off is unchanged.** With `plan.exposure` off the rule is never called (`refresh_exposure_rule` returns at its
first line), so plans and journals are byte-identical by construction; the existing test
`switch_off_the_recorded_plan_is_unchanged` passes. With the switch on and no body-first ceiling in the survey
the choice is the same as before (tested: no past-full candidate, no new note, `every` 2). The new fields
(`Candidate.past_full`, `Candidate.rungs`, `Choice.ceiling_s`, `Choice.excluded_by_time`) are in-memory; the
two candidate fields are not serialised unless set. VERIFIED (code, tests).

**Checks** (each with `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, line-tables-only, `--locked`, NASM on `PATH`):

| Check | Result |
| --- | --- |
| `cargo test --locked -p strehl-ui --bins -- exposure_rule` | 29 passed, among them the new `a_base_past_the_full_exposure_holds_the_capture_time`; "Compiling strehl-ui"; exit 0 |
| Mutation control: the past-full candidates switched off in the code, the new test run | FAILED at its first past-full assertion (exit 101); the code restored and rebuilt |
| `cargo test --locked -p strehl-ui --bins` | 1830 passed, 0 failed, 58 ignored; exit 0 |
| `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` | "Checking strehl-ui"; exit 0 |
| `cargo fmt -p strehl-ui -- --check` | exit 0 (after formatting the test file) |
| Demo host (`scripts/demo_plan.py`): `strehl-capture-headless --demo` built from this head, scratch config, the plan the test chose (four shots, step 36 over 279 units, a rung on every plane) | 9 planes, a rung group and a base group on each (9 and 9 exposures), "Complete, 9 planes"; exit 0. The simulated camera offers only 0.6 s, 1/5 s and 1/10 s, so the shutters stood in at 0.6 s and 1/10 s. `results/demo-plan.json`. VERIFIED |

The new test's cases, each with its failing input first: without the measured step (none considered, the note
said); without the survey's ceiling (as before); the scarab's width (today's kept, 3 refused for time); a wide
width (3.2 s chosen, 1/3 s on every plane, its duty and capture time exact); the ceiling raised to 4 s (4 s
chosen); a stand with nothing measured (held at 1.3 s, where the rung costs more than it buys: today's kept).

**Not done:** a desktop run (the readout row is covered by the test's `rows()`, not seen in the UI); a survey
from the rig with a body-first ceiling past 1.3 s and a measured width (none is kept); timings (none needed:
no render path changed).

## 11. Night 5: the beetle's arms, read (2026-12-14)

The ten arms of section 9a and the product-path D1, shot 02:46 to 03:32 under one standing heating hold (settled 15
minutes, furnace off; `rig-night5.md` on `impl/rig-day2`, 9474e2be1). Scripts `expose-long/scripts/n5_*.py`;
results `expose-long/results/night5/`; the 20 masters were kept until the review re-measured them, then deleted
(see the end of this record).

**Review of this section, 2026-12-14** (`reviews/expose-long.md` on `impl/review-expose`, f5dd330a2, "Night 5").
It overturned the following, which take precedence below; the old figures stay, struck through or marked.

- **Noise.** My estimator (half a repeat difference within an arm) reads 0.52 to 0.59. Two three-cornered
  estimates on the low-signal tiles read 0.76 to 0.80. So the gain lies between those, and the smaller one, 0.76
  to 0.80 of the noise power, is the one to lead with. B is cleaner with the restoration off; as installed it
  is at most about 10 % cleaner.
- **Why the installed render is sharper.** The cause is the step, not the exposure. The fitted cutoff falls with
  coarser steps at the same 3.2 s: green 0.416 to 0.420 at step 23 against 0.424 to 0.440 at step 20. Restored
  at A's own cutoff, B carries 1.006 / 1.000 of A's detail.
- **The product path.** The "2 to 8 % more detail" was read through A1, a drift-affected partner. Through the
  settled pair it is 1 to 3 %, repeat size.
- **Why the D arms and the product D1 are not restored.** They have 8 planes over half the span, so no tile had
  half its depth cells confident. That is the plan's plane count, not the 5 s exposure. Night 5 does not show
  where exposure ends the restoration on the beetle.
- **The failing case.** A subject with broad specular areas and no stored fit within 1 000 focus units. There a
  longer base makes the restoration's tiles hot, and rungs do not bring it back. The planner's rule 3
  (section 12) keeps the base from that case.

### The answer

- **Equal time on a second subject (A, 1 s step 9, against B, 3.2 s step 20): the scarab result holds.** With the
  restoration off on both arms, in the finest band the null can read (B3, 0.30-0.38 cycles/px), B carries **0.76
  to 0.80 of A's noise power by the review's two three-cornered estimates, 0.52 to 0.59 by mine** (corrected: this
  line first gave ~~0.54 to 0.56, "the noise gain is larger"~~), at **0.97 to 1.00 of its detail** (the review: 0.96
  to 1.00), against a within-arm spread of about 10 % in noise and 2 to 3 % in detail. MEASURED. The light alone
  predicts 0.67 (DERIVED).
- **As the owner's install renders it, the restoration spends the gain.** It fits each stack's own cutoff, and the
  step-20 stacks fit about 10 % lower (green 0.42 to 0.44 against 0.47), so they are sharpened harder: B3 detail
  1.14 of A, B3 noise 1.05 to 1.30 of A. MEASURED. Sharper, not cleaner. (Corrected: the lower fit comes with the
  coarser step, not the longer exposure; the review.)
- **Rungs did nothing visible on this subject.** At 3.2 s about one green photosite a frame clips; at 5 s about 16.
  Fused against not fused: detail 0.99 to 1.00, fewer than 7 400 of 60 million pixels moved, and the crops at the
  place of largest change cannot be told apart. Every plane (D1) against every second plane (D3): the same, within
  the repeat. MEASURED.
- **Recommendation:** shoot 3.2 s at step 20 over a 1 s base on a still stand; not over a base near 2 s.
  Rungs on every second plane at most, none for isolated glints. The planner change is not ready to merge as built
  (it puts a rung on every plane); with the rung on every second plane, and none where the survey finds only
  isolated glints, it would be. (Built since, with the root's third rule: section 12.)

### Inputs, assembly and renders

- **Arms assembled** (`scripts/n5_arm.py`): the night's runs are survey-kind, every group its own "plane". Each arm
  is rebuilt in scratch in the product's form from the groups manifest (`results/night5/groups-manifest.tsv`, a
  copy): RAWs hard-linked, base groups renumbered as planes, each rung marked `highlight` at its base plane,
  `plan.highlight` written (C every 2, 0.4 s; D1 every 1, 1.6 s; D3 every 2, 1.6 s). Every group was matched to
  its manifest row by run order and checked on focus and exposure. Nothing was written into a capture folder;
  every render's arm listing was unchanged. VERIFIED.
- **The assembled D1 has the product D1's structure:** the same plan and highlight plan, ordinals and tiers. In the
  engine: all 8 planes fused in both, ratio 3.03 to 3.20 against 3.05 to 3.23, pinned sites 4 085 against 4 190.
  VERIFIED (manifests, render logs).
- **Build:** the installed candidate 10's CLI, a scratch copy (`strehl 0.1.0-alpha.6 (desktop-4d02a6766be6b4b2)`,
  SHA-256 `8cb96750...`, equal to `integration\c10\package\strehl-cli.exe`). The owner's restoration store, a
  copy (SHA-256 `e5fb8436...`, as found on the night); it holds no fit near the beetle's focus, so every beetle
  stack fitted its own. A fresh private cache per render, so each arm solved its own warp map (`STREHL_WARPMAP`
  names an existing sidecar to read; the cache is where a new map lands). GPU lock and the 35 GB floor per
  render; GPU fold only; no CPU-fold render.
- **20 renders, all exit 0** (`results/night5/renders.txt`): A1 to A3, B1 to B3, C1, C2, D1, D3 and the product
  D1 (P) as installed; D1, D3 and C1 with `STREHL_HIGHLIGHT_FUSION=off`; A1 to A3 and B1 to B3 with the restoration
  off. The first queue was stopped by me while it waited on free memory (other lanes' work held it under 35 GB);
  its remaining renders ran in a third queue under the same floor.
- **Restoration:** every A, B and C stack restored on its own joint fit; the D arms and P (8 planes) not restored,
  "0 usable in-focus tiles" (`results/night5/lines.json`). So the D comparisons are unrestored on both sides.
- **The subject drifted** about 14 px over the session, fastest at the start: A1 to B1 4.6 px in 4 minutes, A2 to
  A3 0.8 px in 8 minutes (affine fits, `results/night5/geom/`). MEASURED. A1 and B1, the first two captures, are
  the drift-affected repeats.

**Instrument** (`scripts/n5_measure.py`): lane pair's, applied through memory maps instead of tile files. 597
subject tiles of 256 px, chosen once on the mean of the six A and B renders before any ratio: 199 dark, 199 smooth
(the flat ROI), 120 textured. Each tile has a depth from A1's depth map and a distance to the nearest step-20
plane. Every tile is registered to A1's at 1/20 px. Bands B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.38 (below the
beetle's DERIVED green cutoff, 0.38 to 0.40). Noise is half a repeat difference within an arm; detail is a
capture's or an arm's cross power against the other arm's, over the reference arm's own. All captures were
taken in one session, so there is no session gap. The plants of sections 2 and 3 validated the same operators
on the scarab; none was re-run here. Full output: `results/night5/report2.log`.

### 1. The null first

Within each arm, restoration off (`report2.log`, "null, arm A-nr" and "B-nr"):

| Reading | Flat (smooth), B1 / B2 / B3 | Dark | Textured |
| --- | --- | --- | --- |
| A: each repeat pair's noise over the arm's mean | 0.36-1.45 / 0.90-1.06 / **0.98-1.03** | 0.24-1.48 / 0.64-1.19 / **0.97-1.05** | 0.27-1.41 / 0.55-1.25 / **0.91-1.13** |
| B: the same | 0.45-1.61 / 0.83-1.17 / **0.99-1.01** | 0.53-1.56 / 0.65-1.33 / **0.93-1.07** | 0.38-1.45 / 0.59-1.25 / **0.96-1.03** |
| Each capture's detail against its arm's other two | | | A 0.998-1.003 / 0.987-1.017 / 0.976-1.018; B 0.999-1.002 / 0.986-1.014 / 0.975-1.033 |

- **Noise can be read in B3 only.** There each repeat pair sits within about 10 % of its arm's mean, on flat tiles
  within 3 %. In B1 and B2 the pairs scatter from a quarter to one and a half times the mean: A2-A3 reads low and
  every pair with A1 or B1 high. That is the drift: the early captures differ from the late ones at low
  frequency. MEASURED (the cause ARGUED from the shifts).
- **Detail is repeatable within 2 to 3 %** in every band. MEASURED.
- **Restored, the null widens:** each capture's B3 detail spreads 0.944 to 1.043 (A) and 0.943 to 1.040 (B),
  because each stack fits its own cutoff (green 0.472 to 0.476 at 1 s, 0.416 to 0.440 on the 3.2 s stacks, B and C). MEASURED.

### 2. A against B at equal capture time

| Restoration off | Noise power B / A (B3) | Detail B / A, textured (B1 / B2 / B3) | Signal over noise B / A (B3) |
| --- | --- | --- | --- |
| All repeats (3 + 3) | smooth 0.558 [0.532, 0.592]; dark 0.538; textured 0.561 | 0.999 / 0.997 / 0.982 | 1.83 (dark) to 1.96 (textured) |
| Settled repeats (A2, A3; B2, B3) | smooth 0.544; dark 0.518; textured 0.589 | 0.997 / 0.993 / 0.973 | 1.87 to 1.89 |
| As installed (restored), all repeats | smooth 1.050; dark 1.309; textured 1.302 | 1.012 / 1.042 / 1.141 | 1.53 |

- **The scarab result holds:** detail level, inside the null's 2 to 3 %, and less noise in the finest band.
  Here it is 0.54 to 0.59 of the noise power by this estimator, against the scarab's 0.68 to 0.71 (the review).
  MEASURED. (Corrected by the review: its two three-cornered estimates read 0.76 to 0.80, so the gain is 0.55 to
  0.80 by estimator, and 0.76 to 0.80 is the figure to lead with.) The open shutter gives B 1.5 times A's light
  (DERIVED: 4 x 3.2 s x 15 against 4 x 1 s x 32), so 0.67 is expected.
- **In B1 and B2 the comparison is not readable** for noise (the null fails); detail there is level.
- **As installed, the long arm comes out sharper and no cleaner.** The restoration lifts the 3.2 s stacks harder:
  same capture, restored over unrestored, B3 lift 1.76 on B1 against 1.40 on A1 (`report2.log`, "restoration
  lift"). Their own fits put the cutoff 10 % lower (green 0.424 to 0.440 against 0.472 to 0.476; designed rise
  x4.6 to x5.5 against x2.9 to x3.3; `lines.json`). MEASURED. The restoration, not the exposure, spends the gain.
  Which fit is nearer the lens is not settled here; the DERIVED physical cutoff, 0.38 to 0.40, lies below both.
- **Depth coverage at step 20.** Restoration off, far tiles (5 to 10 units from a step-20 plane) over near ones:
  B1 and B2 at least 0.99; B3 0.989 on all repeats and 0.973 on the settled ones. MEASURED. So step 20 costs up to
  about 3 % of the finest band on mid-gap tiles here. At native scale no plane gap is visible in the crop of the
  tile farthest from a plane (`n5-2`, d = 9.9 units). ARGUED.

### 3. Rungs every second plane (C against B)

- **What clips.** B1's member-1 RAWs: 5 green photosites at or over 0.98 of the range in 15 frames (in 3 of
  them). A1's RAWs read at 3.2 times the light predict 30 in 32 frames, none beyond half a stop over. MEASURED
  (`clip-B1`, `clip-A1-at3.2`). The beetle is matte: nothing to recover.
- **What the rungs did.** C1 fused against C1 not fused: detail 1.000 / 0.997-1.000 / 0.985-0.997 through two
  partners; 891 of 60 million master pixels moved by more than 0.01. At normal display the glint crop cannot be
  told apart (`n5-4`: C1, C1 unfused, B1). MEASURED; ARGUED (the look).
- **What they cost.** C held B's time (248 s against 243 s) with 13 planes at step 23 instead of 15 at step 20.
  Restored, C against B: noise power in B3 1.10 to 1.11 (dark, smooth), detail 1.00 / 1.01 / 1.04. MEASURED.
  That is about the two base planes the rungs' time replaced (13 / 15 of the light: 1.15, DERIVED).

### 4. Rungs every plane (D1) against every second plane (D3)

- **What clips at 5 s.** D1's member-1 RAWs: 129 green photosites in 8 frames, about 16 a frame, none in red or
  blue. A1 read at 5 times the light: 619 in 32 frames, 499 within half a stop over, 52 to one stop, 1 beyond.
  MEASURED (`clip-D1`, `clip-A1-at5`).
- **Fused against not fused**, through two partners: D1 1.000 / 0.997 / 0.991 to 0.995; D3 the same. Master
  pixels moved by more than 0.01: D1 7 395, D3 5 188, of 60 million. MEASURED.
- **D1 against D3:** 0.994 / 0.984 to 0.990 / 1.001 to 1.009. That is repeat level, and the same unfused. MEASURED.
- **In the picture.** At the place where the rungs moved D1 most (the 384 px window with the most moved
  pixels), D1, D1 unfused, D3 and D3 unfused cannot be told apart. This holds at normal display (`n5-3`) and at
  a quarter of that gain (looked at, not kept). ARGUED.
- **So the every-plane rung changed nothing visible over every second plane,** and the rungs changed nothing
  visible at all. The base clips isolated sites at most a stop over on this subject. Neither subject of the
  round had clipped body areas, so the case for every plane is not shown, and not refuted. MEASURED (the
  numbers); ARGUED (the reading).
- **Can the assembled arms be trusted? Yes.** The assembled D1 has the product D1's structure and fusion. Through
  A1 and A2 the product D1 read ~~2 to 8 %~~ more detail (B1 to B3) than either assembled D arm; through the
  settled 1 s pair it is 1 to 3 %, repeat size (corrected by the review). All three are unrestored (8 planes over
  half the span), so the restoration is not the cause.
  D1 against D3 differ by 2 % at most. MEASURED (`extra.txt`). The cause is not separated: the product ran last
  (03:28) and with error correction holding focus between groups; the survey runs did neither. UNVERIFIED. Every
  arm of sections 1 to 3 is survey-kind, so A against B compares like with like. A product capture may sit a few
  percent higher on both sides.

### 5. The weaker red and blue restoration on 3.2 s stacks

| Subject, arm | Tiles the restoration used | Restored MTF at 0.3 cycles/px, R / G / B (target 0.42) |
| --- | --- | --- |
| Scarab, 1 s (B5, B6, B1) | 7 usable; stored cutoff, blend 1 | 0.39-0.40 / 0.41-0.42 / 0.41 |
| Scarab, 3.2 s (B7, B2) | 1 or 2 usable; the same stored cutoff, blend 1 | **0.28-0.30** / 0.41 / 0.38-0.39 |
| Beetle, 1 s (A1-A3) | own joint fit | 0.35-0.36 / 0.40-0.41 / 0.38-0.39 |
| Beetle, 3.2 s (B1-B3) | own joint fit | 0.33-0.34 / 0.41 / 0.39-0.40 |

- **It does not repeat at that size.** On the beetle, red at 3.2 s is 0.02 under 1 s and blue is no lower. On
  the scarab red was 0.10 under. MEASURED (render logs).
- **The likely cause is the tiles, not the exposure.** Each channel's gain is a Wiener filter whose factor
  S / (S + N) uses the object spectrum fitted on the stack's usable tiles (`strehl-core` `optical-restore.rs`,
  `gain_at`, `design_response`). ARGUED from the code. On the scarab the 3.2 s stacks were restored on one or two
  tiles of a green subject, where red and blue carry little signal; cutoff and blend were the same stored values.
  So only the spectra and the noise differed, and red's factor fell. On the beetle the long stacks keep their
  tiles and the gap nearly closes. MEASURED (the pattern).
- **Not proven:** no switch takes a short stack's object spectrum from more tiles, so the cause was not tested
  by a render (an hour did not allow building one). UNVERIFIED.

### What the owner can act on

- **Exposure:** on a still stand, a 3.2 s base at step 20 (C2's measured step) gives the same detail as 1 s at
  step 9 in the same time, with ~~about half to two thirds~~ 0.76 to 0.80 of the fine-band noise power with the
  restoration off (0.55 to 0.80 by estimator; the review). That is measured on two subjects. As installed, at
  most about 10 % less noise. Worth it when today's base is about 1 s or shorter. At a base near 2 s the gain falls to about 0.89
  (DERIVED). It needs the stand still: the first captures of the night differed from the later ones by the
  drift alone.
- **Restoration, a caveat:** on the beetle the installed restoration sharpens the 3.2 s stacks harder (their
  fitted cutoff is lower, because of the coarser step; the review), which turns the noise gain into extra
  sharpness. Whether that is right depends on
  which fit is nearer the lens. That is R1's question, not the exposure's.
- **Rungs:** on these two subjects rungs bought nothing visible: the scarab's cores were white either way (the
  review), and the beetle's clipped sites were isolated. Every plane never beat every second plane. The policy
  the evidence supports is the reviewer's: every second plane at most, none when the survey finds only isolated
  glints. Every plane is unshown and needs a subject with clipped body areas.
- **The planner change (section 10):** not ready to merge as built. It puts the covering rung on every plane,
  which these captures do not justify and which made the rule keep 1 s on the scarab. Smallest change: the rung
  on every second plane, and none where the survey's body-first share is isolated glints only. About 20 lines and
  its test. Not made here: the root decides the rung policy.

### Captures this does not cover

A subject whose body, not only its glints, clips at the longer base. Without one, the case for rungs on every
plane can be neither shown nor refuted.

## 12. Built: the root's three rules for a base past the full exposure (2026-12-14)

**Superseded in part by section 13 (after the delta review):** rule 3's tile estimate below was wrong by two
factors of 4 and blind to the plane count, and is removed. Rule 3 is now conservative: 13 planes and a stored
fit. The beetle fixture below (built from RAWs, with a planted "8 s today") is replaced by night 3's real survey.
The store is read through an injected path. The rest of this section stands.

The root's ruling after the night 5 review: the reviewer's rung policy, plus a limit for the restoration. Built
in `crates/strehl-ui/src/capture-exposure-rule.rs` (about 300 more lines with their comments) and
`capture-workspace.rs` (35 lines). Behind `plan.exposure` as before: off, `refresh_exposure_rule` returns at its
first line, so plans and journals are today's (by construction; the existing test
`switch_off_the_recorded_plan_is_unchanged` passes). On this branch after merging main 28e5c599d (candidate 10's
code); the record's conflict in the merge was resolved to this lane's version (main held commit c7d1263f7's copy).

### The rules and how each is decided

Every rule reads the survey the calibration already writes. The measure is the highlight census
(`census.{r,g,b}`: subject radiance including highlights, at the 99.9th and 99.99th percentiles and the
brightest site, in units of the long shutter's full scale), scaled to the candidate base.
`share_above` turns it into the share of subject sites above a level. It interpolates in log share between the
census's points: 1e-3 at the 99.9th, 1e-4 at the 99.99th, and the brightest site taken as 1 in 10 million.

- **Rule 1, no rung for isolated glints.** `clip_class`: at the base, the share of some colour's subject sites at
  or over full scale. Nothing over: `Clear`. Under 1 in 10 000 (`AREA_SHARE`, the census's finest percentile):
  `Isolated`. Either way the base takes no highlight groups.
- **Rule 2, a rung on every second plane where areas clip.** At least 1 in 10 000: `Areas`. The base takes the
  cheapest offered rung at most 0.94 of the full exposure (it reads every clipped body site under the
  hand-over), then the survey's shorter rungs. The rung goes on every second plane, and its cost counts half
  in the light per capture second.
- **Rule 3, never past the full exposure where the restoration would be short.** The plan needs two facts:
  - **The usable tile count. The plan cannot know it.** It needs the stack's depth map and member-1 crops,
    which exist only at render. The nearest thing the plan knows is `usable_tiles_estimate`: the survey's
    tiles with a measured through-focus width (`step.tiles`, 64 px), counted in the restoration's 128 px
    tiles, times the chance that a tile's crop holds no site over the restoration's near-clip level (0.8). That
    chance assumes the census's share of such sites is spread evenly over the tiles (`exp(-share x sites per
    tile)`). Glints that cluster spare more tiles, so the estimate errs towards too few. A check on night 5:
    at 3.2 s it predicts about 5 % of the beetle's tiles hot, and the renders had 5 to 8 of 83 to 106 planned
    tiles hot. Not checked on the scarab's head, where the glints cluster on the few in-focus tiles: there it
    can read too many.
  - **A stored fit near the focus. The plan can know it.** `stored_fit_near` reads the engine's store
    (`optical-cutoffs.json` in the engine's cache, read only) for a screened fit of the same camera, lens,
    converter, aperture and a focus within 1 000 units of the plan's middle. The engine matches the lens by
    `LensType3`; the plan matches by the lens's name, which also names the converter. No store: no fit. A
    store that does not read: "not known", and the base is not lengthened.
  - A base past the full exposure is left out when the estimate is under 8 (or there is none) and no fit is
    known.

**What the owner reads.** The Exposure line at the capture screen ends with one sentence on why the base is what
it is (`Choice.base_words`). The readout row "Past full exposure" carries it too. For example:
- "The base is 3.2 s, 1.7 stops past the full exposure (1.0 s): only isolated glints clip at it (under 1 in
  10 000 subject sites), so no highlight groups."
- "The base is 6.3 s, 1.5 stops past the full exposure (2.2 s): bright areas clip at it, so highlight groups on
  every second plane carry them."
- "The base was not lengthened past the full exposure (2.2 s): bright areas would clip at 2.5 s, leaving the
  restoration about 0 clear in-focus tiles of the 8 it needs, and no stored lens fit lies near this focus."

### The two subjects and the planted case

- **Night 5's beetle (isolated).** No Calibrate survey of it exists. `scripts/n5_fixture.py` reads what the
  survey would from arm A1's member-1 RAWs (`results/night5/fixture-beetle-survey.json`). The tile count is
  DERIVED from the night's planned tiles; the body-first ceiling is set at the survey's two stops.
  - **Its full exposure is 7.5 s**, so the 3.2 s arm was never past it. At 3.2 s its clipping is `Isolated`;
    at any offered base past 7.5 s (8 s is today's, then 10 s) it is `Areas`. Its body's top tenth of a
    percent is what sets the full exposure.
  - The plan without a stored fit: **8 s (today's), not lengthened.** "The base was not lengthened past the
    full exposure (7.5 s): bright areas would clip at 10.1 s, leaving the restoration about 0 clear in-focus
    tiles of the 8 it needs, and no stored lens fit lies near this focus."
  - With a stored fit: still 8 s, now on light per capture second. At an 8 s base the shutter is already open
    91 % of the time, and the next best, 15 s, gains 1 %.
- **The scarab (areas): the recorded pronotum survey of the green scarab** (broad specular sheen, the only
  real survey in the tree). Its body-first ceiling was added at two stops as the survey would write it. The
  root named the elytra; no survey or RAW census of the elytra was taken here.
  - **Full exposure 2.24 s**; `Areas` at every base past it.
  - Without a stored fit: **2 s (today's).** "...bright areas would clip at 2.5 s, leaving the restoration about
    0 clear in-focus tiles of the 8 it needs, and no stored lens fit lies near this focus."
  - With one: **6 s**, "1.5 stops past the full exposure: bright areas clip at it, so highlight groups on
    every second plane carry them". The groups are 1/3 s then 1/25 s, and the capture takes 5.5 min against
    6.5 min today.
- **The planted case** (`planted` in the tests: long frames 1 s, full exposure 1 s, green census 0.20 / x / 0.9):
  - with the 99.99th percentile at 0.30, 3.2 s is `Isolated`; at 0.32 it is `Areas`;
  - with 400 survey tiles and a stored fit, 3.2 s is chosen with no rung;
  - with 20 tiles (5 of the restoration's) and no fit, nothing past 1 s is chosen, and the line says "about 5
    clear in-focus tiles of the 8 it needs";
  - with a fit, 3.2 s is chosen again.

### Tests and checks

Four new tests in `capture-exposure-rule-tests.rs`, each with its failing input:
- `the_census_says_isolated_glints_or_areas`: the share's points, the class line at 0.30 against 0.32, no
  census, the tile estimate.
- `rungs_only_where_areas_clip_and_on_every_second_plane`: rules 1 and 2.
- `never_past_the_full_exposure_where_the_restoration_would_be_short`: rule 3, for a store that is unknown,
  absent or present.
- `a_stored_fit_counts_only_for_its_own_gear_and_focus`: lens, aperture, focus window and screen.

`the_beetle_and_the_scarab_plans` covers the two fixtures (it prints the four lines quoted above).

The section-10 test of the every-plane rung was removed with the policy. Against main, the existing tests are
unchanged except for one added field, `stored_fit: None`, in their four `Inputs` literals (VERIFIED by
`git diff 28e5c599d`, no line removed).

| Check (`CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, line-tables-only, `--locked`, NASM on `PATH`) | Result |
| --- | --- |
| `cargo test --locked -p strehl-ui --bins -- exposure_rule` | 33 passed; "Compiling strehl-ui"; exit 0 |
| Mutant: rule 3 switched off in the code | 2 tests FAILED (exit 101); code restored and rebuilt |
| Mutant: a rung for isolated glints too | 2 tests FAILED (exit 101); code restored and rebuilt |
| `cargo test --locked -p strehl-ui --bins` | 1845 passed, 0 failed, 58 ignored; exit 0 |
| `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` | "Checking strehl-ui"; exit 0 |
| `cargo fmt -p strehl-ui -- --check` | exit 0 |

Not done:
- a desktop run (the line and row are covered by the tests);
- a demo-host run (the host's side of a plan did not change: highlight groups every second plane, as today);
- a survey of the scarab's elytra.

**What it means on the measured subjects.** Neither subject's pair is a case of the rule lengthening the base.
Both 3.2 s arms were within the planner's full exposure: 7.5 s on the beetle and about 3 s on the scarab's head
(ARGUED there). So the planner's own `accept` would already have taken a longer exposure than the 1 s held by
hand. The rule matters past that point. There it lengthens only with a stored fit near the focus, or with
enough clear tiles by its estimate, and with rungs only where areas clip.

## 13. Rule 3 made conservative, the store read isolated, real fixtures (2026-12-14, after the delta review)

The delta review of feeed50c4 (`reviews/expose-long.md` on `impl/review-expose`, abf22d92c, "Delta review") found
the following. The root ruled a bounded round to fix them. Section 12 stands where this section does not
overturn it.

- Rule 3's tile estimate was wrong by two factors of 4 and blind to the plan's plane count.
- Seven tests read the owner's store.
- The beetle fixture's "today" was planted.
- `.pyc` files had been committed.

### 1. The store read

- The path is injected. `CaptureWorkspace.exposure_store` is set when the workspace is made:
  - in the product, `exposure_rule::engine_store_path()`: `optical-cutoffs.json` in `STREHL_CACHE_DIR` when
    set, else in the engine's default cache;
  - under `cfg(test)`, a file beside the test's own capture settings, in its temporary folder.
  So no test reads a product cache. The new test checks the path functions and that a test workspace's store
  lies inside its own temporary folder.
- **Shown by running without the owner's store.** With `LOCALAPPDATA` set to an empty scratch folder and
  `STREHL_CACHE_DIR` to a path that does not exist, `cargo test --locked -p strehl-ui --bins` passed 1 845, 0
  failed, exit 0. That is the same count as the ordinary run. MEASURED.
- **Two things for the architect:**
  - The desktop's renders ignore `STREHL_CACHE_DIR`: `jobs.rs` always sets the engine's default cache. So a
    desktop started with a private cache now plans from that cache and renders against the default. I did
    not change `jobs.rs`, as it is not this lane's.
  - During that run something created an empty `strehl\warpmaps` folder under the scratch `LOCALAPPDATA`. In an
    ordinary run some existing test creates it in the owner's app data. This predates this lane; which test
    does it is UNVERIFIED.

### 2. The estimate against the truth, and rule 3

The estimate is removed from the product. Its corrected form is set beside the render logs, per night-5 arm.
- Estimate: the review's `est.log`, with units corrected. The survey's tiles are 64 sensor px against the
  restoration's 256, and a crop holds 136 x 136 sites of each of member 1's four planes. Plane-aware: 0 under
  13 planes.
- Truth: the review's section 1, read from this lane's render logs before they were deleted. A2 and B2 are
  exact from the review's own renders.

| Arm (night 5) | Base, step, planes | Estimate | Usable tiles in the render's log | Estimate over truth |
| --- | --- | --- | --- | --- |
| A1 to A3 | 1 s, 9, 32 | 300 | 79 to 107 (A2: 107) | 2.8 to 3.8 |
| B1 to B3 | 3.2 s, 20, 15 | 254 | 75 to 101 (planned 83 to 106, 5 to 8 near clipping; B2: 89) | 2.5 to 3.4 |
| C1, C2 | 3.2 s, 23, 13 | 254 | 61 to 67 (planned 68 to 73, 6 to 7 near clipping) | 3.8 to 4.2 |
| D1, D3 | 5 s, 20, 8 over half the span | 0 (plane-aware; 60 without) | 0 | agrees |
| P (product D1) | 5 s, 20, 8 | 0 (60 without) | 0 (depth failed) | agrees |

- **Worst ratio 4.2 (C), and never within a factor of 2 where tiles exist.** MEASURED (truth) against DERIVED
  (estimate). The survey counts tiles with a measured through-focus width. The restoration plans fewer: it
  needs half of a tile's depth cells confident. The scarab stacks reviewed have no survey of their framing (the
  pronotum survey is another framing and day, never rendered), so they could not be compared.
- **So rule 3 is now conservative.** A base past the full exposure is taken only when both hold:
  - the plan puts at least 13 planes over the subject (`MIN_DEPTH_PLANES`: night 5's C, 13 planes, planned 68
    to 73 tiles; 8 planes over half the span planned none; 9 to 12 untested);
  - a screened stored lens fit lies within 1 000 focus units (`stored_fit_near`).

  Otherwise the base stays, and the line says why:
  - "The base was not lengthened past the full exposure (2.2 s): the plan puts only 10 planes over the
    subject, and the restoration's depth map has been seen to need 13."
  - "...: at 1.3 s isolated glints would clip, the plan cannot tell whether the restoration would keep the 8
    clear in-focus tiles it needs, and no stored lens fit lies near this focus" (or "the store of lens fits
    could not be read").

### 3. Fixtures

- **Night 3's Calibrate survey of the beetle** (`results/night5/survey-beetle-night3.json`). The review wrote
  it with the installed CLI's `strehl survey --coherent-width` from `caps\night3\survey\stack-1797077356007-12054`
  (SHA-256 `eee575ba...`). It writes no body-first ceiling, so the new branch never considers a base past its
  full exposure (8.3 s at ISO 100). Today's plan on it is 1 s at ISO 800 with 1/8 s rungs.
- **The recorded pronotum survey of the green scarab**, with one edit: the body-first ceiling at two stops,
  which the survey of its day did not write.
- **The planted survey** is labelled in the tests as a failing input only.
- Removed: this lane's RAW-built beetle fixture and its script (`n5_fixture.py`). Its tile count used the wrong
  factor, so the earlier tests agreed with the bug. Its "8 s today" was planted.

### 4. The 1 in 10 000 line

It is where the census stops resolving: its finest percentile, the 99.99th. It is not a measured threshold of
what the owner sees; nothing between 1e-5 and 1e-3 has been tied to a picture. The subjects' distances from it:

| Subject | Share of subject sites clipped | Distance from the line |
| --- | --- | --- |
| Night 5's beetle at 3.2 s | about 2e-7 of green | about three decades under |
| The scarab's head at 3.2 s | about 4e-6 (cores white either way) | about one and a half decades under |
| The real beetle survey at 2 s, ISO 800 | over it | areas |
| The scarab's pronotum at 1 s | over it, a decade and more | areas |

### 5. Checks (`CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, line-tables-only, `--locked`, NASM on `PATH`)

| Check | Result |
| --- | --- |
| `cargo test --locked -p strehl-ui --bins -- exposure_rule` | 33 passed; "Compiling strehl-ui"; exit 0 |
| The same, all of `strehl-ui` | 1 845 passed, 0 failed, 58 ignored; exit 0 |
| The same with `LOCALAPPDATA` and `STREHL_CACHE_DIR` pointed at scratch | 1 845 passed; exit 0 |
| Mutant: rule 3's stored-fit condition off | 2 tests FAILED (exit 101); restored, rebuilt, re-run |
| Mutant: rule 3's plane condition off | 2 tests FAILED (exit 101); restored, rebuilt, re-run |
| `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` | "Checking strehl-ui"; exit 0 |
| `cargo fmt -p strehl-ui -- --check` | exit 0 |
| `.pyc` files | removed in 789b400fb (no history rewritten); the root `.gitignore` already ignores them, and this lane no longer adds folders with `-f` |

The existing tests against main are unchanged except for the field `stored_fit: None` in their four `Inputs`
literals.

### 6. Two changes after the re-read (2026-12-14, the root's rulings)

The re-read of b50418cb7 (`impl/review-expose`, fcc9e70ef) found it fit to merge behind the switch, with one
failing case: a stored fit restores nothing where no tile is usable. Two changes followed.

- **Areas are never lengthened past the full exposure, stored fit or not** (`Short::Areas`, checked first). A
  base past the full exposure is now taken only when nothing or isolated glints clip at it, the plan has at
  least 13 planes over the subject, and a screened stored lens fit lies near the focus. I kept the stored-fit
  condition for clear and isolated bases. The plan still cannot count the restoration's tiles, and isolated
  glints can sit on the few in-focus tiles: the scarab's head at 3.2 s was isolated by share, yet 6 of its 7
  planned tiles were hot. Dropping that condition is the root's choice. With areas out, no base past the full
  exposure takes highlight groups, so the covering rung and its code are removed. The owner reads: "The base
  was not lengthened past the full exposure (2.2 s): bright areas would clip at 2.5 s, and the restoration
  loses the tiles they clip, which highlight groups do not give back."
- **One store for the plan and the renders.** `engine_store_path()` is now
  `strehl_cli::default_cache_root()/optical-cutoffs.json`, the same call the render jobs use to set
  `STREHL_CACHE_DIR` (`jobs.rs`). So the plan and the renders read the same store on every machine, and
  `STREHL_CACHE_DIR` is no longer read by the planner. Tests keep their injected file beside their own
  settings.

Checks (lean settings, `--locked`):
- `exposure_rule`: 33 passed; the full suite as below.
- Mutant: the areas refusal off fails the tests (below).
- clippy and fmt: exit 0.

## 14. What the switch would plan on the owner's rig, and what has been shot

From `what_the_switch_plans_on_the_real_surveys` (its printed lines), the review's whole-plan table, and night 5's
record. "Today" is the plan the same survey gives with the switch off. Everything below applies only with
`plan.exposure` on (and `plan.step` on, unless said).

| State | Subject (real survey) | With the switch | Today | Ever shot? |
| --- | --- | --- | --- | --- |
| **No stand record** (the owner's machine now: the cap is the calibration's 1.3 s, so this lane's branch cannot act) | Beetle | 1 s at ISO 100, no rung, step 26, 63 planes, 449 s | 1 s at ISO 800, 1/8 s rungs every second plane, step 19, 86 planes, 1 323 s | **No.** The ISO and step changes are C1's as built and C2's, not this lane's. Night 5 shot 1 s ISO 100 only at step 9 over 32 planes |
| No stand record | Scarab (pronotum) | 2 s, 1/25 s rung every second plane, step 32, 10 planes, 134 s | 2 s, step 10, 29 planes, 389 s | **No** (step 32 never shot) |
| **A long stand** (still to 16 s) | Beetle | 5.04 s at ISO 100, 1 s rung every second plane, step 26, 63 planes, 1 691 s (28 min); C1's choice under the full exposure (8.3 s), not past it | as above | **No.** Night 5 shot 5 s only over 8 planes, half the span |
| A long stand | Scarab, step 32 | 2 s (rule 3: 10 planes, under 13) | as above | **No** (step 32) |
| A long stand, a stored fit near the focus | Scarab, step 20 | ~~4 s, 0.8 stops past the full exposure, rungs every second plane~~; since section 13.6: 2 s, not lengthened (areas clip at every base past 2.24 s), step 20, 15 planes, 201 s | 2 s, step 10, 29 planes, 389 s | **No** (step 20 at 2 s on the scarab's pronotum) |

- **The list a rig night must cover before the owner is offered the switch:**
  - the beetle at 1 s, ISO 100, step 26 over the full span (63 planes);
  - the beetle at 5 s, step 26, with a 1 s rung on every second plane over the full span;
  - the scarab at 2 s, step 32 (10 planes);
  - ~~the scarab at 4 s, step 20, with rungs every second plane~~ (no longer planned since section 13.6; the
    scarab at 2 s, step 20, against today's 2 s at step 10 takes its place).

  Each needs renders with the owner's store copy and the restoration lines logged. Rule 3's 13 planes is a
  floor seen once; one capture between 9 and 12 planes would place it.
- This change's own branch (a base past the full exposure) acted only in the last row, and since section 13.6 it does not act there either: on these two subjects it never lengthens. Every other difference
  from today in the table comes from C1 and C2 as built.

## 15. Capture list for rig night 6: today's plan against the long-stand plan, on the beetle

For the rig lane, if the owner agrees. This lane does not touch the rig. The design is the review's (re-read,
"The rig plan"), with the root's arms. The question is the owner's: on this subject, is the plan the switch
would make on a long stand better than what the rig shoots today? The analysis below then says why.

**Setting, the same for every arm:**
- The beetle as loaded (night 5's framing), f/8, ISO 100 fixed for the session and recorded, four shots.
- One standing heating hold, settled once (15 minutes), the furnace off, the lamp on and settled.
- Survey-kind runs at the listed planes, as on night 5, so the hold stands throughout. The product path is
  used only for the last capture.
- **The same bounds in every arm:** a slab of 400 focus units around the busiest focus of night 3's survey
  (62 685): 62 480 to 62 880.

Times use the camera profile's cadence (4 T + 3.12 s a group; 7.12 s for a 4 x 1 s rung group). DERIVED;
night 5's arms took 1 to 4 % longer than this.

| # | Arm | Shutter, ISO, f | Step | Planes | Rungs | Minutes |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | Stillness probe | the desktop's probe: 4 x 5 s against 4 x 1/2 s at the slab's middle | - | 1 | - | 1.0 |
| 1 | A1 | 1.3 s, ISO 100, f/8 | 19 | 23 | 4 x 1 s on every second plane (12 groups) | 4.6 |
| 2 | B1 | 5 s, ISO 100, f/8 | 26 | 17 | 4 x 1 s on every second plane (9 groups) | 7.7 |
| 3 | A2 | as A1 | | | | 4.6 |
| 4 | B2 | as B1 | | | | 7.7 |
| 5 | N | 1 s, ISO 100, f/8 (the switch's plan with no stand record) | 26 | 17 | none | 2.0 |
| 6 | A3 | as A1 | | | | 4.6 |
| 7 | B3 | as B1 | | | | 7.7 |
| 8 | N-full | as N, over the subject's whole span (61 501 to 63 031, the review's plan) | 26 | 60 | none | 7.1 |
| 9 | P | B1 through the product's Start, with the owner's error correction, last: it takes the stand over and ends the hold | 26 | 17 | as B1 | 7.9 |

- **What each arm is.**
  - **A** is what the rig shoots on this subject today at the camera's ISO: the survey's exposure capped at the
    calibration's 1.3 s, the calibration's step (19), and the highlight pass the survey writes. Its rung is
    night 3's 1/8 s at ISO 800, mapped to ISO 100: 1 s. At 1.3 s nothing should clip (the census's brightest
    site reaches about 0.5 of full scale; DERIVED). So A's rungs are what the product would shoot, not a need.
  - **B** is what the existing rule plans on a stand recorded still to 5 s or more: 5 s (5.04 s effective), the
    step from the measured width (26), and the 1 s rung on every second plane that its ladder places. It is
    under the full exposure (8.3 s at ISO 100), so the new branch past the full exposure is not involved.
  - **N** is what the switch plans on the owner's machine today, with no stand record.
- **Order.** A1 B1 A2 B2 N A3 B3 puts each arm on both sides of the middle, so a steady drift cancels between
  repeats, and each arm's repeats are its null. The probe comes first, so that B is planned the way the switch
  would plan it.
- **Total:** about 54.9 minutes shooting, about 59 with moves, against the hold's 75 minutes after the settle.
- **Drop first if time runs short:**
  1. 8 (N-full);
  2. 9 (P, the product check);
  3. 6 and 7 (the third repeats).
- **The minimum that still decides it:** 0 to 5 (about 27.6 minutes, 30 with moves). A against B with a repeat
  of each, and N.
- **Do not fit, and wait for another night:**
  - B over the subject's whole span (60 planes, about 27 minutes);
  - the scarab's plans (section 14): they need the scarab on the stage.

### The analysis the capture must serve

- **Inputs and isolation.** Each arm assembled as night 5's (`scripts/n5_arm.py`, hard links, the rungs
  marked as highlight groups), its listing checked unchanged. Each render gets a fresh copy of the owner's
  store, and no render writes back. A long stack would otherwise store its own fit near the beetle's focus, and
  later short stacks would take it.
- **Three renders of every arm:**
  - as installed;
  - with the restoration off;
  - B (and N) restored at A's own fitted cutoff (`STREHL_OPTICAL_RESTORE_CUTOFF` from A's log), because a coarser
    step fits a lower cutoff and sharpens harder (night 5: 0.474 at step 9, 0.43 at 20, 0.42 at 23).

  B is also rendered with the highlight fusion off, to see what its rungs carry. Each render's restoration line
  is logged: usable, planned and near-clip tiles, the cutoffs and where they came from.
- **The smear report on every arm** (`strehl follow` with `STREHL_FOLLOW_SMEAR=on`, replayed as on night 5), and
  the drift between captures from the affine fits. An arm pair whose stillness differs is not read for exposure.
- **Measures**, on tiles chosen once on the mean of all A and B renders before any ratio:
  - noise by three estimators: half a repeat difference within an arm, three-cornered within an arm, and
    three-cornered with the other arm's partners;
  - detail by cross power;
  - signal over noise;
  - the null each time first.
  Bands B1 to B3, B3 cut below the beetle's cutoff (0.38).
- **The rungs.** Glints fused against not fused on B, and the restoration's near-clip count per capture: the
  failing case of the re-read.
- **What the owner will be shown.** Places chosen by rule before any crop is looked at:
  - the deepest shadow (the 3rd-percentile subject tile);
  - mid tones (the median textured tile);
  - beside glints (B's hottest glint).

  Native crops of at most 400 px, A | B | B at A's cutoff, one display transform. The same three places at the
  Web preset's size (the review's emulation). At Web size night 5's arms could not be told apart.

## Labels

| Claim | Label |
| --- | --- |
| All five stacks restored on the same stored fit with the seed; none with a fresh cache | MEASURED (logs) |
| Detail 3.2 s over 1 s: 1.02 / 1.02 (B7), 1.05 / 1.03 (B2 over B1), rings 2 and 3; bands 1.02 to 1.03 (B7) | MEASURED |
| Noise power 0.69 to 0.79 (capture), 0.72 to 0.75 (arm), rings 2 and 3, dark and smooth | MEASURED |
| The old third was one-shot fallbacks; the old 10 % was a lift on one arm | MEASURED (counts, ratios) / ARGUED (attribution) |
| Ring 1 at capture level is not noise; cause unknown | MEASURED / UNVERIFIED |
| Far over near at least 0.98 | MEASURED |
| Glints: about 30 green sites a frame clip at 3.2 s, at most one stop over; none at 1 s | MEASURED |
| A rung every second plane costs about 15 % of the capture time | DERIVED |
| At a 2 s base the gain is about 0.89 in noise power | DERIVED |
| Movement: no extra loss at 3.2 s, quiet or shaken | ARGUED from MEASURED records |
| The remaining asymmetric case | ARGUED (code); not observed |
| Masters equal earlier lanes' where the arm is the same | VERIFIED (consistency) |
| The rule past the full exposure: off unchanged; on, chosen only when the step from the width holds the time | VERIFIED (tests, mutation control, demo host) |
| On the scarab's width the rule keeps today's exposure | DERIVED (cadence), VERIFIED (test) |
| Night 5, restoration off: B carries 0.76 to 0.80 (the review's estimators) or 0.52 to 0.59 (mine) of A's B3 noise power at 0.97 to 1.00 of its detail | MEASURED |
| Night 5: the noise null holds in B3 only; B1 and B2 carry the session's drift | MEASURED (spread), ARGUED (cause) |
| Night 5, as installed: the 3.2 s stacks are restored harder (cutoff about 10 % lower) | MEASURED |
| Night 5: rungs, every plane or every second, changed nothing visible | MEASURED (numbers), ARGUED (look) |
| Product-path D1 reads ~~2 to 8 %~~ 1 to 3 % more detail than the assembled D arms (repeat size; the review) | MEASURED |
| Weaker red on the scarab's 3.2 s stacks comes from few tiles in the Wiener factor | ARGUED (code, pattern); not tested by a render |
| Rules 1 to 3 built behind `plan.exposure`; off unchanged | VERIFIED (tests, two mutants, `git diff` of the old tests) |
| ~~The tile estimate's spread assumption matches night 5's hot tiles at 3.2 s~~ (withdrawn: the estimate read 2.5 to 4.2 times the truth; section 13) | MEASURED (truth) against DERIVED |
| The beetle's full exposure is 8.3 s at ISO 100 (night 3's real survey; the RAW reading gave 7.5 s); the scarab pronotum's 2.24 s | MEASURED (the surveys) |
| Rule 3 conservative: 13 planes and a stored fit; worst estimate ratio 4.2 | MEASURED (truth), DERIVED (estimate), VERIFIED (tests, two mutants) |
| Areas never lengthened past the full exposure, stored fit or not; one store path for plan and renders | VERIFIED (tests, mutant, suite with the owner's app data out of reach) |
| Rig night 6's list fits the hold's 75 minutes (about 59 with moves) | DERIVED (camera cadence) |
| No test reads the owner's store | VERIFIED (suite passes with LOCALAPPDATA and STREHL_CACHE_DIR in scratch) |
| None of the plans the switch would give on the owner's rig has been shot | VERIFIED against night 5's record |

## Scratch, processes, queue

Scratch was `C:\strehl-scratch\impl\expose-long\` (15 masters, tiles, restored RAWs deleted per frame). It was
deleted at the end with one `Remove-Item -LiteralPath`. The masters' hashes are in `results/renders.txt`; any
can be rendered again from the committed scripts and this head. No process of mine is left. No timings.

Night 5 (2026-12-14): the 20 night-5 masters (`n5\out\`, 14 GB) were kept until the review had re-measured
them, then deleted on the root's word with one `Remove-Item -LiteralPath` of that folder. No file in it had more
than one link (checked first), and the capture folder `caps\night5\` read the same before and after: 1 125
files, the SHA-256 of their names, sizes and modification times `6e6279cf...` both times. The scratch still holds
the assembled arms (hard links into `caps\night5\`, no extra disk), the reduced ring sums (`n5\res\`, 23 MB)
and the CLI and store copies. No process of mine is left; no timings.
