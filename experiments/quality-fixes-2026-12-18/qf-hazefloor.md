# A contrast floor for the rule of relative evidence

> **Status, 2026-12-23: built in both folds behind a switch that is off by default. Fit to go with the rule, in my
> judgement; the rule is still not a default.** It keeps 99 to 101 % of the rule's gain on the six subjects where the
> default fails on skin in focus. It takes the new false patches on the dark beetle from 83 blocks to 11 and dims the
> worst to a third. It cuts none of 59 small real things. Traces of two patches and the first jewel beetle's yellow
> patch stay. Nothing is timed. Reviewed: fit to join main behind its switch, see "After the review".

Lane `impl/qf-hazefloor`, from main `083bf6f47`, row `quality-fixes-qf-hazefloor-2026-12-23`. The rule is
[qf-hazerule.md](qf-hazerule.md), its candidate [qf-c25.md](qf-c25.md). The finding and the floor are the
reviewer's (section 10 of the review of `qf-hazerule`, branch `impl/qf-review-hazerule`).

All figures are MEASURED on finished masters, after the restoration, device fold, unless marked. The failure
lines F1 to F7 were committed before a line of the floor was built
([expected-before-running.txt](qf-hazefloor/expected-before-running.txt), `2a0829ac5`).

## The fault and the floor

The rule takes weight from a plane whose finest detail is weak beside the best plane's. On a dark jewel beetle it
brought back scratches that the default loses, and it also made smooth green patches on bare skin. The patches
are the blurred light of a glint at another depth. Evidence is counted in units of noise, and a bright blur has
many of them although it has almost no structure.

The floor asks for structure as a share of light. With d the plane's finest detail at a place, its noise taken off,
and L the plane's own light there:

- d under 4 % of L: the plane gives the rule no evidence;
- d over 8 % of L: it gives all of it;
- between, a straight ramp;
- L of 0 or less: no evidence. L between 0 and 1 DN counts as 1 DN.

The plane keeps today's weight as far as the rule leaves it. The floor changes only what the rule counts as
evidence, at levels 2 to the base. Levels 0 and 1 are untouched.

## What was built

| Switch | What it gives |
| --- | --- |
| `STREHL_PYRAMID_COARSE_EVIDENCE` unset | today's fold |
| `=relative` | the rule as candidate 25 has it |
| `=relative-contrast` | the rule with the floor, 4 % and 8 % |
| `STREHL_PYRAMID_COARSE_EVIDENCE_CONTRAST=0.03,0.06` | other numbers, for experiments. Refused without `relative-contrast` |

- The light is the luma's Gaussian level that the fold makes anyway, copied out before the pyramid takes its
  differences. **No new buffer or binding on the device.** The copies take about 5 MB of the work arena at full
  size (DERIVED); on the CPU each worker keeps one set.
- The square root is the fold's own portable one, the same operand for operand in both folds.
- The log's line and the record's `coarse_evidence` name the floor's two numbers.

### The proofs

| What | Result |
| --- | --- |
| Unset, whole stacks: weevil, butterfly, dragonfly, close-up | main's bytes |
| `relative`, whole stacks: close-up, green-gold scarab, dark beetle | candidate 25's bytes |
| Device against CPU, floor on: self-test, fold test, 24 random made stacks (and 24 for the plain rule) | equal bits |
| Broken versions of the device fold, 19 | all caught by at least one of the three device tests |
| Broken versions of the CPU fold and its reading, 12 | all caught (two only after `5bc39f5e7` gave them a test) |
| Broken versions of the command line, 4 | all caught; the 12 tests pass with the code intact |
| `strehl-core`, whole crate; `strehl-gpu`, host tests | 967 and 11 passed, 0 failed |

- **The self-test candidate 25 owed is mended.** It now folds six made stacks, floor included, and catches both of
  the review's broken shaders: "blend map ignored under the rule" and "least evidence not applied to a plane".
