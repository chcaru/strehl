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

## Scratch, processes, queue

Scratch was `C:\strehl-scratch\impl\expose-long\` (15 masters, tiles, restored RAWs deleted per frame). It was
deleted at the end with one `Remove-Item -LiteralPath`. The masters' hashes are in `results/renders.txt`; any
can be rendered again from the committed scripts and this head. No process of mine is left. No timings.
