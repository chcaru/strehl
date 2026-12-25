# Second review of qf-joinblack: the lost tops of glints, and two new switches

**Verdict: yes, fit to merge behind its off switches.** The cause is found, and the mend works on the
one stack that was folded. `STREHL_PYRAMID_ONE_EXPOSURE` is sound enough for one photograph's recipe,
marked, on three conditions: the ground is dark, no plane is clipped over half of its area, and the
shorter exposure belongs to the same plane. It is not ready to be a default.

1. **The merge rule goes out without a word when most of a plane is filled from the shorter exposure.**
   At 48 % the glint keeps 0.99 of its top, at 52 % it keeps 0.22, as today. Card and processor then
   give different pictures. The claim that they are always equal does not hold there.
2. **All of the gain in the tops comes from the merge rule.** The new join `colour` alone still dims
   64 of 311 glints. It must not be used without the rule, and its text does not say so.
3. **The number 6 in the rule carries the whole safety, and no test holds it.** With 0 in its place the
   author's five tests still pass, and flat clipped light becomes 4 to 15 times noisier.

2026-12-25. Reviewed: `impl/qf-joinblack` at `c1ec82a56`, built by me. Labels: MEASURED (I ran it),
READ, DERIVED, ARGUED. Scripts and logs are in [`qf-joinblack/round2/`](qf-joinblack/round2/); they
import `mine.py`, `win.py` and `faint.py` of [`qf-joinblack/`](qf-joinblack/). The window folds before
part 9 use the author's program of `a150b3390`, whose code differs from `c1ec82a56` only in the layout
of a test. All real figures come from one window of one stack, the green scarab.

## The eleven claims

| Claim | Word | My figure |
| --- | --- | --- |
| 1. The cause is the merge | holds | 6 of 6 glints (part 1), MEASURED |
| 2. Two switches, off by default | holds | texts are not complete (part 8), READ |
| 3. Line G is met | holds | 0 of 311 lose; 0.91 of the sharp plane, the 64 at 0.89, MEASURED |
| 4. Line C2 | holds, not met as worded | old four 99.46 %, fresh six 98.77 %, all 99.05 %, MEASURED |
| 5. Line R is met with little room | at 0.5 px only | 0.077; 0.082 at 0.25, 0.106 at 1 px, MEASURED |
| 6. Failing tiles 677 to 146 | holds | 677, 232, 146 of 1,697; specks 49, 53, 10 to 2, 2, 0, MEASURED |
| 7. Blind | holds | 28: best 21, alike 6, worse than today 1. Fresh 12: 8, 4, 0, MEASURED |
| 8. Bytes | off: holds. "In every combination": does not hold | see parts 2 and 9, MEASURED |
| 9. The fault and its mend | holds | the mend is right, its test would have caught both faults, READ |
| 10. The upload race | holds | main's code fails 3 of 3, the mend passes 4 of 4, MEASURED |
| 11. Smaller gain in the finished picture; the rim is texture | holds | parts 6 and 7, MEASURED |

The specks are counted my way (`faint.py`), so the figures differ from the author's; the fall is alike.

## 1. Where the tops go (MEASURED, `claim1.py`, `crossed.py`)

At 4263,5029 the sharp plane 138 has a light of 157,718 and is filled from the shorter exposure: 80
times the noise power. Its detail over noise, squared, is 911. Plane 120, blurred, light 7,796, long
exposure, has 2,534 and wins. Held against the long exposure's noise plane 138 has 72,097. The same is
so at five more glints that I chose.

Join and rule crossed, folds of the same window:

| Join | Rule | Glints that lose over a tenth | Top over the sharp plane's, all; the 64 |
| --- | --- | --- | --- |
| today | off | 0 of 311 | 0.45; 0.55 |
| today | **on** | **0** | **0.91; 0.89** |
| `long` (round 1) | off | 64 | 0.37; 0.29 |
| `long` | on | 0 | 0.91; 0.89 |
| `colour` | off | **64** | 0.37; 0.29 |
| `colour` | on | 0 | 0.91; 0.89 |

