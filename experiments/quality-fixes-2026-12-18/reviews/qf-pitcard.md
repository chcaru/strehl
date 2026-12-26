# Review of qf-pitcard: the second read on the graphics card

Reviewed: `impl/qf-pitcard` at 7d682b68a ([its record](../qf-pitcard.md)), then its record at 6a832fca4
and bd3f96835, which change no engine code. Own build of 7d682b68a: sha256 baa43c2765c7... The scripts
are in [`qf-pitcard/`](qf-pitcard/). Labels as in AGENTS.md.

## Verdict

**The branch may merge, off by default. Card and processor agree wherever they were compared.**

- Card = processor, bit for bit: two real windows and fifteen made stacks the author did not use, both
  arms (section 1). The subnormal argument holds (2). Off is main's program, byte for byte (3).
- Blind, 72 fresh places, today's default against the card arm with the haze rule: better at 52, alike
  at 20, worse at none (7).
- Pictures: the dragonfly's and the beetle's cure stand as proposed. The scarab's stands only WITH the
  glint limit at 3, after one whole render counted the same way (10, 11). Done: it may go to the owner
  (13).
- The limit of 3 must not go to the dragonfly: at 2837,3011 it lets in a false bright wedge (11).

Conditions:

1. Both strict tests run once more on the merged tree: main has changed the same files since (9).
2. Before the form ships or reaches the desktop: the owner accepts the second reading of every shot by
   name, or the shots are kept (8). It is not a default by this review.
3. The beetle's arm "from 1" is timed on a quiet PC first (8). Its start line is 42 GB of room.

## 1. Card = processor

**It holds, on windows and stacks the author did not use.** Own build, both arms ("the form", "from 1").

MEASURED on two real windows of the green scarab that share no pixel with the author's three (182 planes
each, filled by main's program; `jobs.py same`, `strehl window --on both`):

| Window | Arm | Values of light compared | Apart: light / mask / notes |
| --- | --- | --- | --- |
| `ground` | the form | 22,358,400 | 0 / 0 / 0 |
| `ground` | from 1 | 22,358,400 | 0 / 0 / 0 |
| `faults-1` | the form | 22,387,200 | 0 / 0 / 0 |
| `faults-1` | from 1 | 22,387,200 | 0 / 0 / 0 |

The author's own windows, folded again with the final host code: beetle from 1, dragonfly and scarab
with the form, 0 / 0 / 0 each.

MEASURED on twelve made stacks of my own, the second read's sums bit for bit, then the light, the mask
and the notes (`pit-review.rs`). 0 apart in all 24 cases:

| Stack | Size | Planes | Numbers of the sums, an arm |
| --- | --- | --- | --- |
| Odd sizes | 331 x 809 | 13 | 5,877,688 |
| As small as the form allows, five sizes | 257 x 259 | 9 | 1,462,831 |
| One plane; two planes | 403 x 305 | 1; 2 | 2,699,635 each |
| The first plane is the sharp one; the last | 511 x 383 | 12 | 4,294,801 each |
| Planes of unequal exposure | 601 x 442 | 15 | 5,828,984 |
| A highlight group at every plane | 601 x 442 | 15 | 5,828,984 |
| No noise, exact zeros and constants | 511 x 513 | 11 | 5,753,391 |
| Wild numbers: 1.7 million, -900, 0 | 512 x 512 | 14 | 5,746,688 |
| Every plane twice | 377 x 540 | 16 | 4,467,645 |
| Eight sizes, a group at every plane | 1031 x 773 | 21 | 17,482,226 |

- Eleven of the twelve hold subnormal best factors, 37 to 364 places each. So the mend of the subnormal
  is tested here on other numbers than the author's.
