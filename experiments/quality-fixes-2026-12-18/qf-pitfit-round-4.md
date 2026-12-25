# qf-pitfit, step 3: the form of round 4 in the engine

The page is `qf-pitdiscs/q3-spec.md` at `613da9f85` (branch `impl/qf-pitdiscs`), section "Changed in round 4". Steps 1 and 2: [qf-pitfit.md](qf-pitfit.md),
[qf-pitfit-whole.md](qf-pitfit-whole.md). The switch stays off, not cleared, not timed; the card stays refused. No number of the page is changed here.

## Plan, committed before the code

1. **A, who vouches.** `PitRead::take`: the greatest factor counts only planes whose weight is over 0 at that sample.
2. **B, the floor.** `Numbers::nobody` becomes two numbers, 1e-12 and 1/1000; `todays_share` gives the fade in the logarithm. `made` mixes already.
3. **C, the 2 px differences.** `fine_differences`: smoothed once, taken away twice, never more than is there, never against its sign.
4. **D, the noise.** The first read keeps the least and the greatest luma of a site, and what the merge's variance was there over the model's (`ulow`, `uhigh`).
   `widen` takes the model's variance at each site's own light and colour, times that. The numbers come from the `NoiseModel` the merge itself is given.
   Green has two planes in the model; its line is their mean, so that the luma's variance is half of it, as in the page.
5. **A kept window has no noise model in its list.** New windows get it there (outside their key). For the three old windows the caller names camera and ISO, and
   the engine's own profile gives the model; without either the form is refused in words. `fold.json` tells how near `u` is to 1, so a wrong name is seen.
6. **Round 3 goes out of the code.** Its folds, their hashes and its program (`strehl-s2.exe`, commit `64e516c58`) stay. A second set of rules in the engine, for a
   form that nobody will ship, would have to be kept right for nothing. The hidden check `engine-noise` goes with it: it is the form now.
   A new one, `hand-noise`, has 1.8 + 0.4 v in the model's place: the arrays were made so. `sums-64`, `placebo` and `neutral` stay.

**Lines, fixed before any fold.** Against the form of round 4 as `form4.py` makes it on the bench's own replay, in 64 bits, on all three windows: 99 % of the
values within **0.01 DN**. That script is the reviewer's, with the four changes put in by me from the page. Against the pit lane's arrays the lines are those of step 1, for
their `today` already lies 0.03 to 0.10 DN from the engine's: all values, 99 % within 0.18, 0.48 and 0.29 DN (beetle, scarab, dragonfly); of the values that the form moves,
half within 0.02 and 99 % within 1.0 DN; 1 in 10,000 over 5 DN; the mask, 99 % within 0.05. **Must fail both:** the engine's fold of round 3.
Unset: main's bytes on the three windows and on the three made stacks. A whole made render with D: its light at a window's place equals the window's, to the bit
where the window is the whole picture. The reviewers' lines are theirs; nothing is tuned to pass one.

## What came of it

**The form of round 4 is in the engine as the page has it, behind the same switch, off by default.** MEASURED on the three kept windows: against the form written from the page
on the bench's replay, in 64 bits, 99 % of the values lie within 0.0005 DN and none is over 0.1 DN off; the mask is the same. Round 3's fold fails by far.

| At the place | Engine, today -> round 3 -> round 4, strength / likeness of the grain | The clamp still writes, today -> now | To the eye |
| --- | --- | --- | --- |
| scarab 4371,4937 | 0.36/0.54 -> 0.77/0.67 -> **0.86/0.95** | 90 -> 1 % | mended |
| scarab 4290,4640 | 4.26/0.34 -> 3.89/0.08 -> **1.09/0.81** | 36 -> 4 % | the torn patch is gone; smooth olive skin is left beside it |
| scarab 4500,4720 | 0.53/0.63 -> 0.76/0.85 -> 0.83/0.85 | 95 -> 60 % | better; a smooth band is left |
| scarab 3950,3940 | 0.80/0.88 -> 0.69/0.90 -> 0.69/0.90 | 86 -> 64 % | still flat |
| scarab 4484,5320 | 1.67/0.07 -> 1.64/0.11 -> 1.63/0.10 | 0 -> 0 %; the form does not act there | as today, but for today's comb of lines, which goes |
| beetle 4945,3577 | 0.65/0.81 -> 0.99/1.00 -> **0.98/1.00** | 100 -> 0 % | mended |
| beetle 4587,3807 | 0.44/0.66 -> 0.96/0.96 -> **0.95/0.96** | 99 -> 0 % | mended |

