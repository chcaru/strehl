# The outline, the crumbs and the cover

Lane 5 of the toolbox's plan of record. Three calls of the bench that a finished picture needs:
`outline` (the animal with its legs, feelers and hairs, no place typed), `crumbs` (what lies on the
ground and is not the animal) and `cover` (a named fault is covered under a mask, and marked). The
lines to reach are in [done-lines.md](done-lines.md), committed first; the butterfly's list is in
[butterfly-list.md](butterfly-list.md), committed before the call was. **A draft of the call had run on
the butterfly before the call was committed**, so that animal is no wholly fresh test of it.

**In one line: all three are drafts. The outline failed lines 1 and 2: it loses no hair or leg of the
two beetles, but takes in glow and ground, and bites into dark skin at 13 places. The crumbs passed
line 3 only away from the animal: at 8 px they find one in five. The cover passed line 4 on faultless
skin; on two real faults it mends one and refuses the other.**

There were two rounds. A second reader, who knew both kept finishes, read the first one ([what it
found](#what-the-second-reader-found)); round two mended what could be mended. The tables of the four
lines are those of round one unless they say otherwise. A failed line stays failed.

## What was read

| Picture | Used for | First figures of its sha256 |
| --- | --- | --- |
| The green scarab, the merge | line 1, the real arm | 83008e04 |
| The green scarab, finished | line 1, control; line 4 | 807a6c89f324c15a |
| The black jewel beetle, the merge | line 1, the real arm | 2880e8cc |
| The black jewel beetle, finished | line 1, control; line 4 | b8ac250fd52e9ae4 |
| The butterfly, finished on a soft black floor | lines 2, 3 and 4 | c009b18112e90bbc |

The two beetles' merges come from `strehl 0.1.0-alpha.6 (d496e64911e1)`, sha256 be80bd6730c1, not
dirty, and the program is kept (VERIFIED: it was found, and it says its version). The butterfly's
master names the packaged desktop build `desktop-6daa4aee588b7990`, not dirty; whether that program is
still kept was not found out (UNVERIFIED). Nothing here compares two programs, so no result rests on
it.

## The results

All MEASURED by the lane's own runs of [measure.py](measure.py), but for the two readings, which are a
fresh reader's (VERIFIED by one agent that knew nothing of the work). The commands stand at each
heading, from this folder.

### Line 1, the two finished animals: FAILED

`python measure.py outline scarab|beetle master|finished`

| Animal, arm | Pieces beyond | Pieces missing | Not named by the call | Places named | May name |
| --- | ---: | ---: | ---: | ---: | ---: |
| Green scarab, the merge | 96 | 59 | 58 | 71 | 15 |
| Green scarab, finished | 2 | 3 | 5 | 8 | 15 |
| Black jewel beetle, the merge | 133 | 72 | 107 | 61 | 25 |
| Black jewel beetle, finished | 35 | 5 | 19 | 29 | 25 |

A piece is 60 px or more, over 2 px from the chosen outline. The line asks for none that is not named,
and for no more places named than the last column.

- The surface agrees: 30.52 % of the picture against the chosen 30.77 % on the scarab's merge, and
  68.00 % against 68.14 % on the beetle's. The edge does not: 53.7 % and 38.5 % of the chosen edge lies
  within 2 px of the call's, 83.1 % and 68.0 % within 5 px.
- What the pieces are, seen by eye on the largest: the ground between two claws or two hairs that stand
  close; blurred scraps beside the animal, which the finish dropped by a person's word; the glow along
  bright rims; and on the beetle black skin that shows only as specks, where the chosen line is itself
  a curve that somebody typed.
- Turning the call's constants (nine of them, each over a range) moved pieces from "beyond" to
  "missing" and back, and did not bring the sum near the line. The numbers in the call were settled on
  these two animals; that they carry to others rests on the butterfly alone.
- **It is not a fair line, and it stays failed.** The chosen outline is one that was accepted, and no
  truth. The second reader took 20 of the pieces by lot and looked beside the sharp shot: the chosen
  outline is nearer the truth at 9, the call at 5, and at 6 nobody can say. A perfect outline would
  fail this line. A better one would ask: no hair lost, no lit skin cut away, and places by lot beside
  the sharp shot.

After round two (the same command, which now counts with the bench's `pieces`): the scarab's merge 105
beyond and 36 missing, 57 not named, 65 named; its finished picture 2, 3, 5 and 8; the beetle's merge
132 and 71, 109, 59; its finished picture 35 and 3, 17, 29. Still FAILED in all four.

### The bites out of skin, before and after

The second reader found 33 places where the outline of round one cut into plain skin, 19 on the scarab
and 14 on the beetle. The worst went through a lit claw of the beetle, at 1798,2601. They are listed in
[bites.json](bites.json), and `python measure.py outline scarab|beetle master` measures them. A bite
counts as still there when more than a quarter of it is out.

| | Bites before | Bites after | px out of them before | px after |
| --- | ---: | ---: | ---: | ---: |
| Green scarab, the merge | 19 | 3 | 8,172 | 632 |
| Black jewel beetle, the merge | 14 | 10 | 4,503 | 2,180 |

MEASURED, by the lane. "Before" is the reader's list; by the rule of a quarter one of the beetle's 14
was none. The causes:

- **Four on the beetle: an island was cut off at its bridge.** Light beside black skin was let in only
  within 12 px of the bridge to it. That is the reader's own one-line mend, and it was right. The
  island is now taken whole, and the claw with it.
- **All 19 on the scarab, and one of the beetle's: dim skin was peeled off as if it were glow.** The
  call peels 40 px deep where an edge climbs slowly and the light is under 2 % of the lightest near by.
  Skin out of focus beside bright skin is both. What tells them apart is how fast the light *falls*:
  glow loses over 7 % of itself with each px, seen 12 px wide, and dim skin less. Only what falls is
  now peeled deep, the rest 6 px. The 7 % was settled on the scarab, on a sweep of 0, 6, 7 and 8 % (19,
  6, 3 and 1 bites); at 8 % more glow comes in.
- **What is left on the beetle** is skin at 3 to 14 steps of the sensor over the ground, as dark as the
  glow beside it, and not as dark as the ground. Most of it a person would hardly miss. Two places, at
  5925,4621 and 5143,3076, would show as a faint notch if a picture were cut there.

The second reader measured it again: 3 left on the scarab, and 12 on the beetle by the whole hole. At
1507,2932 and 3428,1474 the bright part is back and a dark rim is out, and it calls the 10 fair.

The price: 9 more pieces beyond the chosen outline on the scarab. What round one held is still held, to
within 2 px, on the scarab and on all three finished pictures. On the beetle's merge 443 px went at
three places; each was looked at, and it is dark ground between lit scales, and no hair.

### Line 2, the butterfly, no place typed: FAILED

`python measure.py list` draws the outline and says which listed places lie outside it: no. 59 only, by
4 px.

The fresh reader looked at all 75 entries: **74 inside, 0 missed whole, 1 missed in part.** No. 59 is a
very faint hair: the outline stops at 5887,5778, and about 42 px of its outer end lie outside. One miss
fails the line.

Outside the list the reader named what else is not held:

- one whole thin hair of about 40 px, at 3763,613 to 3761,652, and the bend of another, about 20 px, at
  6234,4303;
- tips of six fine hairs, about 5 to 18 px each, and tips of the fringe at the lower left wing, 3 to 9
  px each;
- a very faint split line at 5400,390 to 5550,290, **likely a hair of the animal, some 340 px long,
  whose root is lost in the dark. `outline` leaves it out, and `crumbs` then names it as fibres.** A
  person who covers every fibre unseen would delete it.

What the outline takes in and should not: about 45 closed pockets of black ground between hairs, some
15,000 px in all, the largest 100 by 74 px; and a rim of dim glow of 5 to 12 px. The reader did not
look at the 258 weakest of 338 lit lines that a program of its own found outside the mask.

Round two gives the same: no. 59 only, by 4 px. The reader's look was not repeated.

### Line 3, planted crumbs and glints: PASSED for crumbs 45 px or more from the animal, FAILED nearer

`python measure.py plant 1`, `plant made`. The lots are written beside the results, and a seed gives
the same lot again.

| Picture, lot | Crumbs found | Named by their kind | Glints taken | New finds where nothing was planted |
| --- | ---: | ---: | ---: | ---: |
| Butterfly, 1 | 24 of 24 | 22 | 0 of 24 | 0 |
| Butterfly, 2 | 24 of 24 | 19 | 0 of 24 | 0 |
| Butterfly, 3 | 24 of 24 | 21 | 0 of 24 | 0 |
| The made picture | 24 of 24 | 22 | 0 of 24 | 0 |
| Butterfly, 4, crumbs anywhere beyond 8 px | **22 of 24** | 19 | 0 of 24 | 0 |

**A condition that the done-lines do not name:** the lots of the first four rows keep every crumb 45 px
or more from the animal. The fifth row (`plant 4 8`) lets them come to 8 px, and a speck and a clump
were missed. That one fails, and **its "22 of 24" hides the case that matters**, for most of that lot
lies far off. By distance (`python measure.py near 11 butterfly`, `near 12 butterfly`, `near 13
scarab`, the second reader's plants written again, with the code of round two; the reader found as many
of each with round one's):

| Planted | Found | The others |
| --- | ---: | --- |
| at 64 px, and at 32 px | 42 of 42 each | |
| at 16 px, specks and clumps | 30 of 30 | |
| at 16 px, fibres | 0 of 12 | all in the outline, and named there |
| **at 8 px** | **9 of 42** | 31 in the outline, 14 of them named; 2 in neither |
| **between hairs** | **3 of 36** | 32 in the outline, 5 of them named; 1 in neither |
| on the animal | 0 of 24 | |

A crumb on an eye or between hairs, which is asked for most, is not found by this call. A plant is a
shape of one even colour with a soft edge; real dirt has more in it.

Before any plant the call named four real things on the butterfly's ground: three faint free lines,
which the reader of line 2 takes for a hair of the animal, and a blurred spot.

### Line 4, the cover: PASSED

`python measure.py covers 5` (after `list`, `plant 1` and `outline NAME finished`).

- 12 covers, 6 on the ground and 6 on skin, on three pictures. **0 px differ outside a mask**, counted
  over each whole picture. The test plants one px that differs, and the call then refuses and writes
  nothing.
- The reader saw 24 crops of 380 px, 12 with a cover and 12 without, and was asked what looks wrong. It
  named 74 places. **None lies at a cover.** The nearest is 15 px from a mask, a bright scale that
  stands the same in the picture before.
- Lit px of the ground, before and after every step: butterfly 262,996, 262,027, 261,870, 261,355,
  260,132, 259,163, 258,269, and the same after its two covers on skin; scarab 256,221 throughout;
  beetle 90,367 throughout. "Lit" is any px over 0 outside the call's own outline: the soft glow round
  hairs is in it.
- Weak in this test: the six covers on the ground cut planted crumbs from a black ground, which is easy
  to hide. The six on skin lie at places by lot, of 7 to 18 px radius, that had no fault. A real fault
  on skin was not covered in round one.
- **The first reader missed something:** two of the six covers on skin, both on the scarab, had brought
  a yellow-green or white glint that was not there before. Nobody named them.

**Two real faults** (`python measure.py faults`), in a newer finish of the beetle before its mend. The
green patch at 2590,4091 goes, by round one's cover and by round two's. The pink grains in a pit at
5272,3960 were made **worse** by round one: it laid in a bright glint that the animal does not have.

`cover` now asks two things of a patch, in roots of the shown light: how far its strangest hundredth
lies from every colour round the fault (at most .08), and how unlike its own surroundings are (at most
.15). It tries the twelve best matches. If none passes it refuses, says why, and writes nothing. The
pink grains are refused as "like no other place". What it offers instead is `kind='colour'`: the place
keeps its own light and takes the colour round it, and the record says "recoloured". The pink is then
gone, and pale teal stands there. Both limits were settled on nine cases, and on no others.

The lot of line 4 run again (`covers 5`): 9 covers laid, 3 of the 6 on skin refused, 0 px outside a
mask. So on a lively skin a refusal is common. The second reader looked at these six, and laid 16 more
by a lot of its own:

- **One of the three refusals is too strict:** at 3047,4083 on the scarab the patch would have looked
  right. The other two were rightly refused: a green glint on the butterfly, an orange spot at
  3076,5345 on the scarab. The three that pass are honest.
- **Of the 16, two are refused and 14 pass, and two of those 14 bring what was not there:** a red drop
  and a glint at 4113,5192, and a grey flake on plain skin at 4235,2864, both on the scarab. Such a
  colour lies on the rim of the fault too, so the limit cannot see it.

Neither was mended: a tighter limit would refuse more that is right, and a looser one lets more
through. The page names both.

### What the reader saw besides

In the crops without a cover too, the first reader was sure of regular stripes, grids and a "maze" in
the yellow bumps of the finished green scarab, and of a chequered pattern in some hairs of the
butterfly. No cover made them, for they lie outside every mask. The scarab's come from its merge (the
second reader's finding, not repeated here); the butterfly's were not looked into (UNVERIFIED).

## What the second reader found

Its verdict: may merge as drafts. The masks repeat to the bit. By kind, each of the 348 pieces of round
one looked at by that one reader:

| Kind | Scarab | Beetle |
| --- | ---: | ---: |
| **A hair or a leg lost** | **0** | **0** |
| A rim of glow taken in, 3 to 6 px | 43 | 44 |
| Ground between hairs, claws or legs | 29 | 0 |
| A blurred thing beside the animal | 13 | 5 |
| Loose specks at dark skin | 10 | |
| **A bite out of plain skin** | **19** | **14** |
| Dim blurred skin at an edge left out | 19 | 26 |
| Glow that the chosen outline holds, and the call rightly does not | 16 | |
| A line that a hand drew through black skin | | 110 |

At the head of round two (DERIVED: the pieces of both runs matched by place, with the reader's word for
each kind, and its look at the nine new ones):

| Taken in, or bitten out | Round one | Now |
| --- | ---: | ---: |
| A rim of glow | 87 | 86, for two grew together with a neighbour and one is new |
| Ground between hairs, claws or legs | 29 | 37, by eight pockets between a hair and the body or a leg |
| A blurred thing beside the animal | 18 | 18 |
| A bite out of plain skin | 33 | 13 |

The page of `outline` gives the figures of the last column, under "Cannot".

## The tests

`python scripts/test-bench-outline.py`: 28 tests, no engine needed; round one had 15. They hold the
shell and its loose hair, a hair hardly lighter than the ground, black skin told by its specks (and not
without them), crumbs and glints, both kinds of cover, a changed px that stops the cover, and what each
call refuses.

Nine of the new tests fail on round one's code: a lit claw beside black skin (.13 of it held, where .97
is asked), dim skin beside bright skin (none of it held), the glow of a bright plate, the memory for
each px (38 bytes, and 30 are let through), the refusal of a glint or a colour, a pit like no other
place, a patch across an edge (it needs the new limit), the words of a refusal, and the word "draft" in
the first line of each page.

The second reader took 16 pieces out of the code, one at a time, and round one's tests saw ten. Those
16 and five more out of round two's code: all 21 are seen, each by at least one test. The second reader
then found two more that nobody saw, the limit on a strange colour in `kind='colour'` and `TRIES` set
to 1; each has its test now.

**Asking for them.** Each call has some thirty ways of asking in `scripts/bench/asked.txt`. Ten plain
questions for each were written before the ways ([questions.txt](questions.txt), `python measure.py
asked`). Among the first three they find `outline` 7 of 10 times, `crumbs` 7 and `cover` 7; without the
ways it was 3, 5 and 5. The same person wrote both, so strangers will fare worse. No question of the
search's own sets is lost. Three ways that asked `retouch` to take a crumb off went to `cover`, which
does it now.

Counts, all OK: the whole `test-help.py` 80 (64 skipped, for no engine was given),
`test-bench-masters.py` 99, `test-bench-remake.py` 40, `test-bench-env.py` 18, `test-shelf.py` 66,
`test-bench-guards.py` 64. The other sets of the bench were not run.

## What was written by hand, because no call existed

- A comparison of two outlines that counts, sizes and places the pieces in which they differ, and a
  sheet of those pieces, largest first. **`pieces` does both now**, for a mask and for masters;
  `measure.py` counts with it.
- A map of how rough the ground is, and of light over the ground in steps of the sensor.
- Planting by lot of crumbs and glints with a key. `look(plant=)` plants other faults, and gives no
  file.
- Crops in a mixed order from several pictures, with a key kept apart. `judge` and `look(blind=True)`
  mix the sides of one place, and not places of several pictures.
- A count of px that differ between two whole files, outside a mask.
- A count of lit px of the ground.
- A viewer for the reader: some places of a file, brighter, with a mask's edge under each.
- A way to pick the best, the typical and the worst place of a mask against another.
- Small pictures with a line drawn in, because `sheet` takes no `over=`; it then says of them that
  Strehl developed them, which is not so.
- New in round two: which causes lie behind a hole in a mask, step by step through a call; the memory
  that a call takes at its highest; the same test file against older code, and against code with a
  piece taken out; and the owner's sheet, drawn whole by hand for the reason above.

Counted for round one: 833 lines are the three calls, 262 their tests, 288 the measuring program, and
662 the programs of the workshop, some of them drafts of the outline. Against that, the bench's own
calls ran nine times: `look` three times, `sheet` six times. (The three new calls are not counted.)
Round two: 133 lines more in the calls, 136 in the tests, 114 in the measuring program and 312 in the
workshop; against that `pieces` ran eight times, twice for each of four outlines. `sheet` was tried
once and refused the light that no window owns.

## What is weak

- The outline is a first draft for a person or a finish to correct, not one to cut a ground with
  unseen. Its list of unsure places does not hold all of them: on the scarab's merge it missed 57 of
  141 pieces.
- On a finished picture the outline stands about 4 to 6 px outside a hair, on its soft glow.
- It needs up to 1.9 GB of memory (MEASURED as the most that the process was ever promised): 1.90 on
  the finished scarab, the largest here with 61 million px, 1.54 on its merge, 1.62 on both of the
  beetle's pictures and 1.52 on the butterfly. Round one stopped on the first of them under a guard of
  2.5 GB. The thriftier way gives the same mask to the bit on both merges.
- The order of trust: a fibre that `crumbs` names is looked at before it is covered.
- A blurred scrap beside the animal and a blurred hair of the animal look the same to it.
- The cover takes its patch from within 150 px. Where skin has a pattern of lines, look at it
  afterwards.

- `cover` may still let through a patch that a person would not. Its limits have seen nine places.

## The road for a later round

What would let the outline pass is not in the finished picture. The second reader tried it on kept
windows, three of the scarab and one of the beetle, all planes read:

- **A blurred thing or a hair: how sharp was it ever, in any plane?** Under four times the bare ground
  lie 7 of 8 blurred things, and wrongly also 17 of 180 pieces of hair, claw or leg, all dim. So such a
  thing is to be *named*, and not dropped. One animal and eight things: a pointer, and no proof.
- Ground between hairs is told only weakly that way, and a rim of glow not at all.
- So: `outline(S, planes=...)`, which reads how sharp each doubtful piece ever gets where planes are
  kept. For a whole picture it needs the planes of every place, or that one number from the engine at 2
  px and not at 16.

Before that, in the picture alone: the edge cut at half of its own slope, against the grey fringe;
pockets between hairs left open where they are as dark as the glow round them; and a finder for crumbs
between hairs and within 16 px, by form and colour.

## What is kept

In the lane's scratch folder: the owner's sheets (only the scarab's of round two is fit to be sent),
the five outlines with the lots and the numbers of every line, the 24 crops with the covers' masks and
records, what the reader was given, and the workshop's programs. The planted copies were deleted: the
seed makes them again. The bench's store and the temporary folders of the tests still lie there: their
removal was refused by a safety check and was not tried again.