- **What the self-test does not see:** a device fold without the floor's least light of 1 DN. Only the random
  stacks see it. It moves a result only where the detail is under 0.08 DN, and there the rule's ramp is closed.
- **Main's own fold differs on the device below 1.2e-38 DN**, with the rule off as well: a finished value that
  small is not flushed in the same way. The made stacks are rounded to 1/256 DN so that no test asks for it. No
  camera value is that small.
- **One real stack, both folds: equal files.** The night-11 close-up (64 planes) with the floor: `c963ef7d3eda3a80` on
  the device and with `STREHL_GPU_FOLD=off`, program `6d66c6fb26d4eec8` (built from `d93d2eb33`). The floor acts there:
  the plain rule gives `044e8a2f989d6611`. The CPU render held 33.5 GB of private memory at the most and left 10.4 GB
  available at the least. The root allowed this one render; more real stacks were not tried.

## Results against the lines

| Line | Held? |
| --- | --- |
| F1 the gain stays | **yes**: 99 to 101 % on the six subjects with a gain on skin in focus |
| F2 the false patches go | **yes**: 11 new blocks of 83 stay (line: 25), the worst patch keeps 35 % of the added light (line: half) |
| F3 the discs are no worse | **yes**: one 0.01 further off than with the rule (line: 0.03), two nearer |
| F4 small real things stay | **yes**: 59 of 59, both scales whole |
| F5 faint texture is not cut | **yes, on thin evidence**: 0 of 1,590 faint blocks worse, but only 36 where there is a gain to lose |
| F6 no new light on black | **yes** |
| F7 the number holds elsewhere | **yes**, with one gap: black ground was not looked at on the two new subjects |

| Guess | Result |
| --- | --- |
| a. the scales are spared because levels 0 and 1 are left alone | right in effect; the reason is ARGUED |
| b. the green-gold scarab suffers first | wrong: it keeps 100 % |
| c. more false blocks than in the replay after the restoration | wrong: 11 there, 11 here (the rule alone: 82, 83) |
| d. the noise model is not what the number should follow | right (section "The number") |

### Gain (F1, F5)

*Firm* blocks are the reviewer's: textured blocks of 32 px whose captured sharp plane is certain. The table has
those where the default fails (E over 0.5). E is the error of detail against the raws.

| Subject | Firm blocks, default fails | E: default, rule, floor | Gain kept | Light off, % | Worse than the rule by 0.1 |
| --- | --- | --- | --- | --- | --- |
| Dark beetle (Sternocera), pass A | 317 | 0.644, 0.269, 0.269 | **100 %** | 30.6, 3.2, 3.2 | 0 |
| Dragonfly | 840 | 0.691, 0.224, 0.221 | **101 %** | 22.4, 6.1, 6.0 | 0 |
| Green-gold scarab | 233 | 0.630, 0.266, 0.266 | **100 %** | 14.8, 2.5, 2.4 | 0 |
| Green scarab | 807 | 0.638, 0.541, 0.541 | **100 %** | 22.9, 10.6, 10.4 | 0 |
| First jewel beetle, pass 1 | 159 | 0.542, 0.513, 0.513 | **100 %** | 3.2, 1.7, 1.7 | 0 |
| Butterfly, not used for the choice | 79 | 0.559, 0.224, 0.228 | **99 %** | 18.3, 2.9, 2.7 | 0 |
| Close-up of night 11, not used for the choice | 83 | 0.615, 0.596, 0.543 | 377 % | 8.1, 7.0, 5.1 | 6, and 21 better |
| Weevil | 3 | | the default does not fail here | | 0 |

On no subject does a firm block fail with the floor alone.

![green-gold scarab](qf-hazefloor/crops/green-gold.jpg)

The scarab's grain beside white rims: lost by default, back with the rule, the same with the floor.