`fiveboxes.py` (the pit lane's boxes and measure) and `clamped.py`. The placebo has a likeness of -0.19 to 0.40 on the scarab, and the beetle's first pit as today. Crops of all seven:
`qf-pitfit/crops-4/`, sharp plane, today, round 3, round 4, one framing; native above, doubled below; centre in the file's name; 1.8 MB.

## What was built

| Where | What |
| --- | --- |
| `pyramid-pit-floors.rs` | A, B, C and D of the page. `SMOOTH_TAKEN` is the named number of times that C takes the smooth part away: 2 |
| the same | `Mended::by_clamp`: which greens the last clamp wrote, now and today. An assert that the noise was noted of as many planes as the merge holds, with a test that fails |
| `strehl window` | a new window keeps its camera's noise, outside its key. For an older one: `--camera ILCE-7CR:100`; without it the form is refused in words. Hidden checks: `sums-64`, `placebo`, `neutral`, `hand-noise` (1.8 + 0.4 v), `once` (C once and not twice). `engine-noise` is gone, for it is the form |
| `fold.json`, the log, `<master>.pits.json` | how much of the place where the form acts is still written by the clamp, and in today's picture |
| `pits.rs` | a short exposure that is gone between the reads is named: "a short exposure of plane 4 is missing now" |
| `member-plan.rs` | **a fault of main's, found here:** a render on the processor could end with "RefCell already borrowed", below |

Commits: `5c1305a7a` the form; `12fb7ef31` the review's asks; `7a0eaa572` the clamp's figure; `8a9f3ce07` the fault. The program for the whole renders is built from the last.
A window's fold with round 4 holds 16 bytes a site more in the first read, 9 in the second (DERIVED for a whole picture: 0.24 and 0.14 GB).

**The fault.** In one of about fifteen made renders the program stopped in the *first* read, which is main's own: the member-1 plan borrowed its thread's buffers across a parallel loop,
and a thread that waited there could begin the next plane's measurement. It can hit a render of a four-shot stack whose planes the processor prepares two or more at a time, with or without the form (ARGUED from the code; seen once, and not again in 30 more by the older program).
On a full picture of this camera the engine prepares one plane at a time by default, for its room is bounded at 4 GiB, so there it needs `STREHL_PYRAMID_LOOKAHEAD` of 4 or more (DERIVED from `prepare_lookahead`: pictures up to about 33 megapixels are open to it).
The buffers are now taken and put back. No value changes: the same windows and masters to the byte. A fold on the card passes there too wherever the processor prepares its planes: with `STREHL_GPU_PREP=off`, or where the
card is refused the preparation (defect correction, lateral colour by component, a self-built flat field, another resampler). Only a card that prepares the planes itself does not (corrected after the review of step 3).

## The engine against the form

`form4.py`, the line of the plan (99 % within 0.01 DN), values inside 300 px from the cut edges:

| | scarab | beetle | dragonfly | |
| --- | --- | --- | --- | --- |
| 1.8 + 0.4 v put in (`hand-noise`) | 0.0005 DN, farthest 0.1 | 0.0004, 0.0 | 0.0005, 0.1 | PASS |
| **the form, the camera's model** | **0.0005 DN, farthest 0.1** | **0.0004, 0.0** | **0.0005, 0.1** | **PASS** |
| round 3's fold, which must fail | 215 DN | 51 | 48 | fails |
| the wrong pair of the two noises | 0.019 DN, fails | 0.0019 | 0.0028 | on two windows the line cannot tell 1.8 + 0.4 v from this camera's 1.78 + 0.404 v |

Against the pit lane's arrays (`against4.py`; hashes as in the page; with 1.8 + 0.4 v put in). They cannot be met to 0.01 DN: their `today` is already 0.03 to 0.10 DN from the engine's.

| Line | scarab | beetle | dragonfly |
| --- | --- | --- | --- |
| A all values, 99 % within (0.48, 0.18, 0.29 DN) | 0.097 | 0.034 | 0.126 |
| B where it moves the light: half, 99 % within (0.02, 1.0) | 0.009, 0.12 | 0.0001, 0.062 | 0.0005, 0.18 |
| C over 5 DN off, in 10,000 (1) | 0.07 | 0.01 | 0.03 |
| D the mask, 99 % within (0.05); mean off (0.002) | 0.0010; 0.00001 | 0.0002; 0.00000 | 0.0006; 0.00001 |
| round 3 and today, which must fail all | fail | fail | fail |

With the camera's own model all four still pass (A 0.108, 0.035, 0.127). Lights of the form's folds, first 16 figures of SHA-256: scarab `2c4d5d021882e9d7`, beetle `f20473d9384acb59`,
dragonfly `e0fab459f0573d75`. Two different programs of this step give the same.

## D, the noise

- **1.8 + 0.4 v against the camera's model** (`noisediff.py`, both with the planes' own factor): next to nothing. The mask is nowhere over 0.017 off, no line changes in any shown figure. The
  light is over 1 DN off on 0.05 % of the scarab's values, at most 49 DN; 0.001 % on the dragonfly; none on the beetle to three figures.
