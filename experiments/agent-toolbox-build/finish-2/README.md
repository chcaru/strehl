# The second finish kept as rows: the black jewel beetle, B-deep

> **Status: built on `impl/tb-finish2`. An independent reader read it at 15f5a460b: the code may merge,
> with two sentences to mend, and the picture may be shown to the owner as a candidate.** The round
> after that reading (its own section below) is author-run: two rows, a word on a row, a test and the
> two sentences. Python only: no file under `crates` or `third-party`, no render, no graphics card.
> Labels: MEASURED (by the runs of this lane), VERIFIED (read in the code), DERIVED, ARGUED, UNVERIFIED.
> The first finish is in [cut.md](../finish/cut.md); how to use one is in
> [finishes/README.md](../../../finishes/README.md).

```python
from bench import *
S = stack('PATH OF THE MERGE, master.tiff')
remake('black-jewel-beetle-b-deep', on=S, out='again.tif')      # 0 px differ, TIFF and JPG
```

## In short

- **It is a recipe and not a picture.** No light of the chosen picture is laid into a new one. The
  forty or so hand-made things went in as places with a rule for each, not as pixels.
- On its own merge: **0 px differ**, TIFF and JPG (MEASURED).
- On the newest whole merge `remake` asked **11 places** by itself. Three of them are the three things
  that the first hand-made finish of that merge had needed a reader to find.
- The re-made picture differs from that hand-made one in 25,077 px of 60 million, so nearly all of its
  40.4 million px of difference from the chosen picture is the newer merge's.
- Better: foreign green and red patches in the pits are gone, and a dark patch on a joint of a feeler.
  Worse, before the second round: a pink blot in one pit, and one ragged green patch of 16 px. Both are
  mended now by a row each.
- Against the single shots, by the reader: 502 cells nearer and 32 farther, on about 16 % of the animal.

## What the rows had to gain

The scarab's rows could not hold this animal. What was added, each as the least that does it:

| This animal has | The scarab had | What was added |
| --- | --- | --- |
| two rows of fills, one before and one after another row | one | `[[fills]]`, as many as wanted. Each reads what the one before left |
| fills whose places a hand typed | fills that a finder found | the list of a row of fills may give each its name, source and box |
| covers and tones by a rule, over 0.7 % and 4.6 % of the animal | none | `then = "covers"`: the row may change light only where its own mask says so |
| 8 cuts by hand at the outline | one stain | `then = "cuts"`: on another merge the same thing must lie under each cut: `cut x,y` |
| maps that a rule guesses, and that can flip on another merge | the outline | `[[map]]`: the chosen picture's map lies beside the row on another merge. With a `kind` its pieces are asked about: `leg x,y` |
| a map from a run that is not among the rows | none | a row may read `<file> of the finish` |
| a frame that is the whole picture | a crop with a margin | a card without `margin` |

The scarab's card is unchanged and reads as before. Its kept light was written anew, for what a fill
copies is now kept with 8 px round it. It still comes out with 0 px of difference (MEASURED).

## How much is rows, and how much is frozen

Frozen pixels: **none**. Of the animal on its own merge (MEASURED; the shares overlap a little):

| Row | Its places come from | px | share |
| --- | --- | --- | --- |
| fills, 29 | a hand; each copies from beside it | 138,600 | 0.34 % |
| covers, 743 | a rule, inside 4 fields that a hand drew | 301,949 | 0.74 % |
| fills again, 2 | a hand | 6,564 | 0.02 % |
| patches | a rule, on the shield | 1,882,466 changed, 642,746 in full | 4.58 % |
| look | the picture's own tone and colour | all | |

One thing stands in between. `unlike.png` says which covers of a first run did not look like the skin
round them. That run was made with older programs and is not among the rows. It is a map of where, and
not light, but it is of the chosen merge. On the newer merge the hand's own map has 20,476 px, the kept
one 20,629, and 18,639 are common. That is where most of the 25,077 px below come from (DERIVED from
the places).

## The newest merge

It is the whole merge with the pit cure in two reads, the newest one of this stack on the disk. It was
found through the kept records, and `stack` opened it. The bench's `renders` gave nothing here: it wants
an engine for its pictures, and this lane starts none.

What was asked, and the answers. Each was looked at on the two sheets that the call gives.