**Firm blocks and all blocks.** Over all textured blocks the shares are smaller on two subjects, and the reason
matters. Mean of E, held at 1.5, over the blocks where the default fails:

| Subject | All: blocks, gain of the rule, kept | Firm: kept | Loose: kept |
| --- | --- | --- | --- |
| Dark beetle | 5,091, 0.037, **87 %** (64 % by the median) | 100 % | 68 % |
| Dragonfly | 2,632, 0.195, 102 % | 101 % | 103 % |
| Green-gold scarab | 766, 0.156, 99 % | 100 % | 96 % |
| Green scarab | 1,800, 0.116, 101 % | 100 % | 101 % |
| First jewel beetle | 2,843, 0.014, 93 % | 100 % | 86 % |
| Butterfly | 405, 0.126, 101 % | 101 % | 101 % |
| Close-up | 3,828, 0.005, **71 %** | 193 % | 44 % |
| Weevil | 668, 0.017, 98 % | 100 % | 97 % |

- In a loose block the captured "sharp plane" is not certain. It can itself be the light of another depth, and then
  a false patch scores as a gain.
- **Dark beetle:** in the review's first rectangle the floor gives up 11 % of the rule's gain, and 80 % of that lies
  in blocks where the rule is brighter than every plane near the skin's own depth. It is the false patches
  themselves. In the other blocks it gives up 1.60 of 63.76, 2.5 % (`scripts/loose-st.py`).
- **Close-up:** the blocks that lose most, and the firm ones that do, lie mostly in light that no plane has in
  focus. I looked at seven of them at native size. Six are such places: the floor gives today's result there, and
  neither picture is right or wrong. At the seventh (2704,6064) I see no difference.

**Faint texture (F5).** Firm blocks whose captured detail is under 8 % of their light: 1,030 on the green-gold
scarab, 260 on the close-up, 168 on the jewel beetle, 102 on the butterfly, 30 on the other four. None is worse than
with the rule by 0.1. Where the default fails and the block is faint, the scarab keeps 100 % (36 blocks).
**The weevil is not a subject of faint texture by this measure**: one block of 17,173. Under 4 % there are 31 firm
blocks in all, 2 of which the default fails. So a smooth shell or wing with real texture under 4 % beside something
bright has still not been seen.

What must happen there (ARGUED): the sharp plane gives no evidence, so the rule does not find it. If no other plane
has contrast, today's result stands. If a wrong plane has it, the rule can now work against the sharp one, which is
worse than the default. No block of the eight subjects shows it.

### False patches (F2)

Dark jewel beetle, the reviewer's blocks: over 1.5 times the brightest plane near the skin's depth and by over 10
DN.

| | Default | Rule | Rule with the floor |
| --- | --- | --- | --- |
| False blocks, of 7,712 | 172 | 178 | **67** |
| Of these not false in the default | 0 | 83 | **11** |
| Brightest false block, DN | 130 | 255 | 110 |

| Place, picture px | Default | Rule | Floor | Share of the rule's added light that stays |
| --- | --- | --- | --- | --- |
| 4431,3248, the worst | 24 | 334 | 133 | 35 % |
| 5775,2576 | 78 | 167 | 134 | 63 % |
| 4239,3088 | 21 | 48 | 37 | 59 % |
| 4655,1776 | 15 | 40 | 29 | 55 % |
| 6559,3552 | 9 | 46 | 16 | 21 % |
| 6350,3750, a false patch of the default | 137 | 53 | 51 | |

Green, DN, mean of 20 px. The replay had said 82 to 11, and 177 to 67 for all.

![default, rule, floor and the captured plane](qf-hazefloor/crops/dark-beetle.jpg)

Rows: default, rule, rule with the floor, captured plane. The first three columns are false patches: they shrink
and grow dim, and at the first two a trace stays. The fourth is the gain, which the floor keeps.

### Discs and the yellow patch (F3)

Light of the ring round the dragonfly's glints over the same ring in the glint's own plane; 1 is right.