So the rule gives the tops back, with any join. The join takes the specks away. With the rule on, `long`
and `colour` give almost the same picture (`longcolour.py`): green differs by over 5 % at 0.01 % of the
sites near glints, blue by over 10 % at 8 % of them. Side by side at 3 times no difference is seen at
the four places where they differ most (`longcolour.png`). `colour` is the better join by the lines, not
by the eye.

## 2. What the rule is, and where it breaks (READ, then MEASURED)

**The rule in code.** Each plane has one noise "of its own": the injected model times the most frequent
ratio of variance to model over that plane. A sample with over 1.02 times that is taken for a shorter
exposure's. Its extra variance goes down its own pyramid. At EVERY size of the pyramid the detail's
power, less 6 times the extra noise and not below 0, is held against the plane's own noise. That
quotient feeds the evidence, the weights and the gate. The samples are never changed. So one noise
model is still injected, and the averaging gate still stands. But the evidence of a filled sample is no
longer a signal to noise ratio: it is held against a noise that the sample does not have. The switch's
text says the first half ("held against its plane's own noise, with the extra noise taken off"). It
does not say 6 times, nor all sizes, nor that light round a glint changes, nor where the rule goes out.

**Flat light with no detail: the rule does not select noise (MEASURED, `probe-one-exposure.rs`).** Made
planes of flat light. Figures are errors over seeds in units of ONE filled plane's noise, by the
injected model.

| Flat patch, all planes filled | 12 planes: off, on | 182 planes: off, on |
| --- | --- | --- |
| clipped, 60,000 DN | 0.45, **0.30** | 0.44, **0.07** |
| 13,000 DN, on the ramp | 0.46, **0.30** | 0.54, **0.08** |
| 100 DN, dark beside a clip | 0.55, **0.30** | 0.88, **0.08** |
| 100 DN, half of the planes filled | 0.35, **0.20** | 0.64, **0.11** |

- The even mean of 12 planes would give 0.29, of 182 planes 0.07. With the rule on the merge averages
  as well as it can. It is today's merge that picks noise here.
- **The margin of 6 is what does it.** With 0 in its place: 1.17 to 1.73 with 12 planes. With 2: 0.97 to
  1.13 with 12 planes, 2.06 with 182.
- **It fails when the shorter exposure is noisier than the model says.** At 1.3 times the power it still
  holds (0.15 against 0.54 off). At 1.6 times it is a little better than off. At 2 times and 182 planes
  it is worse than off: 1.42 against 0.66 clipped, 2.22 against 1.28 dark.
- On the green scarab the real scatter is 0.5 of the model's power (`shortnoise.py`), so there is room.
  On the beetle, whose shorter exposure is borrowed from another plane, it is 5.3 (middle 3.9). That is
  a false difference, not noise, but the rule cannot know. **The beetle was never folded with it.**
- **What it costs.** Faint texture inside clipped light, 1 to 1.5 times the filled plane's noise, is
  flattened when all planes are filled there: 0.30 to 0.39 of it is kept, against 1.2 today. From 2
  times on it is kept. With blurred planes of the long exposure the rule keeps it from 2 times on, where
  today keeps a fifth.

**Which plane won, on the green scarab (MEASURED, `speckle.py`).** In and beside glints the winning
plane is over 4 planes away from its neighbours' at 21.4 % of the finest size's sites today, 17.6 % in
round 1, 0.6 % in round 2. The map gets calmer, not speckled. Elsewhere 4.7, 3.9 and 3.9 %.

**How far it reaches (MEASURED, `reach.py`).** Green changes by over 1 % of the light at 23 % of the
sites 4 to 16 px from the nearest filled one, and at 21 % at 16 to 64 px. Beyond 64 px it is 3 % and 5
DN at most. This is less glow, through the coarse sizes. It is not a fault, but the text is silent.

**The cliff (MEASURED, two probes that fail today).** "Most frequent" turns over at half of a plane.

| Filled share of the plane | 0 % | 38 % | 48 % | 52 % | 58 % |
| --- | --- | --- | --- | --- | --- |
| glint's top over the sharp plane's, rule on | 0.99 | 0.99 | 0.99 | **0.22** | **0.22** |

The plane's own noise is then found as 80 times the model's. Planes just under and just over a half are
held against noises that differ by 80 times. On the card a whole render is told its number and does not
measure it. So on a made four-shot stack with a blown ground over 52 % of the frame (`made2.py ground`):