- MEASURED on three whole made stacks through `strehl stack` (17 planes, the sharp one first, last or in
  the middle; another drift, scale and turn than the author's; `pits-review-whole.rs`): all five files
  of the card are the processor's in both arms. The form changes the light in each, so the test can see
  it.

**The control.** One bit (the eleventh) of one plane of the second read is changed, at three places in
each of the 24 cases, and given to the card and to the processor alike. At all 72 places both move by
exactly the same count of numbers, 0 to 993, and in every case at least one place is caught.

- My first form of this control failed and is told here: it planted at one place only and asked for a
  count over 0. In 14 of the 24 cases that place gave 0. The processor gives 0 there too: at that place
  the plane has no share in the sums. So the plant was blind, not the comparison.
- The author's own strict tests pass on my build as well (`pit-floors.rs`, whole file, exit 0).

**Not shown:** a whole real stack. The processor's fold of one does not fit in this PC's memory. The six
whole renders show that the card's two reads saw the same planes, not that the processor agrees.

## 2. The subnormal: the argument holds

VERIFIED by reading the code at 7d682b68a.

- The best factor decides in one place only: `made` calls `todays_share(best[j])`. The other uses are
  writers (`take`, the sums that come back from the card), a count of bytes, and `summed`, which only a
  test calls.
- `todays_share` returns exactly 1 at 1e-12 or less, and `made` then returns today's number as it is,
  before it looks at a sum. So 0 and any subnormal give the same bits.
- The mask, `from_today` and the clamp's notes are made from what `made` returns. None reads the factor
  itself.
- The factor that weighs takes another road: weight times share times factor in f64, on the card as on
  the processor. A subnormal f32 is an ordinary number in f64.
- `pit_exponent` multiplies a subnormal by 2^24 in f32. A card that flushed the operand of that product
  would get a wrong power of two. This card does not: the strict test has such factors and agrees.
  ARGUED: another maker's card may. The strict test must run on it before the form is offered there.

## 3. Off = main's program

VERIFIED by `git diff`: from the branch's base 6d9ba040a to 3b8b01912, the source of `strehl-main.exe`,
nothing changed in strehl-core, strehl-gpu, strehl-raw, strehl-plugin or the lock file. In strehl-cli
the develop command, its test and the recipe run changed, and one line of the switch list. So that
program is a fair main for a fold.

MEASURED, whole pictures: the three `unset` masters of the root's queue have the bytes of the masters of
candidate 27 (83008e04, 2880e8cc, 75458842). I hashed all six files myself. The dragonfly's runs with no
switch. **The beetle's and the scarab's run with the haze rule on**, the glint ring and the site hits
beside it: they are the chosen recipe, not today's default. A picture pair "unset / cure" of these two
shows the second read alone, and the author's figures over "today" do not belong under it.

MEASURED on the windows, card and processor, against main's program (`jobs.py same`): the same bytes.

| Window | Off | Haze rule | Haze rule from 1 |
| --- | --- | --- | --- |
| `ground` | same | same | same |
| `faults-1` | same | same | not asked |
| Beetle | same | same (the arms not refolded after the mend) | same |
| Dragonfly | same | not asked | not asked |
| Scarab, first window | same | not asked | not asked |

## 4. One set of numbers for the wing

The figures of the two records do not disagree. They answer different questions.

| | The lane's share | The lane's likeness | My "drawing kept" |
| --- | --- | --- | --- |
| Square at 2960,3570 | 32 px | 32 px | 40 px |
| Band | 1 to 4 px | 1 to 4 px | 0.8 to 2.5 px, finer |
| Against | plane 102 | plane 102 | what planes 102 and 103 share |
| Counts | all fine structure, grain and false drawing too | form, not strength | only the true drawing |
| Today, on the merge | 0.38 | 0.64 | 0.10 |
| The form, on the merge | 0.94 | 0.95 | 0.90 |
| Today, after the finish | 0.38 | 0.62 | 0.11 |
| The form, after the finish | 1.05 | 0.92 | 1.04 |

MEASURED by `reconcile.py`, which runs both measures on the same arrays. The lane's columns above are
the author's figures; mine for them are 0.35 / 0.64, 0.93 / 0.95, 0.37 / 0.64 and 1.03 / 0.95. The wing
has 35 cells whose drawing the near planes hold:

| | Keep 0.8 or more | Keep under half | The middle cell |
| --- | --- | --- | --- |
| Today, on the merge | 6 | 26 | 0.21 |
| The form, on the merge | 29 | 3 | 0.99 |
| Today, after the finish | 8 | 21 | 0.24 |
| The form, after the finish | 31 | 3 | 1.15 |

- The author's 1.05 is after the finish. The finish sharpens, so a share over 1 is not more drawing than
  the plane has.
- "68 % of the lost cells" is my own measure, run with my own script over the whole window.
- "29 of 35 cells" is the same measure round the wing alone.
- "29 / 6 / 1" is the blind look: better, alike, worse, at 36 places.

**For the owner, one line:** at the wing today's picture keeps a tenth of the fine drawing and the cure
nine tenths; over the dragonfly's whole window two thirds of the lost cells come back.

## 5. Whose lines 5 to 7 are

MEASURED with my own measures (`whose.py`) on the author's arrays; rules fixed before the run.

| | Today | Haze alone | The form | Haze from 1 | The form from 1 |
| --- | --- | --- | --- | --- | --- |
| 5, beetle's dark skin 5198,3032, green over today, DN | 0 | 5.51 | 5.52 | 5.68 | 5.69 |
| 5, dragonfly's dark place 3330,5000, the same | 0 | 3.65 | 3.64 | 4.48 | 4.47 |
| 5, scarab's ground 4798,5299, blue over today, DN | 0 | 0.25 | 0.25 | 0.25 | 0.25 |
| 6, beetle, spread in 31 flat dark cells over today's | 1 | 1.16 | 1.20 | 1.26 | 1.24 |
| 7, scarab, 60 glints, ring too bright / too dark, % | 11.0/11.9 | 11.9/4.8 | 6.6/2.5 | 6.5/5.3 | 4.7/3.1 |
| 7, dragonfly, 60 glints | 4.6/13.2 | 4.4/5.4 | 2.3/3.7 | 1.7/6.8 | 1.5/4.4 |
| 7, beetle, 60 glints | 0/21.9 | 0/5.5 | 0/1.4 | 0/3.7 | 0/1.8 |

- **Lines 5 and 7 are the haze rule's, as the author says.** On line 5 the second read adds 0.02 DN at
  most. On line 7 it makes the mean ring better than the haze rule alone on all three subjects.
- Line 6 is the haze rule's too, with 0.04 of the form's own on top.
- Single glints are still worse than today by 5 % of the ring or more with the form: 6 of 60 on the
  scarab, 4 of 60 on the dragonfly. Against the haze rule alone it is 2 and 1. The worst are the
  scarab's 4028,5466 (+13.5 against today) and the dragonfly's 2664,2727 (+15.2).

## 6. The three places that were not judged

MEASURED on the whole masters, which have no cut edge there (`places3.py`), against the sharp kept shot.
"Light" is the middle green of 40 px, in DN.

| Place | Strength, first / cure | Likeness | Light, first / cure | The shot's |
| --- | --- | --- | --- | --- |
| Scarab 3950,3940 | 0.99 / 0.99 | 1.00 / 1.00 | 121 / 126 | 139 |
| Scarab 3889,5698 | 0.96 / 0.96 | 0.99 / 0.99 | 612 / 466 | 384 |
| Dragonfly 1824,3471 | 1.19 / 1.09 | 0.81 / 0.98 | 446 / 200 | 158 |

- The scarab's two hold. At 3889,5698 the cure is nearer the shot's light as well.
- The dragonfly's is mended by eye too: the brown ball shrinks to a faint stain, and a stain stays.
- The author's strengths differ a little (1.17 / 1.24, 0.90 / 0.91): another cell and another shot. The
  verdicts are the same.

## 7. The blind look

24 fresh places a subject, by lot (`blind.py`): today's default against the card arm (dragonfly and
scarab the form, beetle from 1), finished and developed in the kept windows, native 90 px at 3x and in
two brightnesses, with the sharp single shot beside them. Which side is which was hidden. The answers
were written and hashed (9c8234ab...) before the key was opened.