| Disc | Default | Rule | Floor |
| --- | --- | --- | --- |
| 6772,1247 | 0.73 | 0.90 | 0.89 |
| 7819,1412 | 0.69 | 1.08 | 1.01 |
| 2451,2035 | 1.15 | 1.35 | 1.27 |

Crops: [dragonfly.jpg](qf-hazefloor/crops/dragonfly.jpg), [jewel-beetle.jpg](qf-hazefloor/crops/jewel-beetle.jpg).

**The first jewel beetle's yellow patch stays**, as the replay said: at 2134,1046 (32 px) the default has 28 DN, the
rule 67, the floor 56, the sharp plane 96. The hairs beside it keep their light (86, 90 and 91 DN with the floor,
86, 90 and 92 with the rule).

### Small real things (F4)

The 59 things that the earlier floor's review sorted by eye as real, on five stacks. The least of them keeps 0.99
of the light it has with the rule. The weevil's two scales:

| Scale | Default | Rule | Floor | The earlier floor, its replay |
| --- | --- | --- | --- | --- |
| 6280,1064 | 265 | 265 | **265 DN** | 226 to 99 |
| 6108,1118 | 199 | 201 | **201 DN** | 179 to 103 |

Why this floor spares them: the earlier one acted on the weights at levels 0 and 1, where a scale lives. This one
acts on the evidence of the rule at levels 2 and coarser (ARGUED). Crop:
[weevil-scales.jpg](qf-hazefloor/crops/weevil-scales.jpg).

### Black ground (F6)

The review's `ground.py` on the HDR exports, the floor against the rule. Shapes that are black with the rule and lit
with the floor, over 12 px from lit parts and over 0.02 nits: one on the dark beetle (6575,2086, 0.045 nits), three
on the dragonfly (44 px and smaller, 0.027 nits at most), one on the first jewel beetle (2118,2849, 0.055 nits), none
on the two scarabs. At each the picture's light lies under the least light of any captured plane or inside the
planes' range (for example 3.4 DN where the planes have 4.4 to 138). So it is not new light but the black border
moved. At the jewel beetle's I looked at native size: nothing is seen. The butterfly and the
close-up were not exported.

## The number (F7)

The butterfly and the close-up were not used to choose 4 %. Both hold F1 and F5 (tables above). Two other pairs of
numbers, whole masters:

| | 3 and 6 % | **4 and 8 %** | 6 and 12 % |
| --- | --- | --- | --- |
| Dark beetle: gain kept | 100 % | 100 % | 100 % |
| New false blocks, of 83 | 14 | **11** | 11 |
| 4431,3248: share of the added light that stays | 37 % | 35 % | 35 % |
| 5775,2576: the same | 112 % | 63 % | 10 % |
| Green-gold scarab: gain kept, faint blocks | 100, 100 % | 100, 100 % | 100, 100 % |
| Butterfly: gain kept; worse than the rule by 0.1 | 98 %; 0 | 99 %; 0 | 98 %; 1 |
| Weevil's scales, of the rule's light | 1.00, 1.00 | 1.00, 1.00 | 1.00, 1.00 |

The scarab at 3 and 6 % was measured by `one-arm.py`, whose control gave the known arm back exactly.

So the number is not a lucky one: a factor of two between the outer pairs changes little. The replay of the review
goes on: 8 and 16 % still held, 16 and 32 % took two thirds of the scarab's gain. 6 and 12 % clears one more patch at
no loss seen on these four subjects, but the dragonfly, the green scarab, the jewel beetle and the close-up were not
tried with it. I kept 4 and 8 %.

**What should 4 % and 8 % follow?** `scripts/planes.py` asks the review's replay, before the restoration, what
separates a sharp plane from a wrong one, at every cell of levels 2 to 4 in textured blocks over the rule's ramp.
*Right* is the greatest contrast of the planes within 3 of the block's sharp plane. *Wrong* is the contrast of a plane
more than 12 away that wins under the rule.