| Place | What | Answer | Why |
| --- | --- | --- | --- |
| `leg 4181,1337` | 4,864 px, up to 75 of 255 | `let` | this merge guesses the whole joint as leg, and it is one; the chosen map lays a dark patch on it |
| `leg 5940,6444` | 4,016 px, up to 98 | `take` | the merge's own guess drops a piece of the red edge, and it goes dark |
| `leg 6088,5547` | 192 px, up to 40 | `take` | hardly differs |
| `outline 2975,1466` and `3040,1473` | 2,369 and 214 px, up to 44 | `take` | a soft lobe over the head, far out of focus |
| `outline 1348,3118` and `1404,3033` | 182 and 83 px, up to 39 | `take` | loose specks outside the rim |
| `source 2575,4050`, `2620,4072`, `1205,4190`, `2720,4842` | likeness .946, .831, .962, .955 | `take` | the fill's own search finds the same place, and the file does not differ by one px |

`take` for a source is new. Before, the only words were to let the fill look elsewhere or to leave the
crumb in, and none said "I looked, and the chosen place is good".

## The re-made picture against the chosen one

Before the two mends of the second round. MEASURED over all 60,217,344 px; "over 1 %" is a difference of
more than 655 of 65,535 in one colour.

| Pair | px that differ | over 1 % | over 8 of 255 |
| --- | --- | --- | --- |
| re-made and chosen | 40,408,451 | 5,761,022 | 1,198,686 |
| the hand-made finish of the same merge and chosen | 40,408,451 | 5,764,572 | 1,200,746 |
| re-made and that hand-made finish | 25,077 | 6,728 | 3,572 |

So the difference from the chosen picture is the merge's, and the rows' part is under one tenth of one
percent. Where the rows differ from the hand:

- round 5490,5130, 5796,5728, 4499,8226 and 888,5043: covers, by the kept `unlike` map. Neither is
  plainly better at 2:1.
- 2592,4091: the ragged green patch. The hand filled it. A row fills it now.
- 4229,1277: a small piece of the joint.

**Better, by eye:** 4934,3574, where flat green and red patches lay over a grain; 2875,3750 and
4187,1337. **The same:** 1725,4650, the block with the middle difference of 560 on the animal.
**Worse:** 5272,3960, a pink blot in a pit, where the chosen picture has a dull green patch; and
2592,4091. The blot is the merge's: the hand-made finish has it too. No measure here says that the newer
picture is better.

**One remark on asking.** The pink blot and the green patch lie inside the animal, and nobody was asked
about either. See the next section.

## What the reader measured

All figures of this section are the reader's own, on its own run of `remake` at 15f5a460b, before the
two mends.

**Truer, on the one window of shots that is kept of this animal.** It is about 16 % of the animal, on
the shield. Nowhere else can a shot judge.

| In that window | nearer the shots | farther | alike |
| --- | --- | --- | --- |
| finished pictures, form of the fine drawing, 3,741 cells of 40 px | 502 | 32 | 3,207 |
| the same, by a large step | 120 | 3 | |
| the two merges, colour of smooth light | 871 | 12 | 2,858 |

The bench's `drawing` finds 24 cells that lost their drawing in the older merge and 2 in the newer.
**The measure of form is blind to softness:** the picture blurred by 0.7 px reads nearer at 61 cells and
farther at 34.

**By eye, at 3:1, and not blind:** the reader knew which side was which. Of the ten places that changed
most, 9 are better and 1 is worse, the pink blot. Of ten places by lot, 1 is better and 9 are the same.

**The ground:** 10,109 px are newly lit and 9,460 went dark. In all 40,447,715 were lit in the chosen
picture and 40,448,364 are now.

**The open item.** A fault inside the animal is almost always unasked. The questions look at 2.0 % of
the beetle and at 1.1 % of the scarab. Of 3,641 pieces inside the beetle that differ by more than 8 of
255, 3,564 lie where no question looks. Most of them are cures, so asking about each would be no help.
The reader's short way on: name the largest dozen, and ask for nothing. It is not built.

Not cured, in both pictures: a magenta blot in the pit at 2808,3672 and a red one at 3048,3096. Both are
smaller in the newer one.

## The round after the reading

**Two untrue sentences.** The page of `remake` and `finishes/README.md` said that nothing is filled that
the chosen picture had not filled. A crumb that is found here is filled when `take` names it. Both say
so now.

**Later rows run again for the sheets.** A test has dirt in what a crumb is filled from, and looks at
the last row's picture three rows later. With the running again taken out of a copy it fails: 149 where
less than 80 is wanted. No other test saw that.

**A row for another merge alone.** `only = "another merge"` on a row: on the chosen merge it is left
out, the light goes past it as it is, and its line in the record says so. With that taken out of a copy
its test fails. The beetle has two such rows, and each first looks whether its fault is there:

| Row | Place | What it does | What is there now |
| --- | --- | --- | --- |
| fill of a newer merge | 2590,4091 | the hand's own crumb, filled with a copy from +187,-266, which is 325 px away | plain dark skin; the ragged edge is gone. It is made up, and no shot is kept there to judge it |
| pink of a newer merge | 5272,3960 | gives the pink grains the smooth colour of the pale grains beside them; light and fine detail stay | dull olive grains, still greener than the shots, with the drawing that the newer merge has |

On the newest merge the same 11 places were asked, with the same numbers, and got the same answers. The
picture differs from the one before the two rows in 3,121 px, 710 of them by over 1 %. All the pieces
lie at the two places (MEASURED). Against the chosen picture 40,408,451 px differ, 5,761,031 by over 1
%; the px that are lit are the same as before the mends, 40,448,364. By eye at 3:1 the pink and the
patch are gone. The shots at 5272,3960 are greyer than the mended grains. The pit of the chosen merge
has no such pink, and the row's own look finds none there; but it is left out on it all the same.

The first form of the pink row took too little: a pink rim was left. The bounds of what counts as pink
were widened once, by eye, on this one place. So they fit this place and prove nothing about another.

## The programs behind the two merges

As the merges' own records name them. The hash is the first twelve characters of the program's sha256.

| Merge | Version line | Hash | A file with those bytes |
| --- | --- | --- | --- |
| the chosen one, as first made | `strehl 0.1.0-alpha.6 (d496e64911e1)` | `be80bd6730c1` | kept, in two places |
| the chosen one, made again with equal bytes | `strehl 0.1.0-alpha.6 (17516c6b44fa-dirty)` | `3b821beb8b27` | none found |
| the newest one | `strehl 0.1.0-alpha.6 (17516c6b44fa-dirty)` | `3b821beb8b27` | none found |

**What follows from it.** The newest merge was made by a program built from source that was not
committed, and no file of that program is left. The merge file itself is intact: `master.tiff` in
`qf-pitcard/whole/beetle-cure` of the work drive, 722,614,981 bytes, sha256
`ddae31f69ef85a835dced70ce4853cc25d37434484497263a25efc778fc2c7fe` (MEASURED). So the finish repeats
exactly from that file. That a kept program makes the same merge from the shots is likely and unproven.
One whole render by a kept program settles it.

"Dirty" means that it was built with changes that were not committed. So the commit alone does not name
the source of the newest merge's program, and `qf-scarabglints.md` had already found that file gone.

## The reader's second look

At 127dc849c the reader found that the code may merge, after mends of words that are made here, and that
the picture may be placed beside the chosen one, not in its stead. Its figures for the smooth colour at
5272,3960, before the look, where 1 is grey:

| | red | green | blue |
| --- | --- | --- | --- |
| the three sharpest shots | .94 to .97 | 1.02 to 1.07 | 1.00 to 1.01 |
| the newest merge, before the mend | 1.13 | .86 | 1.02 |
| after the mend | .96 | 1.18 | .87 |
| the chosen merge | .96 | 1.14 | .90 |

So the mended grains are as green as the chosen picture's patch there. The reader's better way is to
type the shot's own three numbers as the colour. That is not built. Nor does the record of a picture say
from where a new fill was copied.

The call needs 17 GB free for this animal and 10 for the scarab: what the card asks for, and 4 that stay
free. The pages had older figures. A test now holds the three pages to the cards; `test-bench-remake.py`
has 40 tests with it. After these words the finish was kept anew: 0 px on its own merge, TIFF and JPG,
and 0 px between the newest merge's picture before and after (MEASURED).

Where the mended picture is worst, by eye among the thirty largest differences: the magenta blot at
2808,3672. A third one of its kind, not named before, is at 3244,2883. All three are smaller than in the
chosen picture.

## The open things of the first review

| Open before | Now |
| --- | --- |
| six checks without tests | **closed**: a test each, and each fails when its check is taken out of a copy (MEASURED) |
| a bar 3 px outside a kept source patch passes | **closed**: what is kept has 8 px round it, and only the px that the fill reads are compared. A test has the bar |
| a program that misreports its source | **closed for up to 6 px**: see below |
| a fault inside the animal stays unasked | **open.** Now the legs and the cuts are compared inside too. The rest is not: 5.8 million px differ by over 1 % on this merge, and nothing here tells a fault from a cure |

**The program that lies.** After each row of fills the fine drawing that was laid is held against that
of the place it names, and of every place up to 6 px beside it. The likeliest must be the named one,
within 1 px, or nothing is made. MEASURED: all 41 real fills of both animals have their peak at 0,0,
with a likeness of .38 to .99. The beetle's program, made to copy from 3 px beside and to write down the
chosen place, was refused at its first fill: .10 at the place it named, .47 at +3,+0 from there. The
first form of this check looked at the px round a fill too, and refused an honest program in the tests;
now it reads the px of the fill alone. A program that copies from more than 6 px away has no peak at the
named place. That does not always refuse it: the best of 169 ways is then a matter of chance, and 9 of
them pass, so one fill that lies passes about once in 19 (DERIVED, by the reader).