- unset: card and processor equal to the byte;
- rule on: 871,293 of 983,040 values apart; inside the ground's edge over 10 % of the light at 21 % of
  the values. The processor's glint tops have 0.83 of the card's (middle of 12), the least 0.18.

At most 5.3 % of a plane is filled on the green scarab, so it is not touched. A small window laid on one
big glint can be.

## 3. The lines (MEASURED)

**G** (`lineg.py`): met. The least glint keeps 0.999 of today's top, 227 of 311 gain over a tenth, none
is brighter than the sharp plane by a tenth.

**C2** (`linec2.py`, `colour.py check`): not met as worded on the six fresh places (332 of 26,897 sites
fail, 98.77 %). Of the ten single places six are under 99 % (`linec2.txt`).

- The failing sites are single photosites in groups of at most 12, on a clip or within 2 px of it,
  mostly blue and red, mostly too bright, by 13 to 25 % of the light (middle values).
- 60 to 85 % of them lie where the rule goes back to all colours on purpose. The rest are only the
  reference's own negative lobes.
- Seen at 3 times they are a few pale pixels on a bright rim (`c2look.png`).
- **99 % within 4 noises is not quite the right line.** Next to a glint 4 noises are a few
  hundredths of the light, and the reference overshoots there by itself. A better one: at most 1 % of
  the sites off by both 4 noises and a tenth of the light, against the long pull held between its four
  samples. By that `colour` has 0.23 % (old) and 0.73 % (fresh), round 1 2.3 to 10.7 %, today 21 to
  70 %. Three single places are over it still (1.99, 1.34 and 1.16 %).

**R** (`fringe2.py`): met at 0.5 px as worded, 0.077 against 0.08. Not a safe pass:

| Out of place | 0 | 0.25 | 0.5 | 1 px |
| --- | --- | --- | --- | --- |
| tops of 1.5 to 3 clips: round 1 | 0.070 | 0.070 | 0.071 | 0.075 |
| `colour` | 0.068 | **0.082** | 0.077 | **0.106** |
| tops of 4 to 12 clips: round 1 | 0.118 | 0.119 | 0.120 | 0.128 |
| `colour` | 0.120 | 0.125 | 0.124 | **0.392** |

On other seeds (`colour.py rim`) it is 0.047 to 0.079 for the lower tops. A shorter exposure 1 px out of
place gives coloured rims on strong glints with `colour`, and does not with `long`.

## 4. Blind (MEASURED, `blind2.py`)

The author's record judged its own sheet, so an agent that knew no names judged mine: the 28 places of
round 1 and 12 fresh ones, chosen by a rule fixed before looking. The 28: round 2 best at 21, alike at
6, today's best at one (4722,4845, beads a touch softer, a weak call). The 12: best at 8, alike at 4.
Round 2 was never the worst. No grain, blotch or false colour was named against it. At 4339,5315 and
4206,5386 a part of the glint is missing in all three folds.

## 5. New faults (MEASURED, `tiles2.py`, `newbad.py`)

18 tiles fail in round 2 that pass today, 2 that pass in round 1. I looked at six of the 18: none looks
worse than today.

## 6. The rim of the pit at 5100,5480 (MEASURED, `rimlook.py`, `rim.png`)

Texture, not noise. The rim's fine detail is 3,622 DN, a plane's noise there 54 DN. Each of the planes
132 to 135 goes with round 2's fold at 0.91 to 0.92, the mean of the odd planes at 0.92, of the even
ones at 0.91, a moved box at 0.01. Today's fold has 0.54.

## 7. The crops