| Subject, two rectangles | Right: 5 %, median | Right under 4 %, under 8 % | Wrong: median | Best single border |
| --- | --- | --- | --- | --- |
| Dark beetle | 0.21, 0.50 | 0.0, 0.2 % | 0.06, 0.07 | 0.20, 0.17 |
| Dragonfly | 0.09, 0.26 and 0.08, 0.22 | 0.7, 3.1 % and 1.3, 5.1 % | 0.14, 0.08 | 0.20, 0.13 |
| Green-gold scarab | 0.10, 0.18 and 0.09, 0.17 | 0.0, 0.7 % and 0.5, 1.9 % | 0.11, 0.17 | 0.09, 0.10 |
| Green scarab | 0.15, 0.43 and 0.12, 0.33 | 0.4, 1.1 % and 1.6, 2.9 % | 0.19, 0.06 | 0.24, 0.13 |

- **Not the noise model.** The noise is taken off already. Over light from 60 DN to over 1,000 DN, where the noise's
  share falls by a factor of four, the best border stays between 0.18 and 0.26 on the dark beetle and the dragonfly's
  first rectangle.
- **Not the level.** The border does not move one way from level 2 to 4 (0.17, 0.24, 0.22 on the dragonfly).
- **The subject.** The border goes from 0.09 to 0.24. What bounds it is the subject's own faintest real contrast:
  8 % lies at or just under the lowest twentieth of the sharp planes on all four. 16 % lies over it on three, and over
  nearly half of the green-gold scarab's sharp cells, which is why that scarab lost its gain there (ARGUED).
- So 4 % and 8 % are a **safe** number, not the best one. A fold that knew the subject's own contrast could go to
  twice that on the dark beetle and remove more. It would need a look at the stack before the fold, or slots by
  contrast. I do not recommend it before a subject shows the need.
- Bright smooth parts are where the floor comes nearest to real texture: on the dragonfly over 1,000 DN 6 and 10 % of
  the sharp planes lie under 4 %. Its blocks over 500 DN keep 100 % of the gain all the same.
- UNVERIFIED: another lens, a smaller aperture or a higher magnification lowers the finest contrast of everything.
  The close-up at 2.83 times is the only such subject tried.

## Is it fit?

**Yes: the floor is fit to go with the rule, and the rule should not be used without it.** It keeps the rule's gain
on every subject where there is one, takes seven of eight new false blocks away, and cuts none of the 59 small real
things. It costs no buffer.

**It is not a cure, and this does not make the rule a default.** On the dark beetle 11 new false blocks stay, a trace
of two patches can be seen when the shadows are lifted, and the first jewel beetle's yellow patch stays. The
independent review came to the same judgement, see "After the review".

## Owed before the rule could be a default

1. Done: the independent review of this lane, see "After the review".
2. **Rule 51 timings, not run here.** For each of unset, `relative` and `relative-contrast`: first and later render, on
   the device and on the CPU fold, on a typical stack (dragonfly) and on the one with the most work for the rule (jewel
   beetle, pass 2), with `STREHL_FOLD_TRACE=1`, peak memory and host load. Also unset against main, because the shader
   file changed: candidate 25 saw the driver compile again.
3. **A subject of faint texture**: a smooth shell or a wing with real texture under 4 % of its light, beside something
   bright. It should be nowhere worse than the plain rule.
4. **The dark beetle's pass B** and the jewel beetle's pass 2 with the floor. Not rendered here.
5. **The three switches together** (`STREHL_SITE_HITS`, `STREHL_HOT_SITES`, this one), device and CPU fold.
6. From candidate 25, still open: the room check that counts one half-stack with the rule off, a real desktop
   window, smoothness.
7. **The owner's look** at the dark beetle, the scarab and the dragonfly, default against floor, at native size.