| | Card better | Alike | Today better |
| --- | --- | --- | --- |
| Dragonfly | 17 | 7 | 0 |
| Beetle | 18 | 6 | 0 |
| Scarab | 17 | 7 | 0 |
| **All 72** | **52** | **20** | **0** |

| How the places were drawn | Card better | Alike |
| --- | --- | --- |
| Lost, fogged, differing or beside a glint: 57 | 50 | 7 |
| Not lost, or dark ground: 15 | 2 | 13 |

- Nine checks were hidden among them. Six places came twice with the sides swapped: the same answer all
  six times. Three showed one picture twice: "alike" all three times.
- **This is not a share of the picture.** Most places were drawn where a fault or a difference was
  known.
- The side was hidden, the kind of fault was not: I know what a lost cell looks like.
- "Better" is not "mended". 2809,2689 is still poor. At 2609,3089 and 2849,3449 a green stain comes with
  the wing's detail. The beetle's fog at 3785,3153 is thinner and stays. 4617,5269 on the scarab stays
  lost.
- It judges the whole step from today, the haze rule included, and not the second read alone.
- Of my 23 weakened glints of the scarab (section 10) its window here holds 4273,5310, and no place
  drawn fell on it. So the glints are not judged by this look.

## 8. What the second read costs

VERIFIED by reading, against rule 51's list:

| Rule 51 asks | What the code does |
| --- | --- |
| Nothing per site listed, sorted or uploaded for a frame | Holds. One dispatch more a plane, for its number |
| No serial processor stage for a frame on the feeding thread | Holds. The second read runs the first read's pass, with the decoders ahead |
| A pure result computed once a run | **Not met.** Every shot is decoded, lifted and placed twice |
| Off costs nothing | Off builds nine kernels more at the start and runs none of them |

- Once a render, not once a plane: the first read's sums are read back, today's green picture is made on
  the processor and sent up, and the last step (`PitRead::finish`) runs on the processor.
- The form also turns off the finish on the card.
- DERIVED before any whole render was read: the main fold of a four-shot stack was MEASURED at 0.20 s a
  plane by another lane (`qf-hazerule/design-note.md`) and is bound by reading and decoding, so the
  second read needs at least that again: 26 s for the beetle's 131 planes, 30 s for the dragonfly's 151,
  36 s for the scarab's 182.
- MEASURED since, from the logs of the root's six whole renders. One run each on a loaded PC: these are
  no timings, only a check of the size.

| | Beetle, from 1 | Dragonfly, the form | Scarab, the form |
| --- | --- | --- | --- |
| The second read by its own log line, s | 32.4 | 42.4 | 37.7 |
| The same, a plane | 0.25 | 0.28 | 0.21 |
| The final pass, unset to cure, s | 73.5 to 188.4 | 86.5 to 128.8 | 81.2 to 117.4 |
| The whole program, unset to cure, s | 91.4 to 206.4 | 120.6 to 208.4 | 103.8 to 138.4 |
| Host load, unset / cure, % | 64 / 84 | 75 / 83 | 54 / 64 |

- On the dragonfly and the scarab the final pass grew by the second read and nothing else. The rest of
  the dragonfly's 88 s lies in the preview pass (24 to 77 s), which runs no code of this lane: the PC's
  load.
- The beetle is different. Its FIRST read took 138 s against 55 s, before the second had begun. That may
  be the load, or the haze rule from size 1, which needs 2.7 GB more on the card. One run cannot say
  which. It has to be timed on a quiet PC before that arm is offered.

**Memory.** "No new card memory" is true of the second read and not of the beetle's arm (render logs):

| | Beetle | Dragonfly | Scarab |
| --- | --- | --- | --- |
| Accumulators on the card, unset / cure, MB | 9,624 / 12,294 | 8,734 / 9,624 | 9,624 / 9,624 |
| Peak private memory, unset / cure, GB | 31.2 / 39.8 | 30.1 / 35.2 | 31.2 / 34.8 |

- The card's rise is the haze rule's: 441 MB an accumulator from size 2, 1,762 MB from size 1.
- The scarab shows the second read alone: 3.6 GB more, all on the processor's side. The log says that
  5.11 GB are held there between the reads.
- The beetle's 8.6 GB more: 3.6 as on the scarab, 2.7 of card memory (VERIFIED in the logs), and 2.3 on
  the host. The author ARGUES two short exposures decoded ahead. That fits the working set, which lies
  2.2 to 2.4 GB over the scarab's in both arms; it is not shown. Its start line of 42 GB leaves 2 GB
  over the one run there is.

- Before it ships, the owner has to accept the second reading by name (rule 51), or the decoded shots
  have to be kept.

## 9. Merging

