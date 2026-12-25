# qf-pitfit, step 2: one whole picture with the form, on the processor

Step 1 is [qf-pitfit.md](qf-pitfit.md). The switch stays off, not cleared, not timed; the card stays refused.

## Plan, committed before the code

1. **The owner's recipes.** Both chosen pictures (beetle, green scarab) name three switches: `STREHL_GLINT_LAYER_RING=layer`,
   `STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast`, `STREHL_SITE_HITS=reject`. The form needs the second and has nothing against
   the others: one acts after the merge, one on the decoded shots, which both reads decode the same way. A fourth line, `haze_from = "1"`,
   stands only in the beetle's recipe of qf-hazefine, a picture that is not chosen. The form refuses it: its weights and its page stand on
   the rule from size 2 on. It would take about twenty lines, and the pit lane's replay on that rule first.
2. **Where the second read goes.** After the first fold: the halves share their evidence and are finished for the restoration, as today;
   they become one merge; its averaging gate is judged; `PitRead` is made of it. Then the merge is let go, and all shots are read again:
   same source, same order, same `prepare_frame_into`, decoders ahead and slots side by side as in the first fold.
   What the first fold feeds beside its merge (depth measurement, glint layer, reference crops, kept window, live view) is not fed twice.
3. **The two reads must see the same planes.** The first read keeps a 64-bit sum over every prepared plane, its noise and its floors. The
   second read compares it. A plane that differs, or is missing, stops the render with a sentence. Unset, no sum is made.
4. **Memory (DERIVED, 15.05 M sites, 12 channels).** Now: two halves 8.5 GB, and the slots of the planes in work. Second read: 4.6 GB, the
   finished halves 1.4 GB, the same slots. Between them, without slots: one half 4.3 + 4.6 + 1.4 GB. So the peak stays the first read's.
5. **Short exposures.** Fused in the preparation of each plane, so the second read has them the same way. The shift and the ratio that the
   first read measured are kept until the render ends; the pass over the companions is opened a second time.
6. **Glint layer** (the glint patches): its sums come from the first read alone; its mask and its blend are made on the new light.
7. **Restoration.** The picture it filters, its hot tiles and its chroma are the new light; the reference shots are as ever. Its noise is still
   measured on the halves of the first read: the form makes no halves. The log says so.
8. **Region repair, depth fusion, temporal energy** are refused by the haze rule already. **New refusals:** the card (a render must say
   `STREHL_GPU_FOLD=off`), a sensor master (its record would not name the form), anything `PitRead::refusal` names. The preview for lateral
   colour folds as today, without the form.
9. **A kept window** may be filled beside the form: it keeps the planes of the first read, and as the whole render's light the new one.
   So `strehl window --as-filled --on processor` can be held against it: that is the check below.
10. **The mask on the engine's own noise**: a hidden `--pits-check engine-noise` of `strehl window`, never the default.

**The check that the whole path is the window's path.** A made stack of files that `strehl stack` reads: four shots a plane, dark pits beside
glints, no short exposures. Lines, fixed now. (a) A window as large as the picture: all 12 channels equal the whole render's merged light to
the bit. (b) A window inside it: at most 1 DN off at the place asked for, the line of the suite for today's merge; today's own figure beside
it. (c) It can fail: the same window folded without the form is off by more than (b) somewhere, and the form acts on 0.1 % of the sites or more.

**Checked without a whole render of a real stack:** that; unset bytes on the suite, on the made stack and on the three windows; refusals.
**Not checked so:** real shots with short exposures through the second read, the peak and the time, unset bytes of a whole real render, the
restoration's gain on the new light, the look. Those need the root's renders.

## What was built

Program of every figure below: built with `--locked` from the committed tree `64e516c58`, and it calls itself that (`strehl 0.1.0-alpha.6 (64e516c5817b)`,
SHA-256 `17e99c7d0ca0b536`). MEASURED unless marked. Captures are named by label.

