# Review of the contrast floor (`impl/qf-hazefloor`)

> **The reviewer proposed this floor in an earlier review, so he is not independent of the idea.** He is independent of
> the code, the tests and the measurements. To make up for it, the lines below ask where the floor is worse than the
> **default**, and they look where his own replay could not.

Lane `impl/qf-review-hazerule`, row `quality-fixes-qf-review-hazefloor-2026-12-23`. Reviewed: head `8efd12715`, build
`d93d2eb33`, tests `5bc39f5e7`; its record is `qf-hazefloor.md`. Pass lines and guesses were committed before anything
was measured ([expected.txt](qf-hazefloor/expected.txt)). Figures are MEASURED unless marked. No timings were taken.

## Verdict

- **FIT TO JOIN MAIN BEHIND ITS SWITCH.** One thing first: one test line, section (d). I found no fault in the
  code, but a device fold that takes the wrong frame's band gain passes every test and changes a real picture. The second
  comparison of CPU fold and device is owed (c); it should be done before anyone uses the switch.
- **FIT TO BE THE HAZE RULE'S ONLY FORM.** Offer only the floor to a user. Keep `relative` alone as a laboratory control
  until the default is decided, because every proof and timing compares with it. Then remove it.
- **Not a default yet.** The list of what is owed is at the end.

## The lines

| Line | Result |
| --- | --- |
| L1 made faint texture: worse than the default where the rule is not | **tripped**: 9 of 72 made cases, all beside one bright glint, where the texture is lost already |
| L2 real subjects: floor alone worse than the default, over 0.1 % of blocks | **held**: 0.00 to 0.02 % |
| L3 loose blocks by an independent reference: over 20 % of the gain given up | **held**: none given up; the floor is better than the rule there |
| L4 CPU fold and device on another real stack | **OWED**: too little free memory for the CPU fold, see (c) |
| L5 five new broken versions, each to be caught | **tripped**: 4 of 6 caught; one that passes changes a real picture, one changes none |
| L6 the number | **held**: 6 and 12 % is no better over all; a border that follows the subject has little to win |
| L7 the eye | **held on the scarab; mixed on the dark beetle**, where my eye liked the default's false darkness |

Guesses: g1 right in kind, but the range is 1 to 4 % and not 2 to 4 %. g2 right. g3 open. g4 right: two pass.
g5 open: only those two subjects were looked at.

## (a) Faint texture

### Made stacks

72 made stacks went through the product's CPU fold ([faint.py](qf-hazefloor/scripts/faint.py),
[faint-fold.rs](qf-hazefloor/scripts/faint-fold.rs); [table](qf-hazefloor/tables/faint-made.txt)). A flat surface
with texture of 1 to 10 % lies in one plane. Dark hairs, bright hairs or a glint lie 18 planes away. E is the error of
detail against the clean plane: 0 is right, 1 is as bad as no texture.

- **Hairs, 36 stacks: never worse than the default.** At 2 and 3 % the rule brings back coarse mottling and the floor
  does not (light 4,000 DN, 2 %: E 0.20, 0.11, 0.20 for default, rule, floor). The floor gives today's picture there.
- **A weak glint, 18 stacks: never worse than the default by 0.05.**
- **A strong glint, 18 stacks: worse in 12, and in 9 of them the plain rule is not.** Its light is twice the surface's at
  10 px. The texture is 1 to 4 %. E of fine detail rises by 0.05 to 0.15. The worst goes from 0.96 to 1.11.
- In all 12 the default's own E is 0.81 or more: the texture is lost already. The floor makes a lost place a little
  worse. It does not lose a place that the default holds.

The author's argument is right: with no evidence from the sharp plane, a wrong plane with contrast can win.

![made glint](qf-hazefloor/crops/faint-made.png)

Clean, default, rule, floor: texture 3 %, 100 px at four times. The arcs of the glint's rims are a little stronger with
the floor.

**A first set of 126 made stacks was thrown away.** It judged a zone inside the glint's own blur, where every arm
failed (E 3 to 20), so it could show nothing.

### Real subjects

All textured blocks of eight subjects, on the author's masters ([worse.py](qf-hazefloor/scripts/worse.py)):