VERIFIED (`git merge-tree`): the branch goes onto main of this morning without a conflict in the text.
Main has changed `merge_cmd.rs` and `strehl-gpu/src/lib.rs` since (the memory cuts), so both strict
tests have to run once more on the merged tree. No result here is of the merged tree.

## 10. The counts on the whole pictures, and the glints

**The way of counting is sound; not every count carries weight.** The author runs my own scripts
unchanged, on the finished light in the camera's colours. The question was whether a kept window can
judge a whole picture whose map differs a little. MEASURED (`shift.py`), whole master against finished
window:

| | Middle shift, px | 95 % are under, px | Likeness |
| --- | --- | --- | --- |
| Dragonfly | 0.000 | 0.000 | 1.0000 |
| Beetle | 0.000 | 0.038 | 0.9999 |
| Scarab | 0.000 | 0.044 | 0.9998 |
| Must fail, moved by 0.5 px | 0.34 to 0.53 | | 0.91 to 0.92 |

So it can. What the counts allow:

- Dragonfly: 139 of 177 lost cells back and 152 dark places gone are firm. **Its false light, 40 gone
  against 34 new, is no gain worth the name.**
- Beetle, 15 of 19, and scarab, 4 of 8 with 2 newly lost: a direction, too few for a percentage.
- They cover the window, not the picture. The table without the shots shows change, not gain.
- The finish sharpens, so these "lost" cells are not those of the 68 % on the merge. Do not put the two
  in one sentence.

**The scarab's glints: the price is real.** MEASURED on the whole masters with another rule than the
author's (`glints.py`, the light of the glint's own patch and not of a box of 15 px):

| | Glints in the first picture | Under half in the cure | Glints in the cure | Under half in the first |
| --- | --- | --- | --- | --- |
| Dragonfly | 1,783 | 3 | 1,784 | 79 |
| Beetle | 3,294 | 0 | 3,357 | 6 |
| Scarab | 7,699 | 23 | 8,155 | 76 |

- The author's four named groups are among my 23: 3169,1982 keeps 18 %, 2752,1851 23 %, 3510,2249 32 %,
  3744,2194 35 %. My rule is narrower than the box and so finds more.
- The last column is change. I did not check those glints against the shots, so it does not pay for the
  23. With a tenth of the glints halved on purpose the count finds them; my rule for "torn" found none
  of its own plants and is not used.
- **My view: as it stands the scarab's cure should not go to the owner as the better picture.** The eye
  goes to a broken glint before it finds four cells of drawing.