| Where | What |
| --- | --- |
| `crates/strehl-cli/src/merge_cmd/pits.rs` | which whole renders are refused; `Seen`, one number over every bit of each plane the first read folded; `Shots::read_again`, the second read; the mask's file |
| `merge_cmd.rs` | four short hooks: note each plane as it is folded, refuse, read again where the picture would be finished, prepare a plane without the glint layer's weights |
| `pyramid-pit-floors.rs` | `PitRead::new` takes the merge itself: its sums are freed before the second read's are made, its range is taken and not copied. New: `Extremes` (the planes' own noise), `PitMode::Neutral`, `from_today` |
| `merge_cmd/window.rs` | two more hidden checks, `--pits-check engine-noise` and `neutral`; `fold.json` names the check (`cd7ff7dfa`, a commit of its own) |
| `tests/pits-whole.rs` | made stacks of files, four shots a plane, that `strehl stack` reads |

Changed from the plan: a map of confidence, `STREHL_PLACEMENT_CHECK` and the guide frames' tones are refused too, because nobody looked at them beside
the form. The mask is written beside the master (`<master>.pits-mask.tiff`, 16 bits, one sample a site). The check on the planes' own noise does
not read a line from one plane, as first written here in code, but keeps the noise of the darkest and the brightest plane of each site.

## Unset is main's bytes

- **Windows: 12 of 12 lights equal** (`folds.py`, three windows, no switch and the haze rule, card and processor): scarab `4cf6c546`, `cc9cb51a`; beetle
  `671dff44`, `594adf02`; dragonfly `3e797612`, `3448e126`. The form's own lights are those of step 1 (`fba3386c`, `0b444075`, `b6d00ee2`).