| Subject | Textured | Worse than the default by 0.1: rule, floor | Floor alone | Better by 0.1: floor |
| --- | --- | --- | --- | --- |
| Dark beetle | 33,113 | 32, 33 | 6 | 1,061 |
| Dragonfly | 28,164 | 80, 61 | 1 | 2,093 |
| Green-gold scarab | 13,358 | 9, 9 | 1 | 627 |
| **Green scarab** | 16,937 | **219, 222 (1.3 %)** | 5 | 1,151 |
| First jewel beetle | 39,584 | 3, 5 | 2 | 222 |
| Weevil | 19,040 | 1, 1 | 0 | 83 |
| Butterfly | 50,884 | 11, 12 | 1 | 680 |
| Close-up | 14,796 | 31, 12 | 1 | 131 |

- I looked at three of the floor-alone places at four times. At two of them the *reference* is wrong: the
  "captured sharp plane" is the light of another depth. At 6928,3024 the floor dims that patch and is marked down for it.
  At 2256,4848 rule and floor look alike, and both show a hair that the default loses. At the third (5808,1008) I see no
  difference. Crops: [st4x.png](qf-hazefloor/crops/st4x.png), [ggs4x.png](qf-hazefloor/crops/ggs4x.png).
- The light is further off by 10 points with the floor alone in 53 blocks of the dark beetle and 11 of the jewel
  beetle. In all of them the floor is darker. I looked at three on the dark beetle. All three are false patches that the
  floor dims, two of them **patches that the default has as well**.

![patches that the default has too](qf-hazefloor/crops/st4xb.png)

Default, rule, floor, captured plane; 80 px at four times. The white fields in the last column are the reference's fault.

- **Dragonfly's membrane, detail under 4 % of its light**: 2,139 blocks, E 0.999 in all three arms. The reference there
  is noise, so this subject cannot answer the question. At 4 to 8 % with a steady reference: 42 blocks, 0.396, 0.376,
  0.377, none worse ([faint-real.py](qf-hazefloor/scripts/faint-real.py)).
- **Close-up, under 4 % with a steady reference**: 174 blocks at 7,000 DN, E 0.338, 0.324, 0.336. None is worse than the
  default by 0.1. Two are worse than the rule. **This is real faint texture, and the floor gives today's picture there.**
- **Small bright points** ([points.py](qf-hazefloor/scripts/points.py)): of 713,385 on six subjects, the floor alone
  halves 4, all on the dragonfly.

### The harm that is there is the plain rule's

**On the green scarab the rule halves 1,122 of 64,638 small bright points, and the floor does not help (1,120).** By the
raws most of them are false points of the default. But over all points 823 are further from the raws by 0.1 with the floor,
against 4,081 nearer. With `STREHL_HIGHLIGHT_VARIANCE=rank` beside the plain rule the 823 become 196, and 9,587 are
nearer. Rank with the floor was not rendered. The rule should not become a default on such a subject without that switch.
Crop: [gsworse.png](qf-hazefloor/crops/gsworse.png).

## (b) Are the firm blocks a fair count?

**Yes, and claim 3 is too hard on the floor, not too kind.** A loose block's own "sharp plane" is often the glint's blur.
[neigh.py](qf-hazefloor/scripts/neigh.py) takes the depth from the firm neighbours instead (replay, before the
restoration; [table](qf-hazefloor/tables/neighbours.txt)). Blocks where the default fails, mean E:

| Rectangle | Loose: blocks | Default, rule, floor | Gain kept | Worse than the default by 0.1: rule, floor |
| --- | --- | --- | --- | --- |
| Dark beetle | 777 | 0.849, 0.724, 0.602 | **197 %** | 182, 88 |
| Dragonfly, first | 363 | 0.719, 0.493, 0.482 | 105 % | 10, 9 |
| Dragonfly, second | 109 | 0.716, 0.419, 0.396 | 108 % | 2, 1 |
| Dragonfly, third | 63 | 0.747, 0.531, 0.499 | 115 % | 2, 2 |
| Green-gold scarab | 37 and 83 | 0.641, 0.465, 0.437 and 0.708, 0.530, 0.512 | 116, 110 % | 4, 2 and 0, 0 |
| Green scarab | 123 and 19 | 0.718, 0.555, 0.547 and 0.639, 0.424, 0.410 | 105, 106 % | 4, 5 and 0, 0 |
| First jewel beetle | 63 | 0.697, 0.486, 0.468 | 109 % | 1, 1 |

- On the dark beetle 326 of the 777 have their own reference over 6 planes from their neighbours' depth. The rule gains
  nothing there (0.888 to 0.870) and the floor gains 0.18.
- So the 64 and 87 % of claim 3 measure the reference's fault. The close-up's 44 % was not measured in this way: there is
  no dump of its planes.