- **The planes' own factor is what moves the mask**, as step 2 measured: over 0.05 off on 6.5 % of the scarab's sites, 2.6 % of the beetle's, 3.3 % of the dragonfly's
  ([table](qf-pitfit-whole.md)). It mends nothing by itself. It is the project's one noise model in place of numbers fitted by hand.
- `fold.json` says that 97 to 98 % of the darkest and brightest places have the model's noise to 1 %, and never less than 0.89 of it; the rest is a fused shorter exposure or a plane rebuilt from moved shots.
- **Both routes use it.** The made whole renders give the light of a window as large as the picture to the bit, on three stacks, one of them with light from a third exposure.

## The reviewers' lines on the engine's folds

`noise4.sh`, `judge4.sh`, `lines4.sh`: their scripts and the pit lane's, only the folder's name changed. Round 3 -> round 4. Every figure of the pit lane's replay comes out again.

| Line | scarab | beetle | dragonfly | |
| --- | --- | --- | --- | --- |
| 1 flat blocks mended | 0.57 -> 0.59 | 0.79 -> 0.81 | 0.52 -> 0.53 | |
| 2 blocks good today and not now | 5 -> 6 | 2 -> 2 | 2 -> 3 | |
| foreign light, own and clumps' measure (today) | 0.402, 0.493 % (0.542, 0.631) | 2.207, 2.053 % (2.224, 2.071) | **1.072, 1.178 (0.960, 1.044)** | dragonfly **FAILS**, as in replay |
| ground, worst ring, 0.1 DN | 0.002 | 0.006 | no ground | PASS |
| comb: places over 3 % of the light (today) | 1.16 -> 0.36 % (3.32) | 0.07 -> 0.04 % (1.32) | not measured | PASS |
| noise in the darkest tenth over today, 1.10 and 1.50 | 0.818, 1.05 | 0.883, 1.01 | 0.921, 1.11 | PASS |
| **new weave, glints of all; bound 1 %** | 140 -> **1** of 672 | 63 -> **10** of 257 | 12 -> **1** of 135 | beetle **FAILS** (3.9 %) |
| torn px at the rims (today) | 4.46 -> 3.93 % (4.95) | 2.49 -> 2.30 (2.94) | 1.28 -> 1.16 (1.35) | |
| things that lose over a tenth of today | 2 of 269 | none of 17 | not measured | |
| **still written by the clamp where it acts** (today) | 12.4 % (45.9) | 4.2 % (23.1) | 15.9 % (40.2) | the review's replay: 12.5 (46), 4.2 (23) |