- **Whole renders of made stacks** (`madebytes.py`, main's program `39a6f7324a6d` against this one): 9 of 9 pairs
  equal, picture and master: three stacks (plain; with short exposures and an unplaced plane; 1.8 M sites), each with no switch, by a recipe with the haze
  rule on the processor, and the same on the card. The first run called all nine different: the picture carries the program's own name. That name is now
  taken out before the hash; the 12 bytes of it were the only ones that differed.
- **Owed:** the bytes of a whole render of a real stack, unset. The first of the root's two renders of each picture gives it: the beetle's chosen master
  is `2880e8cc607410f4`, written by the card. That the processor's fold of a whole stack gives the same file was shown for another stack only.

## The whole path is the window's path

Lines fixed in the plan. `tests/pits-whole.rs`; the made stack has dark floors with grain, a glint beside each, a hair and black ground, 24 planes.

| Line | Result | |
| --- | --- | --- |
| (a) a window as large as the picture (320 x 256 sites, 12 channels): equal to the bit | 0 values differ; the form acts on 35.8 % | PASS |
| the same with two short exposures a plane and one plane that is not placed (not in the plan) | 0 values differ; acts on 35.4 % | PASS |
| (b) a window inside a larger picture (1408 x 1280 sites): at most 1 DN off at the place | today 0.001 DN at most, the form 0.003 DN at most; it acts on 36.6 % | PASS |
| (c) it can fail: today against the form | up to 1402 DN apart; over 0.1 % of the sites | PASS |

The small stack runs with the suite. (b) needs 1.6 GB of made shots and is run by hand, with a release program.

## The review's sixteen conditions

From `reviews/qf-pitfit.md`, section 8 (branch `impl/qf-review-pitdiscs`, `a8b9986a1`).

| | Met? | How it is known |
| --- | --- | --- |
| 1 the same planes twice | **met** | every render compares every bit of each prepared plane, its luma, noise and floors with the first read and stops in words if one differs. Shown on a made stack with short exposures and an unplaced plane: 23 of 24 planes, all equal. One changed bit makes another number, and another plane stops the render (`pits-tests.rs`) |
| 2 a neutral second read gives today's **fine sizes** | **met** | `--pits-check neutral` on real planes, in halves: the farthest value of any fine size is 0.0625 DN off today's on the scarab (the review's own run too), 0.02 on the beetle, 0.08 on the dragonfly. The form's own are up to 110,000 DN off. It is a check of the levels, not of the picture: the light of that fold is **not** today's, over 1 DN off on a quarter of the values, because the mask and the form's rule for the colour stay on |
| 3 halves joined first | **met** | the second read is made of the joined merge (read in the code); line (a) would fail otherwise |
| 4 the first sums go first | **met** | `PitRead::new` takes the merge. Peak of a window's fold: beetle 2.94 GB for 3.87 before, scarab 1.65 for 2.34, dragonfly 4.52 for 6.18 |
| 5 decoders ended | **met** | the first read's threads are joined and its read-ahead cleared before the hand-over (read in the code); its share of the memory below |
| 6 the peak, measured by stage | **in part** | on a made picture of 1.8 M sites, not on the greatest window: below. The 10 GB guard is the driver's and stays on |
| 7 what comes after the merge | **met** | next table |
| 8 lines that tell of the first read | **met** | the log says it of the averaging lines and of the restoration's noise. Maps of weights are refused |
| 9 the colour preview reads once | **met** | `pits::follows` is false in it. The review folded the preview on a made stack: one second read in the log, not two |
| 10 one route only | **met** | the card's fold, `auto` and `on`, is refused before a shot is read; tried with the program (`a_render_it_cannot_follow_is_not_begun`) |
| 11 keys and marks | **met** | the switch is in both kept keys (a test of step 1); a check has no way into `strehl stack`. A made stack by a recipe: the same master, marked NOT CLEARED and NOT TIMED |
| 12 unset, a small stack, both folds | **met** | above |
| 13 the whole, cut to the window, is the window | **met on made stacks** | above. For the real ones: owed, with the root's renders |
| 14 the mask beside the master | **met** | `<master>.pits-mask.tiff` |
| 15 the form that is meant to be judged | **not met** | it stands as round 3 left it. The pit lane still works on two parts; `todays_share` and `fine_differences` are the only places to change. Changed in step 3: [qf-pitfit-round-4.md](qf-pitfit-round-4.md) |
| 16 the conditions of round 3 | **not met** | no build can: new weave on over 1 % of the glints, a guard that does not fade, no window that nothing was tuned on, no third subject |

**What runs behind the merge.** Refused by name: region repair and the region-only render, calibrated fusion, temporal energy (by the haze rule); a sensor
master, a confidence map, the placement check, the guide's tones (new); the `n_eff` map (any band merge refuses it).

| Gets the new light | Tells of the first read | 
| --- | --- |
| the glint layer's mask and blend | the glint layer's sums |
| the restoration: the picture it filters, its hot tiles, its colour | its noise, from the first read's half-stacks. If the form is noisier than today at a place, the filter does not know it |
| the look, the master, a kept window's `whole.f32` | the depth map, the averaging lines, a kept window's planes and thresholds |

## The engine against the form itself

The line is now the review's: 99 % of the values within 0.01 DN of the form as the reviewer wrote it from the page alone, in 64 bits, on the bench's
replay (`form64.py`; the dragonfly would pass 6 GB there and was not tried).

| Window | mask | 99 % of the values within | over 2 DN off | farthest | |
| --- | --- | --- | --- | --- | --- |
| beetle | noise by hand | 0.0010 DN | 687 of 11.9 M | 26 DN | PASS |
| beetle | the planes' noise | 0.0010 DN | 671 | 26 DN | PASS |
| scarab | noise by hand | 0.0009 DN | 235 of 5.1 M | 21 DN | PASS |
| scarab | the planes' noise | 0.0008 DN | 231 | 20 DN | PASS |
| wrong pair (hand against planes), beetle / scarab | | 3.9 / 86 DN | | | FAIL, as it must |

`sums-64` has the sums in 64 bits and each plane's factor still in 32, as the form has it: it says nothing of a factor too small for an f32. The review
found the far values there, beside places where every weighted plane has such a factor.

## The mask on the engine's own noise

The pit lane's page has it since round 4, so step 3 made it the form's own; the hidden check and the constant below are gone from the code.

`--pits-check engine-noise`: the range rule divides by the noise that the merge was given for the darkest and the brightest plane of a site, both
kept in the first read, in place of 1.8 + 0.4 v at the least and greatest light. On most sites the two agree (the spread is within 5 % on 94 % of the scarab's sites and 97 % of the beetle's). Where a short exposure
was fused the engine's noise is far greater. It costs 16 bytes a site in the first read and 8 in the second (0.24 and 0.12 GB for a whole picture).
**It can become the form's own by one word:** `PITS_NOISE_FROM_THE_ENGINE` in `pyramid-pit-floors.rs`. Window and whole render then gather it alike;
the whole render's side is compiled and not exercised until then. The page must say it first.

**Where the mask differs** (folds `s2-*-noise` against `s2-*-pits`):

| | scarab | beetle | dragonfly |
| --- | --- | --- | --- |
| the mask is over 0.05 off, share of the sites | 6.5 % | 2.6 % | 3.3 % |
| of those, the mask is lower | 37 % | 64 % | 71 % |
| the form acts on, by hand -> by the planes | 66.5 -> 66.3 % | 40.7 -> 40.3 % | 32.7 -> 31.9 % |
| the light is over 1 DN off, share of the values | 9.1 % | 2.4 % | 2.5 % |
| the spread is over 5 % greater than by hand | 5.7 % | 2.8 % | not measured |

**The reviewer's lines: none changes sides.** By hand -> by the planes:

| Line | scarab | beetle | dragonfly |
| --- | --- | --- | --- |
| 1 flat blocks mended | 0.57 -> 0.57 | 0.79 -> 0.79 | 0.52 -> 0.52 |
| 2 blocks that pass today and now fail | 5 -> 5 | 2 -> 1 | 2 -> 2 |
| colour in the ground, worst ring | 0.001 -> 0.001 DN | 0.012 -> 0.011 | no ground |
| places over 3 % of the light | 1.16 -> 1.22 % | 0.07 -> 0.08 % | not measured |
| new weave, of the halo; of the glints | **1.67 -> 1.89 %; 20.8 -> 23.5 %** | 1.67 -> 1.69 %; 24.5 -> 24.5 % | 0.63 -> 0.63 %; 8.9 -> 8.9 % |
| torn pixels at the rims | 4.46 -> 4.62 % | 2.49 -> 2.49 % | 1.28 -> 1.29 % |
| foreign light | 0.398 -> 0.387 % | 2.192 -> 2.193 % | 1.050 -> 1.053 % |
| grain in the darkest tenth, over today | 0.908 -> 0.907 | 0.892 -> 0.891 | not measured |
| things that lose over a tenth of today | 0.007 -> 0.007 | 0 -> 0 | not measured |

Made pits: least 0.94 -> 0.95 of today, PASS both. Made hairs: beside a glint 0.66 -> 0.65, FAIL both; over a glint 1.01, PASS both.
The one movement worth a word is the scarab's new weave, already failing, and a little worse: 18 more glints. So the planes' noise is the
more honest number and mends nothing by itself. Which of the two the form shall have is the pit lane's to say.
The dragonfly's gaps: its folds for those scripts were never made, and one of them stops there with a missing file.

## Memory and time

`stages.py`, made picture of 1.8 M sites, 24 planes, private memory of the program at its most in each stage:

| | first read | hand-over | second read | finish of the form | after the merge | whole |
| --- | --- | --- | --- | --- | --- | --- |
| unset | 3.65 GB | 2.79 | - | - | - | 21 s |
| the form | 3.66 GB | 2.84 | 3.63 | 3.25 | 2.85 | 42 s |

The second read does not pass the first. The seconds are of a busy PC and are no timing.

**What to expect of a real picture, corrected after the review.** My 33 to 34 GB came from an older render with one short exposure (64 planes: 33.5 GB held
at most, 10.4 GB free at least). DERIVED by the reviewer from tables like this one: about 30.5 GB for four shots a plane and **37 to 40 GB for twelve, which is the beetle**. An
older render with three exposures began at 45 GB free and the guard stopped it in its first plane, at 9.3 GB. So a render starts from **45 GB of free
memory for the scarab and 50 GB for the beetle**, beside 40 GB of commit room. Time, DERIVED by the reviewer: about 30 minutes for the scarab's two reads and 22 for the beetle's on
a quiet PC, half of that unset.

## The two renders of each picture, for the root

The commands and what the script does stand in [qf-pitfit-round-4.md](qf-pitfit-round-4.md), for the program of step 3. The ones that stood here are withdrawn: their
start line of free memory was the driver's 27 GB, and the guard would probably have stopped them.

**For whoever reads the first real render** (from the review):

- **It is the restoration filter's first run on this light.** No made stack runs the filter ("0 usable tiles"). Where the form is noisier the filter lifts the
  grain by the same factor as beside it. Look first at the rims of the scarab's glints, with the filter, and in the master, which is without it.
- **The look is worked out again from each render's own light.** On the small made stack the form switched the ground key off and moved the white point from
  0.572 to 0.563. `whole.py` prints the two logs' `tone`, `tone ground key`, `gamut`, `glint layer` and `detail` lines side by side, and judges black, white, contrast, shoulder, body, the ground key
  and the knee. If it says DIFFERENT, the two masters are to be judged under one look, not the two pictures.

### What a whole picture must be looked at for

The seven points are the reviewer's, for round 4 (`reviews/qf-pitdiscs.md`, "Round 4", answer 8). Look in this order, at native size, the pair under one look:

1. **Flat brown skin beside glints on the scarab**, with the mask beside it. Ask of each flat place first: did the form act, and is it still the clamp? The five known
   places are 3950,3940; 4484,5320; 4371,4937; 4290,4640; 4500,4720. The log and `master.pits.json` tell how much of the mended place the clamp still writes.
2. **Softness of the finest detail far from any glint**: scales, hairs, punctures in good light. The rule for the 2 px differences works everywhere, so this is a
   price paid also where nothing was wrong: about 4 % of the finest green detail on the scarab, 3 % on the beetle, against today.
3. **Borders of the mask**: a mended patch beside an unmended one, on large smooth parts that no window holds.
4. **Bare ground beside the animal, legs and antennae before black.** The black ground must stay black. The windows hold little of it.
5. **Rims of glints**, before and after the restoration: weave, torn px, grain. The filter lifts just the sizes that the form makes, and no replay has gone through it.
6. **Thin hairs that cross in front of glints or run beside a wide one**: a third less contrast is possible there.
7. **Two surfaces in one place** (wing over wing): veils and foreign light, where the dragonfly fails its line.

## Programs that do not ask

They fold with the core's merge, never pass the merge's preflight, and so ignore the switch in silence (VERIFIED by a search for the calls): the program
`strehl-common-input` with `common-stack`; the examples `blend-render` and `blend-truth`; session fusion in the core, whose command
does ask. No normal build carries them. The examples `blend-render`, `build-gatefloor` and `native-cfa-develop` do not compile; their errors name nothing of this lane.

## Tests

At `64e516c58`: `strehl-core` whole, 1004 passed, 0 failed, 13 ignored in the library, and every other suite of the crate passed. `strehl-cli` library:
828 passed, 13 failed, the 13 that fail on main (they want captures); run on this tree just before its commit. `pits-whole`: 3 passed, and the fourth by hand, with the release program. Clippy names
nothing in this lane's files; `rustfmt` is clean on them; the shelf's checks pass. One made render of the first try ran outside the lock.