- Over all textured blocks the green scarab keeps 97 and 98 % in this replay, with 28 blocks worse than the rule by 0.1.
  On the finished master it is 1 block.

## (c) CPU fold and device

**OWED.** The one CPU-fold render that was allowed did not run. It needs 45 GB of available memory to start, and the PC had
39 to 41 GB. The start line was not lowered.

- Chosen: `stack-1796854665711-8919`, 16 planes in three exposures of four shots (192 files). Device masters: with the
  floor `0ef9039692b45042`, with the plain rule `a646dbbf0a06de25`, program `6d66c6fb26d4eec8`. So the floor acts there:
  it changes 0.19 % of the green pixels by over 1 %.
- **What it would settle:** whether both folds give the same bytes on a stack with an exposure ladder. The author's one
  real comparison, the close-up, has one highlight group at every second plane and no ladder. If the CPU file is not
  `0ef9039692b45042`, one of the two folds is wrong on such stacks and the switch must not be used until it is mended.
- The author's two files of the close-up do have the same hash, `c963ef7d3eda3a80` (VERIFIED, hashed again).
- **The queue's rule needs one more line: a ticket that cannot start steps behind the next that can.** My waiting
  CPU ticket stood at the head of the queue for some 12 minutes with the lock free, and four tickets waited behind it.

## (d) Broken versions

Six, by [broken.py](qf-hazefloor/scripts/broken.py); [table](qf-hazefloor/tables/broken.txt). The intact code passes all.

| Version | Caught by |
| --- | --- |
| **1 device: the first frame's band gain for every frame** | **nothing** |
| 2 CPU: the first plane's light for every plane | the three device tests; not by `strehl-core` alone |
| 3 device: the noise of the next finer level | the three device tests |
| 4 CPU: the merge's band gain, not the frame's | all four |
| 5 CPU: no floor at the base | all four |
| **6 command line: the device is not tried on the rule before a render with the floor** | **nothing** (12 tests pass) |

- **Version 1 changes a real picture.** Built and run on the stack of (c): master `c70f4d396ba24a41` in place of
  `0ef9039692b45042`. 95 % of the green pixels differ, 28,350 by over 1 DN, the worst by 52 DN, and none of those by over
  10 %. With the plain rule the broken program gives the sound program's `a646dbbf0a06de25`, so the difference is the fault's.
  The author's equal files of the close-up show that the real code does not have this fault.
- The cause: every made stack gives all its frames the same band gains. The render measures them for each frame. This is
  older than the floor, but the floor is new code that reads that number.
- **The mending is one line** in `relative-evidence-fuzz.rs`: each frame's gains times 1 + 0.11 f
  ([gap.py](qf-hazefloor/scripts/gap.py), [table](qf-hazefloor/tables/gap.txt)). With it the sound code passes and version 1
  fails `the_rule_with_a_contrast_floor_is_bit_identical_on_many_made_stacks`. My second line, in the self-test, did
  nothing: it was in the plain fold's stacks. The rule's stacks there (`MADE`) need the same change. I have not tried it.
- Version 6 changes no picture on a sound device. It takes away the check that would find an unsound one. A test for it is
  owed before a default, not before the join.

The author's code: no lint falls on a line that the branch adds, and `cargo fmt` finds nothing in its new files. The older
files of these crates have both kinds of remark. I did not compare those with main's.

## (e) The number

**A fixed 4 and 8 % is defensible.** I had the dragonfly, the green scarab, the jewel beetle and the close-up rendered with 6
and 12 %, the four that the author had not tried ([number.py](qf-hazefloor/scripts/number.py)):

| Subject | Gain kept over failing blocks: 4/8, 6/12 | Worse than the default by 0.1: rule, 4/8, 6/12 | 6/12 against 4/8 by 0.1: worse, better |
| --- | --- | --- | --- |
| Dark beetle | 87, 87 % | 32, 33, 33 | 3, 0 |
| Butterfly | 101, 102 % | 11, 12, 12 | 1, 2 |
| Green-gold scarab | 99, 99 % | 9, 9, 10 | 4, 2 |
| Weevil | 98, 96 % | 1, 1, 1 | 0, 0 |
| Dragonfly | 102, 103 % | 80, 61, 52 | 4, 21 |
| Green scarab | 101, 101 % | 219, 222, 235 | 10, 1 |
| First jewel beetle | 93, 93 % | 3, 5, 8 | 3, 1 |
| Close-up | 71, 68 % | 31, 12, 16 | 24, 19 |