**The two new windows of the scarab** (author's section 10) I folded for section 1 only. By the author's
figures lines 6 and 7 pass. Line 5 passes on the bare ground; the darkest flat light in `ground` misses
0.1 DN by the haze rule alone (+0.196), and the second read adds 0.047. That agrees with section 5.

## 11. The glint layer's limit

**The cause is right by the code** (`merge_cmd/glint-layer.rs`). VERIFIED. For each core sample the
layer's mean green round the sample is divided by the merge's. Up to twice the sample is kept, from
there to 2.5 times it fades to nothing. The second read makes the merge's glint 7 to 26 % weaker, so the
same layer comes out that much higher against it. And the test is asked of each sample, not of the
glint: one part stays and one goes. That is the tear.

**What the limit is there for.** Its record (`software-round-2026-12-07/gs3b.md`) names light that the
merge does not hold: a green ghost of the leg on the scarab's black ground, a blob at the outline, cyan
bands on the dragonfly's dark wing. Two other guards came with it, the weight by noise and the core's
own test, and both stay at a limit of 3.

So I asked just there, with each subject's cure at 2 and at 3 (`limit.py`), where the author had not:

| | Samples refused, 2 / 3 | Places that change | Nearer / even / farther from the sharp shot |
| --- | --- | --- | --- |
| Scarab, `ground` | 95 / 0 | 13 | 8 / 5 / 0 |
| Dragonfly | 163 / 1 | 2 | 0 / 1 / **1** |
| Beetle | 61 / 59 | 1 | 0 / 0 / 1, of 1 DN |

![Scarab: shot, limit 2, limit 3](qf-pitcard/limit-2.png)

- **Scarab: 3 is right.** 2153,3779 is a torn frame at 2 and the shot's own glint at 3. On 2.4 million
  px of its dark ground no px gains over 2 DN. The ghost of the leg does not come back there.
- **Dragonfly: 3 is wrong at 2837,3011.** A bright cyan wedge fills the corner of the veins, and neither
  judging shot has it so: the light goes from 3,788 to 5,235 DN, against 4,992 in the shot sharp at the
  place and 3,644 in the one sharp round it; the distance from the shot grows 1.7 times. This is what 2
  rightly refuses.
- Beetle: 3 changes nothing that can be seen. Leave it.

![Dragonfly: shot, limit 2, limit 3](qf-pitcard/limit-1.png)

**Is a shot chosen by fine detail a fair judge?** It leans to the layer, which weighs by detail too. So
I chose the shot a second time by the ring 24 to 38 px off, without the glint. The verdict is the same
at every place in all three windows. The lean is there and decides nothing here.

- My count of ghosts, light over every shot, found none, but it also found none when the light was
  doubled. It proves nothing. The count on the dark ground is the one to lean on.

**The proposal is right for the scarab, for one render of that photograph.** In that render look at
2991,3499, 2181,3221, 2756,1855 and 4275,5312, and round the legs on the black ground outside both
windows. A better remedy later, ARGUED: ask the limit of the first read's merge, or once for a whole
glint, so that a glint stays or goes whole.

## 12. What went wrong on my side

- The first control was blind at 14 of 24 places (section 1).
- The count of ghosts and the rule for torn glints fail their own must-fail, and are not used.
- The first glint count took the box's edge light off and called 44 glints half lost in crowded places.
  It is replaced; the numbers above are of the second form.
- No timing was made. The seconds in section 8 are read from the logs of loaded runs.

## 13. The scarab at limit 3, whole

**Yes: the scarab's cure with the limit at 3 may go to the owner as the better picture than his chosen
one, at full size with his Develop settings. At his Web size the gain is slight, and nothing false is
seen there.**

C is the chosen recipe, K2 the cure, K3 the cure with `STREHL_GLINT_LAYER_CONSERVE=3`. All three masters
are the author's whole renders. The counts, the draws, the finishing and the blind look are mine
([`scarab3/`](qf-pitcard/scarab3/)). The rules were fixed and hashed before a picture was opened. One
rule changed after its first run and before any picture: no px of this ground is under 2 DN, so "ground"
is under 10 DN ([rules](qf-pitcard/scarab3/rules.md)). The shots come from three kept windows of 182
shots each.

### Counts, whole picture (MEASURED)

| | C | K2 | K3 |
| --- | --- | --- | --- |
| Glints of C under half their light, of 7,699 | - | 23 | **5** |
| Torn glints: 3 holes or more | 85 of 7,699 | 53 of 8,155 | **42** of 8,154 |
| Torn here and not in C | - | 9 | 3 |
| Lost cells, three windows, 2,451 real cells | 73 | 12 back, 13 new | **29 back, 0 new** |
| Too dark cells against C | - | 25 gone, 6 new | **35 gone, 0 new** |
| Too light cells against C | - | 2 gone, 1 new | 2 gone, 1 new |

- The author's 23 and 5 are confirmed. His cells were of the first window only; the other two agree with
  him.
- The old rule for torn glints failed its must-fail in section 12. The new one passes it: with 3 px
  taken out of every tenth glint it calls 837 torn against 85.
- The 3 newly torn, 5864,4134, 2254,4274 and 1913,7940, are single dark px in the grain of a leg or a
  glint. K2 has them too. They are not seen as a tear at 3x.
- The new "too light" cell, 1969,3017, is faint red skin, the same in K2. Nothing is wrong there by eye.
- Two of the windows share a strip, about a tenth of each, so a few cells count twice.

### The five

![The five: shot, C, K2, K3](qf-pitcard/scarab3/five.png)

**Three are false edge pieces, shown by the shots. Two look the same, but no shot is kept there.**

| Place | Light of the lost px, C / K3 / sharp shot, DN | What it is |
| --- | --- | --- |
| 3786,2437 | 5,889 / 1,872 / 1,806 | A false bar beside the glint. The glint itself is whole only in K3 |
| 2658,3344 | 4,861 / 1,466 / 1,213 | False bars in a green glint |
| 3512,3254 | 4,299 / 1,928 / 692 | A frayed edge. Some of it is left in K3 |
| 3162,3633 | 3,892 / 950 / no shot | ARGUED: a comb at a ridge's edge |
| 3560,5666 | 3,939 / 1,137 / no shot | ARGUED: the torn end of a green glint |

My rule asked for a peak in any shot within 12 of the sharp one. That does not decide it: the glint
beside, out of focus, spreads over the same px in those shots and is brighter than C. The sharp shot
decides.

The one glint of K2 that K3 loses, 3741,2198, is also a false half: the sharp shot has 131 DN there, K2
3,388 and K3 164.

### What limit 3 adds

**No like of the dragonfly's cyan wedge was found.** The limit changes 42,203 px in 94 places of 8 px or
more. 82 of them have shots.

| 82 places, K3 against K2 | Nearer | Even | Farther |
| --- | --- | --- | --- |
| By the shot sharpest at the place | 61 | 17 | 4 |
| By the shot chosen from the ring round it | 57 | 16 | 9 |
| Must fail, by the sharpest shot: the change doubled | 21 | 9 | 52 |

- Farther by both: 2818,1820 (147 to 169 DN, the shot 108) and 3749,2007 (by 1 DN). By eye neither shows
  a false light.
- Over 1.5 times both shots: none. That count can hardly fail, so it is weak evidence.
- Looked at: 38 places inside the windows (2 suspects, the 12 largest gains, 6 over their shot, 18 by
  lot) and 11 outside, by eye alone. No false light and no new tear at any. At 3912,2218 the shot was
  out of focus and judges nothing.
- K3 against C, 22 places more, the largest gains over the shot among them: no false light.

![Shot, C, K2, K3 at three places](qf-pitcard/scarab3/limit-3-gains.png)

### Ground and legs

- Limit 3 against 2: no px moves by over 1 DN where the blurred green is under 16 DN (39.3 million px),
  and no changed place lies on the legs. The ghost of the leg does not come back.
- K3 against C on the ground: the mean moves by 0.001 DN. At the owner's exposure no px moves by over 2
  of 255; at two stops more, 223 of 20.2 million do.
- In the dark px K3 is over C by 10 DN or more at 12 places, 112 px, on or beside the legs. The largest,
  128 DN, is at 1853,7988. By eye the ones looked at are faint points that C holds weaker. K2 has the
  same, so the limit is not the cause. UNVERIFIED: no shot is kept there. They are hardly seen at his
  exposure.

![Legs: C, K2, K3 at his exposure, then two stops up](qf-pitcard/scarab3/legs.png)

### Blind

His own settings, 90 px at 3x, the sharpest shot beside, sides by lot, both sets mixed. The answers were
hashed before the key was opened (c428d5a9381d...).

| | K3 nearer to the shot | Alike | Farther |
| --- | --- | --- | --- |
| K2 against K3, 28 places: 8 largest, 20 by lot | 16 | 12 | **0** |
| C against K3, 28 places: 8 largest, 20 by lot | 24 | 4 | **0** |

All six checks came out right: four pairs repeated with sides swapped, two of one picture twice. At one
place marked alike, 4325,4227, the shot was out of focus and could not judge.

### At his Web size

At 2,546 px, K3 differs from C by over 20 of 255 at 21,427 of 4.3 million px, half a percent. K3 differs
from K2 at 423. Ten places were looked at 4x: torn points are a little brighter and cleaner, no more.
The case for the limit is the full-size picture.

### What stays, and the limits of this part

- Not cured: 42 torn glints, among them 2971,3034; small glints at 3337,4389; a yellow stain at
  2387,4061, less than before; fine combs of lines beside some glints, as at 2204,3407.
- Outside the windows there is no shot. Eleven changed places there, two of the five and the points on
  the legs are judged by form alone.
- The blind look was made by one reader who knows the kinds of fault.
- His settings are his Develop recipe, without later hand work. The Web copy was made as a TIFF without
  HDR; his real export is an HDR AVIF. UNVERIFIED there.
- The limit stays for this one photograph. The dragonfly keeps 2 (section 11).