Best: `4140-4500` (the lower small glint is torn by black pixels today and whole in round 2) and
`5100-5480` (the pit's rim is crisp, its torn upper edge is whole). `4500-4720` shows less. The first
column of the author's crops is a finished picture with the glint layer and sharpening, the others are
bare merges. **Nobody has seen a finished picture with the switches on.**

## 8. The switches' texts (READ, `probe-texts.py`)

Both are in `shelf/switches.toml`, marked not cleared and not timed. `colour` is offered as a value and
not described. Nothing says that either join without the merge rule dims one glint in five. The rule's
text says nothing of the 6 times, of its reach, or of where it goes out.

## 9. Bytes, build and tests (MEASURED)

**Off** (`made2.py bytes`, a made four-shot stack with glints, main at `b24754065` against
`c1ec82a56`, both built by me): picture, master and depth map are the same bytes as main's, on the card
and on the processor. **On**: `colour`, `long`, the rule, and the rule with either join: card equals
processor to the byte, and each differs from unset. This holds only while no plane is filled over a half
(part 2). My build of `c1ec82a56` folds the green scarab's window to the author's bytes, card and
processor: 0 of 10,821,600 values differ.

**Sites that `colour` may not touch** (`made2.py untouched`, three planes of another made stack): 0 of
992,670 changed. 45,924 of the 87,330 others changed, so the count can fail.

**The last commit** builds. Its tests:

| Check | Result |
| --- | --- |
| `strehl-core`, the rule's five tests | pass |
| `strehl-gpu` library | 11 pass, 3 kept for the card |
| `strehl-gpu` on the card: uploads, support, window, fold, fuzz, self-test, lost device | all pass |
| `strehl-cli` library | 834 pass, 14 fail |
| `strehl-cli`, `pits-whole` | 8 pass, 1 left out by its author |
| clippy, core, gpu and cli, on the changed lines | names nothing |
| `cargo fmt --check` | gpu clean; core and cli name old lines of main only |
| `test-shelf.py`, `shelf.py --check` | pass |

Of the 14 failures 13 are the known ones of main (2 `gatefloor`, 5 `joint_pupil_bridge`, 6
`noise_pupil_bridge`). The other is `independent_actual_writer_layout_and_power`, which `integration.md`
and `qf-pitfit-round-4.md` name as one that comes and goes with the order of the tests.
It passed 3 of 3 alone. In three more whole runs the 13 failed each time; once a fourteenth, now
`independent_candidate_layout_and_source_power`, failed with them. I did not run main's library beside
it.

## 10. The race (READ, MEASURED)

- The mend asks the device until the callback has run, with short sleeps, at most 2 s. A lost device
  ends it at once. So it cannot wait for ever. After 2 s the old error comes back and still stops the
  render; that is right.
- When nothing is late it costs one look at a flag for each upload. A timing by rule 51 must measure the
  time in `upload_frames` for each plane, with and without the mend, on a typical and on a four-shot
  stack, both passes. None was run.
- The author's test on main's code (`upload-tests-on-main.rs`, fitted to main's type of flag): fails 3
  of 3 with "GPU upload buffer was not re-mapped". On `c1ec82a56`: passes 4 of 4.
- **`drain_support` has the same fault**: `probe-drain.rs` fails 3 of 3 with "GPU admission maps: a copy
  did not finish". It costs only the desktop's evidence maps for the rest of a render, not the render.

## Mends wanted, each with a probe that fails today

1. **The rule must not go out when most of a plane is filled**, and card and processor must use one
   number. Hand the plane's own noise to the processor as the card has it, or refuse in words. Probes:
   `a_bright_ground_does_not_put_the_rule_out`,
   `planes_are_held_against_one_noise_beside_a_bright_ground`, `made2.py ground`.
2. **A test that holds the 6.** The author's flat test passes with 0 in its place (`mutation.txt`).
   `flat_light_by_share_and_true_noise` has the cases; 182 planes, or dark light beside a clip, tell.
3. **The texts** of both switches. Probe: `probe-texts.py` names three gaps.
4. **`drain_support`.** Probe: `probe-drain.rs`. It may go to its own lane.
5. **`colour` or `long` without the rule** should warn, or be refused. Probe: `crossed.py`, 64 of 311.

## Before a default

Mends 1 to 3; the beetle and the dragonfly folded with both switches, by the engine; a whole render with
the glint layer on, looked at in the finished picture; timings by rule 51; and an answer for stacks
whose shorter exposure is borrowed or 1 px out of place.

## Not checked

No whole render, no new join of a real stack, no CPU fold of a whole stack, no timing. The beetle and
the dragonfly with the rule on. The author's own count of specks and its 120 short renders were not run
again. Nothing was seen in a finished picture. The flat patches were measured in the merge alone. I
tried them in the whole engine too (`made2.py flat`), but it left the shorter exposures of that made
stack out, so every switch gave the same bytes and the test says nothing. I did not find out why.