## After the review

The review (`reviews/qf-hazefloor.md` on `impl/qf-review-hazerule`) found the floor fit to join main behind its
switch, and not yet a default. It found no fault in the code. It asked for three things, done here in
`65f6dca0c`.

**1. Frames with band gains of their own.** A device fold that takes the first frame's band gain for every frame
passed every test, and it changes a real picture. Every made frame had the same gains; a render measures them
for each frame. Now frame `f` has gains times 1 + 0.11 `f`, in `relative-evidence-fuzz.rs` and in the rule's
stacks of the device's self-test (`MADE`). Kept verdicts of the rule's self-test are asked again
(`selftest-relative3`).

**2. A test that the device is tried on the rule.** A render that skipped the rule's self-test passed every
test. The new test `a_render_with_the_rule_first_tests_the_device_on_it` starts a fold as a render does, with a
made device that folds as the CPU does but not under the rule. The fold must ask for both self-tests and must
then go to the CPU. It needs no GPU. It checks the default route: `STREHL_GPU_FOLD=on` asks for no self-test,
with the rule or without. That is older than the rule and is not changed.

The broken versions were made in a scratch copy of the sources by [gap.py](qf-hazefloor/scripts/gap.py)
([table](qf-hazefloor/tables/gap.txt)). MEASURED:

| Version | Before (the review's table) | Now |
| --- | --- | --- |
| Device: the first frame's band gain for every frame | passes the self-test and the fuzz test | **both fail** |
| The rule's self-test is skipped with the floor | passes the 12 tests | **the new test fails** |
| The render does not ask for the rule's self-test at all | not tried | **the new test fails** |
| The code as it is | passes | passes |

- Tests with the code as it is: `strehl-core` whole crate, 967 passed (and 218 in its other test programs);
  `strehl-gpu`, 11 host tests and the 10 device tests of the fold, the fuzz and the self-test; `strehl-cli`, the
  14 tests that touch the rule. None failed. The full command-line suite was not run.
- The program is new, `f42c6a1eeefa6b35`, because the self-test is part of it. **Unset it still gives main's
  bytes** on the two stacks hashed again: close-up `cc01f466981193a7`, butterfly `542524b15043f69c`.

**3. Both folds on a stack with an exposure ladder.** `stack-1796854665711-8919`, 16 planes, three exposures of
four shots, with the floor. Device: `0ef9039692b45042`, the reviewer's hash. **CPU fold: OWED.** The one render
that was allowed started with 45 GB available and was stopped by the memory watch after 55 seconds, in the first
plane of the full pass, at 9.3 GB available (the line is 10). It then held 33.5 GB of private memory. It wrote
no master, so nothing is known yet about both folds on such a stack. **Until the CPU file is `0ef9039692b45042`
as well, nobody should use the switch.** Another try should start with about 50 GB available.

Still open from the review, and not begun here: the floor beside `STREHL_HIGHLIGHT_VARIANCE=rank` on the green
scarab; a real smooth shell beside a strong glint; the timings; the three switches together. The review also
showed that the floor can be worse than the default on faint texture right beside a strong glint, where the
default has lost that texture already.

## Slips

- **One whole stack was folded on the CPU without the root's word**: the first weevil with the floor was queued
  before the device's test had passed, and the driver allowed the fall back. It held the lock for 17 minutes, 2 over
  the limit. The driver now folds on the device or fails. Its master, from an earlier build, was overwritten and is
  used for nothing.
- The memory watch stopped one run of broken versions at 9.0 GB available and left a broken line in a source file.
  It was put back before anything was built or committed; the script now refuses to start on a changed tree.

## Files

[`qf-hazefloor/`](qf-hazefloor/): `expected-before-running.txt`, `scripts/` (each says how it is run), `tables/`,
`crops/` with `captions.txt`. Masters: `G:\strehl-work\qf-hazefloor\runs`.