Made hairs: nine alone, least 0.94 of today, PASS. **Beside a glint least 0.64 of today, FAILS (0.9)**; over a glint 1.00, PASS. The placebo fails the foreign light (17.3 % on the scarab), the ground (0.68 DN), the hairs (0.67).
The noise of that line is drawn through the pit lane's replay, whose array came out with the page's hash; the place is the engine's. The dragonfly's two gaps are files that its window never had.

## Step S3's sentence again

| Part | Result |
| --- | --- |
| the pits keep more grain than today | **Nine of the scarab's twelve places do** (`twelve4.py`: 48 px boxes), three of them only a little (3950,3940; 4484,5320; 3960,4561). 4290,4640, 4500,4720 and the ghost 4866,4974 stay by that coarse measure. In the flat box itself 3950,3940 has less than today (first table). Both beetle pits: yes |
| the placebo does not | PASS |
| no hair or spark of the refused floor's list is lost | PASS on the four a window holds: 1.00, 1.00, 0.99, 1.07 of today's light. The other eight: NOT CHECKED, no window |
| pits made with the beetles' own numbers | PASS: five floors beside made glints go from 0.12 to 0.69 in strength to 0.78 to 0.96; the others stay to 0.01 |
| the black ground is not lifted | PASS |
| the empty rule gives the same bytes | PASS |
| an eye that is not told no longer finds the floors flat | **FAIL on the scarab, PASS on the beetle.** 30 single crops by lot, answers written before the key: flat in no sharp plane, in 10 of 10 today, in 4 of 10 with round 4 (5 with round 3): 3950,3940; 4484,5320; 4500,4720; 4290,4640. I knew the places, so I was blind to the arm only. The reviewer's sheet of 51: today 11, round 3 36, round 4 45 points |

**A price for the whole picture, from the review of round 4:** C costs about 4 % of the finest green detail far from any glint on the scarab, 3 % on the beetle. Taken once in place of twice it would halve that and leave
the beetle's weave at 5.1 %. `--pits-check once` folds it; the folds `s3-*-once` are kept.

## Unset is main

MEASURED with the program below against main's own (`tb-build-p1`, program `aef2186f`):

| | Result |
| --- | --- |
| the three windows, no switch and the haze rule, card and processor | 12 folds, main's bytes: `4cf6c546`, `cc9cb51a`; `671dff44`, `594adf02`; `3e797612`, `3448e126` |
| four made whole renders (plain; a window inside; one short exposure; two short exposures), plain, and by a recipe on both devices | 12 pairs of master and picture, main's bytes |
| the form on the same four | differs, as it must; by a recipe the same master as by the switch, marked NOT CLEARED and NOT TIMED |

## The two reviews, point by point

| Asked | Answer |
| --- | --- |
| step 2: start lines for the memory of three exposures | `whole.py`: 45 GB free for the scarab, 50 for the beetle, 40 of commit room; it says which it waits for, and takes no ticket until both are there |
| step 2: condition 2 in the record | corrected |
| step 2: planes noted = planes merged; a sentence for a short exposure that is missing | done, each with a test that fails without it |
| step 2: a made stack with light of a third exposure | done: 42,708 to 48,676 photosites in each plane come from it; the whole is the window to the bit |
| step 2: an arm of `window` that must fail | done, tried on a made stack kept twice: the form 0 of 983,040 values off, without it 611,960 off, mask at work on 41 % of the place |
| step 2: the two looks side by side; the restoration's first run | `whole.py <program> <picture> looks`; tried on the same stack, where they do differ; both warnings are in [qf-pitfit-whole.md](qf-pitfit-whole.md) |
| step 2: D as the form's own | done |
| round 4: hold with 1.8 + 0.4 v, then the camera's model again | done, above |
| round 4: the share still written by the clamp | in `fold.json`, the log and `master.pits.json`; `clamped.py` reads it by place |
| round 4: the times that C is taken, a named number | `SMOOTH_TAKEN`; `--pits-check once` |
| round 4: what a whole picture must be looked at for | the seven points are in [qf-pitfit-whole.md](qf-pitfit-whole.md) |