- Only the dragonfly gains by the higher number. The green scarab loses a little. The rest do not care.
- The jewel beetle's yellow patch does not change (74.4 DN with both; master's own green, 32 px).
- On the made strong glint 6 and 12 % is a little better than 4 and 8 % at texture of 1 to 4 %, and 1 and 2 % is as good as
  the plain rule ([table](qf-hazefloor/tables/faint-numbers.txt)). No number cures that case.
- **What a measured border would cost (ARGUED).** The fold sees planes one by one. A border from the subject's own
  contrast needs either a pass over all planes before the fold, so every file is read twice, or evidence kept in slots by
  contrast as well as by strength, so several times the rule's memory. A cheap way is a low-resolution contrast
  measured while the planes are aligned. It is not worth building: the best border moves from 0.09 to 0.24, but 4/8 and
  6/12 already give nearly the same pictures.

## (f) The eye

Exports at the owner's develop, default against floor, sides drawn by lot, my choice written down before the key was
opened ([judged.txt](qf-hazefloor/tables/judged.txt)). Per size: the 8 places of most difference and 8 more by lot. The web
size was made by scaling the full export to 2,546 px, not by the owner's Web preset.

| Subject, size | I chose the floor | I chose the default | Alike |
| --- | --- | --- | --- |
| Green-gold scarab, full | 10 | 0 | 6 |
| Green-gold scarab, web | 4 | 0 | 12 |
| Dark beetle, full | 2 | **4** | 10 |
| Dark beetle, web | 2 | 1 | 13 |

- **Scarab: better, and plainly so.** The grain of the green strips comes back beside the white rims. It is seen at
  2,546 px as well.
- **Dark beetle: hardly seen at web size, and at full size not clearly better.** I liked the default at 4092,1945,
  4888,4600, 4342,2240 and 3716,2414. There it has deeper shadows. Beside the captured plane those shadows are false: the
  default is 14 to 26 % too dark there by the median, the floor 3 to 9 %. The floor also has the lower error of
  detail at all four (0.21 to 0.18, 0.28 to 0.26, 0.42 to 0.26, 0.31 to 0.27). It is truer, with less punch.
  I made this comparison for all 8 places of most difference: at each the floor is nearer the raws in light and detail.

![where I liked the default](qf-hazefloor/crops/stworse.png)

Rows: default, rule, floor, captured plane.

- The owner may feel the same about the dark beetle. He should see it as a truer picture that may want a little more
  contrast in the develop, not as a sharper one.

## The author's claims

| Claim | Judgement |
| --- | --- |
| 1 unset is main, `relative` is candidate 25 | **VERIFIED** by hashing his masters: the close-up's unset file is main's known one; dragonfly unset and scarab `relative` equal an older lane's. The other stacks not checked |
| 2 CPU equals device | close-up: **VERIFIED** by hash. A second stack: **OWED** |
| 3 gain kept; 64 and 87 % over all blocks | firm: stands. All blocks: too low, see (b) |
| 4 false blocks 83 to 11 | not measured again; it agrees with my replay, and the patches I looked at are dimmer |
| 5 small real things stay | the 59 not measured again; 4 of 713,385 points halved by the floor alone |
| 6 no new light on black | read only |
| 7 a safe number, not the best | see (e) |
| 8 faint texture thinly tested; can be worse than the default | right, now shown on made stacks, only where the default has lost the texture already |

## Owed before it could be a default

Before the join: 1. The test line of (d). Before the switch is used by anyone: 2. The CPU-fold render of (c), in a quiet hour.

Before a default, beside the author's own list (timings, the three switches together, the owner's look):

3. **The rule together with `STREHL_HIGHLIGHT_VARIANCE=rank`** and the floor, on the green scarab first. Without it 1.3 % of that
   subject's textured blocks get worse than today, and the floor does not help.
4. A test for version 6.
5. A real smooth shell with texture of 1 to 4 % beside a strong glint. The close-up is the nearest thing so far.
6. The owner's choice on the dark beetle: truer shadows with less punch.

## Joining

- The floor's branch joins main without a conflict (tried with `git merge-tree`).
- **Sections 9 and 10 of this branch are ready to join.** The one conflict, `relative-evidence-fuzz.rs`, is line breaks
  only: keep the floor's version, or main's if this branch goes first.

## Not done

- No timings, no memory figures. No export through the owner's Web preset. No look at the dragonfly's, the green
  scarab's or the jewel beetle's finished exports. No render of rank with the floor. The dark beetle's pass B was not rendered.
- The CPU-fold render of (c).