Still open besides: the finish trusts its own folder; a new grain on another merge is not named; a
patch that a rule tones anew is counted and not asked about (373 pieces here); 0 px hangs on the
versions of the libraries.

## The controls

| Control | What came out |
| --- | --- |
| the chosen merge through `remake` | nothing asked, 0 px differ, TIFF and JPG |
| the scarab on its own merge, after its light was kept anew | nothing asked, 0 px differ |
| the scarab on its newer merge | 31 places, as many as the first cut: one crumb and 30 pieces of the outline. The 8 px round each source add no false question |
| after the two rows: the chosen merge, kept anew and made again | nothing asked, both rows left out, 0 px differ, TIFF and JPG |
| after the two rows: the scarab on its own merge | nothing asked, 0 px differ, TIFF and JPG |
| after the two rows: the newest merge made twice, before and after the finish was kept anew | 0 px between the two |
| the look of each new row at its place on the chosen merge, where the fault is not | neither finds one: 0 px pink, and green 26 in the patch against 34 round it; on the newest merge 283 px, and 53 against 36 |
| the row of the covers without a px in its mask | refused by name, until the mask was right |

## What had to be written by hand, for no call did it

Of the bench this lane used five calls: `remake` 17 times on whole merges, `sheet` three times, `look`
once, and `stack` and `field` for these. The rest was 88 lines in my scratch, none kept in the toolbox:

| Lines | What for | The gap |
| --- | --- | --- |
| 15 + 7 | how two finished files of one size differ: px, largest pieces, the block with the middle difference | `look(beside=)` names twelve places of the most, but no middle one, and wants a photograph |
| 6 | crops of three finished files side by side, without words | `look` or `sheet` would do it; this was quicker, and it should not have been |
| 16 + 7 | how the maps of two runs differ | none expected: a question of this lane |
| 7 | `remake` with its words in a file | the words are long: a file of words would be a small gain |
| 7 | which renders a folder has, without pictures of them | `renders` refuses without an engine, though its list needs none |
| 9 + 6 | the three sheets for the phone, and their lower part cut off | `sheet` writes "as Strehl develops it" over files that Strehl did not develop, and lists all that a merge owes: 8 lines that nobody reads on a phone |
| 5 + 3 | a look at two merges; the preview | none |

The finish itself has 620 lines in 14 programs. 478 are the old ones unchanged and 142 are new or were
changed to split them; the card has 190 more. The second round added 33 lines to the programs and 40 to
the card, 22 to the bench and 35 to its tests. The bench gained 353 lines and lost 118, and its tests
gained 256.

In the second round: six runs of `remake` with `stack`, and 45 lines by hand: 14 to try the pink row on
a crop of both merges without a whole run, 14 to read the light at the two places, 12 for sheets of
three panels, 5 to compare two finished files. **The gap that cost most:** a row of a finish cannot be
tried on one place. Each look at a change is a whole run.

## For the owner

Two sheets of three panels at 3:1 show the two mended places: chosen, before, after. The re-made picture
lies beside them as a full TIFF and JPG, with a page of twelve lines.

Three sheets of two panels at 3:1 and the whole picture, 1,400 px wide, are in the scratch of the lane.
They were not sent. The three places were picked so: the first by eye among the thirty largest
differences, the second by the rule of the middle block, the third by eye.

## The suites

After the second round: `test-bench-remake.py` 39 tests, all pass; there were 27 before this finish. The
others: env 18, help 64 (62 skipped), shelf 66, studies 55 (1), bench 27, guards 64, m1 43 (21), p1 69
(35), gaps 75, compose 67 (3), finish 14 (2), lost 19, measure 27, replay 18 (all), rule 9 (all), whole
56, judge 61 (2), arms 78 (1), history 64 (26), history-file 8 (1). In brackets what was skipped: it
wants an engine, and this lane starts none. The three `--check` are sound, the first screen has 45
lines, and this branch changes nothing under `crates` or `third-party`.

- One test of `whole`, `one_that_asks_too_much_keeps_none_of_its_kind_back`, failed once in the first
  round and passed in the second. The reader found the fault: it is of the test, and not of this lane.
- The two history sets ran with a program that another lane had built, so they say little of this
  branch.
- `help` and `shelf` failed at first, for this lane's own words: the sentence of `remake` was too long,
  and the index of the shelf had not been written anew. Both were mended and run again.