## The whole renders, for the root

Program: `G:/strehl-work/qf-pitfit/bin/strehl-s4.exe`, 0.1.0-alpha.6 (b7f9750a40c3), SHA-256 `8d3e310f9e3c9599...`. It is `strehl-s3.exe` (8a9f3ce07669) with main in it and the two log changes below; same light. From this folder, one at a time, the scarab first:

```
python -B qf-pitfit/whole.py G:/strehl-work/qf-pitfit/bin/strehl-s4.exe scarab unset
python -B qf-pitfit/whole.py G:/strehl-work/qf-pitfit/bin/strehl-s4.exe scarab form
python -B qf-pitfit/whole.py G:/strehl-work/qf-pitfit/bin/strehl-s4.exe scarab window
python -B qf-pitfit/whole.py G:/strehl-work/qf-pitfit/bin/strehl-s4.exe beetle unset
python -B qf-pitfit/whole.py G:/strehl-work/qf-pitfit/bin/strehl-s4.exe beetle form
python -B qf-pitfit/whole.py G:/strehl-work/qf-pitfit/bin/strehl-s4.exe beetle window
```

`... --check` reads no shot; all four recipes and both placement maps are accepted. DERIVED by the reviewer, not measured: peak about 30.5 GB (scarab) and 37 to 40 GB (beetle); with the form about 30 and
22 minutes on a quiet PC, half of that unset. The limit is 60 minutes; the guard stops a render under 10 GB of free memory. `window` is a fold of minutes.

## Tests

At `8a9f3ce07`: `strehl-core` whole, 1009 passed, 0 failed, 13 ignored in the library, and every other suite of the crate passed. `pits-whole` with the release program: 5 passed, seven times over, and the
sixth by hand. The member-1 plan's 13 passed. At `7a0eaa572`: `strehl-cli` library, 829 passed, 13 failed, the 13 that fail on main (they want captures).
Clippy with `-D warnings` stops on the crates' older code and names nothing in this lane's files; `rustfmt` is clean on them. The shelf's checks pass.

The fault of the first read did not come again: the older program ran the five tests six times more without it, the mended one six times. What shows the cure is the new test
`a_measurement_may_begin_inside_another`, not these runs.

## After the review of step 3

The review: `reviews/qf-pitfit.md`, "Step 3".

| Asked | Answer |
| --- | --- |
| `whole.py looks` could only say DIFFERENT | It judges what is applied: the white point within 1 %, the black point within 0.0003 of the white point, contrast, the highlight shoulder, the body's placing (its bend within 1 %), the ground key and the knee on or off. Both tolerances are about one step of 255 and were fixed before a real pair. The other lines are printed for the reader. `looks-test.py`: the made pair with one short exposure is called the same (white 0.2 % apart; the older script said DIFFERENT); the pair with two bright plates is called different, for the ground key fell off; each judged part wrong by itself is named |
| the sentence on the card's fold | corrected above, and narrowed: which pictures are open to the fault |
| lines that tell the two noises apart | `form4.py` asks two more: no value over 1 DN off, and the mask within 0.0001 at 99 %. MEASURED with `strehl-s4.exe`: the form passes all three on both windows (farthest 0.1 DN on the scarab, 0.0 on the beetle; mask 0.00000). The wrong pair fails both new lines on both: farthest 49.3 and 7.4 DN, mask 0.00032 and 0.00035. Round 3's fold fails all three. The dragonfly was tried twice and not judged by the new lines: the replay ends itself at 5.7 GB there, for no script may take 6 |
| `fold.json` names the camera of `--camera` | `pits.camera`; null where the window's own list has the noise, or `hand-noise` took another |
| `switches.toml` | no longer owes the review of round 4, and names it as its source |
| main's: a short exposure gone before its plane is read | the log names plane and shot. Gone at the start: "1 recorded short exposures are left out, for shots of theirs are missing: plane 7 (shot-0081.ARW)". Gone later: "plane 19: a shorter exposure is left out, and any shorter still: shot-0225.ARW.straw missing". The light is as before. A test in `pits-whole` and one of the words: 6 of 6 pass with `strehl-s4.exe`, and the older `strehl-s3.exe` fails the new one alone |

**Locks held over parallel loops** (READ, every lock, once cell and waiting slot of the command-line program, the core, the card's crate and the decoder; 405 places).
The fault of `member-plan.rs` itself is nowhere else: no lock is held across a parallel loop that the loop's own work, or another plane's, asks for again.

- **One relative of it, not changed.** `measured-assembly.rs` (`AssemblySlot`) and `pixel-shift-exact.rs` (`Slot`) let two groups be assembled at once, and a group holds its slot over parallel loops. Where groups are themselves
  items of a loop on the same pool, a thread that waits in such a loop may begin the next group and wait for a slot that its own stack holds. Then the render does not end in an error: **it stands still.**
  Two ways lead there: the restoration's reference frames (up to four at once, with both folds) and the processor's preparation where a refused highlight group is rebuilt (up to four planes at once on small pictures, one on this camera's).
- MEASURED on the shape alone (`nested-slots.rs`, 300 rounds a run): with 24 groups at once on 16 and on 32 threads, 1 of 3 runs did not end; without the slot none. **With four, eight or sixteen at once none did** (the engine has four at most by default), in 10 runs of 20 rounds and 3 of 300.
  So it is possible (ARGUED) and was not seen at the engine's own numbers.
- **The cure first named here, "a thread that already holds a slot does not wait for another", is not enough.** The independent reader ran the shape with it: with one slot, 2 of 5 runs still hung (the reader's measurement).
  A thread that holds no slot can be in the middle of a piece of the holder's loop when it waits. The right small cure: **a thread of the pool never waits, only plain threads do**, as `load` in `highlight-fusion.rs` does (`may_wait`).
  Its price is up to four groups in memory at once instead of two. It is a task of its own, not done here.
- Held over a loop, and safe by reading: the glint layer (`glint-layer.rs`, `LAYER`; the planes' preparation reads another lock for that reason) and the companion's frames in `highlight-fusion.rs` (read by several, written only by the processor's fold).
  The table in `exact-assembly.rs` is built on plain threads for this very reason.

**The program `strehl-s4.exe`** (MEASURED): the window lights of `off`, `today` and the form are those of `strehl-s3.exe` to the byte on all three windows; without the form its made masters are main's, on both folds, for three made stacks.
`strehl-cli` library: 831 passed and the same 13 failed. One run before it had a fourteenth, `m194c ... independent_actual_writer_layout_and_power`, "the glint layer is off". It passed in the next whole run and in the runs of its group alone.
The layer's state is one for the whole process and the tests run side by side, so another test may have cleared it (ARGUED). Nothing of it was changed here.

## What is owed

- **A whole picture**: the six commands, the seven points, the owner's look. No made stack runs the restoration filter, so its first run on this light is the first real render.
- **Three lines fail and stay so, for the form is not this lane's to change:** weave on 3.9 % of the beetle's glints (bound 1 %), a made hair beside a glint at 0.64 of today (0.9), foreign light on the dragonfly above today's.
- Three of the scarab's five places are still written by the clamp or not reached.
- A window or subject that nothing was tuned on. The card's fold. Any timing.
